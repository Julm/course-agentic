# M01 · Le LLM comme composant logiciel

Partie A (Fondations) · 4 h

**Objectif : savoir ce qui se passe à chaque appel, et maîtriser coût, latence et variance.** À la fin du module, tu as écrit un client qui parle à deux familles d'API sans SDK, qui chiffre chaque appel, qui encaisse les erreurs transitoires et qui obtient des réponses structurées validées. Tu as aussi mesuré, sur de vrais modèles, trois phénomènes qui gouvernent toute la suite du cours.

Un agent n'est qu'une suite d'appels à un modèle. Si un appel est mal compris, l'agent le sera aussi.

## 1. Un appel, c'est une requête HTTP sans mémoire

Un appel à un modèle est une requête HTTP qui contient **toute** la conversation, et une réponse qui contient la suite. Le serveur ne garde rien d'un appel à l'autre. Une conversation de vingt échanges, c'est vingt requêtes de plus en plus longues, chacune renvoyant tout l'historique.

```text
POST /v1/messages
{ "model": "...", "max_tokens": 300,
  "system": "Tu es l'assistant de l'ADV de Brenor.",
  "messages": [ {"role": "user", "content": "Où en est la commande CMD-26-01183 ?"} ] }

→ { "content": [{"type": "text", "text": "..."}], "stop_reason": "end_turn",
    "usage": {"input_tokens": 41, "output_tokens": 88} }
```

Trois rôles structurent la conversation :

- **system** : les consignes stables (qui tu es, ce que tu dois faire, ce que tu ne dois pas faire) ;
- **user** : ce qui arrive de l'extérieur (une demande, un e-mail, un résultat d'outil) ;
- **assistant** : ce que le modèle a déjà répondu.

Conséquence directe : **l'état d'un agent vit chez toi, pas chez le fournisseur.** C'est ton code qui décide ce qui est renvoyé à chaque tour. C'est tout le sujet du context engineering (module 06).

## 2. Tokens et fenêtre de contexte

Le modèle ne lit pas des caractères mais des **tokens**, des morceaux de mots. En anglais, un token vaut en moyenne quatre caractères ; le français, les nombres, les références produit et le JSON en consomment davantage. `ELE-11637` peut coûter quatre ou cinq tokens.

Tout se compte en tokens :

- **la fenêtre de contexte** : le plafond de tokens d'entrée et de sortie réunis ;
- **le coût** : facturé séparément pour l'entrée et pour la sortie, la sortie étant plusieurs fois plus chère ;
- **la latence** : elle dépend surtout du nombre de tokens générés, produits un par un.

Tous les tokens ne viennent pas de toi. Le gabarit de conversation du modèle ajoute des balises et parfois une consigne système par défaut : lors de la mise au point du cours, une question d'une ligne posée à un modèle open-weights local a été comptée 570 tokens d'entrée. On mesure, on ne suppose pas.

Une fenêtre immense ne veut pas dire une attention égale partout : la qualité se dégrade quand le contexte s'allonge et se remplit de bruit. On le mesurera au module 06.

## 3. Échantillonnage : le même appel ne donne pas la même réponse

Le modèle calcule une probabilité pour chaque token suivant, puis en tire un. La **température** règle ce tirage : proche de 0, on prend presque toujours le plus probable ; vers 1, on explore davantage.

Même à température 0, deux appels identiques peuvent différer : regroupement des requêtes côté serveur, calculs en virgule flottante, mise à jour silencieuse du modèle derrière un alias. Il faut donc :

- **concevoir le code pour une sortie variable** : on valide, on ne suppose pas ;
- **évaluer sur plusieurs essais**, jamais sur un seul (pass^k, module 15) ;
- **tracer le modèle qui a réellement répondu** (module 00).

Certains modèles récents n'acceptent plus de réglage de température : le client du lab ne l'envoie que si on la fournit.

## 4. Modèles de raisonnement

Les modèles de raisonnement produisent une réflexion avant leur réponse. On règle généralement un **budget** ou un **niveau d'effort**. Cette réflexion se paie comme de la sortie et allonge la latence.

Règle pratique : un effort élevé pour les décisions difficiles (diagnostiquer un litige, planifier une tâche longue), un effort faible ou nul pour les tâches simples et fréquentes (trier un e-mail). Le bon réglage se mesure ; il ne se devine pas.

## 5. Trois classes de modèles

| Classe | Forces | Limites | Exemple d'usage chez Brenor |
| --- | --- | --- | --- |
| Frontière | Raisonnement, tâches longues, outils complexes | Coût et latence élevés | Négocier une réclamation complexe |
| Rapides | Coût et latence faibles, bons sur les tâches cadrées | Moins robustes hors cadre | Trier 400 e-mails par jour |
| Open-weights | Données hébergées chez soi, coût marginal faible, personnalisables | Infrastructure à opérer, souvent en retrait sur les tâches dures | Extraction sur des données sensibles |

Le cours reste agnostique : chaque lab se fait avec au moins deux fournisseurs, et le choix se justifie par une mesure, jamais par une préférence.

## 6. Sorties structurées

Un agent n'utilise presque jamais une réponse en texte libre : il lui faut des champs (catégorie, client, références, quantités). Deux approches :

1. **Consigne + validation + réparation.** On demande du JSON conforme à un schéma, on valide avec Pydantic, et en cas d'échec on renvoie l'erreur au modèle pour qu'il corrige. Ça marche partout, y compris en open-weights. C'est ce que tu implémentes.
2. **Décodage contraint.** Plusieurs fournisseurs proposent un mode où le serveur garantit un JSON conforme au schéma. Plus fiable sur la forme ; à utiliser quand il existe, mais garder la validation : un JSON bien formé peut être faux sur le fond.

Un piège fréquent avec les petits modèles : montrer le schéma JSON brut et recevoir… le schéma recopié (`{"$defs": …, "properties": …}`) au lieu d'un objet rempli. C'est arrivé sur 3 e-mails sur 31 lors des mesures du cours, avec un prompt naïf. Parades : dire explicitement qu'on attend une instance et non le schéma, et donner un exemple rempli dans le prompt.

Même sans schéma, un format « simple » n'est pas respecté à coup sûr : à la consigne « réponds par le seul mot de la catégorie », un modèle a répondu `**devis**`, en gras.

Le schéma Pydantic est un **contrat** entre le modèle et ton code. Il se versionne et se teste comme une API.

## 7. Erreurs, limites de débit et relances

Les API de modèles échouent souvent, et presque toujours pour des raisons transitoires :

| Statut | Sens | Que faire |
| --- | --- | --- |
| 429 | Limite de débit atteinte | Attendre (souvent indiqué par `Retry-After`) puis relancer |
| 529, 503 | Service surchargé ou indisponible | Relancer avec un délai croissant |
| 500, 502, 504 | Erreur serveur | Relancer avec un délai croissant |
| 400, 401, 403, 404 | Requête invalide, clé refusée, modèle inconnu | Ne pas relancer : corriger |

Le délai double à chaque tentative (backoff exponentiel), avec une part d'aléa (jitter) pour éviter que mille clients relancent tous à la même milliseconde.

Attention : relancer un **appel au modèle** est sans danger. Relancer une **action** (créer une commande, envoyer un e-mail) peut la dupliquer. On y reviendra avec l'idempotence au module 18.

## 8. Streaming et multimodal

**Streaming.** La réponse peut arriver token par token. La durée totale ne change pas, mais le délai avant le premier token chute, ce qui change tout pour un humain qui attend. Pour un traitement en arrière-plan, inutile.

**Multimodal.** Les modèles lisent aussi des images et des PDF. Chez Brenor, la moitié des bons de commande arrivent en PDF. Deux voies : extraire le texte (rapide, économique, fragile sur les tableaux complexes), ou envoyer le document au modèle (plus robuste, plus cher en tokens). Le module 02 compare les deux.

## 9. L'économie d'un appel, et le cache de préfixe

Le coût d'un appel se calcule à partir de tarifs exprimés par million de tokens :

```latex
\text{coût} = \frac{T_{entrée} \cdot p_{entrée} + T_{sortie} \cdot p_{sortie} + T_{cache\,lu} \cdot p_{cache\,lu} + T_{cache\,écrit} \cdot p_{cache\,écrit}}{10^6}
```

**Le cache de préfixe** est le levier le plus puissant et le plus négligé. Si le début de la requête (consignes, documentation, définitions d'outils) est identique d'un appel à l'autre, le fournisseur peut le garder en cache. Chez certains fournisseurs, la lecture en cache coûte de l'ordre de dix fois moins qu'une entrée normale, et l'écriture un peu plus. Selon les fournisseurs, le cache est automatique ou se déclare explicitement ; il exige une taille minimale de préfixe et expire après quelques minutes d'inactivité.

Exemple, avec des tarifs fictifs : l'assistant de l'ADV envoie 6 000 tokens de documentation en préfixe, puis 300 tokens propres à chaque demande, et reçoit 200 tokens. Avec 3 € par million en entrée, 15 € en sortie et 0,30 € en lecture de cache, 1 000 demandes coûtent 21,90 € sans cache et environ 5,70 € avec, en négligeant les écritures en cache (rares tant que les demandes s'enchaînent). Le nombre de tokens envoyés est le même ; c'est leur prix qui change.

Règle qui en découle, et qui structure tous les agents du cours : **ce qui est stable en tête, ce qui varie à la fin**. Une date ou un identifiant de requête placé en tête de prompt casse le cache à chaque appel.

Dans le client du lab, `tokens_entree` compte les tokens d'entrée **hors cache**, chez tous les fournisseurs. Les API ne comptent pas de la même façon (chez OpenAI, les tokens en cache sont inclus dans `prompt_tokens`) : c'est au client d'harmoniser.

## Lab

Tout se passe dans `lab/llm.py`. `CompatibleOpenAI` est fourni comme implémentation de référence ; lis-le en entier avant de commencer.

1. **TODO 1, `Anthropic.completer`** : construire la requête vers l'API Messages, analyser la réponse, y compris les tokens de cache.
2. **TODO 2, `cout`** : chiffrer un appel à partir de `tarifs.yaml`. Renseigne ensuite ce fichier avec les tarifs officiels de tes modèles, en euros, datés.
3. **TODO 3, `avec_relances`** : relancer sur les erreurs transitoires seulement, avec backoff exponentiel, aléa et respect de `Retry-After`.
4. **TODO 4, `structurer`** : obtenir un objet Pydantic valide, avec une boucle de réparation.

Les tests simulent les API : aucun appel réseau, aucune clé nécessaire. Bloqué sur un TODO ? `uv run python -m evals.indice m01 <numéro>` ouvre un indice à la fois.

```bash
uv run pytest modules/m01-le-llm-comme-composant
```

Puis, avec un `.env` renseigné, lance les trois expériences et note les résultats dans `notes/m01.md` :

```bash
uv run python modules/m01-le-llm-comme-composant/lab/experiences.py variance   # combien de réponses distinctes ?
uv run python modules/m01-le-llm-comme-composant/lab/experiences.py comparer   # même tri, plusieurs fournisseurs
uv run python modules/m01-le-llm-comme-composant/lab/experiences.py cache      # le préfixe est-il relu en cache ?
```

Quand tu mesures une latence, écarte le premier appel : il inclut un temps de chauffe (chargement du modèle, connexion). En local, on a mesuré 3 secondes pour le premier appel, puis environ 1,2 seconde pour les suivants.

Pour chaque expérience, écris en trois lignes ce que tu as mesuré et la décision que tu en tires pour Relais. Exemple attendu : « Sur le tri de 5 e-mails, le modèle rapide est d'accord avec le modèle frontière 5 fois sur 5, pour un coût 12 fois moindre : on part sur le modèle rapide, à confirmer sur 100 e-mails au module 02. »

## Livrable

- `lab/llm.py` complet et testé ;
- `lab/tarifs.yaml` renseigné et daté ;
- `notes/m01.md` avec les trois mesures et leurs conclusions.

## Critères de validation

- [ ] `uv run pytest modules/m01-le-llm-comme-composant` passe
- [ ] Les trois expériences ont tourné sur au moins un fournisseur réel, deux si possible
- [ ] Quiz réussi : `uv run python -m evals.quiz m01`

## Lectures de référence

- Documentation de l'API Messages d'Anthropic : messages, prompt caching, structured outputs
- Documentation de l'API d'OpenAI : Chat Completions, prompt caching, structured outputs
- Andrej Karpathy, *Deep Dive into LLMs like ChatGPT* (vidéo, 2025)
