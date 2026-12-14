# R38 — Lire les réponses mathématiques écrites comme un élève les écrit (√5 × 5, « racine de 5 fois 5 »)

Branche `s-r38-maths`. Lis `docs/ETAT.md` (en-tête seulement). Les modules concernés sont `api/app/scenario/answers.py` (`read_number`, `check_answer`, `_clean`, `_implicit`) et `api/app/generation/judge.py` (`by_code`, `judge_message`).

## Constat (essai de Redouane du 14/12 18 h 48)
La réponse attendue était 11,18. L'élève a répondu « racine de 5 fois 5 » (soit 5√5 ≈ 11,18), et la leçon a dit **faux**. Mesure faite sur `main` (`read_number`, puis `by_code`) :
| Réponse tapée | Lecture | Verdict |
|---|---|---|
| `5√5` | (5, unité « √5 ») | **faux par le code** (un nombre suivi de mots inconnus) |
| `5 racine de 5` | (5, unité « racine de 5 ») | **faux par le code** |
| `√5×5`, `√5*5`, `√5 x 5`, `racine de 5 fois 5`, `racine(5)*5` | illisible | envoyée au modèle, qui peut se tromper |
| `sqrt(5)*5`, `5*sqrt(5)`, `11,18` | juste | juste |

## À faire
1. **Traduire les maths d'un élève avant de lire la réponse**, toujours par le parseur restreint (jamais `eval`) :
   - `√5`, `√(x+1)`, « racine (carrée) de 5 » → `sqrt(…)` ;
   - « fois », `×`, `·`, et `x` entre deux nombres → `*` ;
   - « divisé par », « sur » entre deux nombres → `/` ;
   - « au carré », « au cube », « puissance n », `²` et `³` → `^` ;
   - « pi », `π` → `pi` ;
   - les produits implicites (`5√5`, `2π`, `3(x+1)`) ;
   - la virgule décimale.
   Le traducteur sert pour les réponses de type `number` et `expression`. Les mots écrits, comme « cinq », peuvent attendre : note-le.
2. **Ne jamais dire « faux » par le code sur une lecture partielle.** Un nombre suivi de mots ou de symboles que le code ne comprend pas (ni une unité connue, ni rien de lisible) n'est plus « faux » : on passe au modèle, ou on dit « illisible ». La règle « un nombre faux suivi de mots reste faux » ne vaut que si ces mots ne contiennent ni opération ni fonction (√, racine, fois, sur…).
3. **Le modèle qui juge** (`judge_message`) doit savoir qu'une forme exacte équivalente est juste : « 5√5 », « √125 », « racine de 125 » valent 11,18. Il reçoit la valeur attendue et sa tolérance. Ajoute la consigne et un exemple.
4. **Le relevé de l'oral** (une réponse dite) passe par le même traducteur : on vérifie que « racine de cinq fois cinq », reconnu par le micro, se lit aussi. Si les nombres arrivent en lettres, note ce qui manque.

## Tests (simulés)
- Chaque ligne du tableau ci-dessus doit maintenant donner « juste ». Ajoute aussi `√125`, `5*5^(1/2)` et `25/√5`.
- Les faux restent faux : `5√4`, `racine de 5`.
- Les unités marchent toujours : `11,18 m` quand on attend des m, `11,18 kg` donne « presque » (unité).
- Aucun `eval`.

Puis `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc` et l'e2e `reponses`. CI verte. Fin de session selon CLAUDE.md.
