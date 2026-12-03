"""Calcul d'une facture client de Brenor : lignes, remise contractuelle, TVA."""
from dataclasses import dataclass

TVA = 0.20


@dataclass
class Ligne:
    ref: str
    quantite: int
    prix_unitaire_ht: float


def montant_ligne(ligne: Ligne, remise_pct: float) -> float:
    """Montant HT d'une ligne, remise du client appliquée."""
    return round(ligne.quantite * ligne.prix_unitaire_ht * (1 - remise_pct / 100), 2)


def total_ht(lignes: list[Ligne], remise_pct: float) -> float:
    """Total HT de la facture : somme des lignes remisées."""
    total = sum(montant_ligne(l, remise_pct) for l in lignes)
    return round(total * (1 - remise_pct / 100), 2)


def total_ttc(lignes: list[Ligne], remise_pct: float) -> float:
    return round(total_ht(lignes, remise_pct) * (1 + TVA), 2)
