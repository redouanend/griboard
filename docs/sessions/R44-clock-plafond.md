# R44 — Attente d'une animation plafonnée à 10 s, et durée minimale de 3 s pour une horloge `clock`

Branche `s-r44-clock`. Lis `docs/ETAT.md` (en-tête, entrée R41 et « Reste de R41 »), puis `web/src/lib/board/vars.ts` (`holdMotions`, `ANIM_MIN`, `ANIM_WAIT_MAX`) et `api/app/scenario/slips.py` (`_short_animations`).

## Décisions de Redouane (15/12)
1. **Plafond d'attente : 10 s**, et non plus 15 s. Au-delà de 10 s, l'animation continue pendant la suite, comme le prévoit R41.
2. **Une horloge `clock` qui va trop vite** (sa course jusqu'à sa borne dure moins de 3 s) doit durer au moins 3 s, comme `animate`.

## À faire
1. Passer `ANIM_WAIT_MAX` à 10 et mettre à jour les tests et commentaires de R41. Le remplissage du cône fait à la main dure 12,5 s : vérifier ce que ça donne et le noter.
2. Pour `clock`, la durée de la course est `|bound − from| / |rate|`, et `from` dépend de la valeur au moment où l'horloge démarre.
   - Côté API, dans `slips.py` : quand `from` et `bound` se lisent dans l'étape (`set` d'avant, bornes du `var`), réduire `|rate|` pour que la course dure au moins 3 s, et le noter comme pour `animate`.
   - Côté web, dans `holdMotions` : même règle, appliquée à l'exécution comme pour `animate`.
   - Le moteur sans voix (`buildLesson`) et `clock.py` ne changent pas, comme dans R41.
3. Les exemples faits à la main restent valides sans réparation. Si l'un d'eux a une horloge plus courte que 3 s, le corriger dans l'exemple, comme R41 l'a fait pour `pont.json`.

## Tests
- Le plafond à 10 s.
- Une horloge rapide ralentie, côté API et côté web.
- Une horloge lente inchangée.

Lancer pytest (`-n 2`), tsc et Vitest, puis les e2e `lecon-cone` et `animation`, un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
