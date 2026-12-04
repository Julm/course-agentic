"""Adaptateurs : la même boucle d'agent, quelle que soit l'API. Fourni.

Le protocole d'appel d'outils est acquis depuis le module 03. Ici, il est rangé derrière trois
opérations, pour que la boucle (boucle.py) ne sache rien des formats de chaque fournisseur :

    messages = adapt.demarrer(consigne, systeme)        # l'historique initial
    reponse = adapt.appeler(messages, defs)             # un appel au modèle
    adapt.ajouter(messages, reponse, resultats)         # la réponse et les résultats d'outils
    adapt.relancer(messages, texte)                     # un message de ton code, quand le modèle s'arrête trop tôt
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from llm import VERSION_API_ANTHROPIC, Anthropic, ErreurAPI, _verifier, avec_relances
from outils import AppelOutil, ResultatOutil


@dataclass
class ReponseModele:
    texte: str
    appels: list[AppelOutil] = field(default_factory=list)
    invalides: dict[str, str] = field(default_factory=dict)   # id d'appel -> pourquoi il est illisible
    tokens_entree: int = 0
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    brut: dict = field(default_factory=dict, repr=False)


class AdaptateurAnthropic:
    def __init__(self, modele: Anthropic, max_tokens: int = 2048) -> None:
        self.modele, self.max_tokens, self.systeme = modele, max_tokens, None

    def demarrer(self, consigne: str, systeme: str | None = None) -> list[dict]:
        self.systeme = systeme
        return [{"role": "user", "content": consigne}]

    def appeler(self, messages: list[dict], defs: list[dict]) -> ReponseModele:
        corps = {"model": self.modele.modele, "max_tokens": self.max_tokens, "messages": messages, "temperature": 0,
                 "tools": [{"name": d["nom"], "description": d["description"], "input_schema": d["parametres"]}
                           for d in defs]}
        if self.systeme:
            corps["system"] = self.systeme
        debut = time.perf_counter()
        d = avec_relances(lambda: _verifier(self.modele.client.post(self.modele.url, json=corps, headers={
            "x-api-key": self.modele.cle_api, "anthropic-version": VERSION_API_ANTHROPIC})))
        u = d.get("usage", {})
        return ReponseModele(
            texte="".join(b.get("text", "") for b in d["content"] if b["type"] == "text"),
            appels=[AppelOutil(b["id"], b["name"], b.get("input") or {}) for b in d["content"] if b["type"] == "tool_use"],
            tokens_entree=u.get("input_tokens", 0), tokens_sortie=u.get("output_tokens", 0),
            latence_ms=(time.perf_counter() - debut) * 1000, brut=d)

    def ajouter(self, messages: list[dict], reponse: ReponseModele, resultats: list[ResultatOutil]) -> None:
        messages.append({"role": "assistant", "content": reponse.brut["content"]})
        if resultats:
            messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": r.id, "content": r.contenu, "is_error": r.erreur}
                for r in resultats]})

    def relancer(self, messages: list[dict], texte: str) -> None:
        messages.append({"role": "user", "content": texte})


class AdaptateurOpenAI:
    """API Chat Completions : OpenAI, Ollama, vLLM..."""

    def __init__(self, modele, max_tokens: int = 2048) -> None:
        self.modele, self.max_tokens = modele, max_tokens

    def demarrer(self, consigne: str, systeme: str | None = None) -> list[dict]:
        return ([{"role": "system", "content": systeme}] if systeme else []) + [{"role": "user", "content": consigne}]

    def appeler(self, messages: list[dict], defs: list[dict]) -> ReponseModele:
        m = self.modele
        corps = {"model": m.modele, "messages": messages, "temperature": 0, m.param_max_tokens: self.max_tokens,
                 "tools": [{"type": "function", "function": {"name": d["nom"], "description": d["description"],
                                                             "parameters": d["parametres"]}} for d in defs]}
        entetes = {"Authorization": f"Bearer {m.cle_api}"} if m.cle_api else {}
        debut = time.perf_counter()
        d = avec_relances(lambda: _verifier(m.client.post(f"{m.url_base.rstrip('/')}/chat/completions",
                                                          json=corps, headers=entetes)))
        msg = d["choices"][0]["message"]
        reponse = ReponseModele(texte=msg.get("content") or "", latence_ms=(time.perf_counter() - debut) * 1000,
                                tokens_entree=(d.get("usage") or {}).get("prompt_tokens", 0),
                                tokens_sortie=(d.get("usage") or {}).get("completion_tokens", 0), brut=msg)
        for k, c in enumerate(msg.get("tool_calls") or []):
            c["id"] = c.get("id") or f"appel_{k}"
            brut = c["function"].get("arguments") or "{}"
            try:
                args = json.loads(brut) if isinstance(brut, str) else brut
            except json.JSONDecodeError:
                args = {}
                reponse.invalides[c["id"]] = f"Arguments JSON illisibles : {brut[:200]}"
            reponse.appels.append(AppelOutil(c["id"], c["function"]["name"], args))
        return reponse

    def ajouter(self, messages: list[dict], reponse: ReponseModele, resultats: list[ResultatOutil]) -> None:
        messages.append({"role": "assistant", "content": reponse.brut.get("content"),
                         **({"tool_calls": reponse.brut["tool_calls"]} if reponse.brut.get("tool_calls") else {})})
        messages += [{"role": "tool", "tool_call_id": r.id, "content": r.contenu} for r in resultats]

    def relancer(self, messages: list[dict], texte: str) -> None:
        messages.append({"role": "user", "content": texte})


def adaptateur(modele) -> AdaptateurAnthropic | AdaptateurOpenAI:
    return AdaptateurAnthropic(modele) if isinstance(modele, Anthropic) else AdaptateurOpenAI(modele)


__all__ = ["AdaptateurAnthropic", "AdaptateurOpenAI", "ErreurAPI", "ReponseModele", "adaptateur"]
