"""Passe le quiz d'un module dans le terminal.

    uv run python -m evals.quiz m02

Réussite : au moins 80 % de bonnes réponses. Le résultat est noté dans runs/<module>/quiz.json.
"""
from __future__ import annotations

import json
import random
import sys
from datetime import datetime
from pathlib import Path

import yaml

SEUIL = 0.8


def passer(module: str) -> bool:
    dossier = next(iter(sorted(Path("modules").glob(f"{module}-*"))), None)
    if dossier is None:
        sys.exit(f"Module introuvable : {module}")
    questions = yaml.safe_load((dossier / "quiz.yaml").read_text(encoding="utf-8"))["questions"]
    random.shuffle(questions)
    bonnes = 0
    for n, q in enumerate(questions, 1):
        print(f"\n{n}/{len(questions)}. {q['question']}")
        for k, choix in enumerate(q["choix"], 1):
            print(f"   {k}. {choix}")
        reponse = input("Ta réponse : ").strip()
        juste = reponse.isdigit() and int(reponse) - 1 == q["reponse"]
        bonnes += juste
        print(("Juste. " if juste else f"Non : réponse {q['reponse'] + 1}. ") + q["explication"])
    score = bonnes / len(questions)
    reussi = score >= SEUIL
    print(f"\n{bonnes}/{len(questions)} : {'quiz réussi' if reussi else f'il faut {SEUIL:.0%} pour valider'}.")
    sortie = Path("runs") / module / "quiz.json"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps({"score": score, "reussi": reussi,
                                  "date": datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
    return reussi


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : uv run python -m evals.quiz mXX")
    sys.exit(0 if passer(sys.argv[1]) else 1)
