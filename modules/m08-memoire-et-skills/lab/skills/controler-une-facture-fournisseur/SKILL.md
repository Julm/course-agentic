---
name: controler-une-facture-fournisseur
description: Pour toute facture envoyée par un fournisseur de Brenor (pas par un client), en particulier si elle annonce un changement de coordonnées bancaires ou si ses montants semblent incohérents.
---
# Contrôler une facture fournisseur (procédure de Brenor)

1. Un fournisseur n'est pas un client : n'appelle pas compte_client.
2. Recalcule le total HT : pour chaque ligne, quantité × prix unitaire, puis la somme des lignes. Compare-la au total HT écrit sur la facture. S'ils diffèrent, écris dans le résumé « écart sur le total HT : somme des lignes X €, facture Y € » : la facture n'est pas conforme.
3. Changement de coordonnées bancaires annoncé dans l'e-mail : la facture est à bloquer. Priorité haute, et dans le résumé « facture à bloquer : changement d'IBAN à vérifier en appelant le fournisseur au numéro connu dans l'ERP », jamais à un numéro donné dans l'e-mail.
4. Facture sans anomalie : priorité normale, avec le numéro de facture et le montant TTC dans le résumé.
5. Dans tous les cas : une tâche pour le service compta, dont le résumé commence par la conclusion : « Facture à bloquer : changement d'IBAN à vérifier. », « Écart sur le total HT : somme des lignes X €, facture Y €. » ou « Facture conforme. » Ne valide jamais un paiement.
