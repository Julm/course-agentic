"""Le contrat de sortie de Relais v0 : ce que le tri doit produire pour chaque e-mail."""
from typing import Literal

from pydantic import BaseModel, Field

Categorie = Literal["devis", "commande", "suivi", "reclamation", "facture_fournisseur", "autre"]
CATEGORIES: tuple[str, ...] = Categorie.__args__


class LigneRef(BaseModel):
    ref: str = Field(description="Référence Brenor, par exemple ELE-11637")
    quantite: int = Field(ge=1)


class LigneDesignation(BaseModel):
    designation: str = Field(description="Article décrit sans référence Brenor")
    quantite: int = Field(ge=1)


class Tri(BaseModel):
    categorie: Categorie
    urgence: Literal["basse", "normale", "haute"]
    references: list[LigneRef] = Field(default_factory=list, description="Articles cités avec leur référence Brenor")
    designations: list[LigneDesignation] = Field(default_factory=list, description="Articles cités sans référence")
    numero_commande: str | None = Field(None, description="Commande citée dans un suivi ou une réclamation (CMD-… ou référence client)")
    ref_client: str | None = Field(None, description="Référence de commande du client dans une nouvelle commande (BC-, PO-, CDE-…)")
    numero_facture: str | None = Field(None, description="Numéro d'une facture fournisseur")
    montant_ttc: float | None = Field(None, description="Montant TTC d'une facture fournisseur, en euros")
