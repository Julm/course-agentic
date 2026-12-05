"""Le routeur : chaque message part vers l'architecture qui lui convient.

Le routage le plus sûr est celui qui ne demande pas de modèle : il s'appuie sur ce que l'on
sait avant toute analyse (d'où vient le message, à quelle boîte il est adressé). Un routeur
peut aussi s'appuyer sur un modèle (le tri du module 02, par exemple) : il coûte alors un appel
de plus et peut se tromper. C'est un choix d'architecture, à justifier par la mesure.
"""
from __future__ import annotations


def choisir(entree: dict) -> str:
    """« chaine » ou « agent » pour cette entrée.

    entree = {"type": "email" ou "demande", "mail": l'e-mail (dict du module 02),
              "consigne": le texte que recevrait l'agent}.
    La règle est à toi : elle doit se justifier par tes mesures (voir l'ADR du module).
    """
    # TODO 2 : ta règle de routage, puis mesure-la (mesurer.py routeur) et justifie-la dans ton ADR.
    # Indices : uv run python -m evals.indice m05 2
    raise NotImplementedError("TODO 2 : choisir")
