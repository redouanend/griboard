# Le lecteur du tableau (S04)

Le lecteur joue un scénario validé dans le navigateur, tableau par tableau, temps par temps. Code : `web/src/lib/board/` ; page de test : `/dev/lecteur`.

## Chemin d'un scénario

1. La page envoie le scénario à `POST /scenario/preparer` (même corps que `/scenario/valider`).
2. L'API renvoie le rapport du validateur (`ok`, `fixes`, `errors`), le scénario **corrigé**, la table des couleurs sombres (`dark`), la **mise en page résolue** (`layout`) et les métriques verticales des polices (`metrics`).
3. Le lecteur ne recalcule aucun rangement : il dessine aux positions données, avec les retours à la ligne donnés.

Un scénario refusé (`ok: false`) est quand même joué s'il est structurellement valide (utile pour voir le défaut) ; s'il ne l'est pas, `layout` vaut `null` et seul le rapport s'affiche.

## Mise en page résolue (`api/app/scenario/resolve.py`)

Calculée avec les règles mêmes du validateur (`layout.py`, `metrics.py`, `validate._Pass`) :
- `boards` : zones de chaque tableau ;
- `els[id]` pour chaque texte, formule, liste, encadré « À toi » (`ask:<étape>`), fiche et repère :
  - `box` `[x, y, w, h]` (marge de 4 px comprise), `px` (taille), `zone` ou `near` (`id`, `side`, `gap`) ;
  - texte : `lines` (`text` avec les `{{…}}` d'origine, `y`, `h`, `w`) ; liste : `indent`, `items` (puce ou numéro, lignes) ; formule : `tex` (boîte estimée) ;
  - encadré « À toi » : étiquette, lignes de l'énoncé, pastilles des choix (`x`, `y`, `w`, `h`, lignes) ;
  - fiche : position repliée (coin de la fiche, empilées de 14 px) et dépliée (560 px de large, en haut à droite, par-dessus le tableau), titre, lignes, place du croquis ;
  - repère : graduations (position et étiquette, mêmes pas « ronds » que `shapes.nice_ticks`) et ancres de `xlabel` / `ylabel`.

Les valeurs liées sont prises aux **valeurs « statiques »** des variables : valeur de départ, changée seulement par `set` (les animations arrivent en S05). Un texte ancré reçoit la boîte calculée à côté de son élément à ces valeurs ; `near` est gardé pour que S05 le fasse suivre un élément qui bouge.

## Rendu

- SVG `viewBox 0 0 1600 900`, mis à l'échelle du conteneur (ratio gardé). Fond clair #FAFAF7 ou sombre #1E232A selon l'appareil (bascule sur la page). En thème sombre, chaque couleur est prise dans la table `dark` si elle y est ; sans couleur, l'encre par défaut est #27323A (clair) ou #E6ECEE (sombre).
- Polices : les 4 fichiers de `api/app/assets/fonts/` copiés dans `web/public/fonts/` (licences OFL à côté), chargés en `@font-face` (`web/src/app/dev/lecteur/lecteur.css`) ; Shadows Into Light Two par défaut. La ligne de base est placée au milieu de la ligne calculée par le validateur, selon les métriques de la police choisie (`metrics.fonts`).
- Formules : MathJax 3 (paquet npm `mathjax-full`, aucun réseau), sortie SVG, paquets `base` + `ams` comme le calibrage. Le LaTeX vient du scénario validé (liste blanche de l'API). Les `{{…}}` dans une formule sont remplacés par leur valeur (virgule décimale entre accolades). Le lecteur ne s'exécute que dans le navigateur (pas de rendu serveur de la page).
- Expressions : port TypeScript de `expr.py` (`web/src/lib/scenario/expr.ts`), même grammaire, jamais `eval` ni `new Function`. Un test croise les deux : `uv run python -m app.scenario.fixtures` écrit `web/src/lib/scenario/__fixtures__/expr.json` (≈ 100 expressions, erreurs comprises, et 64 formats de valeurs vivantes) ; Vitest les rejoue ; pytest vérifie que le fichier est à jour.

## Rythme sans voix (`timing.ts`)

- Durée d'un temps (à vitesse 1) = nombre de caractères de la phrase ÷ **15 caractères par seconde** (environ 170 mots par minute), **1,5 s au moins**.
- Les actions du temps se partagent **85 %** de cette durée, dans l'ordre, au prorata de leur poids ; les 15 % restants font une courte pause avant le temps suivant.
- Poids : texte, formule, liste = 1 par tranche de 24 caractères (1 au moins) ; dessin = 1 ; repère = 1,5 ; groupe = 1 + 0,25 par élément ; fiche = 0,8 ; `fade` = 0,5 ; effacement = 0,4 ; surlignage = 0,6 ; `point`, `set`, `animate`, `clock` = 0 (instantané).
- Vitesse du lecteur : 0,5× à 2× (la page de test ajoute 10× pour les essais) ; elle divise toutes les durées.
- La phrase du temps s'affiche dans la bande du sous-titre (texte simple ; le karaoké arrive en S06).

Constantes réglables en tête de `web/src/lib/board/timing.ts` (`READING_CPS`, `MIN_BEAT`, `ACTIVE`).

## Tracé au feutre

- **Textes et formules** : révélés de gauche à droite par un masque, ligne après ligne (chaque ligne au prorata de sa largeur) ; la **pointe de feutre turquoise** (#0E8C96) avance au bout.
- **Dessins** : chaque trait est tracé avec `stroke-dasharray` / `stroke-dashoffset` (`pathLength = 1`), les parties d'un dessin l'une après l'autre au prorata de leur longueur ; la pointe suit le trait (`getPointAtLength`). Les surfaces se remplissent après le contour (les 20 derniers % du tracé). Un trait pointillé est révélé par un masque tracé. Repères : axes et flèches, puis graduations, puis étiquettes en fondu. Courbes : 128 points, coupées au cadre du repère.
- `fade: true` : apparition en fondu sur la durée de l'action. Effacement : fondu sur la durée de l'action. Surlignage : un rectangle translucide (jaune par défaut) qui passe de gauche à droite sous l'élément et reste.

## Étapes, questions, tableaux, fiches

- Une étape `question` : après ses temps, l'encadré « À toi » apparaît en fondu ; le lecteur attend. Un choix de QCM cliqué est corrigé localement (vert juste, rouge faux). « Montrer la solution » joue les temps de `solution` ; « Continuer » passe à l'étape suivante sans eux. L'encadré disparaît à la fin de l'étape ; les éléments d'une solution montrée restent.
- Une étape qui ouvre un tableau : le lecteur passe au tableau suivant (miniatures et pile : S06).
- Fiche collée : repliée dans le coin de la fiche ; dépliée automatiquement pendant le temps qui la dessine (si `open` est vrai), puis repliée ; un clic la déplie ou la replie.
- Contrôles : lecture / pause, temps précédent / suivant, recommencer, vitesse ; option « pause à chaque fin d'étape » (captures).

## Contrôle dans le navigateur (`check.ts`)

Quand un texte, une formule, une liste ou un encadré « À toi » est entièrement écrit, sa vraie boîte (`getBBox`) est comparée à la boîte prévue par le validateur :
- dedans (à 0,5 px près) : rien ;
- dehors mais de taille compatible, et **8 px au plus** à corriger : l'élément est **décalé** dans sa boîte (une seule fois) ; noté « décalé » dans la liste ;
- sinon : **signalé** (« dépasse sa boîte prévue de N px »), avec tout autre texte qu'il touche sans superposition déclarée.

En mode développeur, les boîtes prévues et les zones sont dessinées en pointillé. La page liste les écarts par police et par thème, et compte les éléments mesurés. Ces écarts servent à recaler la mesure côté Python.

Les dessins ne sont pas recontrôlés dans le navigateur : leur encre est calculée par la même géométrie des deux côtés (`shapes.py` / `shapes.ts`).

## Tests

- Vitest (`npm test`) : expressions croisées avec Python, durée d'un temps, partage de la durée entre actions, état du tableau (révélation, encadré, `set`, changement de tableau), tracé (contour puis remplissage, partage par longueur), QCM, décalage automatique.
- Playwright, **en local seulement** (`npm run e2e`, démarre l'API et le web s'ils ne tournent pas ; utilise Edge installé, ou `PW_CHANNEL=chromium` avec `npx playwright install chromium`) : `cone.json` à 10×, une capture par étape ; puis les 3 exemples × 4 polices × 2 thèmes à 25×, joués jusqu'au bout (solutions montrées), sans écart signalé. Captures dans `web/e2e/captures/` (ignoré par git).
