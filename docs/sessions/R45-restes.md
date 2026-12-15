# R45 — Petits restes : JSON mal fermé, niveau deviné, « Je ne sais pas » sans réécriture

Branche `s-r45-restes`. Lis `docs/ETAT.md` (en-tête, entrées R37, Q9, Q11 et R42), puis cherche avec grep.

## À faire
1. **JSON « Expecting ',' » non réparé.** Au banc Haiku après Q11/M4, une étape de la cuve est arrivée avec un JSON où il manquait une virgule, et elle n'a pas été réparée. Le cas exact est dans les archives `docs/recette/contenu/archives/visuel-2026-12-14/`. Reproduire ce cas. Étendre la réparation tolérante du JSON (virgule manquante entre deux éléments, accolade ou crochet non fermé en fin de flux), sans jamais utiliser `eval`. S'il reste illisible, l'étape est redemandée une seule fois.
2. **Niveau deviné « lycée » à tort.** Pour un énoncé du supérieur qui ne dit pas son niveau (intégrales généralisées, algèbre linéaire, RAG…), Q9 et Q11 ont mis « lycée ». Vérifier l'ordre de `rappels.leveled` : niveau de l'élève, puis classe dite dans l'énoncé, puis niveau dit par le modèle, puis niveau deviné, puis valeur par défaut. Le modèle doit pouvoir dire « sup » et ce choix doit être gardé. Le niveau deviné doit reconnaître le vocabulaire du supérieur. Ajouter des tests sur les énoncés de `docs/recette/contenu/ENONCES-VISUEL.md`.
3. **« Je ne sais pas » et les questions posées pendant l'étape** (décision demandée par R42). Les traiter comme une réponse fausse : garder l'étape déjà écrite d'avance et n'écrire que la reprise, qui est courte. Aujourd'hui, l'étape entière est réécrite, ce qui prend 12 à 15 s. Une vraie question hors sujet reste traitée comme aujourd'hui.

## Tests
Un test pour chaque point. Lancer pytest (`-n 2`), et tsc et Vitest si le web change. Pour les e2e touchés, un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
