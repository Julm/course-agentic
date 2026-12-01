# M01 · Le LLM comme composant logiciel

Partie A (Fondations) · 4 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Savoir ce qui se passe à chaque appel et maîtriser coût, latence et variance.

## Notions

- Tokens, fenêtre de contexte, rôles des messages
- Échantillonnage, température, non-déterminisme
- Modèles de raisonnement : budget de réflexion, niveau d'effort
- Classes de modèles : frontière, rapides, open-weights
- Sorties structurées et décodage contraint
- Streaming, limites de débit, multimodal (images, PDF)
- Prompt caching et économie entrée / sortie / cache

## Lab

Client multi-fournisseur (deux API et un modèle open-weights via vLLM ou Ollama) qui mesure tokens, coût et latence. Même requête 20 fois : on observe la variance.

## Livrable

llm.py avec comptage des coûts et cache.

## Critères de validation

- [ ] `uv run pytest modules/m01-le-llm-comme-composant/tests` passe
- [ ] `uv run python -m evals m01` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Documentation API Anthropic et OpenAI : messages, caching, structured outputs
- Andrej Karpathy, Deep Dive into LLMs (2025)
