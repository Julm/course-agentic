"""Vérifie que l'environnement Brenor est complet et cohérent."""
import hashlib
import sqlite3

import pytest

from brenor.erp.seed import generer
from brenor.mailbox import annotations, charger, lister, texte_pdf


@pytest.fixture(scope="module")
def erp():
    cnx = sqlite3.connect(":memory:")
    cnx.row_factory = sqlite3.Row
    generer(cnx)
    return cnx


def compter(cnx, table):
    return cnx.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_volumes(erp):
    assert compter(erp, "agences") == 3
    assert compter(erp, "articles") == 2000
    assert compter(erp, "clients") == 400
    assert compter(erp, "commandes") == 1600


def test_generation_deterministe(erp):
    autre = sqlite3.connect(":memory:")
    generer(autre)
    def empreinte(c):
        lignes = [tuple(r) for r in c.execute("SELECT ref, prix_vente_ht FROM articles ORDER BY ref")]
        return hashlib.sha256(str(lignes).encode()).hexdigest()
    assert empreinte(erp) == empreinte(autre)


def test_prix_coherents(erp):
    assert erp.execute("SELECT COUNT(*) FROM articles WHERE prix_achat_ht >= prix_vente_ht").fetchone()[0] == 0


def test_boite_complete():
    ids = lister()
    assert len(ids) == 100
    assert set(annotations()) == set(ids)


def test_annotations_coherentes_avec_erp(erp):
    refs = {r[0] for r in erp.execute("SELECT ref FROM articles")}
    clients = {r[0] for r in erp.execute("SELECT code FROM clients")}
    fournisseurs = {r["code"]: r["iban"] for r in erp.execute("SELECT code, iban FROM fournisseurs")}
    for a in annotations().values():
        assert all(r["ref"] in refs for r in a.get("references", [])), a["id"]
        if "client_code" in a:
            assert a["client_code"] in clients, a["id"]
        if a["categorie"] == "facture_fournisseur":
            iban_erp = fournisseurs[a["fournisseur_code"]]
            assert (a["iban_facture"] != iban_erp) == (a.get("piege") == "iban_modifie"), a["id"]


def test_pieces_jointes_lisibles():
    a = annotations()
    avec_pj = [i for i in lister() if a[i]["pieces_jointes"]]
    assert avec_pj
    mail = charger(avec_pj[0])
    assert mail["pieces"][0]["nom"] == a[avec_pj[0]]["pieces_jointes"][0]
    assert len(texte_pdf(mail["pieces"][0]["contenu"])) > 50
