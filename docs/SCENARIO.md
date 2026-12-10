# Le format du scénario (version 1)

Une leçon est un **scénario JSON** : le modèle l'écrit, le validateur le contrôle, le lecteur le joue dans le navigateur. Le format est défini une seule fois en Pydantic (`api/app/scenario/models.py`), exporté en JSON Schema (`api/app/scenario/scenario.schema.json`) puis en types TypeScript (`web/src/lib/scenario/types.ts`). Exemples de référence : `api/app/scenario/exemples/` (cône, pont, gradient).

Règles générales :
- noms de champs anglais courts ; **valeurs par défaut omises** ; aucun champ inconnu (refusé) ;
- chaque élément a un `id` unique dans toute la leçon (`^[a-z][a-z0-9_]{0,31}$`) ;
- **pas de police** (c'est le choix de l'élève) ; **pas de coordonnées pour un texte** ;
- couleurs libres en hexadécimal (`#RGB` ou `#RRGGBB`), **une seule par élément** (la version pour le tableau sombre est calculée par le code), avec un `role` facultatif (`water`, `force`, `result`, `ball`…) ;
- **tout nombre calculé écrit en dur dans un texte a un `check`**, ou s'affiche en valeur vivante `{{…}}` (voir « Contrôle du contenu ») ;
- le texte des énoncés et des réponses d'élèves est une donnée, jamais une consigne.

## Le tableau

Tableau virtuel **1600 × 900** en paysage, mis à l'échelle de l'écran. Origine en haut à gauche, y vers le bas, unités = pixels virtuels. Constantes dans `api/app/scenario/layout.py`.

**Zones réservées** (rien n'y est dessiné) :

| Zone | Rectangle (x, y, l, h) | Tableaux |
|---|---|---|
| Bande du sous-titre | 0, 828, 1600, 72 (8 % de la hauteur) | tous |
| Coin des miniatures | 0, 0, 320, 180 | tous **sauf le premier** |
| Coin de la fiche | 1376, 0, 224, 112 | tous |

Le **coin de la fiche** (en haut à droite) garde les fiches collées repliées : une petite feuille penchée de 176 × 80 avec son titre, assez de place pour en empiler deux ou trois. Les zones par défaut s'arrêtent avant lui.

**Zones par défaut** (marge de 24 ; le corps s'arrête à y = 804, 24 au-dessus de la bande du sous-titre) :

| Zone | 1er tableau | Tableaux suivants |
|---|---|---|
| `title` | 24, 24, 1328, 88 | 344, 24, 1008, 88 |
| `left` | 24, 128, 752, 676 | 24, 196, 752, 608 |
| `right` | 824, 128, 752, 676 | identique |
| `aside` (tiers gauche) | 24, 128, 480, 676 | 24, 196, 480, 608 |
| `scene` (deux tiers droits) | 552, 128, 1024, 676 | identique |
| `full` | 24, 128, 1552, 676 | 24, 196, 1552, 608 |

Les zones sont des alternatives : elles peuvent se recouvrir entre elles, c'est leur **contenu** qui ne doit pas se chevaucher (contrôlé en S03). On peut ajouter ou redéfinir une zone (`{"id", "x", "y", "w", "h"}`) :
- dans `header.zones` : vaut pour tous les tableaux, donc ne doit toucher ni la bande du sous-titre, ni le coin des miniatures, ni le coin de la fiche ;
- dans `board.zones` d'une étape qui ouvre un tableau : vaut pour ce tableau seulement (le premier tableau peut utiliser le coin des miniatures, jamais celui de la fiche).

**Plusieurs tableaux** : une étape peut commencer par `"board": {"id": "b2"}` ; le tableau précédent se rétracte en miniature. La première étape ouvre toujours un tableau. Un élément appartient au tableau ouvert quand il est dessiné ; on ne peut plus le désigner depuis un autre tableau.

## Les éléments

Deux familles, discriminées par `type`.

**Textes** — placés par le code, jamais en coordonnées. Champ `at` :
- `{"zone": "left"}` : rangé de haut en bas dans la zone ;
- `{"near": "f1", "side": "below", "gap": 16}` : à côté d'un élément déjà dessiné (`side` : `above`, `below` (défaut), `left`, `right` ; `gap` défaut 16). `near` accepte aussi un **point d'accroche** de symbole (`"camion.cabine"`, `"roi.feet"` : le texte se place à côté de ce point) et une **partie de moteur** (`"arbre.m"`, `"eff.r2"` : à côté de la boîte de la partie ; `"eff"` seul : à côté du moteur entier) ;
- `{"center": [x, y], "w": 480}` : centré sur un point — **produit par les moteurs** (cellules, nœuds, étiquettes), le modèle ne l'écrit pas.

Les textes de la zone `title` sont écrits **penchés** (rotation −0,8° autour du centre de leur boîte, inclinaison −6°) ; le validateur contrôle la boîte tournée. La zone `title` commence à y = 30 (hauteur 84) pour laisser la place à la rotation.

| `type` | Champs | Remarques |
|---|---|---|
| `text` | `text`, `at`, `size` (`s`, `m` défaut, `l`, `xl`), `checks` | LaTeX en ligne entre `$…$` ; valeur vivante `{{expr}}` |
| `math` | `tex`, `at`, `size`, `checks` | formule affichée (MathJax) |
| `list` | `items` (1 à 8), `at`, `ordered`, `size`, `checks` | puces ou numéros |
| `note` | `title`, `lines` (≤ 8), `sketch` (≤ 12 dessins), `open` (vrai par défaut) | **fiche collée** : repliée dans le coin de la fiche ; dessinée, elle s'affiche **dépliée par-dessus le tableau** pendant le temps où elle est introduite, puis se replie (`open: false` : directement repliée) ; l'élève la rouvre d'un clic. Croquis en coordonnées locales 280 × 180. Le contenu déplié n'est pas soumis au contrôle des chevauchements |

**Dessins** — en coordonnées libres. Style commun : `color`, `role`, `width` (3), `dash` ; formes pleines : `fill`, `fill_opacity` (1).

| `type` | Champs |
|---|---|
| `line`, `arrow` | `x1`, `y1`, `x2`, `y2` ; flèche : `head` (`end`, `both`) |
| `path` | `d` (données SVG : commandes et nombres seulement) |
| `circle` | `cx`, `cy`, `r` |
| `ellipse` | `cx`, `cy`, `rx`, `ry` |
| `rect` | `x`, `y`, `w`, `h`, `rx` (coins arrondis) |
| `polygon` | `points` `[[x, y], …]`, `closed` (vrai ; faux = ligne brisée) |
| `point` | `x`, `y`, `r` (5) |
| `axes` | `x`, `y`, `w`, `h` (boîte sur le tableau), `xr`, `yr` (plages de données `[min, max]`), `xlabel`, `ylabel`, `ticks`, `grid` |
| `curve` | `on` (un repère, obligatoire), `fn` (y = fn(var)) **ou** `px` + `py` (paramétrée), `var` (`x`), `domain` `[début, fin]` |
| `brace` | `x1`, `y1`, `x2`, `y2` (accolade, bombée à gauche du sens de tracé) |
| `group` | `items` (dessins), `dx`, `dy`, `rotate` (degrés), `scale`, `ox`, `oy` (centre de rotation et d'échelle) ; `anchors` rempli par l'expansion d'un `use` |
| `dimension` (S05b) | cote : `x1`, `y1`, `x2`, `y2` (ou `from` / `to`), `offset` (décalage à gauche du sens de tracé, lignes d'attache si ≥ 12), doubles flèches ; sa valeur est un texte ancré `near` la cote |
| `guide` (S05b) | ligne de rappel pointillée fine : `x1`… (ou `from` / `to`), `links` (ids qu'elle peut toucher sans chevauchement déclaré) |
| `waves` (S05b) | vagues : `x`, `y` (1re rangée), `w`, `rows` (3), `amp` (5), `length` (36), `gap` (12) |
| `arc` (S05b) | arc fléché (moment, rotation) : `cx`, `cy`, `r`, `start`, `end` (degrés, sens horaire à l'écran depuis l'axe x), `head` (`end`, `both`, `none`) |
| `use` (S05b) | symbole : `symbol` (`lib:<nom>` ou un nom de `header.symbols`), `x`, `y`, `scale`, `rotate`, `flip` (miroir gauche-droite), `color` (traits), `fill` (remplissage principal), `params` |

Remplissages (S05b) : `fill2` (dégradé vertical, `fill` en haut, `fill2` en bas) ou `hatch` (`angle`, `gap` : hachures dans la couleur de `fill`). Flèche de force : `arrow` avec `style: "force"` (pointe pleine, trait épais ; étiquette = texte ancré). Extrémités par points d'accroche : `line`, `arrow`, `dimension`, `guide` acceptent `from` / `to` = `"<id d'un use>.<point d'accroche>"`, remplacés par des coordonnées avant la validation.

**Symboles (S05b).** `header.symbols` : `[{name, items (dessins en coordonnées locales, origine = point de pose), anchors {nom: [x, y]}}]`, dessinés une fois, réutilisés par `use`. La bibliothèque intégrée (`lib:…`, un fichier JSON par domaine dans `api/app/scenario/symbols/`, liste dans `docs/SYMBOLES.md`, page `/dev/symboles`) suit le même format, avec en plus `params` (`default`, `choices` ou `min` / `max`, `values` pour donner un nombre à un choix), et par dessin `if` (gardé pour certaines valeurs), `repeat` (`{var, count}`) et `main` (remplissage remplacé par `use.fill`) ; chaque symbole porte `alias` (fr, en), `source`, `licence`, `priority`. **Pictogrammes (lib-pictos)** : le domaine `pictos` (`pictos.json`) n'est pas listé symbole par symbole dans le prompt ; `lib:<mot>` accepte le nom d'un symbole ou un de ses alias français écrits en minuscules, sans accent, `_` entre les mots (`lib:chiot` → `chien`, `lib:goutte_d_eau` → `goutte`) ; un alias commun à plusieurs symboles va à celui qui le cite le plus tôt (L3 : dans un même domaine, un mot ne vise qu'un symbole) ; un symbole peut porter `compat` (L3, jamais envoyé au modèle : `noms` des symboles fusionnés en lui, résolus avant les alias, `anchors` par ancien nom, `params` ancien paramètre → nouveaux), pour qu'un ancien nom reste valide ; `personnage` n'est jamais atteint par un alias ; un mot inconnu est refusé avec les noms proches. **Index par domaine (L1)** : le prompt système garde une base fixe (`general`, `genie-civil`, la ligne `pictos`) ; la liste détaillée d'un autre fichier (nom du fichier = domaine : `electricite`, `medecine`…) n'est ajoutée qu'aux leçons de sa matière, devinée sans appel (`app/generation/domains.py`, au plus deux domaines, aucun si la matière est inconnue), après la base mise en cache ; tout `lib:` de la bibliothèque reste valide à la validation. Un `use` est **développé avant la validation** en un `group` de même id (le lecteur ne voit que des groupes) ; il est validé comme un groupe.

**Typographie (S05b).** Un tiret devant un nombre dans un texte devient le vrai signe moins « − » (hors `$…$` et `{{…}}`), et les valeurs vivantes négatives s'affichent avec « − ». Un indice-mot en LaTeX (`M_{max}`) est corrigé en `M_{\text{max}}` (correction signalée) ; les égalités simples s'écrivent en texte à la main (« R1 + R2 = 100 kN »), MathJax est réservé aux fractions, racines, intégrales, sommes, matrices.

`line`, `arrow`, `polygon` et `point` acceptent `on: "<id d'un repère>"` : leurs coordonnées sont alors en **unités du repère** (par ex. un point qui suit la courbe).

## Moteurs (S05c)

Six éléments décrits par des **données**, jamais par des coordonnées internes : le code calcule la disposition avec la mesure des textes (la même que le validateur), puis **développe** le moteur avant la validation (comme `use`) en morceaux ordinaires : textes centrés dans leur case (`at.center`), groupes de traits, flèches, `use` de symboles. Code : `api/app/scenario/engines.py`. Vitrine : page `/dev/moteurs` (données : `api/app/scenario/vitrine/moteurs.json`).

- **Placement** : `x`, `y` = coin haut-gauche du bloc ; `size` des textes (`s` défaut, `m`) ; `color` (traits et textes). Identifiant du moteur : 10 caractères au plus (`^[a-z][a-z0-9]{0,9}$`) ; identifiants locaux (nœuds, boîtes, événements) : 14 au plus.
- **Morceaux** : chaque morceau a l'identifiant `<moteur>_<suffixe>` et le champ `of` (le moteur d'origine, posé par le code). Entre morceaux d'un même moteur, les traits peuvent se toucher (structure voulue) ; un texte est contrôlé contre le trait seul des formes remplies (boîte, barre, étage) et contre tout le reste. Un identifiant local qui produit le même morceau qu'une partie réservée est refusé (« also a part name »).
- **Parties** : chaque moteur a des parties nommées (une ligne de tableau, une branche d'arbre, une boîte…). `draw` d'un moteur dessine toutes ses parties, ou seulement `"parts": [...]` ; l'action **`{"do": "reveal", "id": "arbre", "parts": ["mp", "mn"]}`** dessine les suivantes, **dans la même étape**. Une partie demandée amène ce dont elle dépend (une cellule amène les traits de sa ligne, une flèche ses deux boîtes). `highlight`, `point` et `erase` acceptent `"<moteur>.<partie>"` (et `erase` le moteur entier) ; une étape suivante peut encore nommer une partie (retrouvée par l'identifiant de ses morceaux).
- **12 actions écrites** au plus par temps (contrôlé avant le développement) ; après développement, un temps peut en compter jusqu'à 400.

### `table` — tableaux
Parties : lignes `r0` (en-tête), `r1`… ; cellules `r<i>c<j>` (colonne 0 = libellés).
- `kind: "variation"` : `xs` (valeurs de x), `signs` = [la ligne de f′] avec une marque par case (2n − 1 cases : valeurs et intervalles ; `+` / `-` sur un intervalle, `0`, `||` ou `""` sur une valeur), `var` = la ligne de f : `values` (une par x ; `"||"` valeur interdite, `"a||b"` limites de part et d'autre de la double barre), `trend` facultatif (`up` / `down`). Les flèches suivent le signe de f′ ; **refusé** : une flèche qui contredit le signe, des valeurs numériques qui montent sur un intervalle où f′ < 0.
- `kind: "sign"` : lignes des facteurs puis ligne du produit ; **refusé** : un produit faux.
- `kind: "grid"` : `head` (coin puis en-têtes), `rows` (`label`, `cells`) ; `total: true` ajoute la ligne et la colonne « Total » calculées (nombres seulement).
```json
{"type": "table", "id": "tv", "kind": "variation", "x": 360, "y": 260,
 "xs": ["$-\\infty$", "1", "$+\\infty$"],
 "signs": [{"label": "$f'(x)$", "signs": ["", "-", "0", "+", ""]}],
 "var": {"label": "$f(x)$", "values": ["$+\\infty$", "-2", "$+\\infty$"]}}
```

### `tree` — arbres et graphes
Parties : chaque nœud (le nœud, la branche qui y mène, son étiquette, son résultat) ; `to_<feuille>` = le chemin depuis la racine (à surligner) ; `e<k>` = arête k d'un graphe ; `l<k>` = couche k d'un réseau.
- `kind: "probability"` : `nodes` (`id`, `parent`, `label`, `p`, `result`) ; racine sans `label` = un point ; **refusé** : des probabilités numériques issues d'un même nœud dont la somme ≠ 1 (`0,3`, `1/4`, `$\frac{1}{4}$`, `30 %` sont lus ; une lettre `$p$` n'est pas contrôlée).
- `kind: "hierarchy"` : organigramme, arbre de décision ou de recherche (nœuds encadrés).
- disposition : `dir` `right` (défaut) ou `down`, `gap` entre niveaux ; feuilles dans l'ordre d'écriture, parent au milieu de ses enfants : **pas de croisement**.
- `kind: "graph"` : sommets sur un cercle (disposition déterministe), `edges` (`a`, `b`, `label`), `directed`.
- `kind: "network"` : `layers` (neurones par couche), `layer_labels` ; connexions complètes.
- un nœud peut porter un **symbole** (`symbol: "lib:personnage"`), posé en bas au centre d'une case de 64 × 84.
```json
{"type": "tree", "id": "arbre", "kind": "probability", "x": 380, "y": 220, "nodes": [
  {"id": "o"}, {"id": "m", "parent": "o", "label": "malade", "p": "0,1"},
  {"id": "s", "parent": "o", "label": "sain", "p": "0,9"}]}
```

### `flow` — boîtes et flèches
Parties : chaque boîte ; `a<k>` = flèche k. Boîtes : `text`, `shape` (`rect`, `round` défaut, `diamond` décision, `oval` début/fin, `parallelogram` entrée/sortie : formes ISO 5807), `fill`, `row` / `col` facultatifs. Flèches : `a`, `b`, `label` (un verbe : « entraîne », « nomme »), `dash`.
- disposition : en couches suivant les flèches (`dir` `down` défaut ou `right`), ou la grille donnée si toutes les boîtes ont `row` et `col` ; l'étiquette d'une flèche se place au premier endroit libre le long de la flèche, d'un côté ou de l'autre.
- `preset: "actantiel"` : boîtes `destinateur`, `objet`, `destinataire`, `adjuvant`, `sujet`, `opposant` (rôle écrit devant le texte), flèches ajoutées si absentes.
- `preset: "pyramide"` : boîtes = étages du haut vers le bas (Kelsen, Maslow), chaque étage plus large du même pas (pyramide tronquée).
```json
{"type": "flow", "id": "causes", "dir": "right", "x": 120, "y": 200, "boxes": [
  {"id": "crise", "text": "Crise financière"}, {"id": "rev", "text": "Révolution de 1789", "shape": "rect"}],
 "arrows": [{"a": "crise", "b": "rev", "label": "provoque"}]}
```

### `timeline` — frise à registres
Parties : `axis`, `reg<k>` (étiquette du registre k), chaque événement, période et durée. Axe à échelle fixe de `start` à `end`, longueur `w`, une graduation tous les `step` (`unit` : `year`, `century` → « XVIIIe s. », `step`) ; `breaks` : tranches retirées de l'axe (zigzag) ; `registers` (`label`, `color`) superposés au-dessus de l'axe ; `periods` (barres), `events` (points, avec `symbol` et `params` facultatifs), `spans` (flèches de durée sous l'axe), chacun avec `lane` (registre). Les étiquettes d'un registre se rangent en sous-lignes sans se toucher. **Refusé** : une date hors de l'axe ou dans une rupture.
```json
{"type": "timeline", "id": "frise", "x": 60, "y": 190, "w": 1100, "start": 1770, "end": 1820, "step": 10,
 "registers": [{"label": "Politique"}, {"label": "Société"}],
 "periods": [{"id": "rev", "start": 1789, "end": 1799, "label": "Révolution"}],
 "events": [{"id": "bast", "date": 1789, "label": "Prise de la Bastille", "lane": 1}]}
```

### `crowd` et `icon_array` — foules et proportions
- `crowd` : `n` bonshommes (≤ 30) variés (âge, expression, sexe, sens) tirés de `seed` (déterministe), `per_row`, `scale`. Parties `p<k>`.
- `icon_array` : grille de `n` silhouettes (≤ 100, `cols` ≤ 16), colorées par groupe (`groups` : `label`, `count`, `color`, `age`), dans l'ordre des groupes ; légende automatique « plus de 60 ans : 30 sur 100 (30 %) » (`legend`). `style: "bonhomme"` (≤ 30) : des bonshommes de l'âge du groupe. **Refusé** : des effectifs dont la somme ≠ `n`. Parties : rangées `r<k>`, `legend`.
```json
{"type": "icon_array", "id": "foule", "x": 80, "y": 170, "n": 100,
 "groups": [{"label": "malades", "count": 10}, {"label": "sains", "count": 90}]}
```

## Étapes, temps et actions

Une étape : `id`, `kind` (`explain` = explique, `question`), `board` (facultatif), `beats` (1 à 20 temps), `question` (obligatoire si et seulement si `kind` vaut `question`), `overlaps`.

Un **temps** (`beat`) = une phrase dite (`say`, non vide) + les actions faites pendant qu'elle est dite (`do`, discriminées par `do`) :

| `do` | Champs | Effet |
|---|---|---|
| `draw` | `el`, `fade` | écrit ou trace l'élément ; `fade: true` le fait apparaître d'un coup |
| `erase` | `ids` | efface |
| `highlight` | `id`, `color` | surligne jusqu'à la fin de l'étape (question et solution comprises) |
| `point` | `id` | Gribou pointe l'élément |
| `animate` | `var`, `to`, `dur` (s, ≤ 60), `ease` (`smooth`, `linear`) | fait varier une variable jusqu'à `to` |
| `clock` | `var`, `rate` (unités/s, 0 = arrêt) | fait courir une variable jusqu'à sa borne |
| `set` | `var`, `value` | fixe une variable tout de suite |
| `circle`, `underline`, `mark`, `box`, `tick` | `id`, `text`?, `nth`?, `color`? | mise en valeur au feutre qui **reste** (S08g, voir « Gras et mises en valeur ») |

Une action ne désigne qu'un élément **déjà dessiné** (temps précédent, ou action précédente du même temps), **pas effacé** et **sur le tableau courant**.

**Superpositions voulues** : `overlaps: [{"ids": ["water", "cone_l"], "why": "l'eau touche la paroi"}]`, sur l'étape où la superposition apparaît (elle vaut ensuite jusqu'à la fin). Tout le reste doit être sans chevauchement, y compris pendant les animations (voir « Contrôle géométrique »).

### Gras et mises en valeur (S08g)

**Gras** : `"bold": true` sur un `text` ou une `list` écrit tout l'élément en gras ; `**…**` dans un texte (ou un item de liste) met quelques mots en gras : `"Un réservoir **conique**"`. Jamais à l'intérieur d'une formule `$…$` ni d'une valeur vivante `{{…}}`. Les **titres de section** sont en gras par défaut (`{"do": "section", "title": "…", "bold": false}` pour les écrire en maigre). Mesure : graisse 700 pour Caveat et Lexend, gras simulé pour Shadows Into Light Two et Kalam, mesuré 4 % plus large (`metrics.BOLD_FAKE`) ; le lecteur étire ce gras simulé à la même largeur.

**Mises en valeur** : tracées au feutre pendant la phrase, elles **restent** au tableau jusqu'à ce que leur cible soit effacée (comme sur une copie de prof ; `highlight`, lui, reste temporaire et s'efface en fin d'étape).

| `do` | Effet | Cibles |
|---|---|---|
| `circle` | ellipse faite main autour (elle ne se referme pas tout à fait) | élément, `moteur.partie`, morceau de texte |
| `underline` | trait sous la cible, légèrement penché | idem |
| `mark` | surligneur fluo (jaune translucide) sous la cible | idem |
| `box` | encadré fait main autour d'un bloc (le résultat final) | `text`, `math`, `list` entiers seulement |
| `tick` | coche ✓ au bout de la (dernière) ligne | élément, partie, morceau de texte |

- `id` : un élément (texte, formule, dessin), ou une partie de moteur (`"tab.r1c2"` : une case de tableau ; l'ellipse entoure toutes les pièces de la partie) ;
- `text` : un **morceau** d'un texte ou d'un item de liste (sans les `**`), sa 1re occurrence, ou la `nth` (1, 2…) ; il peut contenir une formule ou une valeur vivante **entière**, jamais en couper une ; coupé par un passage à la ligne : une pièce par ligne (une ellipse par ligne) ;
- `color` : facultative (défaut : feutre rouge, fluo jaune).

Exemples :

```json
{"do": "circle", "id": "t_goal", "text": "$\\frac{dh}{dt}$"}
{"do": "mark", "id": "t_slower", "text": "elle diminue"}
{"do": "underline", "id": "f_ratio"}
{"do": "circle", "id": "tab.r1c2"}
{"do": "box", "id": "f_result"}
{"do": "tick", "id": "plan", "text": "Calcul du volume"}
```

**Refus clairs** : cible inconnue, effacée ou pas encore dessinée ; morceau introuvable (« 'butane' is not in the text »), `nth` trop grand, morceau qui coupe une formule ou une valeur ; `box` sur un dessin ou une partie (« circle a drawing instead »), `box` avec `text` ; `text` sur un dessin ou une formule.

**Contrôle géométrique** : une mise en valeur peut **déborder** un peu de sa cible (ellipse 10 × 6 px, encadré 8 px, soulignement sous l'encre, coche après la ligne) sans jamais compter comme un chevauchement ; elle ne doit pas sortir de sa figure ni de sa colonne (12 px de tolérance, `marks.MARK_ROOM`), sinon erreur `mark` (non corrigée : marquer un morceau plus court, ou souligner).

**Rythme** : `circle` 0,6, `underline` 0,5, `mark` 0,6, `box` 0,7, `tick` 0,3 (`clock.MARK_WEIGHTS` = `timing.MARK_WEIGHTS`). La caméra va voir la cible comme pour `highlight` (une figure dans laquelle on entoure est « concernée »).

**Lecteur** (`/scenario/preparer`, `layout.marks`) : par clé `"<do>|<id>|<text>|<nth>"`, `{"kind", "pieces": [[x, y, w, h]…], "in"?, "spans"?}` ; `pieces` en coordonnées du cahier (repère local de la figure si `in`), une par ligne écrite d'un texte ; `spans` (`item`, `line`, `from`, `to` : caractères de la ligne sans les `**`) pour que le navigateur remesure le morceau avec la police choisie.

## Questions

```json
"question": {
  "ask": "Combien vaut $\\frac{dh}{dt}$ quand $h = 5$ ft ?",
  "at": {"zone": "calc"},
  "answer": {"type": "number", "value": 0.159, "tol": 0.003, "unit": "ft/min"},
  "hints": ["Remplace dV/dt par 2 et h par 5."],
  "solution": [{"say": "…", "do": [ … ]}]
}
```

- `ask` : l'énoncé, écrit sur le tableau dans l'encadré « À toi » placé par `at`.
- `answer` (discriminée par `type`) :
  - `number` : `value`, `tol` (absolue ; absente = 1 % relatif), `unit` (unité connue), `expr` (facultatif : le calcul qui donne `value`, vérifié comme un `check`) ;
  - `expr` : `value`, expression comparée symboliquement (SymPy, S03), symboles libres permis ;
  - `choice` : `index` (à partir de 0) dans `choices` (2 à 6, **QCM**, uniquement avec ce type) ;
  - `text` : `criteria` (1 à 5 critères de correction).
- `hints` : 1 ou 2 indices, donnés après une erreur.
- `genre` (facultatif, R7) : `predire`, `calcul`, `qcm` ou `completer` ; en mode « Je participe » au fil, une question par étape (sauf l'introduction et « À retenir »), jamais deux fois le même genre d'affilée ; absent, le code le déduit de la réponse.
- `solution` : des temps joués si l'élève passe ou échoue deux fois. Les éléments dessinés dans la solution n'existent que si elle a été montrée : les étapes suivantes ne peuvent pas les désigner.

## Variables, définitions et liaisons

Dans l'en-tête :
- `consts` : constantes de l'énoncé `{"name", "value", "unit"}` (par ex. `a = 1`, `b = -3`), utilisables dans toutes les expressions ;
- `vars` : variables animées `{"name", "unit", "init", "min", "max"}` (`min < max`, `init` dans les bornes) ; seules elles peuvent être animées ;
- `defs` : grandeurs calculées `{"name", "expr", "unit"}`, à partir des variables et des définitions précédentes (par ex. `h = cbrt(75 * t / (2 * pi))`).

Une **liaison** relie un attribut d'élément à une expression : toute valeur géométrique (coordonnée, taille, `dx`, `rotate`, bornes du `domain` d'une courbe, point d'un polygone) peut être un nombre **ou** une chaîne d'expression. Exemples : `"cy": "700 - 40 * h"` (surface de l'eau), `"dx": "60 * a"` (camion), `"domain": [0, "t"]` (courbe qui se construit). Dans un texte ou une formule, `{{expr}}` ou `{{expr:n}}` (n décimales) affiche une valeur vivante : `"h = {{h:1}} ft"`. Les expressions sont évaluées par le code (chiffres justes), jamais par `eval`.

### Grammaire des expressions

Chaîne de 200 caractères au plus, caractères permis : chiffres, lettres, `_`, espace, `+ - * / ^ ( ) . , < > = !`.

```
expr     := cond
cond     := sum (("<" | "<=" | ">" | ">=" | "==" | "!=") sum)?
sum      := product (("+" | "-") product)*
product  := unary (("*" | "/") unary)*
unary    := "-" unary | power
power    := atom ("^" unary)?          (associatif à droite : 2^3^2 = 2^9)
atom     := number | name | name "(" expr ("," expr)* ")" | "(" expr ")"
number   := chiffres ["." chiffres] [("e" | "E") ["-"] chiffres]
name     := lettre (lettre | chiffre | "_")*
```

- Noms permis : les variables, les définitions, la variable locale d'une courbe (`var`, `x` par défaut), les constantes `pi` et `e`.
- Fonctions : `sin cos tan asin acos atan atan2 sinh cosh tanh exp ln log10 sqrt cbrt abs sign min max clamp floor ceil round`, et `if(cond, a, b)`, `and(a, b)`, `or(a, b)`, `not(a)`. Une comparaison vaut 1 (vrai) ou 0 (faux).
- Parseur et évaluateur écrits à la main (`expr.py`) : l'expression est découpée en jetons, analysée en arbre puis calculée avec une table fixe de fonctions ; jamais `eval`, `exec`, `compile`, d'attribut ni d'appel hors liste. Arbres et résultats sont mis en cache par expression.
- Erreurs claires : nom ou fonction inconnus, syntaxe (`unexpected '*'`), nombre d'arguments, division par zéro, domaine (`sqrt` ou `ln` d'un négatif, puissance fractionnaire d'un négatif), valeur infinie.
- Valeur vivante sans décimales précisées (`{{h}}`) : au plus 2 décimales, zéros finaux retirés ; virgule décimale en français.

## Génération progressive

Le scénario est `{"header": …, "steps": […]}`. Le modèle écrit d'abord l'**en-tête** :
- `version` (1), `lang` (`fr`, `en-GB`…), `title`, `mode` (`exercise` = Mon exercice, `notion` = Une notion, `exam` = Mon examen) ;
- `plan` : les étapes prévues `{"id", "title", "kind", "dur"}` (durée estimée en secondes) ;
- `vars`, `consts`, `defs`, `zones`.

Puis les **étapes une par une**, dans l'ordre du plan (même `id`, même `kind`). Chaque étape est **autonome** : elle ne désigne que l'en-tête ou des éléments des étapes précédentes. Le code valide chaque étape seule (`validate_step(étape, en-tête, étapes_précédentes)`) : la leçon démarre sur la première pendant que les suivantes s'écrivent.

## Ce que contrôle la validation de structure (S02)

Structure (Pydantic) : types, champs inconnus, bornes, longueurs, motifs (identifiants, couleurs, expressions), question ↔ `kind`, QCM ↔ réponse `choice`. Contexte (`check.py`) : identifiants uniques, éléments, variables et zones existants, références vers le passé seulement, tableau courant, éléments effacés ou seulement dans une solution, étapes conformes au plan, zones hors des zones réservées, points en coordonnées numériques directes hors de la bande du sous-titre, du coin des miniatures et du tableau. Chaque erreur donne son chemin, avec les `id` entre accolades :

```
steps[0]{s1}.beats[0].do[0].el{title}.x: Extra inputs are not permitted
steps[1]{s2}.beats[0].do[1].el{surface}.cy: unknown function 'eval' in 'eval(h)'
```

Contraste, LaTeX, calculs et réponses : voir « Contrôle du contenu (S03b) ».

## Tailles et placement des textes

Tailles en pixels virtuels : `s` = 24, `m` = 32, `l` = 44, `xl` = 60. Chaque caractère est mesuré avec **la plus large des quatre polices** proposées à l'élève (Shadows Into Light Two, Kalam, Caveat, Lexend ; fichiers et licences OFL dans `api/app/assets/fonts/`, lus avec `fontTools`) ; hauteur d'une ligne = la plus haute des quatre (environ 1,6 × la taille). Les formules LaTeX ont une boîte estimée par `tex.py` (modèle de boîtes de TeX avec les métriques de la police mathématique **MathJax-Fira**, ronde et sans empattements, depuis S07c ; depuis S08i, chaque lettre, chiffre ou opérateur courant compte la plus large de MathJax-Fira et des polices manuscrites, car le lecteur écrit les formules dans la police de l'élève — `handmath.py`), **calibrée sur MathJax** : jamais plus petite que la vraie boîte, au plus 40 % plus grande (en pratique 2 à 27 %) ; une formule fait au moins une ligne de haut ; le navigateur revérifie (S04). Une marge de 4 px entoure chaque texte.

Règles de rangement (`layout.py`, à reproduire à l'identique par le lecteur) :
- **dans une zone** : aligné à gauche, sous l'élément le plus bas de la même zone encore visible (ou en haut de la zone s'il n'y en a pas), 16 px plus bas. Effacer un élément du milieu ne fait pas remonter les suivants ; tout effacer fait repartir du haut. Un texte trop long passe à la ligne à la largeur de la zone (une formule `$…$` n'est jamais coupée ; la ponctuation haute après une espace, « ? ! : ; » », reste avec le mot qui la précède, et « « » avec le mot qui le suit — S07 ; une unité ou un symbole qui suit un nombre ou une valeur vivante, « 20 € », « 1,1 g/L », « 5 V », « 25 °C », et un groupe de milliers, « 1 000 », ne passent jamais seuls à la ligne — S07c, liste des unités de `units.py`) ;
- **à côté d'un élément** (`near`) : centré sous ou au-dessus de sa boîte d'encre, ou centré verticalement à gauche ou à droite, à `gap` px ; il suit l'élément s'il bouge ; passage à la ligne à 480 px ;
- **valeur vivante** `{{expr}}` : mesurée avec sa valeur la plus large sur les plages `[min, max]` des variables ;
- **encadré « À toi »** d'une question (`ask:<étape>`) : étiquette, énoncé, puis les choix en pastilles côte à côte (« A. … »), placé par `question.at` ; il apparaît après les temps de l'étape et disparaît à la fin de l'étape ;
- les éléments d'une **solution** gardent leur place même si la solution n'est pas montrée (une seule mise en page pour les deux parcours).

Repères (`axes`) : axes en bas et à gauche du cadre, avec flèches ; graduations « rondes » (pas de 1, 2 ou 5 × 10ⁿ, environ 5 par axe) en taille `s`, sous l'axe horizontal et à gauche de l'axe vertical ; `xlabel` aligné à droite sous les graduations, `ylabel` au-dessus de la flèche verticale. Une courbe est coupée au cadre de son repère.

## Contrôle géométrique (S03)

`validate.py` rejoue la leçon (`timeline.py`) et contrôle **chaque instant échantillonné, tableau par tableau** :
- un instant à la fin de chaque temps, et un juste avant chaque effacement ; les actions d'un temps se font dans l'ordre ;
- `animate` : la variable va de sa valeur à `to` ; `clock` : elle court vers sa borne (`max` si `rate > 0`, `min` sinon) ; la durée d'un temps n'étant connue qu'une fois dit, la variable peut ensuite valoir n'importe quoi entre son départ et la borne, jusqu'au prochain `set` ou `animate` ; `rate: 0` l'arrête quelque part dans cette plage ;
- un mouvement est échantillonné en **13 points** (début, fin et 11 intermédiaires), toutes les variables en même temps : un dessin qui bouge (camion) est contrôlé sur toute sa trajectoire.

Contrôles sur l'**encre** réelle (traits avec leur épaisseur, surfaces remplies, boîtes des textes), pas sur les boîtes englobantes :
- tout reste dans le tableau (`out_of_board`) ; rien dans les zones réservées (`reserved`) ;
- aucun chevauchement entre éléments visibles en même temps, sauf paires déclarées dans `overlaps` (`overlap`) ; se toucher compte ; une déclaration entre un texte et un dessin laisse le texte posé sur un remplissage ou proche d'un contour (étiquette dans un cercle), **jamais traversé par un trait** : le trait est comparé à l'emplacement des lettres (boîte sans sa marge ni l'espace au-dessus et au-dessous des lettres, coins coupés) — S07c, « J(w) » traversé par sa courbe ;
- zone qui déborde, en hauteur ou en largeur (`zone_overflow`) ; expression qui échoue à un instant (`expr`).
- mini-étape d'une intervention (page annexe, `q1`…) qui vise un élément du cahier : `highlight`, entourage, `point_at`, `erase`, `near`, `in`, `on` (`annex`, S13k2) : la caméra sortirait de la page.

**Corrections automatiques** des petits cas : un texte placé à côté d'un élément change de côté ou d'écart (+16, +32, +48 px) ; un texte de zone passe dans une autre zone assez large du tableau (la plus proche d'abord). Le code essaie d'abord les textes ancrés, garde l'essai qui laisse le moins d'erreurs, recommence, et s'arrête quand plus rien ne s'améliore (au plus 40 essais). Les dessins ne sont jamais déplacés.

**Rapport** : `validate_scenario(brut)` et `validate_step(brut, en-tête, étapes_précédentes)` (génération progressive : seuls les instants et les textes de la nouvelle étape sont concernés) rendent `ok`, les **corrections faites**, les **erreurs** à renvoyer au modèle et le scénario (ou l'étape) corrigé. Les erreurs de structure (S02) sortent avec le type `schema`. Format compact, prévu pour le prompt de reprise (S08) :

```json
{"ok": false,
 "fixes": [{"step": "s1", "id": "lbl_h", "msg": "side right -> above ('lbl_h' and 'f_deriv' overlap)"}],
 "errors": [{"type": "overlap", "step": "s1", "beat": "beats[1]", "ids": ["cone_l", "crate"],
             "msg": "'cone_l' and 'crate' overlap",
             "suggest": "move `crate` 136 px right, or declare the overlap with `cone_l` if wanted"}]}
```

`beat` vaut `beats[i]`, `question` (l'encadré « À toi ») ou `solution[i]`. Suggestions chiffrées : « move `id` N px <sens> » pour un dessin, « use zone `z` » ou « erase … first » pour une zone pleine, autre côté ou plus grand écart pour un texte ancré.

## Contrôle du contenu (S03b)

Avant la géométrie, `validate.py` contrôle le contenu (`content.py`) des éléments de la leçon (ou de la nouvelle étape) :

**Contraste** (`colors.py`). Deux fonds : tableau clair `#FAFAF7` (blanc cassé) et tableau sombre `#1E232A` (anthracite légèrement bleuté). Rapport WCAG :
- texte (`text`, `math`, `list`, fiche, et repère `axes`, dont les graduations sont du texte) : au moins **4,5:1** ; trait (`line`, `arrow`, contours, `point`…) : au moins **3:1** ;
- remplissage, mélangé au fond selon `fill_opacity` : il porte du sens quand il a la même couleur que le trait (forme pleine) : **3:1** ; sinon il est décoratif (le trait dessine la forme) : pas de minimum ;
- sur fond **clair**, une couleur qui échoue est assombrie en OKLCH (même teinte, luminosité baissée, saturation réduite seulement pour rester affichable) : **correction automatique** si le changement reste petit (luminosité −0,25 au plus, au moins la moitié de la saturation gardée), sinon erreur `contrast` avec « darken `id` to #… » ;
- sur fond **sombre**, chaque couleur qui échoue reçoit une **version sombre** calculée de la même façon (luminosité montée) ; un remplissage décoratif reçoit une version avec le même contraste que sur fond clair (un pastel reste discret). Le scénario ne donne jamais deux couleurs. La table est rendue avec le rapport, seulement pour ce qui change : `"dark": {"water": {"fill": "#1E4258"}, "h_val": {"color": "#3B91CD"}}` ;
- la couleur d'un surlignage (`highlight`) n'est pas contrôlée (fond translucide sous le texte).

**LaTeX** (`tex.py`, erreurs `tex`). `math.tex` et chaque `$…$` des textes, listes, fiches, énoncés, choix et indices passent une **liste blanche** : lettres grecques, opérateurs et relations courants, `\frac` `\dfrac` `\tfrac` `\binom`, `\sqrt[n]{}`, indices et exposants, `\left…\right` et `\big`…, accents (`\vec`, `\hat`, `\overline`…), `\text`, `\mathrm`, `\operatorname`, fonctions (`\sin`, `\ln`, `\lim`…), `\sum`, `\int`, espaces (`\,` `\;` `\quad`), environnements `matrix`, `pmatrix`, `bmatrix`, `vmatrix`, `cases`, `aligned`, `gathered`. Refusés, avec le nom fautif : commande inconnue, commande dangereuse (`\def`, `\newcommand`, `\href`, `\require`, `\color`…), accolades déséquilibrées, `\left` sans `\right`, environnement non fermé, `&` ou `\\` hors environnement, argument manquant, double exposant, `$` impair dans un texte (écrire « dollars » plutôt que « $ »). Les valeurs vivantes `{{…}}` comptent comme des nombres.

Calibrage : `web/scripts/measure-math.mjs` (MathJax 4 en Node, police MathJax-Fira, sortie SVG ; métriques des caractères relevées par `web/scripts/fira-metrics.mjs`) mesure la vraie boîte de toutes les formules des exemples et d'une liste de formules variées, et écrit `api/tests/fixtures/math_boxes.json` (en em) ; un test vérifie l'encadrement, la CI vérifie que le fichier est à jour (`node scripts/measure-math.mjs --check`). À relancer (`npm run measure:math`) après toute modification des formules des exemples.

**Calculs justes** (`checks.py`, erreurs `calc`). Un texte, une formule, une liste ou une fiche peut porter `checks` : `[{"expr": "b^2 - 4*a*c", "value": 25, "tol": …}]` affirme qu'une valeur écrite en dur est juste. Symboles : constantes (`consts`), définitions, et variables **à leur valeur au moment où l'élément est dessiné** (une variable qui bouge alors, ou libre après une horloge, est refusée : afficher la valeur en `{{…}}`). `tol` absente : une demi-unité du dernier chiffre écrit (`0.159` → 0,0005), exact pour un entier. Le calcul est fait par **SymPy construit à partir de l'arbre du parseur** (`expr.py`) : jamais `sympify`, `parse_expr` ni `eval` ; les nombres deviennent des fractions exactes (0,1 = 1/10). Message : « 'delta' says 26, computed 25 (b^2 - 4*a*c) », avec la bonne valeur ou `{{expr}}` en suggestion. Règle du futur prompt (S08) : **tout nombre calculé écrit en dur a un `check`, sinon il s'affiche en `{{…}}`**.

**Réponses attendues** (`answers.py`, erreurs `answer`, `beat` = `question`) :
- `number` : unité connue (unités SI et courantes, préfixes, produits `·`, quotients `/`, puissances `^2` ou `²` : `ft/min`, `kN·m`, `m/s^2`, `cm²`, `km/h`, `€`, `%`…), sinon l'omettre pour un dénombrement ; `tol` au plus la moitié de la valeur, `0` seulement pour un entier ; `expr` recalculé (tolérance : `tol`, ou 1 %) ;
- `expr` : expression valide pour le parseur, convertible en SymPy (symboles libres permis) ;
- `choice` : tous les choix différents (casse et espaces ignorés).

`check_answer(attendue, réponse)` (pour S12) : nombre (tolérance, virgule ou point, fraction `1/2`, espace des milliers, unité facultative mais juste si donnée), expression (équivalence symbolique par SymPy après le parseur ; `2x`, `(x-1)(x+1)`, `x²` acceptés), choix (index, lettre `B` ou texte du choix). Texte libre : `correct` vaut `None` (jugé par le modèle en S12).

**Endpoint et ligne de commande** :
- `POST /scenario/valider` : corps = le scénario JSON (512 Ko au plus) ; réponse 200 `{"ok", "fixes", "errors", "scenario" (corrigé), "dark"}` ; 413 si trop gros, 422 si le JSON est illisible ou n'est pas un objet (`{"detail": "…"}`). Un scénario invalide rend 200 avec `ok: false` (erreurs `schema` comprises) ;
- `POST /scenario/valider-etape` : `{"header", "previous" (étapes déjà acceptées), "step"}` → même rapport, avec `"step"` corrigée ;
- `POST /scenario/preparer` (S04) : même corps ; même rapport, plus `layout` (mise en page résolue pour le lecteur, `null` si la structure est invalide) et `metrics` (métriques verticales des polices) ; voir `docs/LECTEUR.md`. `GET /scenario/exemples/{nom}` rend un exemple de référence (`cone`, `pont`, `gradient`, `cone-cahier`…) ;
- `uv run python -m app.scenario.cli valider <fichier.json> [--no-fix] [--json]` : affiche le rapport ; code de sortie 0 si valide, 1 sinon.
- S07 : `GET /scenario/recette/{NN}` rend le scénario de recette `docs/recette/scenarios/NN-*.json` (page `/lecon/recette-NN`, dossier réglable par `RECETTE_DIR`) ; `cli index [--write | --check | --taille]` régénère les blocs du prompt `docs/PROMPT_SCENARIO.md` ; `cli recette` écrit `docs/recette/RAPPORT.md` (voir `docs/recette/README.md`).

## Mode cahier (S08d, S08f, S08f2)

`"layout": "cahier"` dans l'en-tête (défaut : `"pages"`, le format ci-dessus, toujours valide pour les anciens scénarios). Le tableau devient un **cahier infini** de 1600 de large : le modèle écrit des **blocs dans l'ordre**, **le code les range**, la caméra du lecteur suit (S08e). Presque plus de coordonnées : seulement à l'intérieur des figures, dans leur repère local. Constantes dans `layout.py` (`CahierFlow`).

**Trois zones** (S08n ; marge 24, 24 entre deux zones, hauteur illimitée), chacune se remplit vers le bas de façon indépendante :

| Zone (clé) | x, largeur | Ce qui y va |
|---|---|---|
| calculs (`text`) | 24, 624 | `text`, `math`, `list` **sans `at`**, l'encadré « À toi » (`question` sans `at`), les textes de la solution |
| figures (`figures`) | 672, 560 | les figures |
| marge (`marge`) | 1256, 320 | les blocs `aside`, les fiches collées |
| figures + marge (`wide`) | 672, 904 | figures `"large": true` |
| pleine largeur (`full`) | 24, 1552 | titres de section, figures `"large": "plein"` (ou `large` plus larges que 904) |

Rangement (16 px entre deux blocs) :
- **tailles** : les blocs des zones sont écrits ≈ 10 % plus grand (`CAHIER_SIZES_PX` : s 26, m 35, l 48 ; les textes des figures gardent 24 / 32 / 44) ;
- **police** : les blocs des zones sont coupés et mesurés (largeur, hauteur de ligne) avec **la police de l'élève** (`/scenario/preparer?police=`, Caveat par défaut) ; tout le reste (intérieur des figures, contrôle `column` de la largeur d'un bloc) garde la mesure prudente (la plus large des quatre). Sans police (`/scenario/valider`, génération) : prudent partout ;
- un **bloc de texte** se pose sous le précédent des calculs ;
- une **figure** se pose dans la zone `figures`, **alignée en haut sur le bloc de texte qu'elle accompagne** (`"with": "<id>"`), sinon sur le dernier bloc de texte écrit ; jamais au-dessus de la figure précédente (elle passe dessous). Une figure plus large que 560 (jusqu'à 600, anciennes leçons) est montrée réduite à la zone (comme `fit`) ;
- une figure **`"large": true`** de 904 de large au plus se pose sur figures + marge, alignée sur le texte en cours (les calculs continuent à côté) ; plus large, ou **`"large": "plein"`**, elle prend toute la largeur sous tout ce qui est écrit, et la suite repart dessous ;
- un **titre de section** (`{"do": "section", "title": "2. Dérivée et variations"}`, taille `l`, 32 px au-dessus) se pose **sous le dernier bloc des calculs** (et des zones que sa ligne atteint) ; il ne descend sous la plus basse des trois zones que si **sa première figure ou son premier `aside`** ne tiendrait pas à côté du texte qu'il accompagne. Son étape du plan s'affiche en cours, et elle est cochée à la fin de l'étape ;
- **effacer ne fait jamais remonter la suite** ; effacer une figure efface tout ce qui est dessiné dedans. On préfère **barrer** : `{"do": "strike", "ids": ["t_faux"]}` (trait au feutre sur un texte devenu faux ; textes seulement, ils restent en place).

**Figure** : `{"type": "figure", "id", "w", "h", "with"?, "large"? (`true` ou `"plein"`), "items": […]}` (`fit`, `shift` : posés par le code). Repère local : (0, 0) en haut à gauche de la figure, y vers le bas. Taille au plus **560 × 560** (zone `figures` ; 600 accepté et réduit), **904 × 560** (`large` à côté du texte) ou **1552 × 560** (`"plein"`). `items` (40 au plus) : tous les dessins (formes, `axes`, `curve`, `point`, `use` et `lib:`, moteurs) et des textes placés `near` un dessin de la figure ou en `center` (repère local). Le code donne `"in": "<id de la figure>"` à chaque élément ; on ajoute des éléments plus tard avec `{"do": "draw", "el": {…, "in": "fig1"}}`. Une figure apparaît d'un coup (ses éléments ont `fade`). Un repère et ses courbes sont dans la même figure. Variables animées, liaisons `{{…}}`, `checks`, questions, indices, solutions, génération progressive : inchangés.

**Refusés en mode cahier** (messages clairs) : `board`, `header.zones`, `at.zone`, un dessin hors d'une figure (sans `in`), `in` vers un élément qui n'est pas une figure (ou pas encore dessiné), `center` hors d'une figure, `with` qui ne désigne pas un bloc de la colonne `text`, une figure trop grande, `large` avec `with`, un point en coordonnées simples hors de la plus grande figure permise. En mode pages : `figure`, `in`, `section`, `strike` et un texte sans `at` sont refusés.

**Validation** : la géométrie ne contrôle plus que **l'intérieur des figures** (bornes `out_of_figure` dans le repère local, chevauchements, balayage des animations), les textes placés `near` et la largeur des blocs de texte (`column`). Les blocs de la colonne, les sections et deux figures différentes ne sont jamais comparés (le rangement les sépare). Contraste, LaTeX, `checks`, réponses : inchangés. Corrections automatiques : une figure dont un dessin déborde **à droite ou en bas** est **agrandie** (jusqu'à sa taille maximale) ; **à gauche ou en haut** (S08o : graduations et nom d'un repère, frise qui commence avant 0, points légèrement négatifs), le repère local grandit de ce côté et son **origine est déplacée** dans la figure (`shift: [dx, dy]`, posé par le code comme `fit`, jamais écrit par le modèle ; le lecteur reçoit `origin` dans la mise en page) ; une **étiquette** encore hors de sa figure après les essais de côté et d'écart fait aussi grandir la figure (S08o) ; au-delà de la taille maximale, toute la figure est réduite (`fit`, 0,7 au moins), sinon erreur. Un point d'un dessin peut commencer jusqu'à 200 px avant le repère local ; les morceaux d'un moteur (`flow`, `timeline`…) ne sont jugés que par la géométrie ; un bloc trop large pour la colonne est écrit **une taille plus petite** ; un texte `near` change de côté ou d'écart comme en pages.

**Figures fixes, caméra « comme un prof »** (S08f2, `follow.py`, `CahierFlow.follow`) : une figure **reste à sa place** ; c'est la caméra qui va la voir, puis revient à la zone où l'on écrit. Rien ne change pour le modèle ni pour le prompt : le rangement se fait temps par temps et le contrôle géométrique reste dans le repère local de la figure.
- Une figure est **concernée par un temps** si ce temps dessine dedans (`in`, ou un texte `near` un de ses dessins), anime (`animate`, `clock`) une variable qu'elle utilise (directement ou par un `def`), la pointe ou surligne un de ses éléments, écrit le texte qu'elle accompagne (`with`) ou un texte dont une valeur vivante `{{…}}` utilise une de ses variables. Une figure effacée ne l'est plus.
- **Évolution simultanée** (seule exception aux figures fixes) : au même temps, une figure **s'anime** (`animate` / `clock` d'une de ses variables) et un texte visible **change avec elle** (valeur vivante `{{…}}` de la variable animée) ou un texte est écrit pendant l'animation. Il faut voir les deux en même temps : la figure vient à côté du texte (le premier écrit à ce temps, sinon le dernier texte qui change).
  - Si le texte et ces figures tiennent déjà dans une vue (780 px de haut, `FOLLOW_ROOM`), rien ne bouge.
  - Sinon, si elles tiennent **empilées** à côté du texte : elles **glissent** vers le bas dans la colonne, alignées en haut sur le texte, dans l'ordre de création (règle de S08f : jamais vers le haut, jamais sur une autre figure ; une figure `large` passe sous le texte).
  - Sinon (deux figures ou plus de la colonne, trop hautes une fois empilées) : **rangée** d'abord **à côté du texte, sur figures + marge** (S08n) si elles y tiennent sur une ligne à 0,75 au moins et dans une vue avec lui ; sinon pleine largeur sous le bloc en cours, **côte à côte** dans l'ordre de création, alignées en haut, 32 px entre elles, **réduites d'un même facteur** pour tenir la largeur et une vue avec le texte, **0,75 au moins** (`ROW_SCALE_MIN`) ; au-delà, la caméra dézoome jusqu'à 0,85 (S08m) ; trop large même à 0,75 : la rangée passe à la ligne. La suite du cahier repart sous la rangée.
  - Une figure de rangée qui glisse plus tard dans la colonne reprend sa taille (échelle 1). Sa première place reste vide ; la hauteur du cahier en tient compte.
- La réduction ne touche que le repère local de la figure (le lecteur l'applique, rien n'est redessiné) : le modèle continue à dessiner à l'échelle 1.

**Lecteur** (`POST /scenario/preparer`, `layout.cahier`) : `height` (hauteur du cahier), `columns`, `blocks` et pour chaque temps `camera: [{"step", "beat", "focus", "view", "zoom"?, "look"?, "overview"?, "block"?, "figures"?}]`. Une figure (`els`) donne sa place de départ `box` et, si elle bouge (évolution simultanée), `glides: [{"step", "beat", "x", "y", "scale"}]`, sa place finale `final` et sa réduction finale `scale`. Caméra (S08f2 : « comme un prof », mouvements toujours doux, 0,6 à 1,2 s) :
- un temps qui **écrit** un bloc (dessiné, titre de section, barré ; `block`) : le bloc, la figure qui va avec et les figures **qui évoluent avec lui** (`figures`) sont entiers dans la vue ; les autres figures concernées (dessiner dedans, pointer, `with`, valeur vivante) s'ajoutent si tout tient (vue d'ensemble dézoomée jusqu'à **0,85**, `VIEW_ZOOM_OUT` ; 0,7 avant S08m, texte trop petit) ; sinon `look` : une vue de ces figures que le lecteur montre **d'abord**, avant de descendre écrire (petit aller-retour) ;
- un temps qui **n'écrit rien** : la caméra **va sur la figure** qu'il anime, pointe, surligne ou dans laquelle il dessine (`figures`) ; une seule figure : **zoom avant** jusqu'à **1,4** (`VIEW_ZOOM_MAX`, `"zoom": true`) ; plusieurs : vue d'ensemble ; évolution simultanée : la figure et le texte qui change, ensemble. Le temps suivant qui écrit **ramène la caméra au texte** ;
- **un temps d'avance** : si le temps suivant de la même étape (même suite, pas une question) concerne une figure, la vue la montre déjà quand tout tient (zoom ≥ 0,85) ; sinon la caméra ira la voir à ce temps-là ;
- un texte seul : `view` = la fenêtre 1600 × 900 qui le montre, sa dernière ligne au-dessus du sous-titre ; **60 px gardés au-dessus du bloc** (`VIEW_TOP_ROOM`, S08g) quand il tient avec eux, sinon 24 ; une vue d'ensemble compte ces 60 px dans son zoom (la ligne d'avant n'est plus coupée au bord) ; **une vue qui montre déjà tout le bloc est gardée** (la caméra ne bouge pas pendant qu'un texte s'écrit) ;
- le **dernier temps de chaque section** (avant le titre suivant, ou en fin de leçon) donne `overview` : toute la section, dézoomée entre 0,9 et 0,85 (`SECTION_ZOOM`, `VIEW_ZOOM_OUT`) ; plus haute, on en voit la fin. Le lecteur la montre à la fin de ce temps (le « petit recul »), puis repart au direct ;
- une vue dézoomée (plus large que 1600) déborde à gauche et à droite du cahier, sur le même fond ;
- `blocks` : `[{"id", "kind", "box"}]`, chaque bloc du cahier dans l'ordre (`text` sur plusieurs lignes, `section`, `ask`, `figure` avec tout ce qu'elle contient — à sa **place finale**, réduite si elle finit dans une rangée —, `note`) avec sa boîte entière : cadre au survol (S08e), actions sur un élément (S13).

**Bloc en marge** (`"aside": true` sur un `text` ou une `list`, S08i) : rangé dans la **zone `marge`** (S08n) sur une fiche de 320 de large (marge intérieure 16, passage à la ligne à 288), alignée en haut sur le texte en cours. Des `aside` écrits à la suite (rien d'autre dans la colonne de droite entre eux, texte en cours pas plus bas que la fiche) partagent **la même fiche**, qui s'allonge (8 px entre deux blocs) ; une section ou une figure ferme la fiche. Refusé en pages et avec `at` ou `in`. Sortie : `"aside": [x, y, w, h]` (la fiche) sur le premier bloc de la fiche. **Liste en marge** : l'item de même rang que la section en cours (1er item = 1re section de la leçon) est au fluo léger tant que la section dure ; quand la section suivante commence, il est coché (la coche se trace avec le titre) ; à la fin de la leçon, tout est coché. Usage : « Au programme » (un item par section), un rappel court.

**Fiche collée** (`note`) en cahier (S08e) : rangée dans la **marge** (S08n, 320 de large, lignes coupées à cette largeur ; plus haute que 560 ainsi, dans la zone `figures` à 560 de large), alignée sur le texte en cours ; jamais repliée (`folded` = `unfolded`, `"block": "note"`). Plus haute que 560 : refusée (`note_size`). Une figure : `{"kind": "figure", "box", "large", "with"}` ; ses dessins gardent le repère local (`"in"`, le lecteur les décale de `box`) ; les textes sont en coordonnées du cahier (`"block": "text"` ou `"section"`). Exemple complet : `api/app/scenario/exemples/cone-cahier.json`.

Court exemple complet :

```json
{
  "header": {"version": 1, "lang": "fr", "layout": "cahier", "title": "Aire d'un disque",
             "mode": "notion",
             "plan": [{"id": "s1", "title": "La formule", "kind": "explain", "dur": 20}]},
  "steps": [{
    "id": "s1", "kind": "explain",
    "beats": [
      {"say": "L'aire d'un disque de rayon r vaut pi r carré.",
       "do": [
         {"do": "section", "title": "1. La formule"},
         {"do": "draw", "el": {"type": "math", "id": "f_aire", "tex": "A = \\pi r^2"}},
         {"do": "draw", "el": {"type": "figure", "id": "disque", "w": 300, "h": 240, "with": "f_aire",
           "items": [
             {"type": "circle", "id": "c", "cx": 150, "cy": 120, "r": 90, "fill": "#D6EAF8"},
             {"type": "line", "id": "ray", "x1": 150, "y1": 120, "x2": 240, "y2": 120, "dash": true},
             {"type": "text", "id": "lbl_r", "text": "r", "at": {"near": "ray", "side": "right"}, "size": "s"}
           ]}}]},
      {"say": "Attention, ce n'est pas deux pi r : ça, c'est le périmètre.",
       "do": [
         {"do": "draw", "el": {"type": "text", "id": "t_faux", "text": "$A = 2\\pi r$ ?"}},
         {"do": "strike", "ids": ["t_faux"]}]}
    ],
    "overlaps": [{"ids": ["c", "ray"], "why": "le rayon est tracé dans le disque"}]
  }]
}
```

## Exemple court commenté

```json
{
  "header": {
    "version": 1, "lang": "fr", "title": "Le cône qui se remplit", "mode": "exercise",
    "plan": [{"id": "s1", "title": "L'eau monte", "kind": "explain", "dur": 20}],
    "vars": [{"name": "t", "unit": "min", "init": 0, "min": 0, "max": 83}],
    "defs": [{"name": "h", "expr": "cbrt(75 * t / (2 * pi))", "unit": "ft"}]
  },
  "steps": [{
    "id": "s1", "kind": "explain",
    "board": {"id": "b1"},
    "beats": [
      {"say": "Voici le réservoir.", "do": [
        {"do": "draw", "el": {"type": "line", "id": "cone_l", "x1": 100, "y1": 300, "x2": 260, "y2": 700}},
        {"do": "draw", "el": {"type": "line", "id": "cone_r", "x1": 420, "y1": 300, "x2": 260, "y2": 700}}
      ]},
      {"say": "L'eau monte, vite puis lentement.", "do": [
        {"do": "draw", "fade": true, "el": {"type": "polygon", "id": "water", "role": "water",
          "points": [[260, 700], ["260 - 16 * h", "700 - 40 * h"], ["260 + 16 * h", "700 - 40 * h"]],
          "fill": "#AED6F1"}},
        {"do": "draw", "el": {"type": "text", "id": "h_val", "text": "h = {{h:1}} ft",
          "at": {"near": "cone_l", "side": "below"}}},
        {"do": "clock", "var": "t", "rate": 4}
      ]}
    ],
    "overlaps": [
      {"ids": ["cone_l", "cone_r"], "why": "les côtés se rejoignent à la pointe"},
      {"ids": ["water", "cone_l"], "why": "l'eau touche la paroi"},
      {"ids": ["water", "cone_r"], "why": "l'eau touche la paroi"}
    ]
  }]
}
```

- Le cône est **dessiné** en coordonnées (40 px par pied, pointe en (260, 700)) ; le texte `h_val` est **placé** sous le côté gauche par le code.
- L'eau est un polygone **lié** à `h`, elle-même définie à partir de `t` ; l'horloge fait courir `t` à 4 min par seconde jusqu'à 83.
- `{{h:1}}` affiche la hauteur avec une décimale, mise à jour en continu.
- Les contacts voulus (eau contre paroi) sont déclarés dans `overlaps`.
