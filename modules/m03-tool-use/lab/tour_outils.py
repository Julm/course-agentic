"""Un tour d'outils : le modèle choisit des outils, on les exécute, il répond avec les résultats.

C'est le protocole de base du function calling, écrit sans SDK pour les deux familles d'API.
Un seul tour : si le modèle redemande des outils après avoir vu les résultats, on s'arrête là.
Enchaîner les tours jusqu'à la fin de la tâche, c'est la boucle d'agent du module 04.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Callable

from llm import VERSION_API_ANTHROPIC, Anthropic, CompatibleOpenAI, _verifier, avec_relances
from outils import AppelOutil, ResultatOutil

Executeur = Callable[[AppelOutil], ResultatOutil]


@dataclass
class Tour:
    texte: str
    appels: list[AppelOutil] = field(default_factory=list)
    resultats: list[ResultatOutil] = field(default_factory=list)
    tokens_entree: int = 0
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    redemande_outils: bool = False   # le modèle voulait un second tour d'outils


def format_anthropic(defs: list[dict]) -> list[dict]:
    return [{"name": d["nom"], "description": d["description"], "input_schema": d["parametres"]} for d in defs]


def format_openai(defs: list[dict]) -> list[dict]:
    """TODO 4 (1/2). Les définitions au format « tools » de l'API Chat Completions."""
    raise NotImplementedError("TODO 4 : format_openai")


# ---------------------------------------------------------------- Anthropic (référence)

def un_tour_anthropic(modele: Anthropic, question: str, defs: list[dict], executer: Executeur,
                      systeme: str | None = None, max_tokens: int = 1024) -> Tour:
    """Implémentation de référence, API Messages d'Anthropic."""
    messages: list[dict] = [{"role": "user", "content": question}]
    tour = Tour(texte="")

    def appeler() -> dict:
        corps = {"model": modele.modele, "max_tokens": max_tokens, "messages": messages,
                 "tools": format_anthropic(defs), "temperature": 0}
        if systeme:
            corps["system"] = systeme
        debut = time.perf_counter()
        r = avec_relances(lambda: _verifier(modele.client.post(modele.url, json=corps, headers={
            "x-api-key": modele.cle_api, "anthropic-version": VERSION_API_ANTHROPIC})))
        tour.latence_ms += (time.perf_counter() - debut) * 1000
        tour.tokens_entree += r.get("usage", {}).get("input_tokens", 0)
        tour.tokens_sortie += r.get("usage", {}).get("output_tokens", 0)
        return r

    d = appeler()
    tour.appels = [AppelOutil(b["id"], b["name"], b.get("input") or {}) for b in d["content"] if b["type"] == "tool_use"]
    if not tour.appels:
        tour.texte = "".join(b.get("text", "") for b in d["content"] if b["type"] == "text")
        return tour
    tour.resultats = [executer(a) for a in tour.appels]
    messages.append({"role": "assistant", "content": d["content"]})
    messages.append({"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": r.id, "content": r.contenu, "is_error": r.erreur}
        for r in tour.resultats]})
    d = appeler()
    tour.texte = "".join(b.get("text", "") for b in d["content"] if b["type"] == "text")
    tour.redemande_outils = any(b["type"] == "tool_use" for b in d["content"])
    return tour


# ---------------------------------------------------------------- compatible OpenAI

def un_tour_openai(modele: CompatibleOpenAI, question: str, defs: list[dict], executer: Executeur,
                   systeme: str | None = None, max_tokens: int = 1024) -> Tour:
    """TODO 4 (2/2). Un tour d'outils avec l'API Chat Completions (OpenAI, Ollama, vLLM...).

    Contrat, vérifié par les tests :
    - premier appel avec la consigne système (si fournie), la question et les outils (format_openai) ;
    - sans appel d'outil dans la réponse : Tour avec le texte, un seul appel HTTP ;
    - sinon, exécute chaque appel demandé (il peut y en avoir plusieurs) avec executer ; des
      arguments JSON illisibles deviennent un ResultatOutil en erreur, sans appeler l'outil ;
    - renvoie au modèle son message (avec ses tool_calls) puis un message « tool » par résultat,
      relié par tool_call_id, et fait un second appel dont le texte est la réponse finale ;
    - cumule tokens et latence ; redemande_outils vaut True si le second appel redemande des outils.
    Inspire-toi de un_tour_anthropic, au-dessus. Bloqué ? uv run python -m evals.indice m03 4
    """
    raise NotImplementedError("TODO 4 : un_tour_openai")


def un_tour(modele, question: str, defs: list[dict], executer: Executeur, systeme: str | None = None) -> Tour:
    if isinstance(modele, Anthropic):
        return un_tour_anthropic(modele, question, defs, executer, systeme)
    return un_tour_openai(modele, question, defs, executer, systeme)
