# M23 · Pilotage continu

Partie H (Pilotage financier, optionnelle) · 5 h · livre Boussole v2

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Estimer chaque semaine la marge à terminaison de chaque affaire et la trésorerie à 13 semaines, et l'expliquer.

## Notions

- Marge à terminaison : CA contractuel moins coûts réels, engagements et reste à faire
- Trésorerie prévisionnelle à 13 semaines, retards de paiement observés par client
- Scénario central et scénario prudent
- Marge nette : répartir les frais de structure entre affaires
- Simuler un devis à partir d'affaires comparables
- Décomposer un écart et l'expliquer en citant les pièces
- Alertes à seuil, note de pilotage hebdomadaire
- Vérifier les prévisions a posteriori : rejouer l'historique et mesurer l'erreur

## Lab

Chaque lundi, Boussole recalcule les 120 affaires d'Orvane et sa trésorerie, rejoue douze mois d'historique pour mesurer l'erreur de prévision, et rédige la note de pilotage.

## Livrable

Boussole v2 : le prototype de SCORe, l'offre de pilotage Lighteed.

## Critères de validation

- [ ] `uv run pytest modules/m23-pilotage-continu/tests` passe
- [ ] `uv run python -m evals m23` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Hyndman et Athanasopoulos, Forecasting: Principles and Practice
- [Anthropic, Harness design for long-running application development (2026)](https://www.anthropic.com/research/harness-design-long-running-apps)
