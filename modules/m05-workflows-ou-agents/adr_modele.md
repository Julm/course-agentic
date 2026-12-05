# ADR : architecture de Relais

Copie ce fichier dans `notes/m05-adr.md` et remplace chaque consigne entre crochets. Une page suffit.

## Statut

[Proposée, acceptée ou remplacée ; date.]

## Contexte

[Le problème en trois phrases : ce que Relais doit faire, le volume, ce qui coûte cher quand il se trompe. Le modèle utilisé, et pourquoi.]

## Options étudiées

1. Chaîne fixe : [en une phrase, ce qui est décidé par le code et ce qui est confié au modèle].
2. Agent libre (Relais v1) : [idem].
3. Routeur : [ta règle de routage, et pourquoi celle-là].

## Mesures

[Le tableau de comparer.py, sur le jeu test ET sur le jeu dev, avec le modèle, le nombre d'essais et la date. Signale ce qui biaise une comparaison, par exemple un composant mis au point sur les cas mesurés.]

| Architecture | Jeu | Réussite | pass^k | Tâches | Priorité | Client | Appels | Tokens | s/cas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | | |

## Décision

[L'architecture retenue, en une phrase, puis les trois chiffres qui la justifient.]

## Conséquences

[Ce que la décision rend facile, ce qu'elle rend difficile, et les erreurs qui restent : lesquelles, à quelle fréquence, avec quelle gravité pour Brenor.]

## Ce qui n'a pas été mesuré

[Ce que tu supposes sans l'avoir vérifié.]

## Conditions de révision

[Ce qui te ferait revoir la décision : un autre modèle, un volume différent, une nouvelle catégorie de demandes, un seuil d'erreur dépassé.]
