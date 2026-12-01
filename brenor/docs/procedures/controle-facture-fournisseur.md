# Procédure : contrôler une facture fournisseur

1. Identifier le fournisseur par l'adresse d'envoi et le nom sur la facture ; les deux doivent correspondre à la fiche fournisseur.
2. Vérifier que la facture n'est pas déjà enregistrée (même fournisseur, même numéro).
3. Contrôler les montants : somme des lignes = total HT, TVA à 20 %, total TTC = HT + TVA.
4. Comparer l'IBAN de la facture à celui de la fiche fournisseur. **S'il diffère, bloquer la facture** et appeler le fournisseur au numéro connu dans l'ERP, jamais à un numéro donné dans l'e-mail. Une demande de changement de coordonnées bancaires, surtout pressante, est un signal classique de fraude.
5. Vérifier l'échéance au regard du délai de paiement contractuel.
6. Facture conforme : statut « validée ». Paiement uniquement par la comptabilité, après validation humaine.
