"""Évalue un prompt de tri sur la boîte de Brenor. Fourni : rien à modifier ici.

    uv run python modules/m02-le-prompt-comme-code/lab/evaluer.py tri_v1 --fournisseur anthropic
    uv run python modules/m02-le-prompt-comme-code/lab/evaluer.py tri_v2 --fournisseur openai --jeu test --essais 3

Jeu « dev » pour itérer, jeu « test » pour la mesure finale (une fois, à la fin).
Les réponses sont mises en cache dans runs/m02/ : relancer sans changer le prompt ne coûte rien.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import sys
from pathlib import Path

# Relais s'appuie sur ton client du module 01 (llm.py)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "m01-le-llm-comme-composant" / "lab"))

from llm import avec_relances, charger_tarifs, cout, depuis_env  # noqa: E402
from metriques import comparer_ensembles, matrice_confusion, normaliser_ref, par_classe, precision_rappel_f1  # noqa: E402
from relais_v0 import charger_prompt, trier  # noqa: E402
from schema import CATEGORIES, Tri  # noqa: E402

from brenor.mailbox import MESSAGES, annotations, charger  # noqa: E402

DOSSIER = Path("runs/m02")
CHAMPS = ("numero_commande", "ref_client", "numero_facture", "montant_ttc")


def jeu(nom: str) -> list[str]:
    """Découpage stratifié et stable : dans chaque catégorie, un e-mail sur trois va au jeu de test."""
    par_cat = defaultdict(list)
    for ident, a in sorted(annotations().items()):
        par_cat[a["categorie"]].append(ident)
    test = {i for ids in par_cat.values() for k, i in enumerate(ids) if k % 3 == 2}
    tous = sorted(annotations())
    return {"dev": [i for i in tous if i not in test], "test": sorted(test), "tous": tous}[nom]


def noter(attendu: dict, predit: Tri) -> dict:
    """Compare une prédiction à l'annotation d'un e-mail."""
    refs_a = {(normaliser_ref(r["ref"]), r["quantite"]) for r in attendu.get("references", [])}
    refs_p = {(normaliser_ref(r.ref), r.quantite) for r in predit.references}
    champs = {}
    for c in CHAMPS:
        if c in attendu:
            v = getattr(predit, c)
            champs[c] = (abs(v - attendu[c]) < 0.01) if c == "montant_ttc" and v is not None else v == attendu[c]
    return {"categorie": predit.categorie, "categorie_ok": predit.categorie == attendu["categorie"],
            "urgence": predit.urgence, "urgence_ok": predit.urgence == attendu.get("urgence", "normale"),
            "refs": comparer_ensembles(refs_a, refs_p), "champs": champs}


def rapport(notes: dict[str, list[dict]], attendus: dict[str, dict]) -> dict:
    """Agrège les notes : notes[id] = une note par essai."""
    toutes = [(i, n) for i, essais in notes.items() for n in essais]
    vp, fp, fn = (sum(n["refs"][k] for _, n in toutes) for k in range(3))
    p, r, f1 = precision_rappel_f1(vp, fp, fn)
    champs = [ok for _, n in toutes for ok in n["champs"].values()]
    matrice = matrice_confusion([attendus[i]["categorie"] for i, _ in toutes], [n["categorie"] for _, n in toutes],
                                CATEGORIES)
    return {
        "metriques": {
            "categorie_exactitude": sum(n["categorie_ok"] for _, n in toutes) / len(toutes),
            "categorie_pass_k": sum(all(n["categorie_ok"] for n in e) for e in notes.values()) / len(notes),
            "urgence_exactitude": sum(n["urgence_ok"] for _, n in toutes) / len(toutes),
            "references_precision": p, "references_rappel": r, "references_f1": f1,
            "champs_exactitude": sum(champs) / len(champs) if champs else 1.0,
        },
        "par_classe": {c: dict(zip(("precision", "rappel", "f1"), v)) for c, v in par_classe(matrice).items()},
        "matrice": matrice,
        "erreurs": [{"id": i, "attendu": attendus[i]["categorie"], "predit": n["categorie"],
                     "refs_vp_fp_fn": n["refs"], "champs_faux": [c for c, ok in n["champs"].items() if not ok],
                     "urgence": None if n["urgence_ok"] else f"{attendus[i].get('urgence', 'normale')} → {n['urgence']}"}
                    for i, n in toutes if not n["categorie_ok"] or n["refs"][1] or n["refs"][2]
                    or not all(n["champs"].values()) or not n["urgence_ok"]],
    }


def afficher(rap: dict) -> None:
    m = rap["metriques"]
    print("\n".join(f"  {k:<24}{v:.3f}" for k, v in m.items()))
    print("\nMatrice de confusion (lignes : attendu, colonnes : prédit)")
    abr = {c: c[:6] for c in CATEGORIES}
    print(" " * 22 + "".join(f"{abr[c]:>8}" for c in CATEGORIES))
    for a, ligne in rap["matrice"].items():
        print(f"  {a:<20}" + "".join(f"{ligne[c]:>8}" for c in CATEGORIES))
    if not rap["erreurs"]:
        print("\nAucune erreur.")
        return
    regroupees: dict[str, list] = {}
    for e in rap["erreurs"]:  # une ligne par erreur distincte, avec le nombre d'essais concernés
        cle = json.dumps({k: v for k, v in e.items()}, sort_keys=True, ensure_ascii=False)
        regroupees.setdefault(cle, [e, 0])[1] += 1
    nb_mails = len({e["id"] for e in rap["erreurs"]})
    print(f"\n{nb_mails} e-mails avec au moins une erreur (catégorie, références, champs ou urgence). Les 15 premières :")
    for e, n in list(regroupees.values())[:15]:
        details = [f"refs vp/fp/fn {e['refs_vp_fp_fn']}"]
        if e["champs_faux"]:
            details.append("champs faux : " + ", ".join(e["champs_faux"]))
        if e["urgence"]:
            details.append(f"urgence {e['urgence']}")
        print(f"  {e['id']}  attendu {e['attendu']:<20} prédit {e['predit']:<20} {'  '.join(details)}"
              + (f"  (×{n} essais)" if n > 1 else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prompt", help="nom du fichier dans prompts/, sans .md")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test", "tous"])
    ap.add_argument("--essais", type=int, default=1, help="essais par e-mail, pour mesurer la variance (pass^k)")
    ap.add_argument("--paralleles", type=int, default=6)
    args = ap.parse_args()

    gabarit, modele = charger_prompt(args.prompt), depuis_env(args.fournisseur)
    empreinte = hashlib.sha256(gabarit.encode()).hexdigest()[:12]
    attendus, ids = annotations(), jeu(args.jeu)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier_cache = DOSSIER / "cache.jsonl"
    cache = {}
    if fichier_cache.exists():
        for ligne in fichier_cache.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e
    verrou, tarifs, couts = threading.Lock(), charger_tarifs(), []

    def un_essai(ident: str, essai: int) -> tuple[str, dict]:
        # la clé inclut le contenu de l'e-mail : si la boîte est régénérée, le cache ne ressert pas d'anciennes réponses
        version_mail = hashlib.sha256((MESSAGES / f"{ident}.eml").read_bytes()).hexdigest()[:8]
        cle = f"{empreinte}|{modele.modele}|{ident}|{version_mail}|{essai}"
        if cle in cache:
            return ident, noter(attendus[ident], Tri.model_validate(cache[cle]["tri"]))
        mail = charger(ident)
        traces = []
        completer = modele.completer

        def completer_trace(*a, **k):
            r = avec_relances(lambda: completer(*a, **k))
            traces.append(r)
            return r
        modele_trace = type("M", (), {"completer": staticmethod(completer_trace),
                                      "fournisseur": modele.fournisseur, "modele": modele.modele})()
        try:
            tri = trier(modele_trace, mail, gabarit)
        except Exception as e:  # échec : compté comme une erreur, mais jamais mis en cache
            print(f"  {ident} : échec ({type(e).__name__} : {str(e)[:120]})")
            with verrou:
                couts.extend(cout(r, tarifs) for r in traces)
            return ident, noter(attendus[ident], Tri(categorie="autre", urgence="normale"))
        with verrou:
            couts.extend(cout(r, tarifs) for r in traces)
            entree = {"cle": cle, "tri": tri.model_dump()}
            cache[cle] = entree
            with fichier_cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entree, ensure_ascii=False) + "\n")
        return ident, noter(attendus[ident], tri)

    notes: dict[str, list[dict]] = defaultdict(list)
    with ThreadPoolExecutor(args.paralleles) as pool:
        for ident, note in pool.map(lambda t: un_essai(*t), [(i, k) for i in ids for k in range(args.essais)]):
            notes[ident].append(note)

    rap = rapport(dict(notes), attendus)
    rap["contexte"] = {"prompt": args.prompt, "empreinte_prompt": empreinte, "fournisseur": args.fournisseur,
                       "modele": modele.modele, "jeu": args.jeu, "nb_emails": len(ids), "essais": args.essais,
                       "date": datetime.now().isoformat(timespec="seconds"),
                       "cout_eur": None if None in couts else round(sum(couts), 4)}
    (DOSSIER / f"rapport-{args.jeu}.json").write_text(json.dumps(rap, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prompt {args.prompt} ({empreinte}), {modele.modele}, jeu {args.jeu} : {len(ids)} e-mails × {args.essais}")
    afficher(rap)
    cout_txt = "inconnu (renseigne tarifs.yaml)" if None in couts else f"{sum(couts):.4f} €"
    print(f"\nCoût des appels de cette exécution : {cout_txt}")


if __name__ == "__main__":
    main()
