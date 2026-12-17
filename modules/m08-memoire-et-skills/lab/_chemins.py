"""Rend importables les labs des modules précédents (llm, outils, boucle, adaptateurs, relais_v0, relais_v1, mesure)."""
import sys
from pathlib import Path

MODULES = Path(__file__).resolve().parents[2]
for _d in ("m07-rag-et-recherche-agentique", "m06-context-engineering", "m05-workflows-ou-agents",
           "m04-la-boucle-d-agent", "m03-tool-use", "m02-le-prompt-comme-code", "m01-le-llm-comme-composant"):
    _chemin = str(MODULES / _d / "lab")
    if _chemin not in sys.path:
        sys.path.append(_chemin)
