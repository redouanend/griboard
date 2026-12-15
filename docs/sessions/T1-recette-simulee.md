# T1 — Recette simulée de bout en bout : les défauts de l'essai du 15/12 ne doivent plus revenir

Branche `s-t1-recette`. Lis `docs/ETAT.md` (en-tête), puis `docs/retours/essai-1512/RETOURS-CLAUDE.md` (les 12 points).

## But
Un test de recette **sans appel payant** qui rejoue des leçons entières en direct, avec un modèle simulé (mock) qui renvoie volontairement des défauts. Il vérifie que la chaîne entière (API puis lecteur) les corrige ou les refuse. Il doit tourner en CI en moins de 2 min.

## À faire
1. **Deux leçons rejouées** de bout en bout par l'API en mode « fil », avec un faux modèle qui renvoie des réponses écrites d'avance :
   - **l'exercice de chute libre de l'essai**. Le premier plan est dans le désordre, les titres ont des « 1) », une balle est en double et l'axe s'arrête à 3 s ;
   - **la notion de la circulation du sang en 5e**, en « Je participe ». Le plan n'a pas d'arrêts, une case est vide, un trait est orphelin, et la figure de l'étape 1 n'a qu'un seul objet.
2. **Vérifier chaque correctif fusionné** (R41, R42, R43, M5, Q12) avec des invariants sur le scénario final :
   - l'ordre du plan ;
   - les titres sans préfixe ;
   - pas de « ?. » ;
   - un verdict pour chaque question ;
   - pas de doublon animé ;
   - pas de case vide ;
   - une question au plus tard à l'étape 2 en « Je participe » ;
   - une animation d'au moins 3 s ;
   - l'étape N+1 demandée dès le début de l'étape N.
3. **Compter les appels au faux modèle** et échouer au-delà d'un plafond : un refus en boucle coûterait de l'argent.
4. **Un e2e Playwright** (un seul fichier, `e2e/t1-recette.spec.ts`) sur la notion simulée, en build de production. Il vérifie :
   - le tampon de verdict après une réponse tapée ;
   - que la caméra ne coupe pas le texte ;
   - qu'aucune attente « Je prépare la suite » ne dépasse 1 s.
5. **Documenter** dans `docs/recette/` comment ajouter un nouveau cas à partir d'un retour d'essai. Le but : chaque défaut vu par Redouane devient un cas de ce test.

Si un invariant échoue, note-le dans `docs/ETAT.md` (« Trouvé par T1 »). Corrige-le seulement si le correctif est petit et sûr. Sinon, marque le test `xfail` en expliquant pourquoi.

D'autres sessions tournent en même temps : R44 (`vars.ts`, `slips.py`), R45 (réparation du JSON, `rappels.py`, « Je ne sais pas ») et N1a (découpe de `fil.py`). Évite d'éditer ces fichiers.

## Tests
Lance pytest (`-n 2`), tsc, Vitest, puis l'e2e `t1-recette` seul. La CI doit être verte. Fin de session selon CLAUDE.md.
