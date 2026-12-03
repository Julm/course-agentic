"""Évalue un jeu de descriptions d'outils sur 41 demandes de l'équipe de Brenor. Fourni.

    uv run python modules/m03-tool-use/lab/evaluer.py v1 --fournisseur open_weights --paralleles 1
    uv run python modules/m03-tool-use/lab/evaluer.py v2 --fournisseur open_weights --jeu test --essais 3 --paralleles 1

Pour chaque question : le modèle a-t-il appelé les bons outils, avec les bons arguments, et sa
réponse finale contient-elle la bonne information ? Seules les descriptions changent d'une
version à l'autre : la consigne système (systeme.md) et le code restent fixes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1] / "m01-le-llm-comme-composant" / "lab"))  # llm.py du module 01

from llm import depuis_env  # noqa: E402
from outils import AppelOutil, OutilsBrenor, definitions, normaliser  # noqa: E402
from tour_outils import Tour, un_tour  # noqa: E402

from brenor.erp import connecter  # noqa: E402

QUESTIONS = ICI.parent / "evals" / "questions.jsonl"
DOSSIER = Path("runs/m03")


def charger_questions() -> list[dict]:
    return [json.loads(ligne) for ligne in QUESTIONS.read_text(encoding="utf-8").splitlines() if ligne]


def jeu(nom: str) -> list[dict]:
    """Découpage stratifié et stable : dans chaque intention, la 1re, la 4e… question vont au jeu de test."""
    par_intention = defaultdict(list)
    for q in charger_questions():
        par_intention[q["intention"]].append(q)
    test = {q["id"] for qs in par_intention.values() for k, q in enumerate(qs) if k % 3 == 0}
    tous = charger_questions()
    return {"dev": [q for q in tous if q["id"] not in test], "test": [q for q in tous if q["id"] in test],
            "tous": tous}[nom]


def nombres(texte: str) -> list[float]:
    """Tous les nombres d'un texte, en acceptant 1 234,56 / 1234.56 / 1 234,56 €."""
    vus = []
    for m in re.finditer(r"\d[\d\s  ]*(?:[.,]\d+)?", texte):
        brut = re.sub(r"[\s  ]", "", m.group()).replace(",", ".")
        try:
            vus.append(float(brut))
        except ValueError:
            pass
    return vus


def trouve(attendu: dict, texte: str) -> bool:
    if attendu["type"] == "nombre":
        v = attendu["valeur"]
        return any(abs(n - v) < 0.011 or (v >= 100 and abs(n - round(v)) < 0.5 and n == round(n)) for n in nombres(texte))
    return normaliser(attendu["valeur"]) in normaliser(texte)


def appel_conforme(contrainte: dict, appel: AppelOutil) -> bool:
    if appel.nom != contrainte["outil"]:
        return False
    for cle, val in contrainte.get("egal", {}).items():
        if str(appel.arguments.get(cle, "")).strip().lower() != str(val).lower():
            return False
    for cle, val in contrainte.get("contient", {}).items():
        if normaliser(str(val)) not in normaliser(str(appel.arguments.get(cle, ""))):
            return False
    return True


def noter(q: dict, tour: Tour) -> dict:
    noms = {a.nom for a in tour.appels}
    texte = tour.texte or ""
    reponse_ok = all(trouve(a, texte) for a in q["attendu_tous"]) and \
        (not q["attendu_un_de"] or any(trouve(a, texte) for a in q["attendu_un_de"]))
    requis, permis = set(q["outils"]), set(q["outils"]) | set(q.get("outils_autorises", []))
    return {"outils_ok": requis <= noms <= permis,  # les outils requis, et rien d'autre que les outils permis
            "arguments_ok": all(any(appel_conforme(c, a) for a in tour.appels) for c in q["args"]),
            "reponse_ok": reponse_ok, "nb_appels": len(tour.appels),
            "erreurs_outil": sum(r.erreur for r in tour.resultats), "redemande": tour.redemande_outils,
            "appels": [{"nom": a.nom, "arguments": a.arguments} for a in tour.appels], "texte": texte[:300]}


def rapport(notes: dict[str, list[dict]], questions: dict[str, dict]) -> dict:
    toutes = [(i, n) for i, essais in notes.items() for n in essais]
    taux = lambda cle: sum(n[cle] for _, n in toutes) / len(toutes)  # noqa: E731
    par_intention = defaultdict(list)
    for i, n in toutes:
        par_intention[questions[i]["intention"]].append(n["outils_ok"] and n["arguments_ok"] and n["reponse_ok"])
    return {
        "metriques": {
            "outils_exactitude": taux("outils_ok"), "arguments_exactitude": taux("arguments_ok"),
            "reponse_exactitude": taux("reponse_ok"),
            "reussite_pass_k": sum(all(n["outils_ok"] and n["arguments_ok"] and n["reponse_ok"] for n in e)
                                   for e in notes.values()) / len(notes),
            "appels_par_question": taux("nb_appels"), "erreurs_outil_par_question": taux("erreurs_outil"),
            "redemande_taux": taux("redemande"),
        },
        "par_intention": {k: sum(v) / len(v) for k, v in sorted(par_intention.items())},
        "erreurs": [{"id": i, "question": questions[i]["question"], "attendu_outils": questions[i]["outils"],
                     **{k: n[k] for k in ("outils_ok", "arguments_ok", "reponse_ok", "appels", "texte")}}
                    for i, n in toutes if not (n["outils_ok"] and n["arguments_ok"] and n["reponse_ok"])],
    }


def afficher(rap: dict) -> None:
    print("\n".join(f"  {k:<28}{v:.3f}" for k, v in rap["metriques"].items()))
    print("\nRéussite complète par intention")
    print("\n".join(f"  {k:<24}{v:.2f}" for k, v in rap["par_intention"].items()))
    vues = set()
    erreurs = [e for e in rap["erreurs"] if not (e["id"] in vues or vues.add(e["id"]))]
    if not erreurs:
        print("\nAucune erreur.")
        return
    print(f"\n{len(erreurs)} questions en erreur. Les 10 premières :")
    for e in erreurs[:10]:
        faux = [k.removesuffix("_ok") for k in ("outils_ok", "arguments_ok", "reponse_ok") if not e[k]]
        appels = ", ".join(f"{a['nom']}({json.dumps(a['arguments'], ensure_ascii=False)})" for a in e["appels"]) or "aucun"
        print(f"  {e['id']}  {e['question'][:70]}\n        faux : {', '.join(faux)} ; appels : {appels[:160]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("version", help="fichier de descriptions/ sans .yaml, par exemple v2")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test", "tous"])
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--paralleles", type=int, default=4)
    args = ap.parse_args()

    defs, modele = definitions(args.version), depuis_env(args.fournisseur)
    systeme = (ICI / "systeme.md").read_text(encoding="utf-8")
    empreinte = hashlib.sha256(json.dumps(defs, sort_keys=True).encode() + systeme.encode()).hexdigest()[:12]
    questions = {q["id"]: q for q in charger_questions()}
    choix = jeu(args.jeu)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier_cache = DOSSIER / "cache.jsonl"
    cache = {}
    if fichier_cache.exists():
        for ligne in fichier_cache.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e["note"]
    verrou = threading.Lock()

    def un_essai(q: dict, essai: int) -> tuple[str, dict]:
        cle = f"{empreinte}|{modele.modele}|{q['id']}|{hashlib.sha256(q['question'].encode()).hexdigest()[:8]}|{essai}"
        if cle in cache:
            return q["id"], cache[cle]
        boite = OutilsBrenor(connecter())  # une boîte neuve par question : les tâches repartent de T-0001
        try:
            tour = un_tour(modele, q["question"], defs, boite.executer, systeme)
        except Exception as e:  # échec d'appel : compté comme une erreur, jamais mis en cache
            print(f"  {q['id']} : échec ({type(e).__name__} : {str(e)[:120]})")
            return q["id"], noter(q, Tour(texte=""))
        note = noter(q, tour)
        with verrou:
            cache[cle] = note
            with fichier_cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        return q["id"], note

    notes: dict[str, list[dict]] = defaultdict(list)
    with ThreadPoolExecutor(args.paralleles) as pool:
        for ident, note in pool.map(lambda t: un_essai(*t), [(q, k) for q in choix for k in range(args.essais)]):
            notes[ident].append(note)
    rap = rapport(dict(notes), questions)
    rap["contexte"] = {"prompt": f"descriptions/{args.version}", "empreinte": empreinte, "fournisseur": args.fournisseur,
                       "modele": modele.modele, "jeu": args.jeu, "nb_questions": len(choix), "essais": args.essais,
                       "date": datetime.now().isoformat(timespec="seconds")}
    (DOSSIER / f"rapport-{args.jeu}.json").write_text(json.dumps(rap, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Descriptions {args.version} ({empreinte}), {modele.modele}, jeu {args.jeu} : {len(choix)} questions × {args.essais}")
    afficher(rap)


if __name__ == "__main__":
    main()
