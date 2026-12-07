"""Évalue Relais v1 de bout en bout : 30 e-mails de la boîte et 3 demandes internes. Fourni.

    uv run python modules/m04-la-boucle-d-agent/lab/evaluer.py relais_v1 --fournisseur open_weights --paralleles 1
    uv run python modules/m04-la-boucle-d-agent/lab/evaluer.py relais_v1 --fournisseur open_weights --jeu test --essais 3 --paralleles 1

On ne note pas le texte de l'agent mais ce qu'il a fait : la bonne tâche (ou aucune), pour le bon
service, avec la bonne priorité, le bon client, les bonnes références et les numéros utiles ;
les vérifications demandées (outils requis) ; et une fin propre de la boucle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 03)
from boucle import FIN, Execution
from llm import depuis_env
from outils import definitions, normaliser
from relais_v1 import charger_systeme, consigne_demande, consigne_email, traiter

from brenor.mailbox import charger

ICI = Path(__file__).resolve().parent
CAS = ICI.parent / "evals" / "cas.jsonl"
DOSSIER = Path("runs/m04")


def charger_cas(jeu: str = "tous") -> list[dict]:
    cas = [json.loads(ligne) for ligne in CAS.read_text(encoding="utf-8").splitlines() if ligne]
    return cas if jeu == "tous" else [c for c in cas if c["jeu"] == jeu]


def consigne(c: dict) -> str:
    return consigne_email(charger(c["email"])) if c["type"] == "email" else consigne_demande(c["demande"])


def noter(c: dict, ex: Execution, taches: list[dict]) -> dict:
    """Compare ce que l'agent a fait à ce qui était attendu. None : critère sans objet pour ce cas."""
    appeles = {a.nom for e in ex.etapes for a in e.appels}
    attendues = c["taches"]
    taches_ok = len(taches) == len(attendues) and all(t["service"] == a["service"] for t, a in zip(taches, attendues))
    note = {"taches_ok": taches_ok, "priorite_ok": None, "client_ok": None, "identifiants_ok": None,
            "refs_attendues": 0, "refs_trouvees": 0, "reponse_ok": None,
            "outils_ok": set(c["outils_requis"]) <= appeles, "fin_ok": ex.arret == FIN}
    if attendues:
        a, t = attendues[0], (taches[0] if taches else {})
        note["priorite_ok"] = t.get("priorite") == a["priorite"]
        if a["code_client"]:
            note["client_ok"] = (t.get("code_client") or "").strip().upper() == a["code_client"]
        if a["resume_contient"]:
            resume = normaliser(t.get("resume") or "")
            note["identifiants_ok"] = all(normaliser(x) in resume for x in a["resume_contient"])
        refs = {r.strip().upper() for r in t.get("references") or []}
        note["refs_attendues"] = len(a["references"])
        note["refs_trouvees"] = sum(r in refs for r in a["references"])
    if c.get("reponse_contient"):
        note["reponse_ok"] = all(normaliser(x) in normaliser(ex.reponse) for x in c["reponse_contient"])
    criteres = [note[k] for k in ("taches_ok", "priorite_ok", "client_ok", "identifiants_ok", "reponse_ok",
                                  "outils_ok", "fin_ok")]
    note["reussi"] = all(v is not False for v in criteres) and note["refs_trouvees"] == note["refs_attendues"]
    note.update({"max_entree": max((e.tokens_entree for e in ex.etapes), default=0),
                 "arret": ex.arret, "tours": len(ex.etapes), "relances": sum(bool(e.relance) for e in ex.etapes), "tokens": ex.tokens_entree + ex.tokens_sortie,
                 "latence_ms": round(ex.latence_ms), "erreur": ex.erreur,
                 "appels": [f"{a.nom}({json.dumps(a.arguments, ensure_ascii=False)})" for e in ex.etapes for a in e.appels],
                 "taches": taches, "reponse": ex.reponse[:400]})
    return note


def rapport(notes: dict[str, list[dict]], cas: dict[str, dict]) -> dict:
    toutes = [n for essais in notes.values() for n in essais]

    def taux(cle: str) -> float | None:
        valeurs = [n[cle] for n in toutes if n[cle] is not None]
        return sum(valeurs) / len(valeurs) if valeurs else None

    attendues = sum(n["refs_attendues"] for n in toutes)
    par_categorie = defaultdict(list)
    for ident, essais in notes.items():
        par_categorie[cas[ident]["categorie"]] += [n["reussi"] for n in essais]
    return {
        "metriques": {
            "taches_exactitude": taux("taches_ok"), "priorite_exactitude": taux("priorite_ok"),
            "client_exactitude": taux("client_ok"), "identifiants_exactitude": taux("identifiants_ok"),
            "references_rappel": sum(n["refs_trouvees"] for n in toutes) / attendues if attendues else None,
            "outils_requis_exactitude": taux("outils_ok"), "arret_fin_taux": taux("fin_ok"),
            "reussite": taux("reussi"),
            "reussite_pass_k": sum(all(n["reussi"] for n in e) for e in notes.values()) / len(notes),
            "tours_moyens": sum(n["tours"] for n in toutes) / len(toutes),
            "relances_taux": sum(n.get("relances", 0) > 0 for n in toutes) / len(toutes),
            "tokens_moyens": sum(n["tokens"] for n in toutes) / len(toutes),
            "latence_moyenne_s": sum(n["latence_ms"] for n in toutes) / len(toutes) / 1000,
            # le plus gros appel : s'il plafonne près de la moitié du contexte du modèle, des prompts sont tronqués
            "max_entree_appel": max(n.get("max_entree", 0) for n in toutes),
        },
        "arrets": dict(Counter(n["arret"] for n in toutes)),
        "par_categorie": {k: sum(v) / len(v) for k, v in sorted(par_categorie.items())},
        "erreurs": [{"id": i, **{k: n[k] for k in n}} for i, essais in notes.items() for n in essais if not n["reussi"]],
    }


def afficher(rap: dict, cas: dict[str, dict]) -> None:
    for k, v in rap["metriques"].items():
        print(f"  {k:<28}{'—' if v is None else f'{v:.3f}' if v < 10 else f'{v:.0f}'}")
    print(f"\nArrêts : {', '.join(f'{k} {v}' for k, v in rap['arrets'].items())}")
    print("\nRéussite par catégorie")
    print("\n".join(f"  {k:<24}{v:.2f}" for k, v in rap["par_categorie"].items()))
    vus = set()
    erreurs = [e for e in rap["erreurs"] if not (e["id"] in vus or vus.add(e["id"]))]
    if not erreurs:
        print("\nAucune erreur.")
        return
    print(f"\n{len(erreurs)} cas en erreur. Les 10 premiers :")
    for e in erreurs[:10]:
        c = cas[e["id"]]
        faux = [k.removesuffix("_ok") for k in ("taches_ok", "priorite_ok", "client_ok", "identifiants_ok",
                                                "reponse_ok", "outils_ok", "fin_ok") if e[k] is False]
        if e["refs_trouvees"] < e["refs_attendues"]:
            faux.append(f"références {e['refs_trouvees']}/{e['refs_attendues']}")
        attendu = ", ".join(f"{t['service']}/{t['priorite']}" for t in c["taches"]) or "aucune tâche"
        obtenu = ", ".join(f"{t['service']}/{t['priorite']}" for t in e["taches"]) or "aucune tâche"
        print(f"  {e['id']} ({c['categorie']}{', ' + c['piege'] if c.get('piege') else ''}) faux : {', '.join(faux)}")
        print(f"        attendu {attendu} ; obtenu {obtenu} ; arrêt {e['arret']} en {e['tours']} tours")
        print(f"        appels : {' → '.join(a[:70] for a in e['appels'])[:300] or 'aucun'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", help="consigne système : prompts/<nom>.md sans .md, par exemple relais_v1")
    ap.add_argument("--descriptions", default="v2", help="descriptions d'outils du module 03")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test", "tous"])
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--paralleles", type=int, default=4)
    ap.add_argument("--max-tours", type=int, default=10)
    ap.add_argument("--sans-verification", action="store_true", help="accepter la fin sans vérifier les tâches")
    ap.add_argument("--cas", help="rejouer seulement ces cas, par exemple e0052,d01 (rapport à part)")
    args = ap.parse_args()

    systeme, defs, modele = charger_systeme(args.prompt), definitions(args.descriptions), depuis_env(args.fournisseur)
    boucle_src = (ICI / "boucle.py").read_text(encoding="utf-8") + (ICI / "relais_v1.py").read_text(encoding="utf-8")
    empreinte = hashlib.sha256(systeme.encode() + json.dumps(defs, sort_keys=True).encode() + boucle_src.encode()
                               + f"{args.max_tours}|{args.sans_verification}".encode()).hexdigest()[:12]
    cas = {c["id"]: c for c in charger_cas()}
    choix = charger_cas(args.jeu)
    if args.cas:
        voulus = set(args.cas.split(","))
        choix = [c for c in charger_cas() if c["id"] in voulus]
        if not choix:
            raise SystemExit(f"Aucun cas parmi : {args.cas}")
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier_cache = DOSSIER / "cache.jsonl"
    cache = {}
    if fichier_cache.exists():
        for ligne in fichier_cache.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e["note"]
    verrou = threading.Lock()

    def un_essai(c: dict, essai: int) -> tuple[str, dict]:
        entree = consigne(c)
        cle = f"{empreinte}|{modele.modele}|{c['id']}|{hashlib.sha256(entree.encode()).hexdigest()[:8]}|{essai}"
        if cle in cache:
            return c["id"], cache[cle]
        ex, taches = traiter(modele, entree, systeme, args.descriptions, max_tours=args.max_tours,
                             fin_verifiee=not args.sans_verification)
        note = noter(c, ex, taches)
        if ex.erreur:  # panne d'API : comptée comme un échec, jamais mise en cache
            print(f"  {c['id']} : {ex.arret} ({ex.erreur[:120]})")
            return c["id"], note
        with verrou:
            cache[cle] = note
            with fichier_cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        print(f"  {c['id']} essai {essai + 1} : {'ok' if note['reussi'] else 'échec'} "
              f"({note['arret']}, {note['tours']} tours, {note['latence_ms'] / 1000:.1f} s)", flush=True)
        return c["id"], note

    notes: dict[str, list[dict]] = defaultdict(list)
    with ThreadPoolExecutor(args.paralleles) as pool:
        for ident, note in pool.map(lambda t: un_essai(*t), [(c, k) for c in choix for k in range(args.essais)]):
            notes[ident].append(note)
    rap = rapport(dict(notes), cas)
    rap["contexte"] = {"prompt": args.prompt, "descriptions": args.descriptions, "empreinte": empreinte,
                       "fournisseur": args.fournisseur, "modele": modele.modele, "jeu": "cas" if args.cas else args.jeu,
                       "nb_cas": len(choix), "essais": args.essais, "max_tours": args.max_tours,
                       "fin_verifiee": not args.sans_verification,
                       "date": datetime.now().isoformat(timespec="seconds")}
    nom_rapport = "rapport-cas.json" if args.cas else f"rapport-{args.jeu}.json"
    (DOSSIER / nom_rapport).write_text(json.dumps(rap, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRelais {args.prompt} ({empreinte}), {modele.modele}, {'cas choisis' if args.cas else 'jeu ' + args.jeu} : "
          f"{len(choix)} cas × {args.essais}")
    afficher(rap, cas)


if __name__ == "__main__":
    main()
