# Revue R2 — « Rien ne joue contre nous » (branche `r2-revue`, rapport seulement)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres), `docs/revue/R1.md` (ancienne revue, pour le format), `docs/DECISIONS.md` (titres puis les sections des 11 et 12/12), `docs/retours/essai-1212/RETOURS.md` et `RETOURS-6h.md`.

Relis **tout le produit** (API et site), par grep et lectures ciblées, pour trouver ce qui **joue contre nous** aujourd'hui. Pas de changement de code : un rapport `docs/revue/R2.md`, court et classé par gravité, avec fichier:ligne et une correction proposée (et le nom de session suggéré) pour chaque point.

À chercher en priorité :
1. **Règles qui se contredisent** : prompts (départ, fil, intervention, Gribou, mini-étape) entre eux et avec les contrôles du code (validate, check, controls P3, judge/demandes/referent/coherence, T4, R16…) ; une consigne que le prompt demande et qu'un contrôle refuse, ou l'inverse.
2. **Comportements qui se marchent dessus dans le navigateur** : file audio et voix (tuteur, Gribou, accusés F1, réactions R31, relances), micro et main levée, pause et carte « Petite pause », caméra et menus, retour d'étape (R27) contre reprise de question, fin de leçon (A3, R28). Lister les minuteurs et les états qui peuvent rester bloqués.
3. **Vieux comportements encore actifs** : code qui ne sert plus mais tourne encore (ex. ancien pas-à-pas, anciens chemins d'intervention, anciennes zones avant T4), réglages `.env` morts ou contradictoires, phrases en cache jamais utilisées.
4. **Ce qui ralentit pour rien** : appels en série qui pourraient être parallèles, redemandes évitables, préchargements inutiles.
5. **Ce qui coûte pour rien** : appels de modèle ou de voix inutiles.
6. **Sécurité et vie privée** : rappels rapides seulement (R1 a déjà couvert l'essentiel) ; signaler tout nouveau trou.

Note : des sessions R32 (site, voix coupée), STT1 (micro) et V2 (API, parole d'abord) sont en cours sur d'autres branches ; signale ce qui les concerne, sans refaire leur travail. Lance pytest, Vitest, ruff et eslint pour l'état de base (pas Playwright). Aucun appel réel. Ne lis jamais le `.env`. Pousse la branche sans PR ni fusion. Résumé final au format de `CLAUDE.md` avec les 5 points les plus graves.
