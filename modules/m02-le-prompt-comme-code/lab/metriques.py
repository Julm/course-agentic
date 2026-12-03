"""Métriques d'évaluation du tri. Pures et testables : aucun appel au modèle ici."""
from __future__ import annotations


def normaliser_ref(ref: str) -> str:
    """« ele 11637 », « ELE-11637 » et « Ele-11637 » désignent la même référence."""
    return ref.strip().upper().replace(" ", "-").replace("_", "-")


def comparer_ensembles(attendu: set, predit: set) -> tuple[int, int, int]:
    """Vrais positifs, faux positifs, faux négatifs."""
    return len(attendu & predit), len(predit - attendu), len(attendu - predit)


def precision_rappel_f1(vp: int, fp: int, fn: int) -> tuple[float, float, float]:
    """Précision, rappel et F1 à partir des comptes.

    Conventions : sans aucune prédiction, la précision vaut 1 (on ne s'est pas trompé) ;
    sans rien à trouver, le rappel vaut 1 (rien n'a été manqué). F1 vaut 0 si précision + rappel = 0.
    """
    # TODO 2. Bloqué ? uv run python -m evals.indice m02 2
    raise NotImplementedError("TODO 2 : precision_rappel_f1")


def matrice_confusion(attendus: list[str], predits: list[str], classes: tuple[str, ...]) -> dict[str, dict[str, int]]:
    """matrice[attendu][predit] = nombre d'e-mails. Toutes les classes figurent, même à zéro."""
    # TODO 3. Bloqué ? uv run python -m evals.indice m02 3
    raise NotImplementedError("TODO 3 : matrice_confusion")


def par_classe(matrice: dict[str, dict[str, int]]) -> dict[str, tuple[float, float, float]]:
    """Précision, rappel et F1 de chaque classe, lus dans la matrice de confusion."""
    raise NotImplementedError("TODO 3 : par_classe")
