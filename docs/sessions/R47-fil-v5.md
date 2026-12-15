# R47 — Corrections de la relecture V5 dans `fil.py` : étape d'avance, plan de la notion, refus doux

Branche `s-r47-fil`. Lis `docs/revue/V5-relecture-1512.md` (points 1, 2, 5 et 6), puis les preuves `docs/revue/v5-preuves/test_v5_race.py` et `test_v5_plan_notion.py`, puis les entrées R42, R45, Q12 et R43 de `docs/ETAT.md`. `fil.py` a été découpé par N1a : cherche avec grep.

## À faire
1. **Point 1 : l'étape d'avance est validée contre un tableau coupé.** Quand une étape est écrite d'avance, elle reçoit une copie figée des étapes au moment où sa tâche est créée. Si l'étape en cours est coupée ensuite (« je comprends pas », mini-étape), l'étape écrite d'avance est jetée et réécrite, ou bien validée contre le bon état. Choisis ce qui coûte le moins d'appels et justifie-le. La preuve `test_v5_race.py` devient un vrai test, qui doit passer.
2. **Point 2 : le plan de la notion (Sonnet, Q7) est perdu après un refus doux** de l'en-tête (Q11, Q12 ou R43). Il faut fusionner le plan de la notion aussi après `_fix_header`, et faire le contrôle Q12 sur le plan fusionné. La preuve `test_v5_plan_notion.py` devient un vrai test.
3. **Point 5 : le refus doux retarde le départ.**
   - Garder de côté l'en-tête valide. Si l'appel de correction échoue (erreur ou JSON illisible), utiliser cet en-tête avec les derniers recours sans appel, au lieu de relancer tout le départ.
   - Publier en flux le premier temps de l'étape 1 même pendant la correction, si l'étape 1 n'est pas touchée par le refus.
   - Corriger le message de correction : il dit « même plan, rien d'autre de changé » alors que Q12 demande de changer des `kind`.
4. **Point 6 : coût des étapes jetées.**
   - Compter dans le journal de la leçon les étapes écrites d'avance puis jetées, avec leur cause.
   - Ne demander la voix d'une étape écrite d'avance qu'une fois l'étape entière reçue. Pas de voix pour une étape qui sera peut-être jetée.
5. **Petit bonus** (R46) : « 5 mille » doit se lire 5000, pas 5 avec l'unité « 1000 ». Ajouter un test.

## Tests
Un test par point. Lancer pytest (`-n 2`), puis tsc et Vitest si le site change. CI verte. Fin de session selon CLAUDE.md.
