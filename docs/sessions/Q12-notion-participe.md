# Q12 — En « Je participe », une notion fait chercher l'élève régulièrement

Branche `s-q12-notion`. Lis `docs/ETAT.md` (en-tête, entrées Q9 et Q11), puis `docs/retours/essai-1512/RETOURS-CLAUDE.md` (point 12). Cherche avec grep les arrêts (`arrets`, `guide`, `participe`) dans l'API.

## Constat (essai de Claude, 15/12, notion « La circulation du sang (5e) », mode « Je participe »)
Pendant 4 étapes, **aucune question** n'a été posée à l'élève. Le tuteur a seulement expliqué.

## À faire
1. Trouver pourquoi : le plan d'une notion ne prévoit-il pas d'arrêts ? Le contrôle des arrêts ne s'applique-t-il qu'aux exercices ?
2. **Règle**, en « Je participe » pour une notion :
   - au moins une question toutes les 2 étapes ;
   - la première question au plus tard à l'étape 2 ;
   - des questions courtes et adaptées au niveau, par exemple prédire, choisir, ou compléter un schéma.

   Contrôle déterministe sur le plan, avec refus et une réécriture. En « J'écoute », rien ne change.
3. Vérifier que les exercices ne changent pas.

## Tests
- Un plan de notion sans arrêt est refusé en « Je participe » et accepté en « J'écoute ».
- Un plan d'exercice ne change pas.

Lancer pytest (`-n 2`) et les tests web si le web change. CI verte. Fin de session selon CLAUDE.md.
