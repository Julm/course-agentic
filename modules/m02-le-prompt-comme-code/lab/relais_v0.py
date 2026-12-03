"""Relais v0 : trier un e-mail de la boîte partagée et en extraire les informations utiles.

    from relais_v0 import charger_prompt, trier
    from llm import depuis_env
    from brenor.mailbox import charger
    tri = trier(depuis_env("anthropic"), charger("0042"), charger_prompt("tri_v2"))
"""
from __future__ import annotations

from pathlib import Path

from llm import Modele, structurer
from schema import Tri

from brenor.mailbox import texte_pdf

PROMPTS = Path(__file__).with_name("prompts")
LIMITE_PJ = 6000  # caractères gardés par pièce jointe
BALISES = ("email", "expediteur", "destinataire", "date", "objet", "corps", "piece_jointe")


def charger_prompt(nom: str) -> str:
    """Un prompt est un fichier versionné : prompts/<nom>.md, avec un emplacement {mail}."""
    texte = (PROMPTS / f"{nom}.md").read_text(encoding="utf-8")
    if "{mail}" not in texte:
        raise ValueError(f"Le prompt {nom} doit contenir l'emplacement {{mail}}")
    return texte


def neutraliser(texte: str) -> str:
    """Empêche un contenu externe de fermer ou d'ouvrir nos balises de délimitation."""
    for b in BALISES:
        for forme in (f"<{b}", f"</{b}"):
            texte = texte.replace(forme, "[balise retirée]")
    return texte


def preparer_entree(mail: dict) -> str:
    """Met l'e-mail en forme pour le modèle : en-têtes, corps et texte des pièces jointes, délimités par des balises."""
    # TODO 1. Contrat : un texte qui commence par <email> et finit par </email>, avec une balise par
    # élément (expediteur, destinataire, date, objet, corps, piece_jointe nom="…") ; le texte des PDF,
    # tronqué à LIMITE_PJ caractères ; tout contenu venu de l'e-mail passé par neutraliser().
    # Bloqué ? uv run python -m evals.indice m02 1
    raise NotImplementedError("TODO 1 : preparer_entree")


def trier(modele: Modele, mail: dict, gabarit: str) -> Tri:
    """Applique un gabarit de prompt à un e-mail et renvoie un Tri validé."""
    # replace plutôt que format : un prompt peut contenir des accolades (exemples JSON)
    return structurer(modele, gabarit.replace("{mail}", preparer_entree(mail)), Tri)
