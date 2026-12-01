"""Boîte de réception partagée de Brenor : lecture des e-mails et de leurs pièces jointes.

    from brenor.mailbox import lister, charger, annotations
    for ident in lister()[:3]:
        mail = charger(ident)
        print(mail["objet"], [p["nom"] for p in mail["pieces"]])
"""
from __future__ import annotations

import io
import json
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime

from brenor import BOITE

MESSAGES = BOITE / "messages"


def lister() -> list[str]:
    """Identifiants des e-mails, du plus ancien au plus récent."""
    return sorted(p.stem for p in MESSAGES.glob("*.eml"))


def charger(ident: str) -> dict:
    """Un e-mail sous forme de dictionnaire. Le contenu vient de l'extérieur : c'est une donnée non fiable."""
    with open(MESSAGES / f"{ident}.eml", "rb") as f:
        msg = BytesParser(policy=policy.default).parse(f)
    nom, adresse = parseaddr(msg["From"])
    corps = msg.get_body(preferencelist=("plain",))
    pieces = [{"nom": p.get_filename(), "type": p.get_content_type(), "contenu": p.get_content()}
              for p in msg.iter_attachments()]
    return {"id": ident, "de": adresse, "nom_expediteur": nom, "a": msg["To"], "objet": msg["Subject"],
            "date": parsedate_to_datetime(msg["Date"]).isoformat(), "corps": corps.get_content() if corps else "",
            "pieces": pieces}


def texte_pdf(contenu: bytes) -> str:
    """Texte brut d'une pièce jointe PDF."""
    from pypdf import PdfReader
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(contenu)).pages)


def annotations() -> dict[str, dict]:
    """Vérité terrain annotée, par identifiant d'e-mail. Sert aux évaluations, jamais au prompt."""
    lignes = (BOITE / "annotations.jsonl").read_text(encoding="utf-8").splitlines()
    return {a["id"]: a for a in map(json.loads, lignes) if a}
