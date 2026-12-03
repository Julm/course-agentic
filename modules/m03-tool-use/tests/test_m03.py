"""Validation du module 03, sans réseau. Lance : uv run pytest modules/m03-tool-use

S'appuie sur ton llm.py du module 01. La mesure réelle se fait avec lab/evaluer.py,
puis : uv run python -m evals m03
"""

from evals.labo import preparer

preparer(__file__, "m01-le-llm-comme-composant")

import json
import sqlite3

import httpx
import pytest

from evaluer import jeu, noter
from outils import AppelOutil, OutilsBrenor, definitions
from tour_outils import Tour, un_tour_anthropic, un_tour_openai

from brenor.erp.seed import generer
from llm import Anthropic, CompatibleOpenAI


@pytest.fixture(scope="module")
def cnx():
    c = sqlite3.connect(":memory:", check_same_thread=False)
    generer(c)
    c.row_factory = sqlite3.Row
    return c


@pytest.fixture
def boite(cnx):
    return OutilsBrenor(cnx)


def appeler(boite, nom, **arguments):
    r = boite.executer(AppelOutil("t1", nom, arguments))
    return r, (json.loads(r.contenu) if not r.erreur else None)


# ---------------------------------------------------------------- rechercher_catalogue

def test_recherche_par_reference(boite, cnx):
    ref, designation = cnx.execute("SELECT ref, designation FROM articles WHERE actif = 1 LIMIT 1 OFFSET 100").fetchone()
    r, d = appeler(boite, "rechercher_catalogue", requete=ref.lower())
    assert not r.erreur
    assert d["resultats"][0]["ref"] == ref and d["resultats"][0]["designation"] == designation
    assert set(d["resultats"][0]) >= {"ref", "designation", "prix_vente_ht", "unite", "stock"}


def test_recherche_par_mots_sans_accents_ni_casse(boite):
    _, d = appeler(boite, "rechercher_catalogue", requete="cheville metallique M8x38", limite=20)
    assert d["resultats"], "« metallique » doit trouver « métallique »"
    assert all("M8x38" in a["designation"] and "métallique" in a["designation"] for a in d["resultats"])


def test_recherche_limite_total_et_message(boite):
    _, d = appeler(boite, "rechercher_catalogue", requete="disjoncteur", limite=3)
    assert len(d["resultats"]) == 3
    assert d["total"] > 3
    assert str(d["total"]) in d["message"], "le message doit dire combien d'articles correspondent"


def test_recherche_sans_resultat_aide_le_modele(boite):
    r, d = appeler(boite, "rechercher_catalogue", requete="licorne en plutonium")
    assert not r.erreur and d["resultats"] == []
    assert len(d["message"]) > 30, "un résultat vide doit expliquer comment reformuler"


def test_recherche_stock_par_agence(boite, cnx):
    aid, ref = cnx.execute("SELECT id, ref FROM articles WHERE actif = 1 LIMIT 1 OFFSET 7").fetchone()
    attendu = cnx.execute("SELECT quantite FROM stock WHERE article_id = ? AND agence_id = 2", (aid,)).fetchone()[0]
    _, d = appeler(boite, "rechercher_catalogue", requete=ref, agence="GRE")
    assert d["resultats"][0]["stock"] == attendu
    _, d = appeler(boite, "rechercher_catalogue", requete=ref)
    assert set(d["resultats"][0]["stock"]) == {"LYO", "GRE", "STE"}


def test_recherche_prix_net_client(boite, cnx):
    ref, prix = cnx.execute("SELECT ref, prix_vente_ht FROM articles WHERE actif = 1 LIMIT 1 OFFSET 42").fetchone()
    code, remise = cnx.execute("SELECT code, remise_pct FROM clients WHERE remise_pct > 0 LIMIT 1").fetchone()
    _, d = appeler(boite, "rechercher_catalogue", requete=ref, code_client=code.lower())
    assert d["resultats"][0]["prix_net_client_ht"] == round(prix * (1 - remise / 100), 2)
    assert d["client"] == {"code_client": code, "remise_pct": remise}
    _, d = appeler(boite, "rechercher_catalogue", requete=ref)
    assert "prix_net_client_ht" not in d["resultats"][0], "sans client, pas de prix net"
    r, d = appeler(boite, "rechercher_catalogue", requete=ref, code_client="C9999")
    assert not r.erreur and d["resultats"] == [] and d["message"]


# ---------------------------------------------------------------- executer

def test_executer_outil_inconnu(boite):
    r = boite.executer(AppelOutil("x", "supprimer_client", {}))
    assert r.erreur and r.id == "x"
    assert "rechercher_catalogue" in r.contenu, "l'erreur doit lister les outils disponibles"


def test_executer_arguments_invalides(boite):
    r = boite.executer(AppelOutil("x", "rechercher_catalogue", {"requete": "vis", "limite": 500}))
    assert r.erreur and "limite" in r.contenu
    r = boite.executer(AppelOutil("x", "compte_client", {}))
    assert r.erreur


def test_executer_panne_sans_exception(boite, monkeypatch):
    def en_panne(self, args):
        raise sqlite3.OperationalError("base verrouillée")
    monkeypatch.setattr(OutilsBrenor, "commande", en_panne)
    r = boite.executer(AppelOutil("x", "commande", {"numero": "CMD-26-00001"}))
    assert r.erreur and "commande" in r.contenu


def test_executer_succes(boite):
    r, d = appeler(boite, "commande", numero="cmd-26-00001")
    assert not r.erreur and d["commandes"][0]["numero"] == "CMD-26-00001"


# ---------------------------------------------------------------- descriptions

def test_descriptions_v2():
    v1, v2 = definitions("v1"), definitions("v2")
    assert [d["nom"] for d in v2] == [d["nom"] for d in v1]
    for d in v2:
        assert len(d["description"]) >= 120, f"{d['nom']} : dis à quoi sert l'outil et quand l'utiliser"
        for nom, prop in d["parametres"]["properties"].items():
            assert prop.get("description"), f"{d['nom']}.{nom} : chaque paramètre doit être décrit"


# ---------------------------------------------------------------- un tour d'outils

def serveur(reponses, journal):
    file = list(reponses)

    def gerer(req: httpx.Request) -> httpx.Response:
        journal.append(json.loads(req.content))
        return httpx.Response(200, json=file.pop(0))
    return httpx.Client(transport=httpx.MockTransport(gerer))


def faux_executer(appel):
    from outils import ResultatOutil
    if appel.arguments.get("numero") == "CMD-26-00002":
        return ResultatOutil(appel.id, "introuvable", erreur=True)
    return ResultatOutil(appel.id, json.dumps({"statut": "livree", "numero": appel.arguments.get("numero")}))


DEFS = [{"nom": "commande", "description": "Une commande.", "parametres": {"type": "object", "properties": {
    "numero": {"type": "string"}}, "required": ["numero"]}}]


def test_tour_openai_appels_paralleles():
    journal = []
    r1 = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "a1", "type": "function", "function": {"name": "commande", "arguments": '{"numero": "CMD-26-00001"}'}},
        {"id": "a2", "type": "function", "function": {"name": "commande", "arguments": '{"numero": "CMD-26-00002"}'}}]},
        "finish_reason": "tool_calls"}], "usage": {"prompt_tokens": 50, "completion_tokens": 20}}
    r2 = {"choices": [{"message": {"role": "assistant", "content": "La première est livrée."}, "finish_reason": "stop"}],
          "usage": {"prompt_tokens": 90, "completion_tokens": 8}}
    m = CompatibleOpenAI(modele="m", client=serveur([r1, r2], journal), param_max_tokens="max_tokens")
    tour = un_tour_openai(m, "Statut des deux commandes ?", DEFS, faux_executer, systeme="Sois bref.")
    req1, req2 = journal
    assert req1["tools"] == [{"type": "function", "function": {"name": "commande", "description": "Une commande.",
                                                               "parameters": DEFS[0]["parametres"]}}]
    assert req1["messages"][0] == {"role": "system", "content": "Sois bref."}
    assert req2["messages"][-3]["role"] == "assistant" and len(req2["messages"][-3]["tool_calls"]) == 2
    outils_msgs = req2["messages"][-2:]
    assert [m["role"] for m in outils_msgs] == ["tool", "tool"]
    assert [m["tool_call_id"] for m in outils_msgs] == ["a1", "a2"]
    assert outils_msgs[1]["content"] == "introuvable"
    assert tour.texte == "La première est livrée."
    assert [a.arguments["numero"] for a in tour.appels] == ["CMD-26-00001", "CMD-26-00002"]
    assert [r.erreur for r in tour.resultats] == [False, True]
    assert (tour.tokens_entree, tour.tokens_sortie) == (140, 28)


def test_tour_openai_sans_outil():
    journal = []
    r1 = {"choices": [{"message": {"role": "assistant", "content": "Bonjour !"}, "finish_reason": "stop"}], "usage": {}}
    m = CompatibleOpenAI(modele="m", client=serveur([r1], journal))
    tour = un_tour_openai(m, "Salut", DEFS, faux_executer)
    assert tour.texte == "Bonjour !" and tour.appels == [] and len(journal) == 1


def test_tour_openai_arguments_illisibles():
    journal = []
    r1 = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "b1", "type": "function", "function": {"name": "commande", "arguments": '{"numero": CMD-26'}}]}}], "usage": {}}
    r2 = {"choices": [{"message": {"role": "assistant", "content": "Je n'ai pas pu lire la commande."}}], "usage": {}}
    m = CompatibleOpenAI(modele="m", client=serveur([r1, r2], journal))
    tour = un_tour_openai(m, "Statut ?", DEFS, faux_executer)
    assert tour.resultats[0].erreur
    assert journal[1]["messages"][-1]["role"] == "tool" and journal[1]["messages"][-1]["tool_call_id"] == "b1"
    assert tour.texte


def test_tour_anthropic_reference():
    journal = []
    r1 = {"content": [{"type": "text", "text": "Je regarde."},
                      {"type": "tool_use", "id": "tu1", "name": "commande", "input": {"numero": "CMD-26-00001"}}],
          "stop_reason": "tool_use", "usage": {"input_tokens": 30, "output_tokens": 10}}
    r2 = {"content": [{"type": "text", "text": "Elle est livrée."}], "stop_reason": "end_turn",
          "usage": {"input_tokens": 60, "output_tokens": 5}}
    m = Anthropic(modele="c", cle_api="k", client=serveur([r1, r2], journal))
    tour = un_tour_anthropic(m, "Statut ?", DEFS, faux_executer)
    assert journal[0]["tools"][0]["input_schema"] == DEFS[0]["parametres"]
    assert journal[1]["messages"][-1]["content"][0]["tool_use_id"] == "tu1"
    assert tour.texte == "Elle est livrée."


# ---------------------------------------------------------------- notation

def test_noter_et_jeux():
    q = {"id": "q", "intention": "x", "question": "?", "outils": ["commande"],
         "args": [{"outil": "commande", "egal": {"numero": "CMD-26-00001"}}],
         "attendu_tous": [{"type": "nombre", "valeur": 1234.5}, {"type": "mot", "valeur": "expedi"}], "attendu_un_de": []}
    bon = Tour(texte="Commande expédiée, montant 1 234,50 €", appels=[AppelOutil("1", "commande", {"numero": "cmd-26-00001"})])
    n = noter(q, bon)
    assert n["outils_ok"] and n["arguments_ok"] and n["reponse_ok"]
    assert not noter(q, Tour(texte="Livrée", appels=[]))["outils_ok"]
    dev, test = {q["id"] for q in jeu("dev")}, {q["id"] for q in jeu("test")}
    assert not dev & test and len(dev | test) == 41
