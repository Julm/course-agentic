"""Brenor : ETI fictive de négoce B2B, environnement simulé du cours.

Toutes les données sont synthétiques. Toute ressemblance avec une entreprise
ou une personne réelle serait fortuite.
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DONNEES = RACINE / "data"          # base SQLite générée (non versionnée)
BOITE = RACINE / "mailbox"         # e-mails .eml et pièces jointes
DOCS = RACINE / "docs"             # CGV, procédures, fiches techniques

AUJOURD_HUI = "2026-12-01"         # date de référence de la simulation
GRAINE = 42                        # tout est déterministe
