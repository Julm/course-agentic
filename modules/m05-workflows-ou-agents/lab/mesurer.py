"""Mesure une architecture sur les 33 cas du module 04, avec la même notation. Fourni.

    uv run python modules/m05-workflows-ou-agents/lab/mesurer.py chaine --fournisseur open_weights --paralleles 1
    uv run python modules/m05-workflows-ou-agents/lab/mesurer.py routeur --fournisseur open_weights --jeu test --essais 3 --paralleles 1
    uv run python modules/m05-workflows-ou-agents/lab/comparer.py

La chaîne utilise ton prompt de tri du module 02 (--tri, tri_v2 par défaut) ; l'agent, ta consigne
du module 04 (--prompt, relais_v1 par défaut) et tes descriptions du module 03. Pour l'agent seul,
le rapport du module 04 suffit : comparer.py le reprend s'il n'y en a pas ici.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import _chemins  # noqa: F401  (labs des modules 01 à 04)
from architectures import entree_demande, entree_email, par_agent, par_chaine, par_routeur
from evaluer import afficher, charger_cas, noter, rapport  # l'évaluateur du module 04
from llm import depuis_env
from outils import definitions
from relais_v0 import charger_prompt
from relais_v1 import charger_systeme

from brenor.mailbox import charger

ICI = Path(__file__).resolve().parent
M04 = ICI.parents[1] / "m04-la-boucle-d-agent" / "lab"
DOSSIER = Path("runs/m05")


def entree(c: dict) -> dict:
    return entree_email(charger(c["email"])) if c["type"] == "email" else entree_demande(c["demande"])


def empreinte(archi: str, gabarit_tri: str, systeme: str, defs: list[dict]) -> str:
    """Tout ce qui fait le comportement de l'architecture : en changer une partie invalide le cache."""
    lire = lambda p: p.read_text(encoding="utf-8")
    parties = []
    if archi in ("chaine", "routeur"):
        parties += [gabarit_tri, lire(ICI / "chaine.py"), lire(ICI / "prompts" / "resume_v1.md")]
    if archi in ("agent", "routeur"):
        parties += [systeme, json.dumps(defs, sort_keys=True), lire(M04 / "boucle.py"), lire(M04 / "relais_v1.py")]
    if archi == "routeur":
        parties.append(lire(ICI / "routeur.py"))
    return hashlib.sha256("\n\x00".join(parties).encode()).hexdigest()[:12]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("architecture", choices=["chaine", "routeur", "agent"])
    ap.add_argument("--tri", default="tri_v2", help="prompt de tri du module 02")
    ap.add_argument("--prompt", default="relais_v1", help="consigne de l'agent, module 04")
    ap.add_argument("--descriptions", default="v2", help="descriptions d'outils du module 03")
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--jeu", default="dev", choices=["dev", "test", "tous"])
    ap.add_argument("--essais", type=int, default=1)
    ap.add_argument("--paralleles", type=int, default=4)
    ap.add_argument("--cas", help="seulement ces cas, par exemple e0052,d01 (rapport à part)")
    args = ap.parse_args()

    modele = depuis_env(args.fournisseur)
    gabarit_tri = charger_prompt(args.tri) if args.architecture != "agent" else ""
    systeme = charger_systeme(args.prompt) if args.architecture != "chaine" else ""
    defs = definitions(args.descriptions) if args.architecture != "chaine" else []
    emp = empreinte(args.architecture, gabarit_tri, systeme, defs)
    tous = {c["id"]: c for c in charger_cas()}
    choix = [tous[i] for i in args.cas.split(",") if i in tous] if args.cas else charger_cas(args.jeu)
    if not choix:
        raise SystemExit(f"Aucun cas parmi : {args.cas}")

    def lancer(e: dict):
        if args.architecture == "chaine":
            return par_chaine(modele, e, gabarit_tri)
        if args.architecture == "agent":
            return par_agent(modele, e, systeme, args.descriptions)
        return par_routeur(modele, e, gabarit_tri, systeme, args.descriptions)

    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier_cache = DOSSIER / "cache.jsonl"
    cache = {}
    if fichier_cache.exists():
        for ligne in fichier_cache.read_text(encoding="utf-8").splitlines():
            e = json.loads(ligne)
            cache[e["cle"]] = e["note"]
    verrou = threading.Lock()

    def un_essai(c: dict, essai: int) -> tuple[str, dict]:
        e = entree(c)
        cle = (f"{args.architecture}|{emp}|{modele.modele}|{c['id']}|"
               f"{hashlib.sha256(e['consigne'].encode()).hexdigest()[:8]}|{essai}")
        if cle in cache:
            return c["id"], cache[cle]
        sortie = lancer(e)
        note = noter(c, sortie.execution, sortie.taches) | {"route": sortie.architecture}
        if sortie.execution.erreur:   # panne ou sortie illisible : comptée comme un échec, jamais mise en cache
            print(f"  {c['id']} : {sortie.execution.arret} ({sortie.execution.erreur[:120]})")
            return c["id"], note
        with verrou:
            cache[cle] = note
            with fichier_cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"cle": cle, "note": note}, ensure_ascii=False) + "\n")
        print(f"  {c['id']} essai {essai + 1} : {'ok' if note['reussi'] else 'échec'} "
              f"({sortie.architecture}, {note['tours']} appels au modèle, {note['latence_ms'] / 1000:.1f} s)", flush=True)
        return c["id"], note

    notes: dict[str, list[dict]] = defaultdict(list)
    with ThreadPoolExecutor(args.paralleles) as pool:
        for ident, note in pool.map(lambda t: un_essai(*t), [(c, k) for c in choix for k in range(args.essais)]):
            notes[ident].append(note)
    rap = rapport(dict(notes), tous)
    rap["routes"] = dict(Counter(n["route"] for essais in notes.values() for n in essais))
    jeu = "cas" if args.cas else args.jeu
    rap["contexte"] = {"prompt": args.architecture, "architecture": args.architecture, "empreinte": emp,
                       "tri": args.tri if args.architecture != "agent" else None,
                       "consigne_agent": args.prompt if args.architecture != "chaine" else None,
                       "fournisseur": args.fournisseur, "modele": modele.modele, "jeu": jeu, "nb_cas": len(choix),
                       "essais": args.essais, "date": datetime.now().isoformat(timespec="seconds")}
    (DOSSIER / f"rapport-{args.architecture}-{jeu}.json").write_text(json.dumps(rap, ensure_ascii=False, indent=2),
                                                                     encoding="utf-8")
    print(f"\nArchitecture {args.architecture} ({emp}), {modele.modele}, "
          f"{'cas choisis' if args.cas else 'jeu ' + args.jeu} : {len(choix)} cas × {args.essais}")
    print("(tours_moyens : appels au modèle par cas)")
    afficher(rap, tous)
    if args.architecture == "routeur":
        print(f"\nRoutes : {', '.join(f'{k} {v}' for k, v in rap['routes'].items())}")


if __name__ == "__main__":
    main()
