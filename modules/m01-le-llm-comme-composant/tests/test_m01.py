"""Validation du module 01, sans réseau : les API sont simulées avec httpx.MockTransport.

    uv run pytest modules/m01-le-llm-comme-composant
"""

from evals.labo import preparer

preparer(__file__)

import json

import httpx
import pytest
from pydantic import BaseModel

from llm import Anthropic, CompatibleOpenAI, ErreurAPI, Reponse, avec_relances, cout, structurer


def client_simule(reponses, journal):
    """Client httpx qui renvoie les réponses données, dans l'ordre, et note chaque requête."""
    file = list(reponses)

    def gerer(requete: httpx.Request) -> httpx.Response:
        journal.append(requete)
        statut, corps, entetes = file.pop(0)
        return httpx.Response(statut, json=corps, headers=entetes or {})
    return httpx.Client(transport=httpx.MockTransport(gerer))


REPONSE_ANTHROPIC = {
    "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-test-2026",
    "content": [{"type": "text", "text": "Bonjour "}, {"type": "text", "text": "Brenor"}],
    "stop_reason": "end_turn",
    "usage": {"input_tokens": 20, "output_tokens": 5, "cache_read_input_tokens": 1800,
              "cache_creation_input_tokens": 0}}


# ---------------------------------------------------------------- Anthropic

def test_anthropic_requete():
    journal = []
    m = Anthropic(modele="claude-test", cle_api="cle-secrete", client=client_simule([(200, REPONSE_ANTHROPIC, None)], journal))
    m.completer([{"role": "user", "content": "Salut"}], systeme="Tu es l'ADV de Brenor.", max_tokens=200,
                temperature=0.2, cache_systeme=True)
    req = journal[0]
    corps = json.loads(req.content)
    assert req.url == "https://api.anthropic.com/v1/messages"
    assert req.headers["x-api-key"] == "cle-secrete"
    assert req.headers["anthropic-version"] == "2023-06-01"
    assert corps["model"] == "claude-test" and corps["max_tokens"] == 200 and corps["temperature"] == 0.2
    assert corps["messages"] == [{"role": "user", "content": "Salut"}]
    assert corps["system"][0]["text"] == "Tu es l'ADV de Brenor."
    assert corps["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_anthropic_sans_cache_ni_temperature():
    journal = []
    m = Anthropic(modele="claude-test", cle_api="k", client=client_simule([(200, REPONSE_ANTHROPIC, None)], journal))
    m.completer([{"role": "user", "content": "Salut"}], systeme="Système")
    corps = json.loads(journal[0].content)
    assert "temperature" not in corps
    assert "cache_control" not in corps["system"][0]


def test_anthropic_reponse():
    m = Anthropic(modele="claude-test", cle_api="k", client=client_simule([(200, REPONSE_ANTHROPIC, None)], []))
    r = m.completer([{"role": "user", "content": "Salut"}])
    assert r.texte == "Bonjour Brenor"
    assert (r.fournisseur, r.modele, r.arret) == ("anthropic", "claude-test-2026", "end_turn")
    assert (r.tokens_entree, r.tokens_sortie, r.tokens_cache_lus, r.tokens_cache_ecrits) == (20, 5, 1800, 0)
    assert r.latence_ms >= 0


def test_anthropic_erreur():
    m = Anthropic(modele="x", cle_api="k", client=client_simule([(429, {"error": "trop"}, {"retry-after": "3"})], []))
    with pytest.raises(ErreurAPI) as e:
        m.completer([{"role": "user", "content": "Salut"}])
    assert e.value.statut == 429 and e.value.retry_after == 3


# ---------------------------------------------------------------- OpenAI compatible (implémentation fournie)

def test_openai_cache_deduit_des_tokens_entree():
    rep = {"model": "gpt-test", "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
           "usage": {"prompt_tokens": 1200, "completion_tokens": 4, "prompt_tokens_details": {"cached_tokens": 1024}}}
    m = CompatibleOpenAI(modele="gpt-test", cle_api="k", client=client_simule([(200, rep, None)], []))
    r = m.completer([{"role": "user", "content": "x"}], systeme="s")
    assert (r.tokens_entree, r.tokens_cache_lus, r.tokens_sortie) == (176, 1024, 4)


# ---------------------------------------------------------------- coût

TARIFS = {"m-test": {"entree": 3.0, "sortie": 15.0, "cache_lecture": 0.3, "cache_ecriture": 3.75},
          "m-simple": {"entree": 1.0, "sortie": 2.0}}


def test_cout_complet():
    r = Reponse("", "x", "m-test", tokens_entree=1000, tokens_sortie=500, tokens_cache_lus=10_000, tokens_cache_ecrits=2000)
    # 1000*3 + 500*15 + 10000*0.3 + 2000*3.75 = 3000 + 7500 + 3000 + 7500 = 21000 / 1e6
    assert cout(r, TARIFS) == pytest.approx(0.021)


def test_cout_tarif_cache_par_defaut():
    r = Reponse("", "x", "m-simple", tokens_entree=1_000_000, tokens_sortie=0, tokens_cache_lus=1_000_000)
    assert cout(r, TARIFS) == pytest.approx(2.0)


def test_cout_modele_inconnu():
    assert cout(Reponse("", "x", "absent", 10, 10), TARIFS) is None


# ---------------------------------------------------------------- relances

def test_relance_sur_429_puis_succes():
    attentes, appels = [], []

    def appel():
        appels.append(1)
        if len(appels) < 3:
            raise ErreurAPI(429, "trop de requêtes")
        return "ok"
    assert avec_relances(appel, essais=4, base_s=1, dormir=attentes.append) == "ok"
    assert len(appels) == 3 and len(attentes) == 2
    assert attentes[1] > attentes[0] * 0.9 or attentes[1] >= 1  # délai croissant (aux aléas près)


def test_pas_de_relance_sur_erreur_client():
    appels = []

    def appel():
        appels.append(1)
        raise ErreurAPI(400, "requête invalide")
    with pytest.raises(ErreurAPI):
        avec_relances(appel, dormir=lambda s: None)
    assert len(appels) == 1


def test_retry_after_respecte():
    attentes = []
    etat = {"n": 0}

    def appel():
        etat["n"] += 1
        if etat["n"] == 1:
            raise ErreurAPI(529, "surcharge", retry_after=7)
        return "ok"
    avec_relances(appel, base_s=0.1, dormir=attentes.append)
    assert attentes[0] >= 7


def test_abandon_apres_n_essais():
    with pytest.raises(ErreurAPI):
        avec_relances(lambda: (_ for _ in ()).throw(ErreurAPI(503, "indispo")), essais=3, dormir=lambda s: None)


def test_relance_sur_timeout():
    etat = {"n": 0}

    def appel():
        etat["n"] += 1
        if etat["n"] == 1:
            raise httpx.ReadTimeout("lent")
        return "ok"
    assert avec_relances(appel, dormir=lambda s: None) == "ok"


# ---------------------------------------------------------------- sortie structurée

class Tri(BaseModel):
    categorie: str
    urgent: bool


class ModeleScenarise:
    fournisseur, modele = "faux", "faux"

    def __init__(self, textes):
        self.textes, self.vus = list(textes), []

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        self.vus.append([dict(m) for m in messages])
        return Reponse(self.textes.pop(0), "faux", "faux", 1, 1)


def test_structurer_direct():
    m = ModeleScenarise(['```json\n{"categorie": "devis", "urgent": true}\n```'])
    assert structurer(m, "Classe cet e-mail", Tri) == Tri(categorie="devis", urgent=True)


def test_structurer_repare_une_fois():
    m = ModeleScenarise(["Voici : devis, urgent", '{"categorie": "devis", "urgent": false}'])
    assert structurer(m, "Classe cet e-mail", Tri).categorie == "devis"
    assert len(m.vus) == 2
    assert m.vus[1][-1]["role"] == "user" and len(m.vus[1]) == 3  # l'erreur est renvoyée au modèle


def test_structurer_abandonne():
    m = ModeleScenarise(["n'importe quoi", "toujours pas"])
    with pytest.raises(Exception):
        structurer(m, "Classe cet e-mail", Tri, reparations=1)


def test_structurer_ignore_la_reflexion():
    m = ModeleScenarise(['<think>Il demande un prix, donc devis.</think>\n{"categorie": "devis", "urgent": false}'])
    assert structurer(m, "Classe cet e-mail", Tri).categorie == "devis"
