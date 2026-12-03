"""Un client LLM minimal, sans SDK : deux familles d'API, mesure des tokens, du coût et de la latence.

    from llm import depuis_env
    modele = depuis_env("anthropic")          # ou "openai", "open_weights"
    r = modele.completer([{"role": "user", "content": "Bonjour"}])
    print(r.texte, r.tokens_entree, r.latence_ms)

Pourquoi sans SDK ? Pour voir exactement ce qui part et ce qui revient. Les SDK officiels
font la même chose, avec plus de confort ; on les utilisera à partir du module 10.
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol, TypeVar

import httpx
import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

VERSION_API_ANTHROPIC = "2023-06-01"
RELANCABLES = {408, 409, 429, 500, 502, 503, 504, 529}


@dataclass
class Reponse:
    texte: str
    fournisseur: str
    modele: str
    tokens_entree: int
    tokens_sortie: int
    tokens_cache_lus: int = 0
    tokens_cache_ecrits: int = 0
    latence_ms: float = 0.0
    arret: str = ""
    brut: dict = field(default_factory=dict, repr=False)


class Modele(Protocol):
    fournisseur: str
    modele: str

    def completer(self, messages: list[dict], systeme: str | None = None, max_tokens: int = 1024,
                  temperature: float | None = None, cache_systeme: bool = False) -> Reponse: ...


class ErreurAPI(Exception):
    def __init__(self, statut: int, message: str, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {statut} : {message}")
        self.statut = statut
        self.retry_after = retry_after


def _verifier(r: httpx.Response) -> dict:
    if r.status_code >= 400:
        ra = r.headers.get("retry-after")
        raise ErreurAPI(r.status_code, r.text[:300], float(ra) if ra and ra.replace(".", "").isdigit() else None)
    return r.json()


@dataclass
class Anthropic:
    """API Messages d'Anthropic."""
    modele: str
    cle_api: str
    url: str = "https://api.anthropic.com/v1/messages"
    client: httpx.Client = field(default_factory=lambda: httpx.Client(timeout=120))
    fournisseur: str = "anthropic"

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        """TODO 1. Appelle l'API Messages et renvoie une Reponse.

        Requête : POST self.url, en-têtes x-api-key, anthropic-version (VERSION_API_ANTHROPIC),
        content-type. Corps : model, max_tokens, messages ; system sous forme de liste de blocs
        [{"type": "text", "text": ...}] avec "cache_control": {"type": "ephemeral"} si cache_systeme ;
        temperature seulement si elle est fournie.
        Réponse : passe-la à _verifier() (qui lève ErreurAPI si besoin). Le texte est la concaténation
        des blocs de type "text" de "content". Les tokens sont dans "usage" : input_tokens,
        output_tokens, cache_read_input_tokens, cache_creation_input_tokens (parfois absents ou null).
        Mesure la latence avec time.perf_counter(). Inspire-toi de CompatibleOpenAI, plus bas.
        """
        raise NotImplementedError("TODO 1 : Anthropic.completer")


@dataclass
class CompatibleOpenAI:
    """API Chat Completions d'OpenAI, et tout serveur compatible (vLLM, Ollama...). Implémentation de référence."""
    modele: str
    cle_api: str = ""
    url_base: str = "https://api.openai.com/v1"
    client: httpx.Client = field(default_factory=lambda: httpx.Client(timeout=120))
    fournisseur: str = "openai"
    # OpenAI attend max_completion_tokens ; beaucoup de serveurs open-weights attendent encore max_tokens.
    param_max_tokens: str = "max_completion_tokens"

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        # Le cache de préfixe est automatique chez OpenAI : cache_systeme est sans effet ici.
        msgs = ([{"role": "system", "content": systeme}] if systeme else []) + messages
        corps: dict = {"model": self.modele, "messages": msgs, self.param_max_tokens: max_tokens}
        if temperature is not None:
            corps["temperature"] = temperature
        entetes = {"Authorization": f"Bearer {self.cle_api}"} if self.cle_api else {}
        debut = time.perf_counter()
        r = self.client.post(f"{self.url_base.rstrip('/')}/chat/completions", json=corps, headers=entetes)
        latence = (time.perf_counter() - debut) * 1000
        d = _verifier(r)
        u = d.get("usage") or {}
        details = u.get("prompt_tokens_details") or {}
        cache = details.get("cached_tokens") or 0
        choix = d["choices"][0]
        return Reponse(texte=choix["message"].get("content") or "", fournisseur=self.fournisseur,
                       modele=d.get("model", self.modele), tokens_entree=u.get("prompt_tokens", 0) - cache,
                       tokens_sortie=u.get("completion_tokens", 0), tokens_cache_lus=cache,
                       latence_ms=latence, arret=choix.get("finish_reason") or "", brut=d)


def depuis_env(nom: str) -> Modele:
    """Construit un modèle à partir du fichier .env : "anthropic", "openai" ou "open_weights"."""
    load_dotenv()
    requis = {"anthropic": ["ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"], "openai": ["OPENAI_MODEL"],
              "open_weights": ["OPEN_WEIGHTS_BASE_URL", "OPEN_WEIGHTS_MODEL"]}.get(nom, [])
    manquants = [v for v in requis if not os.environ.get(v)]
    if manquants:
        raise SystemExit(f"Renseigne {', '.join(manquants)} dans .env (modèle : .env.example).")
    if nom == "anthropic":
        return Anthropic(modele=os.environ["ANTHROPIC_MODEL"], cle_api=os.environ["ANTHROPIC_API_KEY"])
    if nom == "openai":
        return CompatibleOpenAI(modele=os.environ["OPENAI_MODEL"], cle_api=os.environ.get("OPENAI_API_KEY", ""),
                                url_base=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    if nom == "open_weights":
        return CompatibleOpenAI(modele=os.environ["OPEN_WEIGHTS_MODEL"], url_base=os.environ["OPEN_WEIGHTS_BASE_URL"],
                                fournisseur="open_weights", param_max_tokens="max_tokens")
    raise ValueError(f"Fournisseur inconnu : {nom}")


# ---------------------------------------------------------------- coût

def charger_tarifs(chemin: Path = Path(__file__).with_name("tarifs.yaml")) -> dict:
    return yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}


def cout(r: Reponse, tarifs: dict) -> float | None:
    """Coût d'un appel en euros, à partir de tarifs en euros par million de tokens.

    tarifs[modele] = {"entree": .., "sortie": .., "cache_lecture": .., "cache_ecriture": ..}
    Les deux clés de cache sont facultatives (par défaut : tarif d'entrée). Modèle absent : None.
    """
    raise NotImplementedError("TODO 2 : cout")


# ---------------------------------------------------------------- relances

T = TypeVar("T")


def avec_relances(appel: Callable[[], T], essais: int = 4, base_s: float = 0.5, plafond_s: float = 30.0,
                  dormir: Callable[[float], None] = time.sleep) -> T:
    """Relance un appel sur les erreurs transitoires, avec un délai exponentiel et une part d'aléa.

    - Relance : statuts de RELANCABLES, délais d'attente et erreurs réseau.
    - Ne relance pas : les autres erreurs (requête invalide, clé refusée...) : elles ne passeront pas mieux.
    - Si le serveur indique Retry-After, on attend au moins ce délai.
    """
    # TODO 3 : implémente la boucle de relance. Calcule le délai avec base_s * 2 ** tentative,
    # plafonné à plafond_s et multiplié par un aléa entre 0,5 et 1 (pourquoi ? voir le cours).
    # Utilise dormir(attente), jamais time.sleep directement : les tests le remplacent.
    raise NotImplementedError("TODO 3 : avec_relances")


# ---------------------------------------------------------------- sortie structurée

M = TypeVar("M", bound=BaseModel)


def _extraire_json(texte: str) -> str:
    """Retire un éventuel raisonnement <think>…</think> et un bloc ```json ... ``` autour de la réponse."""
    t = texte.strip()
    if "</think>" in t:  # certains modèles open-weights écrivent leur réflexion dans la réponse
        t = t.rsplit("</think>", 1)[1].strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    return t.strip()


def structurer(modele: Modele, consigne: str, schema: type[M], systeme: str | None = None,
               reparations: int = 1) -> M:
    """Obtient une réponse conforme à un schéma Pydantic : on demande du JSON, on valide, on répare.

    En cas de JSON invalide ou non conforme, on renvoie l'erreur au modèle et on redemande,
    au plus `reparations` fois. Au-delà, l'erreur de validation remonte.
    """
    # TODO 4 : construis la consigne (avec le schéma JSON : schema.model_json_schema()), appelle le
    # modèle à température 0, valide avec schema.model_validate_json(_extraire_json(texte)).
    # En cas de ValidationError : ajoute la réponse fautive (rôle assistant) puis l'erreur (rôle user)
    # aux messages, et redemande. Au-delà de `reparations` tentatives, laisse remonter l'erreur.
    raise NotImplementedError("TODO 4 : structurer")
