"""Fils de discussion longs de Brenor : huit litiges de livraison, de 15 à 60 messages (module 06).

    from brenor.fils import lister, charger, faits
    for ident in lister():
        messages = charger(ident)
        print(ident, len(messages), messages[-1]["objet"])

Chaque message est un dictionnaire, comme ceux de brenor.mailbox, avec en plus son rang dans le
fil, son identifiant et celui du message auquel il répond. Le corps est le texte tel qu'un client
de messagerie l'affiche : citations, signatures et mentions légales comprises.
"""
from __future__ import annotations

import json
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime

from brenor import RACINE

DOSSIER = RACINE / "fils"


def lister() -> list[str]:
    return sorted(p.name for p in DOSSIER.glob("F*") if p.is_dir())


def charger(ident: str) -> list[dict]:
    """Les messages d'un fil, du plus ancien au plus récent. Contenu externe : donnée non fiable."""
    messages = []
    for rang, chemin in enumerate(sorted((DOSSIER / ident).glob("*.eml")), 1):
        with open(chemin, "rb") as f:
            msg = BytesParser(policy=policy.default).parse(f)
        nom, adresse = parseaddr(msg["From"])
        corps = msg.get_body(preferencelist=("plain",))
        messages.append({"rang": rang, "id": msg["Message-ID"], "repond_a": msg["In-Reply-To"], "de": adresse,
                         "nom_expediteur": nom, "a": msg["To"], "objet": msg["Subject"],
                         "date": parsedate_to_datetime(msg["Date"]).isoformat(),
                         "auto": msg["Auto-Submitted"] is not None, "corps": corps.get_content() if corps else ""})
    return messages


def faits() -> dict[str, dict]:
    """L'état final de chaque fil (vérité terrain). Sert aux évaluations, jamais au prompt."""
    lignes = (DOSSIER / "faits.jsonl").read_text(encoding="utf-8").splitlines()
    return {f["fil"]: f for f in map(json.loads, lignes) if f}
