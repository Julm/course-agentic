"""Historique de la boîte de Brenor sur deux mois : des histoires de clients (module 08).

    from brenor.historique import episodes, attendus
    for mail in episodes("dev"):
        print(mail["date"][:10], mail["histoire"], mail["objet"])

Chaque e-mail a la forme de ceux de brenor.mailbox (de, nom_expediteur, objet, date, corps, pieces),
plus son histoire et son jeu (dev ou test). Les e-mails sont triés par date. Le contenu vient de
l'extérieur : c'est une donnée non fiable. Les attendus servent à noter : jamais dans un prompt.
"""
from __future__ import annotations

import json

from brenor import RACINE

DOSSIER = RACINE / "historique"


def _lire(nom: str) -> list[dict]:
    return [json.loads(ligne) for ligne in (DOSSIER / nom).read_text(encoding="utf-8").splitlines() if ligne]


def episodes(jeu: str = "tous") -> list[dict]:
    return [e for e in _lire("episodes.jsonl") if jeu == "tous" or e["jeu"] == jeu]


def attendus(jeu: str = "tous") -> list[dict]:
    return [a for a in _lire("attendus.jsonl") if jeu == "tous" or a["jeu"] == jeu]
