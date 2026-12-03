# Harnais d'évaluation commun

Chaque module qui a un seuil déclare dans `modules/<module>/evals/config.yaml` le rapport à lire et les seuils à atteindre. Son lab produit ce rapport (par exemple `runs/m02/rapport-test.json`).

```bash
uv run python -m evals m02
```

Les seuils se mesurent sur le jeu de **test**, jamais sur le jeu de développement qui a servi à itérer.

Les indices progressifs d'un lab (piste, démarche, squelette), un à la fois :

```bash
uv run python -m evals.indice m02 1
```

Le quiz de chaque module se passe dans le terminal :

```bash
uv run python -m evals.quiz m02
```
