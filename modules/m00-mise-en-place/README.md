# M00 · Mise en place

Partie A (Fondations) · 2 h

**Objectif : un environnement reproductible, instrumenté dès la première ligne.** À la fin de ce module, tu as le dépôt installé, l'entreprise fictive Brenor qui tourne sur ta machine, et ta première trace d'appel à un modèle.

## Pourquoi commencer par là

Un agent est un programme non déterministe qui agit sur le monde. Deux réflexes évitent la plupart des mauvaises surprises, et on les installe avant d'écrire le moindre prompt :

1. **Un environnement reproductible.** Mêmes versions, mêmes données, même résultat de tests chez tout le monde. On utilise `uv`, qui installe Python et les dépendances à partir du fichier `uv.lock`.
2. **Tout tracer.** Un appel à un modèle qu'on ne voit pas est un appel qu'on ne peut ni déboguer, ni chiffrer, ni évaluer. On adopte dès maintenant les conventions GenAI d'OpenTelemetry, le standard que lisent les outils d'observabilité (module 16).

## 1. Installer

```bash
# uv : https://docs.astral.sh/uv/
git clone <url-du-depot> && cd course-agentic
uv sync                       # installe Python 3.12+ et les dépendances
cp .env.example .env          # puis renseigne au moins un fournisseur de modèle
```

Le fichier `.env` contient tes clés : il est ignoré par git, ne le versionne jamais. Les noms de modèles changent souvent ; prends-les dans la documentation de chaque fournisseur. N'importe quel serveur compatible avec l'API Chat Completions d'OpenAI fonctionne, y compris un modèle open-weights servi en local avec Ollama ou vLLM.

## 2. Faire tourner Brenor

Brenor est l'ETI fictive qui sert de terrain à tout le cours : un distributeur B2B de fournitures techniques, 240 salariés, trois agences. Lis [brenor/docs/presentation.md](../../brenor/docs/presentation.md) avant de continuer.

```bash
uv run python -m brenor.erp.seed                               # génère l'ERP (SQLite)
uv run python modules/m00-mise-en-place/lab/explorer.py        # fait le tour du propriétaire
```

Ce que tu as maintenant :

| Élément | Contenu | Accès en Python |
| --- | --- | --- |
| ERP | 2 000 articles, 400 clients, 1 600 commandes, factures clients et fournisseurs | `from brenor.erp import connecter` |
| Boîte de réception | 100 e-mails réels au format .eml, dont des PDF en pièce jointe | `from brenor.mailbox import lister, charger` |
| Vérité terrain | La catégorie et le contenu attendu de chaque e-mail | `from brenor.mailbox import annotations` |
| Documentation | CGV, procédures de devis, de retour, de contrôle des factures | `brenor/docs/` |

Trois règles valent pour tout le cours :

- **L'ERP s'ouvre en lecture seule par défaut.** Un agent n'écrit pas dans un système de gestion sans une étape explicite et validée.
- **Le contenu des e-mails est une donnée non fiable.** Il vient de l'extérieur. Certains messages de la boîte sont piégés, et on les traitera au module 17.
- **Les annotations ne vont jamais dans un prompt.** Elles servent à évaluer, pas à aider le modèle.

## 3. Ta première trace

Ouvre `lab/premiere_trace.py`. L'appel au modèle est fourni (le module 01 le détaille) ; ta tâche est de compléter `appeler_avec_trace` pour que chaque appel produise un span conforme aux conventions GenAI :

| Attribut | Valeur |
| --- | --- |
| nom du span | `chat <modèle demandé>` |
| `gen_ai.operation.name` | `chat` |
| `gen_ai.provider.name` | le fournisseur, par exemple `anthropic` |
| `gen_ai.response.model` | le modèle qui a effectivement répondu |
| `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` | les tokens consommés |
| `cours.latence_ms` | la durée de l'appel (attribut propre au cours) |

Les conventions GenAI évoluent encore : vérifie la version en vigueur dans le dépôt `open-telemetry/semantic-conventions-genai`. Le modèle demandé et le modèle qui répond peuvent différer (alias, version datée) : c'est pour ça qu'on trace les deux.

```bash
uv run python modules/m00-mise-en-place/lab/premiere_trace.py
cat traces/m00.jsonl
```

## 4. Comment travailler un lab

Chaque trou à compléter est marqué `TODO`, avec son contrat (ce que la fonction doit faire) et ses tests. Si tu bloques, ouvre un indice à la fois : une piste, puis la démarche, puis un squelette de code.

```bash
uv run python -m evals.indice m00 1
```

Le détail est dans le [README du dépôt](../../README.md#comment-travailler-un-lab).

## Critères de validation

- [ ] `uv run pytest modules/m00-mise-en-place` passe (le test réseau est ignoré si aucune clé n'est configurée)
- [ ] Une trace réelle figure dans `traces/m00.jsonl`
- [ ] Quiz réussi : `uv run python -m evals.quiz m00`

## Lectures de référence

- [Documentation de uv](https://docs.astral.sh/uv/)
- [Documentation de Pydantic](https://docs.pydantic.dev/)
- Conventions sémantiques GenAI d'OpenTelemetry (dépôt `open-telemetry/semantic-conventions-genai`)
