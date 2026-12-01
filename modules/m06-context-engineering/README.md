# M06 · Context engineering

Partie C (Contexte) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Traiter le contexte comme une ressource rare et le piloter.

## Notions

- Budget d'attention et dégradation sur contexte long
- Anatomie du contexte : système, outils, historique, résultats
- Préchargement ou récupération juste-à-temps
- Divulgation progressive
- Compaction, effacement des résultats d'outils
- Notes structurées (todo, fichier de progression)
- Isolation par sous-agents
- Préfixe stable et taux de hit du cache ; garder les erreurs visibles

## Lab

Un litige de livraison sur un fil de 60 e-mails : mesurer la dégradation, ajouter compaction et notes, comparer.

## Livrable

Gestionnaire de contexte de Relais.

## Critères de validation

- [ ] `uv run pytest modules/m06-context-engineering/tests` passe
- [ ] `uv run python -m evals m06` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Effective context engineering for AI agents (2025)](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- Manus, Context Engineering for AI Agents: Lessons from Building Manus (2025)
- Chroma, Context Rot (2025)
