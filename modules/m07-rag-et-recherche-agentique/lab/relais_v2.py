"""Relais v2 : Relais v1, plus la documentation de Brenor. Fourni.

    uv run python modules/m07-rag-et-recherche-agentique/lab/relais_v2.py 0042 --fournisseur open_weights
    uv run python modules/m07-rag-et-recherche-agentique/lab/relais_v2.py --demande "Un client veut retourner \
un disjoncteur livré il y a 40 jours, emballage ouvert. On accepte ?" --fournisseur open_weights

La recherche est celle que tu as choisie dans recherche.py (STRATEGIE_RELAIS, K_RELAIS) :
- une stratégie de récupération (lexical, vecteurs, hybride, hybride_rerank) donne à Relais un
  outil chercher_documentation, qui renvoie les K_RELAIS meilleurs passages avec leur source ;
- « agentique » lui donne directement les trois outils de agentique.py (lister, chercher, lire).
La boucle, les outils de l'ERP et la fin vérifiée sont ceux de Relais v1 (module 04).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 06)
from adaptateurs import adaptateur
from agentique import DEFINITIONS as OUTILS_DOCS
from agentique import OutilsDocs
from boucle import Execution, afficher_etape, boucle_agent
from llm import depuis_env
from outils import AppelOutil, OutilsBrenor, ResultatOutil, definitions
from recherche import K_RELAIS, STRATEGIE_RELAIS, Recherche
from relais_v1 import REFUS, RELANCE, VIDE, charger_systeme, consigne_demande, consigne_email

from brenor.erp import connecter
from brenor.mailbox import charger

DOCUMENTATION = Path(__file__).with_name("prompts") / "relais_v2_documentation.md"

CHERCHER_DOCUMENTATION = {
    "nom": "chercher_documentation",
    "description": "Cherche dans la documentation de Brenor (CGV, procédures internes, fiches "
                   "techniques) et renvoie les passages les plus pertinents avec leur source (doc#section). À appeler "
                   "avant toute décision qui dépend d'une règle de Brenor ou d'une caractéristique d'un produit.",
    "parametres": {"type": "object", "properties": {"question": {"type": "string", "description": "La question, "
                   "en une phrase, par exemple « délai de retour d'un article standard » ou « gants pour électricien »."}},
                   "required": ["question"]},
}


class OutilsDocumentation:
    """L'outil chercher_documentation, au-dessus de la stratégie choisie."""

    def __init__(self, strategie: str = STRATEGIE_RELAIS, k: int = K_RELAIS, modele=None) -> None:
        self.recherche = Recherche(strategie, modele=modele)
        self.k = k

    def chercher_documentation(self, question: str) -> str:
        passages = self.recherche.chercher(question, k=self.k)
        return "\n\n".join(f"[{p.source}]\n{p.texte}" for p in passages) or "Rien trouvé dans la documentation."

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        return ResultatOutil(appel.id, self.chercher_documentation(str(appel.arguments.get("question", ""))))


def outils_v2(modele, strategie: str = STRATEGIE_RELAIS, descriptions: str = "v2"):
    """Les définitions et l'exécuteur de Relais v2 : l'ERP, plus la documentation."""
    boite = OutilsBrenor(connecter())
    if strategie == "agentique":
        docs, defs_docs = OutilsDocs(), OUTILS_DOCS
    else:
        docs, defs_docs = OutilsDocumentation(strategie, modele=modele), [CHERCHER_DOCUMENTATION]
    noms_docs = {d["nom"] for d in defs_docs}

    def executer(appel: AppelOutil) -> ResultatOutil:
        return docs.executer(appel) if appel.nom in noms_docs else boite.executer(appel)

    return boite, definitions(descriptions) + defs_docs, executer


def traiter(modele, consigne: str, systeme: str, descriptions: str = "v2", sur_etape=None, max_tours: int = 12,
            strategie: str = STRATEGIE_RELAIS) -> tuple[Execution, list[dict]]:
    """Comme traiter() de Relais v1 (fin vérifiée comprise), avec la documentation en plus."""
    boite, defs, executer = outils_v2(modele, strategie, descriptions)

    def verifier_fin(ex: Execution) -> str | None:
        if boite.taches:
            return None
        if not ex.reponse.strip():
            return VIDE
        refus = [r.contenu for e in ex.etapes for a, r in zip(e.appels, e.resultats) if a.nom == "creer_tache" and r.erreur]
        if refus:
            return REFUS.format(erreur=refus[-1])
        return None if any(e.relance for e in ex.etapes[:-1]) else RELANCE

    systeme = systeme.rstrip() + "\n" + DOCUMENTATION.read_text(encoding="utf-8")
    ex = boucle_agent(adaptateur(modele), consigne, defs, executer, systeme=systeme, max_tours=max_tours,
                      sur_etape=sur_etape, verifier_fin=verifier_fin, max_relances=2)
    return ex, boite.taches


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("email", nargs="?", help="identifiant d'un e-mail de la boîte, par exemple 0042")
    ap.add_argument("--demande", help="une demande interne, à la place d'un e-mail")
    ap.add_argument("--prompt", default="relais_v1", help="consigne système de Relais v1 : prompts/<nom>.md du module 04")
    ap.add_argument("--strategie", default=STRATEGIE_RELAIS, help="pour comparer ; par défaut, ton choix de recherche.py")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    args = ap.parse_args()
    if bool(args.email) == bool(args.demande):
        ap.error("donne un identifiant d'e-mail ou --demande, pas les deux")
    consigne = consigne_demande(args.demande) if args.demande else consigne_email(charger(args.email))
    modele = depuis_env(args.fournisseur)
    print(f"Recherche : {args.strategie}{'' if args.strategie == 'agentique' else f', {K_RELAIS} passages'}\n")
    ex, taches = traiter(modele, consigne, charger_systeme(args.prompt), sur_etape=afficher_etape, strategie=args.strategie)
    print(f"\nArrêt : {ex.arret}{' (' + ex.erreur[:150] + ')' if ex.erreur else ''} · {len(ex.etapes)} tours · "
          f"{ex.tokens_entree + ex.tokens_sortie} tokens · {ex.latence_ms / 1000:.1f} s")
    print(f"\nCompte rendu : {ex.reponse.strip() or '(aucun)'}")
    print(f"\nTâches créées : {len(taches)}")
    for t in taches:
        print("  " + json.dumps(t, ensure_ascii=False))


if __name__ == "__main__":
    main()
