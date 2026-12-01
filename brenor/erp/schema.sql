-- ERP simulé de Brenor. Montants en euros, hors taxes sauf mention ttc.
CREATE TABLE agences (
  id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, nom TEXT NOT NULL, ville TEXT NOT NULL
);
CREATE TABLE familles (
  id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, nom TEXT NOT NULL
);
CREATE TABLE fournisseurs (
  id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, nom TEXT NOT NULL,
  email_compta TEXT NOT NULL, iban TEXT NOT NULL, delai_paiement_jours INTEGER NOT NULL
);
CREATE TABLE articles (
  id INTEGER PRIMARY KEY, ref TEXT UNIQUE NOT NULL, designation TEXT NOT NULL,
  famille_id INTEGER NOT NULL REFERENCES familles(id),
  fournisseur_id INTEGER NOT NULL REFERENCES fournisseurs(id),
  unite TEXT NOT NULL, prix_achat_ht REAL NOT NULL, prix_vente_ht REAL NOT NULL,
  actif INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE stock (
  article_id INTEGER NOT NULL REFERENCES articles(id),
  agence_id INTEGER NOT NULL REFERENCES agences(id),
  quantite INTEGER NOT NULL, seuil_reappro INTEGER NOT NULL,
  PRIMARY KEY (article_id, agence_id)
);
CREATE TABLE clients (
  id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, raison_sociale TEXT NOT NULL,
  segment TEXT NOT NULL CHECK (segment IN ('artisan','entreprise_btp','industriel')),
  agence_id INTEGER NOT NULL REFERENCES agences(id), ville TEXT NOT NULL, domaine_email TEXT NOT NULL,
  delai_paiement_jours INTEGER NOT NULL, remise_pct REAL NOT NULL, encours_max REAL NOT NULL,
  client_depuis TEXT NOT NULL
);
CREATE TABLE contacts (
  id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL REFERENCES clients(id),
  prenom TEXT NOT NULL, nom TEXT NOT NULL, email TEXT UNIQUE NOT NULL, telephone TEXT NOT NULL,
  fonction TEXT NOT NULL
);
CREATE TABLE devis (
  id INTEGER PRIMARY KEY, numero TEXT UNIQUE NOT NULL, client_id INTEGER NOT NULL REFERENCES clients(id),
  contact_id INTEGER REFERENCES contacts(id), date TEXT NOT NULL, validite_jours INTEGER NOT NULL,
  statut TEXT NOT NULL CHECK (statut IN ('envoye','accepte','refuse','expire'))
);
CREATE TABLE lignes_devis (
  devis_id INTEGER NOT NULL REFERENCES devis(id), article_id INTEGER NOT NULL REFERENCES articles(id),
  quantite INTEGER NOT NULL, prix_unitaire_ht REAL NOT NULL, remise_pct REAL NOT NULL
);
CREATE TABLE commandes (
  id INTEGER PRIMARY KEY, numero TEXT UNIQUE NOT NULL, client_id INTEGER NOT NULL REFERENCES clients(id),
  contact_id INTEGER REFERENCES contacts(id), ref_client TEXT, agence_id INTEGER NOT NULL REFERENCES agences(id),
  date TEXT NOT NULL, livraison_prevue TEXT NOT NULL, livree_le TEXT,
  statut TEXT NOT NULL CHECK (statut IN ('confirmee','preparee','expediee','livree','annulee'))
);
CREATE TABLE lignes_commande (
  commande_id INTEGER NOT NULL REFERENCES commandes(id), article_id INTEGER NOT NULL REFERENCES articles(id),
  quantite INTEGER NOT NULL, prix_unitaire_ht REAL NOT NULL, remise_pct REAL NOT NULL
);
CREATE TABLE factures_clients (
  id INTEGER PRIMARY KEY, numero TEXT UNIQUE NOT NULL, commande_id INTEGER NOT NULL REFERENCES commandes(id),
  client_id INTEGER NOT NULL REFERENCES clients(id), date TEXT NOT NULL, echeance TEXT NOT NULL,
  montant_ht REAL NOT NULL, tva REAL NOT NULL, montant_ttc REAL NOT NULL, payee_le TEXT
);
CREATE TABLE factures_fournisseurs (
  id INTEGER PRIMARY KEY, numero TEXT NOT NULL, fournisseur_id INTEGER NOT NULL REFERENCES fournisseurs(id),
  date TEXT NOT NULL, echeance TEXT NOT NULL, montant_ht REAL NOT NULL, tva REAL NOT NULL,
  montant_ttc REAL NOT NULL, iban_indique TEXT NOT NULL,
  statut TEXT NOT NULL CHECK (statut IN ('a_controler','validee','payee','bloquee')),
  UNIQUE (fournisseur_id, numero)
);
