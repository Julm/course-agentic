# M03 · Tool use : donner des mains au modèle

Partie B (Agent from scratch) · 4 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Concevoir des outils qu'un modèle utilise bien du premier coup.

## Notions

- Function calling : schéma, appel, résultat, appels parallèles
- Erreurs d'outil renvoyées au modèle comme information utile
- Interface agent-machine : nommage, descriptions, granularité
- Outils orientés tâche plutôt que miroirs d'API
- Réponses concises, paginées, identifiants lisibles
- Exemples d'appel quand le schéma ne suffit pas
- Recherche d'outils et chargement différé au-delà de 10 outils
- Appel d'outils par code : les résultats intermédiaires restent hors contexte

## Lab

Quatre outils Relais (search_catalog, get_account, get_order, create_task) avec tests unitaires ; un agent réécrit leurs descriptions et on mesure l'effet.

## Livrable

Module tools/ testé.

## Critères de validation

- [ ] `uv run pytest modules/m03-tool-use/tests` passe
- [ ] `uv run python -m evals m03` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Writing effective tools for agents, with agents (2025)](https://www.anthropic.com/research/writing-tools-for-agents)
- [Anthropic, Introducing advanced tool use (2025)](https://www.anthropic.com/research/advanced-tool-use)
- Yang et al., SWE-agent : la notion d'interface agent-machine (2024)
