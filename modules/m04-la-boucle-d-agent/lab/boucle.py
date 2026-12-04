"""La boucle d'agent : un modèle, des outils, et une boucle qui s'arrête au bon moment.

    from adaptateurs import adaptateur
    from boucle import boucle_agent
    execution = boucle_agent(adaptateur(modele), "Corrige les tests", defs, outils.executer,
                             systeme="...", sur_etape=print)
    print(execution.arret, execution.reponse)

Tout l'état de l'agent est explicite : la liste des messages (le transcript) et la liste des
étapes. Rien n'est caché dans le modèle ni dans le fournisseur.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field

from adaptateurs import ReponseModele  # noqa: F401  (pour ta boucle)
from llm import ErreurAPI  # noqa: F401  (pour ta boucle)
from outils import AppelOutil, ResultatOutil

# Raisons d'arrêt possibles
FIN = "fin"                    # le modèle répond sans demander d'outil : la tâche est terminée
MAX_TOURS = "max_tours"        # trop d'appels au modèle
BUDGET = "budget"              # trop de tokens consommés
REPETITION = "repetition"      # le même appel d'outil, avec les mêmes arguments, trop de fois
ERREUR_MODELE = "erreur_modele"  # l'API du modèle a échoué malgré les relances


@dataclass
class Etape:
    numero: int
    texte: str
    appels: list[AppelOutil] = field(default_factory=list)
    resultats: list[ResultatOutil] = field(default_factory=list)
    tokens_entree: int = 0
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    relance: str | None = None   # le message de verifier_fin, si la fin a été refusée


@dataclass
class Execution:
    reponse: str
    arret: str
    etapes: list[Etape] = field(default_factory=list)
    transcript: list[dict] = field(default_factory=list, repr=False)
    tokens_entree: int = 0
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    erreur: str | None = None


def signature(appel: AppelOutil) -> str:
    """Identifie un appel par son outil et ses arguments, pour repérer les répétitions."""
    return f"{appel.nom}:{json.dumps(appel.arguments, sort_keys=True, ensure_ascii=False)}"


def boucle_agent(adapt, consigne: str, defs: list[dict], executer: Callable[[AppelOutil], ResultatOutil],
                 systeme: str | None = None, max_tours: int = 12, budget_tokens: int = 80_000,
                 max_repetitions: int = 3, sur_etape: Callable[[Etape], None] | None = None,
                 verifier_fin: Callable[[Execution], str | None] | None = None, max_relances: int = 1) -> Execution:
    """Fait travailler le modèle jusqu'à ce qu'il réponde sans demander d'outil, ou qu'un garde-fou l'arrête.

    À chaque tour : un appel au modèle ; s'il ne demande aucun outil, c'est fini (arrêt FIN, sa
    réponse est le texte), sauf si verifier_fin refuse cette fin ; sinon on exécute chaque appel demandé (un appel illisible devient un
    résultat en erreur, sans exécution), on ajoute la réponse et les résultats à l'historique, et
    on recommence.

    Après chaque tour d'outils, garde_fou(ex, vus, ...) dit s'il faut s'arrêter (REPETITION,
    BUDGET) ; vus compte chaque signature d'appel demandée depuis le début. Après max_tours
    appels au modèle sans fin, l'arrêt est MAX_TOURS. Une ErreurAPI arrête la boucle avec
    ERREUR_MODELE (et le message dans erreur).

    Fin vérifiée : quand le modèle s'arrête, verifier_fin(ex) peut renvoyer un message (« aucune
    tâche n'a été créée… ») au lieu de None. La fin est alors refusée : le message est noté dans
    etape.relance, envoyé au modèle par adapt.relancer, et la boucle continue. Au plus
    max_relances fois par exécution ; au-delà, la fin est acceptée.
    Dans tous les cas, l'Execution contient toutes les étapes et le transcript complet.
    """
    # TODO 1 : la boucle. Dans l'ordre :
    #   - messages = adapt.demarrer(...), puis une Execution dont le transcript est cette liste ;
    #   - pour chaque tour : adapt.appeler, une Etape, les cumuls (tokens, latence) ;
    #   - pas d'appel d'outil : ajoute la réponse à l'historique ; c'est la fin (FIN), sauf si
    #     verifier_fin la refuse (voir la docstring : relance, puis on continue) ;
    #   - sinon : exécute chaque appel (sauf les illisibles, voir reponse.invalides), compte les
    #     signatures dans vus, ajoute réponse et résultats à l'historique, appelle sur_etape ;
    #   - puis garde_fou (TODO 2) ; après max_tours tours sans fin : MAX_TOURS.
    # Indices : uv run python -m evals.indice m04 1
    raise NotImplementedError("TODO 1 : écrire la boucle d'agent")


def garde_fou(ex: Execution, vus: dict[str, int], budget_tokens: int, max_repetitions: int) -> str | None:
    """La raison d'arrêter l'agent après un tour d'outils, ou None s'il peut continuer.

    REPETITION si un même appel (même signature) a été demandé max_repetitions fois ou plus ;
    sinon BUDGET si les tokens cumulés (entrée + sortie) dépassent budget_tokens ; sinon None.
    """
    # TODO 2 : les garde-fous. Tant que ce TODO n'est pas fait, l'agent ne s'arrête qu'à max_tours.
    # Indices : uv run python -m evals.indice m04 2
    return None


def afficher_etape(etape: Etape) -> None:
    """Affichage lisible d'une étape, pour suivre l'agent en direct."""
    if etape.texte.strip():
        print(f"\n[{etape.numero}] {etape.texte.strip()[:400]}")
    for appel, res in zip(etape.appels, etape.resultats):
        args = json.dumps(appel.arguments, ensure_ascii=False)
        print(f"  → {appel.nom}({args[:150]})")
        print(f"    {'ERREUR ' if res.erreur else ''}{res.contenu[:200]}")
    if etape.relance:
        print(f"  ↺ fin refusée : {etape.relance[:200]}")
