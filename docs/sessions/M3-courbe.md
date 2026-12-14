# M3 — Courbe liée, animation qui suit le temps, formule qui divise par zéro, échec de la dérivée

Branche `s-m3-courbe`. Lis `docs/ETAT.md` (en-tête et entrée M2) et `docs/DECISIONS.md` (dernières lignes du 14/12, `grep -n "14/12"`). Banc à relire : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-m2/` (cône, voiture, dérivée, ressort, RAG ; la cuve a planté).

**Session parallèle.** Q8, Q9 et Q10 tournent en même temps et touchent aussi `fil.py` et `prompts.py`. Mets ta logique dans un module à toi (`anime.py` existe déjà, tu peux l'étendre) et des blocs de prompt séparés. Dans `fil.py`, ne fais que de petits branchements. Un refus passe par le mécanisme existant (comme `vars_unused`) : une seule réécriture par étape, même si plusieurs contrôles refusent ; tous les messages de refus partent dans la même reprise.

## À faire
1. **Courbe liée exigée** (décision de Redouane). Quand une variable de la scène est un temps (unité de temps, ou nommée `t`), l'étape contrôlée par M2 doit aussi tracer **au moins une courbe liée à cette variable** (`domain: [0, "t"]` ou équivalent), qui se trace pendant l'animation. Sinon : refus avec un message précis, reprise une fois, puis seulement un signal.
2. **L'animation suit le temps réel.**
   - Sur le cône, Haiku a défini `h(t)` mais anime à la main une autre variable `hh`, et fait monter puis redescendre l'eau « pour voir ».
   - Il faut que les dessins liés à une grandeur qui dépend du temps passent par sa `def` (`h(t)`) et que ce soit `t` qu'on anime. Pas de va-et-vient sans sens physique.
   - Fais-le par le prompt (rappel M2) et, si c'est simple, par un contrôle : deux variables qui décrivent la même grandeur, ou une animation qui revient en arrière sans raison dite. Si le contrôle est fragile, garde seulement le prompt et explique pourquoi dans ETAT.
3. **Plantage de la cuve.** `ExprError: division by zero in 'Q / (2 * sqrt(R^2 - (R - h)^2) * L)'` a fait planter toute la leçon. Une expression qui ne s'évalue pas sur le domaine d'une variable (borne comprise) doit être **refusée et réparée** comme une autre erreur de format, jamais lever d'exception jusqu'en haut. Trouve aussi les autres endroits où une `ExprError` peut remonter. Ajoute un test à partir de cette expression.
4. **Échec de la dérivée** (7 refus, statut `echec`). Lis `visuel-derivee.md`, trouve la cause et corrige-la si c'est notre code ; sinon, note ce que c'est.

## Tests
Tous simulés. Courbe exigée (refus puis passage), animation par `t`, expression qui divise par zéro à une borne (refus et pas d'exception), cas de la dérivée. Exemples faits main inchangés.

Ensuite : `pytest -q -x -n 4`, `ruff`, `tsc`, puis les e2e `m1-banc` et `lecon-cone`, un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
