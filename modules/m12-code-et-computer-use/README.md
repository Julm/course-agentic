# M12 · Agents qui exécutent du code et utilisent un ordinateur

Partie E (Agents avancés) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Donner un environnement d'exécution à l'agent, sans lui donner les clés.

## Notions

- Le code comme action (CodeAct) vs appels d'outils JSON
- Sandboxes : bubblewrap et Seatbelt, gVisor, VM, services gérés
- Réseau coupé par défaut, écriture limitée au dossier de travail
- Shell et système de fichiers comme outils universels
- Navigation web et computer use
- Agents de code : anatomie d'un harnais

## Lab

Analyse de marges et relances d'impayés en sandbox sans réseau pour Relais ; le nano-agent de code gagne un shell isolé.

## Livrable

Sandbox isolée, réseau coupé par défaut.

## Critères de validation

- [ ] `uv run pytest modules/m12-code-et-computer-use/tests` passe
- [ ] `uv run python -m evals m12` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, Beyond permission prompts: Claude Code sandboxing (2025)](https://www.anthropic.com/research/claude-code-sandboxing)
- Wang et al., Executable Code Actions Elicit Better LLM Agents (CodeAct, 2024)
- Xie et al., OSWorld (2024)
