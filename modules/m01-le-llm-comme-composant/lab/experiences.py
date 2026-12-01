"""Trois expériences sur de vrais modèles. Nécessite un .env renseigné et les TODO de llm.py.

    uv run python modules/m01-le-llm-comme-composant/lab/experiences.py variance
    uv run python modules/m01-le-llm-comme-composant/lab/experiences.py comparer
    uv run python modules/m01-le-llm-comme-composant/lab/experiences.py cache
"""
from __future__ import annotations

import os
import statistics
import sys
from collections import Counter
from pathlib import Path

from llm import avec_relances, charger_tarifs, cout, depuis_env

from brenor import DOCS
from brenor.mailbox import charger

FOURNISSEURS = [n for n, var in [("anthropic", "ANTHROPIC_MODEL"), ("openai", "OPENAI_MODEL"),
                                 ("open_weights", "OPEN_WEIGHTS_MODEL")] if os.environ.get(var)]
QUESTION = ("Classe cet e-mail dans une seule catégorie parmi : devis, commande, suivi, reclamation, "
            "facture_fournisseur, autre. Réponds par le seul mot de la catégorie.\n\n{mail}")


def variance(n: int = 20) -> None:
    """Même requête, n fois : combien de réponses différentes, à température 1 puis 0 ?"""
    m = depuis_env(FOURNISSEURS[0])
    consigne = "Propose un nom de produit pour une gamme de vis inox. Un seul nom, sans explication."
    for temperature in (1.0, 0.0):
        reponses = [avec_relances(lambda: m.completer([{"role": "user", "content": consigne}],
                                                      temperature=temperature, max_tokens=20)).texte.strip()
                    for _ in range(n)]
        c = Counter(reponses)
        print(f"température {temperature} : {len(c)} réponses distinctes sur {n}. Les plus fréquentes : {c.most_common(3)}")


def comparer(ids=("0001", "0024", "0042", "0003", "0017")) -> None:
    """Même tâche de tri sur cinq e-mails, pour chaque fournisseur configuré : réponse, latence, coût."""
    tarifs = charger_tarifs()
    for nom in FOURNISSEURS:
        m = depuis_env(nom)
        latences, couts = [], []
        for ident in ids:
            mail = charger(ident)
            r = avec_relances(lambda: m.completer([{"role": "user", "content": QUESTION.format(
                mail=f"Objet : {mail['objet']}\n\n{mail['corps']}")}], temperature=0, max_tokens=10))
            latences.append(r.latence_ms)
            couts.append(cout(r, tarifs))
            print(f"  {nom:<13}{ident}  {r.texte.strip():<22}{r.latence_ms:>7.0f} ms")
        total = "tarif inconnu" if None in couts else f"{sum(couts) * 1000:.3f} € pour 1 000 appels"
        print(f"{nom} : latence médiane {statistics.median(latences):.0f} ms, {total}\n")


def cache() -> None:
    """Un long préfixe stable (CGV et procédures) envoyé deux fois : la seconde fois, il est lu en cache."""
    systeme = "Tu assistes l'équipe de Brenor. Voici la documentation de référence.\n\n" + "\n\n".join(
        p.read_text(encoding="utf-8") for p in sorted(Path(DOCS).rglob("*.md")))
    m = depuis_env(FOURNISSEURS[0])
    for essai in (1, 2):
        r = m.completer([{"role": "user", "content": "Quel est le délai pour signaler une avarie ?"}],
                        systeme=systeme, max_tokens=100, cache_systeme=True)
        print(f"appel {essai} : {r.tokens_entree} tokens d'entrée, {r.tokens_cache_ecrits} écrits en cache, "
              f"{r.tokens_cache_lus} lus en cache, {r.latence_ms:.0f} ms")
    print("Pas de lecture en cache ? Vérifie la taille minimale de préfixe exigée par ton modèle.")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    FOURNISSEURS[:] = [n for n, var in [("anthropic", "ANTHROPIC_MODEL"), ("openai", "OPENAI_MODEL"),
                                        ("open_weights", "OPEN_WEIGHTS_MODEL")] if os.environ.get(var)]
    if not FOURNISSEURS:
        sys.exit("Aucun modèle configuré dans .env")
    {"variance": variance, "comparer": comparer, "cache": cache}[sys.argv[1] if len(sys.argv) > 1 else "variance"]()
