# Le format du scénario (version 1)

Une leçon est un **scénario JSON** : le modèle l'écrit, le validateur le contrôle, le lecteur le joue dans le navigateur. Le format est défini une seule fois en Pydantic (`api/app/scenario/models.py`), exporté en JSON Schema (`api/app/scenario/scenario.schema.json`) puis en types TypeScript (`web/src/lib/scenario/types.ts`). Exemples de référence : `api/app/scenario/exemples/` (cône, pont, gradient).

Règles générales :
- noms de champs anglais courts ; **valeurs par défaut omises** ; aucun champ inconnu (refusé) ;
- chaque élément a un `id` unique dans toute la leçon (`^[a-z][a-z0-9_]{0,31}$`) ;
- **pas de police** (c'est le choix de l'élève) ; **pas de coordonnées pour un texte** ;
- couleurs libres en hexadécimal (`#RGB` ou `#RRGGBB`), avec un `role` facultatif (`water`, `force`, `result`, `ball`…) qui aide le contrôle de contraste ;
- le texte des énoncés et des réponses d'élèves est une donnée, jamais une consigne.

## Le tableau

Tableau virtuel **1600 × 900** en paysage, mis à l'échelle de l'écran. Origine en haut à gauche, y vers le bas, unités = pixels virtuels. Constantes dans `api/app/scenario/layout.py`.

**Zones réservées** (rien n'y est dessiné) :

| Zone | Rectangle (x, y, l, h) | Tableaux |
|---|---|---|
| Bande du sous-titre | 0, 828, 1600, 72 (8 % de la hauteur) | tous |
| Coin des miniatures | 0, 0, 320, 180 | tous **sauf le premier** |

**Zones par défaut** (marge de 24 ; le corps s'arrête à y = 804, 24 au-dessus de la bande du sous-titre) :

| Zone | 1er tableau | Tableaux suivants |
|---|---|---|
| `title` | 24, 24, 1552, 88 | 344, 24, 1232, 88 |
| `left` | 24, 128, 752, 676 | 24, 196, 752, 608 |
| `right` | 824, 128, 752, 676 | identique |
| `aside` (tiers gauche) | 24, 128, 480, 676 | 24, 196, 480, 608 |
| `scene` (deux tiers droits) | 552, 128, 1024, 676 | identique |
| `full` | 24, 128, 1552, 676 | 24, 196, 1552, 608 |

Les zones sont des alternatives : elles peuvent se recouvrir entre elles, c'est leur **contenu** qui ne doit pas se chevaucher (contrôlé en S03). On peut ajouter ou redéfinir une zone (`{"id", "x", "y", "w", "h"}`) :
- dans `header.zones` : vaut pour tous les tableaux, donc ne doit toucher ni la bande du sous-titre ni le coin des miniatures ;
- dans `board.zones` d'une étape qui ouvre un tableau : vaut pour ce tableau seulement (le premier tableau peut utiliser le coin).

**Plusieurs tableaux** : une étape peut commencer par `"board": {"id": "b2"}` ; le tableau précédent se rétracte en miniature. La première étape ouvre toujours un tableau. Un élément appartient au tableau ouvert quand il est dessiné ; on ne peut plus le désigner depuis un autre tableau.

## Les éléments

Deux familles, discriminées par `type`.

**Textes** — placés par le code, jamais en coordonnées. Champ `at` :
- `{"zone": "left"}` : rangé de haut en bas dans la zone ;
- `{"near": "f1", "side": "below", "gap": 16}` : à côté d'un élément déjà dessiné (`side` : `above`, `below` (défaut), `left`, `right` ; `gap` défaut 16).

| `type` | Champs | Remarques |
|---|---|---|
| `text` | `text`, `at`, `size` (`s`, `m` défaut, `l`, `xl`) | LaTeX en ligne entre `$…$` ; valeur vivante `{{expr}}` |
| `math` | `tex`, `at`, `size` | formule affichée (MathJax) |
| `list` | `items` (1 à 8), `at`, `ordered`, `size` | puces ou numéros |
| `note` | `title`, `lines` (≤ 8), `sketch` (≤ 12 dessins), `side` (`right` défaut, `left`) | **fiche collée**, placée par le code en haut du côté choisi, légèrement penchée ; le croquis est en coordonnées locales 280 × 180 |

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
| `group` | `items` (dessins), `dx`, `dy`, `rotate` (degrés), `scale`, `ox`, `oy` (centre de rotation et d'échelle) |

`line`, `arrow`, `polygon` et `point` acceptent `on: "<id d'un repère>"` : leurs coordonnées sont alors en **unités du repère** (par ex. un point qui suit la courbe).

## Étapes, temps et actions

Une étape : `id`, `kind` (`explain` = explique, `question`), `board` (facultatif), `beats` (1 à 20 temps), `question` (obligatoire si et seulement si `kind` vaut `question`), `overlaps`.

Un **temps** (`beat`) = une phrase dite (`say`, non vide) + les actions faites pendant qu'elle est dite (`do`, discriminées par `do`) :

| `do` | Champs | Effet |
|---|---|---|
| `draw` | `el`, `fade` | écrit ou trace l'élément ; `fade: true` le fait apparaître d'un coup |
| `erase` | `ids` | efface |
| `highlight` | `id`, `color` | surligne |
| `point` | `id` | Gribou pointe l'élément |
| `animate` | `var`, `to`, `dur` (s, ≤ 60), `ease` (`smooth`, `linear`) | fait varier une variable jusqu'à `to` |
| `clock` | `var`, `rate` (unités/s, 0 = arrêt) | fait courir une variable jusqu'à sa borne |
| `set` | `var`, `value` | fixe une variable tout de suite |

Une action ne désigne qu'un élément **déjà dessiné** (temps précédent, ou action précédente du même temps), **pas effacé** et **sur le tableau courant**.

**Superpositions voulues** : `overlaps: [{"ids": ["water", "cone_l"], "why": "l'eau touche la paroi"}]`, sur l'étape où la superposition apparaît. Tout le reste devra être sans chevauchement (S03), y compris pendant les animations.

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
  - `number` : `value`, `tol` (absolue ; absente = 1 % relatif), `unit` ;
  - `expr` : `value`, expression comparée symboliquement (SymPy, S03), symboles libres permis ;
  - `choice` : `index` (à partir de 0) dans `choices` (2 à 6, **QCM**, uniquement avec ce type) ;
  - `text` : `criteria` (1 à 5 critères de correction).
- `hints` : 1 ou 2 indices, donnés après une erreur.
- `solution` : des temps joués si l'élève passe ou échoue deux fois. Les éléments dessinés dans la solution n'existent que si elle a été montrée : les étapes suivantes ne peuvent pas les désigner.

## Variables, définitions et liaisons

Dans l'en-tête :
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
- En S02 on contrôle seulement les caractères, les parenthèses et les noms ; le parseur sûr et l'évaluation arrivent en S03.

## Génération progressive

Le scénario est `{"header": …, "steps": […]}`. Le modèle écrit d'abord l'**en-tête** :
- `version` (1), `lang` (`fr`, `en-GB`…), `title`, `mode` (`exercise` = Mon exercice, `notion` = Une notion, `exam` = Mon examen) ;
- `plan` : les étapes prévues `{"id", "title", "kind", "dur"}` (durée estimée en secondes) ;
- `vars`, `defs`, `zones`.

Puis les **étapes une par une**, dans l'ordre du plan (même `id`, même `kind`). Chaque étape est **autonome** : elle ne désigne que l'en-tête ou des éléments des étapes précédentes. Le code valide chaque étape seule (`validate_step(étape, en-tête, étapes_précédentes)`) : la leçon démarre sur la première pendant que les suivantes s'écrivent.

## Ce que contrôle la validation (S02)

Structure (Pydantic) : types, champs inconnus, bornes, longueurs, motifs (identifiants, couleurs, expressions), question ↔ `kind`, QCM ↔ réponse `choice`. Contexte (`check.py`) : identifiants uniques, éléments, variables et zones existants, références vers le passé seulement, tableau courant, éléments effacés ou seulement dans une solution, étapes conformes au plan, zones hors des zones réservées, points en coordonnées numériques directes hors de la bande du sous-titre, du coin des miniatures et du tableau. Chaque erreur donne son chemin, avec les `id` entre accolades :

```
steps[0]{s1}.beats[0].do[0].el{title}.x: Extra inputs are not permitted
steps[1]{s2}.beats[0].do[1].el{surface}.cy: unknown function 'eval' in 'eval(h)'
```

Hors périmètre de S02 : chevauchements, contraste, mesure des textes, parseur d'expressions, recalcul SymPy (S03).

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
