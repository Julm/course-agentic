"""Génère les fiches techniques de Brenor (brenor/docs/fiches/*.md) à partir de gammes.py et de l'ERP.

    uv run python -m brenor.docs.fiches.generer

Chaque fiche reprend le texte de sa gamme et ajoute la liste des références Brenor de la gamme,
tirée de l'ERP. Tout est déterministe.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from brenor.docs.fiches.gammes import GAMMES
from brenor.erp import connecter

DOSSIER = Path(__file__).resolve().parent
MARQUES = ["Ardelis", "Korvane", "Nordel", "Velmaro", "Trivane", "Sorelio", "Bastide Pro", "Quenor"]


def sans_marque(designation: str) -> tuple[str, str]:
    for m in MARQUES:
        if designation.endswith(" " + m):
            return designation[: -len(m) - 1], m
    return designation, ""


def references(cnx, prefixes: list[str]) -> str:
    variantes: dict[str, list[str]] = defaultdict(list)
    for ref, designation in cnx.execute("SELECT ref, designation FROM articles WHERE actif = 1 ORDER BY ref"):
        if any(designation.startswith(p) for p in prefixes):
            nom, marque = sans_marque(designation)
            variantes[nom].append(f"{ref} ({marque})")
    cle = lambda v: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", v)]
    return "\n".join(f"- {nom} : {', '.join(refs)}" for nom, refs in sorted(variantes.items(), key=lambda kv: cle(kv[0])))


def main() -> None:
    cnx = connecter()
    for vieux in DOSSIER.glob("*.md"):
        vieux.unlink()
    for g in GAMMES:
        refs = references(cnx, g["articles"])
        assert refs, f"aucun article pour {g['id']}"
        corps = [f"# Fiche technique : {g['titre']}", "",
                 ("*Document fictif, créé pour le cours de développement agentique de Lighteed. Marques et caractéristiques "
                 "de produits inventées ; les règles de choix rappellent les usages courants et ne remplacent pas les normes.*")]
        for titre, texte in g["sections"].items():
            corps += ["", f"## {titre}", "", texte]
        corps += ["", "## Références Brenor", "", "Prix et stock : voir le catalogue (outil rechercher_catalogue).", "", refs, ""]
        (DOSSIER / f"{g['id']}.md").write_text("\n".join(corps), encoding="utf-8")
    print(f"{len(GAMMES)} fiches écrites dans {DOSSIER}")


if __name__ == "__main__":
    main()
