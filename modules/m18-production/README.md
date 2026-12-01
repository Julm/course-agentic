# M18 · Mettre en production

Partie F (Production) · 4 h · livre Relais v6

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Opérer un agent fiable, économe et conforme.

## Notions

- Séparer cerveau, mains et session : journal d'événements durable, harnais sans état, sandbox jetable
- Idempotence, reprise, repli multi-modèle
- Coût et latence : cache, routage de modèles, batch, petits modèles
- Versionner prompts, outils et modèles ; déploiement progressif, rollback
- RGPD ; AI Act : transparence (article 50) depuis août 2026, haut risque reporté à décembre 2027, maîtrise de l'IA (article 4)

## Lab

Déployer Relais (conteneur, file, worker) branché sur une boîte e-mail de test, test de charge, plan de rollback.

## Livrable

Relais v6 en production avec runbook.

## Critères de validation

- [ ] `uv run pytest modules/m18-production/tests` passe
- [ ] `uv run python -m evals m18` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Scaling Managed Agents: Decoupling the brain from the hands (2026)](https://www.anthropic.com/research/managed-agents)
- [Calendrier d'application de l'AI Act](https://artificialintelligenceact.eu/implementation-timeline/)
- Dex Horthy, 12-Factor Agents (2025)
- Recommandations IA de la CNIL
