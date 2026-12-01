# M21 · Agents et chiffres

Partie H (Pilotage financier, optionnelle) · 5 h · livre Boussole v0

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Faire travailler un agent sur des données financières sans qu'il invente un chiffre.

## Notions

- Règle d'or : le modèle ne calcule pas, il interroge, exécute du code et explique
- Modèle de données d'une entreprise à projets : affaires, budgets, temps, achats, engagements, factures, encaissements
- Text-to-SQL et ses pièges : jointures, périodes, doubles comptes
- Traçabilité : chaque chiffre renvoie à ses lignes sources
- Tests sur les chiffres : jeux de référence, invariants comptables
- Données sensibles : coûts horaires par profil, droits par rôle

## Lab

Sur Orvane Ingénierie, un agent répond à « quelle est la marge réelle de l'affaire 2026-041 ? » par requêtes SQL et code en sandbox, en citant ses lignes. Tests d'invariants en CI.

## Livrable

Boussole v0 : questions chiffrées et sourcées.

## Critères de validation

- [ ] `uv run pytest modules/m21-agents-et-chiffres/tests` passe
- [ ] `uv run python -m evals m21` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Introducing advanced tool use (2025)](https://www.anthropic.com/research/advanced-tool-use)
- [Anthropic, Code execution with MCP (2025)](https://www.anthropic.com/research/code-execution-with-mcp)
