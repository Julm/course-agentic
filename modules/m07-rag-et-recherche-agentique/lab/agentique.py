"""Recherche agentique : l'agent parcourt la documentation avec des outils, comme un dépôt de code. Fourni.

Trois outils, à la manière de ceux d'un agent de code : lister_documents (un « ls »),
chercher_texte (un « grep »), lire_section (un « cat »). Pas d'index, pas d'embeddings : l'agent
choisit ses mots, lit, et recommence si besoin. La boucle est celle du module 04.
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from adaptateurs import adaptateur
from boucle import FIN, Execution, boucle_agent
from corpus import charger_documents, sections
from llm import _extraire_json
from outils import AppelOutil, ResultatOutil

PROMPT = Path(__file__).with_name("prompts") / "agentique.md"
LIMITE_LECTURE = 2500

DEFINITIONS = [
    {"nom": "lister_documents", "description": "Liste les documents de Brenor avec leurs sections. À appeler pour savoir "
     "où chercher.", "parametres": {"type": "object", "properties": {}}},
    {"nom": "chercher_texte", "description": "Cherche un mot ou une expression dans toute la documentation, sans tenir "
     "compte des majuscules ni des accents, et renvoie les lignes trouvées avec leur source (doc#section).",
     "parametres": {"type": "object", "properties": {"texte": {"type": "string", "description": "Un ou quelques mots, "
                    "par exemple « courbe D », « réserves » ou « FFP3 »."}}, "required": ["texte"]}},
    {"nom": "lire_section", "description": "Renvoie le texte d'une section de la documentation.",
     "parametres": {"type": "object", "properties": {"source": {"type": "string", "description": "La source au format "
                    "doc#section, par exemple « cgv#5. Retours » ou « fiches/masques#Choisir »."}}, "required": ["source"]}},
]


def _normaliser(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


class OutilsDocs:
    def __init__(self) -> None:
        self.docs = charger_documents()
        self.sections = {f"{d.id}#{titre}": (d, texte) for d in self.docs for titre, texte in sections(d)}

    def lister_documents(self) -> str:
        lignes = []
        for d in self.docs:
            noms = [titre for titre, _ in sections(d) if titre]
            lignes.append(f"{d.id} : {d.titre}" + (f" — sections : {' | '.join(noms)}" if noms else ""))
        return "\n".join(lignes)

    def chercher_texte(self, texte: str) -> str:
        cible, trouves = _normaliser(texte), []
        for source, (_, contenu) in self.sections.items():
            for ligne in contenu.splitlines():
                if cible and cible in _normaliser(ligne):
                    trouves.append(f"{source} | {ligne.strip()[:220]}")
        if not trouves:
            return f"Aucune ligne ne contient « {texte} ». Essaie un synonyme ou un mot plus court."
        return "\n".join(trouves[:20]) + (f"\n[… {len(trouves) - 20} autres lignes]" if len(trouves) > 20 else "")

    def lire_section(self, source: str) -> str:
        source = source.strip()
        if source not in self.sections:
            proches = [s for s in self.sections if s.split("#")[0] == source.split("#")[0]]
            return (f"Section introuvable : {source}. "
                    + (f"Sections de ce document : {', '.join(proches)}." if proches else "Consulte lister_documents."))
        _, contenu = self.sections[source]
        return contenu[:LIMITE_LECTURE] + ("\n[… tronqué]" if len(contenu) > LIMITE_LECTURE else "")

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        a = appel.arguments
        if appel.nom == "lister_documents":
            return ResultatOutil(appel.id, self.lister_documents())
        if appel.nom == "chercher_texte":
            return ResultatOutil(appel.id, self.chercher_texte(str(a.get("texte", ""))))
        if appel.nom == "lire_section":
            return ResultatOutil(appel.id, self.lire_section(str(a.get("source", ""))))
        return ResultatOutil(appel.id, f"Outil inconnu : {appel.nom}.", erreur=True)


def lire_fin(texte: str) -> tuple[str, list[str]] | None:
    """La réponse finale de l'agent : l'objet JSON {"reponse", "sources"}, même entouré de texte."""
    debut, fin = texte.find("{"), texte.rfind("}")
    try:
        d = json.loads(_extraire_json(texte[debut:fin + 1] if 0 <= debut < fin else texte))
        return str(d["reponse"]), [str(s) for s in d.get("sources", [])]
    except (ValueError, KeyError, TypeError):
        return None


def chercher_et_repondre(modele, question: str, max_tours: int = 10) -> tuple[str, list[str], Execution]:
    outils = OutilsDocs()

    def verifier_fin(ex: Execution) -> str | None:
        return None if lire_fin(ex.reponse) else ("Termine par l'objet JSON demandé, et rien d'autre : "
                                                  '{"reponse": "...", "sources": ["doc#section"]}.')

    ex = boucle_agent(adaptateur(modele), f"Question : {question}", DEFINITIONS, outils.executer,
                      systeme=PROMPT.read_text(encoding="utf-8"), max_tours=max_tours, verifier_fin=verifier_fin)
    fin = lire_fin(ex.reponse) if ex.arret == FIN else None
    reponse, sources = fin if fin else (ex.reponse, [])
    return reponse, [s for s in sources if s in outils.sections], ex
