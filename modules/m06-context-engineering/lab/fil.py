"""Un fil de discussion mis en texte pour le modèle, brut ou nettoyé.

    from brenor.fils import charger
    messages = charger("F04")
    print(estimer_tokens(en_texte(messages)))                   # le fil tel quel
    print(estimer_tokens(en_texte(fil_nettoye(messages))))      # sans citations, mentions ni réponses auto

Réduire avant de résumer : tout ce que du code peut retirer sans rien perdre (les citations
recopient des messages déjà dans le fil, les mentions légales n'apprennent rien), on le retire
avant de dépenser un appel au modèle.
"""
from __future__ import annotations

import re

# Dépend du tokeniseur et du texte : mesuré à 2,13 sur ces fils avec ministral-3:8b (sonder_contexte.py).
# Des chiffres, des références et des accents font des tokens courts. Mesure-le pour ton modèle.
CARACTERES_PAR_TOKEN = 2.1
ATTRIBUTION = re.compile(r"^Le .{5,120} a écrit :\s*$")
TRANSFERT = "---------- Message transféré ----------"
MENTION = "Ce message et ses éventuelles pièces jointes sont confidentiels"


def estimer_tokens(texte: str) -> int:
    """Une estimation, sans le tokeniseur du modèle : assez juste pour décider, pas pour facturer."""
    return round(len(texte) / CARACTERES_PAR_TOKEN)


def en_texte(messages: list[dict]) -> str:
    """Le fil en un seul texte : un bloc par message, avec son rang, sa date, son expéditeur et son objet."""
    blocs = []
    for m in messages:
        blocs.append(f"<message rang=\"{m['rang']}\" date=\"{m['date'][:16]}\" de=\"{m['nom_expediteur']} <{m['de']}>\">\n"
                     f"Objet : {m['objet']}\n\n{m['corps'].strip()}\n</message>")
    return "\n\n".join(blocs)


def nettoyer(corps: str) -> str:
    """Le texte propre d'un message : ce que son auteur a écrit, et rien d'autre.

    Retire, dans cet ordre :
    - tout ce qui suit une ligne d'attribution (« Le mardi 3 novembre 2026 à 11:16, X <x@y> a écrit : ») :
      c'est une citation d'un message déjà présent dans le fil ;
    - tout ce qui suit la ligne « ---------- Message transféré ---------- » (même raison) ;
    - les lignes citées restantes (qui commencent par « > ») ;
    - la mention légale de Brenor (le paragraphe qui commence par MENTION) et « Envoyé depuis mon mobile ».
    Puis réduit les suites de lignes vides à une seule et retire les blancs en tête et en fin.
    Garde la signature : elle dit qui parle et avec quelle fonction.
    """
    # TODO 1 : du code, pas un modèle : une boucle sur les lignes, quelques tests de chaînes, une
    # expression régulière pour les lignes vides. Les constantes ATTRIBUTION, TRANSFERT et MENTION
    # sont là pour ça. Indices : uv run python -m evals.indice m06 1
    raise NotImplementedError("TODO 1 : nettoyer")


def garder(message: dict) -> bool:
    """False pour un message qui n'apporte rien au dossier : une réponse automatique d'absence."""
    raise NotImplementedError("TODO 1 : garder")


def fil_nettoye(messages: list[dict]) -> list[dict]:
    """Les messages utiles du fil, avec leur corps nettoyé. Le rang d'origine est conservé."""
    return [m | {"corps": nettoyer(m["corps"])} for m in messages if garder(m)]
