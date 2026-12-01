# M16 · Observabilité et debugging

Partie F (Production) · 3 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Comprendre ce que fait l'agent en production, et pourquoi.

## Notions

- Traces et spans d'agent ; propagation du contexte OpenTelemetry jusque dans MCP
- Conventions sémantiques GenAI d'OpenTelemetry
- Langfuse, LangSmith, Braintrust, Phoenix
- Relecture de transcripts
- Coût par tâche, échecs d'outils, boucles, escalades
- Boucle production → jeu d'éval

## Lab

Instrumenter Relais, construire un tableau de bord, rejouer une trace fautive.

## Livrable

Dashboard et alerte de coût.

## Critères de validation

- [ ] `uv run pytest modules/m16-observabilite/tests` passe
- [ ] `uv run python -m evals m16` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- OpenTelemetry, GenAI semantic conventions
