"""ERP simulé de Brenor : schéma SQLite, génération des données, connexion."""
from .db import chemin_base, connecter

__all__ = ["connecter", "chemin_base"]
