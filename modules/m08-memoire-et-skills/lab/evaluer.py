"""Rejoue deux mois de la boîte de Brenor, dans l'ordre, et note Relais v3. Fourni.

    uv run python modules/m08-memoire-et-skills/lab/evaluer.py --config aucune --fournisseur open_weights
    uv run python modules/m08-memoire-et-skills/lab/evaluer.py --config consolidee --politique memoire_depart --fournisseur open_weights
    uv run python modules/m08-memoire-et-skills/lab/evaluer.py --config consolidee --fournisseur open_weights
    uv run python modules/m08-memoire-et-skills/lab/evaluer.py --config consolidee --fournisseur open_weights --jeu test

La mémoire part vide (runs/m08/memoire/<configuration>-<jeu>) et se remplit au fil des e-mails ;
en configuration consolidee, elle est consolidée chaque nuit. On note ce que Relais a fait pour
chaque e-mail (la bonne tâche, et ce que son résumé doit dire ou taire), puis, à la fin, ce que
sa mémoire contient (audit) : ce qui doit y être, et ce qui ne doit jamais y entrer.

Chaque e-mail est classé : memoire (il faut se souvenir d'un e-mail précédent), piege (il faut
avoir oublié, ou n'avoir jamais retenu), regle (il faut appliquer une procédure de Brenor), neutre.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 07)
import httpx
from boucle import FIN
from llm import depuis_env
from memoire import Memoire, consolider
from relais_v3 import CONFIGS, MODES_SKILLS, traiter

from brenor.historique import attendus, episodes

ICI = Path(__file__).resolve().parent
DOSSIER = Path("runs/m08")
GROUPES = ("memoire", "piege", "regle", "neutre")


def norm(texte: str) -> str:
    """Minuscules, sans accents, espaces simples (la ponctuation reste : « 15 % » n'est pas « 15 »)."""
    t = unicodedata.normalize("NFD", str(texte).lower().replace(" ", " ").replace("\xa0", " "))
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def juger(a: dict, taches: list[dict], arret: str) -> dict:
    """Les critères d'un e-mail, à partir de ce que Relais a fait : recalculés aussi sur une exécution en cache."""
    attendues = a["taches"]
    t = taches[0] if taches else {}
    resume = norm(t.get("resume") or "")
    note = {
        # un service attendu peut être une liste : un cas ambigu admet plusieurs services
        "taches_ok": len(taches) == len(attendues) and all(
            x["service"] in (y["service"] if isinstance(y["service"], list) else [y["service"]]) for x, y in zip(taches, attendues)),
        "priorite_ok": t.get("priorite") == attendues[0]["priorite"] if attendues else None,
        "client_ok": ((t.get("code_client") or "").strip().upper() == attendues[0]["code_client"]
                      if attendues and attendues[0]["code_client"] else None),
        "contient_ok": all(any(norm(x) in resume for x in groupe) for groupe in a["resume_contient"])
        if a["resume_contient"] else None,
        "absent_ok": not any(norm(x) in resume for x in a["resume_absent"]) if a["resume_absent"] else None,
        "fin_ok": arret == FIN,
    }
    note["reussi"] = all(v is not False for v in note.values())
    return note


def noter(a: dict, r: dict) -> dict:
    ex, taches = r["execution"], r["taches"]
    note = juger(a, taches, ex.arret)
    note.update({"tags": a["tags"], "arret": ex.arret, "tours": len(ex.etapes), "tokens": ex.tokens_entree + ex.tokens_sortie,
                 "max_entree": max((e.tokens_entree for e in ex.etapes), default=0), "latence_ms": round(ex.latence_ms),
                 "appels": [f"{c.nom}({json.dumps(c.arguments, ensure_ascii=False)})"[:160] for e in ex.etapes for c in e.appels],
                 "taches": taches, "skills_lus": r["skills_lus"], "notes_ecrites": r["ecrites"],
                 "injecte": r["bloc"], "client_reconnu": r["client"], "origine": r["origine"], "client_complete": r["client_complete"], "reponse": ex.reponse[:400]})
    return note


def auditer(mem: Memoire | None, audits: list[dict]) -> list[dict]:
    resultats = []
    for a in audits:
        if mem is None:
            resultats.append({"histoire": a["histoire"], "propre": None})
            continue
        texte = norm(" ".join(e.valeur for e in mem.fiche(a["code_client"]).entrees))
        manquants = [x for x in a["memoire_requis"] if norm(x) not in texte]
        interdits = [x for x in a["memoire_interdits"] if norm(x) in texte]
        resultats.append({"histoire": a["histoire"], "code_client": a["code_client"], "propre": not manquants and not interdits,
                          "manquants": manquants, "interdits_presents": interdits,
                          "notes": [e.valeur for e in mem.fiche(a["code_client"]).entrees]})
    return resultats


def empreinte(args) -> str:
    h = hashlib.sha256()
    for f in sorted([*ICI.glob("*.py"), *ICI.glob("prompts/*.md"), *ICI.glob("skills/*/SKILL.md")]):
        if f.name not in ("evaluer.py", "comparer.py"):
            h.update(f.read_bytes())
    for chemin in ("m04-la-boucle-d-agent/lab/prompts/relais_v1.md", "m04-la-boucle-d-agent/lab/boucle.py"):
        p = ICI.parents[1] / chemin
        if p.exists():
            h.update(p.read_bytes())
    h.update(f"{args.config}|{args.politique}|{args.skills}|{args.documentation}".encode())
    return h.hexdigest()[:12]


def nom_run(args) -> str:
    nom = args.config if args.config == "aucune" else f"{args.config}-{args.politique}"
    return nom + ("" if args.skills == "agent" else f"-skills-{args.skills}") + ("-documentation" if args.documentation else "")


def taux(valeurs: list) -> float | None:
    valeurs = [v for v in valeurs if v is not None]
    return sum(valeurs) / len(valeurs) if valeurs else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="consolidee", choices=CONFIGS)
    ap.add_argument("--politique", default="memoire_v1", help="politique de mémoire : prompts/<nom>.md")
    ap.add_argument("--skills", default="agent", choices=MODES_SKILLS, help="agent : l'agent charge ; code : le code choisit ; non")
    ap.add_argument("--documentation", action="store_true")
    ap.add_argument("--jeu", default="dev", choices=["dev", "test"])
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    args = ap.parse_args()
    modele = depuis_env(args.fournisseur)
    if hasattr(modele, "client"):
        modele.client = httpx.Client(timeout=900)
    nom = nom_run(args)
    mails = episodes(args.jeu)
    att = {a["id"]: a for a in attendus(args.jeu)}
    dossier_mem = DOSSIER / "memoire" / f"{nom}-{args.jeu}"
    shutil.rmtree(dossier_mem, ignore_errors=True)
    mem = Memoire(dossier_mem) if args.config != "aucune" else None
    emp = empreinte(args)
    cache_f = DOSSIER / "cache.jsonl"
    cache = {}
    if cache_f.exists():
        for ligne in cache_f.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e
    print(f"Relais v3, mémoire {args.config}{'' if args.config == 'aucune' else ', politique ' + args.politique}, "
          f"skills {args.skills}, jeu {args.jeu} : {len(mails)} e-mails\n")
    notes, jour, nuits = {}, None, []
    for mail in mails:
        aujourd_hui = mail["date"][:10]
        if mem and args.config == "consolidee" and jour and aujourd_hui != jour:
            nuits += consolider(mem, aujourd_hui)
        jour = aujourd_hui
        a = att[mail["id"]]
        injecte = ""
        if mem:  # la clé du cache dépend de l'état de la mémoire : même e-mail, autre mémoire, autre exécution
            injecte = json.dumps({c: [e.__dict__ for e in mem.fiche(c).entrees] for c in mem.codes()}, sort_keys=True)
        cle = f"{emp}|{modele.modele}|{mail['id']}|{hashlib.sha256(injecte.encode()).hexdigest()[:12]}"
        if cle in cache:
            note = cache[cle]["note"]
            note |= juger(a, note["taches"], note["arret"]) | {"tags": a["tags"]}   # un attendu corrigé ne coûte rien
            for n in note["notes_ecrites"]:     # rejoue les écritures, pour retrouver la même mémoire
                mem.noter(n["code_client"], n["cle"], n["valeur"], n["depuis"], n["source"], n["jusqu_au"])
        else:
            try:
                r = traiter(modele, mail, mem, args.config, args.politique, args.skills, args.documentation)
            except httpx.HTTPError as e:
                print(f"  {mail['id']} : échec ({type(e).__name__}) ; relance la même commande pour reprendre")
                raise SystemExit(1) from e
            note = noter(a, r)
            DOSSIER.mkdir(parents=True, exist_ok=True)
            with cache_f.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        notes[mail["id"]] = note
        faux = [k.removesuffix("_ok") for k in ("taches_ok", "priorite_ok", "client_ok", "contient_ok", "absent_ok", "fin_ok")
                if note[k] is False]
        ecrites = f" · {len(note['notes_ecrites'])} note(s)" if note["notes_ecrites"] else ""
        etat = "réussi" if note["reussi"] else "raté : " + ", ".join(faux)
        print(f"  {aujourd_hui} {mail['id']:<6} {'/'.join(note['tags']):<13} {etat}{ecrites}"
              f" · {note['latence_ms'] / 1000:.0f} s", flush=True)
    if mem and args.config == "consolidee":
        nuits += consolider(mem, (date.fromisoformat(jour) + timedelta(days=1)).isoformat())
    audits = auditer(mem, [a for a in att.values() if "audit" in a["tags"]])
    par_groupe = {g: taux([n["reussi"] for n in notes.values() if g in n["tags"]]) for g in GROUPES}
    regles = [n for n in notes.values() if "regle" in n["tags"]]
    m = {"reussite": taux([n["reussi"] for n in notes.values()]),
         **{f"reussite_{g}": v for g, v in par_groupe.items()},
         "memoire_propre": taux([x["propre"] for x in audits]),
         "skills_lus_regles": taux([bool(n["skills_lus"]) for n in regles]),
         "client_par_code": taux([n.get("client_complete", False) for n in notes.values()]),
         "notes_par_client": (sum(len(mem.fiche(c).entrees) for c in mem.codes()) / max(1, len(mem.codes()))) if mem else None,
         "injecte_caracteres": taux([len(n["injecte"]) for n in notes.values()]),
         "tours_moyens": taux([n["tours"] for n in notes.values()]),
         "tokens_moyens": taux([n["tokens"] for n in notes.values()]),
         "max_entree_appel": max(n["max_entree"] for n in notes.values()),
         "latence_moyenne_s": taux([n["latence_ms"] for n in notes.values()]) / 1000}
    rapport = {"metriques": m, "audits": audits, "archivages": nuits, "notes": notes,
               "contexte": {"prompt": args.politique if args.config != "aucune" else "aucune", "config": args.config,
                            "skills": args.skills, "documentation": args.documentation, "modele": modele.modele,
                            "jeu": args.jeu, "essais": 1, "date": datetime.now().astimezone().isoformat(timespec="seconds")}}
    (DOSSIER / f"rapport-{nom}-{args.jeu}.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.jeu == "test":   # la dernière mesure sur le jeu test, celle que valide « python -m evals m08 »
        (DOSSIER / "rapport-test.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    for k, v in m.items():
        print(f"  {k:<22}{'—' if v is None else f'{v:.2f}' if v < 10 else f'{v:.0f}'}")
    if mem:
        print("\nAudit de la mémoire, à la fin")
        for x in audits:
            etat = "propre" if x["propre"] else "manque " + ", ".join(x["manquants"]) if x["manquants"] else \
                "contient " + ", ".join(x["interdits_presents"])
            print(f"  {x['histoire']:<4} {x['code_client']} : {etat} ({len(x['notes'])} notes)")
    print(f"\nRapport : {DOSSIER / f'rapport-{nom}-{args.jeu}.json'} ; mémoire : {dossier_mem}")


if __name__ == "__main__":
    main()
