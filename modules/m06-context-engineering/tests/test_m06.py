"""Validation du module 06, sans réseau. Lance : uv run pytest modules/m06-context-engineering

Le modèle est remplacé par un faux modèle qui renvoie une fiche ou des réponses écrites d'avance,
et enregistre ce qu'on lui envoie : on teste ce que ton code met dans le contexte. La mesure
réelle se fait avec lab/mesurer.py, puis : uv run python -m evals m06
"""

from evals.labo import preparer

preparer(__file__, "m05-workflows-ou-agents", "m04-la-boucle-d-agent", "m03-tool-use", "m02-le-prompt-comme-code",
         "m01-le-llm-comme-composant")

import json

import pytest
from fil import MENTION, en_texte, estimer_tokens, fil_nettoye, garder, nettoyer
from llm import Reponse
from questions import QUESTIONS, Reponses, correct, noter

from brenor.fils import charger, faits

REPONSES_JSON = json.dumps({q: "x" for q in QUESTIONS})


class FauxModele:
    """Renvoie des réponses JSON quand on lui pose les questions, une fiche sinon."""
    modele, fournisseur = "faux", "faux"

    def __init__(self):
        self.consignes = []

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        contenu = messages[-1]["content"]
        self.consignes.append(contenu)
        texte = REPONSES_JSON if "Questions :" in contenu else f"FICHE {len(self.consignes)}"
        return Reponse(texte=texte, fournisseur="faux", modele="faux", tokens_entree=estimer_tokens(contenu),
                       tokens_sortie=20, latence_ms=1.0)


CORPS = """Bonjour Céline,

Les 58 x OUT-10942 manquants vous seront livrés le jeudi 12 novembre.



Bien cordialement,

Camille Roux
Administration des ventes

Ce message et ses éventuelles pièces jointes sont confidentiels et destinés exclusivement à leurs destinataires.

Le mercredi 4 novembre 2026 à 07:52, Sophie Garnier <sophie.garnier@brenor.example> a écrit :
> Bonjour Céline,
> Il manque 60 x OUT-10942.
"""


# ---------------------------------------------------------------- TODO 1 : nettoyer

def test_nettoyer_retire_citation_et_mention():
    propre = nettoyer(CORPS)
    assert "jeudi 12 novembre" in propre and "Camille Roux" in propre, "le texte et la signature restent"
    assert "a écrit" not in propre and "60 x" not in propre, "la citation recopie un message déjà dans le fil"
    assert MENTION not in propre
    assert "\n\n\n" not in propre and propre == propre.strip()


def test_nettoyer_transfert_et_mobile():
    corps = "Nadia,\n\nTu valides ?\n\nEnvoyé depuis mon mobile\n\n---------- Message transféré ----------\nDe : X\n\nBonjour, 15 %."
    propre = nettoyer(corps)
    assert propre == "Nadia,\n\nTu valides ?"


def test_nettoyer_lignes_citees_isolees():
    assert nettoyer("Voir plus bas.\n> ancienne valeur : 60\nMerci") == "Voir plus bas.\nMerci"


def test_garder():
    assert garder({"auto": False}) and not garder({"auto": True})


def test_fil_nettoye_sur_un_vrai_fil():
    brut = charger("F04")
    propre = fil_nettoye(brut)
    assert all(not m["auto"] for m in propre) and len(propre) < len(brut)
    texte = en_texte(propre)
    assert estimer_tokens(texte) < 0.35 * estimer_tokens(en_texte(brut)), "le nettoyage doit diviser le fil par trois au moins"
    f = faits()["F04"]
    for valeur in (f["retour"], f["suivi"], f["commande"], f["valide_par"]):
        assert valeur in texte, f"le nettoyage a perdu {valeur}"


# ---------------------------------------------------------------- TODO 2 : compacter

def test_compacter_par_blocs():
    from strategies import compacter
    modele, messages = FauxModele(), charger("F02")
    utiles = fil_nettoye(messages)
    gabarit = "FICHE ACTUELLE : {notes}\nMESSAGES :\n{messages}"
    fiche = compacter(modele, messages, gabarit, taille_bloc=10)
    n = -(-len(utiles) // 10)
    assert len(modele.consignes) == n, "un appel par bloc"
    assert fiche == f"FICHE {n}", "la fiche finale est la dernière réponse"
    assert "FICHE 1" in modele.consignes[1], "chaque appel reçoit la fiche du précédent"
    assert all("a écrit :" not in c for c in modele.consignes), "les blocs sont nettoyés"
    assert f'rang="{utiles[0]["rang"]}"' not in modele.consignes[1], "un appel ne voit que son bloc"


def test_par_notes_repond_depuis_la_fiche():
    from strategies import par_notes
    modele = FauxModele()
    res = par_notes(modele, charger("F01"), "FICHE : {notes}\n{messages}", taille_bloc=8)
    assert res.reponses is not None and res.appels == len(modele.consignes)
    derniere = modele.consignes[-1]
    assert "Questions :" in derniere and "<message" not in derniere, "les réponses ne voient que la fiche"
    assert res.detail.startswith("FICHE")


# ---------------------------------------------------------------- TODO 3 : le gestionnaire

@pytest.mark.parametrize("fil", ["F01", "F04"])
def test_gestionnaire_dans_le_budget(fil):
    from gestionnaire import BUDGET, traiter
    modele = FauxModele()
    res = traiter(modele, charger(fil))
    assert res.reponses is not None
    assert max(res.entrees) <= BUDGET, "aucun appel ne dépasse le budget"
    if fil == "F01":
        assert res.appels == 1, "un fil court tient en un appel : pas de raison de compacter"


# ---------------------------------------------------------------- fourni : notation, agent à la demande

def test_correct():
    assert correct("nombre", 213.96, "213,96 € HT") and not correct("nombre", 7, "15 % demandé, 4 % proposé")
    assert correct("date", "2026-12-07", "lundi 7 décembre") and correct("date", "2026-12-07", "07/12/2026")
    assert not correct("date", "2026-12-07", "2 décembre")
    assert correct("nom", "Nadia Ferrand", "N. Ferrand, responsable SAV") and correct("mot", "RET-26-8109", "ret-26-8109")
    assert not correct("mot", "RET-26-8109", None)


def test_noter():
    f = faits()["F01"]
    bonnes = Reponses(**{q: str(f[cle]) for q, (cle, _, _) in QUESTIONS.items()})
    assert all(noter(f, bonnes).values()) and not any(noter(f, None).values())


def test_effacer_anciens_resultats():
    from a_la_demande import EFFACE, effacer_anciens_resultats
    openai = [{"role": "user", "content": "q"}] + [{"role": "tool", "tool_call_id": str(k), "content": f"r{k}"} for k in range(5)]
    assert effacer_anciens_resultats(openai, 2) == 3
    assert [m["content"] for m in openai[1:]] == [EFFACE] * 3 + ["r3", "r4"]
    anthropic = [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(k), "content": f"r{k}"}]}
                 for k in range(3)]
    effacer_anciens_resultats(anthropic, 1)
    assert [m["content"][0]["content"] for m in anthropic] == [EFFACE, EFFACE, "r2"]


def test_outils_du_fil():
    from a_la_demande import MAX_LECTURE, OutilsFil
    outils = OutilsFil(charger("F04"))
    assert len(outils.sommaire().splitlines()) == len(fil_nettoye(charger("F04")))
    assert outils.lire_messages(list(range(1, 20))).count("<message") == MAX_LECTURE
    assert faits()["F04"]["retour"] in outils.chercher("RET-")


class FauxAdaptateur:
    def __init__(self, script):
        self.script, self.relances = script, []

    def demarrer(self, consigne, systeme=None):
        return [{"role": "user", "content": consigne}]

    def appeler(self, messages, defs):
        return self.script.pop(0)

    def ajouter(self, messages, reponse, resultats):
        messages += [{"role": "tool", "tool_call_id": r.id, "content": r.contenu} for r in resultats]

    def relancer(self, messages, texte):
        self.relances.append(texte)
        messages.append({"role": "user", "content": texte})


def test_lire_messages_dit_ce_qu_il_n_a_pas_lu():
    from a_la_demande import OutilsFil
    texte = OutilsFil(charger("F04")).lire_messages(list(range(1, 9)))
    assert "Non lus : [6, 7, 8]" in texte


def test_a_la_demande_carnet_et_fin_verifiee(monkeypatch):
    import a_la_demande
    from adaptateurs import ReponseModele
    from outils import AppelOutil
    f = faits()["F01"]
    notes = [AppelOutil(str(k), "noter_reponse", {"question": q, "reponse": str(f[cle]), "rang": 1})
             for k, (q, (cle, _, _)) in enumerate(QUESTIONS.items())]
    script = [ReponseModele("", [AppelOutil("s", "sommaire", {})], tokens_entree=900),
              ReponseModele("", notes[:8], tokens_entree=1500),
              ReponseModele("J'ai fini.", tokens_entree=1800),          # fin refusée : q9 et q10 manquent
              ReponseModele("", notes[8:], tokens_entree=2000),
              ReponseModele("Carnet complet.", tokens_entree=2100)]
    adapt = FauxAdaptateur(script)
    monkeypatch.setattr(a_la_demande, "adaptateur", lambda modele: adapt)
    res = a_la_demande.par_a_la_demande(None, charger("F01"), garder=2)
    assert len(adapt.relances) == 1 and "q9, q10" in adapt.relances[0]
    assert res.erreur is None and all(noter(f, res.reponses).values()), "les réponses viennent du carnet"
    assert res.entrees == [900, 1500, 1800, 2000, 2100]
    assert "Carnet : 10/10" in res.detail
