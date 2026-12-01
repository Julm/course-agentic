"""Premier contact avec Brenor : ce que contient l'ERP et la boîte de réception.

    uv run python modules/m00-mise-en-place/lab/explorer.py
"""
from collections import Counter

from brenor.erp import connecter
from brenor.mailbox import annotations, charger, lister


def main() -> None:
    cnx = connecter()
    print("ERP de Brenor")
    for table in ["agences", "articles", "fournisseurs", "clients", "contacts", "devis", "commandes",
                  "factures_clients", "factures_fournisseurs"]:
        print(f"  {table:<22}{cnx.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>6}")
    impayes = cnx.execute("SELECT COUNT(*), ROUND(SUM(montant_ttc)) FROM factures_clients "
                          "WHERE payee_le IS NULL AND echeance < '2026-12-01'").fetchone()
    print(f"  factures clients échues non payées : {impayes[0]} pour {impayes[1]:,.0f} € TTC".replace(",", " "))

    ids = lister()
    print(f"\nBoîte de réception : {len(ids)} e-mails")
    print("  " + ", ".join(f"{k} {v}" for k, v in Counter(a["categorie"] for a in annotations().values()).items()))
    premier = charger(ids[0])
    print(f"\nLe plus ancien : « {premier['objet']} » de {premier['nom_expediteur']}\n")
    print(premier["corps"][:400])


if __name__ == "__main__":
    main()
