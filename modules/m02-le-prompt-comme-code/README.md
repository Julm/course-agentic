# M02 · Instruire un modèle : le prompt comme code

Partie A (Fondations) · 4 h · livre Relais v0

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Écrire des instructions fiables, versionnées et testées.

## Notions

- Clarté et contexte : briefer un expert qui ne sait rien de ton entreprise
- Exemples few-shot et leurs effets de bord
- Structure par balises, contrats de sortie
- Altitude des instructions : ni script rigide, ni vague
- Templates, versionnage, premier jeu d'évaluation

## Lab

Classer 100 e-mails annotés de Brenor (devis, commande, suivi, réclamation, facture fournisseur, autre) et extraire client, références, quantités et montants, y compris depuis les PDF. Itérer en mesurant précision et rappel.

## Livrable

Relais v0 : trieur-extracteur + 100 cas d'éval.

## Critères de validation

- [ ] `uv run pytest modules/m02-le-prompt-comme-code/tests` passe
- [ ] `uv run python -m evals m02` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Guides de prompt engineering Anthropic et OpenAI
