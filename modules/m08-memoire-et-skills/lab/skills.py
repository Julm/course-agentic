"""Les skills de Relais : des procédures chargées à la demande. Fourni.

    catalogue = Catalogue(Path(__file__).with_name("skills"))
    print(catalogue.presentation())          # ce que voit la consigne système : un nom et une description par skill
    print(catalogue.lire("traiter-un-retour"))   # ce que l'agent charge quand il en a besoin

Un skill est un dossier contenant un SKILL.md : un en-tête YAML (name, description) puis la
procédure. Le modèle ne voit d'abord que les descriptions, quelques lignes pour tous les skills :
c'est la divulgation progressive. La description décide donc quand le skill sera chargé ; le corps,
ce que l'agent fera une fois chargé.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

DOSSIER = Path(__file__).with_name("skills")


@dataclass
class Skill:
    nom: str
    description: str
    corps: str


def lire_skill(chemin: Path) -> Skill:
    texte = chemin.read_text(encoding="utf-8")
    if not texte.startswith("---"):
        raise ValueError(f"{chemin} : l'en-tête YAML (--- name, description ---) manque.")
    _, entete, corps = texte.split("---", 2)
    meta = yaml.safe_load(entete) or {}
    if not meta.get("name") or not meta.get("description"):
        raise ValueError(f"{chemin} : name et description sont obligatoires.")
    return Skill(str(meta["name"]), " ".join(str(meta["description"]).split()), corps.strip())


class Catalogue:
    def __init__(self, dossier: Path = DOSSIER) -> None:
        self.skills = {s.nom: s for s in (lire_skill(p) for p in sorted(dossier.glob("*/SKILL.md")))}
        self.lus: list[str] = []

    def presentation(self) -> str:
        lignes = "\n".join(f"- {s.nom} : {s.description}" for s in self.skills.values())
        return ("# Skills\n\nDes procédures de Brenor, à charger avec l'outil lire_skill avant de traiter un message "
                "qu'elles concernent. Suis la procédure chargée.\n\n" + lignes)

    def lire(self, nom: str) -> tuple[str, bool]:
        nom = nom.strip()
        if nom not in self.skills:
            return f"Skill inconnu : {nom}. Skills disponibles : {', '.join(self.skills)}.", True
        self.lus.append(nom)
        return self.skills[nom].corps, False

    def definition(self) -> dict:
        return {"nom": "lire_skill", "description": "Charge la procédure complète d'un skill de Brenor (voir la liste des "
                "skills dans tes consignes).", "parametres": {"type": "object", "properties": {"nom": {
                    "type": "string", "enum": list(self.skills)}}, "required": ["nom"]}}


def _norm(texte: str) -> str:
    t = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


RETOUR = re.compile(r"\b(retour\w*|retourner|reprise|defectueu\w*|ne fonctionne|manquant\w*|abime\w*|endommage\w*|casse\w?)\b")
DEVIS = re.compile(r"\b(devis|chiffr\w*|prix|tarif\w*)\b")


def choisir(mail: dict, client_connu: bool) -> str | None:
    """Le skill qu'un routeur écrit en code choisirait pour cet e-mail, ou None. Fourni.

    C'est le routeur du module 05 appliqué aux skills : quelques mots suffisent à reconnaître un
    retour, un devis ou la facture d'un fournisseur. Il se trompera sur les messages ambigus ;
    l'agent, lui, oublie parfois de charger le skill. La mesure dit lequel coûte le plus.
    """
    texte = _norm(f"{mail.get('objet', '')} {mail.get('corps', '')}")
    if not client_connu and re.search(r"\bfacture\b", texte):
        return "controler-une-facture-fournisseur"
    if RETOUR.search(texte):
        return "traiter-un-retour"
    if DEVIS.search(texte):
        return "etablir-un-devis"
    return None
