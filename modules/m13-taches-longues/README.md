# M13 · Raisonnement, planification et tâches longues

Partie E (Agents avancés) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Tenir des tâches de plusieurs heures sur plusieurs fenêtres de contexte.

## Notions

- Objectif clair, outils, boucle de vérification réelle : la recette des modèles récents
- Planificateur, générateur, évaluateur séparés
- Contrats de sprint : ce qui sera livré et comment le vérifier
- Fichiers de passation entre fenêtres, git comme point de sauvegarde
- Évaluateur calibré sur des exemples humains
- Remettre en question chaque composant à chaque nouveau modèle

## Lab

Le nano-agent construit une petite application en au moins trois sessions de contexte, avec planificateur, évaluateur et reprise automatique.

## Livrable

Harnais réutilisable pour tâches longues.

## Critères de validation

- [ ] `uv run pytest modules/m13-taches-longues/tests` passe
- [ ] `uv run python -m evals m13` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Effective harnesses for long-running agents (2025)](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)
- [Anthropic, Harness design for long-running application development (2026)](https://www.anthropic.com/research/harness-design-long-running-apps)
- [Simon Willison, Three LLM inflection points in twelve months (2026)](https://simonwillison.net/2026/Nov/24/llm-inflection-points/)
- METR, Measuring AI Ability to Complete Long Tasks (2025)
