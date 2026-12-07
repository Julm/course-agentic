"""Recherche par vecteurs : des embeddings, une similarité cosinus, sans base de données. Fourni.

    emb = Embeddings.depuis_env()                  # bge-m3 servi par Ollama, par défaut
    index = IndexVectoriel(emb, [p.texte_indexe for p in passages])
    classement = index.chercher("cheville pour placo", k=5)      # [(rang du passage, similarité)]

Un embedding place un texte dans un espace où les textes de sens voisin sont proches : « placo »
y est près de « plaque de plâtre ». Il retrouve mal, en revanche, un code exact qu'il n'a jamais
vu. Pour 154 passages, un simple calcul en Python suffit ; une base vectorielle ne se justifie
qu'au-delà de quelques centaines de milliers.

Les vecteurs sont mis en cache dans runs/m07/vecteurs.jsonl, par modèle et par texte : indexer
une seconde fois ne coûte rien.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

CACHE = Path("runs/m07/vecteurs.jsonl")


class Embeddings:
    """Client de l'API d'embeddings compatible OpenAI (/v1/embeddings), dont Ollama."""

    def __init__(self, modele: str, url_base: str, cle_api: str = "", lot: int = 16) -> None:
        self.modele, self.url_base, self.cle_api, self.lot = modele, url_base.rstrip("/"), cle_api, lot
        self.client = httpx.Client(timeout=300)
        self.cache: dict[str, list[float]] = {}
        if CACHE.exists():
            for ligne in CACHE.read_text(encoding="utf-8").splitlines():
                e = json.loads(ligne)
                self.cache[e["cle"]] = e["vecteur"]

    @classmethod
    def depuis_env(cls) -> Embeddings:
        """EMBEDDINGS_MODEL et EMBEDDINGS_BASE_URL dans .env ; à défaut, bge-m3 sur le serveur local."""
        load_dotenv()
        base = os.environ.get("EMBEDDINGS_BASE_URL") or os.environ.get("OPEN_WEIGHTS_BASE_URL") or "http://localhost:11434/v1"
        return cls(os.environ.get("EMBEDDINGS_MODEL", "bge-m3"), base, os.environ.get("EMBEDDINGS_API_KEY", ""))

    def _cle(self, texte: str) -> str:
        return f"{self.modele}|{hashlib.sha256(texte.encode()).hexdigest()[:16]}"

    def vecteurs(self, textes: list[str]) -> list[list[float]]:
        manquants = [t for t in dict.fromkeys(textes) if self._cle(t) not in self.cache]
        for debut in range(0, len(manquants), self.lot):
            lot = manquants[debut:debut + self.lot]
            entetes = {"Authorization": f"Bearer {self.cle_api}"} if self.cle_api else {}
            r = self.client.post(f"{self.url_base}/embeddings", json={"model": self.modele, "input": lot}, headers=entetes)
            if r.status_code >= 400:
                raise RuntimeError(f"Embeddings : HTTP {r.status_code} : {r.text[:300]}. Le modèle {self.modele} est-il "
                                   f"installé (ollama pull {self.modele}) ?")
            donnees = sorted(r.json()["data"], key=lambda d: d["index"])
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with CACHE.open("a", encoding="utf-8") as f:
                for texte, d in zip(lot, donnees):
                    self.cache[self._cle(texte)] = d["embedding"]
                    f.write(json.dumps({"cle": self._cle(texte), "vecteur": d["embedding"]}) + "\n")
        return [self.cache[self._cle(t)] for t in textes]


def normer(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class IndexVectoriel:
    def __init__(self, embeddings, textes: list[str]) -> None:
        self.embeddings = embeddings
        self.vecteurs = [normer(v) for v in embeddings.vecteurs(textes)]

    def chercher(self, question: str, k: int = 10) -> list[tuple[int, float]]:
        q = normer(self.embeddings.vecteurs([question])[0])
        scores = [(i, sum(a * b for a, b in zip(q, v))) for i, v in enumerate(self.vecteurs)]
        return sorted(scores, key=lambda s: -s[1])[:k]
