# AG6 — Bascule pour tous, puis retrait de l'ancien chemin

Lis `docs/ETAT.md` (AG0 à AG5), le dernier rapport du banc réel, et `docs/revue/AG0-audit.md` §§ 4.3, 5. Branche `s-ag6-bascule`.

**Ne commence que si Redouane a validé l'agent en essai réel** (sinon : arrête-toi et dis-le).

## À faire
1. `TUTEUR_AGENT=1` documenté (`.env.example`, `DEPLOIEMENT.md`) ; tout compte passe par l'agent.
2. Après la période décidée par Redouane (question 9) : suppression de l'ancien chemin (chemins décision et parole, ordres regex hors raccourcis, aiguillage « À toi », règles de reprise du site, `ECHANGES_MAX`) et des tests listés dans l'audit § 5 ; `banc_interventions` remplacé par le banc de l'agent.
3. `docs/SPEC.md` mis à jour (ce que voit l'élève, coûts).

## Tests
Suite pytest et Vitest entières, jeu court e2e, e2e `agent-*` ; banc simulé 12/12.
