# Q11 — Règles qui se contredisent, coût des refus, niveau, phrase coupée

Branche `s-q11-coherence`. Lis `docs/ETAT.md` (en-tête et entrées M3, Q8, Q9, Q10), puis `docs/DECISIONS.md` (dernières lignes du 14/12). Banc à relire : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-q10/` (SYNTHESE + scénarios). Les `.md` des leçons sont sur le PC de Redouane ; je t'en ai recopié les refus ci-dessous.

**Session parallèle :** M4 tourne en même temps (placement des étiquettes, `overlap`). Garde tes changements dans tes modules, sans toucher aux contrôles de chevauchement.

## Constat (banc Haiku du 14/12 18 h, 6 leçons, 0,16 $, +30 % par rapport au banc M2)
- `question_rule: step (methode|calcul): the solution is short: 2 beats at most` refuse une étape dans le cône, la cuve, la dérivée et le RAG. Q9 demande pourtant des rappels et une intuition, et Q3 un « À retenir ». Ce refus et ces ajouts se contredisent. C'est le refus le plus fréquent.
- `tournure: solution[0] opens a sentence with « on pourrait penser »` est refusé 2 fois dans le cône et 2 fois dans la cuve. La consigne de Q10 ne suffit pas.
- Cuve s5 : le texte `t_intu` n'avait pas de `at` et a été retiré par le code, **avec la phrase dite** (« sentence cut: La surface de l'eau est large… »). L'intuition (Q9) est donc perdue.
- Niveau : cuve, ressort et RAG attendaient « supérieur », mais `lycee` a été mis par défaut, faute de niveau dans l'en-tête (Q9). Décision de Redouane : **le modèle doit le donner**.

## À faire
1. **Lever la contradiction de la « solution courte ».** Regarde d'où vient la limite de 2 temps (R7, ou les questions) et ce qu'elle protège.
   - Choisis la solution la plus simple qui garde l'esprit de la règle : une solution de question reste courte, et les rappels, l'intuition et le « À retenir » vont dans les temps de l'étape, hors de la solution.
   - Il faut aussi que la consigne le dise clairement.
   - Vérifie sur les scénarios du banc que ce refus disparaît dans ces cas, sans laisser passer de vraies solutions trop longues.
2. **Tournures : prévenir plutôt que refuser.**
   - Donne au modèle, dans le prompt de l'étape, des façons variées d'amener une erreur. Par exemple : « Beaucoup d'élèves écrivent… », « Le piège ici… », une question « Et si on gardait r = 3 ? », ou montrer l'erreur sans l'annoncer.
   - Dis-lui explicitement quelles ouvertures sont déjà épuisées **avant** qu'il écrive la solution.
   - Mesure le gain en jetons sur un faux appel (prompt plus long) et vérifie que la consigne de base n'est pas cassée.
3. **Niveau exigé du modèle.**
   - Si l'en-tête n'a pas de `niveau` et que ni l'élève ni l'énoncé ne le donnent : refus de l'en-tête seul, demandé une fois (comme le `domain_errors` de M3).
   - Le niveau par défaut `lycee` ne sert plus qu'en dernier recours, et il est noté au journal.
   - Le banc doit transmettre son niveau attendu ? Non : le banc teste justement ce que le modèle trouve. Ne le transmets pas.
4. **Ne jamais couper une phrase avec un texte retiré.** Quand le code retire un élément invalide (par exemple un texte sans `at` dans une figure), la phrase dite reste.
   - Le mieux : réparer l'élément quand c'est simple. Par exemple, un texte dans une figure sans `at` est placé près du dernier élément de la figure, ou sorti de la figure.
   - Regarde où « sentence cut » est décidé et pourquoi : si couper la phrase protège la concordance (Q8), il vaut mieux garder la phrase et laisser Q8 juger.

## Tests
Tous simulés. Pour chaque point : le cas du banc refusé avant, accepté après ; un vrai cas fautif toujours refusé ; les exemples faits main inchangés.

Puis : `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc`, et l'e2e `lecon-cone` seul. CI verte. Fin de session selon CLAUDE.md.
