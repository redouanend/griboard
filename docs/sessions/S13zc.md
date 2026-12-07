# Session S13zc — Fin de S13zb : test du plan qui s'adapte, tableau annexe, questions après la fin

**Bloc F.** Branche : `s13zc-lecon` (partir de `main` à jour : S13zb est fusionnée). Budget : moins de 140k tokens. **Aucune dépense** dans les tests. Points **dans l'ordre** ; s'arrêter proprement si le budget manque, et noter le reste dans `docs/ETAT.md`. **Ne pas grossir** : ce prompt est la liste complète.

## Contexte
S13zb a fait les points 0 et 1 : limite du prompt à 12 000 jetons ; le plan suit la demande au mot près ; une intervention réécrit la suite du plan, les lignes inutiles du « Au programme » sont barrées et les nouvelles écrites dessous. Voir `docs/ETAT.md`, « Reste de S13zb ».

## À faire
1. **e2e du plan qui s'adapte** (reste du point 1 de S13zb) : leçon simulée « somme d'une suite géométrique à partir de U_0 », puis l'élève dit « non, à partir de U_p » → lignes barrées, nouvelles lignes, phrase du tuteur, étape suivante conforme, étape préparée d'avance jetée.
2. **Tableau annexe** :
   - en l'ouvrant après une question, il y a d'abord un **grand fond noir sur tout l'écran**, puis le bon tableau : la page et l'assombrissement doivent apparaître **ensemble**, sans écran noir ;
   - **plus grand** : la fenêtre est un peu petite, viser ≈ 85 % de l'écran sur ordinateur ;
   - **une question posée à la fin d'une page annexe ne fait rien** : la faire passer par l'intervention comme ailleurs, avec un test ;
   - **« On reprend ? »** : le compte à rebours de 5 s **s'annule dès que l'élève écrit** (une touche dans la barre) ou commence à parler.
3. **Questions après la fin de la leçon** : quand le tableau est fini, on ne peut plus poser de question. Il faut pouvoir le faire, par la voix ou par écrit, avec une réponse orale ou au tableau annexe, comme pendant la leçon. Test e2e.
4. Réparer le test rouge « hover a block… Exemple » de `lecon-nouvelle.spec.ts` (déjà rouge sur `main`).

## À lire
- `CLAUDE.md` (déjà chargé), `docs/ETAT.md` (« Reste de S13zb »).
- Par grep : la page annexe, `resume-ask.ts`, la fin de leçon dans `LessonScreen.tsx`.

## Fin
- Compléter la section « Après S13zb » de `ACTIONS_REDOUANE.md` :
  - une page annexe : sa taille, pas d'écran noir, une question posée à la fin, une saisie pendant « On reprend ? » ;
  - une question après la fin de la leçon.
- Tests unitaires, Vitest, Playwright des pages touchées, un fichier à la fois. CI verte.

**Hors périmètre** : le micro, S13z2, S13k, R1, S14.

## Fin de session
Comme dans `CLAUDE.md` : `docs/ETAT.md` (prochaine session : S13z2), entrée dans `docs/JOURNAL.md`, résumé final au format fixe.
