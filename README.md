# Développement agentique, de zéro à l'état de l'art

Cours Lighteed pour développeurs : 24 modules, 119 h, en ligne (12 semaines) ou en bootcamp (2 semaines + avant/après).

Fil rouge : **Relais**, l'agent de la boîte de réception partagée de **Brenor**, ETI fictive de négoce B2B.

## Installation

```bash
uv sync                               # Python 3.12+ et dépendances
cp .env.example .env                  # renseigner au moins un fournisseur de modèle
uv run python -m brenor.erp.seed      # génère l'ERP de Brenor
uv run pytest                         # vérifie l'environnement
```

Commence par le [module 00](modules/m00-mise-en-place/README.md). Un module se valide avec `uv run pytest modules/<dossier-du-module>`.

## Parcours

### Partie A. Fondations

- [M00 Mise en place](modules/m00-mise-en-place/README.md) (2 h)
- [M01 Le LLM comme composant logiciel](modules/m01-le-llm-comme-composant/README.md) (4 h)
- [M02 Instruire un modèle : le prompt comme code](modules/m02-le-prompt-comme-code/README.md) (4 h)

### Partie B. Agent from scratch

- [M03 Tool use : donner des mains au modèle](modules/m03-tool-use/README.md) (4 h)
- [M04 La boucle d'agent](modules/m04-la-boucle-d-agent/README.md) (5 h)
- [M05 Workflows ou agents : les patterns de composition](modules/m05-workflows-ou-agents/README.md) (5 h)

### Partie C. Contexte

- [M06 Context engineering](modules/m06-context-engineering/README.md) (5 h)
- [M07 Du RAG à la recherche agentique](modules/m07-rag-et-recherche-agentique/README.md) (5 h)
- [M08 Mémoire et compétences](modules/m08-memoire-et-skills/README.md) (4 h)

### Partie D. Écosystème

- [M09 MCP : brancher l'agent sur le monde](modules/m09-mcp/README.md) (5 h)
- [M10 Frameworks : choisir en connaissance de cause](modules/m10-frameworks/README.md) (4 h)
- [M11 Interopérabilité et humain dans la boucle](modules/m11-a2a-ui-et-humain/README.md) (3 h)

### Partie E. Agents avancés

- [M12 Agents qui exécutent du code et utilisent un ordinateur](modules/m12-code-et-computer-use/README.md) (5 h)
- [M13 Raisonnement, planification et tâches longues](modules/m13-taches-longues/README.md) (5 h)
- [M14 Systèmes multi-agents](modules/m14-multi-agents/README.md) (6 h)

### Partie F. Production

- [M15 Évaluer un agent](modules/m15-evaluer-un-agent/README.md) (6 h)
- [M16 Observabilité et debugging](modules/m16-observabilite/README.md) (3 h)
- [M17 Sécurité des agents](modules/m17-securite/README.md) (5 h)
- [M18 Mettre en production](modules/m18-production/README.md) (4 h)

### Partie G. Frontière

- [M19 Optimiser et entraîner les agents](modules/m19-optimiser-et-entrainer/README.md) (5 h)
- [M20 Projet final](modules/m20-projet-final/README.md) (15 h)

### Partie H. Pilotage financier

- [M21 Agents et chiffres](modules/m21-agents-et-chiffres/README.md) (5 h)
- [M22 Imputation et engagements](modules/m22-imputation-et-engagements/README.md) (5 h)
- [M23 Pilotage continu](modules/m23-pilotage-continu/README.md) (5 h)

## Comment travailler un lab

Chaque lab contient des trous marqués `TODO`. Pour chacun, tu as le **contrat** (la docstring : ce que la fonction doit faire) et les **tests** (ce qui sera vérifié). Ça doit suffire la plupart du temps.

1. Lis le contrat et les tests du TODO.
2. Écris ta solution, lance les tests du module, recommence.
3. Bloqué ? Ouvre un indice, un seul à la fois :

   ```bash
   uv run python -m evals.indice m01        # les TODO et les indices déjà ouverts
   uv run python -m evals.indice m01 3      # l'indice suivant du TODO 3
   ```

   Trois niveaux par TODO : une **piste** (le concept à mobiliser), la **démarche** (les étapes et les pièges), puis un **squelette** de code à compléter. Le corrigé complet n'est jamais dans le dépôt.

Les indices ouverts sont notés dans `runs/<module>/indices.json`, pour toi et ton formateur ; ils ne comptent pas dans la validation.

## Travailler avec un agent de code

Tu peux, et tu dois, travailler avec un agent de code (Claude Code, Codex, Cursor ou un autre) : c'est ainsi qu'on développe aujourd'hui. Ce qui change au fil du cours, c'est le rôle que tu lui confies. Chaque module le précise dans son fichier `AGENTS.md`, que l'agent lit avant de travailler.

| Parties | Rôle de l'agent | Ton rôle | Pourquoi |
| --- | --- | --- | --- |
| A, B (modules 00 à 05) | **Tuteur** : il explique, questionne, donne des indices, relit ; il n'écrit pas la solution des TODO | Écrire le code des primitives | On ne dirige bien que ce qu'on comprend : appel, outils, boucle d'agent |
| C, D (modules 06 à 11) | **Binôme** : il propose du code, tu choisis, tu testes, tu corriges | Concevoir et décider | Les choix (contexte, recherche, mémoire, protocoles) se mesurent, ils ne se recopient pas |
| E à H (modules 12 à 23) | **Délégataire** : il implémente à partir de ta spécification | Spécifier, écrire les tests et les évals, relire, mesurer | C'est le métier de développeur agentique : diriger, vérifier, répondre du résultat |

Dans tous les cas, **tu réponds du code** : tu dois pouvoir l'expliquer, le défendre et le corriger. La validation le vérifie (quiz, notes de mesure, revue de code en bootcamp, soutenance du projet final).

## Validation

Un module est validé quand ses tests passent, que son seuil d'éval est atteint (s'il en a un) et que son quiz est réussi. Les mesures et décisions de chaque module se notent dans `notes/`. Le certificat demande tous les labs validés et le projet final soutenu.
