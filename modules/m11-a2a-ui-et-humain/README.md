# M11 · Interopérabilité et humain dans la boucle

Partie D (Écosystème) · 3 h · livre Relais v4

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Connecter l'agent à d'autres agents et à des humains qui supervisent vraiment.

## Notions

- A2A v1.0 (Agentic AI Foundation) : Agent Card, tâches, artefacts ; différence avec MCP
- AG-UI : streaming agent ↔ interface
- Fatigue d'approbation : 93 % des demandes acceptées par réflexe
- Approbation par niveaux : lecture libre, écriture réversible, action engageante
- Classifieur d'actions, escalade après refus répétés
- Agents asynchrones, reprise après interruption

## Lab

Interface qui diffuse les étapes, avec validation humaine des remises au-delà de 15 %, des avoirs et des paiements fournisseurs ; le reste passe sans friction.

## Livrable

Relais v4 : MCP, framework retenu, validation humaine par niveaux.

## Critères de validation

- [ ] `uv run pytest modules/m11-a2a-ui-et-humain/tests` passe
- [ ] `uv run python -m evals m11` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Spécification A2A](https://a2a-protocol.org/latest/)
- [Anthropic, How we built Claude Code auto mode (2026)](https://www.anthropic.com/research/claude-code-auto-mode)
- Documentation AG-UI
