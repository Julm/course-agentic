# M19 · Optimiser et entraîner les agents

Partie G (Frontière) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Dépasser le réglage manuel quand les évals le justifient.

## Notions

- Optimisation automatique de prompts : DSPy, GEPA
- Distillation vers un petit modèle
- Fine-tuning supervisé sur trajectoires
- RL à récompenses vérifiables, reinforcement fine-tuning
- Environnements d'entraînement d'agents
- Quand ça vaut le coût : rarement sans évals solides

## Lab

Optimiser le trieur v0 avec DSPy ou GEPA, puis le distiller vers un modèle open-weights. Rapport coût / qualité.

## Livrable

Rapport chiffré d'optimisation.

## Critères de validation

- [ ] `uv run pytest modules/m19-optimiser-et-entrainer/tests` passe
- [ ] `uv run python -m evals m19` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Khattab et al., DSPy (2023)
- Agrawal et al., GEPA (2025)
