import sqlite3
from pathlib import Path

from brenor import DONNEES


def chemin_base() -> Path:
    return DONNEES / "brenor.sqlite"


def connecter(lecture_seule: bool = True) -> sqlite3.Connection:
    """Ouvre la base de Brenor. Lecture seule par défaut : un agent n'écrit pas dans l'ERP."""
    chemin = chemin_base()
    if not chemin.exists():
        raise FileNotFoundError(
            f"{chemin} introuvable. Lance d'abord : uv run python -m brenor.erp.seed"
        )
    uri = f"file:{chemin}?mode=ro" if lecture_seule else f"file:{chemin}"
    cnx = sqlite3.connect(uri, uri=True)
    cnx.row_factory = sqlite3.Row
    cnx.execute("PRAGMA foreign_keys = ON")
    return cnx
