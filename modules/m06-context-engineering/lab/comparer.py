"""Compare les stratégies de contexte mesurées : le tableau de ton analyse. Fourni.

    uv run python modules/m06-context-engineering/lab/comparer.py
    uv run python modules/m06-context-engineering/lab/comparer.py --jeu test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

STRATEGIES = ["brut", "nettoye", "notes", "a_la_demande", "gestionnaire"]
COLONNES = [("exactitude", "exact."), ("dossiers_parfaits", "parfaits"), ("dans_budget", "budget"),
            ("appels_par_fil", "appels"), ("tokens_par_fil", "tokens"), ("max_entree_appel", "max/appel"),
            ("latence_par_fil_s", "s/fil")]


def cellule(v) -> str:
    return "—" if v is None else f"{v:.0f}" if v >= 10 else f"{v:.2f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeu", default="dev", choices=["dev", "test"])
    args = ap.parse_args()
    rapports = {s: json.loads(p.read_text(encoding="utf-8")) for s in STRATEGIES
                if (p := Path(f"runs/m06/rapport-{s}-{args.jeu}.json")).exists()}
    if not rapports:
        raise SystemExit("Aucun rapport : lance d'abord mesurer.py (voir le README).")
    longueurs = sorted({k for r in rapports.values() for k in r["par_longueur"]}, key=int)
    print(f"Jeu {args.jeu}\n")
    print(f"  {'':<14}" + "".join(f"{t:>10}" for _, t in COLONNES) + "".join(f"{l + ' msg':>9}" for l in longueurs))
    for s, r in rapports.items():
        print(f"  {s:<14}" + "".join(f"{cellule(r['metriques'].get(c)):>10}" for c, _ in COLONNES)
              + "".join(f"{cellule(r['par_longueur'].get(l)):>9}" for l in longueurs))
    print()
    for s, r in rapports.items():
        c = r["contexte"]
        extra = f", fiche {c['notes']}, blocs de {c['bloc']}" if c.get("notes") else ""
        print(f"  {s} : {c['modele']}, {c['essais']} essai(s), {c['date'][:10]}{extra}")
    print(f"\n« budget » = part des appels sous {next(iter(rapports.values()))['contexte']['budget']} tokens d'entrée ; "
          "« tokens » = entrée + sortie, cumulés sur un fil ; colonnes « msg » = exactitude par longueur de fil.")


if __name__ == "__main__":
    main()
