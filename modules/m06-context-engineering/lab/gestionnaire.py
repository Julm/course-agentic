"""Le gestionnaire de contexte de Relais : choisir, pour chaque dossier, comment le faire tenir.

Relais n'a pas tout le contexte pour lui : avec un modèle local à 8 192 tokens, la consigne, les
outils et l'e-mail en cours en prennent déjà une bonne part. BUDGET est ce qui reste pour un
appel qui reprend un dossier, consigne de réponse comprise.
"""
from __future__ import annotations

from a_la_demande import par_a_la_demande  # noqa: F401
from fil import en_texte, estimer_tokens, fil_nettoye  # noqa: F401
from strategies import Resultat, charger_prompt, par_nettoye, par_notes  # noqa: F401

BUDGET = 5000          # tokens d'entrée par appel, au plus
CONSIGNE = 700         # ce que coûtent la consigne de réponse et les questions, à peu près


def traiter(modele, messages: list[dict]) -> Resultat:
    """Répond aux questions sur un fil en restant dans BUDGET à chaque appel.

    La stratégie est à toi, et doit se justifier par tes mesures. Contrainte : aucun appel ne
    dépasse BUDGET tokens d'entrée (le rapport le vérifie avec les tokens comptés par l'API).
    """
    # TODO 3 : ta stratégie, justifiée par tes mesures (comparer.py). Les briques sont prêtes :
    # par_nettoye, par_notes, par_a_la_demande, estimer_tokens. Indices : uv run python -m evals.indice m06 3
    raise NotImplementedError("TODO 3 : traiter")
