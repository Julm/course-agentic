"""Quatre façons de mettre un long fil dans le contexte du modèle, pour répondre aux mêmes questions.

    brut       le fil tel quel, citations et mentions comprises : un appel (fourni)
    nettoye    le fil réduit par du code (fil.nettoyer) : un appel (fourni)
    notes      le fil lu par blocs, une fiche de dossier compactée au fur et à mesure, puis
               les réponses à partir de la seule fiche : un appel par bloc, plus un (TODO 2)
    a_la_demande   un agent qui consulte le fil avec des outils (a_la_demande.py, fourni)

Chaque stratégie renvoie un Resultat : les réponses, et ce qu'elles ont coûté.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from fil import en_texte, fil_nettoye
from llm import ErreurAPI, structurer
from mesure import ModeleCompte
from pydantic import ValidationError
from questions import Reponses, texte_questions

PROMPTS = Path(__file__).with_name("prompts")


@dataclass
class Resultat:
    reponses: Reponses | None
    appels: int = 0
    tokens_entree: int = 0          # cumulés sur tous les appels
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    entrees: list[int] = field(default_factory=list)   # tokens d'entrée de chaque appel
    detail: str = ""                # la fiche finale, ou la trace de l'agent
    erreur: str | None = None


def charger_prompt(nom: str) -> str:
    chemin = PROMPTS / f"{nom}.md"
    if not chemin.exists():
        raise SystemExit(f"prompts/{nom}.md absent. Pour la fiche : copie notes_depart.md en notes_v1.md, "
                         "puis améliore-la (TODO 2), ou lance avec --notes notes_depart.")
    return chemin.read_text(encoding="utf-8")


def bilan(compte: ModeleCompte, reponses: Reponses | None, detail: str = "", erreur: str | None = None) -> Resultat:
    return Resultat(reponses, compte.appels, compte.tokens_entree, compte.tokens_sortie, compte.latence_ms,
                    [j["tokens_entree"] for j in compte.journal], detail, erreur)


def repondre(modele, dossier: str) -> Reponses:
    """Le dernier appel de chaque stratégie : les dix questions, à partir du dossier fourni."""
    consigne = charger_prompt("repondre").replace("{dossier}", dossier).replace("{questions}", texte_questions())
    return structurer(modele, consigne, Reponses)


def _une_fois(modele, dossier: str) -> Resultat:
    compte = ModeleCompte(modele)
    try:
        return bilan(compte, repondre(compte, dossier))
    except (ErreurAPI, ValidationError) as e:
        return bilan(compte, None, erreur=f"{type(e).__name__} : {e}")


def par_brut(modele, messages: list[dict]) -> Resultat:
    return _une_fois(modele, en_texte(messages))


def par_nettoye(modele, messages: list[dict]) -> Resultat:
    return _une_fois(modele, en_texte(fil_nettoye(messages)))


# ---------------------------------------------------------------- compaction par notes

def mettre_a_jour(modele, gabarit: str, notes: str, bloc: list[dict]) -> str:
    """Un appel : la fiche actuelle et un bloc de messages nettoyés donnent la nouvelle fiche."""
    consigne = gabarit.replace("{notes}", notes or "(fiche vide : premier bloc du fil)").replace("{messages}", en_texte(bloc))
    r = modele.completer([{"role": "user", "content": consigne}], max_tokens=900, temperature=0)
    return r.texte.split("</think>")[-1].strip()


def compacter(modele, messages: list[dict], gabarit: str, taille_bloc: int = 12) -> str:
    """La fiche du dossier après lecture de tout le fil, bloc par bloc.

    Nettoie le fil (fil_nettoye), le découpe en blocs de taille_bloc messages consécutifs, et
    met la fiche à jour bloc après bloc avec mettre_a_jour : chaque appel ne voit que la fiche
    et un bloc, jamais le fil entier. Renvoie la dernière fiche.
    """
    # TODO 2 : la boucle de compaction (quelques lignes), puis ta fiche : prompts/notes_v1.md,
    # à partir de notes_depart.md. Indices : uv run python -m evals.indice m06 2
    raise NotImplementedError("TODO 2 : compacter")


def par_notes(modele, messages: list[dict], gabarit: str | None = None, taille_bloc: int = 12) -> Resultat:
    compte = ModeleCompte(modele)
    notes = ""
    try:
        notes = compacter(compte, messages, gabarit or charger_prompt("notes_v1"), taille_bloc)
        return bilan(compte, repondre(compte, notes), detail=notes)
    except (ErreurAPI, ValidationError) as e:
        return bilan(compte, None, detail=notes, erreur=f"{type(e).__name__} : {e}")
