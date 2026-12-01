# M04 · La boucle d'agent

Partie B (Agent from scratch) · 5 h · livre Relais v1

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Écrire un agent complet sans framework et comprendre ce que les frameworks cachent.

## Notions

- Modèle + outils + boucle + retour d'environnement
- ReAct : raisonner, agir, observer
- Conditions d'arrêt : fin de tour, itérations, budget
- Retries, erreurs, streaming des étapes
- État explicite, transcript comme source de vérité
- Garder la main sur le flux de contrôle et le contexte

## Lab

Nano-agent de code en 200 lignes (read_file, write_file, bash) qui répare un test cassé. Puis Relais en agent complet sur l'ERP simulé.

## Livrable

Relais v1 : agent fait main + 30 demandes d'éval de bout en bout.

## Critères de validation

- [ ] `uv run pytest modules/m04-la-boucle-d-agent/tests` passe
- [ ] `uv run python -m evals m04` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Yao et al., ReAct (2022)
- Thorsten Ball, How to Build an Agent (2025)
- Dex Horthy, 12-Factor Agents (2025)
