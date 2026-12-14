# R39 — Entre deux étapes, la caméra va parfois sur le graphique au lieu du « Au programme »

Branche `s-r39-zoom`. Lis `docs/ETAT.md` (en-tête seulement). Code concerné : `web/src/lib/lesson/transitions.ts` (le passage par le programme : caméra sur « Au programme », coche, puis retour), `web/src/lib/board/camera.ts`, `web/src/lib/board/usePlayer.ts`, `web/src/lib/board/state.ts`.

## Constat (essai de Redouane, 14/12 18 h 50)
« Mauvais zoom : des fois, ça zoome sur le graphique au lieu du programme », **entre deux étapes**, au moment où la caméra doit montrer le « Au programme » pour cocher l'étape finie. Redouane ne sait pas dans quel cas exact. Les leçons ont maintenant des figures animées et des courbes liées au temps (M2, M3), et des étapes qui reprennent une figure plus haut.

## Hypothèses à vérifier (dans l'ordre)
1. Une **animation encore en cours** (`animate` ou `clock` sur une courbe liée) ou un temps encore actif reprend la caméra pendant le passage. La caméra « suit » ce qui bouge et ignore la cible du programme.
2. La cible du passage est calculée **avant** que l'étape suivante soit prête. Avec le flux F1 et les reprises de M2, M3, Q8 et Q10, une étape refusée puis réécrite arrive tard. Le passage prend alors la vue de la première figure, ou celle du prochain temps, au lieu du programme.
3. Le « Au programme » est dans une **marge masquée** ou hors du cadre, quand la figure est grande ou que la mise en page est `cahier` avec une figure à droite. La caméra se rabat alors sur la figure.
4. Le passage est **sauté** (par exemple quand l'étape d'après est une question ou une mini-étape), et c'est la vue du temps suivant qu'on voit.

## À faire
- Reproduis le bug par un test (Vitest sur la chronologie de la caméra, ou e2e sur une leçon simulée avec une figure animée et un passage d'étape).
- Corrige la cause. **Pendant le passage, la cible de la caméra est le programme et rien ne la reprend.** Une animation en cours continue de se dessiner, mais ne déplace pas la caméra.
- Si aucune hypothèse ne reproduit le bug, ajoute un journal côté site (`?dev=1`) qui note à chaque passage la cible voulue, la cible prise et ce qui l'a changée. Explique dans ETAT comment Redouane envoie ce journal au prochain essai.

## Tests
Test du cas reproduit ; l'e2e `lecon-cone`, puis `r27-retour` et `s13zf` s'ils touchent le passage, un fichier à la fois. `tsc`, Vitest, et pytest si l'API change. CI verte. Fin de session selon CLAUDE.md.
