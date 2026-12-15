# M5 — Des figures propres : pas d'objet en double, pas de case vide, pas de trait orphelin, cadrage qui garde le texte

Branche `s-m5-figures`. Lis `docs/ETAT.md` (en-tête, entrées M2, M3 et M4), puis `docs/retours/essai-1512/RETOURS-CLAUDE.md` (points 8 à 11). Cherche avec grep : le validateur des figures côté API, `web/src/lib/board/camera.ts`.

## Constats (essai de Claude, 15/12)
1. **Chute libre.** La balle fixe de l'étape 1 reste affichée quand la balle animée apparaît : il y a **deux balles**. L'axe t s'arrête à 3 s, alors que la chute dure 3,03 s.
2. **Circulation du sang (5e).**
   - Dans le schéma de la double circulation, **deux cases restent vides** : rien n'est écrit dans les rectangles.
   - Le schéma est une seule colonne. Une double circulation doit montrer **deux boucles** autour du cœur (cœur–poumons et cœur–corps).
   - Des **flèches et traits rouges isolés** ne sont reliés à rien. « 75 % » barré est répété plusieurs fois.
3. **Étape 1 de la notion** : la figure se réduit à un rond rouge.
4. **Cadrage.** Quand la caméra centre la figure, le texte de la colonne de gauche est coupé au bord de l'écran.

## À faire, côté API (validation déterministe, refus puis une réécriture, comme M2 et M3)
1. **Case vide.** Une forme fermée (rect, cercle, boîte) qui sert de nœud d'un schéma (reliée par une flèche) doit avoir une étiquette dedans ou collée à elle. Sinon, refus.
2. **Trait orphelin.** Une flèche ou un segment qui ne part d'aucun objet et n'arrive à aucun objet, hors axes et repères, est refusé. Même chose pour une même étiquette répétée plus de deux fois dans une figure.
3. **Doublon animé.** Si un objet animé reprend un objet fixe déjà au tableau (même nom ou même rôle), l'objet fixe est caché ou remplacé. Prévoir une règle simple en code (`replaces`, ou un masquage automatique), et une consigne dans le prompt.
4. **Axe.** L'axe d'une courbe liée au temps couvre tout le domaine de l'animation, arrondi au-dessus.
5. **Schéma en boucle.** Ajouter au prompt des figures un court exemple de cycle (deux boucles autour d'un nœud central). C'est une consigne, pas un modèle tout fait (pas de scène prête à l'emploi).
6. **Figure trop pauvre.** Une figure de notion avec un seul objet est refusée (un seul essai).

## À faire, côté web
7. **Cadrage.** Quand la caméra cadre une figure, garder visible le bloc de texte de la même étape s'il tient à l'écran. Sinon, cadrer la figure sans couper un mot à moitié.

## Tests
Un test par règle. L'exemple fait à la main du cône reste valide. Repasser les scénarios `docs/recette/contenu/archives/visuel-2026-12-14/haiku-q11/*.scenario.json` dans le validateur et noter combien sont refusés (sans appel payant). pytest (`-n 2`), tsc, Vitest, e2e touchés un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
