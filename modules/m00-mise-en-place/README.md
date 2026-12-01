# M00 · Mise en place

Partie A (Fondations) · 2 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Un environnement reproductible, instrumenté dès la première ligne.

## Notions

- uv, Python 3.12+, async/await, httpx
- Pydantic v2 et JSON Schema
- Secrets et clés de deux fournisseurs de modèles
- Tracing local branché dès le départ (OpenTelemetry, Langfuse)

## Lab

Cloner le dépôt, lancer l'ERP simulé de Brenor, voir passer sa première trace.

## Livrable

Environnement opérationnel, tests verts.

## Critères de validation

- [ ] `uv run pytest modules/m00-mise-en-place/tests` passe
- [ ] `uv run python -m evals m00` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Documentation uv et Pydantic
