"""Indices progressifs pour les labs : on n'ouvre que l'aide dont on a besoin.

    uv run python -m evals.indice m02          # les TODO du module et les indices déjà ouverts
    uv run python -m evals.indice m02 1        # révèle l'indice suivant du TODO 1
    uv run python -m evals.indice m02 1 --revoir   # réaffiche les indices déjà ouverts, sans en ouvrir

Trois niveaux par TODO :
  1. une piste    : la direction, le concept à mobiliser ;
  2. la démarche  : les étapes, les pièges à éviter ;
  3. le squelette : la structure du code, à compléter.
Le corrigé complet n'est jamais dans ce dépôt.

Les indices ouverts sont notés dans runs/<module>/indices.json : utile pour toi et ton formateur,
sans effet sur la validation du module.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml

NIVEAUX = ("Piste", "Démarche", "Squelette")


def charger(module: str) -> tuple[Path, list[dict]]:
    dossier = next(iter(sorted(Path("modules").glob(f"{module}-*"))), None)
    if dossier is None:
        sys.exit(f"Module introuvable : {module}")
    fichier = dossier / "indices.yaml"
    if not fichier.exists():
        sys.exit(f"Pas d'indices pour {module}.")
    return dossier, yaml.safe_load(fichier.read_text(encoding="utf-8"))["todos"]


def journal(module: str) -> tuple[Path, dict]:
    chemin = Path("runs") / module / "indices.json"
    return chemin, json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}


def afficher(todo: dict, jusqu_a: int) -> None:
    print(f"\nTODO {todo['todo']} · {todo['titre']} ({todo['fichier']})")
    for n in range(jusqu_a):
        print(f"\n  Indice {n + 1}/3 · {NIVEAUX[n]}\n")
        for ligne in todo["indices"][n].rstrip().splitlines():
            print(f"    {ligne}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("module")
    ap.add_argument("todo", nargs="?", type=int)
    ap.add_argument("--revoir", action="store_true", help="réaffiche sans ouvrir de nouvel indice")
    args = ap.parse_args()
    _, todos = charger(args.module)
    chemin, ouverts = journal(args.module)

    if args.todo is None:
        print(f"{args.module} : {len(todos)} TODO")
        for t in todos:
            n = ouverts.get(str(t["todo"]), {}).get("niveau", 0)
            print(f"  TODO {t['todo']} · {t['titre']:<32} indices ouverts : {n}/3")
        print(f"\nBloqué ? uv run python -m evals.indice {args.module} <numéro du TODO>")
        return

    todo = next((t for t in todos if t["todo"] == args.todo), None)
    if todo is None:
        sys.exit(f"Pas de TODO {args.todo} dans {args.module}.")
    niveau = ouverts.get(str(args.todo), {}).get("niveau", 0)
    if not args.revoir:
        if niveau >= 3:
            print("Tous les indices de ce TODO sont ouverts. Relis les tests : ils disent exactement ce qui est attendu.")
        else:
            niveau += 1
            ouverts[str(args.todo)] = {"niveau": niveau, "date": datetime.now().isoformat(timespec="seconds")}
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(json.dumps(ouverts, ensure_ascii=False, indent=2), encoding="utf-8")
    if niveau == 0:
        print("Aucun indice ouvert pour ce TODO.")
        return
    afficher(todo, niveau)
    if niveau < 3:
        print(f"\nEncore bloqué ? Relance la même commande pour l'indice {niveau + 1}.")


if __name__ == "__main__":
    main()
