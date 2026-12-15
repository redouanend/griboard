# R48 — Retours de l'essai de Redouane (15/12, 17 h 40, chute libre, build de production)

Branche `s-r48-essai`. Lis `docs/ETAT.md` (en-tête, et les entrées R39, R42, R43, R45, R46), puis cherche avec grep.

## Constats (Redouane, mot pour mot ou presque)
1. « Le *À ton avis, on fait quoi ?* est noté comme une étape du programme. » Il s'agit de la question de méthode que le code ajoute avant `s2` (`plan: question de méthode ajoutée avant s2`).
2. « Les indices du type *Isole t² dans 45 − 4,9 t² = 0 avant de prendre la racine.* sont écrits trop discrètement. »
3. « Il passe à l'étape suivante en montrant le programme avant d'avoir clôturé l'étape d'avant. Ensuite il dit *il fallait…*, qui est la correction de l'étape d'avant où je devais interagir. Donc, à chaque fois, il écrit et dit une dernière phrase sur l'étape d'avant **après** le passage. »
4. « À la toute fin du tableau, quand je dis *donne-moi un exercice supplémentaire*, il me répond *pour l'instant on retient la démarche…* au lieu de faire ce que je demande. »

## Décisions de Redouane
- **Point 1** : la question « À ton avis » n'apparaît **pas dans le programme** (ni le programme écrit, ni le programme dit, ni « Étape suivante : … »). Elle reste posée au début de l'étape de méthode. La numérotation du programme ne la compte pas.
- **Point 4** : il donne **l'énoncé seul**. Le tuteur écrit au tableau un nouvel énoncé proche, de même niveau, et l'élève cherche. La correction ne vient que si l'élève la demande ou donne une réponse. C'est un appel court, qui passe par le module d'adaptation et qui compte dans les minutes comme le reste.

## À faire
1. **Point 1** : reproduire le cas en test, puis filtrer les étapes de type « question de méthode ajoutée » (ou les prédictions) du programme, côté API et côté site.
2. **Point 2** : un indice (`hint`) doit se lire du premier coup. Taille au moins égale au texte courant, contraste fort, encadré ou couleur des indices de la charte, et il reste visible tant que la question est ouverte. Vérifie sur une capture e2e.
3. **Point 3** : la fin d'une étape interactive (correction, « il fallait… », reprise après la réponse) doit être **jouée avant** le passage d'étape (« Au programme », « Étape suivante : … »). Cherche l'ordre entre la reprise (Q5, R45, R46 qui la demande dès le verdict) et le passage (R39). Il est probable que la reprise soit collée en tête de l'étape suivante alors qu'elle appartient à la fin de l'étape en cours. Reproduis l'ordre dans un test de chronologie.
4. **Point 4** : en fin de leçon, la demande « un exercice en plus », « un autre exercice », « entraîne-moi » doit être reconnue (`demandes.py`) et déclencher le nouvel énoncé seul (Décision 4). Ensuite :
   - une réponse de l'élève est corrigée ;
   - « la correction », « je ne sais pas », etc. donnent la correction guidée ;
   - une autre demande de fin reste traitée comme aujourd'hui.

## Prudence
R47 tourne en parallèle sur `fil.py`, `rappels.py` et `niveaux.py`. Fais des changements petits et localisés dans `fil.py`. Avant de pousser, fusionne `origin/main` (pas de rebase).

## Tests
- Un test par point.
- Lance pytest (`-n 2`), tsc et Vitest.
- Lance les e2e touchés un fichier à la fois (`reponses`, `lecon-nouvelle`, et un e2e de fin de leçon s'il existe).
- CI verte.
- Fin de session selon CLAUDE.md.
