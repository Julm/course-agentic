"""La chaîne fixe : le code décide du chemin, le modèle ne fait que trier et résumer.

    from chaine import traiter_chaine
    from relais_v0 import charger_prompt
    resultat = traiter_chaine(modele, mail, OutilsBrenor(connecter()), charger_prompt("tri_v2"))
    print(resultat.tache)

Deux appels au modèle au plus, toujours dans le même ordre : le tri du module 02, puis un
résumé. Tout le reste (qui est le client, quelle commande vérifier, quel service, quelle
priorité, quelles références) est décidé par du code, à partir du tri et des outils.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from outils import AppelOutil, ArgsCommande, ArgsCompteClient, OutilsBrenor
from relais_v0 import preparer_entree, trier
from schema import Tri

PROMPTS = Path(__file__).with_name("prompts")
LIMITE_RESUME = 500   # la limite de creer_tache : dans une chaîne, c'est le code qui la garantit
SERVICES = {"devis": "commercial", "commande": "adv", "suivi": "adv", "reclamation": "sav",
            "facture_fournisseur": "compta"}   # « autre » : aucun service, aucune tâche


@dataclass
class ResultatChaine:
    tri: Tri
    client: dict | None = None      # la fiche renvoyée par compte_client, si le client est trouvé
    commande: dict | None = None    # la commande vérifiée, si une commande est citée
    resume: str = ""
    tache: dict | None = None       # la tâche créée, ou None
    outils: list[str] = field(default_factory=list)   # les outils appelés, dans l'ordre


# ---------------------------------------------------------------- étapes fournies

def identifier(boite: OutilsBrenor, email: str) -> dict | None:
    """La fiche du client dont c'est l'adresse e-mail, ou None."""
    fiche = boite.compte_client(ArgsCompteClient(email=email))
    return None if "message" in fiche else fiche


def verifier_commande(boite: OutilsBrenor, numero: str) -> dict | None:
    """La commande citée (numéro Brenor ou référence client), ou None si elle est introuvable."""
    d = boite.commande(ArgsCommande(numero=numero))
    return d["commandes"][0] if d.get("commandes") else None


def rediger_resume(modele, mail: dict, tri: Tri, service: str, client: dict | None, commande: dict | None) -> str:
    """Le seul appel au modèle après le tri : une ou deux phrases pour l'équipe."""
    faits = {"categorie": tri.categorie, "service": service, "urgence": tri.urgence,
             "client": {"code_client": client["code_client"], "raison_sociale": client["raison_sociale"]} if client else None,
             "commande_citee": tri.numero_commande, "ref_client": tri.ref_client, "facture": tri.numero_facture,
             "commande_verifiee": {k: commande[k] for k in ("numero", "statut", "livraison_prevue", "livree_le")}
             if commande else None}
    gabarit = (PROMPTS / "resume_v1.md").read_text(encoding="utf-8")
    consigne = (gabarit.replace("{service}", service).replace("{faits}", json.dumps(faits, ensure_ascii=False))
                .replace("{mail}", preparer_entree(mail)))
    r = modele.completer([{"role": "user", "content": consigne}], max_tokens=300, temperature=0)
    return r.texte.split("</think>")[-1].strip()


# ---------------------------------------------------------------- la chaîne

def traiter_chaine(modele, mail: dict, boite: OutilsBrenor, gabarit_tri: str, tri: Tri | None = None) -> ResultatChaine:
    """Traite un e-mail par une suite d'étapes fixée par le code.

    1. Trier l'e-mail (trier du module 02), sauf si un tri est fourni.
    2. Catégorie sans service (SERVICES) : s'arrêter là, sans tâche ni autre appel au modèle.
    3. Sauf pour une facture fournisseur : identifier le client par l'adresse de l'expéditeur.
    4. Suivi ou réclamation avec un numéro de commande : vérifier la commande.
    5. Rédiger le résumé (rediger_resume), le préfixer par les numéros extraits par le tri
       (commande, référence client, facture) et le couper à LIMITE_RESUME caractères.
    6. Créer la tâche par boite.executer(AppelOutil(..., "creer_tache", ...)) : service selon la
       catégorie, priorité « haute » si l'urgence est haute et « normale » sinon, code client
       trouvé à l'étape 3, références extraites par le tri. Si l'outil refuse, lever une
       RuntimeError : une chaîne échoue bruyamment, elle ne continue pas en silence.

    Chaque outil appelé est noté dans resultat.outils, dans l'ordre.
    """
    # TODO 1 : la chaîne, étape par étape, comme dans la docstring. Pas de boucle, pas de décision
    # laissée au modèle : chaque étape est du code, sauf le tri et le résumé.
    # Indices : uv run python -m evals.indice m05 1
    raise NotImplementedError("TODO 1 : traiter_chaine")
