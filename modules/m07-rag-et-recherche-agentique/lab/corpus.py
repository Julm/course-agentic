"""La documentation de Brenor, découpée en passages à indexer.

    docs = charger_documents()          # CGV, présentation, procédures, 27 fiches techniques
    passages = [p for d in docs for p in decouper(d)]
    print(passages[0].source, passages[0].texte_indexe[:200])

Un passage garde sa source (« doc#section ») : c'est elle qu'on cite, et c'est sur elle que se
mesure la récupération.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from brenor import DOCS

TAILLE_MAX = 1200   # caractères par passage, à peu près 500 tokens


@dataclass
class Document:
    id: str          # chemin relatif à brenor/docs, sans .md : cgv, procedures/retours, fiches/disjoncteurs
    titre: str
    texte: str


@dataclass
class Passage:
    id: str              # source#rang, unique
    doc: str
    titre: str           # le titre du document
    section: str         # le titre de la section, ou "" pour le texte avant toute section
    texte: str           # le texte du passage, tel qu'on le montre au modèle
    texte_indexe: str    # le texte qu'on indexe (avec le contexte du document, ou pas)

    @property
    def source(self) -> str:
        return f"{self.doc}#{self.section}"


def charger_documents() -> list[Document]:
    docs = []
    for chemin in sorted(DOCS.rglob("*.md")):
        texte = chemin.read_text(encoding="utf-8")
        titre = texte.splitlines()[0].lstrip("# ").strip()
        docs.append(Document(chemin.relative_to(DOCS).with_suffix("").as_posix(), titre, texte))
    return docs


def sections(doc: Document) -> list[tuple[str, str]]:
    """(titre de section, texte) pour chaque section « ## » ; "" pour ce qui précède la première."""
    morceaux = re.split(r"^## (.+)$", doc.texte, flags=re.MULTILINE)
    resultat = [("", morceaux[0].split("\n", 1)[1] if "\n" in morceaux[0] else "")]
    resultat += [(morceaux[k].strip(), morceaux[k + 1]) for k in range(1, len(morceaux), 2)]
    return [(titre, texte.strip()) for titre, texte in resultat if texte.strip()]


def decouper(doc: Document, taille_max: int = TAILLE_MAX, contexte: bool = True) -> list[Passage]:
    """Les passages d'un document : une section par passage, coupée si elle dépasse taille_max.

    - Une section trop longue se coupe entre deux lignes (jamais au milieu d'une ligne), en
      morceaux d'au plus taille_max caractères ; une ligne plus longue que taille_max reste entière.
    - Chaque passage a pour id f"{doc.id}#{section}#{k}", k comptant les passages du document à partir de 0.
    - texte : le texte du morceau. texte_indexe : avec contexte=True, le même texte précédé d'une
      ligne qui situe le passage, « {titre du document} > {section} » (ou le seul titre si la section
      est vide) ; avec contexte=False, le texte seul. C'est la version la plus simple de la
      « récupération contextuelle » : un passage « Choisir le calibre » ne dit pas de quel produit
      il parle, son contexte si.
    """
    # TODO 2 : pour chaque (section, texte) de sections(doc), regroupe les lignes en morceaux d'au
    # plus taille_max caractères (lignes recollées par "\n"), puis crée un Passage par morceau.
    raise NotImplementedError("TODO 2 : decouper")

def tous_les_passages(contexte: bool = True) -> list[Passage]:
    return [p for d in charger_documents() for p in decouper(d, contexte=contexte)]
