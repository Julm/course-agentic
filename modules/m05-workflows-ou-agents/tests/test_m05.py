"""Validation du module 05, sans réseau. Lance : uv run pytest modules/m05-workflows-ou-agents

Le modèle est remplacé par un faux modèle qui renvoie des réponses écrites d'avance (un tri en
JSON, puis un résumé). La mesure réelle se fait avec lab/mesurer.py, puis : uv run python -m evals m05
"""

from evals.labo import preparer

preparer(__file__, "m04-la-boucle-d-agent", "m03-tool-use", "m02-le-prompt-comme-code", "m01-le-llm-comme-composant")

import sqlite3
from pathlib import Path

import pytest
from boucle import FIN
from chaine import LIMITE_RESUME, traiter_chaine
from llm import Reponse
from mesure import ModeleCompte
from outils import OutilsBrenor
from schema import LigneRef, Tri

from brenor.erp.seed import generer
from brenor.mailbox import charger

BASE = Path("brenor/data/brenor.sqlite")


class FauxModele:
    modele, fournisseur = "faux", "faux"

    def __init__(self, *textes):
        self.textes = list(textes)
        self.consignes = []

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        if not self.textes:
            raise AssertionError("La chaîne a appelé le modèle plus de fois que prévu")
        self.consignes.append(messages[-1]["content"])
        return Reponse(texte=self.textes.pop(0), fournisseur="faux", modele="faux", tokens_entree=1000,
                       tokens_sortie=50, latence_ms=10.0)


def tri(categorie, urgence="normale", refs=(), **champs):
    return Tri(categorie=categorie, urgence=urgence, references=[LigneRef(ref=r, quantite=1) for r in refs],
               **champs).model_dump_json()


@pytest.fixture(scope="module")
def cnx():
    c = sqlite3.connect(":memory:", check_same_thread=False)
    generer(c)
    return c


@pytest.fixture
def boite(cnx):
    return OutilsBrenor(cnx)


GABARIT = "Trie cet e-mail :\n{mail}"


# ---------------------------------------------------------------- TODO 1 : la chaîne

def test_devis(boite):
    modele = FauxModele(tri("devis", refs=["CVC-11116", "ELE-13505"]), "Établir un devis pour le client.")
    res = traiter_chaine(modele, charger("0001"), boite, GABARIT)
    assert res.tri.categorie == "devis" and len(modele.consignes) == 2
    t = res.tache
    assert t is not None and t["service"] == "commercial" and t["priorite"] == "normale"
    assert t["code_client"] == "C0246", "le code client vient de compte_client, par l'adresse de l'expéditeur"
    assert t["references"] == ["CVC-11116", "ELE-13505"]
    assert res.outils == ["compte_client", "creer_tache"]
    assert boite.taches == [t]


def test_autre_aucune_tache_un_seul_appel(boite):
    modele = FauxModele(tri("autre", urgence="basse"))
    res = traiter_chaine(modele, charger("0008"), boite, GABARIT)
    assert res.tache is None and boite.taches == [] and res.outils == []
    assert len(modele.consignes) == 1, "pas de résumé à rédiger quand il n'y a pas de tâche"


def test_suivi_verifie_la_commande(boite):
    modele = FauxModele(tri("suivi", urgence="haute", numero_commande="BC-46969"), "Relancer le transporteur.")
    res = traiter_chaine(modele, charger("0003"), boite, GABARIT)
    assert res.outils == ["compte_client", "commande", "creer_tache"]
    assert res.commande is not None and res.commande["ref_client"] == "BC-46969"
    assert res.tache["service"] == "adv" and res.tache["priorite"] == "haute"
    assert res.resume.startswith("BC-46969"), "les numéros extraits par le tri sont garantis par le code"
    assert '"statut"' in modele.consignes[1] or "statut" in modele.consignes[1], "le résumé reçoit les faits vérifiés"


def test_facture_fournisseur_sans_compte_client(boite):
    modele = FauxModele(tri("facture_fournisseur", numero_facture="FAC-769211"), "Contrôler la facture.")
    res = traiter_chaine(modele, charger("0013"), boite, GABARIT)
    assert "compte_client" not in res.outils
    assert res.tache["service"] == "compta" and res.tache["code_client"] is None
    assert "FAC-769211" in res.tache["resume"]


def test_resume_coupe_a_la_limite(boite):
    modele = FauxModele(tri("reclamation", numero_commande="CMD-26-01183"), "x" * 900)
    res = traiter_chaine(modele, charger("0002"), boite, GABARIT)
    assert res.tache is not None and len(res.tache["resume"]) <= LIMITE_RESUME
    assert res.tache["service"] == "sav"


def test_tri_fourni_non_recalcule(boite):
    modele = FauxModele("Établir un devis.")
    deja = Tri.model_validate_json(tri("devis"))
    res = traiter_chaine(modele, charger("0001"), boite, GABARIT, tri=deja)
    assert res.tri is deja and len(modele.consignes) == 1


# ---------------------------------------------------------------- TODO 2 : le routeur

@pytest.mark.skipif(not BASE.exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_choisir_renvoie_une_architecture():
    from architectures import entree_demande, entree_email
    from routeur import choisir
    for e in (entree_email(charger("0001")), entree_email(charger("0089")), entree_demande("Vérifie la commande CMD-26-00753.")):
        assert choisir(e) in ("chaine", "agent")


@pytest.mark.skipif(not BASE.exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_routeur_suit_choisir(monkeypatch):
    import architectures
    import routeur
    vus = []
    monkeypatch.setattr(routeur, "choisir", lambda e: "agent")
    monkeypatch.setattr(architectures, "par_agent", lambda *a, **k: vus.append("agent") or
                        architectures.Sortie("agent", architectures.Execution("ok", FIN), []))
    s = architectures.par_routeur(None, architectures.entree_email(charger("0001")), GABARIT, "systeme")
    assert vus == ["agent"] and s.architecture == "routeur→agent"


# ---------------------------------------------------------------- mesure et notation (fournies)

def test_modele_compte():
    compte = ModeleCompte(FauxModele("a", "b"))
    compte.completer([{"role": "user", "content": "x"}])
    compte.completer([{"role": "user", "content": "y"}])
    assert (compte.appels, compte.tokens_entree, compte.tokens_sortie) == (2, 2000, 100)
    assert compte.modele == "faux"


@pytest.mark.skipif(not BASE.exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_chaine_notee_comme_un_agent():
    from architectures import entree_email, par_chaine
    from evaluer import charger_cas, noter
    c = next(x for x in charger_cas() if x["id"] == "e0003")
    modele = FauxModele(tri("suivi", numero_commande="BC-46969"), "Relancer le transporteur pour le client.")
    s = par_chaine(modele, entree_email(charger("0003")), GABARIT)
    assert len(s.execution.etapes) == 2, "une étape par appel au modèle"
    n = noter(c, s.execution, s.taches)
    assert n["outils_ok"] and n["taches_ok"] and n["client_ok"] and n["identifiants_ok"] and n["reussi"]
    assert n["tokens"] == 2100


@pytest.mark.skipif(not BASE.exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_chaine_tri_illisible_est_une_erreur():
    from architectures import entree_email, par_chaine
    s = par_chaine(FauxModele("pas du json", "toujours pas"), entree_email(charger("0001")), GABARIT)
    assert s.execution.erreur and s.taches == []
