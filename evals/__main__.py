"""Vérifie les seuils d'un module à partir de son dernier rapport d'évaluation.

    uv run python -m evals m02

Lit modules/<module>-*/evals/config.yaml : le rapport à lire et les seuils à atteindre.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml


def verifier(module: str) -> bool:
    dossiers = sorted(Path("modules").glob(f"{module}-*"))
    if not dossiers:
        sys.exit(f"Module introuvable : {module}")
    config = yaml.safe_load((dossiers[0] / "evals" / "config.yaml").read_text(encoding="utf-8")) or {}
    seuils = config.get("seuils")
    if not seuils:
        print(f"{module} : pas de seuil d'évaluation pour ce module.")
        return True
    chemin = Path(config["rapport"])
    if not chemin.exists():
        sys.exit(f"Rapport absent : {chemin}. Lance d'abord l'évaluation du module (voir son README).")
    rapport = json.loads(chemin.read_text(encoding="utf-8"))
    contexte, metriques = rapport.get("contexte", {}), rapport["metriques"]
    print(f"{module} : rapport du {contexte.get('date')} ({contexte.get('modele')}, prompt {contexte.get('prompt')}, "
          f"jeu {contexte.get('jeu')}, {contexte.get('essais')} essai(s))")
    if contexte.get("prompt") in config.get("refuser", []):
        print(f"  {contexte.get('prompt')} est la version de départ fournie par le cours : mesure ta propre version.")
        return False
    if config.get("jeu") and contexte.get("jeu") != config["jeu"]:
        print(f"  attention : le seuil se mesure sur le jeu « {config['jeu']} »")
        return False
    ok = True
    for nom, seuil in seuils.items():
        valeur = metriques.get(nom)
        reussi = valeur is not None and valeur >= seuil
        ok &= reussi
        print(f"  {'OK ' if reussi else 'NON'}  {nom:<24}{valeur if valeur is None else round(valeur, 3)!s:>8}  (seuil {seuil})")
    print("Module validé." if ok else "Seuils non atteints.")
    return ok


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : uv run python -m evals mXX")
    sys.exit(0 if verifier(sys.argv[1]) else 1)
