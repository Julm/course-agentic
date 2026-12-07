"""Ce que coûte une architecture : appels au modèle, tokens, latence. Fourni.

    compte = ModeleCompte(depuis_env("open_weights"))
    tri = trier(compte, mail, gabarit)          # s'utilise partout à la place du modèle
    print(compte.appels, compte.tokens_entree, compte.latence_ms)
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ModeleCompte:
    """Enveloppe un modèle (module 01) et compte chaque appel à completer."""
    interne: object
    appels: int = 0
    tokens_entree: int = 0
    tokens_sortie: int = 0
    latence_ms: float = 0.0
    journal: list[dict] = field(default_factory=list, repr=False)

    @property
    def modele(self) -> str:
        return self.interne.modele

    @property
    def fournisseur(self) -> str:
        return self.interne.fournisseur

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        r = self.interne.completer(messages, systeme=systeme, max_tokens=max_tokens, temperature=temperature,
                                   cache_systeme=cache_systeme)
        self.appels += 1
        self.tokens_entree += r.tokens_entree + r.tokens_cache_lus
        self.tokens_sortie += r.tokens_sortie
        self.latence_ms += r.latence_ms
        caracteres = len(systeme or "") + sum(len(str(m.get("content") or "")) for m in messages)
        self.journal.append({"tokens_entree": r.tokens_entree + r.tokens_cache_lus, "tokens_sortie": r.tokens_sortie,
                             "latence_ms": round(r.latence_ms), "caracteres": caracteres})
        return r
