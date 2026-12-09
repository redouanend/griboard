# Session SG1 — Gribou animé

Branche : `sg1-gribou` (partir de `main` à jour). **4 points, ne pas grossir.** Aucune dépense (tout est dans le navigateur).

## À lire
`docs/DECISIONS.md` : « Gribou animé », « Gribou caché, qui jette un coup d'œil » (fréquence validée), « Gribou rejoint la question ». Dessin : `docs/design/gribou.svg` et ses visages faits en code (chercher `gribou` dans `web/src/lib/lesson/`).

## À faire
1. **Gribou caché dans la leçon, qui jette un coup d'œil** : plus de Gribou fixe en bas à gauche ; de temps en temps (toutes les 1 à 2 min au plus, entre deux phrases, jamais pendant l'écriture d'une formule), sa tête dépasse d'un bord de l'écran, regarde le tableau, puis repart. Il vient toujours pour poser ses questions et réagir, parfois un peu plus gros qu'aujourd'hui.
2. **Marcher et montrer** : quand le tuteur montre un élément déjà au tableau (`montrer`, surlignage), Gribou peut marcher jusqu'à côté de l'élément (cycle de marche en SVG), le pointer, puis repartir ; jamais sur le texte en cours, le sous-titre ni les commandes.
3. **Réactions et attente** : saut de joie sur une bonne réponse, se gratte la tête sur une erreur, applaudit sur la carte de fin ; pendant une attente (« Je prépare la suite… »), il réfléchit, dessine dans le vide ou tape du pied.
4. **Entourer avec lui** : quand le tableau trace un entourage ou une flèche de mise en valeur, Gribou peut le tracer lui-même, feutre à la main (au plus une fois par étape).

Tout est réduit ou coupé avec « mouvements réduits » ; un réglage « Gribou » (animé / discret / caché) dans les réglages. Tests Vitest des règles (fréquence, zones interdites) ; e2e d'un coup d'œil et d'une réaction.

## Fin de session
Comme dans `CLAUDE.md` (ETAT : une ligne « SG1 faite » ajoutée avant la ligne d'état ; JOURNAL ; ACTIONS « Après SG1 » : regarder Gribou dans une leçon et dire si c'est vivant ou envahissant). CI verte.
