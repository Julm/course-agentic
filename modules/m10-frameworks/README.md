# M10 · Frameworks : choisir en connaissance de cause

Partie D (Écosystème) · 4 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Savoir ce que chaque framework apporte et coûte, et migrer sans douleur.

## Notions

- Claude Agent SDK ; OpenAI Agents SDK (handoffs, guardrails, sessions, sandbox agents)
- LangGraph : graphe d'état, checkpoints, interruptions
- Google ADK, Microsoft Agent Framework
- Pydantic AI, smolagents, CrewAI
- Critères : flux de contrôle, état, durabilité, observabilité, portabilité
- Exécution durable (Temporal, checkpointing)

## Lab

Porter l'agent fait main vers deux frameworks. Tableau mesuré : lignes de code, coût, qualité, facilité de debug.

## Livrable

ADR de choix de framework.

## Critères de validation

- [ ] `uv run pytest modules/m10-frameworks/tests` passe
- [ ] `uv run python -m evals m10` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)
- Documentations officielles des autres frameworks
