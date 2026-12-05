"""Les outils du nano-agent de code : lire, écrire, lancer une commande, dans un dossier de travail.

Attention : executer_commande lance une vraie commande sur ta machine. Le nano-agent travaille
toujours dans une copie temporaire de l'exercice, avec un délai maximal. C'est une protection
minimale, pas un bac à sable : le module 12 traite l'isolation sérieusement.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from outils import AppelOutil, ResultatOutil
from pydantic import BaseModel, Field, ValidationError

LIMITE_LECTURE = 20_000
LIMITE_SORTIE = 4_000


class ArgsLister(BaseModel):
    dossier: str = "."


class ArgsLire(BaseModel):
    chemin: str = Field(min_length=1)


class ArgsEcrire(BaseModel):
    chemin: str = Field(min_length=1)
    contenu: str


class ArgsCommande(BaseModel):
    commande: str = Field(min_length=1)
    delai_s: int = Field(60, ge=1, le=120)


ARGUMENTS = {"lister_fichiers": ArgsLister, "lire_fichier": ArgsLire, "ecrire_fichier": ArgsEcrire,
             "executer_commande": ArgsCommande}

DESCRIPTIONS = {
    "lister_fichiers": ("Liste les fichiers d'un dossier du projet (chemin relatif à la racine du projet).",
                        {"dossier": "Dossier à lister, relatif à la racine ; « . » pour la racine."}),
    "lire_fichier": ("Renvoie le contenu d'un fichier texte du projet. Lis toujours un fichier avant de le modifier.",
                     {"chemin": "Chemin relatif à la racine du projet, par exemple facture.py."}),
    "ecrire_fichier": (("Remplace tout le contenu d'un fichier du projet (ou le crée). Écris le fichier "
                        "complet, pas seulement la partie modifiée."),
                       {"chemin": "Chemin relatif à la racine du projet.",
                        "contenu": "Le nouveau contenu complet du fichier."}),
    "executer_commande": (("Lance une commande shell à la racine du projet et renvoie son code de retour et "
                           "sa sortie (la fin, si elle est longue). Sert surtout à lancer les tests."),
                          {"commande": "La commande, par exemple : python -m pytest -q",
                           "delai_s": "Délai maximal en secondes (60 par défaut)."}),
}


def definitions_code() -> list[dict]:
    defs = []
    for nom, modele in ARGUMENTS.items():
        schema = modele.model_json_schema()
        schema.pop("title", None)
        description, params = DESCRIPTIONS[nom]
        for p, prop in schema.get("properties", {}).items():
            prop.pop("title", None)
            prop["description"] = params[p]
        defs.append({"nom": nom, "description": description, "parametres": schema})
    return defs


class OutilsCode:
    def __init__(self, racine: Path) -> None:
        self.racine = Path(racine).resolve()

    def chemin_sur(self, chemin: str) -> Path:
        """Le chemin absolu correspondant à `chemin`, garanti à l'intérieur de la racine du projet.

        Refuse (ValueError) les chemins absolus et tout chemin qui sort de la racine, que ce soit
        par « .. » ou par un lien symbolique.
        """
        if Path(chemin).is_absolute():
            raise ValueError(f"Chemin absolu refusé : {chemin}. Donne un chemin relatif à la racine du projet.")
        cible = (self.racine / chemin).resolve()
        if cible != self.racine and self.racine not in cible.parents:
            raise ValueError(f"Chemin hors du projet refusé : {chemin}.")
        return cible

    def lister_fichiers(self, args: ArgsLister) -> dict:
        dossier = self.chemin_sur(args.dossier)
        fichiers = sorted(str(p.relative_to(self.racine)) for p in dossier.rglob("*")
                          if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts)
        return {"fichiers": fichiers[:200]}

    def lire_fichier(self, args: ArgsLire) -> dict:
        cible = self.chemin_sur(args.chemin)
        if not cible.is_file():
            return {"message": f"Fichier introuvable : {args.chemin}. Utilise lister_fichiers pour voir les fichiers."}
        texte = cible.read_text(encoding="utf-8", errors="replace")
        return {"chemin": args.chemin, "contenu": texte[:LIMITE_LECTURE],
                **({"tronque": True} if len(texte) > LIMITE_LECTURE else {})}

    def ecrire_fichier(self, args: ArgsEcrire) -> dict:
        cible = self.chemin_sur(args.chemin)
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(args.contenu, encoding="utf-8")
        return {"chemin": args.chemin, "octets": len(args.contenu.encode("utf-8"))}

    def executer_commande(self, args: ArgsCommande) -> dict:
        """Lance la commande dans la racine du projet, avec un délai maximal, sans jamais lever d'exception.

        Renvoie {"code_retour": int, "sortie": str} : stdout et stderr réunis, dont on ne garde que les
        LIMITE_SORTIE derniers caractères (la fin d'une sortie de tests est la plus utile). Délai dépassé :
        {"code_retour": None, "sortie": message qui le dit}.
        """
        try:
            p = subprocess.run(args.commande, check=False, shell=True, cwd=self.racine, capture_output=True, text=True,
                               timeout=args.delai_s, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        except subprocess.TimeoutExpired:
            return {"code_retour": None, "sortie": f"Délai de {args.delai_s} s dépassé : commande interrompue."}
        sortie = (p.stdout or "") + (p.stderr or "")
        if len(sortie) > LIMITE_SORTIE:
            sortie = "[… début tronqué]\n" + sortie[-LIMITE_SORTIE:]
        return {"code_retour": p.returncode, "sortie": sortie}

    def executer(self, appel: AppelOutil) -> ResultatOutil:
        """Même contrat qu'au module 03 : jamais d'exception, une erreur lisible par le modèle."""
        modele = ARGUMENTS.get(appel.nom)
        if modele is None:
            return ResultatOutil(appel.id, f"Outil inconnu : {appel.nom}. Outils : {', '.join(ARGUMENTS)}.", erreur=True)
        try:
            args = modele.model_validate(appel.arguments)
        except ValidationError as e:
            details = "; ".join(f"{'.'.join(map(str, x['loc']))} : {x['msg']}" for x in e.errors(include_url=False))
            return ResultatOutil(appel.id, f"Arguments invalides pour {appel.nom} : {details}", erreur=True)
        try:
            return ResultatOutil(appel.id, json.dumps(getattr(self, appel.nom)(args), ensure_ascii=False))
        except ValueError as e:
            return ResultatOutil(appel.id, str(e), erreur=True)
        except Exception as e:  # noqa: BLE001  (une panne d'outil ne doit pas faire tomber l'agent)
            return ResultatOutil(appel.id, f"{appel.nom} a échoué : {type(e).__name__} : {e}", erreur=True)
