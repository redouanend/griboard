# R41 — Une animation se voit en entier : la caméra reste sur la figure et la leçon attend sa fin

Branche `s-r41-anim`. Lis `docs/ETAT.md` (en-tête, entrées M2, M3 et R39), puis `web/src/lib/board/timing.ts`, `web/src/lib/board/camera.ts`, `web/src/lib/board/vars.ts` et `usePlayer.ts`.

## Constat (essai de Redouane, 15/12 12 h, leçon du cône en direct, tuteur Hugo ou Samuel)
« Quand l'eau augmente, il doit montrer le cône avant de continuer. Là, il enchaîne direct : on n'a même pas le temps de voir. »
L'animation (`animate` ou `clock` sur `t`, eau et courbe liées, M2 et M3) démarre, mais la caméra part vers la suite, ou bien le temps suivant commence avant que l'animation ait vraiment été vue.

## À faire
1. **Reproduire** dans un test Vitest sur la chronologie : prendre un scénario au fil avec un `animate` (par exemple `docs/recette/contenu/archives/visuel-2026-12-14/haiku-q11/visuel-cone.scenario.json`, ou l'exemple fait à la main `cone-cahier`), puis mesurer :
   - combien de temps la caméra reste sur la figure animée ;
   - quand le temps suivant commence, par rapport à la fin de l'animation.
   Comparer avec l'exemple fait à la main.
2. **Règle à appliquer** :
   - pendant une animation, la caméra cadre **toute la figure animée et sa courbe liée** ;
   - **le temps suivant ne commence qu'à la fin de l'animation**. La phrase dite pendant l'animation peut finir avant : on attend quand même la fin, plus une courte pause, environ 0,6 s ;
   - si l'animation est trop courte pour être vue, il faut lui donner une durée minimale lisible, environ 3 s : à fixer d'après l'exemple fait à la main ;
   - **un geste de l'élève** (passer, ou parler) **coupe l'attente**, comme aujourd'hui pour la voix.
3. Vérifier que R39 reste vrai : le passage entre deux étapes montre toujours « Au programme ».
4. Si la durée de l'animation vient du modèle et qu'elle est souvent trop courte, il faut **aussi** la corriger côté API : minimum à la validation, ou consigne dans le prompt. Noter ce qui est fait.

## Tests
- Le cas reproduit.
- L'exemple fait à la main reste inchangé ou meilleur.
- Le geste de l'élève coupe l'attente.
- Le zoom R39 tient toujours.

Lancer `tsc` et Vitest, puis les e2e `lecon-cone` et `animation`, un fichier à la fois. pytest si l'API change. CI verte. Fin de session selon CLAUDE.md.
