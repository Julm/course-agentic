"""Génère les fils de discussion longs de Brenor : des litiges de livraison, de 15 à 60 messages.

Réservé aux formateurs. Les apprenants utilisent les fichiers déjà générés et versionnés.

    uv run python -m brenor.fils.generer

Prérequis : la base ERP (python -m brenor.erp.seed). Tout est déterministe.

Chaque fil suit le même scénario (un manquant à la livraison, un recomptage, des dates promises
puis repoussées, un retour, un avoir négocié, un changement d'interlocuteur) et ajoute, selon sa
longueur, des rebondissements et du bruit : relances, réponses automatiques, transferts internes,
notifications du transporteur, une autre commande évoquée au passage. Les faits changent en
route : la bonne réponse est la dernière valeur, pas la plus répétée. faits.jsonl donne l'état
final de chaque fil ; il sert aux évaluations, jamais au prompt.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime

from brenor import RACINE
from brenor.erp import connecter

GRAINE = 11
DOSSIER = RACINE / "fils"
LONGUEURS = {"F01": 15, "F02": 30, "F03": 45, "F04": 60, "F05": 15, "F06": 30, "F07": 45, "F08": 60}
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
EQUIPE = {
    "sav": ("Sophie Garnier", "Assistante SAV"),
    "resp_sav": ("Nadia Ferrand", "Responsable SAV"),
    "adv": ("Camille Roux", "Administration des ventes"),
    "commercial": ("Thomas Lefèvre", "Technico-commercial"),
    "direction": ("Marc Delmas", "Directeur d'agence"),
}
MENTION = ("Ce message et ses éventuelles pièces jointes sont confidentiels et destinés exclusivement à leurs "
           "destinataires. Si vous l'avez reçu par erreur, merci d'en avertir l'expéditeur et de le détruire. "
           "Brenor SAS - 3 agences - Lyon, Grenoble, Saint-Étienne.")
TRANSPORTEUR = ("TransAlpes Logistique", "suivi@transalpes.example")


def date_fr(d: date, jour: bool = True) -> str:
    return (f"{JOURS[d.weekday()]} " if jour else "") + f"{d.day} {MOIS[d.month - 1]}"


def jour_ouvre(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def montant(x: float) -> str:
    return f"{x:,.2f}".replace(",", " ").replace(".", ",") + " €"


@dataclass
class Personne:
    nom: str
    email: str
    fonction: str
    signature: str


@dataclass
class Msg:
    de: Personne
    a: list[Personne]
    date: datetime
    objet: str
    corps: str                      # le texte propre du message, signature comprise
    cite: Msg | None = None         # le message auquel on répond, cité sous la réponse
    transfere: Msg | None = None    # le message transféré, recopié en entier
    auto: bool = False              # réponse automatique
    interne: bool = False           # échange interne à Brenor : le client ne le voit pas


def citer(m: Msg, profondeur: int, maximum: int) -> str:
    """Le texte complet d'un message tel que l'affiche un client de messagerie."""
    texte = m.corps
    if m.transfere is not None:
        t = m.transfere
        texte += (f"\n\n---------- Message transféré ----------\nDe : {t.de.nom} <{t.de.email}>\n"
                  f"Date : {date_fr(t.date.date())} {t.date.year} à {t.date:%H:%M}\nObjet : {t.objet}\n\n"
                  + citer(t, profondeur + 1, maximum))
    elif m.cite is not None and profondeur < maximum:
        c = m.cite
        bloc = citer(c, profondeur + 1, maximum)
        texte += (f"\n\nLe {date_fr(c.date.date())} {c.date.year} à {c.date:%H:%M}, {c.de.nom} <{c.de.email}> a écrit :\n"
                  + "\n".join(f"> {ligne}" if ligne else ">" for ligne in bloc.splitlines()))
    return texte


class Fil:
    def __init__(self, ident: str, longueur: int, rng: random.Random, cnx) -> None:
        self.ident, self.longueur, self.rng, self.cnx = ident, longueur, rng, cnx
        self.messages: list[Msg] = []
        self.faits: dict = {"fil": ident, "longueur": longueur}
        self.extras_utilises: list[str] = []
        self.quota = max(0, longueur - 15)   # le scénario de base compte 15 messages

    # ------------------------------------------------------------ acteurs et données

    def preparer(self, commande: dict, contacts: list[dict], lignes: list[dict], autre: dict) -> None:
        r = self.rng
        self.cmd, self.autre = commande, autre
        self.lignes = lignes
        self.ligne = max(lignes, key=lambda x: x["quantite"])   # l'article en litige
        a, b = contacts[0], contacts[1]
        self.client = Personne(f"{a['prenom']} {a['nom']}", a["email"], a["fonction"],
                               self.signature_client(a))
        self.relais_client = Personne(f"{b['prenom']} {b['nom']}", b["email"], b["fonction"],
                                      self.signature_client(b))
        self.raison_sociale = a["raison_sociale"]
        self.brenor = {cle: Personne(nom, f"{nom.split()[0].lower()}.{nom.split()[1].lower()}@brenor.example".replace("è", "e"),
                                     fonction, f"{nom}\n{fonction}\nBrenor - agence de {commande['agence']}\n"
                                     f"04 7{r.randint(0, 9)} {r.randint(10, 99)} {r.randint(10, 99)} {r.randint(10, 99)}\n\n{MENTION}")
                       for cle, (nom, fonction) in EQUIPE.items()}
        self.transporteur = Personne(TRANSPORTEUR[0], TRANSPORTEUR[1], "Service suivi", "TransAlpes Logistique\n"
                                     "Ceci est un message automatique, merci de ne pas y répondre.")
        q = self.ligne["quantite"]
        self.q0 = max(7, round(q * r.choice([0.4, 0.5, 0.6])))            # signalé manquant au départ
        self.q1 = self.q0 - r.choice([1, 2, 2, 3])                          # après recomptage
        self.recu = r.randint(1, self.q1 - 1)                               # livraison partielle
        self.reste = self.q1 - self.recu
        self.manque = self.q0                                               # ce qui manque, à ce stade du fil
        self.abimes = r.choice([2, 3, 4])
        self.dates_promises: list[date] = []
        self.suivis: list[str] = []
        self.d = datetime(2026, 11, 3, 8, 30) + timedelta(days=r.randint(0, 2), minutes=r.randint(0, 240))
        self.objet = f"Commande {commande['ref_client']} - livraison incomplète"
        self.total_ht = commande["total_ht"]
        self.faits.update({"client": self.raison_sociale, "commande": commande["ref_client"],
                           "numero_brenor": commande["numero"], "article": self.ligne["ref"],
                           "designation": self.ligne["designation"], "quantite_initiale": self.q0,
                           "quantite_recomptee": self.q1, "quantite_restante": self.reste,
                           "probleme_initial": "manquant"})

    def signature_client(self, c: dict) -> str:
        return self.rng.choice([
            f"{c['prenom']} {c['nom']}\n{c['fonction']}\n{c['raison_sociale']}\n{c['telephone']}",
            f"{c['prenom']} {c['nom']}\n{c['raison_sociale']}",
            f"{c['prenom']}\n\nEnvoyé depuis mon mobile",
            f"{c['prenom']} {c['nom']} | {c['fonction']}\n{c['raison_sociale']} - {c['ville']}\nTél. {c['telephone']}"])

    # ------------------------------------------------------------ écriture des messages

    def avancer(self) -> datetime:
        self.d += timedelta(minutes=self.rng.randint(30, int(max(4, 450 / self.longueur) * 60)))
        if self.d.hour >= 19:
            self.d = self.d.replace(hour=8, minute=self.rng.randint(0, 59)) + timedelta(days=1)
        if self.d.hour < 7:
            self.d = self.d.replace(hour=7, minute=self.rng.randint(30, 59))
        while self.d.weekday() >= 5:
            self.d += timedelta(days=1)
        return self.d

    def ecrire(self, de: Personne, corps: str, a: list[Personne] | None = None, repondre: bool = True,
               transferer: Msg | None = None, objet: str | None = None, auto: bool = False,
               signer: bool = True, interne: bool = False) -> Msg:
        precedent = None
        if repondre and transferer is None:
            precedent = next((m for m in reversed(self.messages) if not m.auto and m.de is not self.transporteur
                              and (interne or not m.interne)), None)
        if objet is None:
            base = self.objet
            if transferer is not None:
                objet = f"TR: {transferer.objet}"
            elif precedent is not None:
                objet = precedent.objet if precedent.objet.startswith("RE:") and self.rng.random() < 0.6 \
                    else f"RE: {base}"
            else:
                objet = base
        texte = corps.strip() + (f"\n\n{de.signature}" if signer else "")
        m = Msg(de, a or [], self.avancer(), objet, texte, cite=precedent, transfere=transferer, auto=auto,
                interne=interne)
        self.messages.append(m)
        return m

    def bonjour(self, nom: str | None = None) -> str:
        prenom = nom.split()[0] if nom else None
        return self.rng.choice([f"Bonjour {prenom}," if prenom else "Bonjour,", "Bonjour,", "Bonjour à tous,",
                                f"Bonjour {prenom}," if prenom else "Madame, Monsieur,"])

    def fin(self) -> str:
        return self.rng.choice(["Cordialement,", "Bien cordialement,", "Merci d'avance,", "Bonne journée,",
                                "Merci,", "Bonne fin de journée,"])

    def date_promise(self, ecart_min: int, ecart_max: int) -> date:
        base = self.dates_promises[-1] if self.dates_promises else self.d.date()
        d = jour_ouvre(max(base, self.d.date()) + timedelta(days=self.rng.randint(ecart_min, ecart_max)))
        self.dates_promises.append(d)
        return d

    def recap(self) -> str:
        return "\n".join(f"- {x['quantite']} x {x['ref']} {x['designation']}" for x in self.lignes)

    def controle(self) -> str:
        sortie = []
        for x in self.lignes:
            livre = x["quantite"] - self.q1 if x is self.ligne else x["quantite"]
            sortie.append(f"{x['ref']} | commandé {x['quantite']} | préparé {x['quantite']} | livré {livre}")
        return "\n".join(sortie)

    def numero_suivi(self) -> str:
        s = f"TA{self.rng.randint(10**9, 10**10 - 1)}FR"
        self.suivis.append(s)
        return s

    # ------------------------------------------------------------ le scénario

    def scenario(self) -> None:
        r, cl, rc, b = self.rng, self.client, self.relais_client, self.brenor
        art = f"{self.ligne['ref']} ({self.ligne['designation']})"
        livree = date.fromisoformat(self.cmd["livree_le"])
        # 1. réclamation initiale
        self.ecrire(cl, f"""{self.bonjour()}

Nous avons réceptionné ce matin la commande {self.cmd['ref_client']} (votre référence {self.cmd['numero']}), livrée le {date_fr(livree, False)}.
{r.choice(['Au déballage', 'Au contrôle de la livraison', 'En vérifiant le colisage'])}, il manque {self.q0} x {art}.
{r.choice(['Le chantier attend ce matériel.', "Nos équipes en ont besoin pour la suite du chantier.", "C'est bloquant pour la pose prévue."])}

Pour mémoire, la commande comprenait :
{self.recap()}

Merci de nous dire rapidement quand vous pouvez livrer le complément.

{self.fin()}""", repondre=False)
        self.extra()
        # 2. accusé de réception
        self.ecrire(b["sav"], f"""{self.bonjour(cl.nom)}

Nous accusons réception de votre réclamation concernant la commande {self.cmd['ref_client']}.
Pouvez-vous nous transmettre une copie du bon de livraison signé, avec les éventuelles réserves notées au transporteur ?
Nous revenons vers vous dès que nous avons vérifié avec l'entrepôt.

{self.fin()}""")
        self.extra()
        # 3. le client envoie le BL
        self.ecrire(cl, f"""{self.bonjour(b['sav'].nom)}

Voici le BL n° BL-{r.randint(100000, 999999)}, réserves notées à la réception. {r.choice(['Photos des palettes en pièce jointe.', 'Je vous mets aussi les photos.', ''])}

{self.fin()}""")
        self.extra()
        # 4. recomptage
        self.manque = self.q1
        self.ecrire(b["sav"], f"""{self.bonjour(cl.nom)}

Après vérification avec l'entrepôt et contrôle du BL, il manque en réalité {self.q1} x {self.ligne['ref']} et non {self.q0} : {self.q0 - self.q1} unité{'s' if self.q0 - self.q1 > 1 else ''} {'ont' if self.q0 - self.q1 > 1 else 'a'} été livrée{'s' if self.q0 - self.q1 > 1 else ''} dans un colis séparé.
Contrôle de l'entrepôt, ligne par ligne :
{self.controle()}

Par ailleurs, le transporteur signale {self.abimes} cartons abîmés sur cette livraison : merci de nous confirmer leur état.

{self.fin()}""", a=[cl, rc])
        self.extra()
        # 5. première date promise
        d1 = self.date_promise(4, 7)
        self.ecrire(b["adv"], f"""{self.bonjour(cl.nom)}

Je prends le relais pour la livraison du complément. Les {self.q1} x {self.ligne['ref']} manquants vous seront livrés le {date_fr(d1)}.

{self.fin()}""", a=[cl, rc])
        self.extra()
        # 6. expédition
        t1 = self.numero_suivi()
        self.ecrire(self.transporteur, f"""Votre colis a été pris en charge.

Expéditeur : Brenor - agence de {self.cmd['agence']}
Destinataire : {self.raison_sociale}
Numéro de suivi : {t1}
Livraison estimée : {date_fr(d1)}""", a=[cl], repondre=False, objet=f"Votre envoi {t1} est en route", signer=True)
        self.extra()
        # 7. livraison partielle
        self.ecrire(cl, f"""{self.bonjour(b['adv'].nom)}

Livraison reçue {r.choice(['ce matin', 'hier en fin de journée', 'aujourd’hui'])}, mais seulement {self.recu} x {self.ligne['ref']} sur les {self.q1} attendus.
Il en manque donc encore {self.reste}. Et pour les {self.abimes} cartons abîmés de la première livraison, le matériel est inutilisable.

{self.fin()}""", a=[b["adv"], b["sav"]])
        self.extra()
        self.manque = self.reste
        # 8. nouvelle date
        d2 = self.date_promise(3, 6)
        self.ecrire(b["adv"], f"""{self.bonjour(cl.nom)}

Toutes nos excuses : le reste de la quantité était en rupture à l'agence. Les {self.reste} unités restantes partiront de Lyon, avec une livraison prévue le {date_fr(d2)}.

{self.fin()}""", a=[cl, rc])
        self.extra()
        # 9. bon de retour pour les cartons abîmés
        retour = f"RET-26-{r.randint(1000, 9999)}"
        self.faits["retour"] = retour
        self.ecrire(b["sav"], f"""{self.bonjour(cl.nom)}

Pour les {self.abimes} cartons abîmés, voici le bon de retour {retour}. Le transporteur passera les reprendre lors de la prochaine livraison ; merci de les laisser à disposition, étiquetés avec ce numéro.

{self.fin()}""", a=[cl, rc])
        self.extra()
        # 10. demande d'avoir
        x1 = r.choice([10, 12, 15])
        self.ecrire(cl, f"""{self.bonjour(b['commercial'].nom)}

Entre les retards et le matériel abîmé, nous avons dû décaler deux interventions. Nous demandons un geste commercial : un avoir de {x1} % sur le montant de la commande {self.cmd['ref_client']}.

{self.fin()}""", a=[b["commercial"], b["sav"]])
        self.extra()
        # 11. contre-proposition
        x2 = r.choice([3, 4, 5])
        self.ecrire(b["commercial"], f"""{self.bonjour(cl.nom)}

Je comprends la gêne occasionnée. Je peux vous proposer un avoir de {x2} % sur la commande, ce qui correspond à notre geste habituel dans ce type de situation.

{self.fin()}""", a=[cl])
        self.extra()
        # 12. le client insiste
        self.ecrire(cl, f"""{self.bonjour(b['commercial'].nom)}

{x2} %, ce n'est pas à la hauteur du préjudice. {r.choice(['Nous sommes clients depuis longtemps.', 'Nous avons des pénalités de retard sur ce chantier.', 'Ce n’est pas la première fois.'])} Faites un effort.

{self.fin()}""", a=[b["commercial"]])
        self.extra()
        # 13. transfert interne pour validation
        x3 = r.choice([6, 7, 8])
        m_avoir = round(self.total_ht * x3 / 100, 2)
        transfert = self.messages[-1]
        self.ecrire(b["commercial"], f"""{b['resp_sav'].nom.split()[0]},

Le client insiste. Je propose de monter à {x3} % sur la commande, soit {montant(m_avoir)} HT. Tu valides ? Pour info, il réclamait {x1} % au départ.""",
                    a=[b["resp_sav"]], transferer=transfert, interne=True)
        self.extra()
        # 14. validation
        self.faits.update({"taux_avoir_demande": x1, "taux_avoir_propose": x2, "taux_avoir": x3,
                           "montant_avoir": m_avoir, "valide_par": b["resp_sav"].nom})
        self.ecrire(b["resp_sav"], f"""{self.bonjour(cl.nom)}

Je valide un avoir de {x3} % sur la commande {self.cmd['ref_client']}, soit {montant(m_avoir)} HT. Il apparaîtra sur votre prochaine facture.

{self.fin()}""", a=[cl, b["commercial"]], repondre=False, objet=f"RE: {self.objet}")
        self.extra()
        # 15. changement d'interlocuteur
        self.ecrire(cl, f"""{self.bonjour()}

Merci pour l'avoir. Je suis en congé à partir de demain pour deux semaines : pour la suite de ce dossier, merci de voir directement avec {rc.nom} ({rc.fonction.lower()}), en copie, qui suivra la livraison du complément.

{self.fin()}""", a=[b["adv"], b["sav"], rc])
        while len(self.messages) < self.longueur and self.extra(force=True):
            pass
        self.faits.update({"date_promise": self.dates_promises[-1].isoformat(), "suivi": self.suivis[-1],
                           "interlocuteur": rc.nom, "dates_promises": [d.isoformat() for d in self.dates_promises],
                           "suivis": list(self.suivis), "nb_messages": len(self.messages)})

    # ------------------------------------------------------------ rebondissements et bruit

    def extra(self, force: bool = False) -> bool:
        """Ajoute un message de remplissage si le fil n'a pas atteint sa longueur cible."""
        if len(self.extras_utilises) >= self.quota or (not force and self.rng.random() < 0.4):
            return False
        candidats = [f for f in (self.relance, self.merci, self.absence, self.interne, self.statut_transporteur,
                                 self.autre_commande, self.report, self.nouvel_envoi, self.appel, self.photos,
                                 self.chantier)
                     if f.__name__ not in ("report", "nouvel_envoi") or self.dates_promises]
        choix = self.rng.choice(candidats)
        choix()
        self.extras_utilises.append(choix.__name__)
        return True

    def relance(self) -> None:
        self.ecrire(self.rng.choice([self.client, self.relais_client]), f"""{self.bonjour()}

{self.rng.choice(['Des nouvelles de notre dossier ?', 'Je me permets de relancer.', 'Toujours rien de votre côté ?', 'Où en est-on ?'])} {self.rng.choice(['Le chantier attend.', 'Merci de me tenir informé.', 'Il nous faut une réponse aujourd’hui.', ''])}

{self.fin()}""", a=[self.brenor["adv"]])

    def merci(self) -> None:
        de = self.rng.choice([self.client, self.relais_client, self.brenor["sav"], self.brenor["adv"]])
        self.ecrire(de, self.rng.choice(["Bien reçu, merci.", "Merci pour le retour.", "C'est noté, merci.",
                                         "Ok, merci de votre réactivité.", "Bien noté."]))

    def absence(self) -> None:
        p = self.rng.choice([self.brenor["commercial"], self.brenor["adv"], self.relais_client])
        retour = self.d.date() + timedelta(days=self.rng.randint(3, 8))
        self.ecrire(p, f"""Je suis absent(e) du bureau et je serai de retour le {date_fr(retour)}. Je n'ai pas accès à ma messagerie.
Pour toute urgence, merci de contacter le standard au 04 72 00 00 00.

Ceci est une réponse automatique.""", signer=False, auto=True,
                    objet=f"Réponse automatique : {self.messages[-1].objet}")

    def interne(self) -> None:
        de, vers = self.rng.sample([self.brenor["adv"], self.brenor["sav"], self.brenor["commercial"],
                                    self.brenor["direction"]], 2)
        self.ecrire(de, f"""{vers.nom.split()[0]},

{self.rng.choice(['Tu peux regarder ce dossier ? Le client commence à s’impatienter.', 'Pour info, je te mets ce fil en copie, on en parle à la réunion de lundi.', 'Attention à ce client, c’est un compte important de l’agence.', 'Tu as vu le stock à Lyon ? On risque encore un retard.'])}""",
                    a=[vers], transferer=self.messages[-1], signer=False, interne=True)

    def statut_transporteur(self) -> None:
        if not self.suivis:
            return self.merci()
        s = self.suivis[-1]
        self.ecrire(self.transporteur, f"""Suivi de votre envoi {s}

Statut : {self.rng.choice(['en cours de livraison', 'arrivé sur la plateforme de Saint-Priest', 'en attente de livraison', 'livraison reportée (destinataire absent)'])}
Mise à jour : {date_fr(self.d.date())}""", a=[self.client], repondre=False, objet=f"Suivi de votre envoi {s}")

    def autre_commande(self) -> None:
        ref = self.autre["ref_client"]
        d = jour_ouvre(self.d.date() + timedelta(days=self.rng.randint(5, 15)))
        q = self.rng.randint(5, 40)
        self.ecrire(self.client, f"""{self.bonjour()}

Sans rapport avec ce litige : pour notre autre commande {ref}, pouvez-vous me confirmer la livraison le {date_fr(d)} ? Il y a {q} unités de {self.autre['article']} dessus.

{self.fin()}""", a=[self.brenor["adv"]])

    def report(self) -> None:
        nouvelle = self.date_promise(2, 5)
        self.ecrire(self.brenor["adv"], f"""{self.bonjour(self.client.nom)}

{self.rng.choice(['Mauvaise nouvelle :', 'Je reviens vers vous :', 'Petit contretemps :'])} le transporteur ne peut pas assurer la date annoncée. La livraison des {self.manque} unités manquantes est reportée au {date_fr(nouvelle)}. Toutes nos excuses.

{self.fin()}""", a=[self.client, self.relais_client])

    def nouvel_envoi(self) -> None:
        s = self.numero_suivi()
        self.ecrire(self.transporteur, f"""Votre colis a été pris en charge.

Expéditeur : Brenor - agence de Lyon
Destinataire : {self.raison_sociale}
Numéro de suivi : {s}
Livraison estimée : {date_fr(self.dates_promises[-1])}""", a=[self.client], repondre=False,
                    objet=f"Votre envoi {s} est en route")

    def appel(self) -> None:
        de = self.rng.choice([self.brenor["sav"], self.brenor["commercial"], self.relais_client])
        self.ecrire(de, f"""{self.bonjour()}

{self.rng.choice(['Pouvons-nous nous appeler demain à 10 h pour faire le point ?', 'Je suis disponible cet après-midi pour un point téléphonique.', 'Suite à notre appel de ce matin, je vous confirme que nous suivons le dossier de près.'])}

{self.fin()}""")

    def chantier(self) -> None:
        d = jour_ouvre(self.d.date() + timedelta(days=self.rng.randint(2, 12)))
        self.ecrire(self.relais_client, f"""{self.bonjour()}

Pour que vous ayez le contexte : {self.rng.choice(['la pose', 'l’installation', 'la mise en service'])} est planifiée le {date_fr(d)} sur le chantier de {self.rng.choice(['la rue des Tanneurs', 'la ZAC des Platanes', 'l’école Jules-Ferry', 'la résidence Les Cèdres'])}. {self.rng.choice(['Nous avons déjà dû décaler une fois.', 'Le maître d’ouvrage nous met la pression.', 'Nous avons trois compagnons mobilisés ce jour-là.'])} Il nous faut impérativement les {self.manque} x {self.ligne['ref']} avant cette date.

{self.fin()}""", a=[self.brenor["adv"], self.client])

    def photos(self) -> None:
        self.ecrire(self.relais_client, f"""{self.bonjour()}

{self.rng.choice(['Je vous renvoie les photos des cartons abîmés, la première série était illisible.', 'Ci-joint les photos prises sur le chantier.', 'Photos des emballages en pièce jointe.'])}

{self.fin()}""")


def ecrire_eml(m: Msg, fil: str, rang: int, ids: dict[int, str]) -> bytes:
    msg = EmailMessage()
    msg["From"] = f"{m.de.nom} <{m.de.email}>"
    msg["To"] = ", ".join(f"{p.nom} <{p.email}>" for p in m.a) or "sav@brenor.example"
    msg["Subject"] = m.objet
    msg["Date"] = format_datetime(m.date.replace(tzinfo=timezone(timedelta(hours=1))))
    msg["Message-ID"] = ids[id(m)]
    if m.cite is not None and id(m.cite) in ids:
        msg["In-Reply-To"] = ids[id(m.cite)]
    if m.auto:
        msg["Auto-Submitted"] = "auto-replied"
    msg.set_content(citer(m, 0, 3))
    return bytes(msg)


def main() -> None:
    rng = random.Random(GRAINE)
    cnx = connecter()
    cnx.row_factory = None
    commandes = cnx.execute("""
        SELECT co.id, co.numero, co.ref_client, co.livree_le, co.client_id, ag.ville
        FROM commandes co JOIN agences ag ON ag.id = co.agence_id
        WHERE co.statut = 'livree' AND co.livree_le BETWEEN '2026-10-20' AND '2026-11-02' AND co.ref_client IS NOT NULL
          AND (SELECT count(*) FROM lignes_commande l WHERE l.commande_id = co.id AND l.quantite >= 10) >= 1
          AND (SELECT count(*) FROM contacts ct WHERE ct.client_id = co.client_id) >= 2
        ORDER BY co.numero""").fetchall()
    choisies = rng.sample(commandes, len(LONGUEURS))
    tous_faits = []
    for (ident, longueur), (cid, numero, ref_client, livree, client_id, ville) in zip(LONGUEURS.items(), choisies):
        contacts = [dict(zip(("prenom", "nom", "email", "fonction", "telephone", "raison_sociale", "ville"), row))
                    for row in cnx.execute("SELECT ct.prenom, ct.nom, ct.email, ct.fonction, ct.telephone, c.raison_sociale, "
                                           "c.ville FROM contacts ct JOIN clients c ON c.id = ct.client_id "
                                           "WHERE ct.client_id = ? ORDER BY ct.id", (client_id,))]
        lignes = [dict(zip(("ref", "designation", "quantite", "prix", "remise"), row))
                  for row in cnx.execute("SELECT a.ref, a.designation, l.quantite, l.prix_unitaire_ht, l.remise_pct "
                                         "FROM lignes_commande l JOIN articles a ON a.id = l.article_id "
                                         "WHERE l.commande_id = ?", (cid,))]
        total = round(sum(x["quantite"] * x["prix"] * (1 - x["remise"] / 100) for x in lignes), 2)
        autre = cnx.execute("SELECT co.ref_client, a.designation FROM commandes co JOIN lignes_commande l ON l.commande_id = co.id "
                            "JOIN articles a ON a.id = l.article_id WHERE co.client_id = ? AND co.id != ? AND co.ref_client IS NOT NULL "
                            "ORDER BY co.date DESC LIMIT 1", (client_id, cid)).fetchone()
        autre = {"ref_client": autre[0], "article": autre[1]} if autre else {"ref_client": "CDE-99999", "article": "divers"}
        fil = Fil(ident, longueur, random.Random(rng.random()), cnx)
        fil.preparer({"numero": numero, "ref_client": ref_client, "livree_le": livree, "agence": ville,
                      "total_ht": total}, contacts[:2], lignes, autre)
        fil.scenario()
        dossier = DOSSIER / ident
        dossier.mkdir(parents=True, exist_ok=True)
        for ancien in dossier.glob("*.eml"):
            ancien.unlink()
        ids = {id(m): f"<{ident}.{k:03d}@brenor.example>" for k, m in enumerate(fil.messages, 1)}
        for k, m in enumerate(fil.messages, 1):
            (dossier / f"{k:03d}.eml").write_bytes(ecrire_eml(m, ident, k, ids))
        tous_faits.append(fil.faits)
        print(f"{ident} : {len(fil.messages)} messages, {len(fil.dates_promises)} dates promises, {len(fil.suivis)} envois")
    (DOSSIER / "faits.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in tous_faits),
                                         encoding="utf-8")


if __name__ == "__main__":
    main()
