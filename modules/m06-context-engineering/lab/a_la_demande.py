"""Récupération juste-à-temps : l'agent consulte le fil avec des outils au lieu de le recevoir. Fourni.

Trois outils sur le fil nettoyé (sommaire, lire_messages, chercher), la boucle d'agent du
module 04, et une compaction du transcript : avant chaque appel, les résultats d'outils les plus
anciens sont effacés du contexte. C'est la divulgation progressive : le modèle ne voit que ce
qu'il demande, et oublie ce qui ne sert plus.

Effacer sans prendre de notes, c'est oublier : un premier essai de cette stratégie n'a jamais
abouti, l'agent relisant ce qu'il venait d'effacer. D'où un quatrième outil, noter_reponse, qui
écrit dans un carnet tenu par le code, hors du contexte ; l'état du carnet est rappelé à la fin
de chaque résultat d'outil, et la fin n'est acceptée que lorsque les dix questions y ont une
réponse (ou null). Les réponses finales sont lues dans le carnet, pas dans le texte du modèle.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from adaptateurs import adaptateur
from boucle import FIN, boucle_agent
from fil import en_texte, fil_nettoye
from outils import AppelOutil, ResultatOutil
from questions import QUESTIONS, Reponses, normaliser, texte_questions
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
    {"nom": "noter_reponse", "description": "Note dans ton carnet la réponse à une question, dès que tu l'as trouvée. "
     "Le carnet est conservé même quand les résultats d'outils sont effacés de ton contexte. Une nouvelle note sur la "
     "même question remplace l'ancienne.", "parametres": {"type": "object", "properties": {
         "question": {"type": "string", "description": "La question, de q1 à q10."},
         "reponse": {"type": "string", "description": "La réponse courte, recopiée exactement ; « null » si "
                     "l'information est introuvable dans le fil."},
         "rang": {"type": "integer", "description": "Le rang du message d'où vient la réponse."}},
         "required": ["question", "reponse"]}},
]


class OutilsFil:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = {m["rang"]: m for m in fil_nettoye(messages)}
        self.carnet: dict[str, dict] = {}

    def etat_carnet(self) -> str:
        notees = [f"{q}={self.carnet[q]['reponse']!r}" for q in QUESTIONS if q in self.carnet]
        manquent = [q for q in QUESTIONS if q not in self.carnet]
        return (f"[Carnet : {len(notees)}/10 ; {', '.join(notees) or 'vide'}"
                f"{' ; manquent : ' + ', '.join(manquent) if manquent else ' ; complet : tu peux terminer'}]")

    def manquantes(self) -> list[str]:
        return [q for q in QUESTIONS if q not in self.carnet]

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
        texte = en_texte(choisis)
        if len(rangs) > MAX_LECTURE:   # un outil dit ce qu'il n'a pas fait
            texte += (f"\n\n[{MAX_LECTURE} messages au plus par appel : seuls les rangs {rangs[:MAX_LECTURE]} ont été lus. "
                      f"Non lus : {rangs[MAX_LECTURE:]}.]")
        return texte

    def noter_reponse(self, question: str, reponse, rang) -> str:
        q = str(question).strip().lower()
        if q not in QUESTIONS:
            raise ValueError(f"question inconnue : {question} ; de q1 à q10")
        if isinstance(reponse, str) and reponse.strip().lower() in ("null", "none", "introuvable", ""):
            reponse = None
        self.carnet[q] = {"reponse": reponse, "rang": rang}
        return f"Noté : {q} = {reponse!r}."

    def chercher(self, texte: str) -> str:
        cible, trouves = normaliser(texte), []
        for m in self.messages.values():
            for ligne in m["corps"].splitlines():
                if cible and cible in normaliser(ligne):
                    trouves.append(f"{m['rang']} | {m['date'][:10]} | {ligne.strip()[:160]}")
        return "\n".join(trouves[-30:]) or f"Aucune ligne ne contient « {texte} »."

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        """Exécute un appel, et rappelle l'état du carnet à la fin de chaque résultat."""
        a = appel.arguments
        try:
            if appel.nom == "sommaire":
                texte = self.sommaire()
            elif appel.nom == "lire_messages":
                texte = self.lire_messages([int(r) for r in a.get("rangs") or []])
            elif appel.nom == "chercher":
                texte = self.chercher(str(a.get("texte", "")))
            elif appel.nom == "noter_reponse":
                texte = self.noter_reponse(a.get("question", ""), a.get("reponse"), a.get("rang"))
            else:
                return ResultatOutil(appel.id, f"Outil inconnu : {appel.nom}. {self.etat_carnet()}", erreur=True)
        except (TypeError, ValueError) as e:
            return ResultatOutil(appel.id, f"Arguments invalides : {e} {self.etat_carnet()}", erreur=True)
        return ResultatOutil(appel.id, f"{texte}\n\n{self.etat_carnet()}")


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


def par_a_la_demande(modele, messages: list[dict], garder: int = 3, max_tours: int = 20) -> Resultat:
    outils = OutilsFil(messages)
    adapt = AdaptateurCompact(adaptateur(modele), garder)

    def verifier_fin(ex) -> str | None:   # la fin vérifiée du module 04
        manquent = outils.manquantes()
        return (f"Le carnet n'est pas complet : il manque {', '.join(manquent)}. Cherche-les, puis note-les avec "
                "noter_reponse (null si l'information est introuvable).") if manquent else None

    ex = boucle_agent(adapt, "Questions du collègue :\n" + texte_questions(), DEFINITIONS, outils.executer,
                      systeme=charger_prompt("a_la_demande"), max_tours=max_tours, max_repetitions=4,
                      verifier_fin=verifier_fin, max_relances=2)
    trace = " → ".join(f"{a.nom}({json.dumps(a.arguments, ensure_ascii=False)})" for e in ex.etapes for a in e.appels)
    res = Resultat(None, len(ex.etapes), ex.tokens_entree, ex.tokens_sortie, ex.latence_ms,
                   [e.tokens_entree for e in ex.etapes], detail=trace, erreur=ex.erreur)
    # (pas de taille de prompt par appel ici : la troncature se voit aux tokens comptés qui plafonnent)
    if ex.arret != FIN:
        res.erreur = res.erreur or f"arrêt {ex.arret}"
    # les réponses viennent du carnet, tenu par le code ; ce qui n'y est pas compte comme null
    res.reponses = Reponses(**{q: (outils.carnet[q]["reponse"] if q in outils.carnet else None) for q in QUESTIONS})
    res.detail = f"{trace}\n{outils.etat_carnet()}"
    return res
