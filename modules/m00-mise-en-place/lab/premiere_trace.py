"""Ta première trace : un appel à un modèle, enregistré comme un span OpenTelemetry.

    uv run python modules/m00-mise-en-place/lab/premiere_trace.py

Les spans sont écrits dans traces/m00.jsonl (un JSON par ligne). Tout le cours s'appuie
sur ce réflexe : on ne fait pas confiance à un agent qu'on ne peut pas tracer.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult

FICHIER_TRACES = Path("traces/m00.jsonl")


class ExportateurJsonl(SpanExporter):
    """Écrit chaque span terminé dans un fichier JSONL. Fourni : rien à modifier ici."""

    def __init__(self, chemin: Path) -> None:
        self.chemin = chemin
        self.chemin.parent.mkdir(parents=True, exist_ok=True)

    def export(self, spans) -> SpanExportResult:
        with self.chemin.open("a", encoding="utf-8") as f:
            for s in spans:
                f.write(json.dumps({"nom": s.name, "duree_ms": (s.end_time - s.start_time) / 1e6,
                                    "attributs": dict(s.attributes or {})}, ensure_ascii=False) + "\n")
        return SpanExportResult.SUCCESS


def configurer_traces(chemin: Path = FICHIER_TRACES) -> trace.Tracer:
    fournisseur = TracerProvider()
    fournisseur.add_span_processor(SimpleSpanProcessor(ExportateurJsonl(chemin)))
    return fournisseur.get_tracer("cours-agentique.m00")


def appel_minimal(question: str) -> dict:
    """Un appel brut à un modèle, sans SDK. Fourni : le module 01 le détaille.

    Retourne {"fournisseur", "modele", "texte", "tokens_entree", "tokens_sortie"}.
    """
    load_dotenv()
    if os.environ.get("ANTHROPIC_API_KEY"):
        modele = os.environ["ANTHROPIC_MODEL"]
        r = httpx.post("https://api.anthropic.com/v1/messages", timeout=60, headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
            json={"model": modele, "max_tokens": 300, "messages": [{"role": "user", "content": question}]})
        r.raise_for_status()
        d = r.json()
        return {"fournisseur": "anthropic", "modele": d["model"], "texte": d["content"][0]["text"],
                "tokens_entree": d["usage"]["input_tokens"], "tokens_sortie": d["usage"]["output_tokens"]}
    if os.environ.get("OPENAI_MODEL"):
        fournisseur, base, modele = "openai", os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"), os.environ["OPENAI_MODEL"]
    elif os.environ.get("OPEN_WEIGHTS_MODEL"):  # modèle local (Ollama, vLLM...), sans clé
        fournisseur, base, modele = "open_weights", os.environ["OPEN_WEIGHTS_BASE_URL"], os.environ["OPEN_WEIGHTS_MODEL"]
    else:
        raise SystemExit("Aucun modèle configuré dans .env (voir .env.example).")
    cle = os.environ.get("OPENAI_API_KEY") if fournisseur == "openai" else None
    r = httpx.post(f"{base.rstrip('/')}/chat/completions", timeout=120,
                   headers={"Authorization": f"Bearer {cle}"} if cle else {},  # pas de clé : pas d'en-tête
                   json={"model": modele, "messages": [{"role": "user", "content": question}]})
    r.raise_for_status()
    d = r.json()
    return {"fournisseur": fournisseur, "modele": d["model"], "texte": d["choices"][0]["message"]["content"],
            "tokens_entree": d["usage"]["prompt_tokens"], "tokens_sortie": d["usage"]["completion_tokens"]}


def appeler_avec_trace(tracer: trace.Tracer, question: str, appel=appel_minimal) -> dict:
    """Appelle le modèle dans un span qui respecte les conventions GenAI d'OpenTelemetry.

    À TOI DE JOUER. Le span doit s'appeler « chat <modèle demandé> » et porter au minimum :
      gen_ai.operation.name    "chat"
      gen_ai.provider.name     le fournisseur ("anthropic", "openai"...)
      gen_ai.response.model    le modèle qui a répondu
      gen_ai.usage.input_tokens / gen_ai.usage.output_tokens
    et, en plus (attribut maison du cours) :
      cours.latence_ms         la durée de l'appel en millisecondes
    """
    modele_demande = (os.environ.get("ANTHROPIC_MODEL") or os.environ.get("OPENAI_MODEL")
                      or os.environ.get("OPEN_WEIGHTS_MODEL") or "inconnu")
    with tracer.start_as_current_span(f"chat {modele_demande}") as span:
        debut = time.perf_counter()
        resultat = appel(question)
        latence_ms = (time.perf_counter() - debut) * 1000
        # TODO 1 : renseigne les attributs du span (voir la docstring).
        # Bloqué ? uv run python -m evals.indice m00 1
        raise NotImplementedError("TODO 1 : attributs du span")
        return resultat


if __name__ == "__main__":
    t = configurer_traces()
    r = appeler_avec_trace(t, "En une phrase : que vend un distributeur B2B de fournitures techniques ?")
    print(r["texte"])
    print(f"\nTrace ajoutée à {FICHIER_TRACES}")
