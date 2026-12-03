# M03 · Tool use : donner des mains au modèle

Partie B (Agent from scratch) · 4 h · agent de code : tuteur

**Objectif : concevoir des outils qu'un modèle utilise bien du premier coup.** À la fin du module, Relais dispose de quatre outils sur l'ERP de Brenor (catalogue, comptes clients, commandes, tâches) et sait faire un tour d'outils complet : choisir, appeler, lire les résultats, répondre. Tu as mesuré ce que vaut une bonne description d'outil.

Jusqu'ici, le modèle ne savait que ce qu'on lui mettait dans le prompt. Avec des outils, il va chercher l'information lui-même : c'est le premier pas vers un agent.

## 1. Le protocole : le modèle demande, ton code exécute

Le modèle n'exécute rien. Il **demande** un appel d'outil ; ton code l'exécute et lui renvoie le résultat.

```text
1. requête   : question + définitions des outils (nom, description, schéma JSON des arguments)
2. réponse   : « appelle commande avec {"numero": "CMD-26-00532"} »      ← un ou plusieurs appels
3. ton code  : valide les arguments, exécute l'outil, obtient un résultat
4. requête   : tout l'historique + l'appel du modèle + le résultat, relié à l'appel par son identifiant
5. réponse   : « La commande CMD-26-00532 a été expédiée le 24 novembre. »
```

Trois conséquences :

- **Les définitions sont envoyées à chaque appel.** Elles coûtent des tokens et doivent rester stables pour profiter du cache (module 01).
- **Un appel peut en contenir plusieurs.** « Statut des commandes A et B ? » donne deux appels dans la même réponse. On les exécute tous, et chaque résultat est rattaché à son appel par un identifiant.
- **C'est ton code qui a le dernier mot.** Les arguments viennent d'un modèle : ils peuvent être faux, incomplets ou malveillants. On les valide comme une entrée utilisateur.

Les deux grandes familles d'API font la même chose avec des formats différents :

| Étape | API Messages (Anthropic) | API Chat Completions (OpenAI, Ollama, vLLM…) |
| --- | --- | --- |
| Définir un outil | `tools: [{name, description, input_schema}]` | `tools: [{type: "function", function: {name, description, parameters}}]` |
| Appel demandé | bloc `{"type": "tool_use", id, name, input}` | `message.tool_calls: [{id, function: {name, arguments}}]`, arguments en chaîne JSON |
| Renvoyer un résultat | message `user` avec `{"type": "tool_result", tool_use_id, content, is_error}` | un message `{"role": "tool", tool_call_id, content}` par résultat |

## 2. L'interface agent-machine

Un outil a deux utilisateurs : le code qui l'appelle et le modèle qui décide de l'appeler. Pour le modèle, la description **est** la documentation, et il n'en a pas d'autre. Les principes qui comptent :

- **Des outils orientés tâche, pas des miroirs d'API.** `commande(numero)` qui renvoie statut, lignes et facture vaut mieux que trois outils `get_order`, `get_order_lines`, `get_invoice` à enchaîner.
- **Des noms et des descriptions sans ambiguïté.** Dis à quoi sert l'outil, **quand** l'utiliser, et ce qu'il ne fait pas. Décris chaque paramètre avec son format (« CMD-26-00123 ou BC-12345 »).
- **Des réponses concises et lisibles.** Des identifiants parlants (`ELE-11637`, pas `article_id: 4512`), les seuls champs utiles, une pagination quand il y a beaucoup de résultats, avec le total.
- **Des erreurs qui aident.** « Aucune commande CMD-26-532 ; un numéro Brenor a le format CMD-26-00123 » permet au modèle de se corriger. « Error 404 » ne lui apprend rien.
- **Jamais d'exception qui remonte.** Un outil en panne devient un résultat en erreur que le modèle lit ; l'agent continue.
- **Ce qui se calcule, l'outil le calcule.** Un modèle calcule mal de tête : un prix net, un total, une date d'échéance se calculent dans l'outil, qui renvoie le résultat. `rechercher_catalogue` accepte un `code_client` et renvoie le prix net remise appliquée : le modèle n'a plus de remise à appliquer.
- **Lecture d'un côté, action de l'autre.** Les outils de lecture n'ont pas d'effet de bord. `creer_tache` agit : chez Brenor, il ne modifie pas l'ERP, il crée une demande pour une équipe humaine.

Quand les outils se multiplient, trois techniques vont plus loin : des **exemples d'appel** dans la définition (quand le schéma ne suffit pas à montrer le bon usage), la **recherche d'outils** (le modèle ne charge que les définitions dont il a besoin, utile au-delà d'une dizaine d'outils), et l'**appel d'outils par code** (le modèle écrit un petit programme qui enchaîne les appels, et seuls les résultats utiles reviennent dans le contexte). On les retrouvera aux modules 09 et 12.

## 3. Une description est un prompt

`descriptions/v1.yaml` contient des descriptions naïves (« Recherche. », « Client. »). Tu vas écrire `descriptions/v2.yaml` et mesurer la différence. Comme au module 02 : un fichier par version, un changement à la fois, des mesures sur le jeu dev, la mesure finale sur le jeu test.

Le jeu d'évaluation contient 41 demandes de l'équipe de Brenor, de treize types. Les unes sont simples : prix ou stock d'une référence, suivi d'une commande, encours d'un client, deux commandes à la fois, et des demandes qui n'appellent **aucun** outil. Les autres ne se réussissent qu'avec de bonnes descriptions : un prix net pour un client (deux outils et sa remise), un stock toutes agences, une recherche en langage courant (« des casques de chantier bleus »), le bon service et la bonne priorité pour une tâche, et des demandes où il ne faut **pas** créer de tâche. Pour chacune, trois questions :

| Critère | Question |
| --- | --- |
| Outils | A-t-il appelé les outils nécessaires, et aucun outil hors de propos ? |
| Arguments | Avec les bons arguments (numéro exact, bonne agence, bon service) ? |
| Réponse | Sa réponse finale contient-elle le bon prix, le bon stock, le bon statut ? |

La consigne système (`lab/systeme.md`) et le code restent fixes : seules les descriptions changent d'une version à l'autre.

Ce que la mise au point du cours a montré, avec un modèle local de 8 milliards de paramètres :

- **Des noms clairs portent l'essentiel.** Les descriptions naïves obtenaient déjà 0,875 sur le jeu de test. `rechercher_catalogue`, `requete`, `agence` se comprennent seuls : le nom fait partie de l'interface au même titre que la description.
- **La conception de l'outil compte plus que sa description.** Une remise calculée de tête était fausse ; une fois le prix net calculé par l'outil, même les descriptions naïves ont réussi (0,938).
- **Les frontières métier doivent être écrites.** « Il manque des articles sur ma commande » : ADV ou SAV ? Seule la description pouvait trancher.
- **Le serveur peut refuser un appel mal formé.** Un appel d'outil au JSON invalide a été rejeté par le serveur local avec une erreur 500. Ça arrive aussi en production : on le compte comme un échec, sans faire tomber le programme.
- **Un tour ne suffit pas toujours.** « Le client conteste sa facture, fais le nécessaire » : le modèle a consulté la commande et le client, puis voulait créer la tâche, mais le tour était fini. Vérifier puis agir demande d'enchaîner les tours : c'est la boucle d'agent du module 04.

Attends-toi donc à un écart modeste entre v1 et v2 avec un bon modèle, plus marqué avec un modèle plus petit. Pour valider le module, le rapport doit porter sur ta propre version : `evals` refuse la version de départ.

## Lab

Prérequis : ton `llm.py` du module 01 est complet. Ton agent de code est en mode **tuteur** (voir `AGENTS.md`).

1. **TODO 1, `OutilsBrenor.rechercher_catalogue`** (`lab/outils.py`) : la recherche dans le catalogue, insensible à la casse et aux accents, avec stock, total et messages utiles. Lis d'abord `compte_client` et `commande`, fournis.
2. **TODO 2, `OutilsBrenor.executer`** : valider les arguments, exécuter l'outil, transformer toute erreur en résultat lisible, sans jamais lever d'exception.
3. **TODO 3, `descriptions/v2.yaml`** : les descriptions de tes quatre outils et de chacun de leurs paramètres.
4. **TODO 4, `tour_outils.un_tour_openai`** et `format_openai` : le protocole pour l'API Chat Completions. `un_tour_anthropic` est fourni comme référence. C'est la version qui tourne avec Ollama.
5. Vérifie : `uv run pytest modules/m03-tool-use` (sans réseau). Bloqué ? `uv run python -m evals.indice m03 <numéro>`.
6. Mesure v1 puis v2 sur le jeu dev, itère sur v2 en lisant les erreurs, puis la mesure finale :

   ```bash
   uv run python modules/m03-tool-use/lab/evaluer.py v1 --fournisseur open_weights --paralleles 1
   uv run python modules/m03-tool-use/lab/evaluer.py v2 --fournisseur open_weights --paralleles 1
   uv run python modules/m03-tool-use/lab/evaluer.py v2 --fournisseur open_weights --jeu test --essais 3 --paralleles 1
   uv run python -m evals m03
   ```

Pour aller plus loin : demande à ton agent de code de proposer une v3 de tes descriptions à partir des erreurs du jeu dev, et mesure-la. C'est une pratique courante : faire améliorer des descriptions d'outils par un modèle, puis vérifier par la mesure qu'elles sont meilleures.

## Livrable

- `lab/outils.py` et `lab/tour_outils.py` complets, `descriptions/v2.yaml` (et tes versions suivantes) ;
- `runs/m03/rapport-test.json` ;
- `notes/m03.md` : v1 contre v2 en chiffres, les trois erreurs les plus instructives et ce qu'elles t'ont fait changer.

## Critères de validation

- [ ] `uv run pytest modules/m03-tool-use` passe
- [ ] `uv run python -m evals m03` atteint les seuils sur le jeu test avec ta version des descriptions : 0,93 sur les trois critères, soit une erreur au plus sur 16 questions
- [ ] Quiz réussi : `uv run python -m evals.quiz m03`

## Lectures de référence

- [Anthropic, Writing effective tools for agents, with agents (2025)](https://www.anthropic.com/research/writing-tools-for-agents)
- [Anthropic, Introducing advanced tool use (2025)](https://www.anthropic.com/research/advanced-tool-use)
- Yang et al., *SWE-agent* : la notion d'interface agent-machine (2024)
- Documentations du tool use d'Anthropic et du function calling d'OpenAI
