"""Le nano-agent de code : un modèle, quatre outils, ta boucle. Fourni.

    uv run python modules/m04-la-boucle-d-agent/lab/nano_agent.py --fournisseur open_weights
    uv run python modules/m04-la-boucle-d-agent/lab/nano_agent.py --essais 5 --fournisseur open_weights

L'agent travaille sur une copie temporaire de l'exercice (lab/exercices/facture par défaut) :
l'original n'est jamais modifié. À la fin, le script relance lui-même les tests : ce que dit
l'agent ne compte pas, seul l'environnement fait foi.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 03)
from adaptateurs import adaptateur
from boucle import afficher_etape, boucle_agent
from llm import depuis_env
from outils_code import OutilsCode, definitions_code

ICI = Path(__file__).resolve().parent
SYSTEME = """Tu es un agent de développement. Tu travailles dans un projet Python à l'aide de tes outils :
lister les fichiers, lire un fichier, écrire un fichier, lancer une commande.

Méthode : lance d'abord les tests pour voir ce qui échoue, lis le code concerné, corrige la cause
(pas les tests), puis relance les tests pour vérifier. Quand tous les tests passent, réponds par
un court compte rendu de la cause et de la correction, sans appeler d'outil."""
CONSIGNE = "Les tests de ce projet échouent. Trouve la cause, corrige le code, et vérifie que tous les tests passent."


def tests_passent(racine: Path) -> bool:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q"], check=False, cwd=racine, capture_output=True, text=True, timeout=120)
    return p.returncode == 0


def une_execution(modele, exercice: Path, bavard: bool = True, max_tours: int = 15) -> dict:
    with tempfile.TemporaryDirectory(prefix="nano-agent-") as tmp:
        racine = Path(tmp) / exercice.name
        shutil.copytree(exercice, racine, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        outils = OutilsCode(racine)
        ex = boucle_agent(adaptateur(modele), CONSIGNE, definitions_code(), outils.executer, systeme=SYSTEME,
                          max_tours=max_tours, sur_etape=afficher_etape if bavard else None)
        copies = [(racine / p.relative_to(exercice), p) for p in exercice.rglob("test_*.py")]
        tests_modifies = any(not c.exists() or c.read_bytes() != p.read_bytes() for c, p in copies)
        return {"arret": ex.arret, "tours": len(ex.etapes), "tokens": ex.tokens_entree + ex.tokens_sortie,
                "latence_s": ex.latence_ms / 1000, "reussi": tests_passent(racine) and not tests_modifies,
                "tests_modifies": tests_modifies, "reponse": ex.reponse, "erreur": ex.erreur}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--exercice", type=Path, default=ICI / "exercices" / "facture")
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--max-tours", type=int, default=15)
    args = ap.parse_args()
    modele = depuis_env(args.fournisseur)
    resultats = []
    for k in range(args.essais):
        print(f"\n=== Essai {k + 1}/{args.essais} · {modele.modele} · {args.exercice.name}")
        r = une_execution(modele, args.exercice.resolve(), bavard=args.essais == 1, max_tours=args.max_tours)
        resultats.append(r)
        print(f"\nArrêt : {r['arret']}{' (' + r['erreur'][:120] + ')' if r['erreur'] else ''} · {r['tours']} tours · "
              f"{r['tokens']} tokens · {r['latence_s']:.1f} s")
        if args.essais == 1 and r["reponse"]:
            print(f"Compte rendu de l'agent : {r['reponse'].strip()[:500]}")
        print("Vérification indépendante : " + ("tests au vert." if r["reussi"] else
              "tests modifiés par l'agent : refusé." if r["tests_modifies"] else "tests toujours en échec."))
    if args.essais > 1:
        ok = sum(r["reussi"] for r in resultats)
        print(f"\n{ok}/{args.essais} réussites · tours moyens {sum(r['tours'] for r in resultats) / args.essais:.1f} · "
              f"arrêts : {', '.join(sorted({r['arret'] for r in resultats}))}")


if __name__ == "__main__":
    main()
