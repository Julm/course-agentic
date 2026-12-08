"""Mesure la récupération et les réponses sur la documentation de Brenor. Fourni.

    # récupération seule : rapide, sans appel au modèle (sauf pour hybride_rerank)
    uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --fournisseur open_weights
    uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --sans-contexte --fournisseur open_weights
    # réponses : récupérer, puis répondre en citant (un appel par question, deux avec le reclassement)
    uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py reponses --strategie hybride --fournisseur open_weights
    # l'agent qui cherche lui-même
    uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py agentique --fournisseur open_weights
    # la stratégie choisie pour Relais v2 (STRATEGIE_RELAIS), mesure finale sur le jeu test
    uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py relais --jeu test --fournisseur open_weights

Jeu dev : 17 questions ; jeu test : 17 questions. Le modèle d'embeddings se règle dans .env
(EMBEDDINGS_MODEL, bge-m3 par défaut ; ollama pull bge-m3).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 06)
import httpx
from agentique import chercher_et_repondre
from evaluation import charger_questions, juste, rang_utile
from llm import depuis_env
from mesure import ModeleCompte
from recherche import K_RELAIS, STRATEGIE_RELAIS, STRATEGIES, Recherche
from repondre import repondre

ICI = Path(__file__).resolve().parent
DOSSIER = Path("runs/m07")


def empreinte(*noms: str) -> str:
    h = hashlib.sha256()
    for nom in noms:
        h.update((ICI / nom).read_bytes())
    return h.hexdigest()[:12]


def taux(valeurs: list[bool]) -> float:
    return sum(valeurs) / len(valeurs) if valeurs else 0.0


def recuperation(args, modele) -> None:
    questions = charger_questions(args.jeu)
    strategies = args.strategies.split(",") if args.strategies else [s for s in STRATEGIES if s != "hybride_rerank" or modele]
    rapport = {"contexte": {"jeu": args.jeu, "contexte_passages": not args.sans_contexte, "date": datetime.now().astimezone().isoformat(timespec="seconds"),
                            "modele": getattr(modele, "modele", None)}, "strategies": {}}
    print(f"Récupération, jeu {args.jeu} ({len(questions)} questions), passages {'sans' if args.sans_contexte else 'avec'} contexte\n")
    print(f"  {'':<16}{'rappel@1':>9}{'rappel@5':>9}{'MRR@10':>8}   par type (rappel@5)")
    for s in strategies:
        compte = ModeleCompte(modele) if modele else None
        r = Recherche(s, contexte=not args.sans_contexte, modele=compte)
        details = []
        for q in questions:
            sources = [p.source for p in r.chercher(q["question"], k=10)]
            details.append({"id": q["id"], "type": q["type"], "rang": rang_utile(q, sources), "sources": sources[:5]})
        rangs = [d["rang"] for d in details]
        par_type = defaultdict(list)
        for d in details:
            par_type[d["type"]].append(d["rang"] is not None and d["rang"] <= 5)
        m = {"rappel@1": taux([x == 1 for x in rangs]), "rappel@5": taux([x is not None and x <= 5 for x in rangs]),
             "mrr@10": sum(1 / x for x in rangs if x) / len(rangs), "par_type": {k: taux(v) for k, v in sorted(par_type.items())},
             "appels_modele": compte.appels if compte else 0, "details": details}
        rapport["strategies"][s] = m
        print(f"  {s:<16}{m['rappel@1']:>9.2f}{m['rappel@5']:>9.2f}{m['mrr@10']:>8.2f}   "
              + "  ".join(f"{k} {v:.2f}" for k, v in m["par_type"].items()))
    nom = f"recuperation-{args.jeu}{'-sans-contexte' if args.sans_contexte else ''}.json"
    DOSSIER.mkdir(parents=True, exist_ok=True)
    (DOSSIER / nom).write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nQuestions manquées (aucune bonne section dans les 5 premiers passages)")
    for s, m in rapport["strategies"].items():
        rates = [d["id"] for d in m["details"] if d["rang"] is None or d["rang"] > 5]
        print(f"  {s:<16}{', '.join(rates) or 'aucune'}")


def reponses(args, modele, mode: str) -> None:
    questions = charger_questions(args.jeu)
    if args.questions:
        questions = [q for q in questions if q["id"] in args.questions.split(",")]
    strategie = STRATEGIE_RELAIS if mode == "relais" else (args.strategie if mode == "reponses" else "agentique")
    if strategie not in (*STRATEGIES, "agentique"):
        raise SystemExit("TODO 4 : choisis STRATEGIE_RELAIS dans recherche.py (une des stratégies, ou \"agentique\").")
    k = K_RELAIS if mode == "relais" else args.k
    fichiers = ["evaluation.py", "repondre.py", "prompts/repondre.md", "corpus.py", "recherche.py", "lexical.py",
                "hybride.py", "vecteurs.py"] if strategie != "agentique" else ["evaluation.py", "agentique.py", "prompts/agentique.md"]
    emp = f"{strategie}|k{k}|{empreinte(*fichiers)}"
    cache_f = DOSSIER / "cache.jsonl"
    cache = {}
    if cache_f.exists():
        for ligne in cache_f.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e["note"]
    recherche = None
    notes = []
    for q in questions:
        cle = f"{emp}|{modele.modele}|{q['id']}|{hashlib.sha256(q['question'].encode()).hexdigest()[:8]}"
        if cle in cache:   # la réponse vient du cache, la note est recalculée : corriger un attendu ne coûte rien
            note = cache[cle]
            notes.append(note | {"juste": juste(q, note["reponse"]), "fidele": any(s in q["sources"] for s in note["cites"])})
            continue
        compte = ModeleCompte(modele)
        try:
            if strategie == "agentique":
                texte, cites, ex = chercher_et_repondre(modele, q["question"])
                lus, appels, tokens, latence = cites, len(ex.etapes), ex.tokens_entree + ex.tokens_sortie, ex.latence_ms
            else:
                recherche = recherche or Recherche(strategie, modele=compte)
                recherche.modele = compte
                passages = recherche.chercher(q["question"], k=k)
                texte, cites = repondre(compte, q["question"], passages)
                lus, appels, tokens, latence = [p.source for p in passages], compte.appels, \
                    compte.tokens_entree + compte.tokens_sortie, compte.latence_ms
        except httpx.HTTPError as e:
            print(f"  {q['id']} : échec ({type(e).__name__})")
            continue
        note = {"id": q["id"], "type": q["type"], "juste": juste(q, texte), "fidele": any(s in q["sources"] for s in cites),
                "recupere": rang_utile(q, lus) is not None, "reponse": texte, "cites": cites, "appels": appels,
                "tokens": tokens, "latence_ms": round(latence)}
        notes.append(note)
        DOSSIER.mkdir(parents=True, exist_ok=True)
        with cache_f.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        print(f"  {q['id']} ({q['type']}) : {'juste' if note['juste'] else 'faux'}, "
              f"{'source citée' if note['fidele'] else 'sans bonne source'}, {appels} appel(s), {latence / 1000:.0f} s", flush=True)
    par_type = defaultdict(list)
    for n in notes:
        par_type[n["type"]].append(n["juste"])
    m = {"exactitude": taux([n["juste"] for n in notes]), "fidelite": taux([n["fidele"] for n in notes]),
         "recuperation": taux([n["recupere"] for n in notes]),
         "appels_par_question": sum(n["appels"] for n in notes) / max(1, len(notes)),
         "tokens_par_question": sum(n["tokens"] for n in notes) / max(1, len(notes)),
         "latence_par_question_s": sum(n["latence_ms"] for n in notes) / max(1, len(notes)) / 1000}
    rapport = {"metriques": m, "par_type": {k: taux(v) for k, v in sorted(par_type.items())}, "questions": notes,
               "contexte": {"prompt": strategie, "strategie": strategie, "k": k, "mode": mode, "modele": modele.modele,
                            "jeu": args.jeu, "essais": 1, "nb_questions": len(notes),
                            "date": datetime.now().astimezone().isoformat(timespec="seconds")}}
    nom = f"rapport-relais-{args.jeu}" if mode == "relais" else f"rapport-reponses-{strategie}-{args.jeu}"
    nom += "-partiel.json" if args.questions else ".json"   # un rapport partiel ne remplace pas le rapport complet
    (DOSSIER / nom).write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{mode} : stratégie {strategie}{f', {k} passages' if strategie != 'agentique' else ''}, {modele.modele}, "
          f"jeu {args.jeu}, {len(notes)} questions")
    for cle, v in m.items():
        print(f"  {cle:<24}{v:.2f}" if v < 10 else f"  {cle:<24}{v:.0f}")
    print("  par type : " + "  ".join(f"{k} {v:.2f}" for k, v in rapport["par_type"].items()))
    faux = [n for n in notes if not n["juste"]]
    if faux:
        print("\nRéponses fausses")
        for n in faux:
            print(f"  {n['id']} : {n['reponse'][:150]}")
    print("\nLa notation cherche des mots : relis aussi quelques réponses « justes » dans le rapport.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["recuperation", "reponses", "agentique", "relais"])
    ap.add_argument("--strategie", default="hybride", choices=list(STRATEGIES))
    ap.add_argument("--strategies", help="pour recuperation : liste, par exemple lexical,vecteurs")
    ap.add_argument("--k", type=int, default=5, help="passages donnés au modèle")
    ap.add_argument("--sans-contexte", action="store_true", help="indexer les passages sans leur ligne de contexte")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test", "tous"])
    ap.add_argument("--questions", help="seulement certaines questions, par exemple r01,r14 (rapport partiel)")
    args = ap.parse_args()
    modele = depuis_env(args.fournisseur)
    if hasattr(modele, "client"):
        modele.client = httpx.Client(timeout=900)
    if args.mode == "recuperation":
        recuperation(args, modele)
    else:
        reponses(args, modele, args.mode)


if __name__ == "__main__":
    main()
