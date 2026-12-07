"""Recherche hybride : fusionner des classements, puis faire relire les meilleurs par le modèle.

La fusion par les rangs (Reciprocal Rank Fusion) ne compare pas des scores incomparables (un
score BM25 et une similarité cosinus n'ont pas la même échelle) : elle ne regarde que les rangs.
"""
from __future__ import annotations

import json
import re

from llm import _extraire_json


def fusion_rrf(classements: list[list[int]], k: int = 60) -> list[int]:
    """Fusionne plusieurs classements de passages (des listes de rangs de passages, du meilleur au moins bon).

    Chaque passage reçoit la somme, sur les classements où il figure, de 1 / (k + position),
    la position comptant à partir de 1. Renvoie les passages par score décroissant ; à score égal,
    le passage vu le plus tôt dans les classements passe devant (tri stable).
    """
    # TODO 3 : un dictionnaire passage -> score, puis un tri par score décroissant.
    raise NotImplementedError("TODO 3 : fusion_rrf")


def reclasser(modele, question: str, candidats: list[tuple[int, str]], garder: int = 5) -> list[int]:
    """Le modèle relit les candidats (rang, texte) et donne les plus utiles, dans l'ordre. Fourni.

    Un appel au modèle par question. Un candidat oublié par le modèle repasse derrière, dans
    l'ordre d'origine : le reclassement ne perd jamais un passage.
    """
    liste = "\n\n".join(f"[{n}] {texte[:500]}" for n, (_, texte) in enumerate(candidats, 1))
    consigne = (f"Question : {question}\n\nVoici des extraits numérotés de la documentation de Brenor. Classe les "
                f"{garder} extraits les plus utiles pour répondre à la question, du plus utile au moins utile. "
                f"Réponds uniquement par un objet JSON : {{\"ordre\": [3, 1, ...]}}.\n\n{liste}")
    r = modele.completer([{"role": "user", "content": consigne}], max_tokens=80, temperature=0)
    try:
        ordre = [int(n) for n in json.loads(_extraire_json(r.texte)).get("ordre", [])]
    except (ValueError, AttributeError, TypeError):
        ordre = [int(n) for n in re.findall(r"\d+", r.texte)]
    choisis = [candidats[n - 1][0] for n in dict.fromkeys(ordre) if 1 <= n <= len(candidats)]
    return choisis + [i for i, _ in candidats if i not in choisis]
