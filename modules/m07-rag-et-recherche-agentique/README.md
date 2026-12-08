# M07 · Du RAG à la recherche agentique

Partie C (Contexte) · 5 h · agent de code : binôme · livre Relais v2

**Objectif : donner à l'agent la bonne information au bon moment, et choisir comment sur des chiffres.** À la fin du module, Relais consulte la documentation de Brenor avant de décider, cite la règle qu'il applique, et tu as mesuré quatre façons de chercher (lexicale, par vecteurs, hybride avec ou sans reclassement) et une recherche agentique, sur les mêmes questions.

Au module 06, le dossier à lire était donné : il fallait le faire tenir. Ici, il faut d'abord le trouver. Un collègue demande quel disjoncteur conseiller pour un compresseur qui fait sauter le tableau, si un bout de câble coupé à la demande se reprend, ou ce que veut dire le 60 d'un circulateur 25-60. La réponse est quelque part dans la documentation de Brenor : 32 documents, 65 000 caractères, plus de 20 000 tokens. Elle ne tient pas dans un contexte de 8 192 tokens, et même si elle tenait, on a vu au module 06 ce que coûte un contexte rempli de ce qui ne sert pas.

**Ton agent de code reste ton binôme** (voir `AGENTS.md`) : il peut écrire avec toi le BM25, le découpage et la fusion. Le choix de la recherche de Relais est le tien, et il se justifie par le tableau de `comparer.py`.

## 1. Le RAG classique, en trois étapes

**Découper.** On ne cherche pas dans des documents entiers mais dans des **passages** : assez courts pour qu'un passage trouvé soit un passage utile, assez longs pour qu'il se comprenne seul. Ici, une section de document par passage, coupée entre deux lignes si elle dépasse 1 200 caractères (environ 500 tokens) : 154 passages. Chaque passage garde sa **source**, `doc#section` : c'est elle qu'on cite, et c'est sur elle qu'on mesure.

**Indexer.** Deux familles d'index, qui ne se trompent pas sur les mêmes questions :

| | Lexical (BM25) | Vecteurs (embeddings) |
| --- | --- | --- |
| Ce qu'il compare | Les mots de la question et ceux du passage | Le sens, dans un espace où des textes voisins sont proches |
| Il trouve | Un code exact, une norme, un terme rare : `ELE-12546`, `FFP3`, `20x27` | Une paraphrase : « placo » près de « plaque de plâtre », « ça saute » près de « déclenche » |
| Il rate | Les synonymes : aucun mot en commun, aucun score | Un code qu'il n'a jamais vu, un chiffre précis |
| Ce qu'il coûte | Rien : un calcul en Python | Un modèle d'embeddings, un appel par lot de textes (mis en cache) |

BM25 donne à chaque passage la somme, sur les mots de la question, d'un poids qui grandit avec la rareté du mot dans le corpus (idf) et avec sa fréquence dans le passage, mais de moins en moins (k1), et qui baisse pour un passage plus long que la moyenne (b). C'est le TODO 1. Les embeddings viennent d'un modèle dédié, ici `bge-m3`, servi par Ollama comme ton modèle de langage ; la similarité est un cosinus. Pour 154 passages, un calcul en Python suffit : une base vectorielle ne se justifie qu'à des centaines de milliers.

**Générer.** Les meilleurs passages sont donnés au modèle avec la question, sous des numéros courts (S1, S2…) ; il répond et cite les numéros qu'il a utilisés. C'est le code, pas le modèle, qui traduit les numéros en sources : un numéro inventé est ignoré, et la source citée se vérifie.

## 2. Mieux chercher : hybride, reclassement, contexte

**L'hybride.** Puisque les deux index ne se trompent pas sur les mêmes questions, on les combine. Pas en additionnant les scores, qui n'ont pas la même échelle (un BM25 vaut 12, un cosinus 0,6), mais par les rangs : la **Reciprocal Rank Fusion** donne à chaque passage la somme de 1 / (60 + sa position) dans chaque classement. Un passage bien classé des deux côtés passe devant un passage premier d'un côté et absent de l'autre. C'est le TODO 3.

**Le reclassement.** Les index sont rapides mais grossiers. Un modèle peut relire les quinze meilleurs candidats avec la question et les remettre dans l'ordre : c'est le *reranking*. Ici, c'est ton modèle de langage qui reclasse, en un appel par question ; en production, on utilise un modèle de reclassement dédié, plus petit et plus rapide.

**La récupération contextuelle.** Un passage « Choisir le calibre » ne dit pas de quel produit il parle. Anthropic a montré (2024) qu'ajouter à chaque passage, avant de l'indexer, quelques mots qui le situent dans son document réduit nettement les échecs de récupération. Leur version fait écrire ce contexte par un modèle ; la nôtre, la plus simple, ajoute le titre du document et de la section : `Fiche technique : Disjoncteurs modulaires courbes C et D > Choisir le calibre`. Le passage montré au modèle reste le même : seul le texte indexé change. C'est la fin du TODO 2, et `--sans-contexte` en mesure l'effet.

## 3. La recherche agentique

Les agents de code ne construisent pas d'index : ils listent les fichiers, cherchent un mot avec grep, lisent un fichier, et recommencent s'ils n'ont pas trouvé. `lab/agentique.py` donne la même chose à un agent sur la documentation de Brenor : `lister_documents` (un `ls`), `chercher_texte` (un `grep`, sans majuscules ni accents), `lire_section` (un `cat`). C'est ta boucle du module 04, avec une fin vérifiée : l'agent termine par un objet JSON qui cite les sections qu'il a lues.

Ce que l'agent apporte : il reformule quand un mot ne donne rien, il lit une section entière plutôt qu'un extrait, il croise deux documents. Ce qu'il coûte : plusieurs appels par question au lieu d'un, et un petit modèle peut s'égarer, chercher le mot de la question au lieu de celui de la documentation, ou s'arrêter trop tôt. La recherche agentique n'est pas « mieux que le RAG » : c'est un autre compromis, à mesurer comme les autres.

## 4. Mesurer la récupération et la réponse

On mesure deux choses, séparément, parce qu'elles ne se corrigent pas de la même façon :

- **La récupération**, sans modèle de langage : à quel rang arrive le premier passage d'une section qui contient la réponse ? Le **rappel@k** est la part des questions dont une bonne section figure dans les k premiers passages ; le **MRR** (rang réciproque moyen) récompense aussi le rang : 1 au premier rang, 0,5 au deuxième.
- **La réponse** : est-elle **exacte** (elle contient le chiffre, la référence, le mot attendu) et **fidèle** (elle cite au moins une section qui contient la réponse) ? La colonne « trouvé » de `comparer.py` dit si une bonne section était parmi les passages donnés.

Une réponse fausse alors que la bonne section était là est un problème de **lecture** (la consigne, le bruit des autres passages, le modèle) : changer d'index n'y fera rien. Une réponse fausse sans la bonne section est un problème de **récupération**.

`evals/questions.jsonl` contient 44 questions, celles que les équipes de Brenor posent au comptoir et au téléphone, en quatre types : des **règles** commerciales (CGV, procédures), des **choix techniques**, des **codes** exacts (une référence, une classe de protection) et des **paraphrases**, posées sans les mots de la documentation. Jeu dev : 22 questions ; jeu test : 22, à ne mesurer qu'une fois, pour la décision finale.

### Ce que la mise au point a montré

Mesures faites avec un seul modèle de langage, ministral-3:8b en local (contexte 8 192), bge-m3 pour les embeddings, un essai par question. Ce sont **nos** constats : un modèle, un corpus, 22 questions par jeu. Un écart d'une ou deux questions est dans le bruit.

Récupération, jeu dev (rang de la première bonne section) :

| Stratégie | Rappel@1 | Rappel@5 | Rappel@1 sans la ligne de contexte |
| --- | --- | --- | --- |
| Lexical (BM25) | 0,73 | 0,95 | 0,68 |
| Vecteurs (bge-m3) | 0,91 | 1,00 | 0,82 |
| Hybride (RRF) | 0,82 | 1,00 | 0,86 |
| Hybride et reclassement | 0,82 | 1,00 | 0,95 |

La ligne de contexte aide nettement BM25 et les vecteurs ; sans elle, l'hybride et le reclassement font mieux qu'avec. Ces écarts inverses tiennent à deux ou trois questions : on ne les interprète pas sans plus de mesures.

Réponses, jeu dev, cinq passages donnés au modèle, exactitude relue à la main (voir plus bas) :

| Stratégie | Exactitude | Fidélité | Appels | Tokens | Secondes |
| --- | --- | --- | --- | --- | --- |
| Lexical | 0,95 | 0,95 | 1 | 1 740 | 14 |
| Vecteurs | 0,91 | 0,95 | 1 | 1 700 | 21 |
| Hybride | 0,91 | 0,95 | 1 | 1 840 | 19 |
| Hybride et reclassement | 0,95 | 1,00 | 2 | 4 340 | 57 |
| Agent (lister, chercher, lire) | 0,86 | 0,82 | 4,9 | 5 680 | 43 |

Le corrigé a choisi l'hybride avec reclassement ; sur le jeu test, il obtient 0,95 en exactitude et en fidélité.

**Un petit corpus bien rédigé favorise le lexical.** BM25 seul répond aussi bien que le reclassement, pour quatre fois moins de temps. Sa seule erreur est une paraphrase : « qu'est-ce qu'on met autour d'une baignoire pour que le joint ne noircisse pas ? » ne partage aucun mot avec « silicone sanitaire fongicide ». La bonne section n'arrive jamais au modèle, et aucune lecture ne rattrape une section absente.

**L'hybride n'est pas automatiquement meilleur.** bge-m3 seul place la bonne section en tête plus souvent que sa fusion avec BM25 : sur quatre questions, BM25 classe mal la bonne section et la fusion, qui donne le même poids aux deux, la fait reculer. Ajouter un index moins bon peut dégrader le résultat. D'autres ont mesuré l'inverse sur d'autres données : c'est une question de corpus et de modèles, à mesurer chez soi.

**La plupart des erreurs viennent de la lecture, pas de la recherche.** Presque toujours, une bonne section était parmi les cinq passages. Deux façons de mal lire reviennent :
- *L'ordre compte pour un petit modèle.* À la question du ballon d'eau chaude qu'on veut faire chauffer la nuit, vecteurs et hybride donnent la fiche des contacteurs, mais derrière celle du groupe de sécurité : le modèle répond « groupe de sécurité ». Le lexical et le reclassement mettent les contacteurs en tête : il répond juste.
- *Ce que le modèle croit savoir l'emporte sur le texte.* Les trois stratégies d'index qui avaient la fiche des mastics ont répondu « mastic acrylique », alors qu'elle réserve l'acrylique aux joints à peindre et recommande le silicone pour les baignoires. L'agent, qui a lu la section entière, a répondu juste.

**Un reclasseur ne juge que ce qu'il voit.** Le reclassement ne change pas le rappel, mais il remet en tête la section utile, et c'est ce qui compte pour un petit modèle. Sa seule erreur sur le jeu test est instructive : à « quel produit porte la référence PLO-12388 ? », l'hybride plaçait la bonne liste de références en deuxième position ; le reclasseur, qui ne lit que les 500 premiers caractères de chaque candidat pour tenir dans le contexte, ne pouvait pas voir le code, écrit au caractère 1 151. Il l'a écartée.

**Dans notre configuration, l'agent ne fait pas mieux qu'un index, pour trois fois plus d'appels.** Il ne conclut pas sur une question (dix appels, puis la limite de tours), lit la bonne section et répond autre chose (« bornes à vis » au lieu de « bornes à levier »), et cite deux fois la liste des références au lieu de la règle, en inventant au passage une norme qu'aucun document ne contient. Ce sont des faiblesses connues des petits modèles dans les tâches d'outils à plusieurs tours ; avec un modèle plus fort, ou un modèle entraîné à chercher, le résultat peut s'inverser. Les agents de code, qui travaillent avec de grands modèles, cherchent souvent ainsi, avec grep et la lecture de fichiers.

**La notation par mots-clés se trompe, dans les deux sens.** « On bloque la facture » a d'abord été compté faux (l'attendu était « bloquer ») ; une réponse qui recommande l'acrylique et ne cite le silicone que pour l'écarter a été comptée juste ; une réponse de l'agent qui parle de câble et de disjoncteur et ne cite le contacteur qu'en passant aussi. Les chiffres du tableau sont relus à la main. Relis toujours quelques réponses « justes » : une métrique automatique se vérifie, elle aussi.

**Ce qui n'a pas été mesuré.** Un seul modèle de langage, petit, et un seul essai : avec un modèle d'API, les écarts entre stratégies se réduiraient sans doute, et l'agent pourrait passer devant. Un seul corpus, court et propre : avec des milliers de documents mal rédigés, le lexical perdrait de son avance. Et ces questions mesurent la recherche, pas le travail de Relais : voir la section suivante.

### Ce qu'en disent les autres

À compléter : confrontation de ces constats aux publications, benchmarks et retours d'expérience (récupération contextuelle d'Anthropic, recherche agentique des agents de code, petits modèles et outils, position des passages, conflits entre connaissances du modèle et contexte, reclasseurs).

## 5. Relais v2

`lab/relais_v2.py`, c'est Relais v1 (module 04) avec la documentation : la même boucle, les mêmes outils de l'ERP, la même fin vérifiée, et la recherche que tu auras choisie (TODO 4). Avec une stratégie de récupération, Relais reçoit un outil `chercher_documentation` qui renvoie les `K_RELAIS` meilleurs passages et leur source ; avec `"agentique"`, il reçoit directement les trois outils de lecture. Sa consigne gagne un paragraphe (`prompts/relais_v2_documentation.md`) : consulter la documentation avant toute décision qui dépend d'une règle de Brenor, et citer la règle appliquée dans la tâche.

**Trouver la règle ne suffit pas.** À la demande « le client C0016 veut retourner un disjoncteur livré il y a 40 jours, emballage ouvert ; on accepte ? », Relais v2 du corrigé a bien consulté la documentation en premier et cité la règle des CGV dans la tâche (retour sous 30 jours). Mais il ne l'a pas appliquée : il n'a pas relevé que 40 jours dépassent 30, il a confondu l'emballage ouvert avec la décote de 15 % (qui vise les articles non défectueux), puis il a consulté des commandes sans rapport jusqu'à l'arrêt par répétition. Les 44 questions mesurent la recherche ; elles ne disent pas si Relais prend la bonne décision. Pour ça, il faut des cas qui dépendent d'une règle dans l'évaluation de Relais : c'est le sujet du module 15.

## Lab

Prérequis : les modules 01 à 06, un contexte Ollama de 8 192 tokens, et un modèle d'embeddings. Ton agent de code est en mode **binôme** (voir `AGENTS.md`).

0. **Installe le modèle d'embeddings** (1,2 Go) :

   ```bash
   ollama pull bge-m3
   ```

   Par défaut, le lab l'appelle sur le serveur de ton modèle local (`OPEN_WEIGHTS_BASE_URL`). Pour un autre modèle ou un autre serveur : `EMBEDDINGS_MODEL`, `EMBEDDINGS_BASE_URL` et `EMBEDDINGS_API_KEY` dans `.env` (voir `lab/vecteurs.py`).

1. **TODO 2, `decouper`** (`lab/corpus.py`) : les passages et leur ligne de contexte. Vérifie : `uv run pytest modules/m07-rag-et-recherche-agentique -k "decouper or corpus"`. Bloqué ? `uv run python -m evals.indice m07 2`.

2. **TODO 1, `BM25.score`** (`lab/lexical.py`). Vérifie avec `-k bm25`, puis mesure la récupération lexicale, avec et sans la ligne de contexte. Aucun appel au modèle, c'est instantané :

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --strategies lexical --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --strategies lexical --sans-contexte --fournisseur open_weights
   ```

3. **Les vecteurs** (`lab/vecteurs.py`, fourni). La première fois, les 154 passages sont transformés en vecteurs (une à trois minutes en local), puis mis en cache dans `runs/m07/vecteurs.jsonl` :

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --strategies lexical,vecteurs --fournisseur open_weights
   ```

   Compare les deux colonnes par type de question, et regarde les questions manquées de chacun : sont-ce les mêmes ?

4. **TODO 3, `fusion_rrf`** (`lab/hybride.py`). Vérifie avec `-k rrf`, puis mesure les quatre stratégies, reclassement compris (un appel au modèle par question) :

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py recuperation --sans-contexte --fournisseur open_weights
   ```

5. **Les réponses.** Pour chaque stratégie, le modèle répond aux 22 questions du jeu dev en citant ses sources ; puis l'agent cherche lui-même. Compte 5 à 8 minutes par stratégie en local, une vingtaine pour le reclassement et pour l'agent ; les résultats sont mis en cache, et `--questions r01,r14` mesure quelques questions seulement (rapport partiel, à part).

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py reponses --strategie lexical --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py reponses --strategie vecteurs --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py reponses --strategie hybride --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py reponses --strategie hybride_rerank --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py agentique --fournisseur open_weights
   uv run python modules/m07-rag-et-recherche-agentique/lab/comparer.py
   ```

   Pour chaque réponse fausse, la colonne « trouvé » et le détail du rapport (`runs/m07/rapport-reponses-*.json`) disent si c'est la récupération ou la lecture. Relis aussi quelques réponses comptées justes. `--k 3` ou `--k 8` change le nombre de passages donnés au modèle.

6. **TODO 4, la recherche de Relais** (`lab/recherche.py`) : `STRATEGIE_RELAIS` et `K_RELAIS`, choisis sur le tableau du jeu dev. Puis, une fois, la mesure finale sur le jeu test, et la validation :

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/mesurer.py relais --jeu test --fournisseur open_weights
   uv run python -m evals m07
   ```

7. **Relais v2 en situation.** Fais-lui traiter une demande qui dépend d'une règle, et regarde s'il consulte la documentation et cite la règle dans la tâche :

   ```bash
   uv run python modules/m07-rag-et-recherche-agentique/lab/relais_v2.py --demande "Le client C0016 veut nous retourner un disjoncteur livré il y a 40 jours, emballage ouvert. On accepte ?" --fournisseur open_weights
   ```

Pour aller plus loin : le reclasseur ne lit que 500 caractères par candidat. Fais-le lire en entier sur moins de candidats, ou lui montrer d'abord les lignes qui contiennent les mots de la question, et mesure ce que ça change sur le jeu dev.

## Livrable

- `lab/corpus.py`, `lab/lexical.py`, `lab/hybride.py` complets, et ton choix dans `lab/recherche.py` ;
- `runs/m07/rapport-relais-test.json`, et les rapports de récupération et de réponses du jeu dev ;
- `notes/m07.md` : les tableaux de `comparer.py`, ta stratégie et ses raisons (exactitude, fidélité, coût), les deux réponses fausses les plus instructives (récupération ou lecture ?), et une réponse comptée juste à tort, si tu en trouves une.

## Critères de validation

- [ ] `uv run pytest modules/m07-rag-et-recherche-agentique` passe
- [ ] `uv run python -m evals m07` atteint les seuils sur le jeu test : exactitude et fidélité (voir `evals/config.yaml`)
- [ ] Quiz réussi : `uv run python -m evals.quiz m07`

## Lectures de référence

- [Anthropic, Introducing Contextual Retrieval (2024)](https://www.anthropic.com/news/contextual-retrieval)
- [Lewis et al., Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020)](https://arxiv.org/abs/2005.11401)
- [Robertson et Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond (2009)](https://doi.org/10.1561/1500000019)
- [Cormack, Clarke et Büttcher, Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods (2009)](https://doi.org/10.1145/1571941.1572114)
- [Anthropic, Effective context engineering for AI agents (2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), la partie sur la récupération juste-à-temps
