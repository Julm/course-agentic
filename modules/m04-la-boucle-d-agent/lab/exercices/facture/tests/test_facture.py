from facture import Ligne, montant_ligne, total_ht, total_ttc

LIGNES = [Ligne("ELE-10081", 2, 50.0), Ligne("FIX-13044", 10, 10.0)]


def test_ligne_sans_remise():
    assert montant_ligne(Ligne("ELE-10081", 3, 12.5), 0) == 37.5


def test_ligne_avec_remise():
    assert montant_ligne(Ligne("ELE-10081", 2, 50.0), 10) == 90.0


def test_total_ht_avec_remise():
    assert total_ht(LIGNES, 10) == 180.0


def test_total_ttc_avec_remise():
    assert total_ttc(LIGNES, 10) == 216.0
