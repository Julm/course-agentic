# M06 · Context engineering : le contexte, une ressource rare

Partie C (Contexte) · 5 h · agent de code : binôme

**Objectif : traiter le contexte comme une ressource rare, et le piloter.** À la fin du module, Relais sait reprendre un long dossier de litige, de 15 à 60 messages, sans dépasser le budget de contexte qui lui est alloué, et tu as mesuré ce que coûte et rapporte chaque façon de faire.

Jusqu'ici, tout tenait dans le contexte : un e-mail, quelques outils, un historique court. Un vrai dossier de litige ne tient pas : soixante messages, des citations imbriquées, des signatures, des mentions légales, et des faits qui changent en route. Ce qu'on met dans le contexte, et dans quel ordre, devient une décision d'architecture.

**Changement de rôle de ton agent de code.** À partir de ce module, il devient ton **binôme** (voir `AGENTS.md`) : il peut proposer du code pour les TODO, par petites étapes, et te présenter les options. Les choix de conception restent les tiens (ta fiche de dossier, ta stratégie de contexte), et chaque choix se justifie par une mesure.

## 1. Pourquoi le contexte est une ressource rare

Trois raisons, de la plus visible à la plus subtile :

- **Le coût et la latence.** Chaque token envoyé se paie et se traite, à chaque appel. Un agent renvoie tout son historique à chaque tour (module 04) : le coût croît plus vite que le travail.
- **La limite.** Un modèle local tourne avec un contexte configuré : 4 096 tokens par défaut avec Ollama, 8 192 dans ce cours (module 00). Au-delà, le prompt est tronqué **sans erreur** : pendant la mise au point du cours, avec un contexte de 8 192, Ollama ne gardait que les 4 099 derniers tokens d'un prompt trop long, et le modèle répondait quand même, sans le début du dossier. Mesure toujours les tokens réellement comptés.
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

| Fil | Messages | Brut (tokens) | Nettoyé |
| --- | --- | --- | --- |
| F01, F05 | 15 | 14 000 | 3 500 |
| F02, F06 | 30 | 24 100 à 24 800 | 5 400 à 5 600 |
| F03, F07 | 45 | 36 500 à 38 500 | 7 600 à 8 200 |
| F04, F08 | 60 | 45 000 à 48 300 | 9 500 à 11 000 |

Ces tailles sont estimées à 2,1 caractères par token, le ratio mesuré avec ministral-3:8b sur ces fils. Le ratio habituel pour du français (3 à 4 caractères par token) les sous-estimerait de moitié : chiffres, références et accents se découpent en tokens courts. C'est l'objet de l'étape 0 du lab. Avec un contexte de 8 192 tokens, aucun fil brut ne tient, et les fils nettoyés de 45 et 60 messages non plus.

## 4. Quatre façons de faire tenir un dossier

**Brut** (`par_brut`, fourni). Le fil tel quel, en un appel. C'est le point de départ, et la mesure de ce qu'on perd à ne rien faire.

**Nettoyé** (`par_nettoye` ; `nettoyer` est le TODO 1). Réduire avant de résumer : tout ce que du code peut retirer sans rien perdre, on le retire avant de dépenser un appel au modèle. Les citations recopient des messages déjà dans le fil, les mentions légales et les réponses automatiques n'apprennent rien. C'est gratuit, sûr, et ça divise les fils par quatre, mais les plus longs restent trop gros pour le contexte.

**Notes** (`par_notes` ; `compacter` et ta fiche sont le TODO 2). Le fil est lu par blocs ; après chaque bloc, le modèle réécrit une **fiche de dossier**, et les questions sont posées à la fiche seule. Chaque appel ne voit qu'un bloc et la fiche : la taille de chaque appel est bornée, quelle que soit la longueur du fil. C'est la **compaction**, et la fiche est une **note structurée**, comme le fichier de progression d'un agent de code sur une longue tâche. Le prix : ce que la fiche n'a pas gardé est perdu pour la suite. Compacter, c'est choisir ce qu'on oublie.

**À la demande** (`par_a_la_demande`, fourni). L'agent ne reçoit pas le fil : il reçoit trois outils (un sommaire, la lecture de quelques messages, une recherche) et va chercher ce dont il a besoin. C'est la **récupération juste-à-temps** et la **divulgation progressive** : le modèle ne voit que ce qu'il demande. Pour que son propre historique ne gonfle pas, un adaptateur intercalé entre la boucle et le modèle **efface les anciens résultats d'outils** avant chaque appel (il en garde trois) ; l'agent relance un outil s'il en a encore besoin.

Une cinquième technique, l'**isolation par sous-agents**, pousse la logique des notes plus loin : un sous-agent lit une partie du dossier dans son propre contexte et ne renvoie qu'un résumé à l'agent principal. On la retrouvera au module 14.

## 5. Le budget de Relais et son gestionnaire de contexte

Relais n'a pas tout le contexte pour lui. Avec un modèle local à 8 192 tokens, sa consigne, ses outils et l'e-mail en cours en prennent déjà une bonne part : il reste environ **5 000 tokens** pour reprendre un dossier. C'est `BUDGET`, dans `lab/gestionnaire.py`.

Le **gestionnaire de contexte** (TODO 3) choisit, pour chaque dossier, comment le faire tenir dans ce budget : un seul appel sur le fil nettoyé s'il tient, une autre stratégie sinon. Le rapport vérifie la contrainte avec les tokens réellement comptés par l'API, appel par appel : `dans_budget` doit valoir 1.

## 6. Mesurer

`lab/mesurer.py` fait tourner une stratégie sur un jeu de fils et donne : l'exactitude des réponses (par question et par longueur de fil), la part de dossiers parfaits, et le coût (appels, tokens, latence, plus gros appel, part des appels dans le budget). `lab/comparer.py` met les stratégies côte à côte. Lis surtout deux colonnes : l'exactitude par longueur, qui montre où une stratégie décroche, et les questions 2 et 3, la première valeur et la dernière, qui montrent qui confond les deux.

### Ce que la mise au point a montré

Mesures faites avec un seul modèle, ministral-3:8b en local, contexte réglé à 8 192 tokens, un essai par fil (à température 0, les erreurs se répètent d'un essai à l'autre : modules 04 et 05). Jeu dev, quatre fils :

| Stratégie | Exactitude | 15 msg | 30 msg | 45 msg | 60 msg | Appels par fil | Plus gros appel | Temps par fil |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Brut | 0,45 | 0,70 | 0,50 | 0,30 | 0,30 | 1 | 4 099 (tronqué) | 1 min |
| Nettoyé | 0,72 | 0,90 | 0,90 | 0,80 | 0,30 | 1 | 7 503 | 1,5 min |
| Fiche naïve | | | | | 0,40 | 9 | 2 520 | 15 min |
| Fiche structurée | **0,95** | 1,00 | 1,00 | 1,00 | 0,80 | 6 | 2 769 | 8 min |
| À la demande, avec carnet | 0,72 | 0,70 | 0,80 | 0,70 | 0,70 | 8,5 | 5 638 | 4 min |
| Gestionnaire du corrigé | **0,95** | 0,90 | 1,00 | 1,00 | 0,90 | 5,5 | 3 709 | 6 min |

Sur le jeu test, le gestionnaire du corrigé obtient 0,85, avec tous ses appels dans le budget.

**Ta fenêtre n'est peut-être pas celle que tu crois.** Le premier essai du cours tournait, sans le savoir, avec le contexte par défaut d'Ollama : 4 096 tokens. Un prompt de 29 000 tokens était compté 2 051. Ollama coupe le début d'un prompt trop long sans aucune erreur, et n'en garde qu'environ la moitié du contexte. Et le nombre de caractères par token était deux fois plus faible que l'estimation habituelle pour du français : 2,1, à cause des chiffres, des références et des accents. Deux raisons de mesurer avant de raisonner.

**Une troncature efface aussi la consigne.** Le début du prompt, c'est la consigne et l'ouverture du dossier. Tronqué, le brut ne répond plus qu'à ce que la fin du fil contient : la référence de commande, présente dans l'objet de chaque message, toujours ; la quantité signalée au départ, jamais, remplacée sans prévenir par une valeur plus récente. Ce qui manque au contexte, le modèle le traite comme inexistant (« non mentionné dans les échanges »), ou le remplace par ce qu'il a sous la main.

**Réduire par du code rapporte gros, tant que ça tient.** Le nettoyage fait passer l'exactitude de 0,45 à 0,72 sans un appel de plus. Mais le fil de 60 messages, même nettoyé, dépasse le contexte : 0,30.

**Compacter, c'est choisir ce qu'on oublie.** Sur le fil de 60 messages, une fiche naïve (« mets le résumé à jour ») obtient 0,40, une fiche à rubriques 0,80. La fiche naïve a perdu exactement ce qu'elle n'avait aucune raison de garder : la quantité signalée au départ, le bon de retour, l'avoir, l'interlocuteur.

**Une bonne fiche bat même le fil complet.** Sur les fils de 15 et 30 messages, qui tiennent dans le contexte, la fiche structurée obtient 1,00 et le fil nettoyé 0,90. La différence est toujours la même question : ce qui reste à livrer. Lisant le fil, le modèle répond 0 ; lisant la rubrique « quantité manquante actuelle », il trouve. La fiche fait le tri avant la question. Elle coûte six appels au lieu d'un.

**Effacer sans prendre de notes, c'est oublier.** La première version de l'agent à la demande n'a terminé aucun fil (0 sur 4) : les résultats d'outils effacés au fil de l'eau, il relisait ce qu'il venait d'oublier jusqu'au garde-fou. Un outil y était pour beaucoup : la lecture s'arrêtait à cinq messages sans le dire, et l'agent redemandait les autres. Avec un carnet tenu par le code, hors du contexte, rappelé à chaque tour et vérifié avant d'accepter la fin, il passe à 0,72. C'est la note structurée du « fichier de progression » des agents de code : l'état de la tâche vit hors du contexte.

**Ce qui n'a pas été mesuré.** Un seul modèle, petit, et un seul essai par fil : les écarts de moins de 0,10 sont dans le bruit. Huit fils d'un même scénario : un dossier d'un autre type (un litige de facturation, un projet de chantier) demanderait d'autres rubriques. Et un modèle à grande fenêtre, utilisé par une API, ne tronque pas : sa dégradation serait celle de l'attention, à mesurer de la même façon.

## Lab

Prérequis : les modules 01 à 05, et un contexte Ollama de 8 192 tokens (étape 0). Ton agent de code est en mode **binôme** (voir `AGENTS.md`).

0. **Connais ta fenêtre.** Sonde le contexte réel de ton modèle : un mot de passe en tête de prompts de plus en plus longs, et la question à la fin.

   ```bash
   uv run python modules/m06-context-engineering/lab/sonder_contexte.py --fournisseur open_weights
   ```

   Si les tokens comptés plafonnent bien en dessous de la taille du prompt, le début a été coupé sans erreur : règle le contexte à 8 192 tokens (module 00), vérifie avec `ollama ps` (colonne *CONTEXT*) et relance la sonde. Note aussi le nombre de caractères par token qu'elle mesure : `estimer_tokens` (`lab/fil.py`) l'utilise pour décider, et il dépend du modèle. Le reste du module suppose un contexte de 8 192 tokens.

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
   uv run python modules/m06-context-engineering/lab/mesurer.py gestionnaire --fournisseur open_weights --jeu test
   uv run python -m evals m06
   ```

   Avec un modèle local, un appel prend une à deux minutes et une fiche demande six à neuf appels par fil : compte une demi-heure à une heure par stratégie sur un jeu de quatre fils. Un essai par fil suffit pour la mise au point ; ajoute `--essais 3` si ta machine le permet. `--fils F03,F04` mesure seulement certains fils. Les résultats sont mis en cache ; changer une fiche, un paramètre ou le code d'une stratégie invalide son cache.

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
