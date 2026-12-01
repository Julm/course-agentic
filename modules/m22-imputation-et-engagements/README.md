# M22 · Imputation et engagements

Partie H (Pilotage financier, optionnelle) · 5 h · livre Boussole v1

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Alimenter la comptabilité analytique sans saisie manuelle, avec un humain sur les cas douteux.

## Notions

- Imputation analytique : rattacher factures, frais et temps à une affaire
- Score de confiance, seuil, file de validation humaine
- Extraire les engagements des devis signés, bons de commande et contrats de sous-traitance
- Rapprochement commande, réception, facture
- Collecter le reste à faire par conversation avec les chefs de projet
- Détecter les anomalies : doublons, IBAN modifié, dépense hors budget

## Lab

Imputer six mois de pièces d'Orvane ; mesurer la précision et le taux de passage en validation humaine. Un agent interroge trois chefs de projet simulés sur leur reste à faire.

## Livrable

Boussole v1 : analytique alimentée en continu.

## Critères de validation

- [ ] `uv run pytest modules/m22-imputation-et-engagements/tests` passe
- [ ] `uv run python -m evals m22` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Writing effective tools for agents, with agents (2025)](https://www.anthropic.com/research/writing-tools-for-agents)
- [Anthropic, How we built Claude Code auto mode (2026)](https://www.anthropic.com/research/claude-code-auto-mode)
