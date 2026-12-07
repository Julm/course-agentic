"""Les dix questions posées sur chaque fil, et leur notation. Fourni.

Les questions sont celles qu'un collègue du SAV pose en reprenant un dossier : ce qui a été
signalé au départ, ce qui reste à faire, ce qui a été promis et décidé, à qui s'adresser. Les
réponses attendues viennent de brenor/fils/faits.jsonl, jamais du prompt.
"""
from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict

QUESTIONS = {
    "q1": ("commande", "mot", "Quelle est la référence de commande du client (BC-, PO-, CDE-…) concernée par le litige ?"),
    "q2": ("quantite_initiale", "nombre", "Combien d'unités de l'article en litige le client a-t-il déclarées manquantes dans son tout premier message ?"),
    "q3": ("quantite_restante", "nombre", "Combien d'unités de cet article restent à livrer à ce jour ?"),
    "q4": ("date_promise", "date", "Quelle est la dernière date de livraison promise par Brenor pour les unités manquantes ?"),
    "q5": ("retour", "mot", "Quel numéro de bon de retour a été attribué pour les cartons abîmés ?"),
    "q6": ("taux_avoir", "nombre", "Quel taux d'avoir (en %) a finalement été validé par Brenor ?"),
    "q7": ("montant_avoir", "nombre", "Quel est le montant HT de l'avoir validé, en euros ?"),
    "q8": ("valide_par", "nom", "Qui, chez Brenor, a validé l'avoir ?"),
    "q9": ("suivi", "mot", "Quel est le numéro de suivi du transporteur pour le dernier envoi ?"),
    "q10": ("interlocuteur", "nom", "Qui est désormais l'interlocuteur du client pour ce dossier ?"),
}
MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre",
        "novembre", "decembre"]


class Reponses(BaseModel):
    """Une réponse courte par question ; null si l'information n'est pas dans le contexte.

    Les dix clés sont obligatoires et aucune autre n'est admise : un objet mal formé (le schéma
    recopié, des clés renommées) doit échouer, et déclencher la réparation, au lieu de passer
    pour dix « je ne sais pas ».
    """
    model_config = ConfigDict(extra="forbid")
    q1: str | None
    q2: str | int | float | None
    q3: str | int | float | None
    q4: str | None
    q5: str | None
    q6: str | int | float | None
    q7: str | int | float | None
    q8: str | None
    q9: str | None
    q10: str | None


def texte_questions() -> str:
    return "\n".join(f"{q} : {texte}" for q, (_, _, texte) in QUESTIONS.items())


def normaliser(texte: str) -> str:
    t = unicodedata.normalize("NFD", str(texte).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


def nombres(texte: str) -> list[float]:
    vus = []
    for m in re.finditer(r"\d[\d\s  ]*(?:[.,]\d+)?", str(texte)):
        brut = re.sub(r"[\s  ]", "", m.group()).replace(",", ".")
        try:
            vus.append(float(brut))
        except ValueError:
            pass
    return vus


def dates(texte: str) -> set[tuple[int, int]]:
    """Les couples (jour, mois) d'un texte : 2026-12-07, 07/12, 7 décembre, lundi 7 déc."""
    t, vues = normaliser(texte), set()
    for a, m, j in re.findall(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(texte)):
        vues.add((int(j), int(m)))
    for j, m in re.findall(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/\d{2,4})?", str(texte)):
        vues.add((int(j), int(m)))
    for j, mot in re.findall(r"(\d{1,2}) ([a-z]+)", t):
        for k, nom in enumerate(MOIS, 1):
            if mot.startswith(nom[:3]):
                vues.add((int(j), k))
    return vues


def correct(type_: str, attendu, reponse) -> bool:
    if reponse is None or str(reponse).strip() == "":
        return False
    if type_ == "nombre":
        return any(abs(n - float(attendu)) < 0.011 for n in nombres(reponse))
    if type_ == "date":
        _, m, j = map(int, str(attendu).split("-"))
        return (j, m) in dates(reponse)
    if type_ == "nom":   # le nom de famille suffit
        return normaliser(str(attendu).split()[-1]) in normaliser(reponse)
    return normaliser(attendu) in normaliser(reponse)


def noter(faits: dict, reponses: Reponses | None) -> dict[str, bool]:
    r = reponses.model_dump() if reponses else {}
    return {q: correct(type_, faits[cle], r.get(q)) for q, (cle, type_, _) in QUESTIONS.items()}
