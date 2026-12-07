# M05 · Workflows ou agents : choisir le degré d'autonomie

Partie B (Agent from scratch) · 5 h · agent de code : tuteur

**Objectif : choisir le bon degré d'autonomie et le justifier par des mesures.** À la fin du module, le travail de Relais est fait de trois façons : par une chaîne fixe, par un agent libre (Relais v1, module 04), et par un routeur qui envoie chaque message à l'une ou à l'autre. Les trois sont mesurées sur les mêmes 33 cas, avec la même notation, et tu as écrit la note d'architecture qui tranche.

Au module 04, Relais décidait de tout, y compris s'il fallait créer une tâche. Ses échecs les plus tenaces étaient justement des décisions : une demande de prix urgente jugée « sans objet », une tâche partie avant que le client soit identifié. Or chez Brenor, un devis va toujours au commercial et une facture fournisseur toujours à la compta. Fallait-il laisser ces décisions au modèle ?

## 1. Le spectre, du workflow à l'agent

La distinction utile est celle d'Anthropic (*Building effective agents*, 2024) :

- dans un **workflow**, le code décide du chemin : le modèle intervient à des étapes prévues, pour ce qu'il fait mieux que du code (lire un e-mail, rédiger un résumé), et le code enchaîne ;
- dans un **agent**, le modèle décide du chemin : quels outils, dans quel ordre, quand s'arrêter.

Entre les deux, tout un spectre : une chaîne avec une étape de décision confiée au modèle, un routeur qui choisit entre plusieurs chaînes, un agent dont certaines actions sont imposées par le code (la fin vérifiée du module 04 en est une). La question n'est pas « agent ou pas », mais **quelles décisions confier au modèle**.

## 2. Les motifs de composition

| Motif | Principe | Chez Brenor |
| --- | --- | --- |
| Chaînage | Une suite d'étapes fixe ; chaque appel au modèle traite la sortie du précédent, avec des contrôles par le code entre deux | Trier l'e-mail, vérifier le client et la commande, résumer, créer la tâche |
| Routage | Classer l'entrée, puis l'envoyer vers un traitement spécialisé | E-mails courants vers la chaîne, demandes conditionnelles vers l'agent |
| Parallélisation | Découper une tâche en sous-tâches indépendantes, ou poser la même question plusieurs fois et voter | Extraire les références d'un long bon de commande par blocs ; trois tris et un vote sur l'urgence |
| Orchestrateur et exécutants | Un modèle découpe la tâche à la volée et confie les morceaux à d'autres appels | Un devis de 40 lignes réparti entre plusieurs recherches au catalogue (module 14) |
| Évaluateur et optimiseur | Un appel produit, un autre évalue et renvoie des critiques, jusqu'à satisfaction | Un relecteur qui vérifie le résumé d'une tâche avant envoi |

Les trois premiers sont des workflows : le chemin est connu d'avance. Les deux derniers donnent plus de place au modèle. Tous se combinent : le routeur de ce module envoie vers une chaîne ou vers un agent.

## 3. Ce que coûte l'autonomie

Laisser le modèle décider du chemin a un prix, que le module 04 a chiffré : 2,8 appels au modèle, près de 9 000 tokens et une minute par e-mail en moyenne, contre deux appels prévisibles pour une chaîne. Et chaque décision confiée au modèle est une occasion de se tromper : les échecs de Relais v1 étaient tous des décisions (agir ou non, avec quel client), pas des lectures.

Ne fais pas d'agent quand :

- le chemin se décrit d'avance (« un devis va au commercial ») : écris-le en code ;
- les décisions sont des règles métier écrites : une règle exécutée par du code ne se trompe pas ;
- l'erreur coûte cher ou doit s'expliquer : un chemin fixe se trace et s'audite ;
- le volume est élevé : le coût et la latence se multiplient.

Un agent se justifie quand le nombre et l'ordre des étapes dépendent de ce qu'on découvre en route : « vérifie la commande ; si la livraison est dépassée, crée une tâche, sinon dis-moi quand elle arrive ». Une chaîne fixe ne sait pas faire ça sans devenir un agent écrit à la main.

## 4. La chaîne de Relais

`lab/chaine.py` traite un e-mail en six étapes, dont deux seulement appellent le modèle :

1. trier l'e-mail avec ton prompt du module 02 (catégorie, urgence, références, numéros) ;
2. pas de service pour cette catégorie (« autre ») : s'arrêter, sans tâche ;
3. identifier le client par l'adresse de l'expéditeur (sauf pour une facture fournisseur) ;
4. pour un suivi ou une réclamation, vérifier la commande citée ;
5. rédiger le résumé (second appel au modèle, `prompts/resume_v1.md`, fourni) ;
6. créer la tâche : service selon la catégorie, priorité selon l'urgence, client et références trouvés aux étapes précédentes.

Ce que la chaîne garantit par construction, l'agent ne le garantissait que s'il y pensait : le code client vient toujours de l'outil, les numéros extraits par le tri figurent toujours en tête du résumé, la limite de 500 caractères est toujours respectée, et une tâche part pour chaque e-mail qui en demande une. En contrepartie, la chaîne ne sait faire que ce qui est écrit : une demande interne conditionnelle, elle la traitera comme un e-mail ordinaire.

## 5. Le routeur

Le routeur choisit, pour chaque message, la chaîne ou l'agent. Deux façons de faire :

- **une règle sur ce qu'on sait avant toute analyse** : la provenance (e-mail externe ou demande d'un collaborateur), la boîte destinataire, l'expéditeur. Gratuite, instantanée, et elle ne se trompe pas sur ce qu'elle regarde ;
- **un classement par le modèle** : le tri du module 02, par exemple. Plus fin, mais un appel de plus, et une erreur de routage se paie deux fois : le message part dans la mauvaise architecture.

`routeur.choisir` est à toi (TODO 2). La règle doit se justifier par tes mesures.

## 6. Mesurer honnêtement

`lab/mesurer.py` fait tourner une architecture sur les cas du module 04 et la note avec l'évaluateur du module 04 : mêmes cas, mêmes critères, mêmes rapports. `lab/comparer.py` met les architectures côte à côte. Trois précautions :

- **La variance compte autant que la moyenne.** Compare la réussite et le pass^k : une architecture qui réussit un cas une fois sur trois ne sert pas le même client qu'une architecture qui le réussit toujours.
- **Le coût se mesure par cas** : appels au modèle, tokens, secondes. À 2 000 e-mails par mois, l'écart entre deux et trois appels se chiffre.
- **Attention aux composants mis au point sur tes cas de test.** La chaîne utilise ton prompt de tri, mis au point au module 02 sur le jeu dev du module 02. Or 11 des 12 e-mails du jeu test de ce module figurent dans ce jeu dev : sur le jeu test, la chaîne joue à domicile. Le jeu dev du module 04, lui, contient 8 e-mails que le tri n'a jamais vus pendant sa mise au point. Compare donc aussi les architectures sur le jeu dev (`comparer.py --jeu dev`). Réutiliser un composant, c'est hériter de l'histoire de son évaluation.

### Ce que la mise au point a montré

Mesures faites avec ministral-3:8b en local : 14 cas de test (3 essais chacun) et 19 cas du jeu dev (1 essai). L'agent est Relais v1, mesuré au module 04 ; sur le jeu test, il a été remesuré avec un contexte de 8 192 tokens (1 essai), après la découverte du module 06 (voir plus bas). Les appels de la chaîne, courts, n'étaient pas concernés.

| Jeu | Architecture | Réussite | Tâches | Priorité | Client | Appels | Tokens | s/cas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test | chaîne | 0,786 | 1,000 | 0,909 | 0,889 | 1,8 | 3 500 | 27 |
| test | routeur | **0,929** | 1,000 | 0,909 | 1,000 | 2,0 | 4 350 | 30 |
| test | agent | **0,929** | 1,000 | 1,000 | 0,889 | 2,7 | 8 900 | 57 |
| dev | chaîne | 0,895 | 1,000 | 1,000 | 0,923 | 1,8 | 3 600 | 47 |
| dev | routeur | **0,947** | 1,000 | 1,000 | 1,000 | 1,9 | 4 100 | 46 |
| dev | agent | **0,947** | 0,947 | 0,938 | 0,923 | 2,9 | 9 400 | 69 |

**Pas les mêmes erreurs.** L'agent échoue sur une décision qu'il prend lui-même : une tâche partie dans le même tour que l'identification du client, donc sans code client. La chaîne réussit ce cas à chaque essai, car cette décision est écrite en code. Elle échoue ailleurs : sur les demandes internes, qu'une suite d'étapes fixe ne sait pas traiter, et sur les erreurs de ses étapes confiées au modèle. Le tri a jugé urgent « un remplacement rapide », l'exemple même que sa consigne donne pour une priorité normale, et la chaîne a appliqué cette erreur sans second regard.

**Des appels bornés résistent mieux.** La première mesure de l'agent, avec le contexte de 4 096 tokens qu'on croyait de 8 192, donnait 0,786 : les cas où il enchaînait les recherches au catalogue dépassaient la limite, et Ollama coupait la consigne sans erreur. La chaîne, avec la même limite, n'a rien perdu : ses deux appels font environ 2 000 tokens chacun, quel que soit l'e-mail. Une architecture dont la taille des appels est connue d'avance est aussi une architecture qui ne déborde pas par surprise.

**Le coût est l'écart le plus stable.** Sur les deux jeux, la chaîne consomme environ 2,5 fois moins de tokens que l'agent et répond environ deux fois plus vite. Pour 2 000 e-mails par mois, c'est la différence entre 7 et 18 millions de tokens.

**Sur les e-mails, chaîne et agent font jeu égal.** 11 sur 12 en test, 17 sur 18 en dev, chacun. Attention pourtant au biais du tri : il a été mis au point sur 11 des 12 e-mails de test, et la chaîne en dépend. Avec 12 et 18 e-mails, un ou deux cas d'écart restent dans le bruit.

**Le routeur égale le meilleur, pour moitié moins cher.** La règle la plus simple, les demandes internes à l'agent et les e-mails à la chaîne, ne s'est jamais trompée d'aiguillage. Le routeur égale l'agent et dépasse la chaîne sur chaque jeu, pour moins de la moitié des tokens de l'agent et avec des appels bornés pour la plupart des messages. C'est la décision du corrigé : à exactitude égale, le coût et la prévisibilité tranchent.

**Ce qui n'a pas été mesuré.** Un seul modèle, petit : un modèle plus grand ferait moins d'erreurs de décision et réduirait l'écart entre l'agent et la chaîne, mais pas celui du coût. Et seulement trois demandes internes, dont une ou deux par jeu : la partie « agent » du routeur reste peu éprouvée. Enfin, le rapport dev de l'agent date d'avant la dernière correction de sa fin vérifiée (module 04) et du passage à 8 192 tokens : son seul échec, e0066, aurait peut-être été rattrapé. Ce sont autant de conditions de révision pour une ADR honnête.

## 7. La note d'architecture (ADR)

Une décision d'architecture s'écrit, avec ses raisons et ses chiffres, pour qu'on puisse la relire, la contester et savoir quand la revoir. Le format ADR (*Architecture Decision Record*) tient en une page : contexte, options, mesures, décision, conséquences, conditions de révision. `adr_modele.md` en donne la structure.

Une bonne ADR dit aussi ce qu'elle n'a pas mesuré, et ce qui la ferait changer : un modèle plus grand, un volume dix fois supérieur, une nouvelle catégorie de demandes.

## Lab

Prérequis : les modules 01 à 04 sont complets, dont ton prompt de tri (module 02, `tri_v2` par défaut), tes descriptions d'outils (module 03) et ta consigne de Relais (module 04, `relais_v1`). Ton agent de code est en mode **tuteur** (voir `AGENTS.md`).

1. **TODO 1, `traiter_chaine`** (`lab/chaine.py`) : la chaîne en six étapes. Les étapes `identifier`, `verifier_commande` et `rediger_resume` sont fournies.
2. **TODO 2, `choisir`** (`lab/routeur.py`) : ta règle de routage.
3. Vérifie : `uv run pytest modules/m05-workflows-ou-agents` (sans réseau). Bloqué ? `uv run python -m evals.indice m05 <numéro>`.
4. Mesure la chaîne, puis le routeur, sur les deux jeux :

   ```bash
   uv run python modules/m05-workflows-ou-agents/lab/mesurer.py chaine --fournisseur open_weights --paralleles 1
   uv run python modules/m05-workflows-ou-agents/lab/mesurer.py chaine --fournisseur open_weights --jeu test --essais 3 --paralleles 1
   uv run python modules/m05-workflows-ou-agents/lab/mesurer.py routeur --fournisseur open_weights --paralleles 1
   uv run python modules/m05-workflows-ou-agents/lab/mesurer.py routeur --fournisseur open_weights --jeu test --essais 3 --paralleles 1
   uv run python modules/m05-workflows-ou-agents/lab/comparer.py
   uv run python modules/m05-workflows-ou-agents/lab/comparer.py --jeu dev
   uv run python -m evals m05
   ```

   Avec un modèle de 8 milliards de paramètres en local, compte une vingtaine de minutes par architecture sur le jeu test (3 essais), un quart d'heure sur le jeu dev. L'agent reprend tes rapports du module 04 (`runs/m04/rapport-test.json` et `rapport-dev.json`). Les résultats sont en cache ; changer ton prompt de tri, ta consigne, tes descriptions ou le code d'une architecture invalide son cache. `--cas e0052,d01` rejoue quelques cas.

5. **TODO 3, ton ADR** (`notes/m05-adr.md`, à partir de `adr_modele.md`) : quelle architecture pour Relais, chiffres à l'appui.

Pour aller plus loin :

- **L'escalade** : la chaîne passe la main à l'agent quand elle ne peut pas conclure (client introuvable, commande inconnue). Écris-la dans `routeur.py` et mesure ce qu'elle coûte et rapporte.
- **Le vote** : trois tris de l'urgence, avec trois formulations du prompt, et la majorité l'emporte. La priorité s'améliore-t-elle assez pour justifier trois appels ?

## Livrable

- `lab/chaine.py` et `lab/routeur.py` complets ;
- `runs/m05/rapport-chaine-test.json`, `runs/m05/rapport-routeur-test.json` et leurs équivalents sur le jeu dev ;
- `notes/m05-adr.md` : ta décision d'architecture, chiffrée.

## Critères de validation

- [ ] `uv run pytest modules/m05-workflows-ou-agents` passe
- [ ] `uv run python -m evals m05` atteint les seuils de `evals/config.yaml` avec ton routeur, sur le jeu test
- [ ] ADR rédigée : options, mesures sur les deux jeux, décision, conditions de révision
- [ ] Quiz réussi : `uv run python -m evals.quiz m05`

## Lectures de référence

- [Anthropic, Building effective agents (2024)](https://www.anthropic.com/research/building-effective-agents)
- [OpenAI, A practical guide to building agents (2025)](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)
- [Dex Horthy, 12-Factor Agents (2025)](https://github.com/humanlayer/12-factor-agents)
- Michael Nygard, *Documenting Architecture Decisions* (2011), l'origine du format ADR
