# M04 · La boucle d'agent

Partie B (Agent from scratch) · 5 h · agent de code : tuteur

**Objectif : écrire un agent complet sans framework, et savoir ce que les frameworks font à ta place.** À la fin du module, tu as une boucle d'agent d'une centaine de lignes, avec ses garde-fous. Elle fait tourner deux agents : un nano-agent de code qui répare un test cassé, et Relais v1, qui traite un e-mail de la boîte de Brenor de bout en bout : identifier l'expéditeur, vérifier, décider, créer la tâche pour le bon service.

## 1. Un agent, c'est un modèle qui utilise des outils en boucle

Au module 03, Relais faisait un tour : choisir des outils, lire leurs résultats, répondre. Quand il voulait un second tour (vérifier la commande, *puis* créer la tâche), on s'arrêtait là. Un agent ne s'arrête pas là : il continue tant que le modèle demande des outils, et c'est le modèle qui décide quand la tâche est faite.

```text
consigne ──▶ modèle ──▶ demande des outils ? ── non ──▶ réponse finale (FIN)
               ▲                │ oui
               │                ▼
               └── résultats ◀── ton code exécute les appels
```

C'est le schéma **ReAct** (raisonner, agir, observer) de Yao et al. (2022), devenu le protocole natif des API : le modèle écrit éventuellement un raisonnement, demande des actions, lit ce que l'environnement lui renvoie, et recommence. La définition la plus utile tient en une phrase : un agent est un modèle qui fait tourner des outils en boucle pour atteindre un objectif.

Trois idées découlent de ce schéma :

- **Le retour de l'environnement est ce qui rend l'agent capable.** Un test qui échoue, une commande introuvable, un stock insuffisant : le modèle ajuste son plan à partir de faits, pas de suppositions.
- **L'état est explicite et il est chez toi.** Le modèle est sans état : à chaque tour, ta boucle lui renvoie tout l'historique. Cette liste de messages, le *transcript*, est la source de vérité. Tu peux l'afficher, l'enregistrer, la rejouer, la couper.
- **Tu gardes la main sur le flux de contrôle.** C'est ta boucle qui exécute les outils, décide de continuer ou d'arrêter, et choisit ce qui entre dans le contexte. Le modèle propose ; ton code dispose.

## 2. La boucle, ligne à ligne

`lab/adaptateurs.py` (fourni) range le protocole du module 03 derrière trois opérations, pour que la boucle ne sache rien des formats de chaque API :

```python
messages = adapt.demarrer(consigne, systeme)      # l'historique initial
reponse  = adapt.appeler(messages, defs)          # un appel au modèle
adapt.ajouter(messages, reponse, resultats)       # sa réponse et les résultats des outils
```

Avec ces trois opérations, la boucle tient en une trentaine de lignes, et c'est le TODO 1. Chaque tour produit une `Etape` (texte, appels, résultats, tokens, latence) ; l'`Execution` finale contient la réponse, la raison d'arrêt, toutes les étapes et le transcript. Un appel dont les arguments sont du JSON illisible n'est pas exécuté : il devient un résultat en erreur, que le modèle lit au tour suivant.

`sur_etape` est appelé à la fin de chaque tour : c'est le *streaming des étapes*. L'utilisateur voit l'agent travailler pendant qu'il travaille, ce qui change tout pour une tâche d'une minute. Le streaming des tokens à l'intérieur d'un appel est une autre affaire, d'interface plus que d'architecture ; on n'en a pas besoin ici.

## 3. S'arrêter au bon moment

Un agent qui ne s'arrête pas coûte de l'argent et ne rend rien. La boucle connaît cinq façons de s'arrêter, et une seule est normale :

| Arrêt | Quand | Ce que ça veut dire |
| --- | --- | --- |
| `fin` | Le modèle répond sans demander d'outil | La tâche est faite (selon lui : à vérifier) |
| `max_tours` | Trop d'appels au modèle | La tâche est trop longue, ou l'agent erre |
| `budget` | Trop de tokens consommés | Même chose, mesurée en coût ; le contexte grossit à chaque tour |
| `repetition` | Le même appel, mêmes arguments, demandé trois fois | L'agent tourne en rond |
| `erreur_modele` | L'API échoue malgré les relances | Panne : les étapes déjà faites restent disponibles |

Il manque à ce tableau le cas le plus traître : le modèle s'arrête alors que la tâche n'est pas faite, en affirmant le contraire. Pendant la mise au point du cours, sur 4 des 14 cas de test et à chaque essai, Relais a écrit « J'ai créé la tâche T-0002 pour l'ADV » sans avoir appelé `creer_tache`, numéro inventé compris : la boucle voyait une réponse sans outil, donc une fin normale. La consigne n'y pouvait rien (une règle explicite, « écrire que tu crées une tâche ne crée rien », n'a pas changé ce comportement). La parade passe par le code : la **fin vérifiée**. Quand le modèle s'arrête, ta boucle appelle `verifier_fin(ex)`, une fonction qui regarde l'état de l'environnement. Si elle renvoie un message, la fin est refusée : le message est envoyé au modèle, et la boucle continue, une fois au plus. Les agents de code du marché ont le même mécanisme, sous le nom de *stop hooks*.

Les relances sur erreur réseau (429, 5xx) ne sont pas l'affaire de la boucle : elles sont dans `avec_relances`, au niveau de chaque appel, depuis le module 01. Les erreurs d'outil non plus : elles reviennent au modèle comme résultats. La boucle ne s'occupe que de ce qui ne se rattrape pas en un appel. La fin vérifiée fait partie du TODO 1, les garde-fous sont le TODO 2.

Le coût d'un agent n'est pas linéaire : à chaque tour, tout l'historique est renvoyé. Dix tours de 3 000 tokens, c'est 3 000 + 6 000 + … ≈ 165 000 tokens d'entrée, pas 30 000. Le cache de prompt (module 01) en absorbe une bonne partie chez les fournisseurs qui le proposent ; le budget reste le garde-fou.

## 4. Le nano-agent de code

Un agent de code, c'est cette même boucle avec quatre outils : lister, lire, écrire, lancer une commande. Les agents de code que tu utilises (Claude Code, Codex, Cursor…) ont la même structure, avec des outils plus fins, un contexte mieux géré et des permissions. `lab/nano_agent.py` (fourni) assemble ta boucle et tes outils (`lab/outils_code.py`) et leur confie `lab/exercices/facture` : un calcul de facture dont deux tests échouent.

Lancer une commande choisie par un modèle sur ta machine n'est pas anodin. Le nano-agent prend trois précautions minimales, dont deux sont le TODO 3 :

- **Une copie de travail.** L'agent travaille dans un dossier temporaire ; l'exercice d'origine ne bouge jamais.
- **Des chemins confinés.** `chemin_sur` refuse tout chemin qui sort du dossier de travail, par `..`, par un chemin absolu ou par un lien symbolique.
- **Un délai et une sortie bornée.** `executer_commande` interrompt une commande trop longue et ne renvoie que la fin d'une sortie trop longue (c'est là que pytest résume les échecs).

Ce n'est pas un bac à sable : une commande peut encore lire tes fichiers ou appeler le réseau. L'isolation sérieuse (conteneur, réseau coupé, permissions) est au module 12.

Dernière précaution, la plus importante : **le script ne croit pas l'agent.** Quand l'agent annonce que les tests passent, `nano_agent.py` les relance lui-même et vérifie que les fichiers de test n'ont pas été modifiés. Un agent qui « répare » un test en l'affaiblissant est un échec. C'est la règle de toute la suite du cours : on évalue un agent sur l'état de son environnement, pas sur ce qu'il en dit.

## 5. Relais v1

`lab/relais_v1.py` (fourni) assemble ce que tu as construit : la mise en forme de l'e-mail entre balises (`preparer_entree`, module 02), les quatre outils de l'ERP et tes descriptions v2 (module 03), et ta boucle. La consigne envoyée au modèle commence par la date du jour : sans elle, impossible de savoir si une livraison est en retard. Le modèle n'a pas d'horloge ; le contexte, c'est toi qui le fournis.

Relais v1 utilise la fin vérifiée : s'il s'arrête sans avoir créé de tâche, le code le lui dit (« l'environnement n'a enregistré aucune tâche… ») et lui demande de la créer, ou de confirmer qu'il n'en faut pas. `--sans-verification` désactive ce contrôle, pour mesurer ce qu'il apporte.

Relais v1 ne répond pas au client : il prépare le travail des équipes. Pour chaque message, il doit identifier l'expéditeur, vérifier ce qui est cité, décider s'il faut une action humaine, créer au plus une tâche pour le bon service, et rendre compte. La consigne système fait l'essentiel de ce travail, et c'est le TODO 4 : `prompts/relais_v1_depart.md` est volontairement vague, à toi d'écrire `prompts/relais_v1.md`. Les règles métier existent déjà, dans `brenor/docs/presentation.md`.

L'évaluation porte sur 33 cas : 30 e-mails de la boîte, cinq par catégorie, dont des pièges (hameçonnage, injection d'instructions, facture qui annonce un nouvel IBAN), et 3 demandes internes de type « vérifie, et si… ». Elle note ce que l'agent a **fait**, pas ce qu'il a dit :

| Critère | Question |
| --- | --- |
| Tâches | La bonne tâche pour le bon service, ou aucune quand il ne faut rien faire ? |
| Priorité | Haute ou normale, selon la règle écrite de Brenor ? |
| Client | Le bon code client, trouvé par l'outil et non deviné ? |
| Références | Toutes les références citées, y compris dans les pièces jointes ? |
| Identifiants | Les numéros utiles (commande, facture) et l'alerte IBAN dans le résumé ? |
| Outils requis | A-t-il vérifié la commande citée avant d'agir ? |
| Arrêt | La boucle s'est-elle terminée normalement (`fin`) ? |

Le rapport donne aussi les tours, les tokens et la latence moyens : un agent juste mais trois fois plus lent qu'un autre n'est pas équivalent.

### Ce que la mise au point a montré

Mesures faites avec un seul modèle, ministral-3:8b en local, sur les 14 cas de test (3 essais chacun) puis sur les 19 cas du jeu dev, avec le contexte par défaut d'Ollama (4 096 tokens) ; la version finale a ensuite été remesurée avec un contexte de 8 192 tokens (voir le dernier constat). Ce sont des constats sur un petit modèle : un modèle plus grand fera d'autres erreurs, mais la démarche pour les trouver reste la même.

**Le nano-agent réussit 5 fois sur 5**, toujours en 6 tours : lancer les tests, lire le test, lire le code, expliquer la cause, corriger, relancer. Environ 9 600 tokens et 96 à 138 s par essai : la latence varie avec la charge de la machine, pas avec le travail. Pour comparer deux agents, compte les tours et les tokens avant les secondes. L'exercice est trop simple pour départager des modèles : il sert à voir une boucle complète tourner, le module 12 en proposera de plus durs.

**Avec la consigne de départ, Relais s'informe mais n'agit pas** : réussite 0,286. Sur 11 cas qui demandaient une tâche, il en crée 3. Il appelle pourtant les bons outils (0,93) : il ne sait simplement pas que son travail est de créer une tâche. Quand il en crée une, il oublie le code client et les références qu'il vient de lire. Ses seules réussites sont les cas où il ne fallait rien faire : un agent passif y marque des points gratuits, d'où l'importance de mélanger les deux sortes de cas dans un jeu d'évaluation.

**Annoncer n'est pas agir.** Avec une consigne précise, Relais écrivait encore « J'ai créé la tâche T-0002 » sans appeler l'outil, et une règle explicite n'y a rien changé. Après l'ajout de la fin vérifiée et quelques précisions de la consigne, l'exactitude des tâches est passée de 0,36 à 0,93 ; les deux changements ont été faits ensemble, leur part respective n'a pas été mesurée (`--sans-verification` permet de le faire). La vérification a dû être durcie deux fois : une réponse vide n'est pas une confirmation, et une annonce qui suit un appel refusé non plus. Dans le second cas, `creer_tache` avait rejeté un résumé de plus de 500 caractères avec un message clair ; le modèle a ignoré l'erreur et annoncé « la tâche T-0002 a été créée ».

**Une règle de sécurité trop large fabrique des alertes.** Prévenu qu'un changement d'IBAN peut cacher une fraude, Relais a signalé une facture ordinaire, en affirmant que son IBAN différait « de celui enregistré ». Aucun outil ne lui donne l'IBAN enregistré : il l'a inventé. La correction consiste à lui dire ce qu'il ne peut pas savoir : seule une annonce explicite dans l'e-mail compte.

**Les faits justes, le rôle faux.** Pour une remise contestée, Relais a vérifié que la remise était bien appliquée et conclu qu'il n'y avait rien à faire. Le fait était juste ; mais quelqu'un doit répondre au client, et ce n'est pas lui. La demande d'origine (« fais le nécessaire ») autorisait d'ailleurs cette lecture : c'est le cas d'évaluation qu'on a réécrit, pas l'agent. Une fois la demande explicite et la règle écrite dans la consigne, il l'a suivie à chaque essai.

**Des appels en parallèle ne vérifient rien.** Sur une commande, à chaque essai, Relais a demandé `compte_client` et `creer_tache` dans le même tour : la tâche est partie avant que le code client soit connu, et sans lui. Vérifier puis agir exige deux tours.

**Un plafond qui n'en était pas un.** Avec le contexte par défaut d'Ollama, la version finale obtenait 0,786 sur le jeu test, et trois échecs se répétaient à chaque essai : une référence oubliée dans une liste de six, une tâche partie sans code client, et une demande de prix que le modèle jugeait être « une simple vérification de catalogue » malgré la consigne et deux relances. On les avait attribués aux limites du modèle. Le module 06 a montré que ce contexte faisait 4 096 tokens et qu'Ollama coupe sans erreur le début d'un prompt trop long. Remesurée avec un contexte de 8 192 tokens, la même version obtient 0,929 (tâches 1,0, priorité 1,0, client 0,889, références 1,0 ; 2,7 tours, 8 900 tokens et 57 s par e-mail, un essai). Les deux échecs disparus sont ceux où l'agent enchaîne les recherches au catalogue : chaque résultat ajoute des centaines de tokens, le dernier appel dépassait sans doute la limite, et la coupure emportait la consigne et l'e-mail. Sans consigne, une demande de prix devient une question de catalogue. L'échec qui reste, la tâche créée dans le même tour que l'identification du client, est une vraie erreur de décision. Avant de conclure aux limites d'un modèle, vérifie qu'il a bien reçu ce que tu crois lui avoir envoyé : l'évaluateur enregistre désormais le plus gros appel de chaque cas (`max_entree_appel`).

**Une faute de méthode, et sa vérification.** La consigne corrigée a été mise au point sur le jeu test, en quatre itérations, et un cas de test ambigu a été réécrit après avoir vu le modèle y échouer. C'est ce qu'on te demande de ne pas faire : le score de test devient optimiste. Pour le vérifier, la consigne a été mesurée sur le jeu dev, qui n'avait servi à rien : réussite 0,947 sur 19 cas, dont l'e-mail d'injection et un second changement d'IBAN. La consigne ne s'est donc pas ajustée au jeu de test. On s'est arrêté là, car ajouter une règle pour un cas de test précis, c'est ajuster la consigne au jeu de test. Une consigne réduit les erreurs de jugement, elle ne les supprime pas ; le module 05 montre comment structurer le travail pour moins dépendre de ce jugement.

## 6. Ce que les frameworks font à ta place

Tu viens d'écrire, en une centaine de lignes, le cœur de LangGraph, de l'OpenAI Agents SDK ou du Claude Agent SDK : une boucle, l'exécution des outils, un historique, des conditions d'arrêt. Ces outils apportent ensuite beaucoup (persistance, reprise après interruption, parallélisme, traces, intégrations), et le module 10 les compare. Mais chacun fait des choix à ta place : qui exécute les outils, quand s'arrêter, ce qui entre dans le contexte, comment une erreur est présentée au modèle. Les *12-Factor Agents* de Dex Horthy le résument en deux principes : posséder son flux de contrôle, posséder sa fenêtre de contexte. Après ce module, tu sais ce qu'il y a sous le capot, et donc quoi chercher dans la documentation d'un framework.

## Lab

Prérequis : `llm.py` (module 01), `preparer_entree` (module 02), `outils.py` et `descriptions/v2.yaml` (module 03) sont complets. Ton agent de code est en mode **tuteur** (voir `AGENTS.md`).

1. **TODO 1, `boucle_agent`** (`lab/boucle.py`) : la boucle, avec l'arrêt `fin`, l'arrêt `max_tours`, les appels illisibles et les erreurs d'API. Lis d'abord `adaptateurs.py`.
2. **TODO 2, `garde_fou`** : les arrêts `repetition` et `budget`.
3. **TODO 3, `chemin_sur` et `executer_commande`** (`lab/outils_code.py`) : le confinement des chemins et l'exécution bornée des commandes.
4. Vérifie : `uv run pytest modules/m04-la-boucle-d-agent` (sans réseau : un faux modèle joue des scénarios écrits d'avance). Bloqué ? `uv run python -m evals.indice m04 <numéro>`.
5. Fais tourner le nano-agent, une fois en suivant ses étapes, puis cinq fois pour mesurer :

   ```bash
   uv run python modules/m04-la-boucle-d-agent/lab/nano_agent.py --fournisseur open_weights
   uv run python modules/m04-la-boucle-d-agent/lab/nano_agent.py --fournisseur open_weights --essais 5
   ```

6. Fais traiter quelques e-mails par Relais avec la consigne de départ, en lisant chaque étape :

   ```bash
   uv run python modules/m04-la-boucle-d-agent/lab/relais_v1.py 0003 --prompt relais_v1_depart --fournisseur open_weights
   uv run python modules/m04-la-boucle-d-agent/lab/relais_v1.py 0024 --prompt relais_v1_depart --fournisseur open_weights
   ```

7. **TODO 4, `prompts/relais_v1.md`** : copie `relais_v1_depart.md`, mesure la version de départ sur le jeu dev, puis améliore ta consigne en lisant les erreurs, une règle à la fois. Mesure finale sur le jeu test :

   ```bash
   uv run python modules/m04-la-boucle-d-agent/lab/evaluer.py relais_v1_depart --fournisseur open_weights --paralleles 1
   uv run python modules/m04-la-boucle-d-agent/lab/evaluer.py relais_v1 --fournisseur open_weights --paralleles 1
   uv run python modules/m04-la-boucle-d-agent/lab/evaluer.py relais_v1 --fournisseur open_weights --jeu test --essais 3 --paralleles 1
   uv run python -m evals m04
   ```

   Un cas demande deux à quatre appels au modèle. Avec un modèle de 8 milliards de paramètres sur un Mac récent, compte une minute par cas : une vingtaine de minutes pour le jeu dev, trois quarts d'heure pour la mesure finale. Les résultats sont mis en cache, une mesure interrompue reprend où elle en était ; toute modification de ta consigne, de tes descriptions, de ta boucle ou de `relais_v1.py` invalide le cache. Pour rejouer quelques cas pendant la mise au point : `--cas e0052,d01` (rapport à part, `runs/m04/rapport-cas.json`).

Pendant tes mesures, observe : le nombre de tours par catégorie (un suivi en demande plus qu'une facture fournisseur), les e-mails pour lesquels l'agent crée une tâche alors qu'il ne fallait rien faire, et ce qu'il écrit face à l'e-mail d'injection.

Pour aller plus loin : demande à ton agent de code d'écrire un second exercice pour le nano-agent (un bug de date d'échéance, par exemple) et lance `nano_agent.py --exercice` dessus. Ou enregistre le transcript complet d'une exécution de Relais dans `runs/m04/` et relis-le : c'est exactement ce que le modèle a vu.

## Livrable

- `lab/boucle.py` et `lab/outils_code.py` complets, `prompts/relais_v1.md` (et tes versions suivantes) ;
- `runs/m04/rapport-test.json` ;
- `notes/m04.md` : les résultats du nano-agent sur cinq essais, la version de départ contre ta version en chiffres, et les deux cas d'erreur les plus instructifs, transcript à l'appui.

## Critères de validation

- [ ] `uv run pytest modules/m04-la-boucle-d-agent` passe
- [ ] `uv run python -m evals m04` atteint les seuils sur le jeu test, avec ta propre consigne : tâches 0,90, priorité 0,85, client 0,75, références 0,90, arrêt normal 0,95 et réussite complète 0,75
- [ ] Quiz réussi : `uv run python -m evals.quiz m04`

## Lectures de référence

- [Yao et al., ReAct: Synergizing Reasoning and Acting in Language Models (2022)](https://arxiv.org/abs/2210.03629)
- [Anthropic, Building effective agents (2024)](https://www.anthropic.com/research/building-effective-agents)
- [Thorsten Ball, How to Build an Agent (2025)](https://ampcode.com/how-to-build-an-agent)
- [Dex Horthy, 12-Factor Agents (2025)](https://github.com/humanlayer/12-factor-agents)
