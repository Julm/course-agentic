#!/bin/bash
# Mesures du module 08, 3e passe, à lancer depuis ~/src/course-agentic. Journal : runs/m08/journal.txt.
# Règle fixée AVANT la mesure : sur le jeu dev, on mesure les skills chargés par l'agent et choisis par
# le code ; le mode qui réussit le mieux sur dev (à égalité : agent, le format standard) est mesuré UNE
# fois sur le jeu test. Le jeu test ne sert à rien d'autre.
cd "$(dirname "$0")/../.." || exit 1
M=modules/m08-memoire-et-skills/lab
{
  echo "== début $(date '+%F %T')"
  uv run pytest modules/m08-memoire-et-skills -q 2>&1 | tail -2
  for mode in agent code; do
    echo; echo "== dev, skills $mode  ($(date '+%T'))"
    uv run python $M/evaluer.py --config consolidee --skills $mode --fournisseur open_weights || { echo "== ÉCHEC"; exit 1; }
  done
  choix=$(uv run python -c "
import json
a = json.load(open('runs/m08/rapport-consolidee-memoire_v1-dev.json'))['metriques']['reussite']
c = json.load(open('runs/m08/rapport-consolidee-memoire_v1-skills-code-dev.json'))['metriques']['reussite']
print('code' if c > a else 'agent')")
  echo; echo "== choix sur dev : skills $choix ; jeu test  ($(date '+%T'))"
  uv run python $M/evaluer.py --config consolidee --skills $choix --jeu test --fournisseur open_weights
  echo; uv run python $M/comparer.py; echo; uv run python $M/comparer.py --jeu test
  echo; uv run python -m evals m08
  echo "== fin $(date '+%F %T')"
} 2>&1 | tee runs/m08/journal.txt
