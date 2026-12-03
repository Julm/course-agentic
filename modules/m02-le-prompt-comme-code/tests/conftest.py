import os
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ICI.parent / "m01-le-llm-comme-composant" / "lab"))  # llm.py du module 01
sys.path.insert(0, str(ICI / "lab"))
EN_CI = bool(os.environ.get("CI"))
