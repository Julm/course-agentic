"""Récupération juste-à-temps : l'agent consulte le fil avec des outils au lieu de le recevoir. Fourni.

Trois outils sur le fil nettoyé (sommaire, lire_messages, chercher), la boucle d'agent du
module 04, et une compaction du transcript : avant chaque appel, les résultats d'outils les plus
anciens sont effacés du contexte (l'agent peut relire si besoin). C'est la divulgation
progressive : le modèle ne voit que ce qu'il demande, et oublie ce qui ne sert plus.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from adaptateurs import adaptateur
from boucle import FIN, boucle_agent
from fil import en_texte, fil_nettoye
from llm import _extraire_json
from outils import AppelOutil, ResultatOutil
from pydantic import ValidationError
from questions import Reponses, normaliser, texte_questions
from strategies import Resultat, charger_prompt

EFFACE = "[Résultat effacé du contexte pour faire de la place. Relance l'outil si tu en as encore besoin.]"
MAX_LECTURE = 5

DEFINITIONS = [
    {"nom": "sommaire", "description": "Liste les messages du fil : rang, date, expéditeur, objet et début du texte. "
     "À appeler en premier pour savoir où chercher.", "parametres": {"type": "object", "properties": {}}},
    {"nom": "lire_messages", "description": f"Renvoie le texte complet (nettoyé) de messages du fil, {MAX_LECTURE} au plus "
     "par appel.", "parametres": {"type": "object", "properties": {"rangs": {
         "type": "array", "items": {"type": "integer"}, "description": "Les rangs des messages à lire, par exemple [1, 14, 52]."}},
         "required": ["rangs"]}},
    {"nom": "chercher", "description": "Cherche un mot ou un numéro dans tout le fil et renvoie les rangs et les lignes "
     "qui le contiennent, du plus ancien au plus récent.", "parametres": {"type": "object", "properties": {
         "texte": {"type": "string", "description": "Le mot ou le numéro, par exemple « avoir », « suivi » ou « RET- »."}},
         "required": ["texte"]}},
]


class OutilsFil:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = {m["rang"]: m for m in fil_nettoye(messages)}

    def sommaire(self) -> str:
        lignes = []
        for m in self.messages.values():
            debut = " ".join(ligne for ligne in m["corps"].splitlines()[1:4] if ligne.strip())[:90]
            lignes.append(f"{m['rang']} | {m['date'][:10]} | {m['nom_expediteur']} | {m['objet'][:60]} | {debut}")
        return "\n".join(lignes)

    def lire_messages(self, rangs: list[int]) -> str:
        choisis = [self.messages[r] for r in rangs[:MAX_LECTURE] if r in self.messages]
        if not choisis:
            return "Aucun de ces rangs n'existe. Consulte le sommaire."
        return en_texte(choisis)

    def chercher(self, texte: str) -> str:
        cible, trouves = normaliser(texte), []
        for m in self.messages.values():
            for ligne in m["corps"].splitlines():
                if cible and cible in normaliser(ligne):
                    trouves.append(f"{m['rang']} | {m['date'][:10]} | {ligne.strip()[:160]}")
        return "\n".join(trouves[-30:]) or f"Aucune ligne ne contient « {texte} »."

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        try:
            if appel.nom == "sommaire":
                return ResultatOutil(appel.id, self.sommaire())
            if appel.nom == "lire_messages":
                rangs = appel.arguments.get("rangs") or []
                return ResultatOutil(appel.id, self.lire_messages([int(r) for r in rangs]))
            if appel.nom == "chercher":
                return ResultatOutil(appel.id, self.chercher(str(appel.arguments.get("texte", ""))))
            return ResultatOutil(appel.id, f"Outil inconnu : {appel.nom}.", erreur=True)
        except (TypeError, ValueError) as e:
            return ResultatOutil(appel.id, f"Arguments invalides : {e}", erreur=True)


@dataclass
class AdaptateurCompact:
    """S'intercale entre la boucle et l'adaptateur : efface les vieux résultats d'outils avant chaque appel."""
    interne: object
    garder: int = 3

    def demarrer(self, consigne, systeme=None):
        return self.interne.demarrer(consigne, systeme)

    def ajouter(self, messages, reponse, resultats):
        self.interne.ajouter(messages, reponse, resultats)

    def relancer(self, messages, texte):
        self.interne.relancer(messages, texte)

    def appeler(self, messages, defs):
        effacer_anciens_resultats(messages, self.garder)
        return self.interne.appeler(messages, defs)


def effacer_anciens_resultats(messages: list[dict], garder: int) -> int:
    """Remplace le contenu des résultats d'outils, sauf les `garder` derniers. Renvoie le nombre effacé."""
    emplacements = []   # (message, bloc ou None) pour chaque résultat d'outil, dans l'ordre
    for m in messages:
        if m.get("role") == "tool":                                      # Chat Completions
            emplacements.append((m, None))
        elif m.get("role") == "user" and isinstance(m.get("content"), list):   # Messages d'Anthropic
            emplacements += [(m, b) for b in m["content"] if b.get("type") == "tool_result"]
    efface = 0
    for m, bloc in emplacements[:max(0, len(emplacements) - garder)]:
        cible = bloc if bloc is not None else m
        if cible.get("content") != EFFACE:
            cible["content"] = EFFACE
            efface += 1
    return efface


def par_a_la_demande(modele, messages: list[dict], garder: int = 3, max_tours: int = 14) -> Resultat:
    outils = OutilsFil(messages)
    adapt = AdaptateurCompact(adaptateur(modele), garder)
    ex = boucle_agent(adapt, "Questions du collègue :\n" + texte_questions(), DEFINITIONS, outils.executer,
                      systeme=charger_prompt("a_la_demande"), max_tours=max_tours)
    trace = " → ".join(f"{a.nom}({json.dumps(a.arguments, ensure_ascii=False)})" for e in ex.etapes for a in e.appels)
    res = Resultat(None, len(ex.etapes), ex.tokens_entree, ex.tokens_sortie, ex.latence_ms,
                   [e.tokens_entree for e in ex.etapes], detail=trace, erreur=ex.erreur)
    if ex.arret != FIN:
        res.erreur = res.erreur or f"arrêt {ex.arret}"
    try:
        res.reponses = Reponses.model_validate(json.loads(_extraire_json(ex.reponse)))
    except (ValueError, ValidationError) as e:
        res.erreur = res.erreur or f"réponse finale illisible : {e}"
    return res
