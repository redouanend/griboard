# Le lecteur du tableau (S04, S05, S06)

Le lecteur joue un scénario validé dans le navigateur, tableau par tableau, temps par temps. Code : `web/src/lib/board/` ; page de test : `/dev/lecteur` ; écran de leçon (S06) : `/lecon/<exemple>`, code `web/src/lib/lesson/` (voir « Écran de leçon » en fin de fichier).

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

Les valeurs liées sont prises aux **valeurs « statiques »** des variables : valeur de départ, changée seulement par `set`. Un texte ancré reçoit la boîte calculée à côté de son élément à ces valeurs ; `near` donne aussi `vars`, les valeurs des variables utilisées pour cette boîte : le lecteur s'en sert pour faire suivre au texte un élément qui bouge (voir « Variables animées »).

## Rendu

- SVG `viewBox 0 0 1600 900`, mis à l'échelle du conteneur (ratio gardé). Fond clair #FBF8F1 (papier crème depuis S08i ; avant #FAFAF7) ou sombre #1E232A selon l'appareil (bascule sur la page). En thème sombre, chaque couleur est prise dans la table `dark` si elle y est ; sans couleur, l'encre par défaut est #27323A (clair) ou #E6ECEE (sombre).
- Polices : les 4 fichiers de `api/app/assets/fonts/` copiés dans `web/public/fonts/` (licences OFL à côté), chargés en `@font-face` (`web/src/app/dev/lecteur/lecteur.css`) ; Shadows Into Light Two par défaut. La ligne de base est placée au milieu de la ligne calculée par le validateur, selon les métriques de la police choisie (`metrics.fonts`).
- **Chiffres** (S07d) : le « 1 » de Shadows Into Light Two et de Kalam ressemble à « l » ; leurs chiffres sont dessinés avec **Handlee** (à 90 %) et **Patrick Hand** (réduite aux chiffres, `PatrickHand-Digits.ttf`), polices OFL dont le 1 a un nez : seconde `@font-face` de même famille limitée à `U+0030-0039` (`fonts.css`), chargée par `loadFonts()` (`fonts.ts`). Le validateur mesure aussi ces glyphes (`DIGIT_FONT_FILES` de `metrics.py`). Caveat et Lexend gardent leurs chiffres.
- Formules : MathJax 4 (paquet npm `@mathjax/src`, aucun réseau), police mathématique ronde **MathJax-Fira** (`@mathjax/mathjax-fira-font`, sans empattements, pour s'accorder avec l'écriture manuscrite — décision du bloc C, appliquée en S07c), sortie SVG, paquets `base` + `ams` comme le calibrage. Toutes les plages de caractères de la police (sauf cyrillique et phonétique) sont incluses dans le paquet de la page et marquées chargées, pour que la conversion reste synchrone ; la coupure automatique des formules en ligne de MathJax 4 est désactivée (une formule = un seul SVG). Quelques symboles manquent à Fira (`\top`, `\star`, `\setminus`, `\vdots`, `\ddots`, `\triangle`, `\checkmark`) : MathJax les dessine avec une police de secours. Le LaTeX vient du scénario validé (liste blanche de l'API). Les `{{…}}` dans une formule sont remplacés par leur valeur (virgule décimale entre accolades). Le lecteur ne s'exécute que dans le navigateur (pas de rendu serveur de la page).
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
- `fade: true` : apparition en fondu sur la durée de l'action. Effacement : fondu sur la durée de l'action. Surlignage : bandes translucides (jaune par défaut) qui passent de gauche à droite sous l'élément et restent ; texte, liste ou cellule de tableau : une bande par ligne écrite, de la largeur de l'encre de la ligne (S07b) ; formule : une bande à la taille du SVG dessiné par MathJax, pas de la boîte estimée (S07c).

## Style du cahier et mises en valeur (S08g)

- **Papier et encre** : tableau toujours clair (#FAFAF7, crème #FBF8F1 depuis S08i) en leçon, l'interface suit l'appareil ; encre par défaut **#2B2B2B** (`INK.light`), les couleurs par rôle ne changent pas.
- **Gras** : les lignes de l'API gardent les `**` (chaque mot ferme son gras) ; `splitRuns` / `layoutRuns` (`text.ts`) les coupent en morceaux gras ou non (jamais dans `$…$` ni `{{…}}`), `bold` de l'élément (titre de section, `"bold": true`) pour tout le texte. Caveat et Lexend : graisse 700 (mesurée au canevas en `700`) ; Shadows et Kalam : gras simulé (contour fin des lettres, `stroke` 3,5 % de la taille) étiré par `textLength` à la largeur mesurée (×1,04, `BOLD_FAKE`, comme l'API).
- **Mises en valeur** (`marks.ts`, `MarkShape` dans `Board`) : état `BoardState.marks` (clé `<do>|<id>|<text>|<nth>`, progression `p`), qui disparaît avec sa cible (effacée, ou sa figure). Pièces : les lignes d'un texte sont **remesurées avec la police choisie** à partir des `spans` de l'API (`prefixWidth`), une formule avec le SVG de MathJax, sinon les boîtes de l'API (dessins, parties de moteur, dans le repère de la figure : elles glissent avec elle). Tracés : ellipse qui spirale un peu et ne se referme pas, soulignement penché et légèrement arqué (sous l'encre d'une formule ou d'un dessin), bande fluo (#FFE14D, opacité 0,55) **sous** le texte, encadré en quatre traits qui débordent aux coins, coche ✓ ; feutre rouge #D2553F (3,2 px) par défaut, tracé à la vitesse de la voix (`pathLength` = 1, plusieurs pièces l'une après l'autre). Hasard stable par clé (même dessin à chaque image).

## Étapes, questions, tableaux, fiches

- Une étape `question` : après ses temps, l'encadré « À toi » apparaît en fondu ; le lecteur attend. Un choix de QCM cliqué est corrigé localement (vert juste, rouge faux). « Montrer la solution » joue les temps de `solution` ; « Continuer » passe à l'étape suivante sans eux. L'encadré disparaît à la fin de l'étape, y compris à la fin de la leçon quand la dernière étape est une question (S07c, comme le rejeu du validateur) ; les éléments d'une solution montrée restent.
- Une étape qui ouvre un tableau : le lecteur passe au tableau suivant ; sur l’écran de leçon, l’ancien se rétracte en miniature (voir « Pile des anciens tableaux »).
- Fiche collée : repliée dans le coin de la fiche ; dépliée automatiquement pendant le temps qui la dessine (si `open` est vrai), puis repliée dès la fin de ce temps (pause de fin d'étape et fin de leçon comprises, S07c : dépliée, elle couvre les dessins placés dessous) ; un clic la déplie ou la replie.
- **Surlignage** (S07d) : la bande reste jusqu'à la fin de son étape (question et solution comprises), puis disparaît au passage à l'étape suivante (ou à la fin de la leçon), jamais au milieu d'un mouvement ; le rejeu du validateur fait pareil (`Frame.highlights`).
- **Ordre de dessin** (S07d) : un aplat sur un repère (`polygon` avec `on` et `fill`) passe juste au-dessus de son repère, sous ses droites et courbes, même dessiné après elles (aucune droite ne transparaît à travers).
- Contrôles : lecture / pause, temps précédent / suivant, recommencer, vitesse ; option « pause à chaque fin d'étape » (captures).

## Contrôle dans le navigateur (`check.ts`)

Quand un texte, une formule, une liste ou un encadré « À toi » est entièrement écrit, sa vraie boîte (`getBBox`) est comparée à la boîte prévue par le validateur :
- dedans (à 0,5 px près) : rien ;
- dehors mais de taille compatible, et **8 px au plus** à corriger : l'élément est **décalé** dans sa boîte (une seule fois) ; noté « décalé » dans la liste ;
- sinon : **signalé** (« dépasse sa boîte prévue de N px »), avec tout autre texte qu'il touche sans superposition déclarée.

En mode développeur, les boîtes prévues et les zones sont dessinées en pointillé. La page liste les écarts par police et par thème, et compte les éléments mesurés. Ces écarts servent à recaler la mesure côté Python.

Les dessins ne sont pas recontrôlés dans le navigateur : leur encre est calculée par la même géométrie des deux côtés (`shapes.py` / `shapes.ts`).

## Variables animées (S05)

### Horloge (`vars.ts`)

- Toute la leçon est posée sur **un seul axe de temps** : secondes à vitesse 1, depuis le début de la leçon, en ne comptant que les temps joués (une solution non montrée ne prend pas de temps). Chaque `set`, `animate` et `clock` y a une date : début du temps + place de l'action dans le temps (`timing.ts`).
- La valeur d'une variable à un instant est une **fonction pure** de cet instant : on replie ses événements jusqu'à l'instant demandé. Reculer d'un temps, recommencer, sauter, changer la vitesse donnent donc exactement les valeurs d'une lecture continue (rien n'est rejoué en temps réel).
- `set` : valeur immédiate, arrête un mouvement. `animate` : de la valeur courante à `to` en `dur` s ; `smooth` = départ et arrivée en douceur (3p² − 2p³), `linear` = vitesse constante. `clock` : `rate` unités par seconde jusqu'à la borne (`max` si `rate > 0`, `min` sinon), puis arrêt ; `rate: 0` l'arrête où elle est.
- Comme dans le rejeu Python (`timeline.py`) : un mouvement commencé dans un temps **continue** dans les temps suivants, jusqu'à sa fin ou jusqu'à la prochaine action sur la même variable. Plusieurs variables bougent en même temps, chacune à son rythme.
- Le temps s'arrête quand le lecteur attend (encadré « À toi », pause de fin d'étape) : les mouvements reprennent où ils en étaient. À la fin de la leçon, un mouvement encore en cours est joué jusqu'au bout.
- La vitesse (0,5× à 2×, et les vitesses de test) multiplie l'avancée du temps ; l'avancée elle-même est une fonction pure (`advance` dans `timing.ts`), testée : 60 images à 2× = un pas de 2 s.
- Python a le même code (`api/app/scenario/clock.py` : rythme + horloge). `uv run python -m app.scenario.fixtures` écrit `web/src/lib/scenario/__fixtures__/vars.json` : valeurs des variables et des définitions des 3 exemples au début, au tiers et aux deux tiers de chaque temps, solutions montrées ou non. Vitest les rejoue à 10⁻⁹ près ; pytest vérifie que le fichier est à jour.

### Liaisons recalculées à chaque image

- À chaque image (`requestAnimationFrame`) : position → temps de la leçon → valeurs des variables → définitions `defs` (`headerEnv`) → géométrie des éléments liés (coordonnées, tailles, `dx`/`dy`, `rotate`, `scale`, points d'un polygone, bornes du `domain` d'une courbe). Les arbres des expressions sont en cache (`expr.ts`) : chaque expression est seulement réévaluée.
- **Courbe dont le domaine bouge** (`[0, "t"]`) : échantillonnée sur une grille fixe liée au repère (128 pas sur la largeur du repère), plus les deux bouts ; la partie déjà tracée garde ses points, seul le bout avance. Pas de nouveau tracé au feutre : une courbe déjà tracée reste pleine.
- **Texte ancré** (`near`) à un élément qui bouge : il se déplace d'autant que le côté de l'élément qu'il regarde (`above` : milieu du haut, `below` : milieu du bas, `left` / `right` : milieu du côté), entre les valeurs `near.vars` de sa boîte et les valeurs du moment (`inkBounds` dans `shapes.ts`, même géométrie que les dessins). Un texte ancré à un texte ancré suit le même déplacement. Le déplacement est un simple `translate` sur le groupe du texte.
- **Valeurs vivantes** `{{expr:n}}` : le texte est recalculé et redessiné seulement quand le **nombre affiché** change (signature = texte formaté). Dans une formule, le LaTeX rempli est converti par MathJax une fois par valeur affichée (cache par chaîne, vidé au-delà de 4 000 entrées), jamais à chaque image. La largeur réservée est celle de la valeur la plus longue (validateur).
- **Formules préchauffées** : à l'ouverture d'un scénario, les formules sans valeur vivante sont converties pendant les temps morts du navigateur (`prewarm` dans `math.ts`, 8 ms au plus par passage), pour qu'aucune image n'attende MathJax pendant un mouvement.

### Performance

- Pas de re-rendu React de tout le tableau : chaque élément est un composant mémorisé, redessiné seulement si ce qu'il montre change (progression du tracé, valeurs dont il dépend, nombre affiché, surlignage) ; un texte qui suit son ancre ne change que l'attribut `transform` de son groupe. Pendant que l'eau monte, seuls l'eau, la surface, la courbe, le point et la valeur affichée sont recalculés.
- Le contrôle des boîtes (`getBBox`) ne tourne plus à chaque image : seulement quand un texte finit d'être écrit et aux instants de sonde des mouvements.
- Mesure affichée sur `/dev/lecteur` : images par seconde, temps de calcul et de rendu par image (de l'image demandée au rendu fini), pire écart entre deux images. Mesures du 29/11/2026 (build de production, Edge, ordinateur de dev ; « ×4 » = processeur ralenti 4 fois par les outils du navigateur, pour approcher un téléphone moyen) :

| Mouvement | ×1 | ×4 (4 mesures) |
|---|---|---|
| Cône : l'eau monte, la courbe h(t) se trace | 60 images/s, 2 à 6 ms par image | 36 à 60 images/s |
| Pont : le camion avance, R1 et R2 changent | 60 images/s, 4 à 7 ms | 14 à 60 images/s |
| Gradient : la bille descend | 60 images/s, 3 à 6 ms | 14 à 60 images/s |

À ×1, la lecture est stable à 60 images/s. À ×4, la mesure (une fenêtre d'une demi-seconde) varie beaucoup d'une exécution à l'autre selon ce qui se trace pendant la fenêtre : la fluidité sur téléphone n'est pas encore établie ; à mesurer sur un vrai téléphone (S06).

### Contrôle pendant les mouvements

- Chaque mouvement a trois **instants de sonde** : début, milieu, fin (`probeTimes`). Quand la lecture franchit l'un d'eux (ou y saute), le contrôle des boîtes repasse : la boîte prévue d'un texte ancré est déplacée comme son ancre ; tout chevauchement non déclaré entre un texte qui a bougé et un autre texte est signalé (« touche … pendant un mouvement »).
- Les dessins ne sont pas recontrôlés dans le navigateur : le validateur contrôle déjà leur encre sur toute la trajectoire (13 échantillons par mouvement).

### Pilotage pour les tests

La page `/dev/lecteur` expose `window.__player` : `seekTime(t)` (met en pause à l'instant `t` de la leçon), `motions()` (les mouvements : variable, début, fin), `segments()`, `play()` ; et `window.__tex` (MathJax tel que le tableau l'utilise, pour mesurer l'encre d'une formule). L'attribut `data-time` du lecteur donne le temps courant.

## Formules manuscrites (S08i)

**Méthode retenue** : MathJax garde la mise en page (fractions, indices, racines, sommes, matrices), mais pour une police manuscrite (Caveat, Kalam, Shadows) **les glyphes des lettres, chiffres et opérateurs courants sont ceux de la police de l'élève**, mis à la place de ceux de MathJax-Fira dans les tables de la police MathJax (`putHandGlyphs`, `math.ts`) : MathJax place donc les caractères avec leurs vraies largeurs manuscrites. Les contours viennent des fichiers de police (`api/app/scenario/handmath.py` → `web/src/lib/board/handGlyphs.ts`, 165 Kio, généré ; `uv run python -m app.scenario.handmath --write`, un test vérifie qu'il est à jour). Les chiffres suivent le texte (Handlee pour Shadows, Patrick Hand pour Kalam). Caractères remplacés : `a–z A–Z 0–9 + = < > ( ) [ ] { } , . ; : / ' ! ? | × · ± − ≤ ≥ ′` quand la police les a ; le reste (grec, ∇, ∂, ∑, ∫, ∈, ℝ, flèches…) reste en MathJax-Fira (trait fin, sans empattements). Lexend (police « lisible ») garde les formules imprimées.

**Au feutre** (`handDraw`) : après la conversion, sur l'arbre SVG de MathJax, les traits de fraction et de racine (`rect`) deviennent un trait arrondi légèrement arqué ; un délimiteur que MathJax a agrandi (plus de 1,15 em : parenthèses, crochets, accolades, barres simples et doubles, chevrons) et le signe racine sont redessinés à la main (`handDelimPath`), **dans la boîte que MathJax leur a donnée** (la boîte de la formule ne change pas) ; un délimiteur de taille normale reste le glyphe manuscrit. Hasard stable par formule. Le rendu reste synchrone, sans réseau, en SVG : la révélation de gauche à droite et les mises en valeur ne changent pas.

**Comparaison** (12 formules : fraction, dérivée, matrices 2 × 2 et m × n avec `\vdots`/`\ddots`, somme, intégrale, racine, indices-mots, `\nabla`, `\partial`, `\in \mathbb{R}^n`, `x^{\top}`) : `docs/recette/formules-manuscrites.html` (MathJax-Fira et les trois polices côte à côte, régénérée par `WRITE_FIXTURES=1 npx vitest run src/lib/board/handmath.test.ts`). Méthodes écartées sans prototype complet : MathJax CHTML ou KaTeX avec substitution de police (texte HTML dans un `foreignObject` : largeurs calculées sur les métriques de la police d'origine, donc chevauchements ; masque de révélation et mesure moins sûrs ; KaTeX ajoute ≈ 270 Kio et ses polices) ; mise en page maison (refaire fractions, matrices et délimiteurs : trop long). La méthode retenue coûte 165 Kio (≈ 50 Kio compressés) et garde tout MathJax.
abla`, `\partial`, `\in \mathbb{R}^n`, `x^{	op}`) : `docs/recette/formules-manuscrites.html` (MathJax-Fira et les trois polices côte à côte, régénérée par `WRITE_FIXTURES=1 npx vitest run src/lib/board/handmath.test.ts`). Méthodes écartées sans prototype complet : MathJax CHTML ou KaTeX avec substitution de police (texte HTML dans un `foreignObject` : largeurs calculées sur les métriques de la police d'origine, donc chevauchements ; masque de révélation et mesure moins sûrs ; KaTeX ajoute ≈ 270 Kio et ses polices) ; mise en page maison (refaire fractions, matrices et délimiteurs : trop long). La méthode retenue coûte 165 Kio (≈ 50 Kio compressés) et garde tout MathJax.

**Mesure côté API** : `tex.py` prend pour chaque caractère la plus large (et la plus haute) des boîtes MathJax-Fira et manuscrites (`handmath.char_box`). Calibrage : `api/tests/fixtures/math_boxes_hand.json` (boîtes réelles de MathJax pour les 12 formules et les ≈ 40 formules du calibrage, dans les 4 polices, écrites par le test Vitest) ; `tests/test_handmath.py` : l'estimation n'est jamais plus petite que la boîte d'aucune police et au plus 40 % plus grande que la plus large.

**Réglages S08l** (planche avant / après : `docs/recette/formules-manuscrites-avant.png` et `formules-manuscrites.png`) : en Caveat, lettres et chiffres des formules × 1,15 et graisse 560 (instance de la police variable, `handmath.TUNE`) ; symboles MathJax-Fira écrits parmi l'écriture (grec, ∑, ∏, ∫, ∇, ∂, ℝ, ℕ, ∞…) réduits à × 0,9 autour de leur centre, sur la ligne de base (`math.ts`, `FALLBACK_SCALE`) ; le prime de f′ (celui de MathJax-Fira, en exposant) décalé de 120 unités (≈ 0,08 em) vers la droite, il était posé sur le crochet du f. Les boîtes des formules ne changent que par les glyphes agrandis ; la mesure de l'API suit (`char_box`), fixture régénérée, mêmes bornes.

## Mesure LaTeX : encre des barres agrandies (S05)

MathJax dessine une barre verticale agrandie (`\big|` à `\Bigg|`, `\|`, ou étirée par `\left| … \right|`) **1,5 fois plus haute que sa boîte**, centrée au même endroit (mesuré dans le navigateur : `\Big|` a une boîte de 1,62 em et une encre de 2,43 em). Les autres délimiteurs n'ont pas ce défaut. `tex.py` en tient compte pour la hauteur (`tex_extent(…, ink=True)`, par défaut) ; la partie calibrée sur les boîtes MathJax (`ink=False`) est inchangée. Plus de décalage de 1 px pour `f_result` du cône.

## Niveau visuel (S05b)

- **Trait fait main** (`web/src/lib/board/rough.ts`) : chaque trait, contour et repère est une ligne brisée déformée de façon déterministe (graine = id de l'élément et rang du morceau : même rendu à chaque lecture) ; ondulation douce d'au plus 1,5 px (nulle aux bouts), petit dépassement (≤ 2 px) aux angles (coupure là où la direction tourne de plus de 35°), épaisseur ±12 %. Pas sur les textes ni les formules, ni sur une `line` en pointillés ou posée sur un repère (`on` : tangente, asymptote), tracée droite (S07d). Intensité réglable (`rough` du lecteur, curseur « Trait fait main » de `/dev/lecteur`, paramètre d'URL `trait=0`). Le validateur ajoute `ROUGH` = 2 px à l'encre de chaque trait (`shapes.py`).
- **Remplissages** : dégradé vertical (`fill2`, `linearGradient`), hachures (`hatch` : traits découpés par la forme), pointe pleine des flèches de force ; ligne de rappel (`guide`) en pointillés ronds.
- **Mode développeur** décoché par défaut (`?dev=1` pour l'activer) : cadres des textes, zones et coins réservés invisibles sinon.
- **Fiche sombre** : papier jaune pâle (#E9E2C4), encre foncée, croquis aux couleurs claires.
- **Couleurs sombres** (`colors.py`, `dark_fill`) : un remplissage décoratif garde sa teinte et sa saturation (C / L), luminosité OKLCH ramenée dans [0,62 ; 0,80] ; les traits et textes sont éclaircis jusqu'au contraste voulu, à teinte constante.
- **Symboles** : le lecteur ne reçoit que des groupes (les `use` sont développés par l'API). Page `/dev/symboles` (`GET /scenario/symboles`).

## Tests

- Vitest (`npm test`) : expressions croisées avec Python, durée d'un temps, partage de la durée entre actions, état du tableau (révélation, encadré, `set`, changement de tableau), tracé (contour puis remplissage, partage par longueur), QCM, décalage automatique.
- Vitest (S05, `vars.test.ts`) : `animate` (début, milieu, fin ; `smooth` et `linear` ; interrompu), `set`, `clock` avec borne, `rate` négatif et `rate: 0`, deux variables ensemble, horloge de la leçon (mouvement qui continue au temps suivant, sondes), retour en arrière déterministe, vitesse ×2, recommencer, valeur vivante formatée, arrêt à une question et en fin de leçon, valeurs croisées avec Python, courbe qui grandit, eau qui suit `h`, texte qui suit le camion.
- Playwright, **en local seulement** (`npm run e2e`, démarre l'API et le web s'ils ne tournent pas ; utilise Edge installé, ou `PW_CHANNEL=chromium` avec `npx playwright install chromium`) : `cone.json` à 10×, une capture par étape ; puis les 3 exemples × 4 polices × 2 thèmes à 25×, joués jusqu'au bout (solutions montrées), sans écart signalé. `animation.spec.ts` (S05) : pause à trois instants d'un mouvement (eau, camion, bille, diagramme du moment), capture, valeur affichée qui change, aucun écart ; puis images par seconde à ×1 et processeur ×4. Captures dans `web/e2e/captures/` (ignoré par git).

## Écran de leçon (S06)

Page `/lecon/<exemple>` (`cone`, `pont`, `gradient`, `probas`, `histoire`) : `web/src/app/lecon/[exemple]/` (route, chargement de l'exemple, `/scenario/preparer`, polices) et `web/src/lib/lesson/` (écran). La logique de lecture (horloge, questions, solutions, fiches, pas à pas) est dans `web/src/lib/board/usePlayer.ts`, partagée avec `/dev/lecteur`.

### Mise en page
- Barre du haut fine : retour, titre, « Étape n sur N · titre de l'étape » (titre pris dans `header.plan`), Historique, « Signaler une erreur » (petit formulaire ; gardé dans le navigateur, clé `griboard.signalements`, 50 derniers, pas d'envoi), plein écran.
- Tableau au centre, à la taille maximale en gardant 16:9 (requêtes de conteneur CSS). Ce qui flotte sur le tableau (sous-titre, pile) est placé en pourcentage du tableau. **Rien ne recouvre le corps du tableau** (y < 828) : quand la barre de réponse est ouverte, le tableau se réduit (16:9, aligné en haut, centré) et la barre se place **sous** lui (S07b ; sur téléphone, au-dessus des commandes).
- Barre de commandes : temps précédent, lecture / pause (« Suivant » en pas à pas, « Recommencer » à la fin), temps suivant, **Passer**, progression par étapes (un segment par étape, largeur au prorata de la durée de ses temps ; clic = début de l'étape), vitesse 0,5× à 2×, sous-titres, « Explique-moi autrement » et « J'ai une question » désactivés (« Bientôt », S13), réglages.
- **Passer** : pendant une question, montre la solution ; ailleurs, va à l'étape suivante (en s'arrêtant d'abord sur l'encadré « À toi » de l'étape en cours s'il n'est pas décidé).
- Gros bouton « Lancer la leçon » au départ (le navigateur ne permet le son du feutre qu'après un geste de l'élève).
- **Téléphone en paysage** (hauteur ≤ 500 px) : barres par-dessus le tableau, icônes seules, masquées pendant la lecture, rappelées au toucher pendant 3 s. **Portrait** (largeur ≤ 600 px, ou écran tactile ≤ 1024 px) : écran « Tourne ton téléphone » (téléphone qui pivote), la leçon se met en pause ; il disparaît dès que l'écran est en paysage. iPhone : pas de vrai plein écran pour une page ; méta-données `apple-mobile-web-app-capable` pour l'ajout à l'écran d'accueil.
- L'indicateur du mode dev de Next (en bas à gauche) cachait les commandes : désactivé (`devIndicators: false`), les erreurs restent affichées.

### Sous-titre karaoké (`words.ts`, `Subtitle.tsx`)
- Interface `WordTiming { word, start, end }` (secondes depuis le début du temps, à vitesse 1) ; `Segment.words` facultatif, **rempli par la voix en S11** (`wordTimingsOf` le préfère) ; sans lui, `estimateWordTimings` : les mots se partagent 90 % de la durée du temps au prorata de leur longueur (+ 1), avec une petite pause après une virgule (+ 2) ou un point (+ 4) ; une ponctuation isolée (« : », « ? ») colle au mot d'avant.
- Pilule Lexend dans la bande du bas (≈ 26 px sur le tableau de 1600, 13 px au moins), **une ligne sur ordinateur, deux au plus sur téléphone**. Une phrase trop longue est coupée en morceaux de largeur équilibrée (mesurée avec la police, pas de dernier morceau d'un seul mot) ; le morceau affiché suit le mot dit. Mots dits foncés, mots à venir clairs (contraste ≥ 4,5:1 sur la pilule, clair et sombre).
- Toujours dans sa bande réservée (828–900), jamais par-dessus le dessin. Cachée quand le tuteur ne parle pas (0,8 s après le dernier mot, pause, encadré « À toi », fin), masquable (bouton CC, touche S).

### Barre de réponse et historique
- Visible quand le tableau s'arrête (pause, question, fin, pas à pas) ou au toucher de la bulle 💬 (qui met en pause), cachée pendant la lecture. Hors question, une croix la ferme jusqu'à la reprise de la lecture (le tableau reprend toute sa taille).
- Pendant une question : réponse libre (pas encore évaluée : « Réponse attendue : … » s'affiche ; S12), Indice (les `hints` un par un), micro désactivé (S12), « Voir la solution », « Continuer » ; un choix de QCM se clique sur le tableau (« Juste ! » / « Pas tout à fait. »). Hors question : « Pose une question… » → réponse d'attente (S13).
- Historique (panneau à droite) : phrases déjà dites (solutions montrées comprises), réponses et questions de l'élève, indices.

### Pile des anciens tableaux (`stack.ts`)
- Quand la leçon passe au tableau suivant, l'ancien (dans son état final, sans encadré « À toi ») **se rétracte** en 0,7 s vers le coin haut gauche (288 × 162 dans le coin réservé de 320 × 180). Un saut (retour, Passer, progression) ne joue pas l'animation.
- Plusieurs anciens tableaux s'empilent (le plus récent dessus, deux ombres décalées, pastille du nombre ; `histoire` en a 3 à la fin). Un clic déroule la pile (« Tableau 1 », « Tableau 2 »…), un clic sur une miniature **rouvre** ce tableau en grand par-dessus (la lecture se met en pause), la **croix** le rétracte (la lecture reprend si elle tournait). Une petite croix sur la pile masque les miniatures (réglage « Miniatures »), un onglet les rappelle.
- État pur (`stackReducer`) : tableau affiché, pile déroulée, tableau rouvert, miniatures masquées, tableau en train de se rétracter.

### Pas à pas, raccourcis
- **Pas à pas** (réglage) : `advance` s'arrête à la fin de chaque temps (`pauseAtBeatEnd`, arrêt `"beat"`) ; « Suivant » ou la barre d'espace passe au temps suivant. L'encadré « À toi » n'attend pas deux fois.
- Raccourcis (`keys.ts`) : espace (lecture / pause, ou Suivant), ← / → (temps précédent / suivant), F (plein écran), S (sous-titres) ; rien pendant la saisie (champ, liste, zone éditable) ni avec Ctrl / Alt / Cmd. Un bouton qui a le focus garde le comportement normal de l'espace (il se clique).

### Bruit de feutre (`felt.ts`)
- Bruit blanc de 2 s en boucle (généré, aucun fichier ni réseau), passe-bande 2,6 kHz (Q 0,7) puis passe-bas 5,2 kHz, volume 0,035 avec une légère ondulation (5,5 Hz), fondu de 30 ms. Il sonne seulement pendant qu'un texte s'écrit ou qu'un trait se trace (`penActive`), lecture en cours ; désactivable (réglage « Bruit du feutre »).

### Réglages (`settings.ts`)
- Police du tableau (**Caveat** par défaut depuis S08g ; Shadows Into Light Two, Kalam, Lexend au choix), vitesse, thème de l'interface (appareil / clair / sombre), **« Tableau sombre »** (S08g : le tableau reste du papier clair #FAFAF7 pendant la leçon, même sur un appareil en thème sombre ; cochée, il passe en sombre avec les contrôles de contraste), sous-titres, pas à pas, bruit du feutre, miniatures, trait fait main (0 à 1,5). Un réglage gardé avant S08g avec l'ancienne police par défaut (Shadows) passe à Caveat (SETTINGS_VERSION = 2). Gardés dans `localStorage` (`griboard.reglages`), relus avec précaution : valeur absente, illisible ou hors liste → valeur par défaut ; stockage refusé → réglages pour la visite seulement.

### Accessibilité
- Boutons à icône avec `aria-label` et infobulle ; focus visible (contour turquoise de 3 px) ; `aria-expanded` / `aria-pressed` sur les panneaux et bascules ; sous-titres contrastés.
- `prefers-reduced-motion` : tracés 2,5 fois plus rapides (même rythme de la leçon), pas d'animation de rétraction, de pile ni de téléphone qui pivote, pas de transitions.

### Restes visuels de S05b traités
- Pont : remplissage du treillis allégé (`fill_opacity` 0,2 au lieu de 0,45 dans `lib:poutre_treillis`) : les diagonales se voient en sombre ; « 20 R2 = 100 a, donc R2 = 5a » écrit à la main (les polices manuscrites n'ont pas la flèche ⇒) ; annotation « moment sous le camion » au-dessus du triangle du moment (effacée quand l'enveloppe se trace).
- Cône : **cote h vivante** à gauche du cône (elle suit l'eau) ; « vite… » sous le début raide de la courbe, « …puis lent » sous sa partie plate (placement `at.center`).

### Mesurer la fluidité sur un téléphone
Le téléphone et le PC sur le même Wi-Fi :
1. Adresse IP du PC : `ipconfig` dans PowerShell, ligne « Adresse IPv4 » de la carte Wi-Fi (par ex. `192.168.1.20`).
2. API : `cd api ; uv run uvicorn app.main:app --port 8000` (elle reste sur le PC : le site la joint par `localhost`).
3. Site, au choix :
   - **build de production (mesure fiable)** : `cd web ; npm run build ; npm run start -- -H 0.0.0.0` ;
   - mode dev : `cd web ; $env:DEV_ORIGINS = "192.168.1.20" ; npm run dev -- -H 0.0.0.0` (sans `DEV_ORIGINS`, Next refuse les ressources de dev demandées depuis une autre adresse ; le mode dev est nettement plus lent).
4. Windows demande d'autoriser Node.js sur le réseau privé : accepter.
5. Sur le téléphone, en paysage : `http://192.168.1.20:3000/lecon/cone?fps=1` (compteur d'images par seconde en bas à gauche pendant la lecture). Regarder l'eau qui monte (cône), le camion (pont) et la bille (gradient).

Si la fluidité manque à l'œil, la session suivante passera aux mises à jour SVG directes (sans React) des dessins liés.

### Tests
- Vitest (`web/src/lib/lesson/lesson.test.ts`, 19 tests) : horodatage des mots, découpage du sous-titre, mots dits à un instant, `wordTimings` de la voix prioritaires ; tableau de chaque temps, dernier temps d'un tableau, pile (rétraction, saut, dérouler, rouvrir, croix, masquer) ; pas à pas ; raccourcis ; réglages (aller-retour, valeurs invalides, stockage qui refuse) ; réponse attendue ; bruit de feutre seulement pendant un tracé.
- Playwright local, un fichier à la fois : `e2e/lecon-cone.spec.ts` (ordinateur 1280 × 720 : pleine page 16:9, karaoké, raccourcis, question, historique, pas à pas, réglage gardé, Passer, jusqu'à la fin ; sombre ; téléphone paysage 844 × 390 ; portrait 390 × 844), `e2e/lecon-pont.spec.ts` (changement de tableau, pile, rouvrir, croix, masquer), `e2e/lecon-exemples.spec.ts` (les 5 exemples jusqu'au bout, ordinateur clair et téléphone sombre). Captures `web/e2e/captures/lecon-*.png`.
- `usePlayer` : un saut (`seekTime`) arrête la boucle d'images immédiatement (une image déjà demandée ne fait plus avancer le temps avant que l'effet React n'arrête la boucle) ; corrige un test d'images/s instable sous processeur ralenti.

## Lecteur « cahier » (S08e, S08f, S08f2, S08g)

Une leçon `"layout": "cahier"` (exemple `/lecon/cone-cahier`) se joue sur un cahier qui s'allonge vers le bas ; les leçons en pages ne changent pas. Code : `web/src/lib/board/camera.ts`, `web/src/lib/lesson/cahier.ts`, parties « cahier » de `Board.tsx`, `state.ts`, `timing.ts`, `usePlayer.ts`, `LessonScreen.tsx`.

### Rendu
- Le SVG garde le format 16:9 ; la **caméra écrit son `viewBox`** (aucun rendu React pour un mouvement). Sans caméra (capture pleine hauteur), le cahier entier est montré.
- Figures : le cadre n'est pas dessiné ; leurs dessins (et repères) sont décalés de la boîte de la figure (`translate`), les textes sont déjà en coordonnées du cahier. Une figure **apparaît d'un coup** : ses dessins en fondu qui se suivent partagent le même créneau (`beatWeights` / `clock.beat_weights`, poids 0,5 pour toute la figure, cadre vide 0). Effacer une figure efface ce qui est dedans.
- Titres de section : textes `section:<étape>:<k>` écrits au feutre (poids comme un texte). `strike` : un trait rouge (#D2553F, 3,2 px, opacité 0,85) par ligne écrite, qui monte légèrement, tracé de gauche à droite (poids 0,5) ; le texte reste lisible.
- Fiche collée : posée dépliée à sa place (S08n : dans la marge).
- **Police de l'élève (S08n)** : `LessonLoader` et `LiveLoader` appellent `/scenario/preparer?police=<police des réglages>` (`preparerUrl`, `settings.ts`) ; quand l'élève change de police, `LessonScreen` appelle `onFont` et la leçon est préparée de nouveau (lignes coupées avec la nouvelle police) ; la lecture continue avec l'ancienne mise en page en cas d'échec. Trois zones (`cahier.columns` : `text`, `figures`, `marge`, `wide`, `full`) ; rien d'autre ne change dans le rendu (boîtes et réductions données par l'API).
- **Rendu limité** : seuls les éléments dont la boîte croise la zone vue ± un écran (par pas de 450 px) sont dessinés ; un élément en train de s'écrire l'est toujours.
- **Cadre de bloc** : au survol (souris) ou au toucher, cadre pointillé turquoise autour de la boîte entière du bloc (`layout.cahier.blocks`), emplacement de la future barre d'actions réservé au-dessus (`data-block-bar`, S13).

### Caméra
- Vue de chaque temps donnée par l'API (`cahier.camera`, voir `docs/SCENARIO.md`) ; un temps sans entrée garde la vue. **Départ** : la caméra est déjà sur le premier bloc (la vue du premier temps), pas d'écran vide. Déplacement doux (départ et arrivée en douceur), **0,6 à 1,2 s** selon la distance (×0,4 si mouvements réduits), jamais de saut ; zoom avant (≤ 1,4) sur une figure qu'on anime ou pointe seule, vue d'ensemble dézoomée (≥ 0,85 depuis S08m ; au-delà, le bloc écrit puis un aller-retour vers la figure) d'un texte avec ses figures.
- **Avant la phrase** (S08f) : quand le temps suivant suit sans arrêt (même étape, pas une question), son mouvement de caméra et le glissement de ses figures partent dans la courte pause de fin du temps en cours (`LEAD` = 0,6 s, jamais avant la fin de ses actions, à 85 % du temps). Les dates des actions ne changent pas (`clock.py` et `timing.ts` identiques).
- **Recul de fin de section** : le dernier temps d'une section finit sur sa vue `overview` (`STEP_BACK` = 1,5 s, après ses actions), puis la section suivante repart au direct. Pendant qu'un texte s'écrit, rien ne bouge.
- **« Comme un prof »** (S08f2) : les figures restent en place, la caméra va les voir (temps sans écriture : vue de la figure, zoom avant possible) puis revient au texte au temps qui écrit. **`look`** : quand un temps écrit un texte qui parle d'une figure trop loin pour une vue commune, la caméra montre d'abord la figure puis descend, à temps pour être sur le texte quand il commence (`lookUntil` = début du premier bloc écrit − durée du mouvement) ; si le texte est la première action du temps, la figure est montrée à la fin du temps d'avant (`LOOK_LEAD` = 1,5 s, jamais avant la fin de ses actions) et la caméra redescend avant qu'il finisse.
- **Figure qui évolue avec le texte** : une figure qui bouge (`glides` de l'API : `x`, `y`, `scale`) se déplace d'une seule transition CSS (`transform: translate(…) scale(…)`, origine 0 0, 0,6 s, douce ; 0,25 s si mouvements réduits) de tout son groupe, dessins et étiquettes, sans rien redessiner : dans une **rangée**, son repère local est réduit (échelle appliquée au groupe). Le crayon, le rendu limité, la place réservée et le cadre au survol suivent sa place du moment. Code : `cameraShots`, `cameraAt`, `placeOf`, `figureGlides`, `figureMoves`, `movedBox`, `moveOffset` (`camera.ts`), prop `figureMoves` (`Board`).
- **Origine déplacée** (S08o) : quand l'API a déplacé le repère local d'une figure (dessins qui débordaient à gauche ou en haut, `shift`), sa mise en page porte `origin` ([x, y] sur le cahier) ; ses dessins et les marques au feutre de ses dessins sont translatés par `origin` au lieu du coin de `box` (le cadre, les glissements et la caméra gardent `box`). Contrôle : `e2e/origine.spec.ts` (leçon `e2e/fixtures/origine/01-repere-decale.json`, `RECETTE_DIR` à fixer).
- **Se déplacer librement (S08j)** : plus de barre de défilement ; l'élève **attrape le cahier** et le déplace comme une carte. Dès qu'il bouge le cahier, la caméra ne suit plus (ni zoom, ni recul, ni mouvement) ; bouton **« Suivez-moi »** pour revenir au direct (déplacement doux, zoom compris). **Seul un geste de l'élève** fait apparaître ce bouton (S08f2) : jamais un mouvement du lecteur, un glissement de figure ou un changement de hauteur du cahier. Détail des gestes : « Gestes (S08j) » ci-dessous.
- La vue de départ du geste est celle du moment (zoom de l'API compris) ; un déplacement ne repasse pas par la pleine largeur.
- La barre de réponse réduit le tableau sans le couvrir (S07b) : la vue reste entière au-dessus d'elle ; la vue de l'API garde la dernière ligne au-dessus du sous-titre.

### Gestes (S08j)
Code : `web/src/lib/lesson/pan.ts` (écouteurs natifs sur `.lesson-frame` ; la molette doit pouvoir empêcher le zoom du navigateur), calculs purs et contrôleur dans `web/src/lib/board/camera.ts` (`clampView`, `elasticView`, `zoomView`, `coast`, `dragSpeed`, `useCamera`), touches dans `keys.ts` (`panKey`).

| Appareil | Geste | Effet |
|---|---|---|
| Souris | cliquer-glisser n'importe où sur le tableau | déplace le cahier (curseur main ouverte, main fermée pendant le glisser) |
| Souris | molette / Maj + molette | déplacement vertical / horizontal |
| Souris, pavé tactile | Ctrl + molette, pincement du pavé (envoyé comme Ctrl + molette) | zoom centré sur le pointeur (un cran ≈ × 1,35) |
| Doigt | glisser à un doigt | déplace le cahier |
| Doigts | pincer à deux doigts | zoom centré entre les doigts, et déplacement avec eux ; un doigt qui reste continue de glisser |
| Clavier | ↑ / ↓ (20 % de la vue), Page↑ / Page↓ (80 %), Maj + ← / → (20 %) | déplacement doux (0,3 s) |
| Clavier | + / − | zoom × 1,25 / × 0,8 au centre de la vue |

- ← / → seules gardent leur rôle (temps précédent / suivant) ; c'est pourquoi le déplacement horizontal au clavier passe par Maj.
- **Zoom** de l'élève entre **0,5** (vue large : le cahier entier en largeur, centré) et **2**. Autour du cahier, un fond un peu plus soutenu (#E9E4D8 ; sombre #15191E) montre où il s'arrête.
- **Bornes** : la vue reste dans le cahier (largeur 1600, hauteur du cahier) ; une vue plus large que le cahier est centrée, plus haute est calée en haut. Au glisser, le bord est **élastique** (résistance `rubber`, jamais plus d'une vue au-delà), puis la vue revient en 0,35 s au lâcher.
- **Inertie** : un glisser lancé continue puis ralentit (vitesse mesurée sur les 100 dernières ms, décroissance exponentielle `COAST_TAU` = 0,325 s, arrêt sous 25 px/s ; distance ≈ vitesse × 0,325 s) ; un bord arrête l'inertie sur son axe. Pas d'inertie si l'élève préfère les mouvements réduits.
- **Clic simple** : un appui devient un glisser après 4 px (souris), 8 px (stylet) ou 10 px (doigt). En dessous, c'est un clic : choix d'un QCM, cadre de sélection d'un bloc, boutons. Un glisser qui commence sur un bouton ne le déclenche pas (le clic qui suit est avalé, le relâcher n'est pas un toucher pour le cadre de bloc). Un `pointerup` perdu (bouton de départ qui disparaît) termine l'appui sans déplacer.
- Pas de glisser du cahier depuis les zones qui ont leur propre usage : champs, pile des anciens tableaux, tableau rouvert, cartes (reprise, arrêt d'une leçon en direct).
- Le **rendu limité** suit la vue du moment (déplacement et zoom : vue ± un écran, par pas de 450 px).

### Plan, reprise, « Je ne sais pas », attentes
- **Plan** : bouton « ☰ Plan n/N » dans la barre du haut, liste déroulante (✓ fait, ● en cours, ○ à venir) ; quand une étape est cochée, « ✓ <titre> » s'affiche 3 s à côté (rien ne couvre le cahier ; un panneau sur le tableau couvrait le titre de section qui s'écrivait).
- **Pause et reprise** : position, solutions montrées et questions passées gardées dans le navigateur (`griboard.reprise.<leçon>`) ; au retour, carte « Leçon en pause — Prêt à reprendre ? » (Reprendre / Terminer la leçon). Fin de leçon : oublié.
- **« Je ne sais pas »** (barre de réponse, QCM seulement) : 1er clic = 1er indice, 2e clic = la solution ; aucune erreur comptée.
- **Attentes** (génération progressive, simulée par `?retard=temps:N:ms` ou `?retard=figure:<id>:ms`) : le lecteur s'arrête à la fin du dernier temps prêt (état `loading`) et reprend seul ; pastille « Visualisation… » en haut à droite (là où sera l'avatar) dès que le temps suivant manque ; une figure en attente montre sa place réservée « Je le dessine pour toi… » avec trois points animés, puis ses dessins arrivent en fondu (la boîte étant réservée, rien ne bouge).
- **Leçon en direct arrêtée avant la fin** (S08j) : ce qui est arrivé se joue ; arrivé à l'étape manquante, carte « Gribou n'a pas pu finir ce tableau. Ce que tu as vu reste là, et rien n'est décompté pour la suite. » avec **Réessayer la suite** (nouvelle génération à partir de l'étape manquante : `POST /generation/lecon` avec `resume` = en-tête + étapes reçues, revérifiées par l'API ; le modèle voit ce qui est écrit et n'écrit que les étapes manquantes) et **Terminer la leçon** (la leçon finit là). Si la reprise échoue, la carte revient. Pas de reprise en mode duo (422).
- **`/lecon/nouvelle` sans paramètres** (S08j) : petit formulaire (mode Mon exercice / Une notion / Mon examen, énoncé ou notion, niveau, arrêts Guide-moi / Explique-moi pour Mon exercice) qui lance la génération en direct ; l'accueil définitif viendra plus tard.
- Ces ajouts (plan, reprise) ne s'affichent qu'en cahier ; « Je ne sais pas » vaut pour tout QCM.

### Tests
- Vitest `src/lib/board/cahier.test.ts` (12) : rythme d'une figure et d'une section, état (sections, barré, figure effacée), caméra (vue par temps, durée, mélange, défilement, zone rendue), plan coché, reprise (lecture, valeurs invalides, stockage refusé), retards, arrêt `gen` de `advance`.
- Vitest (S08f, 3 de plus) : anticipation du temps suivant, recul de fin de section, glissement d'une figure à partir de son temps.
- Vitest (S08f2) : déplacement et réduction d'une figure de rangée, `look` tenu jusqu'au texte, `look` à la fin du temps d'avant.
- Playwright `lecon-cahier.spec.ts`, test S08f2 : pour chaque temps joué de `cone-cahier`, la figure regardée (temps sans écriture) ou le bloc écrit et les figures qui évoluent avec lui (boîtes réelles du DOM) sont **entiers** dans la vue, au-dessus du sous-titre, et « Suivez-moi » n'apparaît jamais sans geste ; départ : le premier bloc est dans la vue dès le début, la souris qui bouge ne fait rien, Page↓ quitte le direct. Captures `prof-depart`, `prof-robinet`, `prof-regarde`, `prof-conclusion`, `suit-fin-section.png`.
- Vitest `src/lib/board/marks.test.ts` (S08g, 12) : morceaux gras, gras simulé, début d'un morceau ; ellipse non fermée, soulignement, fluo, coche, partage du tracé ; marques de `cone-cahier` gardées jusqu'à la fin, marque qui part avec sa cible, poids ; Caveat et encre par défaut, « Tableau sombre », ancienne police.
- Playwright `lecon-cahier.spec.ts`, test S08g : appareil en thème sombre → interface sombre, tableau #FAFAF7 ; Caveat ; `Cherché` en gras (700) ; ellipse, fluo, encadré tracés et gardés. Captures `style-entoure`, `style-fluo`, `style-encadre.png`.
- Vitest `src/lib/board/pan.test.ts` (S08j, 9) : bornes, bord élastique, zoom centré sur le pointeur et ses bornes, molette, inertie, vitesse du glisser, touches. `live.test.ts` (+2) : étapes manquantes, carte d'arrêt, `retry`, requête du formulaire. Pytest `tests/test_resume.py` (8) : reprise (seulement les étapes manquantes, nouvel arrêt, départ refusé, route 422).
- Playwright `lecon-cahier.spec.ts` (S08j, 3) : glisser à la souris (main fermée, pas de barre), molette, Ctrl + molette (point sous le pointeur gardé), Maj + molette, zoom 0,5 au plus (centré), glisser parti de « Suivez-moi » sans clic, retour au direct ; QCM toujours cliquable (petit mouvement), touches + / Maj + → / − ; doigt et pincement (toucher simulé par le protocole de Chrome). Captures `navigation-zoom`, `navigation-large.png`. `lecon-nouvelle.spec.ts` (S08j, 3) : formulaire, « Réessayer la suite » (corps de la 2e requête), « Terminer la leçon ». Captures `nouvelle-formulaire`, `nouvelle-arret.png`.
- Playwright `e2e/lecon-cahier.spec.ts` (7) : caméra qui suit + captures `cahier-debut/milieu/fin/plein.png`, défilement et « Suivez-moi » (remplacé en S08j), cadre au survol, « Je ne sais pas », reprise, temps en retard, figure en retard. `recette.spec.ts` : en cahier, captures après la fin du mouvement de caméra et `recette-NN-plein.png`.
