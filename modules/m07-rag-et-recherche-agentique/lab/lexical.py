"""Recherche lexicale BM25 : les passages qui contiennent les mots de la question, pondérés.

    index = BM25([p.texte_indexe for p in passages])
    classement = index.chercher("délai pour signaler un manquant", k=5)   # [(rang du passage, score)]

BM25 récompense un mot présent dans le passage, d'autant plus qu'il est rare dans le corpus
(idf), avec un rendement décroissant quand il se répète (k1) et une correction pour la longueur
du passage (b). Il trouve à coup sûr un code exact (ELE-12546, FFP3, 26x34) ; il ne sait rien
des synonymes (« placo » et « plaque de plâtre » ne partagent aucun mot).
"""
from __future__ import annotations

import math
import unicodedata
from collections import Counter

MOTS_VIDES = set("""a au aux avec ce ces cette dans de des du elle en est et il ils je la le les leur lui ma mais me
mes mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sur ta te tes ton tu un une vos votre vous
y d l c s n j m t qu est ont sont été être faut peut quel quelle quels quelles quoi comment combien""".split())  # noqa: SIM905


def tokeniser(texte: str) -> list[str]:
    """Minuscules, sans accents, découpé sur tout ce qui n'est ni lettre ni chiffre, sans mots vides."""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c if c.isalnum() else " " for c in t if unicodedata.category(c) != "Mn")
    return [m for m in t.split() if m not in MOTS_VIDES]


class BM25:
    def __init__(self, textes: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.docs = [Counter(tokeniser(t)) for t in textes]
        self.longueurs = [sum(c.values()) for c in self.docs]
        self.longueur_moyenne = sum(self.longueurs) / len(self.longueurs)
        n = len(self.docs)
        frequences = Counter(m for c in self.docs for m in c)          # nombre de passages contenant chaque mot
        self.idf = {m: math.log(1 + (n - f + 0.5) / (f + 0.5)) for m, f in frequences.items()}

    def score(self, requete: list[str], i: int) -> float:
        """Le score BM25 du passage i pour une requête déjà tokenisée.

        Somme, sur les mots distincts de la requête présents dans le passage, de
            idf(m) × tf × (k1 + 1) / (tf + k1 × (1 − b + b × longueur / longueur_moyenne))
        où tf est le nombre d'occurrences du mot dans le passage. Un mot absent du corpus compte 0.
        """
        # TODO 1 : self.docs[i] compte les mots du passage, self.longueurs[i] sa longueur,
        # self.idf l'idf de chaque mot du corpus.
        raise NotImplementedError("TODO 1 : BM25.score")

    def chercher(self, question: str, k: int = 10) -> list[tuple[int, float]]:
        requete = tokeniser(question)
        scores = [(i, self.score(requete, i)) for i in range(len(self.docs))]
        return sorted([s for s in scores if s[1] > 0], key=lambda s: -s[1])[:k]
