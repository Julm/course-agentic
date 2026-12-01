# Développement agentique, de zéro à l'état de l'art

Cours Lighteed pour développeurs : 21 modules, 104 h, en ligne (12 semaines) ou en bootcamp (2 semaines + avant/après).

Fil rouge : **Relais**, l'agent de la boîte de réception partagée de **Brenor**, ETI fictive de négoce B2B.

## Installation

```bash
uv sync
cp .env.example .env   # renseigner les clés API
uv run python -m brenor.erp.seed
uv run pytest
```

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

## Validation

Un module est validé quand ses tests passent, que son seuil d'éval est atteint et que son quiz est réussi. Le certificat demande tous les labs validés et le projet final soutenu.
