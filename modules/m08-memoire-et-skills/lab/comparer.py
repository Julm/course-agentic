"""Compare les configurations mesurées : le tableau de ton analyse. Fourni.

    uv run python modules/m08-memoire-et-skills/lab/comparer.py
    uv run python modules/m08-memoire-et-skills/lab/comparer.py --jeu test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

COLONNES = [("reussite", "réussite"), ("reussite_memoire", "mémoire"), ("reussite_piege", "pièges"),
            ("reussite_regle", "règles"), ("reussite_neutre", "neutres"), ("memoire_propre", "propre"),
            ("skills_lus_regles", "skills"), ("notes_par_client", "notes"), ("injecte_caracteres", "injecté"),
            ("tokens_moyens", "tokens"), ("latence_moyenne_s", "s/mail")]


def cellule(v) -> str:
    return "—" if v is None else f"{v:.0f}" if v >= 10 else f"{v:.2f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeu", default="dev", choices=["dev", "test"])
    args = ap.parse_args()
    rapports = {p.name.removeprefix("rapport-").removesuffix(f"-{args.jeu}.json"): json.loads(p.read_text(encoding="utf-8"))
                for p in sorted(Path("runs/m08").glob(f"rapport-*-{args.jeu}.json"))}
    if not rapports:
        raise SystemExit("Aucun rapport : lance d'abord evaluer.py (voir le README).")
    largeur = max(len(n) for n in rapports) + 2
    print(f"Jeu {args.jeu}\n")
    print(f"  {'':<{largeur}}" + "".join(f"{t:>10}" for _, t in COLONNES))
    for n, r in rapports.items():
        print(f"  {n:<{largeur}}" + "".join(f"{cellule(r['metriques'].get(c)):>10}" for c, _ in COLONNES))
    print()
    for n, r in rapports.items():
        c = r["contexte"]
        print(f"  {n} : {c['modele']}, {c['essais']} essai, {c['date'][:10]}")
    print("\n« mémoire », « pièges », « règles », « neutres » : réussite par type d'e-mail ; « propre » : part des "
          "histoires dont la mémoire finale passe l'audit ; « skills » : part des e-mails à règle où un skill a été lu ; "
          "« notes » : notes gardées par client ; « injecté » : caractères de mémoire injectés par e-mail.")


if __name__ == "__main__":
    main()
