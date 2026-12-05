"""Les trois architectures, avec la même entrée et la même sortie, pour les comparer. Fourni.

    entree = entree_email(charger("0042"))         # ou entree_demande("Le client C0016 ...")
    sortie = par_chaine(modele, entree, gabarit_tri)
    sortie = par_agent(modele, entree, systeme)
    sortie = par_routeur(modele, entree, gabarit_tri, systeme)    # routeur.choisir décide

Une Sortie contient une Execution (module 04) : pour la chaîne, ses étapes sont les appels au
modèle, et les outils appelés par le code y figurent comme des appels. Les trois architectures
se notent ainsi avec la même fonction que Relais v1.
"""
from __future__ import annotations

from dataclasses import dataclass

from boucle import ERREUR_MODELE, FIN, Etape, Execution
from chaine import traiter_chaine
from llm import ErreurAPI
from mesure import ModeleCompte
from outils import AppelOutil, OutilsBrenor
from pydantic import ValidationError
from relais_v1 import consigne_demande, consigne_email, traiter

from brenor.erp import connecter

COLLABORATEUR = "collaborateur@brenor.example"


@dataclass
class Sortie:
    architecture: str          # chaine, agent, ou routeur→chaine / routeur→agent
    execution: Execution
    taches: list[dict]


def entree_email(mail: dict) -> dict:
    return {"type": "email", "mail": mail, "consigne": consigne_email(mail)}


def entree_demande(texte: str) -> dict:
    """Une demande interne. La chaîne la lit comme un e-mail d'un collaborateur ; l'agent, comme une demande."""
    mail = {"id": "demande", "de": COLLABORATEUR, "nom_expediteur": "Collaborateur Brenor", "a": "relais@brenor.example",
            "objet": "Demande interne", "date": "2026-12-01T09:00:00+01:00", "corps": texte, "pieces": []}
    return {"type": "demande", "mail": mail, "consigne": consigne_demande(texte)}


def par_chaine(modele, entree: dict, gabarit_tri: str) -> Sortie:
    compte, boite = ModeleCompte(modele), OutilsBrenor(connecter())
    ex = Execution(reponse="", arret=FIN)
    try:
        res = traiter_chaine(compte, entree["mail"], boite, gabarit_tri)
        appels = [AppelOutil(str(k), nom, {}) for k, nom in enumerate(res.outils)]
        ex.reponse = res.resume
    except (ErreurAPI, ValidationError, RuntimeError) as e:   # tri illisible, outil refusé, API en panne
        appels, ex.arret, ex.erreur = [], ERREUR_MODELE, f"{type(e).__name__} : {e}"
    # une étape par appel au modèle ; les outils appelés par le code sont rangés dans la première
    ex.etapes = [Etape(k + 1, "", appels if k == 0 else []) for k in range(max(compte.appels, 1))]
    ex.tokens_entree, ex.tokens_sortie, ex.latence_ms = compte.tokens_entree, compte.tokens_sortie, compte.latence_ms
    return Sortie("chaine", ex, boite.taches)


def par_agent(modele, entree: dict, systeme: str, descriptions: str = "v2", max_tours: int = 10) -> Sortie:
    ex, taches = traiter(modele, entree["consigne"], systeme, descriptions, max_tours=max_tours)
    return Sortie("agent", ex, taches)


def par_routeur(modele, entree: dict, gabarit_tri: str, systeme: str, descriptions: str = "v2") -> Sortie:
    from routeur import choisir
    route = choisir(entree)
    if route not in ("chaine", "agent"):
        raise ValueError(f"choisir doit renvoyer « chaine » ou « agent », pas {route!r}")
    sortie = par_chaine(modele, entree, gabarit_tri) if route == "chaine" else par_agent(modele, entree, systeme, descriptions)
    sortie.architecture = f"routeur→{route}"
    return sortie
