"""Combien de tokens ton modèle lit-il vraiment ? Fourni.

    uv run python modules/m06-context-engineering/lab/sonder_contexte.py --fournisseur open_weights

Envoie des prompts de plus en plus longs, avec un mot de passe tout au début et la question à la
fin. Si le modèle ne retrouve plus le mot de passe et que les tokens comptés plafonnent, le prompt
a été tronqué : le début a disparu, sans aucune erreur.
"""
from __future__ import annotations

import argparse

import _chemins  # noqa: F401
from fil import CARACTERES_PAR_TOKEN, en_texte, fil_nettoye
from llm import depuis_env

from brenor.fils import charger

MOT = "ORME-4417"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fournisseur", default="anthropic", choices=["anthropic", "openai", "open_weights"])
    ap.add_argument("--tailles", default="1000,3000,6000,10000,20000", help="tailles visées, en tokens estimés")
    args = ap.parse_args()
    modele = depuis_env(args.fournisseur)
    remplissage = en_texte(fil_nettoye(charger("F04"))) * 6
    print(f"{modele.modele} : mot de passe en tête du prompt, question à la fin\n")
    print(f"  {'visé':>8}{'estimé':>9}{'compté':>9}   retrouvé")
    ratios = []
    for taille in map(int, args.tailles.split(",")):
        corps = remplissage[:max(0, int(taille * CARACTERES_PAR_TOKEN) - 300)]
        prompt = (f"Le mot de passe du dossier est {MOT}. Retiens-le.\n\n{corps}\n\n"
                  "Question : quel est le mot de passe du dossier, donné tout au début ? Réponds par le mot de passe seul.")
        estime = round(len(prompt) / CARACTERES_PAR_TOKEN)
        try:
            r = modele.completer([{"role": "user", "content": prompt}], max_tokens=20, temperature=0)
        except Exception as e:  # noqa: BLE001  (un serveur local peut tomber sur un prompt trop gros)
            print(f"  {taille:>8}{estime:>9}{'—':>9}   erreur : {type(e).__name__} ; on s'arrête là")
            break
        compte = r.tokens_entree + r.tokens_cache_lus
        trouve = MOT in r.texte
        if trouve:
            ratios.append(len(prompt) / compte)
        alerte = "   ← tronqué" if compte < 0.6 * estime or not trouve else ""
        print(f"  {taille:>8}{estime:>9}{compte:>9}   {'oui' if trouve else 'non'}{alerte}")
    if ratios:
        print(f"\nCaractères par token mesurés sur ce texte : {sum(ratios) / len(ratios):.2f} "
              f"(estimer_tokens suppose {CARACTERES_PAR_TOKEN}).")
    print("\nSi « compté » plafonne bien en dessous d'« estimé », le contexte du modèle est trop petit : avec Ollama, "
          "crée une variante à 8 192 tokens par un Modelfile (README du module 00), puis relance.")


if __name__ == "__main__":
    main()
