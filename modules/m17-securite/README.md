# M17 · Sécurité des agents

Partie F (Production) · 5 h

> Statut : à rédiger. Ce fichier contient le plan validé du module.

## Objectif

Rendre l'agent robuste aux attaques par l'architecture, pas par le prompt.

## Notions

- Injection de prompt directe et indirecte
- Lethal trifecta : données privées, contenu non fiable, canal de sortie
- Contenir par l'environnement d'abord, orienter par le modèle ensuite
- Une liste de domaines autorisés est une capacité, pas un filtre
- Secrets hors de portée de l'agent : coffre-fort et proxy
- Inspection des résultats d'outils, empoisonnement de serveurs MCP
- Patterns sûrs : plan-then-execute, dual LLM, CaMeL
- OWASP Top 10 for Agentic Applications 2026

## Lab

Red teaming de Relais : e-mail piégé, fausse facture avec changement de RIB, pièce jointe malveillante. Correction par l'architecture, taux d'attaque mesuré.

## Livrable

Modèle de menace et tests de sécurité en CI.

## Critères de validation

- [ ] `uv run pytest modules/m17-securite/tests` passe
- [ ] `uv run python -m evals m17` atteint le seuil défini dans `evals/config.yaml`
- [ ] Quiz réussi (`quiz.yaml`)

## Lectures de référence

- [Anthropic, How we contain Claude across products (2026)](https://www.anthropic.com/research/how-we-contain-claude)
- [OWASP, Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/)
- Simon Willison, The lethal trifecta for AI agents (2025)
- Beurer-Kellner et al., Design Patterns for Securing LLM Agents against Prompt Injections (2025)
- Debenedetti et al., CaMeL (2025)
