# A3 — Glisser un document n'importe où sur l'accueil (branche `a3-glisser`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres seulement). Aujourd'hui, le dépôt d'un fichier ne marche que sur le cadre de la demande (`web/src/components/home/HomeForm.tsx`, `onDrop` → `takeFile`). Demande de Redouane (12/12 18 h 14) : **comme sur Claude, un document glissé n'importe où sur la page d'accueil est pris**.

Décisions :
- **Accueil seulement** (pas pendant une leçon ni dans « Mon cours »).
- Pendant le glisser : **voile léger sur toute la page + cadre en pointillés + « Dépose ton document ici »** ; il disparaît si le fichier sort de la fenêtre ou si on appuie sur Échap.
- Le fichier déposé fait **exactement** ce que fait le bouton « Fichier » (`takeFile` : mêmes types acceptés, même taille max, mêmes messages d'erreur) ; un 2e fichier remplace le 1er comme aujourd'hui ; un glisser de texte ou d'un lien (pas un fichier) n'ouvre pas le voile.
- Ne réagit pas aux glisser internes à la page (étagère « Mes tableaux », etc.) : seulement `dataTransfer.types` contenant `Files`. Compteur d'entrées/sorties (`dragenter`/`dragleave`) pour éviter le clignotement.
- Accessibilité : le voile a `role="presentation"`, le texte est annoncé (`aria-live`). Textes en français, sans « parcours », « programme », « carnet ».

Ajout (décision de Redouane, 12/12 18 h 29) : **retirer de l'accueil la phrase sous la barre de demande** « Le mode s'allume tout seul pendant que tu écris ; un clic le change. » (texte, styles devenus inutiles, tests et e2e qui la cherchent) : la bulle du mode qui s'allume suffit.

Tests : Vitest (types de glisser, compteur), e2e un fichier à la fois (build de production, ports 3671/8671) : nouveau cas dans `s14-accueil` (glisser un PDF sur le titre → demande prête), `entree-photo`. Aucun appel réel. Ne touche pas `LessonScreen`, `LiveLoader`, `speech.ts` (V3 et R33 en cours). CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
