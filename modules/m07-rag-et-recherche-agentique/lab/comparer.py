"""Compare les stratégies mesurées : le tableau de ton verdict. Fourni.

    uv run python modules/m07-rag-et-recherche-agentique/lab/comparer.py
    uv run python modules/m07-rag-et-recherche-agentique/lab/comparer.py --jeu test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

STRATEGIES = ["lexical", "vecteurs", "hybride", "hybride_rerank", "agentique"]
COLONNES = [("exactitude", "exact."), ("fidelite", "fidèle"), ("recuperation", "trouvé"),
            ("appels_par_question", "appels"), ("tokens_par_question", "tokens"), ("latence_par_question_s", "s/quest.")]


def cellule(v) -> str:
    return "—" if v is None else f"{v:.0f}" if v >= 10 else f"{v:.2f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeu", default="dev", choices=["dev", "test"])
    args = ap.parse_args()
    dossier = Path("runs/m07")
    rec = dossier / f"recuperation-{args.jeu}.json"
    if rec.exists():
        r = json.loads(rec.read_text(encoding="utf-8"))
        sans = dossier / f"recuperation-{args.jeu}-sans-contexte.json"
        r_sans = json.loads(sans.read_text(encoding="utf-8"))["strategies"] if sans.exists() else {}
        print(f"Récupération, jeu {args.jeu} (rappel@5 ; entre parenthèses, passages sans ligne de contexte)\n")
        for s, m in r["strategies"].items():
            autre = f" ({r_sans[s]['rappel@5']:.2f})" if s in r_sans else ""
            print(f"  {s:<16}rappel@1 {m['rappel@1']:.2f}   rappel@5 {m['rappel@5']:.2f}{autre}   MRR {m['mrr@10']:.2f}")
        print()
    rapports = {s: json.loads(p.read_text(encoding="utf-8")) for s in STRATEGIES
                if (p := dossier / f"rapport-reponses-{s}-{args.jeu}.json").exists()}
    if (p := dossier / f"rapport-relais-{args.jeu}.json").exists():
        rapports["relais (choix)"] = json.loads(p.read_text(encoding="utf-8"))
    if not rapports:
        raise SystemExit("Aucun rapport de réponses : lance d'abord mesurer.py reponses (voir le README).")
    types = sorted({t for r in rapports.values() for t in r["par_type"]})
    print(f"Réponses, jeu {args.jeu}\n")
    print(f"  {'':<16}" + "".join(f"{t:>10}" for _, t in COLONNES) + "".join(f"{t:>11}" for t in types))
    for s, r in rapports.items():
        print(f"  {s:<16}" + "".join(f"{cellule(r['metriques'].get(c)):>10}" for c, _ in COLONNES)
              + "".join(f"{cellule(r['par_type'].get(t)):>11}" for t in types))
    print()
    for s, r in rapports.items():
        c = r["contexte"]
        print(f"  {s} : {c['strategie']}, {c['modele']}, {c['nb_questions']} questions, {c['essais']} essai, {c['date'][:10]}")
    print("\n« trouvé » = une bonne section figure parmi les passages donnés (ou cités, pour l'agent) ; "
          "« fidèle » = la réponse cite une bonne section ; colonnes par type = exactitude.")


if __name__ == "__main__":
    main()
