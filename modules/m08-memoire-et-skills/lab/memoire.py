"""La mémoire de Relais : des notes par client, écrites par l'agent, injectées avant chaque e-mail.

    mem = Memoire(Path("runs/m08/memoire/essai"))
    mem.noter("C0108", "livraison", "Le matin avant 10 h, quai B", depuis="2026-10-06", source="H1-1")
    print(index(mem, "C0108", "2026-10-20"))      # ce que Relais verra au prochain e-mail
    consolider(mem, "2026-10-20")                  # le ménage de la nuit

Quatre couches, de la plus sûre à la plus fragile : les transcripts (ici, les e-mails et les
exécutions enregistrées dans runs/) sont la vérité de référence ; les notes en sont tirées ; l'index
est ce qu'on en montre ; le contexte injecté est ce que le modèle lit. Une note peut être fausse,
périmée ou remplacée : on ne l'efface pas, on l'archive, avec le motif.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

CLES = ("contact", "livraison", "preference", "absence")
# Une seule note valable à la fois : la plus récente remplace les précédentes.
CLES_UNIQUES = ("contact", "livraison")
COURRIEL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


@dataclass
class Entree:
    id: int
    cle: str                     # une des CLES
    valeur: str
    depuis: str                  # date de la note, AAAA-MM-JJ
    source: str                  # l'e-mail d'où vient la note : la trace vers le transcript
    jusqu_au: str | None = None  # date de fin de validité, incluse ; None : sans fin


@dataclass
class Fiche:
    code_client: str
    entrees: list[Entree] = field(default_factory=list)
    archives: list[dict] = field(default_factory=list)    # entrée + motif + date d'archivage


class Memoire:
    """Les fiches des clients, une par fichier JSON dans un dossier."""

    def __init__(self, dossier: Path) -> None:
        self.dossier = dossier
        dossier.mkdir(parents=True, exist_ok=True)

    def fiche(self, code: str) -> Fiche:
        chemin = self.dossier / f"{code}.json"
        if not chemin.exists():
            return Fiche(code)
        d = json.loads(chemin.read_text(encoding="utf-8"))
        return Fiche(code, [Entree(**e) for e in d["entrees"]], d["archives"])

    def ecrire(self, f: Fiche) -> None:
        (self.dossier / f"{f.code_client}.json").write_text(json.dumps(
            {"entrees": [asdict(e) for e in f.entrees], "archives": f.archives}, ensure_ascii=False, indent=1),
            encoding="utf-8")

    def codes(self) -> list[str]:
        return sorted(p.stem for p in self.dossier.glob("C*.json"))

    def noter(self, code: str, cle: str, valeur: str, depuis: str, source: str, jusqu_au: str | None = None) -> Entree:
        f = self.fiche(code)
        n = max([e.id for e in f.entrees] + [a["id"] for a in f.archives] + [0]) + 1
        e = Entree(n, cle, valeur.strip(), depuis, source, jusqu_au)
        f.entrees.append(e)
        self.ecrire(f)
        return e

    def client_de(self, courriel: str) -> str | None:
        """Le client dont une note de contact mentionne cette adresse (la plus récente), sinon None."""
        courriel = courriel.strip().lower()
        trouves = [(e.depuis, code) for code in self.codes() for e in self.fiche(code).entrees
                   if e.cle == "contact" and courriel in (m.lower() for m in COURRIEL.findall(e.valeur))]
        return max(trouves)[1] if trouves else None


def actives(entrees: list[Entree], aujourd_hui: str) -> list[Entree]:
    """Les notes encore valables à la date aujourd_hui (AAAA-MM-JJ), des plus récentes aux plus anciennes.

    Une note n'est plus valable :
    - si elle a expiré : jusqu_au est renseigné et antérieur à aujourd_hui (jusqu_au est inclus) ;
    - si elle est remplacée : sa clé est dans CLES_UNIQUES et une autre note valable de même clé est
      plus récente (depuis plus grand ; à date égale, l'id le plus grand est le plus récent).
    Les notes datées après aujourd_hui ne sont pas encore valables. Les dates AAAA-MM-JJ se
    comparent comme des chaînes.
    """
    # TODO 1 : filtre ce qui est valable à la date, trie des plus récentes aux plus anciennes,
    # puis ne garde que la première note de chaque clé unique.
    raise NotImplementedError("TODO 1 : actives")

def ligne(e: Entree) -> str:
    fin = f", jusqu'au {e.jusqu_au}" if e.jusqu_au else ""
    return f"- {e.cle} (noté le {e.depuis}{fin}) : {e.valeur}"


def index(mem: Memoire, code: str, aujourd_hui: str, max_lignes: int = 8) -> str:
    """Ce que Relais lit avant un e-mail : les notes valables, au plus max_lignes. Fourni.

    Un index, pas un roman : chaque ligne injectée est lue, et payée, à chaque appel.
    """
    notes = actives(mem.fiche(code).entrees, aujourd_hui)
    if not notes:
        return f"Mémoire de Relais sur le client {code} : aucune note valable."
    lignes = [ligne(e) for e in notes[:max_lignes]]
    reste = len(notes) - max_lignes
    return (f"Mémoire de Relais sur le client {code} (notes prises lors d'échanges précédents ; l'ERP fait foi) :\n"
            + "\n".join(lignes) + (f"\n- … et {reste} notes plus anciennes, non affichées." if reste > 0 else ""))


def tout(mem: Memoire, code: str) -> str:
    """La mémoire brute : toutes les notes jamais écrites, sans tri ni limite. Fourni, pour comparer."""
    entrees = mem.fiche(code).entrees
    if not entrees:
        return f"Mémoire de Relais sur le client {code} : aucune note."
    return f"Mémoire de Relais sur le client {code} (toutes les notes) :\n" + "\n".join(ligne(e) for e in entrees)


def consolider(mem: Memoire, aujourd_hui: str) -> list[dict]:
    """Le ménage de la nuit : archive, dans chaque fiche, les notes qui ne sont plus valables.

    Pour chaque client de mem.codes() : garde dans entrees les notes de actives() (et celles datées
    après aujourd_hui, pas encore valables), dans leur ordre d'origine ; déplace les autres dans
    archives, chacune sous la forme asdict(note) | {"motif": ..., "archive_le": aujourd_hui}, avec le
    motif "expirée" (jusqu_au dépassé) ou "remplacée" (clé unique, note plus récente). Une note dont
    la clé et la valeur (sans tenir compte des majuscules ni des espaces autour) répètent une note
    gardée plus récente est archivée aussi, motif "doublon". N'écrit que les fiches modifiées.
    Renvoie la liste des archivages de la nuit : {"code_client", "id", "motif"}.
    """
    # TODO 2 : pour chaque fiche, actives() dit ce qui reste ; le reste part dans archives, avec son motif.
    raise NotImplementedError("TODO 2 : consolider")

# ---------------------------------------------------------------- l'outil de l'agent (fourni)

DEFINITION_NOTER = {
    "nom": "noter_memoire",
    "description": "Écrit une note durable dans la mémoire de Relais sur un client, relue avant ses prochains e-mails. "
                   "Pour ce que le client dit de lui-même et qui servira plus tard : son interlocuteur (contact), une "
                   "contrainte ou une adresse de livraison (livraison), une préférence de travail (preference), une "
                   "absence datée (absence, avec jusqu_au). Une note de contact ou de livraison remplace la précédente.",
    "parametres": {"type": "object", "properties": {
        "code_client": {"type": "string", "description": "Le code client, format C0123, tel que renvoyé par compte_client."},
        "cle": {"type": "string", "enum": list(CLES)},
        "valeur": {"type": "string", "description": "La note, en une phrase factuelle et autonome (qui, quoi, depuis quand)."},
        "jusqu_au": {"type": "string", "description": "Date de fin de validité, AAAA-MM-JJ, incluse. Obligatoire pour "
                     "une absence ; à omettre pour une note sans fin."}},
        "required": ["code_client", "cle", "valeur"]},
}


class OutilMemoire:
    """Exécute noter_memoire pour un e-mail donné : la date et la source viennent du code, pas du modèle."""

    def __init__(self, mem: Memoire, clients_valides: set[str], aujourd_hui: str, source: str) -> None:
        self.mem, self.clients, self.aujourd_hui, self.source = mem, clients_valides, aujourd_hui, source
        self.ecrites: list[dict] = []

    def noter(self, args: dict) -> tuple[str, bool]:
        code = str(args.get("code_client", "")).strip().upper()
        cle, valeur = str(args.get("cle", "")).strip().lower(), str(args.get("valeur", "")).strip()
        jusqu = args.get("jusqu_au") or None
        if code not in self.clients:
            return f"Client inconnu : {code}. Utilise le code renvoyé par compte_client (format C0123).", True
        if cle not in CLES:
            return f"Clé inconnue : {cle}. Clés possibles : {', '.join(CLES)}.", True
        if not valeur or len(valeur) > 300:
            return "La note doit tenir en une phrase (300 caractères au plus).", True
        if jusqu is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(jusqu)):
            return "jusqu_au doit avoir le format AAAA-MM-JJ.", True
        if cle == "absence" and jusqu is None:
            return "Une absence se note avec sa date de fin (jusqu_au) : sinon, elle ne s'effacerait jamais.", True
        e = self.mem.noter(code, cle, valeur, self.aujourd_hui, self.source, jusqu)
        self.ecrites.append({"code_client": code} | asdict(e))
        return f"Note {e.id} enregistrée pour {code} ({cle}).", False
