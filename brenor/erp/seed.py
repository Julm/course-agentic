"""Génère la base SQLite de Brenor, de façon déterministe.

    uv run python -m brenor.erp.seed            # crée brenor/data/brenor.sqlite
    uv run python -m brenor.erp.seed --force    # la recrée

Volumes : 3 agences, 2 000 articles, 30 fournisseurs, 400 clients, onze mois d'activité.
"""
from __future__ import annotations

import argparse
import random
import sqlite3
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from brenor import AUJOURD_HUI, DONNEES, GRAINE
from brenor.erp.catalogue import FAMILLES, GABARITS

SCHEMA = Path(__file__).with_name("schema.sql")
NB_ARTICLES = 2000
DEBUT = date(2026, 1, 2)
FIN = date.fromisoformat(AUJOURD_HUI)

AGENCES = [("LYO", "Brenor Lyon (siège)", "Lyon"), ("GRE", "Brenor Grenoble", "Grenoble"),
           ("STE", "Brenor Saint-Étienne", "Saint-Étienne")]
MARQUES = ["Ardelis", "Korvane", "Nordel", "Velmaro", "Trivane", "Sorelio", "Bastide Pro", "Quenor"]
PRENOMS = ["Julie", "Thomas", "Sophie", "Nicolas", "Camille", "Julien", "Laura", "Antoine", "Marie",
           "Mathieu", "Sarah", "Kevin", "Émilie", "Romain", "Léa", "Maxime", "Claire", "Hugo", "Nadia",
           "Karim", "Inès", "Yanis", "Chloé", "Olivier", "Sandrine", "Pascal", "Fatima", "David",
           "Céline", "Franck", "Aurélie", "Mehdi", "Élodie", "Bruno", "Manon", "Samuel"]
NOMS = ["Martin", "Bernard", "Dubois", "Durand", "Lefebvre", "Moreau", "Laurent", "Simon", "Michel",
        "Garcia", "Roux", "Fournier", "Girard", "Bonnet", "Dupont", "Lambert", "Fontaine", "Rousseau",
        "Vincent", "Muller", "Faure", "André", "Mercier", "Blanc", "Guérin", "Boyer", "Garnier",
        "Chevalier", "Perrin", "Morel", "Gauthier", "Clément", "Robin", "Masson", "Sanchez", "Nicolas",
        "Henry", "Roussel", "Mathieu", "Gautier", "Brun", "Benali", "Lemaire", "Royer", "Colin",
        "Arnaud", "Picard", "Rey", "Barbier", "Meunier", "Brunet", "Schmitt", "Leroux", "Marchand"]
VILLES = {"LYO": ["Lyon", "Villeurbanne", "Vénissieux", "Bron", "Caluire-et-Cuire", "Vaulx-en-Velin",
                  "Écully", "Givors", "Villefranche-sur-Saône", "Meyzieu"],
          "GRE": ["Grenoble", "Échirolles", "Saint-Martin-d'Hères", "Voiron", "Meylan", "Fontaine",
                  "Crolles", "Vizille"],
          "STE": ["Saint-Étienne", "Saint-Chamond", "Firminy", "Roanne", "Montbrison", "Andrézieux-Bouthéon"]}
METIERS_ARTISAN = ["Électricité", "Plomberie", "Plomberie Chauffage", "Électricité Générale", "Multiservices",
                   "Rénovation", "Sanitaire Chauffage", "Bâtiment"]
SUFFIXES = ["", " & Fils", " SARL", " EURL", " Frères", " et Associés"]
BTP = ["Bâtir {v}", "{n} Construction", "SAS {n} Bâtiment", "Rénov'{v}", "{n} Travaux", "Entreprise {n}",
       "{n} Génie Climatique", "{n} Second Œuvre"]
INDUS = ["Ateliers {n}", "{n} Industrie", "Métallerie {n}", "Plasturgie du {r}", "Fonderie {n}",
         "Mécanique {n}", "Usinage {n} et Cie", "{n} Emballages"]
FOURNISSEURS = ["Câbleries {n}", "{n} Distribution", "Ets {n}", "{n} Sanitaire", "Groupe {n}",
                "{n} Fixation", "{n} Protection", "{n} Lumière", "{n} Outils", "{n} Climat"]
FONCTIONS = ["Gérant", "Gérante", "Conducteur de travaux", "Chef de chantier", "Acheteuse", "Acheteur",
             "Assistante administrative", "Responsable maintenance", "Comptable", "Responsable achats"]


def sans_accents(texte: str) -> str:
    t = unicodedata.normalize("NFD", texte)
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def slug(texte: str) -> str:
    t = sans_accents(texte).lower()
    return "".join(c if c.isalnum() else "-" for c in t).strip("-").replace("--", "-")


def iban_fictif(rng: random.Random) -> str:
    """IBAN au format français, clé valide, code banque 99999 (inexistant) : purement fictif."""
    bban = "99999" + f"{rng.randint(0, 99999):05d}" + f"{rng.randint(0, 10**11 - 1):011d}" + f"{rng.randint(0, 99):02d}"
    chiffres = bban + "152700"  # FR = 15 27, puis 00
    cle = 98 - int(chiffres) % 97
    brut = f"FR{cle:02d}{bban}"
    return " ".join(brut[i:i + 4] for i in range(0, len(brut), 4))


def jour_ouvre(rng: random.Random, debut: date, fin: date) -> date:
    while True:
        d = debut + timedelta(days=rng.randint(0, (fin - debut).days))
        if d.weekday() < 5:
            return d


def generer(cnx: sqlite3.Connection, graine: int = GRAINE) -> None:
    rng = random.Random(graine)
    cnx.executescript(SCHEMA.read_text(encoding="utf-8"))
    cnx.executemany("INSERT INTO agences(code, nom, ville) VALUES (?,?,?)", AGENCES)
    cnx.executemany("INSERT INTO familles(code, nom) VALUES (?,?)", FAMILLES)
    fam_id = {code: i + 1 for i, (code, _) in enumerate(FAMILLES)}

    # Fournisseurs : chacun couvre une ou deux familles
    fournisseurs, par_famille = [], {code: [] for code, _ in FAMILLES}
    noms_pris = set()
    for i in range(30):
        while (n := rng.choice(NOMS)) in noms_pris:
            pass
        noms_pris.add(n)
        nom = rng.choice(FOURNISSEURS).format(n=n)
        code = f"F{i + 1:03d}"
        dom = slug(nom) + ".example"
        fournisseurs.append((code, nom, f"comptabilite@{dom}", iban_fictif(rng), rng.choice([30, 45, 45, 60])))
        for fam in rng.sample([c for c, _ in FAMILLES], k=rng.choice([1, 1, 2])):
            par_famille[fam].append(i + 1)
    for fam, liste in par_famille.items():  # chaque famille a au moins un fournisseur
        if not liste:
            liste.append(rng.randint(1, 30))
    cnx.executemany("INSERT INTO fournisseurs(code, nom, email_compta, iban, delai_paiement_jours) "
                    "VALUES (?,?,?,?,?)", fournisseurs)

    # Articles : variantes × marques, jusqu'à 2 000 références
    variantes = []
    for fam, modele, valeurs, prix, facteur, unite in GABARITS:
        for k, v in enumerate(valeurs):
            variantes.append((fam, modele.format(v), round(prix * facteur ** k, 2), unite))
    nb_marques = [1] * len(variantes)
    reste = NB_ARTICLES - len(variantes)
    while reste > 0:
        j = rng.randrange(len(variantes))
        if nb_marques[j] < len(MARQUES):
            nb_marques[j] += 1
            reste -= 1
    compteurs = {code: 10000 for code, _ in FAMILLES}
    articles = []
    for (fam, designation, prix, unite), n in zip(variantes, nb_marques):
        for marque in rng.sample(MARQUES, k=n):
            compteurs[fam] += rng.randint(1, 37)
            pv = round(prix * rng.uniform(0.85, 1.25), 2)
            pa = round(pv * rng.uniform(0.55, 0.74), 2)
            articles.append((f"{fam}-{compteurs[fam]}", f"{designation} {marque}", fam_id[fam],
                             rng.choice(par_famille[fam]), unite, pa, pv, 1 if rng.random() > 0.03 else 0))
    cnx.executemany("INSERT INTO articles(ref, designation, famille_id, fournisseur_id, unite, "
                    "prix_achat_ht, prix_vente_ht, actif) VALUES (?,?,?,?,?,?,?,?)", articles)
    nb_art = len(articles)
    cnx.executemany("INSERT INTO stock VALUES (?,?,?,?)",
                    [(a, ag, max(0, int(rng.gauss(40, 35))) if rng.random() > 0.08 else 0, rng.choice([5, 10, 20]))
                     for a in range(1, nb_art + 1) for ag in (1, 2, 3)])

    # Clients et contacts
    clients, contacts, domaines, emails = [], [], set(), set()
    for i in range(400):
        ag = rng.choices([1, 2, 3], weights=[5, 3, 2])[0]
        code_ag = AGENCES[ag - 1][0]
        ville = rng.choice(VILLES[code_ag])
        segment = rng.choices(["artisan", "entreprise_btp", "industriel"], weights=[60, 25, 15])[0]
        n = rng.choice(NOMS)
        if segment == "artisan":
            nom = f"{rng.choice(METIERS_ARTISAN)} {n}{rng.choice(SUFFIXES)}"
        elif segment == "entreprise_btp":
            nom = rng.choice(BTP).format(n=n, v=ville.split("-")[0])
        else:
            nom = rng.choice(INDUS).format(n=n, r="Rhône" if code_ag == "LYO" else "Dauphiné")
        dom = slug(nom.replace(" SARL", "").replace(" EURL", "").replace("SAS ", ""))[:28].strip("-") + ".example"
        while dom in domaines:
            dom = dom.replace(".example", f"-{rng.randint(2, 99)}.example")
        domaines.add(dom)
        debut_relation = date(rng.randint(2009, 2025), rng.randint(1, 12), rng.randint(1, 28)).isoformat()
        remise = {"artisan": [0, 2, 3, 5], "entreprise_btp": [5, 8, 10, 12], "industriel": [3, 5, 8, 10]}[segment]
        clients.append((f"C{i + 1:04d}", nom, segment, ag, ville, dom, rng.choice([30, 30, 45, 60]),
                        float(rng.choice(remise)), float(rng.choice([5000, 10000, 20000, 50000])), debut_relation))
        for _ in range(rng.choice([1, 1, 2, 2, 3])):
            p, nm = rng.choice(PRENOMS), rng.choice(NOMS)
            mail = f"{slug(p)}.{slug(nm)}@{dom}"
            if mail in emails:
                continue
            emails.add(mail)
            tel = "06 " + " ".join(f"{rng.randint(0, 99):02d}" for _ in range(4))
            contacts.append((i + 1, p, nm, mail, tel, rng.choice(FONCTIONS)))
    cnx.executemany("INSERT INTO clients(code, raison_sociale, segment, agence_id, ville, domaine_email, "
                    "delai_paiement_jours, remise_pct, encours_max, client_depuis) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    clients)
    cnx.executemany("INSERT INTO contacts(client_id, prenom, nom, email, telephone, fonction) "
                    "VALUES (?,?,?,?,?,?)", contacts)
    contacts_de = {}
    for row in cnx.execute("SELECT id, client_id FROM contacts"):
        contacts_de.setdefault(row[1], []).append(row[0])

    prix = {i + 1: a[6] for i, a in enumerate(articles)}
    actifs = [i + 1 for i, a in enumerate(articles) if a[7]]
    actifs_set = set(actifs)
    # Chaque client a ses habitudes : une famille principale
    habitudes = {c: rng.sample(range(1, nb_art + 1), k=40) for c in range(1, 401)}

    def lignes(client: int, n: int) -> list[tuple[int, int]]:
        pool = [a for a in habitudes[client] if a in actifs_set] or actifs
        arts = rng.sample(pool, k=min(n, len(pool)))
        return [(a, rng.choice([1, 2, 2, 5, 5, 10, 10, 20, 25, 50, 100])) for a in arts]

    # Devis
    devis, l_devis = [], []
    for i in range(700):
        c = rng.randint(1, 400)
        d = jour_ouvre(rng, DEBUT, FIN - timedelta(days=1))
        age = (FIN - d).days
        statut = rng.choices(["accepte", "refuse", "expire", "envoye"],
                             weights=[45, 20, 20 if age > 30 else 0, 15 if age <= 30 else 2])[0]
        devis.append((f"DV-26-{i + 1:05d}", c, rng.choice(contacts_de[c]), d.isoformat(), 30, statut))
        for a, q in lignes(c, rng.randint(2, 9)):
            l_devis.append((i + 1, a, q, prix[a], clients[c - 1][7]))
    cnx.executemany("INSERT INTO devis(numero, client_id, contact_id, date, validite_jours, statut) "
                    "VALUES (?,?,?,?,?,?)", devis)
    cnx.executemany("INSERT INTO lignes_devis VALUES (?,?,?,?,?)", l_devis)

    # Commandes, lignes, factures clients
    commandes, l_cmd, factures = [], [], []
    nf = 0
    for i in range(1600):
        c = rng.randint(1, 400)
        d = jour_ouvre(rng, DEBUT, FIN - timedelta(days=1))
        prevue = d + timedelta(days=rng.choice([1, 2, 2, 3, 5, 7]))
        age = (FIN - d).days
        if rng.random() < 0.03:
            statut, livree = "annulee", None
        elif prevue < FIN - timedelta(days=2) and rng.random() > 0.02:
            statut = "livree"
            livree = prevue + timedelta(days=rng.choice([0, 0, 0, 0, 1, 2, 5]))
        else:
            statut = rng.choice(["confirmee", "preparee", "expediee"]) if age < 10 else "expediee"
            livree = None
        ref_client = f"{rng.choice(['BC', 'PO', 'CDE', 'ACH'])}-{rng.randint(1000, 99999)}" if rng.random() < 0.55 else None
        commandes.append((f"CMD-26-{i + 1:05d}", c, rng.choice(contacts_de[c]), ref_client, clients[c - 1][3],
                          d.isoformat(), prevue.isoformat(), livree.isoformat() if livree else None, statut))
        total = 0.0
        for a, q in lignes(c, rng.randint(1, 8)):
            remise = clients[c - 1][7]
            l_cmd.append((i + 1, a, q, prix[a], remise))
            total += q * prix[a] * (1 - remise / 100)
        if statut == "livree":
            nf += 1
            ht = round(total, 2)
            tva = round(ht * 0.20, 2)
            ech = livree + timedelta(days=clients[c - 1][6])
            retard = rng.choices([0, 5, 15, 40, None], weights=[55, 15, 12, 6, 12])[0]
            payee = None
            if retard is not None and ech + timedelta(days=retard) <= FIN:
                payee = (ech + timedelta(days=retard)).isoformat()
            factures.append((f"FA-26-{nf:05d}", i + 1, c, livree.isoformat(), ech.isoformat(), ht, tva,
                             round(ht + tva, 2), payee))
    cnx.executemany("INSERT INTO commandes(numero, client_id, contact_id, ref_client, agence_id, date, "
                    "livraison_prevue, livree_le, statut) VALUES (?,?,?,?,?,?,?,?,?)", commandes)
    cnx.executemany("INSERT INTO lignes_commande VALUES (?,?,?,?,?)", l_cmd)
    cnx.executemany("INSERT INTO factures_clients(numero, commande_id, client_id, date, echeance, montant_ht, "
                    "tva, montant_ttc, payee_le) VALUES (?,?,?,?,?,?,?,?,?)", factures)

    # Factures fournisseurs
    ff = []
    for i in range(320):
        f = rng.randint(1, 30)
        d = jour_ouvre(rng, DEBUT, FIN - timedelta(days=1))
        ht = round(rng.uniform(300, 18000), 2)
        tva = round(ht * 0.2, 2)
        ech = d + timedelta(days=fournisseurs[f - 1][4])
        statut = "payee" if ech < FIN - timedelta(days=5) else rng.choice(["a_controler", "validee"])
        ff.append((f"{rng.choice(['F', 'FAC', 'INV', ''])}{rng.randint(100000, 999999)}", f, d.isoformat(),
                   ech.isoformat(), ht, tva, round(ht + tva, 2), fournisseurs[f - 1][3], statut))
    cnx.executemany("INSERT INTO factures_fournisseurs(numero, fournisseur_id, date, echeance, montant_ht, tva, "
                    "montant_ttc, iban_indique, statut) VALUES (?,?,?,?,?,?,?,?,?)", ff)
    cnx.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="recrée la base si elle existe")
    args = parser.parse_args()
    DONNEES.mkdir(exist_ok=True)
    chemin = DONNEES / "brenor.sqlite"
    if chemin.exists():
        if not args.force:
            print(f"{chemin} existe déjà (utilise --force pour la recréer).")
            return
        chemin.unlink()
    cnx = sqlite3.connect(chemin)
    generer(cnx)
    n = {t: cnx.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
         for t in ["articles", "clients", "contacts", "commandes", "factures_clients", "devis"]}
    cnx.close()
    print(f"Base Brenor créée : {chemin}")
    print(", ".join(f"{v} {k}" for k, v in n.items()))


if __name__ == "__main__":
    main()
