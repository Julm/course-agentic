"""Isolation des labs dans les tests : chaque module importe SES fichiers de lab.

Les labs de plusieurs modules contiennent des fichiers de même nom (evaluer.py, outils.py...).
Lancés ensemble, les tests importeraient ceux du premier module chargé. En tête de chaque
fichier de test :

    from evals.labo import preparer
    preparer(__file__, "m01-le-llm-comme-composant")   # + les labs dont ce module dépend
"""
from __future__ import annotations

import sys
from pathlib import Path

MODULES = Path(__file__).resolve().parents[1] / "modules"


def preparer(fichier_test: str, *dependances: str) -> None:
    module = Path(fichier_test).resolve().parents[1]
    labs = [module / "lab"] + [MODULES / d / "lab" for d in dependances]
    # oublie tous les modules de lab déjà importés par d'autres tests
    noms = {p.stem for p in MODULES.glob("*/lab/*.py")}
    for nom in noms:
        sys.modules.pop(nom, None)
    for lab in reversed(labs):
        chemin = str(lab)
        while chemin in sys.path:
            sys.path.remove(chemin)
        sys.path.insert(0, chemin)
