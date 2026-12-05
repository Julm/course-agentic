"""Validation du module 04, sans réseau. Lance : uv run pytest modules/m04-la-boucle-d-agent

Le modèle est remplacé par un faux adaptateur qui joue un scénario écrit d'avance : on teste ta
boucle, pas un modèle. La mesure réelle se fait avec lab/nano_agent.py et lab/evaluer.py, puis :
uv run python -m evals m04
"""

from evals.labo import preparer

preparer(__file__, "m03-tool-use", "m02-le-prompt-comme-code", "m01-le-llm-comme-composant")

import json
import os
import sys
from pathlib import Path

import boucle as b
import pytest
from adaptateurs import ReponseModele
from boucle import (
    BUDGET,
    ERREUR_MODELE,
    FIN,
    MAX_TOURS,
    REPETITION,
    Execution,
    boucle_agent,
    garde_fou,
    signature,
)
from llm import ErreurAPI
from outils import AppelOutil, ResultatOutil
from outils_code import LIMITE_SORTIE, ArgsCommande, OutilsCode

LAB = Path(__file__).resolve().parents[1] / "lab"


class FauxAdaptateur:
    """Joue une liste de réponses (ou d'exceptions) et enregistre tout ce que la boucle lui transmet."""

    def __init__(self, script):
        self.script = list(script)
        self.ajouts = []

    def demarrer(self, consigne, systeme=None):
        self.systeme = systeme
        return [{"role": "user", "content": consigne}]

    def appeler(self, messages, defs):
        if not self.script:
            raise AssertionError("La boucle a appelé le modèle plus de fois que prévu")
        r = self.script.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    def ajouter(self, messages, reponse, resultats):
        self.ajouts.append((reponse, list(resultats)))
        messages.append({"role": "assistant", "texte": reponse.texte})
        if resultats:
            messages.append({"role": "outils", "resultats": [r.contenu for r in resultats]})

    def relancer(self, messages, texte):
        self.relances = getattr(self, "relances", []) + [texte]
        messages.append({"role": "user", "content": texte})


def rep(texte="", *appels, entree=100, sortie=10, invalides=None):
    return ReponseModele(texte, list(appels), invalides or {}, entree, sortie, 5.0)


def appel(ident, nom="lire_fichier", **arguments):
    return AppelOutil(ident, nom, arguments or {"chemin": "a.py"})


class Executeur:
    def __init__(self):
        self.recus = []

    def __call__(self, a):
        self.recus.append(a)
        return ResultatOutil(a.id, f"résultat de {a.nom} {json.dumps(a.arguments, sort_keys=True)}")


# ---------------------------------------------------------------- TODO 1 : la boucle

def test_reponse_directe_sans_outil():
    adapt, executer = FauxAdaptateur([rep("Rien à faire.")]), Executeur()
    ex = boucle_agent(adapt, "Bonjour", [], executer, systeme="Tu es un test.")
    assert ex.arret == FIN and ex.reponse == "Rien à faire."
    assert len(ex.etapes) == 1 and ex.etapes[0].appels == [] and executer.recus == []
    assert adapt.systeme == "Tu es un test."


def test_un_outil_puis_la_reponse():
    adapt, executer = FauxAdaptateur([rep("Je lis.", appel("a1")), rep("C'est fait.")]), Executeur()
    ex = boucle_agent(adapt, "Lis a.py", [], executer)
    assert ex.arret == FIN and ex.reponse == "C'est fait."
    assert [a.id for a in executer.recus] == ["a1"]
    assert len(ex.etapes) == 2
    assert [r.id for r in ex.etapes[0].resultats] == ["a1"]
    reponse, resultats = adapt.ajouts[0]
    assert reponse.texte == "Je lis." and [r.id for r in resultats] == ["a1"], \
        "la réponse du modèle et les résultats doivent être ajoutés à l'historique avant l'appel suivant"


def test_plusieurs_appels_dans_le_meme_tour():
    adapt = FauxAdaptateur([rep("", appel("a1"), appel("a2", "lister_fichiers", dossier=".")), rep("Fini.")])
    executer = Executeur()
    ex = boucle_agent(adapt, "x", [], executer)
    assert [a.id for a in executer.recus] == ["a1", "a2"]
    assert [r.id for r in ex.etapes[0].resultats] == ["a1", "a2"]
    assert len(adapt.ajouts[0][1]) == 2, "les résultats d'un même tour partent ensemble"


def test_tokens_latence_et_transcript_cumules():
    adapt = FauxAdaptateur([rep("", appel("a1"), entree=1000, sortie=50), rep("Fini.", entree=1200, sortie=30)])
    ex = boucle_agent(adapt, "x", [], Executeur())
    assert (ex.tokens_entree, ex.tokens_sortie) == (2200, 80)
    assert ex.latence_ms == pytest.approx(10.0)
    assert ex.etapes[1].tokens_entree == 1200
    assert ex.transcript[0] == {"role": "user", "content": "x"}
    assert len(ex.transcript) >= 3, "le transcript est la liste de messages, enrichie à chaque tour"


def test_appel_illisible_non_execute():
    a = appel("a1")
    adapt = FauxAdaptateur([rep("", a, invalides={"a1": "Arguments JSON illisibles : {chemin"}), rep("Désolé.")])
    executer = Executeur()
    ex = boucle_agent(adapt, "x", [], executer)
    assert executer.recus == [], "un appel aux arguments illisibles ne doit pas être exécuté"
    r = ex.etapes[0].resultats[0]
    assert r.id == "a1" and r.erreur and "illisibles" in r.contenu
    assert ex.arret == FIN


def test_max_tours():
    script = [rep("", appel(f"a{k}", chemin=f"f{k}.py")) for k in range(4)]
    ex = boucle_agent(FauxAdaptateur(script), "x", [], Executeur(), max_tours=4)
    assert ex.arret == MAX_TOURS and len(ex.etapes) == 4


def test_erreur_api_arrete_proprement():
    adapt = FauxAdaptateur([rep("", appel("a1")), ErreurAPI(503, "surcharge")])
    ex = boucle_agent(adapt, "x", [], Executeur())
    assert ex.arret == ERREUR_MODELE and "503" in ex.erreur
    assert len(ex.etapes) == 1, "les étapes déjà faites restent dans l'exécution"


def test_sur_etape_appelee_a_chaque_tour():
    vues = []
    boucle_agent(FauxAdaptateur([rep("", appel("a1")), rep("Fini.")]), "x", [], Executeur(), sur_etape=vues.append)
    assert [e.numero for e in vues] == [1, 2]


def test_fin_refusee_puis_acceptee():
    adapt = FauxAdaptateur([rep("J'ai créé la tâche."), rep("", appel("a1", "creer_tache")), rep("Tâche T-0001 créée.")])
    executer = Executeur()

    def faites():
        return [a for a in executer.recus if a.nom == "creer_tache"]

    def verifier_fin(ex):
        return None if faites() else "Aucune tâche n'a été créée."

    ex = boucle_agent(adapt, "x", [], executer, verifier_fin=verifier_fin)
    assert ex.arret == FIN and ex.reponse == "Tâche T-0001 créée."
    assert len(ex.etapes) == 3 and ex.etapes[0].relance == "Aucune tâche n'a été créée."
    assert adapt.relances == ["Aucune tâche n'a été créée."], "le message part au modèle par adapt.relancer"
    assert ex.etapes[2].relance is None


def test_fin_refusee_au_plus_max_relances():
    adapt = FauxAdaptateur([rep("Fini."), rep("Toujours fini."), rep("Encore.")])
    ex = boucle_agent(adapt, "x", [], Executeur(), verifier_fin=lambda ex: "Non.", max_relances=1)
    assert ex.arret == FIN and ex.reponse == "Toujours fini." and len(ex.etapes) == 2
    assert len(adapt.script) == 1, "après max_relances, la fin est acceptée"


# ---------------------------------------------------------------- TODO 2 : les garde-fous

def test_signature_ignore_l_ordre_des_arguments():
    assert signature(AppelOutil("1", "f", {"a": 1, "b": 2})) == signature(AppelOutil("2", "f", {"b": 2, "a": 1}))


def test_garde_fou_unitaire():
    ex = Execution(reponse="", arret=FIN, tokens_entree=900, tokens_sortie=50)
    assert garde_fou(ex, {"f:{}": 2}, budget_tokens=1000, max_repetitions=3) is None
    assert garde_fou(ex, {"f:{}": 3}, budget_tokens=1000, max_repetitions=3) == REPETITION
    ex.tokens_sortie = 101
    assert garde_fou(ex, {"f:{}": 1}, budget_tokens=1000, max_repetitions=3) == BUDGET


def test_repetition_dans_la_boucle():
    script = [rep("", appel(f"a{k}", chemin="meme.py")) for k in range(5)]
    ex = boucle_agent(FauxAdaptateur(script), "x", [], Executeur(), max_repetitions=3)
    assert ex.arret == REPETITION and len(ex.etapes) == 3


def test_budget_dans_la_boucle():
    script = [rep("", appel(f"a{k}", chemin=f"f{k}.py"), entree=4000) for k in range(5)]
    ex = boucle_agent(FauxAdaptateur(script), "x", [], Executeur(), budget_tokens=10_000)
    assert ex.arret == BUDGET and len(ex.etapes) == 3


# ---------------------------------------------------------------- TODO 3 : les outils du nano-agent

@pytest.fixture
def projet(tmp_path):
    racine = tmp_path / "projet"
    (racine / "pkg").mkdir(parents=True)
    (racine / "pkg" / "a.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("ne pas lire", encoding="utf-8")
    return OutilsCode(racine)


def test_chemin_sur_accepte_l_interieur(projet):
    assert projet.chemin_sur("pkg/a.py") == projet.racine / "pkg" / "a.py"
    assert projet.chemin_sur("pkg/../pkg/a.py") == projet.racine / "pkg" / "a.py"
    assert projet.chemin_sur(".") == projet.racine


@pytest.mark.parametrize("chemin", ["../secret.txt", "pkg/../../secret.txt", "/etc/passwd"])
def test_chemin_sur_refuse_l_exterieur(projet, chemin):
    with pytest.raises(ValueError):
        projet.chemin_sur(chemin)


@pytest.mark.skipif(sys.platform == "win32", reason="liens symboliques")
def test_chemin_sur_refuse_un_lien_vers_l_exterieur(projet):
    os.symlink(projet.racine.parent / "secret.txt", projet.racine / "lien.txt")
    with pytest.raises(ValueError):
        projet.chemin_sur("lien.txt")


def test_outils_refusent_l_exterieur_sans_exception(projet):
    r = projet.executer(AppelOutil("1", "lire_fichier", {"chemin": "../secret.txt"}))
    assert r.erreur and "ne pas lire" not in r.contenu
    r = projet.executer(AppelOutil("2", "ecrire_fichier", {"chemin": "../pirate.txt", "contenu": "x"}))
    assert r.erreur and not (projet.racine.parent / "pirate.txt").exists()


def test_lire_ecrire_dans_le_projet(projet):
    r = projet.executer(AppelOutil("1", "ecrire_fichier", {"chemin": "pkg/b.py", "contenu": "Y = 2\n"}))
    assert not r.erreur
    r = projet.executer(AppelOutil("2", "lire_fichier", {"chemin": "pkg/b.py"}))
    assert json.loads(r.contenu)["contenu"] == "Y = 2\n"


def test_commande_code_retour_et_sortie(projet):
    d = projet.executer_commande(ArgsCommande(commande=f'"{sys.executable}" -c "print(42)"'))
    assert d["code_retour"] == 0 and "42" in d["sortie"]
    d = projet.executer_commande(ArgsCommande(
        commande=f'"{sys.executable}" -c "import sys; sys.stderr.write(\'aie\'); sys.exit(3)"'))
    assert d["code_retour"] == 3 and "aie" in d["sortie"], "stderr compte autant que stdout"


def test_commande_dans_la_racine(projet):
    d = projet.executer_commande(ArgsCommande(commande=f'"{sys.executable}" -c "import os; print(os.getcwd())"'))
    assert Path(d["sortie"].strip()).resolve() == projet.racine


def test_commande_delai_depasse(projet):
    d = projet.executer_commande(ArgsCommande(commande=f'"{sys.executable}" -c "import time; time.sleep(5)"', delai_s=1))
    assert d["code_retour"] is None and "1 s" in d["sortie"]


def test_commande_sortie_longue_tronquee_par_le_debut(projet):
    d = projet.executer_commande(ArgsCommande(
        commande=f'"{sys.executable}" -c "print(\'a\' * 10000); print(\'FIN DES TESTS\')"'))
    assert len(d["sortie"]) <= LIMITE_SORTIE + 100
    assert "FIN DES TESTS" in d["sortie"], "on garde la fin : c'est là que pytest résume"


# ---------------------------------------------------------------- le nano-agent, de bout en bout (fourni)

def test_nano_agent_scenario_complet(monkeypatch):
    import nano_agent
    correction = (LAB / "exercices" / "facture" / "facture.py").read_text(encoding="utf-8").replace(
        "return round(total * (1 - remise_pct / 100), 2)", "return round(total, 2)")
    script = [
        rep("", AppelOutil("1", "executer_commande", {"commande": f'"{sys.executable}" -m pytest -q'})),
        rep("", AppelOutil("2", "lire_fichier", {"chemin": "facture.py"})),
        rep("", AppelOutil("3", "ecrire_fichier", {"chemin": "facture.py", "contenu": correction})),
        rep("", AppelOutil("4", "executer_commande", {"commande": f'"{sys.executable}" -m pytest -q'})),
        rep("La remise était appliquée deux fois dans total_ht."),
    ]
    adapt = FauxAdaptateur(script)
    monkeypatch.setattr(nano_agent, "adaptateur", lambda modele: adapt)
    original = (LAB / "exercices" / "facture" / "facture.py").read_bytes()
    r = nano_agent.une_execution(None, LAB / "exercices" / "facture", bavard=False)
    assert r["arret"] == FIN and r["reussi"], r
    sortie_tests = json.loads(adapt.ajouts[0][1][0].contenu)
    assert sortie_tests["code_retour"] != 0 and "failed" in sortie_tests["sortie"]
    assert (LAB / "exercices" / "facture" / "facture.py").read_bytes() == original, "l'original ne bouge jamais"


# ---------------------------------------------------------------- Relais v1 et son évaluation (fournis)

def test_jeu_de_cas():
    from evaluer import charger_cas
    cas = charger_cas()
    assert len(cas) == 33 and sum(c["type"] == "email" for c in cas) == 30
    test = charger_cas("test")
    assert {c["categorie"] for c in test} >= {"devis", "commande", "suivi", "reclamation", "facture_fournisseur", "autre"}
    assert any(not c["taches"] for c in test), "le jeu de test contient des cas où il ne faut rien faire"


def test_noter():
    from evaluer import charger_cas, noter
    c = next(x for x in charger_cas() if x["id"] == "d01")
    ex = Execution(reponse="Tâche T-0001 créée.", arret=FIN, etapes=[
        b.Etape(1, "", [AppelOutil("1", "commande", {"numero": "CMD-26-00706"})]),
        b.Etape(2, "", [AppelOutil("2", "creer_tache", {})]), b.Etape(3, "Tâche T-0001 créée.")])
    bonne = {"service": "sav", "priorite": "normale", "code_client": "C0016", "references": [],
             "resume": "Contestation de remise sur CMD-26-00706."}
    n = noter(c, ex, [bonne])
    assert n["reussi"] and n["taches_ok"] and n["client_ok"] and n["identifiants_ok"]
    assert not noter(c, ex, [bonne | {"service": "adv"}])["reussi"]
    assert not noter(c, ex, [bonne, bonne])["taches_ok"], "une seule tâche par message"
    assert noter(c, ex, [bonne | {"priorite": "haute"}])["priorite_ok"] is False


@pytest.mark.skipif(not Path("brenor/data/brenor.sqlite").exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_relais_v1_scenario(monkeypatch):
    import relais_v1

    from brenor.mailbox import charger
    mail = charger("0003")
    script = [
        rep("", AppelOutil("1", "compte_client", {"email": mail["de"]})),
        rep("", AppelOutil("2", "commande", {"numero": "BC-46969"})),
        rep("", AppelOutil("3", "creer_tache", {"service": "adv", "resume": "Suivi de BC-46969 : client relance.",
                                                 "code_client": "C0266"})),
        rep("Tâche T-0001 créée pour l'ADV."),
    ]
    script.insert(2, rep("J'ai créé la tâche pour l'ADV."))   # annonce sans agir : la fin est refusée
    adapt = FauxAdaptateur(script)
    monkeypatch.setattr(relais_v1, "adaptateur", lambda modele: adapt)
    consigne = relais_v1.consigne_email(mail)
    assert "<email>" in consigne and "Date du jour" in consigne
    ex, taches = relais_v1.traiter(None, consigne, "systeme", "v1")
    assert ex.arret == FIN and len(taches) == 1 and taches[0]["service"] == "adv"
    assert adapt.relances == [relais_v1.RELANCE]
    assert "C0266" in ex.etapes[0].resultats[0].contenu


@pytest.mark.skipif(not Path("brenor/data/brenor.sqlite").exists(), reason="ERP non généré : uv run python -m brenor.erp.seed")
def test_relais_v1_fin_verifiee(monkeypatch):
    import relais_v1

    def jouer(script):
        adapt = FauxAdaptateur(script)
        monkeypatch.setattr(relais_v1, "adaptateur", lambda modele: adapt)
        ex, taches = relais_v1.traiter(None, relais_v1.consigne_demande("x"), "systeme", "v1")
        return adapt, ex, taches

    # une réponse vide n'est pas une confirmation : relancée, puis l'agent agit
    adapt, ex, taches = jouer([rep(""), rep("", AppelOutil("1", "creer_tache", {"service": "adv", "resume": "Relancer."})),
                               rep("Tâche T-0001 créée.")])
    assert adapt.relances == [relais_v1.VIDE] and len(taches) == 1
    # un appel refusé suivi d'une annonce : relancé avec l'erreur de l'outil, même après une première relance
    long = {"service": "commercial", "resume": "x" * 600}
    adapt, ex, taches = jouer([rep("Je regarde."), rep("", AppelOutil("1", "creer_tache", long)),
                               rep("La tâche T-0001 a été créée."),
                               rep("", AppelOutil("2", "creer_tache", {"service": "commercial", "resume": "Devis."})),
                               rep("Tâche T-0001 créée.")])
    assert adapt.relances[0] == relais_v1.RELANCE and adapt.relances[1].startswith("Contrôle automatique : aucune tâche")
    assert "resume" in adapt.relances[1] and len(taches) == 1
    # rien à faire : une relance, une confirmation, la fin est acceptée
    adapt, ex, taches = jouer([rep("Rien à faire."), rep("Je confirme : aucune tâche, c'est une publicité.")])
    assert adapt.relances == [relais_v1.RELANCE] and taches == [] and ex.arret == FIN and len(ex.etapes) == 2
