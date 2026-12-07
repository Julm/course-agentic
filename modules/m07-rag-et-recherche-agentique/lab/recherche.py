"""Les stratégies de récupération, derrière une même interface.

    r = Recherche("hybride")
    for p in r.chercher("quelle cheville pour du placo ?", k=5):
        print(p.source)

    lexical          BM25 seul
    vecteurs         embeddings et similarité cosinus seuls
    hybride          fusion RRF des 20 premiers de chaque
    hybride_rerank   hybride, puis le modèle relit les 15 premiers et en garde l'ordre (un appel)
"""
from __future__ import annotations

from corpus import Passage, tous_les_passages
from hybride import fusion_rrf, reclasser
from lexical import BM25
from vecteurs import Embeddings, IndexVectoriel

STRATEGIES = ("lexical", "vecteurs", "hybride", "hybride_rerank")

# TODO 4 : la recherche de Relais v2. Une des STRATEGIES, ou "agentique" (agentique.py), et le
# nombre de passages donnés au modèle. À choisir sur tes mesures du jeu dev (mesurer.py
# recuperation, reponses, agentique ; comparer.py), à justifier dans notes/m07.md. C'est ce
# choix que mesure « mesurer.py relais --jeu test » et que valide « python -m evals m07 ».
STRATEGIE_RELAIS = None
K_RELAIS = 5


class Recherche:
    def __init__(self, strategie: str, contexte: bool = True, modele=None, embeddings=None) -> None:
        if strategie not in STRATEGIES:
            raise ValueError(f"Stratégie inconnue : {strategie}. Choix : {', '.join(STRATEGIES)}")
        if strategie == "hybride_rerank" and modele is None:
            raise ValueError("hybride_rerank demande un modèle pour reclasser")
        self.strategie, self.modele = strategie, modele
        self.passages: list[Passage] = tous_les_passages(contexte)
        textes = [p.texte_indexe for p in self.passages]
        self.bm25 = BM25(textes) if strategie != "vecteurs" else None
        self.vecteurs = IndexVectoriel(embeddings or Embeddings.depuis_env(), textes) if strategie != "lexical" else None

    def rangs(self, question: str, k: int = 10) -> list[int]:
        if self.strategie == "lexical":
            return [i for i, _ in self.bm25.chercher(question, k)]
        if self.strategie == "vecteurs":
            return [i for i, _ in self.vecteurs.chercher(question, k)]
        fusion = fusion_rrf([[i for i, _ in self.bm25.chercher(question, 20)],
                             [i for i, _ in self.vecteurs.chercher(question, 20)]])
        if self.strategie == "hybride":
            return fusion[:k]
        candidats = [(i, self.passages[i].texte_indexe) for i in fusion[:15]]
        return reclasser(self.modele, question, candidats, garder=min(k, 5))[:k]

    def chercher(self, question: str, k: int = 5) -> list[Passage]:
        return [self.passages[i] for i in self.rangs(question, k)]
