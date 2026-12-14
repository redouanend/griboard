# R40 — Lire par le code les nombres écrits ou dits en lettres dans une réponse

Branche `s-r40-lettres`. Lis `docs/ETAT.md` (en-tête et entrée R38). Le code concerné est `api/app/scenario/answers.py` (`student_math`, `read_number`) et `api/app/generation/ecrit_oral.py` (`_said_numbers`, qui lit déjà les nombres en lettres).

## À faire
- Avant `student_math`, traduire en chiffres les nombres écrits en lettres : « cinq », « vingt-cinq », « soixante-quinze », « cent vingt-cinq », « deux mille », « onze virgule dix-huit », « zéro virgule cinq », « moins trois », « un demi », « un tiers », « trois quarts ».
- Réutiliser la lecture de `ecrit_oral` (déplacée dans un module commun si besoin) plutôt que d'en écrire une deuxième.
- Ne jamais toucher un mot qui n'est pas un nombre. « un » article (« un triangle ») reste un mot, sauf devant une opération ou en réponse seule.
- Décision de Redouane : le verdict doit venir du code, sûr et gratuit.

## Tests (simulés)
- « racine de cinq fois cinq », « cinq racine de cinq », « onze virgule dix-huit » : juste pour 11,18.
- « racine de cinq » reste faux.
- « vingt-cinq sur racine de cinq » : juste.
- « un triangle » n'est pas lu comme un nombre.
- Les tests R38 restent verts.

Ensuite : `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, puis l'e2e `reponses`. CI verte. Fin de session selon CLAUDE.md.
