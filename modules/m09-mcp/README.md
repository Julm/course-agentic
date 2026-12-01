# M09 · MCP : brancher l'agent sur le monde

Partie D (Écosystème) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Exposer et consommer des capacités avec la révision 2026-07-28 du Model Context Protocol.

## Notions

- Hôte, client, serveur ; tools, resources, prompts
- Protocole sans état : plus de handshake, server/discover, version et capacités à chaque requête
- Requêtes multi-allers-retours (input_required) pour l'elicitation
- Sampling, roots et logging dépréciés : quoi faire à la place
- Streamable HTTP ; cache des listes (ttlMs), ordre déterministe des outils
- Autorisation OAuth 2.1, Client ID Metadata Documents
- Extensions officielles : Tasks, Skills over MCP, MCP Apps
- Limite : explosion du contexte, d'où l'exécution de code sur MCP

## Lab

Serveur MCP de l'ERP Brenor (comptes, stock, commandes, factures) en Python, avec une tâche longue (export) via l'extension Tasks, testé à l'Inspector et branché sur deux hôtes.

## Livrable

Serveur MCP déployable.

## Critères de validation

- [ ] `uv run pytest modules/m09-mcp/tests` passe
- [ ] `uv run python -m evals m09` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Spécification MCP 2026-07-28](https://modelcontextprotocol.io/specification)
- [Changelog de la révision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- [Anthropic, Code execution with MCP (2025)](https://www.anthropic.com/research/code-execution-with-mcp)
