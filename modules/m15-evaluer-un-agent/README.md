# M15 · Évaluer un agent

Partie F (Production) · 6 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Piloter le développement par les évals, du premier jour à la production.

## Notions

- Analyse d'erreurs sur traces : du codage libre à la taxonomie
- Graders : code, LLM-juge calibré, humain
- Évaluer le résultat ou la trajectoire
- pass@k pour la capacité, pass^k pour la fiabilité
- Utilisateur simulé, environnements
- Bruit d'infrastructure : ressources et limites changent le score
- Benchmarks publics et leurs limites ; un écart de moins de 3 points ne prouve rien

## Lab

150 demandes Brenor avec interlocuteur simulé et graders mixtes, exécutées en CI, répétées pour mesurer la variance.

## Livrable

Tableau de bord d'évals et seuils de release.

## Critères de validation

- [ ] `uv run pytest modules/m15-evaluer-un-agent/tests` passe
- [ ] `uv run python -m evals m15` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Demystifying evals for AI agents (2026)](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- [Anthropic, Quantifying infrastructure noise in agentic coding evals (2026)](https://www.anthropic.com/research/infrastructure-noise)
- [Anthropic, Eval awareness in BrowseComp (2026)](https://www.anthropic.com/research/eval-awareness-browsecomp)
- Hamel Husain et Shreya Shankar, travaux sur les évals LLM
