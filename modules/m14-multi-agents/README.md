# M14 · Systèmes multi-agents

Partie E (Agents avancés) · 6 h · livre Relais v5

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Savoir quand plusieurs agents battent un seul, et les construire.

## Notions

- Orchestrateur et sous-agents parallèles
- Sans orchestrateur : verrous de tâches dans git, agents spécialisés par rôle
- Le vérificateur conditionne tout : un test imparfait donne un résultat faux
- Découper une tâche monolithique grâce à un oracle
- Handoffs, agent-as-tool ; coût en tokens, erreurs composées
- Tâches larges et parallèles : oui ; tâches couplées : non

## Lab

Relais en tri + agents ADV, comptabilité et SAV + vérificateur, comparé à l'agent unique.

## Livrable

Relais v5 : multi-agent, ou décision documentée de rester mono-agent.

## Critères de validation

- [ ] `uv run pytest modules/m14-multi-agents/tests` passe
- [ ] `uv run python -m evals m14` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Anthropic, How we built our multi-agent research system (2025)
- [Anthropic, Building a C compiler with a team of parallel Claudes (2026)](https://www.anthropic.com/research/building-c-compiler)
- Cognition, Don't Build Multi-Agents (2025)
