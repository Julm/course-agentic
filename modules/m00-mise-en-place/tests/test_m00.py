"""Validation du module 00. Lance : uv run pytest modules/m00-mise-en-place"""

from evals.labo import preparer

preparer(__file__)

import json
import sys

import pytest
from conftest import EN_CI


def test_python_recent():
    assert sys.version_info >= (3, 12)


def test_base_brenor_generee():
    from brenor.erp import chemin_base, connecter
    if not chemin_base().exists():
        if EN_CI:
            pytest.skip("base non générée en CI")
        pytest.fail("Génère la base : uv run python -m brenor.erp.seed")
    assert connecter().execute("SELECT COUNT(*) FROM articles").fetchone()[0] == 2000


def test_env_renseigne():
    from dotenv import dotenv_values
    from pathlib import Path
    if EN_CI:
        pytest.skip("pas de secrets en CI")
    assert Path(".env").exists(), "Copie .env.example en .env et renseigne un fournisseur"
    v = dotenv_values(".env")
    assert (v.get("ANTHROPIC_API_KEY") and v.get("ANTHROPIC_MODEL")) or v.get("OPENAI_MODEL") \
        or v.get("OPEN_WEIGHTS_MODEL"), "Renseigne un modèle : Anthropic, compatible OpenAI, ou open-weights local"


def test_span_conforme(tmp_path, monkeypatch):
    from premiere_trace import appeler_avec_trace, configurer_traces
    monkeypatch.setenv("ANTHROPIC_MODEL", "modele-test")
    faux = lambda q: {"fournisseur": "anthropic", "modele": "modele-test-2026", "texte": "ok",
                      "tokens_entree": 12, "tokens_sortie": 3}
    fichier = tmp_path / "t.jsonl"
    appeler_avec_trace(configurer_traces(fichier), "bonjour", appel=faux)
    span = json.loads(fichier.read_text().splitlines()[-1])
    a = span["attributs"]
    assert span["nom"] == "chat modele-test"
    assert a["gen_ai.operation.name"] == "chat"
    assert a["gen_ai.provider.name"] == "anthropic"
    assert a["gen_ai.response.model"] == "modele-test-2026"
    assert a["gen_ai.usage.input_tokens"] == 12 and a["gen_ai.usage.output_tokens"] == 3
    assert a["cours.latence_ms"] >= 0


@pytest.mark.reseau
def test_vrai_appel(tmp_path):
    from dotenv import load_dotenv
    import os
    load_dotenv()
    if EN_CI or not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_MODEL")
                     or os.environ.get("OPEN_WEIGHTS_MODEL")):
        pytest.skip("pas de clé configurée")
    from premiere_trace import appeler_avec_trace, configurer_traces
    r = appeler_avec_trace(configurer_traces(tmp_path / "t.jsonl"), "Réponds juste : ok")
    assert r["texte"]
