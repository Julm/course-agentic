"""Mesure une stratégie de contexte sur les fils de Brenor. Fourni.

    uv run python modules/m06-context-engineering/lab/mesurer.py nettoye --fournisseur open_weights
    uv run python modules/m06-context-engineering/lab/mesurer.py notes --notes notes_depart --fournisseur open_weights
    uv run python modules/m06-context-engineering/lab/mesurer.py gestionnaire --fournisseur open_weights --jeu test --essais 3
    uv run python modules/m06-context-engineering/lab/comparer.py

Jeu dev : F01 à F04 ; jeu test : F05 à F08. Chaque jeu a un fil de 15, 30, 45 et 60 messages.
Pour chaque fil, dix questions ; le rapport donne l'exactitude, par question et par longueur de
fil, et ce que la stratégie a coûté : appels, tokens, latence, et la part des appels qui tiennent
dans le budget du gestionnaire.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 05)
import httpx
from a_la_demande import par_a_la_demande
from fil import CARACTERES_PAR_TOKEN
from gestionnaire import BUDGET, traiter
from llm import depuis_env
from questions import QUESTIONS, noter
from strategies import charger_prompt, par_brut, par_nettoye, par_notes

from brenor.fils import charger, faits

ICI = Path(__file__).resolve().parent
DOSSIER = Path("runs/m06")
JEUX = {"dev": ["F01", "F02", "F03", "F04"], "test": ["F05", "F06", "F07", "F08"]}


def empreinte(strategie: str, args) -> str:
    lire = lambda p: p.read_text(encoding="utf-8")
    parties = [lire(ICI / "fil.py"), lire(ICI / "strategies.py"), lire(ICI / "questions.py"),
               lire(ICI / "prompts" / "repondre.md"), strategie]
    if strategie == "notes":
        parties += [charger_prompt(args.notes), str(args.bloc)]
    if strategie == "a_la_demande":
        parties += [lire(ICI / "a_la_demande.py"), lire(ICI / "prompts" / "a_la_demande.md"), str(args.garder)]
    if strategie == "gestionnaire":
        parties += [lire(ICI / "gestionnaire.py")] + [lire(p) for p in sorted((ICI / "prompts").glob("*.md"))]
    return hashlib.sha256("\n\x00".join(parties).encode()).hexdigest()[:12]


def rapport(notes: dict[str, list[dict]], verite: dict[str, dict]) -> dict:
    toutes = [n for essais in notes.values() for n in essais]
    reponses = [ok for n in toutes for ok in n["correct"].values()]
    entrees = [e for n in toutes for e in n["entrees"]]
    tronques = sum(n.get("tronques", 0) for n in toutes)
    par_longueur = defaultdict(list)
    for fil, essais in notes.items():
        par_longueur[verite[fil]["longueur"]] += [ok for n in essais for ok in n["correct"].values()]
    return {
        "metriques": {
            "exactitude": sum(reponses) / len(reponses),
            "dossiers_parfaits": sum(all(n["correct"].values()) for n in toutes) / len(toutes),
            "dans_budget": sum(e <= BUDGET for e in entrees) / len(entrees) if entrees else 0.0,
            "appels_par_fil": sum(n["appels"] for n in toutes) / len(toutes),
            "tokens_par_fil": sum(n["tokens_entree"] + n["tokens_sortie"] for n in toutes) / len(toutes),
            "max_entree_appel": max(entrees) if entrees else 0,
            "latence_par_fil_s": sum(n["latence_ms"] for n in toutes) / len(toutes) / 1000,
            "echecs": sum(bool(n["erreur"]) for n in toutes) / len(toutes),
            "appels_tronques": tronques,
        },
        "par_question": {q: sum(n["correct"][q] for n in toutes) / len(toutes) for q in QUESTIONS},
        "par_longueur": {str(k): sum(v) / len(v) for k, v in sorted(par_longueur.items())},
        "fils": {fil: essais for fil, essais in notes.items()},
    }


def afficher(rap: dict, verite: dict[str, dict]) -> None:
    for k, v in rap["metriques"].items():
        print(f"  {k:<22}{v:.3f}" if isinstance(v, float) and v < 10 else f"  {k:<22}{v:.0f}")
    print("\nExactitude par longueur de fil (messages)")
    print("  " + "   ".join(f"{k} : {v:.2f}" for k, v in rap["par_longueur"].items()))
    print("\nExactitude par question")
    for q, (cle, _, texte) in QUESTIONS.items():
        print(f"  {q:<4}{rap['par_question'][q]:.2f}  {texte[:85]}")
    print("\nRéponses fausses (premier essai)")
    for fil, essais in rap["fils"].items():
        n = essais[0]
        faux = [q for q, ok in n["correct"].items() if not ok]
        if n["erreur"]:
            print(f"  {fil} : {n['erreur'][:150]}")
        for q in faux:
            cle = QUESTIONS[q][0]
            print(f"  {fil} {q:<4} attendu {verite[fil][cle]!s:<22} obtenu {str(n['reponses'].get(q))[:60]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("strategie", choices=["brut", "nettoye", "notes", "a_la_demande", "gestionnaire"])
    ap.add_argument("--notes", default="notes_v1", help="gabarit de fiche pour la stratégie notes : prompts/<nom>.md")
    ap.add_argument("--bloc", type=int, default=8, help="messages par bloc pour la stratégie notes")
    ap.add_argument("--garder", type=int, default=3, help="résultats d'outils gardés par l'agent à la demande")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test"])
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--paralleles", type=int, default=1)
    ap.add_argument("--fils", help="seulement ces fils du jeu, par exemple F03,F04 (rapport à part)")
    args = ap.parse_args()

    modele, verite = depuis_env(args.fournisseur), faits()
    if hasattr(modele, "client"):   # un modèle local peut mettre plusieurs minutes à lire et écrire une fiche
        modele.client = httpx.Client(timeout=900)
    lancer = {"brut": lambda m: par_brut(modele, m), "nettoye": lambda m: par_nettoye(modele, m),
              "notes": lambda m: par_notes(modele, m, charger_prompt(args.notes), args.bloc),
              "a_la_demande": lambda m: par_a_la_demande(modele, m, args.garder),
              "gestionnaire": lambda m: traiter(modele, m)}[args.strategie]
    emp = empreinte(args.strategie, args)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier_cache = DOSSIER / "cache.jsonl"
    cache = {}
    if fichier_cache.exists():
        for ligne in fichier_cache.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e["note"]
    verrou = threading.Lock()

    def un_essai(fil: str, essai: int) -> tuple[str, dict]:
        cle = f"{args.strategie}|{emp}|{modele.modele}|{fil}|{essai}"
        if cle in cache:
            return fil, cache[cle]
        try:
            res = lancer(charger(fil))
        except httpx.HTTPError as e:   # serveur injoignable ou trop lent : un échec, jamais mis en cache
            print(f"  {fil} essai {essai + 1} : échec ({type(e).__name__})", flush=True)
            return fil, {"tronques": 0, "correct": noter(verite[fil], None), "reponses": {}, "appels": 0,
                         "tokens_entree": 0, "tokens_sortie": 0, "entrees": [], "latence_ms": 0,
                         "erreur": type(e).__name__, "detail": ""}
        tronques = sum(e < 0.6 * c / CARACTERES_PAR_TOKEN for e, c in zip(res.entrees, res.caracteres) if c)
        note = {"tronques": tronques, "correct": noter(verite[fil], res.reponses), "reponses": res.reponses.model_dump() if res.reponses else {},
                "appels": res.appels, "tokens_entree": res.tokens_entree, "tokens_sortie": res.tokens_sortie,
                "entrees": res.entrees, "latence_ms": round(res.latence_ms), "erreur": res.erreur, "detail": res.detail[:4000]}
        print(f"  {fil} ({verite[fil]['longueur']} messages) essai {essai + 1} : {sum(note['correct'].values())}/10, "
              f"{res.appels} appels, {res.tokens_entree} tokens d'entrée (max {max(res.entrees, default=0)} par appel), "
              f"{res.latence_ms / 1000:.0f} s{' · ' + res.erreur[:80] if res.erreur else ''}"
              f"{f' · {tronques} appel(s) TRONQUÉ(S)' if tronques else ''}", flush=True)
        if res.erreur and res.reponses is None:   # panne ou sortie illisible : jamais mise en cache
            return fil, note
        with verrou:
            cache[cle] = note
            with fichier_cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        return fil, note

    notes: dict[str, list[dict]] = defaultdict(list)
    with ThreadPoolExecutor(args.paralleles) as pool:
        choix = [f for f in JEUX[args.jeu] if not args.fils or f in args.fils.split(",")]
        for fil, note in pool.map(lambda t: un_essai(*t), [(f, k) for f in choix for k in range(args.essais)]):
            notes[fil].append(note)
    rap = rapport(dict(notes), verite)
    rap["contexte"] = {"prompt": args.strategie, "strategie": args.strategie, "empreinte": emp,
                       "notes": args.notes if args.strategie == "notes" else None, "bloc": args.bloc,
                       "budget": BUDGET, "fournisseur": args.fournisseur, "modele": modele.modele, "jeu": args.jeu,
                       "essais": args.essais, "date": datetime.now().isoformat(timespec="seconds")}
    suffixe = f"{args.jeu}-{args.fils.replace(',', '-')}" if args.fils else args.jeu
    (DOSSIER / f"rapport-{args.strategie}-{suffixe}.json").write_text(json.dumps(rap, ensure_ascii=False, indent=2),
                                                                       encoding="utf-8")
    print(f"\nStratégie {args.strategie} ({emp}), {modele.modele}, jeu {args.jeu} : {len(notes)} fils × {args.essais}, "
          f"budget {BUDGET} tokens par appel")
    afficher(rap, verite)
    if rap["metriques"]["appels_tronques"]:
        print(f"\nAttention : {rap['metriques']['appels_tronques']} appel(s) tronqué(s) : les tokens comptés sont bien "
              "inférieurs à la taille du prompt. Le contexte du modèle est trop petit : lance sonder_contexte.py.")


if __name__ == "__main__":
    main()
