# M08 · Mémoire et compétences

Partie C (Contexte) · 4 h · livre Relais v3

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Faire persister et apprendre un agent d'une session à l'autre, sans qu'il se trompe avec aplomb.

## Notions

- Quatre couches : transcripts (vérité de référence), notes, représentations (wiki), contexte injecté
- Consolidation hors ligne : relire les transcripts, corriger les notes, élaguer
- Écrire une mémoire, c'est parier qu'elle resservira
- Garder le contexte injecté petit : un index, pas un roman
- Pièges : note fausse reprise à chaque session, tout enregistrer, écritures concurrentes, dérive
- Agent Skills : procédures chargées à la demande
- Données personnelles et mémoire (RGPD)

## Lab

Mémoire par compte client (conditions, interlocuteurs) et trois skills : établir un devis, traiter un retour, contrôler une facture fournisseur.

## Livrable

Relais v3.

## Critères de validation

- [ ] `uv run pytest modules/m08-memoire-et-skills/tests` passe
- [ ] `uv run python -m evals m08` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, The components of agent memory (2026)](https://www.anthropic.com/research/components-of-agent-memory)
- [Anthropic, Equipping agents for the real world with Agent Skills (2025)](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)
- Packer et al., MemGPT (2023)
