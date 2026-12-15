# R43 — Le verdict s'affiche toujours, le plan suit un ordre logique, les numéros sont ceux du programme

Branche `s-r43-verdict`. Lis `docs/ETAT.md` (en-tête, entrées R39, Q8 et Q11), puis `docs/retours/essai-1512/RETOURS-CLAUDE.md` (points 3, 5, 6 et 7). Pour le reste, cherche avec grep.

## Constats (essai de Claude, 15/12, exercice « chute libre 45 m », Terminale, « Je participe »)
1. **Pas de verdict ni de solution après une bonne réponse tapée.** C'était le cas aux étapes 3 et 5. La caméra est partie aussitôt vers « Au programme » (R39), puis la leçon a attendu. La carte de la question n'a jamais affiché « Bonne réponse » ni la valeur attendue. Pour une réponse par choix, en revanche, le verdict s'affiche bien. Pistes : l'ordre entre le temps de verdict et le passage d'étape, ou un verdict qui n'est jamais écrit pour une réponse libre.
2. **Le plan de l'exercice est dans le désordre.** Il demande « Temps de chute » (étape 3) avant « Méthode : quelle équation ? » (étape 4) et avant « Calcul du temps » (étape 5). Et y(t) est écrit dès l'étape 2.
3. **Numérotation.** Le modèle reprend les « 1) » et « 2) » des sous-questions de l'énoncé dans les titres. On obtient au tableau « 1) À ton avis… » à l'étape 2, et au programme « 3. 1) Temps de chute ».
4. **Sous-titre** : « Étape suivante : 1) À ton avis, on fait quoi ?. » (double ponctuation).

## À faire
1. **Verdict.** Reproduire le cas en test : une réponse libre juste, puis le passage d'étape. Après toute réponse, juste ou fausse, tapée ou par choix, il faut voir le verdict sur la carte **et** la valeur ou la solution attendue au tableau, **avant** que la caméra parte vers « Au programme ». Prévoir une courte pause lisible.
2. **Ordre du plan**, côté API, en contrôle déterministe si possible. Dans un exercice, une étape qui demande ou annonce un résultat final ne vient pas avant les étapes de méthode et de calcul qui y mènent. Une formule n'est écrite qu'à l'étape qui l'établit ou après. Sinon, refus et réécriture du plan (un seul essai, comme Q8). Ajouter aussi la consigne dans le prompt du plan.
3. **Numéros.** Retirer, en code, les préfixes de liste (« 1) », « a. », « 2- »…) des titres d'étapes et de passages. Seul le numéro du programme s'affiche.
4. **Ponctuation.** Ne pas ajouter de « . » après « ? », « ! », « : » ou « … ». Écrire une fonction unique, testée.

## Tests
- Le cas reproduit du verdict.
- Un plan désordonné est refusé.
- Les préfixes sont retirés.
- Le cas « ?. ».

Lancer pytest (`-n 2`), tsc, Vitest, et les e2e touchés un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
