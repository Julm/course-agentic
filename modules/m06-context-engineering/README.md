# M06 · Context engineering : le contexte, une ressource rare

Partie C (Contexte) · 5 h · agent de code : binôme

**Objectif : traiter le contexte comme une ressource rare, et le piloter.** À la fin du module, Relais sait reprendre un long dossier de litige, de 15 à 60 messages, sans dépasser le budget de contexte qui lui est alloué, et tu as mesuré ce que coûte et rapporte chaque façon de faire.

Jusqu'ici, tout tenait dans le contexte : un e-mail, quelques outils, un historique court. Un vrai dossier de litige ne tient pas : soixante messages, des citations imbriquées, des signatures, des mentions légales, et des faits qui changent en route. Ce qu'on met dans le contexte, et dans quel ordre, devient une décision d'architecture.

**Changement de rôle de ton agent de code.** À partir de ce module, il devient ton **binôme** (voir `AGENTS.md`) : il peut proposer du code pour les TODO, par petites étapes, et te présenter les options. Les choix de conception restent les tiens (ta fiche de dossier, ta stratégie de contexte), et chaque choix se justifie par une mesure.

## 1. Pourquoi le contexte est une ressource rare

Trois raisons, de la plus visible à la plus subtile :

- **Le coût et la latence.** Chaque token envoyé se paie et se traite, à chaque appel. Un agent renvoie tout son historique à chaque tour (module 04) : le coût croît plus vite que le travail.
- **La limite.** Un modèle local tourne avec un contexte configuré, 8 192 tokens dans ce cours (module 00). Au-delà, le prompt est le plus souvent tronqué **sans erreur** : une partie disparaît, et le modèle répond quand même. Mesure toujours les tokens réellement envoyés.
- **L'attention.** Même sans troncature, un modèle exploite moins bien l'information à mesure que le contexte s'allonge, bien avant la limite : Chroma l'a mesuré sur dix-huit modèles (*context rot*, 2025), et l'information placée au milieu d'un long contexte est la plus mal retrouvée (*lost in the middle*, 2023). Chaque token ajouté dilue les autres : c'est un **budget d'attention**.

Les fils de Brenor ajoutent un piège propre aux e-mails : **la valeur la plus répétée n'est pas la plus récente.** Chaque réponse cite les messages précédents. La quantité manquante signalée au départ apparaît dix fois dans le fil ; la quantité recomptée, deux fois ; ce qui reste à livrer, une seule.

## 2. L'anatomie d'un contexte

| Partie | Ce qu'elle contient | Ce qu'on en fait |
| --- | --- | --- |
| Consigne système | Rôle, méthode, règles | Stable d'un appel à l'autre, en tête : elle profite du cache de prompt |
| Définitions d'outils | Noms, descriptions, schémas | Stables aussi ; au-delà d'une dizaine, on les charge à la demande |
| Historique | Les tours précédents | Compacté quand il grossit |
| Résultats d'outils | Ce que les outils ont renvoyé | Effacés quand ils ont servi ; l'agent peut relancer l'outil |
| Documents | Ce qu'on donne à lire (ici, le fil) | Nettoyés, résumés, ou consultés à la demande |
| Question | Ce qu'on attend | À la fin, après les documents |

Deux règles tirées de l'expérience de Manus (2025) : garder un **préfixe stable** (tout ce qui change vient après ce qui ne change pas, sinon le cache ne sert plus), et **garder les erreurs visibles** (un échec effacé du contexte est un échec que le modèle refera).

## 3. Les fils de Brenor

`brenor/fils/` contient huit litiges de livraison, de 15, 30, 45 et 60 messages, construits sur de vraies commandes de l'ERP. Chacun suit le même scénario (un manquant, un recomptage, des dates promises puis repoussées, des cartons abîmés et leur bon de retour, un avoir négocié, un changement d'interlocuteur), et les plus longs ajoutent des rebondissements et du bruit : relances, réponses automatiques, transferts internes, notifications du transporteur, une autre commande évoquée au passage. Jeu dev : F01 à F04 ; jeu test : F05 à F08.

Sur chaque fil, dix questions, celles d'un collègue du SAV qui reprend le dossier : la référence de commande, la quantité signalée au départ, ce qui reste à livrer, la dernière date promise, le bon de retour, le taux et le montant de l'avoir, qui l'a validé, le dernier numéro de suivi, l'interlocuteur actuel.

| Fil | Messages | Brut (tokens estimés) | Nettoyé |
| --- | --- | --- | --- |
| F01, F05 | 15 | 8 400 | 2 100 |
| F02, F06 | 30 | 14 500 à 14 900 | 3 200 à 3 400 |
| F03, F07 | 45 | 21 900 à 23 100 | 4 600 à 4 900 |
| F04, F08 | 60 | 27 000 à 29 000 | 5 700 à 6 600 |

## 4. Quatre façons de faire tenir un dossier

**Brut** (`par_brut`, fourni). Le fil tel quel, en un appel. C'est le point de départ, et la mesure de ce qu'on perd à ne rien faire.

**Nettoyé** (`par_nettoye` ; `nettoyer` est le TODO 1). Réduire avant de résumer : tout ce que du code peut retirer sans rien perdre, on le retire avant de dépenser un appel au modèle. Les citations recopient des messages déjà dans le fil, les mentions légales et les réponses automatiques n'apprennent rien. C'est gratuit, sûr, et ça divise les fils par quatre.

**Notes** (`par_notes` ; `compacter` et ta fiche sont le TODO 2). Le fil est lu par blocs ; après chaque bloc, le modèle réécrit une **fiche de dossier**, et les questions sont posées à la fiche seule. Chaque appel ne voit qu'un bloc et la fiche : la taille de chaque appel est bornée, quelle que soit la longueur du fil. C'est la **compaction**, et la fiche est une **note structurée**, comme le fichier de progression d'un agent de code sur une longue tâche. Le prix : ce que la fiche n'a pas gardé est perdu pour la suite. Compacter, c'est choisir ce qu'on oublie.

**À la demande** (`par_a_la_demande`, fourni). L'agent ne reçoit pas le fil : il reçoit trois outils (un sommaire, la lecture de quelques messages, une recherche) et va chercher ce dont il a besoin. C'est la **récupération juste-à-temps** et la **divulgation progressive** : le modèle ne voit que ce qu'il demande. Pour que son propre historique ne gonfle pas, un adaptateur intercalé entre la boucle et le modèle **efface les anciens résultats d'outils** avant chaque appel (il en garde trois) ; l'agent relance un outil s'il en a encore besoin.

Une cinquième technique, l'**isolation par sous-agents**, pousse la logique des notes plus loin : un sous-agent lit une partie du dossier dans son propre contexte et ne renvoie qu'un résumé à l'agent principal. On la retrouvera au module 14.

## 5. Le budget de Relais et son gestionnaire de contexte

Relais n'a pas tout le contexte pour lui. Avec un modèle local à 8 192 tokens, sa consigne, ses outils et l'e-mail en cours en prennent déjà une bonne part : il reste environ **5 000 tokens** pour reprendre un dossier. C'est `BUDGET`, dans `lab/gestionnaire.py`.

Le **gestionnaire de contexte** (TODO 3) choisit, pour chaque dossier, comment le faire tenir dans ce budget : un seul appel sur le fil nettoyé s'il tient, une autre stratégie sinon. Le rapport vérifie la contrainte avec les tokens réellement comptés par l'API, appel par appel : `dans_budget` doit valoir 1.

## 6. Mesurer

`lab/mesurer.py` fait tourner une stratégie sur un jeu de fils et donne : l'exactitude des réponses (par question et par longueur de fil), la part de dossiers parfaits, et le coût (appels, tokens, latence, plus gros appel, part des appels dans le budget). `lab/comparer.py` met les stratégies côte à côte. Lis surtout deux colonnes : l'exactitude par longueur, qui montre où une stratégie décroche, et les questions 2 et 3, la première valeur et la dernière, qui montrent qui confond les deux.

## Lab

Prérequis : les modules 01 à 05. Ollama garde son contexte de 8 192 tokens (module 00). Ton agent de code est en mode **binôme** (voir `AGENTS.md`).

1. **TODO 1, `nettoyer` et `garder`** (`lab/fil.py`) : le nettoyage d'un message par du code.
2. Vérifie : `uv run pytest modules/m06-context-engineering -k "nettoyer or garder or fil_nettoye"`. Bloqué ? `uv run python -m evals.indice m06 <numéro>`.
3. Mesure le brut et le nettoyé sur le jeu dev, et regarde ce que le nettoyage change :

   ```bash
   uv run python modules/m06-context-engineering/lab/mesurer.py brut --fournisseur open_weights
   uv run python modules/m06-context-engineering/lab/mesurer.py nettoye --fournisseur open_weights
   ```

4. **TODO 2, `compacter`** (`lab/strategies.py`), puis **ta fiche** : copie `prompts/notes_depart.md` en `prompts/notes_v1.md` et fais-en une vraie fiche de dossier. Mesure la fiche de départ, puis la tienne :

   ```bash
   uv run python modules/m06-context-engineering/lab/mesurer.py notes --notes notes_depart --fournisseur open_weights
   uv run python modules/m06-context-engineering/lab/mesurer.py notes --fournisseur open_weights
   uv run python modules/m06-context-engineering/lab/mesurer.py a_la_demande --fournisseur open_weights
   uv run python modules/m06-context-engineering/lab/comparer.py
   ```

5. **TODO 3, `traiter`** (`lab/gestionnaire.py`) : ton gestionnaire, justifié par le tableau de `comparer.py`. Mesure-le sur le jeu dev, puis, une fois, sur le jeu test :

   ```bash
   uv run python modules/m06-context-engineering/lab/mesurer.py gestionnaire --fournisseur open_weights
   uv run python modules/m06-context-engineering/lab/mesurer.py gestionnaire --fournisseur open_weights --jeu test --essais 3
   uv run python -m evals m06
   ```

   Les résultats sont mis en cache ; changer une fiche, un paramètre ou le code d'une stratégie invalide son cache.

Pour aller plus loin : mesure le brut avec un contexte Ollama de 32 768 tokens (réglages de l'application). Plus de troncature : ce qui reste de la dégradation, c'est l'attention.

## Livrable

- `lab/fil.py`, `lab/strategies.py` et `lab/gestionnaire.py` complets, `prompts/notes_v1.md` ;
- `runs/m06/rapport-gestionnaire-test.json` et les rapports des stratégies sur le jeu dev ;
- `notes/m06.md` : le tableau de `comparer.py`, ta stratégie et ses raisons, et les deux réponses fausses les plus instructives, avec ce qui manquait au contexte.

## Critères de validation

- [ ] `uv run pytest modules/m06-context-engineering` passe
- [ ] `uv run python -m evals m06` atteint les seuils sur le jeu test : exactitude et `dans_budget` (voir `evals/config.yaml`)
- [ ] Quiz réussi : `uv run python -m evals.quiz m06`

## Lectures de référence

- [Anthropic, Effective context engineering for AI agents (2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Yichao Ji, Context Engineering for AI Agents: Lessons from Building Manus (2025)](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)
- [Hong, Troynikov et Huber, Context Rot: How Increasing Input Tokens Impacts LLM Performance (Chroma, 2025)](https://www.trychroma.com/research/context-rot)
- [Liu et al., Lost in the Middle: How Language Models Use Long Contexts (2023)](https://arxiv.org/abs/2307.03172)
