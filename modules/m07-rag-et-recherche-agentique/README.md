# M07 · Du RAG à la recherche agentique

Partie C (Contexte) · 5 h · livre Relais v2

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Donner à l'agent la bonne information au bon moment.

## Notions

- RAG classique : découpage, embeddings, index
- Recherche hybride BM25 + vecteurs, reranking
- Contextual retrieval
- Recherche agentique : l'agent cherche, lit, raffine (grep, glob, fichiers)
- Évaluer la récupération : recall@k, fidélité aux sources

## Lab

Catalogue de 2 000 références, fiches techniques et CGV en trois versions : vecteurs, hybride + rerank, recherche agentique. Verdict chiffré.

## Livrable

Relais v2 : contexte maîtrisé et recherche choisie sur données.

## Critères de validation

- [ ] `uv run pytest modules/m07-rag-et-recherche-agentique/tests` passe
- [ ] `uv run python -m evals m07` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- Anthropic, Introducing Contextual Retrieval (2024)
- Lewis et al., Retrieval-Augmented Generation (2020)
