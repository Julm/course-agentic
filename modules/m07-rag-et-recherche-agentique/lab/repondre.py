"""Répondre à une question à partir de passages, en citant ses sources. Fourni.

Les passages sont présentés au modèle sous des numéros courts (S1, S2…) : c'est le code, pas le
modèle, qui fait la correspondance avec les sources réelles. Un numéro inventé est ignoré.
"""
from __future__ import annotations

from pathlib import Path

from corpus import Passage
from llm import _extraire_json
from pydantic import BaseModel, ValidationError

PROMPT = Path(__file__).with_name("prompts") / "repondre.md"


class ReponseCitee(BaseModel):
    reponse: str
    sources: list[str] = []


def presenter(passages: list[Passage]) -> str:
    return "\n\n".join(f"[S{n}] {p.titre} > {p.section or p.titre}\n{p.texte}" for n, p in enumerate(passages, 1))


def repondre(modele, question: str, passages: list[Passage]) -> tuple[str, list[str]]:
    """La réponse, et les sources (« doc#section ») des passages cités."""
    consigne = PROMPT.read_text(encoding="utf-8").replace("{extraits}", presenter(passages)).replace("{question}", question)
    messages = [{"role": "user", "content": consigne}]
    for tentative in range(2):
        r = modele.completer(messages, max_tokens=300, temperature=0)
        try:
            rep = ReponseCitee.model_validate_json(_extraire_json(r.texte))
            break
        except (ValidationError, ValueError) as e:
            if tentative:
                return r.texte.strip(), []
            messages += [{"role": "assistant", "content": r.texte},
                         {"role": "user", "content": f"Réponse invalide ({str(e)[:200]}). Renvoie uniquement l'objet JSON "
                                                     "avec les clés reponse et sources."}]
    numeros = [int(s.strip().upper().lstrip("[S").rstrip("]")) for s in rep.sources
               if s.strip().upper().lstrip("[S").rstrip("]").isdigit()]
    return rep.reponse, list(dict.fromkeys(passages[n - 1].source for n in numeros if 1 <= n <= len(passages)))
