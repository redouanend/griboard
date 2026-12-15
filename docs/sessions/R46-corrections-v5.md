# R46 — Corrections de la relecture V5, partie hors `fil.py` (titres, ordre du plan, reprise après le verdict)

Branche `s-r46-v5`. Lis `docs/revue/V5-relecture-1512.md` (points 4, 9 et 10, plus les mineurs qui touchent ces fichiers), et les preuves dans `docs/revue/v5-preuves/` (`t_titres.py`, `t_ordre.py`).

**Ne touche pas à `api/app/generation/fil.py`** : N1a est en train de le découper. Ses points 1, 2 et 5 viendront dans une session suivante.

## À faire
1. **Point 4, `titres.py` et `titres.ts`.** `unprefixed` mange le début de vrais titres. Exemples : « 30° et 60° », « x - 3 = 0 », « 10 - 3x = 1 ».
   - Un préfixe n'est retiré que s'il est suivi d'un espace **puis d'une lettre**.
   - Jamais si le titre contient « = », jamais pour un nombre suivi de « ° », « % » ou d'une unité.
   - Garder les jumeaux Python et TypeScript identiques, avec un fichier de cas commun.
   - Transformer `t_titres.py` en tests.
2. **Point 10, `ordre.py`.** Les faux refus : ajouter à `_METHOD` « la formule », « la loi », « l'équation », « la relation », « le théorème ».
   - Transformer `t_ordre.py` en tests.
   - Mesurer de nouveau sur les 39 plans archivés : aucun faux refus.
3. **Point 9, `answer-flow.ts` et `LiveLoader.tsx`.** La reprise d'une réponse fausse doit être demandée **dès le verdict final**, pas après les 2,5 s d'affichage. Les 2,5 s servent à cacher l'attente.
   - Le test vérifie que l'appel part avant la fin de la pause de lecture.
4. Les points mineurs du rapport qui portent sur ces fichiers, ou sur `propres.py`, `cadrage.ts` et la lecture des montants (« 5 cents ») : les corriger s'ils sont petits et sûrs. Sinon, les noter dans « Reste de R46 ».

## Tests
Un test par point. Lancer pytest (`-n 2`), tsc et Vitest, puis l'e2e `reponses`, seul. CI verte. Fin de session selon CLAUDE.md.
