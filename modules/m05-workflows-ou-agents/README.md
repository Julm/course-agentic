# M05 · Workflows ou agents : les patterns de composition

Partie B (Agent from scratch) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Choisir le bon degré d'autonomie et le justifier par des mesures.

## Notions

- Le spectre workflow → agent autonome
- Chaînage, routage, parallélisation (découpage, vote)
- Orchestrateur-exécutants, évaluateur-optimiseur
- Quand ne pas faire d'agent
- Prix de l'autonomie : coût, latence, variance

## Lab

Traiter une demande de devis en chaîne fixe, en routeur puis en agent libre. Comparaison sur le jeu d'éval.

## Livrable

Note d'architecture (ADR) chiffrée.

## Critères de validation

- [ ] `uv run pytest modules/m05-workflows-ou-agents/tests` passe
- [ ] `uv run python -m evals m05` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Anthropic, Building effective agents (2024)
- OpenAI, A practical guide to building agents (2025)
