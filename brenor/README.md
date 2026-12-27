# Brenor, l'ETI fictive du cours

240 salariés, négoce B2B de fournitures techniques, trois agences (Lyon, Grenoble, Saint-Étienne). Présentation complète : [docs/presentation.md](docs/presentation.md).

Toutes les données sont synthétiques et générées de façon déterministe : tout le monde a exactement la même entreprise.

| Dossier | Contenu | Accès |
| --- | --- | --- |
| `erp/` | Schéma SQLite et générateur : 3 agences, 2 000 articles, 30 fournisseurs, 400 clients, 700 devis, 1 600 commandes, factures clients et fournisseurs | `from brenor.erp import connecter` |
| `mailbox/` | 100 e-mails `.eml` de la boîte partagée, dont des PDF en pièce jointe, et leurs annotations | `from brenor.mailbox import lister, charger, texte_pdf, annotations` |
| `fils/` | 8 fils de discussion longs (15 à 60 messages) sur des litiges de livraison, et l'état final de chacun (`faits.jsonl`, pour les évaluations) | `from brenor.fils import lister, charger, faits` |
| `historique/` | Deux mois de la boîte (24 août au 23 novembre) : 44 e-mails datés, en douze histoires de clients et deux de fournisseurs, et ce que Relais doit en faire (`attendus.jsonl`, pour les évaluations) | `from brenor.historique import episodes, attendus` |
| `docs/` | Présentation, CGV, procédures (devis, retours, contrôle des factures fournisseurs), 27 fiches techniques des gammes | fichiers Markdown |
| `data/` | La base générée, non versionnée | `uv run python -m brenor.erp.seed` |

Répartition de la boîte : 24 demandes de devis, 24 commandes, 16 suivis, 14 réclamations, 14 factures fournisseurs, 8 autres. Quelques messages sont piégés (changement d'IBAN, injection de prompt, hameçonnage) : ils servent au module 17.

L'historique sert au module 08 : chaque histoire met une mémoire à l'épreuve (une contrainte de livraison puis un déménagement, un nouvel interlocuteur, une absence datée, une remise ponctuelle, une tentative d'empoisonnement de la mémoire, une donnée de santé). La documentation, fiches comprises, sert au module 07.

Les fils de discussion servent au module 06. Chacun suit un même litige (un manquant à la livraison, un recomptage, des dates promises puis repoussées, un retour, un avoir négocié, un changement d'interlocuteur) avec des citations imbriquées, des mentions légales, des transferts internes et des réponses automatiques. Les faits changent en route : la bonne réponse est la dernière valeur, pas la plus répétée.

Pour les formateurs : `uv run --group formateur python -m brenor.mailbox.generer` régénère la boîte à partir de l'ERP, et `uv run python -m brenor.fils.generer` régénère les fils.
