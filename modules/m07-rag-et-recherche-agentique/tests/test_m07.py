"""Validation du module 07, sans réseau. Lance : uv run pytest modules/m07-rag-et-recherche-agentique

Les embeddings sont remplacés par de faux embeddings (des sacs de mots hachés) et le modèle par
un faux modèle qui renvoie des réponses écrites d'avance : on teste ton découpage, ton BM25, ta
fusion et la mécanique des réponses citées. La mesure réelle se fait avec lab/mesurer.py, puis :
uv run python -m evals m07
"""

from evals.labo import preparer

preparer(__file__, "m06-context-engineering", "m05-workflows-ou-agents", "m04-la-boucle-d-agent", "m03-tool-use",
         "m02-le-prompt-comme-code", "m01-le-llm-comme-composant")

import hashlib

import pytest
from agentique import OutilsDocs, lire_fin
from corpus import Document, charger_documents, decouper, tous_les_passages
from evaluation import charger_questions, juste, rang_utile
from hybride import fusion_rrf, reclasser
from lexical import BM25, tokeniser
from llm import Reponse
from outils import AppelOutil
from recherche import K_RELAIS, STRATEGIE_RELAIS, STRATEGIES, Recherche
from repondre import repondre


class FauxEmbeddings:
    """Un vecteur de 64 dimensions par texte : chaque mot incrémente une dimension choisie par hachage."""
    modele = "faux"

    def __init__(self):
        self.appels = 0

    def vecteurs(self, textes):
        self.appels += 1
        sortie = []
        for t in textes:
            v = [0.0] * 64
            for m in tokeniser(t):
                v[int(hashlib.md5(m.encode()).hexdigest(), 16) % 64] += 1
            sortie.append(v)
        return sortie


class FauxModele:
    modele, fournisseur = "faux", "faux"

    def __init__(self, *textes):
        self.textes, self.consignes = list(textes), []

    def completer(self, messages, systeme=None, max_tokens=1024, temperature=None, cache_systeme=False):
        self.consignes.append(messages[-1]["content"])
        return Reponse(texte=self.textes.pop(0), fournisseur="faux", modele="faux", tokens_entree=100, tokens_sortie=10)


DOC = Document("fiches/essai", "Fiche technique : Essai", """# Fiche technique : Essai

Une introduction.

## Choisir

ligne un, assez longue pour compter
ligne deux, assez longue pour compter
ligne trois, assez longue pour compter

## Vide

## Pose

Une seule ligne.
""")


# ---------------------------------------------------------------- TODO 2 : decouper

def test_decouper_une_section_par_passage():
    passages = decouper(DOC)
    assert [(p.section, p.texte) for p in passages] == [
        ("", "Une introduction."),
        ("Choisir", ("ligne un, assez longue pour compter\nligne deux, assez longue pour compter\n"
                     "ligne trois, assez longue pour compter")),
        ("Pose", "Une seule ligne.")]
    assert [p.id for p in passages] == ["fiches/essai##0", "fiches/essai#Choisir#1", "fiches/essai#Pose#2"]
    assert passages[1].source == "fiches/essai#Choisir" and passages[0].source == "fiches/essai#"
    assert passages[1].doc == "fiches/essai" and passages[1].titre == "Fiche technique : Essai"


def test_decouper_coupe_entre_deux_lignes():
    passages = decouper(DOC, taille_max=80)
    choisir = [p.texte for p in passages if p.section == "Choisir"]
    assert choisir == ["ligne un, assez longue pour compter\nligne deux, assez longue pour compter",
                       "ligne trois, assez longue pour compter"]
    assert all(len(t) <= 80 for t in choisir)
    assert len({p.id for p in passages}) == len(passages)


def test_decouper_une_ligne_trop_longue_reste_entiere():
    passages = decouper(DOC, taille_max=10)
    assert "ligne un, assez longue pour compter" in [p.texte for p in passages]


def test_decouper_ajoute_le_contexte():
    avec, sans = decouper(DOC), decouper(DOC, contexte=False)
    assert avec[1].texte_indexe == "Fiche technique : Essai > Choisir\n" + avec[1].texte
    assert avec[0].texte_indexe == "Fiche technique : Essai\nUne introduction."
    assert [p.texte_indexe for p in sans] == [p.texte for p in sans]


def test_le_corpus_couvre_les_sources_des_questions():
    sources = {p.source for p in tous_les_passages()}
    assert len(charger_documents()) == 32
    for q in charger_questions():
        assert set(q["sources"]) <= sources, q["id"]


# ---------------------------------------------------------------- TODO 1 : BM25

TEXTES = ["disjoncteur courbe C pour prises et éclairage",
          "disjoncteur courbe D pour moteur et compresseur, courbe D",
          "cheville métallique pour plaque de plâtre",
          "référence ELE-12546 disjoncteur 63A"]


def bm25_attendu(index, requete, i):
    total = 0.0
    for m in set(requete):
        tf = index.docs[i].get(m, 0)
        if tf:
            total += index.idf[m] * tf * (index.k1 + 1) / (
                tf + index.k1 * (1 - index.b + index.b * index.longueurs[i] / index.longueur_moyenne))
    return total


def test_bm25_score_suit_la_formule():
    index = BM25(TEXTES)
    for requete in (["disjoncteur", "courbe", "d"], ["plaque", "platre"], ["ele", "12546"], ["inconnu"]):
        for i in range(len(TEXTES)):
            assert index.score(requete, i) == pytest.approx(bm25_attendu(index, requete, i))


def test_bm25_un_mot_absent_ne_compte_pas_et_un_mot_repete_compte_une_fois():
    index = BM25(TEXTES)
    assert index.score(["inconnu"], 0) == 0
    assert index.score(["courbe", "courbe"], 1) == pytest.approx(index.score(["courbe"], 1))


def test_bm25_trouve_un_code_exact():
    assert BM25(TEXTES).chercher("ELE-12546", k=2)[0][0] == 3
    assert BM25(TEXTES).chercher("compresseur qui démarre", k=1)[0][0] == 1


def test_bm25_rendement_decroissant():
    index = BM25(["courbe", "courbe courbe", "autre chose"])
    un, deux = index.score(["courbe"], 0), index.score(["courbe"], 1)
    assert deux > 0 and un > 0 and deux < 2 * un


# ---------------------------------------------------------------- TODO 3 : fusion RRF

def test_fusion_rrf():
    assert fusion_rrf([[1, 2, 3], [3, 1]]) == [1, 3, 2]
    assert fusion_rrf([[5], [6]]) == [5, 6]
    assert fusion_rrf([[7, 8], [8, 7]], k=60) == [7, 8]
    assert fusion_rrf([[1, 2], [2]], k=0) == [2, 1]
    assert fusion_rrf([]) == []


def test_fusion_rrf_ne_compare_que_les_rangs():
    # un passage classé premier une fois et absent ailleurs passe derrière un passage deuxième partout
    assert fusion_rrf([[1, 2], [3, 2], [4, 2]])[0] == 2


def test_reclasser_ne_perd_aucun_passage():
    modele = FauxModele('{"ordre": [3, 9, 1]}')
    assert reclasser(modele, "q", [(10, "a"), (11, "b"), (12, "c"), (13, "d")]) == [12, 10, 11, 13]


# ---------------------------------------------------------------- TODO 4 : la recherche de Relais

def test_strategie_relais_choisie():
    assert STRATEGIE_RELAIS in (*STRATEGIES, "agentique"), "TODO 4 : choisis STRATEGIE_RELAIS dans recherche.py"
    assert 1 <= K_RELAIS <= 10


@pytest.mark.parametrize("strategie", ["lexical", "vecteurs", "hybride"])
def test_recherche(strategie):
    r = Recherche(strategie, embeddings=FauxEmbeddings())
    passages = r.chercher("Quelle décote pour un retour d'article non défectueux ?", k=5)
    assert len(passages) == 5 and len({p.id for p in passages}) == 5
    if strategie != "vecteurs":
        assert "cgv#5. Retours" in [p.source for p in passages]


def test_recherche_sans_contexte():
    avec, sans = Recherche("lexical"), Recherche("lexical", contexte=False)
    assert avec.passages[0].texte_indexe != sans.passages[0].texte_indexe
    assert [p.id for p in avec.passages] == [p.id for p in sans.passages]


# ---------------------------------------------------------------- fourni : réponses citées et agent

def test_repondre_traduit_les_numeros_en_sources():
    passages = Recherche("lexical").chercher("décote retour article non défectueux", k=3)
    modele = FauxModele('{"reponse": "15 %", "sources": ["S2", "[S1]", "S9", "S2"]}')
    reponse, sources = repondre(modele, "Quelle décote ?", passages)
    assert reponse == "15 %" and sources == [passages[1].source, passages[0].source]
    assert "[S3]" in modele.consignes[0] and "Quelle décote ?" in modele.consignes[0]


def test_repondre_repare_une_fois():
    passages = Recherche("lexical").chercher("livraison gratuite", k=2)
    modele = FauxModele("La livraison est gratuite.", '{"reponse": "300 €", "sources": ["S1"]}')
    assert repondre(modele, "q", passages) == ("300 €", [passages[0].source])


def test_outils_docs():
    outils = OutilsDocs()
    trouve = outils.chercher_texte("COURBE d")
    assert "fiches/disjoncteurs#Courbe C ou courbe D" in trouve
    assert "fiches/disjoncteurs#Choisir le calibre" in outils.lister_documents() or "Choisir le calibre" in outils.lister_documents()
    assert "16 A pour 1,5 mm²" in outils.lire_section("fiches/disjoncteurs#Choisir le calibre")
    assert "Sections de ce document" in outils.lire_section("fiches/disjoncteurs#Calibre")
    assert outils.executer(AppelOutil("1", "inconnu", {})).erreur
    assert lire_fin('Voilà : {"reponse": "32 A", "sources": ["fiches/disjoncteurs#Choisir le calibre"]}') == \
        ("32 A", ["fiches/disjoncteurs#Choisir le calibre"])
    assert lire_fin("pas de JSON") is None


def test_notation():
    q = {"sources": ["a#b"], "attendu_tous": [{"type": "nombre", "valeur": 1200}, {"type": "mot", "valeur": "Hygro B"}],
         "attendu_un_de": []}
    assert juste(q, "Il faut 1 200 W, en hygro b.")
    assert not juste(q, "Il faut 1 500 W, en hygro B.")
    assert juste({**q, "attendu_tous": [{"type": "nombre", "valeur": 1.5}]}, "à 1,50 m du sol")
    assert rang_utile(q, ["x#y", "a#b"]) == 2 and rang_utile(q, ["x#y"]) is None


def test_relais_v2_a_l_outil_de_documentation():
    from relais_v2 import outils_v2
    _, definitions, executer = outils_v2(None, strategie="lexical", descriptions="v1")
    noms = [d["nom"] for d in definitions]
    assert "chercher_documentation" in noms and "creer_tache" in noms
    texte = executer(AppelOutil("1", "chercher_documentation", {"question": "délai pour signaler un colis abîmé"})).contenu
    assert "[cgv#4. Réception et réserves]" in texte
    _, definitions, _ = outils_v2(None, strategie="agentique", descriptions="v1")
    assert {"lister_documents", "chercher_texte", "lire_section"} <= {d["nom"] for d in definitions}
