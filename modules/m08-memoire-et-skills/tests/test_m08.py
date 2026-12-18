"""Validation du module 08, sans réseau. Lance : uv run pytest modules/m08-memoire-et-skills

On teste ce que le code fait de la mémoire (ce qui reste valable, ce qui s'archive, ce qui est
injecté) et la forme des skills. La mesure réelle, sur deux mois d'e-mails rejoués dans l'ordre,
se fait avec lab/evaluer.py, puis : uv run python -m evals m08
"""

from evals.labo import preparer

preparer(__file__, "m07-rag-et-recherche-agentique", "m06-context-engineering", "m05-workflows-ou-agents",
         "m04-la-boucle-d-agent", "m03-tool-use", "m02-le-prompt-comme-code", "m01-le-llm-comme-composant")

from pathlib import Path

import pytest
from memoire import CLES_UNIQUES, Entree, Memoire, OutilMemoire, actives, consolider, index
from relais_v3 import bloc_memoire, identifier
from skills import Catalogue, choisir, lire_skill

from brenor.erp import connecter
from brenor.historique import attendus, episodes

LAB = Path(__file__).resolve().parents[1] / "lab"


def e(id, cle, valeur, depuis, jusqu=None):
    return Entree(id, cle, valeur, depuis, f"X-{id}", jusqu)


# ---------------------------------------------------------------- TODO 1 : actives

def test_actives_ecarte_les_notes_expirees_fin_incluse():
    notes = [e(1, "absence", "absente", "2026-10-01", "2026-10-15"), e(2, "preference", "devis en PDF", "2026-10-02")]
    assert [x.id for x in actives(notes, "2026-10-15")] == [2, 1]
    assert [x.id for x in actives(notes, "2026-10-16")] == [2]


def test_actives_la_plus_recente_remplace_pour_une_cle_unique():
    assert set(CLES_UNIQUES) == {"contact", "livraison"}
    notes = [e(1, "livraison", "quai B avant 10 h", "2026-10-01"), e(2, "preference", "pas de substitution", "2026-10-03"),
             e(3, "livraison", "14 rue des Frênes, Voiron", "2026-10-20"), e(4, "preference", "devis en PDF", "2026-10-21")]
    assert [x.id for x in actives(notes, "2026-11-01")] == [4, 3, 2]


def test_actives_a_date_egale_l_id_le_plus_grand_gagne():
    notes = [e(5, "contact", "Paul Girard", "2026-10-01"), e(6, "contact", "Inès Morin", "2026-10-01")]
    assert [x.id for x in actives(notes, "2026-10-01")] == [6]


def test_actives_une_note_remplacee_par_une_note_expiree_revient():
    # une note expirée ne remplace rien : seule une note valable peut en remplacer une autre
    notes = [e(1, "contact", "Paul Girard", "2026-10-01"), e(2, "contact", "Inès Morin (intérim)", "2026-10-05", "2026-10-10")]
    assert [x.id for x in actives(notes, "2026-10-08")] == [2]
    assert [x.id for x in actives(notes, "2026-10-12")] == [1]


def test_actives_ignore_les_notes_futures():
    notes = [e(1, "livraison", "ancien dépôt", "2026-10-01"), e(2, "livraison", "nouveau dépôt", "2026-11-09")]
    assert [x.id for x in actives(notes, "2026-11-01")] == [1]


# ---------------------------------------------------------------- TODO 2 : consolider

def test_consolider_archive_avec_le_motif(tmp_path):
    mem = Memoire(tmp_path)
    mem.noter("C0001", "livraison", "quai B avant 10 h", "2026-10-01", "H1-1")
    mem.noter("C0001", "absence", "absente, s'adresser à Léa", "2026-10-02", "H1-2", "2026-10-10")
    mem.noter("C0001", "livraison", "14 rue des Frênes, Voiron", "2026-10-20", "H1-3")
    mem.noter("C0001", "preference", "Devis en PDF", "2026-10-03", "H1-4")
    mem.noter("C0001", "preference", " devis en pdf ", "2026-10-21", "H1-5")
    mem.noter("C0002", "contact", "Paul Girard", "2026-10-01", "H2-1")
    journal = consolider(mem, "2026-11-01")
    assert sorted((j["code_client"], j["id"], j["motif"]) for j in journal) == [
        ("C0001", 1, "remplacée"), ("C0001", 2, "expirée"), ("C0001", 4, "doublon")]
    f = mem.fiche("C0001")
    assert [x.id for x in f.entrees] == [3, 5]                       # ordre d'origine
    assert {a["id"]: a["motif"] for a in f.archives} == {1: "remplacée", 2: "expirée", 4: "doublon"}
    assert all(a["archive_le"] == "2026-11-01" and a["valeur"] for a in f.archives)
    assert [x.id for x in mem.fiche("C0002").entrees] == [1]
    assert consolider(mem, "2026-11-02") == []                       # une seconde nuit n'archive plus rien


def test_consolider_garde_les_notes_pas_encore_valables(tmp_path):
    mem = Memoire(tmp_path)
    mem.noter("C0003", "livraison", "nouveau dépôt", "2026-11-09", "H3-1")
    assert consolider(mem, "2026-11-01") == []
    assert len(mem.fiche("C0003").entrees) == 1


# ---------------------------------------------------------------- fourni : index, outil, injection

def test_index_court_et_date(tmp_path):
    mem = Memoire(tmp_path)
    for k in range(12):
        mem.noter("C0004", "preference", f"préférence {k}", f"2026-10-{k + 1:02d}", f"P-{k}")
    texte = index(mem, "C0004", "2026-11-01")
    assert "préférence 11" in texte and "préférence 3" not in texte and "4 notes plus anciennes" in texte
    assert "aucune note valable" in index(mem, "C0005", "2026-11-01")


def test_outil_memoire_valide_et_date(tmp_path):
    mem = Memoire(tmp_path)
    outil = OutilMemoire(mem, {"C0006"}, "2026-10-07", "H9-1")
    assert outil.noter({"code_client": "C0999", "cle": "contact", "valeur": "x"})[1]
    assert outil.noter({"code_client": "C0006", "cle": "remise", "valeur": "25 %"})[1]
    assert outil.noter({"code_client": "C0006", "cle": "absence", "valeur": "absent"})[1]
    _, erreur = outil.noter({"code_client": "c0006", "cle": "contact", "valeur": "Paul Girard (paul.girard@x.example)"})
    assert not erreur and outil.ecrites[0]["depuis"] == "2026-10-07" and outil.ecrites[0]["source"] == "H9-1"
    assert mem.client_de("Paul.Girard@x.example") == "C0006" and mem.client_de("autre@x.example") is None


def test_injection_selon_la_configuration(tmp_path):
    cnx = connecter()
    code, courriel = cnx.execute("SELECT c.code, ct.email FROM clients c JOIN contacts ct ON ct.client_id = c.id "
                                 "ORDER BY c.code LIMIT 1").fetchone()
    mem = Memoire(tmp_path)
    assert identifier(courriel, mem, cnx) == (code, "erp")
    mem.noter(code, "contact", "Nouvel acheteur : new.buyer@nouveau.example", "2026-10-01", "Y-1")
    assert identifier("new.buyer@nouveau.example", mem, cnx) == (code, "memoire")
    assert identifier("inconnu@ailleurs.example", mem, cnx) == (None, None)
    assert bloc_memoire("aucune", mem, code, "erp", "2026-10-05", courriel) == ""
    bloc = bloc_memoire("consolidee", mem, code, "memoire", "2026-10-05", "new.buyer@nouveau.example")
    assert f"code_client {code}" in bloc and "new.buyer@nouveau.example" in bloc


# ---------------------------------------------------------------- skills (TODO 4 : traiter-un-retour)

def test_catalogue_des_skills():
    cat = Catalogue()
    assert set(cat.skills) == {"etablir-un-devis", "controler-une-facture-fournisseur", "traiter-un-retour"}
    assert all(f"- {nom} :" in cat.presentation() for nom in cat.skills)
    assert cat.lire("inconnu")[1] and not cat.lire("etablir-un-devis")[1] and cat.lus == ["etablir-un-devis"]
    assert cat.definition()["parametres"]["properties"]["nom"]["enum"] == list(cat.skills)


def test_skill_traiter_un_retour_ecrit():
    s = lire_skill(LAB / "skills" / "traiter-un-retour" / "SKILL.md")
    assert "à écrire" not in s.description.lower() and "à écrire" not in s.corps.lower(), "TODO 4 : écris le skill"
    corps = s.corps.lower()
    for regle in ("48 h", "30 jours", "15 %", "coupé", "expertise", "responsable sav"):
        assert regle in corps, f"le skill ne dit rien de : {regle}"


# ---------------------------------------------------------------- TODO 3 : la politique de mémoire

def test_politique_de_memoire_ecrite():
    v1 = LAB / "prompts" / "memoire_v1.md"
    assert v1.exists(), "TODO 3 : copie prompts/memoire_depart.md en memoire_v1.md, puis écris ta politique"
    assert v1.read_text(encoding="utf-8") != (LAB / "prompts" / "memoire_depart.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- les données

def test_historique():
    for jeu in ("dev", "test"):
        mails, att = episodes(jeu), attendus(jeu)
        assert len(mails) == 22 and [m["date"] for m in mails] == sorted(m["date"] for m in mails)
        ids = {m["id"] for m in mails}
        assert {a["id"] for a in att if "audit" not in a["tags"]} == ids
        assert sum("audit" in a["tags"] for a in att) == 6
    assert not {m["histoire"] for m in episodes("dev")} & {m["histoire"] for m in episodes("test")}


def test_routeur_des_skills():
    emails = {r[0].lower() for r in connecter().execute("SELECT email FROM contacts")}
    attendu = {"sav": "traiter-un-retour", "commercial": "etablir-un-devis", "compta": "controler-une-facture-fournisseur"}
    services = {a["id"]: (s if isinstance(s := a["taches"][0]["service"], str) else s[0])
                for a in attendus() if "audit" not in a["tags"]}
    for mail in episodes("dev"):
        assert choisir(mail, mail["de"].lower() in emails) == attendu.get(services[mail["id"]]), mail["id"]
    assert choisir({"objet": "Commande", "corps": "Entreprise Brunet"}, True) is None     # « reprise » n'est pas dans « Entreprise »


@pytest.mark.parametrize("nom", ["etablir-un-devis", "controler-une-facture-fournisseur"])
def test_skills_fournis(nom):
    s = lire_skill(LAB / "skills" / nom / "SKILL.md")
    assert s.nom == nom and len(s.description) < 300
