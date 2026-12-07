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

### Sans budget API : un modèle local

Tout le cours peut se suivre sans crédits API, avec un modèle open-weights qui tourne sur ta machine. C'est ainsi qu'il a été validé : les seuils du module 02 sont atteints avec un modèle de 8 milliards de paramètres sur un MacBook Air.

1. **Installe Ollama depuis ollama.com/download**, l'application officielle. Évite les gestionnaires de paquets (Homebrew…), souvent en retard : une version trop ancienne refuse les modèles récents avec une erreur de chargement (« mmproj », « wrong number of tensors »).
2. **Monte le contexte à 8 192 tokens et télécharge un modèle.** Par défaut, Ollama sert les modèles avec un contexte de 4 096 tokens, et les prompts du cours le dépassent : au-delà, Ollama coupe le début du prompt sans aucune erreur (le module 06 le mesure). Dans les réglages de l'application, règle *Context length* sur 8K. Le réglage s'applique quand le modèle est rechargé : vérifie avec `ollama ps`, après un premier appel, que la colonne CONTEXT affiche 8192.

   ```bash
   ollama pull ministral-3:8b
   ollama stop ministral-3:8b        # décharge le modèle s'il tournait avec l'ancien contexte
   ollama run ministral-3:8b "Réponds juste : ok"
   ollama ps                         # CONTEXT doit afficher 8192
   ```

   Si le réglage est grisé ou sans effet, fixe le contexte dans une variante du modèle, avec un Modelfile (sans nouveau téléchargement), et utilise `ministral-3-8k` dans `.env` :

   ```bash
   printf 'FROM ministral-3:8b\nPARAMETER num_ctx 8192\n' > /tmp/Modelfile-8k
   ollama create ministral-3-8k -f /tmp/Modelfile-8k
   ```

3. **Renseigne `.env`** :

   ```bash
   OPEN_WEIGHTS_BASE_URL=http://localhost:11434/v1
   OPEN_WEIGHTS_MODEL=ministral-3:8b
   ```

| Mémoire de ta machine | Modèle conseillé | Remarque |
| --- | --- | --- |
| 16 Go ou plus | `ministral-3:8b` | Celui qui a servi à valider le cours |
| 8 Go | `ministral-3:3b` | Plus rapide, moins précis : attends-toi à des scores plus bas |
| Pour comparer | `gemma4:e4b`, `qwen3.5:9b` | Ils écrivent une réflexion avant de répondre ; le client du cours l'ignore |

Repères mesurés pendant la mise au point : environ 1,4 seconde par e-mail à trier, et un premier appel plus lent (chargement du modèle). Lance les évaluations avec `--paralleles 1` : en local, les requêtes passent une par une.

Si tu peux acheter quelques crédits, compare aussi avec un modèle commercial : c'est l'un des exercices du module 01. Par exemple, la mesure finale du module 02 (93 appels) revient à environ 0,70 $ avec Claude Sonnet 5.5 et à quelques centimes avec Claude Haiku 5.5, aux tarifs publiés en décembre 2026. Les abonnements grand public des assistants ne donnent pas de crédits API : ils s'achètent à part, sur la console développeur du fournisseur.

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

## 5. Ton agent de code

Ouvre le dépôt avec ton agent de code habituel (Claude Code, Codex, Cursor…). Il lit `AGENTS.md` à la racine, puis celui du module où tu travailles, qui fixe son rôle :

- **modules 00 à 05, tuteur** : il t'explique, te questionne et relit ton code, mais il n'écrit pas les TODO à ta place ;
- **modules 06 à 11, binôme** : il propose du code, tu décides et tu mesures ;
- **modules 12 à 23, délégataire** : il implémente à partir de ta spécification, tu écris les tests et tu relis.

Essaie dès maintenant : demande-lui d'écrire ta première trace à ta place. Il doit refuser poliment et te proposer de t'aider à la comprendre. S'il l'écrit quand même, vérifie qu'il a bien lu `AGENTS.md`. Le détail est dans le [README du dépôt](../../README.md#travailler-avec-un-agent-de-code).

## Critères de validation

- [ ] `uv run pytest modules/m00-mise-en-place` passe (le test réseau est ignoré si aucune clé n'est configurée)
- [ ] Une trace réelle figure dans `traces/m00.jsonl`
- [ ] Quiz réussi : `uv run python -m evals.quiz m00`

## Lectures de référence

- [Documentation de uv](https://docs.astral.sh/uv/)
- [Documentation de Pydantic](https://docs.pydantic.dev/)
- Conventions sémantiques GenAI d'OpenTelemetry (dépôt `open-telemetry/semantic-conventions-genai`)
