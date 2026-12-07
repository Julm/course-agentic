"""Les questions du module et leur notation. Fourni.

Récupération : à quel rang arrive le premier passage d'une section qui contient la réponse
(recall@k, MRR). Réponse : contient-elle ce qui est attendu (exactitude), et cite-t-elle au
moins une bonne section (fidélité) ?
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

QUESTIONS = Path(__file__).resolve().parents[1] / "evals" / "questions.jsonl"


def charger_questions(jeu: str = "tous") -> list[dict]:
    qs = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l]
    return qs if jeu == "tous" else [q for q in qs if q["jeu"] == jeu]


def normaliser(texte: str) -> str:
    t = unicodedata.normalize("NFD", str(texte).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join("".join(c if c.isalnum() or c == "/" else " " for c in t).split())


def nombres(texte: str) -> list[float]:
    vus = []
    for m in re.finditer(r"\d[\d\s  ]*(?:[.,]\d+)?", str(texte)):
        try:
            vus.append(float(re.sub(r"[\s  ]", "", m.group()).replace(",", ".")))
        except ValueError:
            pass
    return vus


def trouve(attendu: dict, texte: str) -> bool:
    if attendu["type"] == "nombre":
        return any(abs(n - attendu["valeur"]) < 0.011 for n in nombres(texte))
    return f" {normaliser(attendu['valeur'])} " in f" {normaliser(texte)} "


def juste(q: dict, reponse: str) -> bool:
    return all(trouve(a, reponse) for a in q["attendu_tous"]) and \
        (not q["attendu_un_de"] or any(trouve(a, reponse) for a in q["attendu_un_de"]))


def rang_utile(q: dict, sources: list[str]) -> int | None:
    """Le rang (à partir de 1) de la première source qui contient la réponse, ou None."""
    return next((k for k, s in enumerate(sources, 1) if s in q["sources"]), None)
