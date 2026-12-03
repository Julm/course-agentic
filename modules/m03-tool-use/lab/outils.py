"""Les outils de Relais : ce que le modèle peut faire dans l'ERP de Brenor.

Chaque outil reçoit des arguments validés (un modèle Pydantic) et renvoie un dictionnaire
sérialisable en JSON. Les outils de lecture n'écrivent jamais dans l'ERP ; creer_tache écrit
dans une file de tâches à part, que les équipes de Brenor traitent.

    from outils import OutilsBrenor, definitions, AppelOutil
    from brenor.erp import connecter
    boite = OutilsBrenor(connecter())
    boite.executer(AppelOutil("1", "rechercher_catalogue", {"requete": "disjoncteur 16A courbe C"}))
"""
from __future__ import annotations

import json
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, ValidationError, model_validator

from brenor import AUJOURD_HUI

DESCRIPTIONS = Path(__file__).with_name("descriptions")
AGENCES = {"LYO": 1, "GRE": 2, "STE": 3}


# ---------------------------------------------------------------- arguments des outils

class ArgsRechercheCatalogue(BaseModel):
    requete: str = Field(min_length=1)
    agence: Literal["LYO", "GRE", "STE"] | None = None
    code_client: str | None = None
    limite: int = Field(5, ge=1, le=20)


class ArgsCompteClient(BaseModel):
    email: str | None = None
    code_client: str | None = None

    @model_validator(mode="after")
    def un_identifiant(self):
        if not self.email and not self.code_client:
            raise ValueError("indique email ou code_client")
        return self


class ArgsCommande(BaseModel):
    numero: str = Field(min_length=3)


class ArgsCreerTache(BaseModel):
    service: Literal["commercial", "adv", "sav", "compta"]
    resume: str = Field(min_length=5, max_length=500)
    priorite: Literal["basse", "normale", "haute"] = "normale"
    code_client: str | None = None
    references: list[str] = Field(default_factory=list)


ARGUMENTS: dict[str, type[BaseModel]] = {
    "rechercher_catalogue": ArgsRechercheCatalogue,
    "compte_client": ArgsCompteClient,
    "commande": ArgsCommande,
    "creer_tache": ArgsCreerTache,
}


@dataclass
class AppelOutil:
    id: str
    nom: str
    arguments: dict


@dataclass
class ResultatOutil:
    id: str
    contenu: str          # toujours du texte : c'est ce que le modèle lira
    erreur: bool = False


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, ponctuation remplacée par des espaces."""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


# ---------------------------------------------------------------- définitions envoyées au modèle

def definitions(version: str) -> list[dict]:
    """Les définitions d'outils, au format neutre {nom, description, parametres (JSON Schema)}.

    Les descriptions viennent de descriptions/<version>.yaml : ce fichier est un prompt, il se
    versionne et se mesure comme un prompt.
    """
    textes = yaml.safe_load((DESCRIPTIONS / f"{version}.yaml").read_text(encoding="utf-8"))
    defs = []
    for nom, modele in ARGUMENTS.items():
        schema = modele.model_json_schema()
        schema.pop("title", None)
        for p, prop in schema.get("properties", {}).items():
            prop.pop("title", None)
            if p in textes[nom].get("parametres", {}):
                prop["description"] = textes[nom]["parametres"][p].strip()
        defs.append({"nom": nom, "description": textes[nom]["description"].strip(), "parametres": schema})
    return defs


# ---------------------------------------------------------------- les outils

class OutilsBrenor:
    def __init__(self, cnx: sqlite3.Connection) -> None:
        self.cnx = cnx
        self.cnx.row_factory = sqlite3.Row
        self.taches: list[dict] = []
        self._articles = None

    def _catalogue(self) -> list[dict]:
        if self._articles is None:
            self._articles = [dict(r) | {"_cle": normaliser(f"{r['ref']} {r['designation']}")}
                              for r in self.cnx.execute(
                                  "SELECT a.id, a.ref, a.designation, a.unite, a.prix_vente_ht, f.nom AS famille "
                                  "FROM articles a JOIN familles f ON f.id = a.famille_id WHERE a.actif = 1 ORDER BY a.ref")]
        return self._articles

    def rechercher_catalogue(self, args: ArgsRechercheCatalogue) -> dict:
        """Articles actifs dont la référence ou la désignation contient tous les mots de la requête.

        Contrat, vérifié par les tests :
        - comparaison insensible à la casse et aux accents (utilise normaliser) ;
        - renvoie {"resultats": [...], "total": n}, au plus args.limite articles, chacun avec ref,
          designation, famille, prix_vente_ht, unite et stock ;
        - stock : un entier (stock de l'agence) si args.agence est fourni, sinon {"LYO": .., "GRE": .., "STE": ..} ;
        - avec args.code_client : chaque article porte aussi prix_net_client_ht (prix catalogue moins la
          remise du client, arrondi au centime) et la réponse un champ "client" {code_client, remise_pct} ;
          client inconnu : {"resultats": [], "message": ...} ;
        - plus de résultats que la limite : un "message" qui donne le total et invite à préciser ;
        - aucun résultat : {"resultats": [], "message": ...} qui explique comment reformuler, sans exception.
        """
        # TODO 1. Bloqué ? uv run python -m evals.indice m03 1
        raise NotImplementedError("TODO 1 : rechercher_catalogue")

    def compte_client(self, args: ArgsCompteClient) -> dict:
        if args.email:
            row = self.cnx.execute("SELECT c.* FROM clients c JOIN contacts ct ON ct.client_id = c.id "
                                   "WHERE lower(ct.email) = lower(?)", (args.email.strip(),)).fetchone()
        else:
            row = self.cnx.execute("SELECT * FROM clients WHERE code = ?", (args.code_client.strip().upper(),)).fetchone()
        if row is None:
            return {"message": "Aucun client trouvé. Vérifie l'adresse e-mail exacte de l'expéditeur, "
                    "ou le code client au format C0123."}
        contacts = [dict(r) for r in self.cnx.execute(
            "SELECT prenom, nom, email, fonction FROM contacts WHERE client_id = ?", (row["id"],))]
        encours, echus = self.cnx.execute(
            "SELECT COALESCE(SUM(montant_ttc), 0), COALESCE(SUM(CASE WHEN echeance < ? THEN montant_ttc END), 0) "
            "FROM factures_clients WHERE client_id = ? AND payee_le IS NULL", (AUJOURD_HUI, row["id"])).fetchone()
        agence = self.cnx.execute("SELECT code FROM agences WHERE id = ?", (row["agence_id"],)).fetchone()[0]
        return {"code_client": row["code"], "raison_sociale": row["raison_sociale"], "segment": row["segment"],
                "agence": agence, "ville": row["ville"], "remise_pct": row["remise_pct"],
                "delai_paiement_jours": row["delai_paiement_jours"], "encours_ttc": round(encours, 2),
                "dont_echu_ttc": round(echus, 2), "encours_max": row["encours_max"], "contacts": contacts}

    def commande(self, args: ArgsCommande) -> dict:
        numero = args.numero.strip().upper()
        rows = self.cnx.execute(
            "SELECT co.*, c.code AS code_client, c.raison_sociale FROM commandes co "
            "JOIN clients c ON c.id = co.client_id WHERE upper(co.numero) = ? OR upper(co.ref_client) = ? "
            "ORDER BY co.date DESC LIMIT 3", (numero, numero)).fetchall()
        if not rows:
            return {"message": f"Aucune commande « {args.numero} ». Un numéro Brenor a le format CMD-26-00123 ; "
                    "une référence client ressemble à BC-12345, PO-12345 ou CDE-12345."}
        commandes = []
        for co in rows:
            lignes = [dict(r) for r in self.cnx.execute(
                "SELECT a.ref, a.designation, l.quantite, l.prix_unitaire_ht, l.remise_pct FROM lignes_commande l "
                "JOIN articles a ON a.id = l.article_id WHERE l.commande_id = ?", (co["id"],))]
            facture = self.cnx.execute("SELECT numero, montant_ttc, echeance, payee_le FROM factures_clients "
                                       "WHERE commande_id = ?", (co["id"],)).fetchone()
            commandes.append({"numero": co["numero"], "ref_client": co["ref_client"], "code_client": co["code_client"],
                              "client": co["raison_sociale"], "date": co["date"], "statut": co["statut"],
                              "livraison_prevue": co["livraison_prevue"], "livree_le": co["livree_le"],
                              "lignes": lignes, "facture": dict(facture) if facture else None})
        return {"commandes": commandes}

    def creer_tache(self, args: ArgsCreerTache) -> dict:
        tache = {"tache": f"T-{len(self.taches) + 1:04d}", **args.model_dump(), "statut": "creee"}
        self.taches.append(tache)
        return {"tache": tache["tache"], "service": args.service, "statut": "creee",
                "message": f"Tâche transmise au service {args.service}."}

    # ------------------------------------------------------------ exécution

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        """Exécute un appel d'outil demandé par le modèle. Ne lève jamais d'exception.

        Toute erreur (outil inconnu, arguments invalides, panne) devient un ResultatOutil avec
        erreur=True et un message qui aide le modèle à corriger son appel : la liste des outils
        disponibles, le nom des arguments fautifs, ou ce qu'il peut faire à la place.
        En cas de succès : contenu = le dictionnaire renvoyé par l'outil, en JSON.
        """
        # TODO 2. Bloqué ? uv run python -m evals.indice m03 2
        raise NotImplementedError("TODO 2 : executer")
