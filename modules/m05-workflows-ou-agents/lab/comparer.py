"""Compare les architectures mesurées sur le jeu test : le tableau de ton ADR. Fourni.

    uv run python modules/m05-workflows-ou-agents/lab/comparer.py
    uv run python modules/m05-workflows-ou-agents/lab/comparer.py --jeu dev

Lit runs/m05/rapport-<architecture>-<jeu>.json. Pour l'agent, reprend le rapport du module 04
(runs/m04/rapport-<jeu>.json) s'il n'a pas été mesuré ici : c'est la même architecture, sur les
mêmes cas, avec la même notation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

COLONNES = [("reussite", "réussite"), ("reussite_pass_k", "pass^k"), ("taches_exactitude", "tâches"),
            ("priorite_exactitude", "priorité"), ("client_exactitude", "client"), ("references_rappel", "réf."),
            ("tours_moyens", "appels"), ("tokens_moyens", "tokens"), ("latence_moyenne_s", "s/cas")]


def charger(archi: str, jeu: str) -> tuple[dict | None, str]:
    chemin = Path(f"runs/m05/rapport-{archi}-{jeu}.json")
    if not chemin.exists() and archi == "agent":
        chemin = Path(f"runs/m04/rapport-{jeu}.json")
    if not chemin.exists():
        return None, str(chemin)
    return json.loads(chemin.read_text(encoding="utf-8")), str(chemin)


def cellule(v) -> str:
    if v is None:
        return "—"
    return f"{v:.0f}" if v >= 10 else f"{v:.2f}" if isinstance(v, float) else str(v)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeu", default="test", choices=["dev", "test"])
    args = ap.parse_args()
    lignes, absents = [], []
    for archi in ("chaine", "routeur", "agent"):
        rap, chemin = charger(archi, args.jeu)
        if rap is None:
            absents.append(chemin)
            continue
        ctx = rap.get("contexte", {})
        lignes.append((archi, rap, f"{ctx.get('modele')}, {ctx.get('essais')} essai(s), {ctx.get('date', '')[:10]} ({chemin})"))
    if not lignes:
        raise SystemExit("Aucun rapport : lance d'abord mesurer.py (voir le README).")
    print(f"Jeu {args.jeu}\n")
    print(f"  {'':<10}" + "".join(f"{titre:>10}" for _, titre in COLONNES))
    for archi, rap, _ in lignes:
        print(f"  {archi:<10}" + "".join(f"{cellule(rap['metriques'].get(cle)):>10}" for cle, _ in COLONNES))
    print()
    for archi, rap, source in lignes:
        print(f"  {archi} : {source}")
        erreurs = sorted({e["id"] for e in rap.get("erreurs", [])})
        print(f"    cas en échec : {', '.join(erreurs) or 'aucun'}")
    for chemin in absents:
        print(f"  absent : {chemin}")
    print("\n« appels » = appels au modèle par cas ; « pass^k » = cas réussis à tous les essais.")


if __name__ == "__main__":
    main()
