# Recette du prompt, notes du correcteur indépendant (passe r3)

Captures : `/home/claude/caps3/recette-NN-{debut,milieu,fin}.png` (thème clair). Barème de `docs/recette/ENONCES.md` (Ex. = exactitude, Ri. = richesse visuelle, Li. = lisibilité, Pé. = pédagogie), notes sur 5. La géométrie, le contraste, le LaTeX et les calculs ont déjà été acceptés par le validateur : ici, on juge ce que voit l'élève.

| N° | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|
| 01 Équation | 5 | 4 | 4 | 4 | 4 |
| 02 Cône | 5 | 5 | 4 | 4 | 4,5 |
| 03 Poutre | 5 | 4 | 4 | 4 | 4 |
| 04 Pont | 5 | 4 | 3 | 4 | 3,5 |
| 05 Chute | 5 | 4 | 4 | 4 | 4 |
| 06 Condensateur | 5 | 4 | 4 | 4 | 4 |
| 07 Méthane | 5 | 4 | 4 | 4 | 4 |
| 08 Titrage | 4 | 5 | 4 | 5 | 4 |
| 09 Gradient | 5 | 3 | 4 | 4 | 3,5 |
| 10 Rétropropagation | 5 | 2 | 3 | 4 | 3 |
| 11 Métaphore | 5 | 3 | 4 | 4 | 3,5 |
| 12 Corbeau | 5 | 4 | 3 | 5 | 4 |
| 13 Offre / demande | 5 | 4 | 3 | 4 | 3,5 |
| 14 Taxe | 5 | 5 | 4 | 5 | 4,5 |
| 15 Première Guerre | 4 | 2 | 3 | 4 | 3 |
| 16 Glycémie | 4 | 4 | 3 | 4 | 3,5 |
| **Moyenne** | | | | | **3,78** |

---

## 01 — Résoudre 3x + 5 = 20 (4/5)
La balance (3 sacs + 5 billes contre 20 billes) image bien l'équation ; les 5 billes disparaissent des deux côtés, puis vient la question « Trois sacs pèsent 15 billes ». Les étapes sont nettes, la vérification et la méthode en 3 points sont présentes.
- La division n'est jamais montrée sur la balance : les 15 billes ne sont pas regroupées en 3 tas de 5 sous les sacs. Seule l'étiquette change (« un sac = 5 billes »).
- En fin de leçon, « 3x + 5 = 20 » et « 3x = 15 » restent surlignés tous les deux : on ne voit plus quelle ligne est le résultat.
- La ligne finale x = 15/3 = 5 est en police MathJax à empattements (serif), alors que tout le reste est manuscrit.

## 02 — Cône qui se remplit (4,5/5)
C'est la meilleure scène : le robinet et le filet d'eau, le cône qui se remplit en dégradé, la courbe h(t) liée au niveau avec « vite au début / puis de plus en plus lent », et des compteurs h et t. Le calcul est juste (dh/dt = 1/(2π) ≈ 0,16 ft/min).
- Le résultat dh/dt ≈ 0,16 ft/min est écrit deux fois (en haut au centre et en bas à droite).
- « vitesse : 0,04 ft/min » s'affiche juste sous 0,16 sans dire que c'est à h = 9,8 ft : l'élève voit deux vitesses contradictoires.
- La cote « 4 ft » flotte au-dessus du cône, loin du rayon, et le filet d'eau la traverse presque.

## 03 — Poutre sur deux appuis (4/5)
Le schéma est propre : appuis A/B, charge, cotes 2 m / 4 m / 6 m, et des flèches de réaction proportionnelles (R_A plus longue que R_B). Le calcul par les moments est bien posé.
- La cote « 4 m » disparaît sur le 2e tableau, alors que c'est le bras de levier utile.
- Le bras de levier et le sens de rotation (l'arc de moment) ne sont jamais dessinés : l'« équilibre des moments » reste du texte.
- « R_A = 20 kN » est placé sous la flèche, collé à la cote « 2 m », ce qui fait un bloc confus en bas à gauche.

## 04 — Camion sur un pont (3,5/5)
Le camion qui avance et le diagramme M(a) qui se construit avec le maximum à 500 kN·m au milieu sont réussis, et les formules sont justes.
- En fin de leçon (a = 19 m), le camion dépasse de l'appui droit et sa cabine est dans le vide, hors du pont.
- R1 et R2 ne figurent plus sur le dernier tableau, alors que l'énoncé attend « R1/R2 qui changent » avec la position. Au début, « R1 = 75 kN » touche le bord gauche de l'écran.
- Sur le dernier tableau, un grand vide sépare « donc M_max = 500 kN·m » du cadre de conclusion, qui répète la même valeur.

## 05 — Chute libre (4/5)
La chute de la bille et les graphes z(t) et v(t) liés sont présents, et les valeurs sont justes (2,02 s ; 19,8 m/s ; 71 km/h).
- Les valeurs sont redondantes et pas à la même précision : « t = 2,02 s » puis « Durée : t ≈ 2,0 s » juste en dessous.
- Le 2e tableau (« Mise en équation ») a un schéma axe z / poids isolé à droite, sans lien avec les formules à gauche, et une moitié basse vide.
- Les graduations de l'axe z (25, 20, 15, 10, 5) sont serrées et peu lisibles.

## 06 — Charge d'un condensateur (4/5)
Le circuit, le sens du courant i, la loi des mailles, la courbe exponentielle avec τ, 63 %, la tangente à l'origine et l'asymptote E : tout est juste et complet.
- Le dernier tableau perd le circuit : on ne voit plus le lien entre le circuit et la courbe.
- La tangente à l'origine est un trait tremblé, sans étiquette : l'élève ne sait pas ce que c'est.
- Le 2e tableau est vide sur toute sa moitié basse.

## 07 — Combustion du méthane (4/5)
Les molécules en boules avec une légende, le tableau de comptage C/H/O et l'ajout progressif des molécules d'eau puis de O₂ illustrent bien la méthode.
- Le tableau de comptage disparaît du tableau final : le « Bilan » n'est plus que du texte.
- L'équation équilibrée est surlignée par un cadre bien plus large qu'elle (environ 200 px vides à droite), décalé par rapport à la marge gauche.
- Les formules sont en serif MathJax, à côté de titres manuscrits (mélange de polices).

## 08 — Titrage acide éthanoïque / soude (4/5)
La burette qui se vide, le bécher qui se remplit, la courbe pH(V) liée, la question QCM avant le saut, puis E et la demi-équivalence avec pKa ≈ 4,8 : la scène est riche et la pédagogie très bonne.
- Au début, l'étiquette « pH-mètre » est posée sur le robinet de la burette, pas sur la sonde du bécher : c'est une erreur de légende visible.
- « pKa ≈ 4,8 » est écrit deux fois sur le tableau final.
- La burette n'a pas de graduations chiffrées, et son niveau ne se lit pas.

## 09 — Descente de gradient (3,5/5)
La bille sur la parabole, la tangente rouge, les compteurs d'itération et le pas calculé à la main sont justes et bien amenés.
- Le point attendu, « learning rate trop grand / trop petit », n'existe qu'en texte sur le tableau final : on ne garde aucune trace de la trajectoire lente (η = 0,02) ni de la divergence en zigzag (η = 1,1). La bille finit sagement au fond avec η = 0,30.
- L'étiquette « J(w) » est traversée par la courbe (en haut à droite, sur les trois captures).
- Au début, toute la moitié gauche est vide sous deux lignes de texte.

## 10 — Rétropropagation (3/5)
Le contenu est juste et bien ordonné (passe avant, δ₂, δ₁, exemple chiffré ReLU, piège du σ′ nul), mais il est très peu imagé.
- Le réseau est minuscule (environ 300 px de large), et les gradients ne « remontent » jamais sur ses arêtes : aucune arête colorée, aucun δ posé sur les neurones.
- La flèche « gradient de l'erreur » (au milieu) et la flèche « gradients, couche par couche » (à la fin) flottent en bas de l'écran, sans être alignées sous le réseau.
- Une grande partie de chaque tableau est vide (centre et bas).

## 11 — Comparaison et métaphore (3,5/5)
L'image homme ↔ lion avec « le courage », puis le schéma comparé (comparé / outil / comparant) et le QCM sont clairs.
- « Des étoiles » est dessiné avec des soleils à rayons : l'élève voit des soleils.
- La flèche « ses yeux » part du corps, pas des yeux.
- Le tableau final garde l'homme et le lion sans aucune étiquette ni annotation, et le texte est décalé (x ≈ 560) : l'exemple annoté n'est plus là.

## 12 — Le Corbeau et le Renard (4/5)
La scène d'ouverture (arbre, fromage, « l'odeur »), le texte annoté vers par vers, le QCM sur « le Phénix » et un plan en deux parties : c'est un bon commentaire de lycée.
- La feuille « Repères » recouvre le haut du feuillage de l'arbre.
- Les annotations (« titre de noblesse », « exclamations », « Sans mentir : ironie »…) flottent à droite sans trait qui les relie aux mots visés. « exclamations » est décalé par rapport à son vers.
- Au milieu, le renard et le corbeau sont relégués en bas à droite, et le corbeau est sur une branche sans arbre.

## 13 — Équilibre offre / demande (3,5/5)
Les deux courbes, le point E, le calcul de l'équilibre, puis le déplacement de D vers D′ et le nouvel équilibre E′ sont justes (P = 20, Q = 40, puis P = 24, Q = 48).
- Retours à la ligne orphelins : « … donc P = 20 » puis « € » seul sur la ligne suivante.
- La flèche « on glisse » longe D′, pas la courbe d'origine, ce qui mélange glissement et déplacement. Le surlignage « Le prix change : on glisse sur la courbe » est coupé en deux boîtes.
- Le cadre du QCM, avec la réponse A colorée en rouge, reste sur le tableau final et prend toute la colonne de gauche.

## 14 — Taxe unitaire (4,5/5)
C'est la meilleure leçon d'économie : l'offre décalée de 20 € avec une flèche, les aires SC / SP / État / perte sèche colorées, et un bilan chiffré complet et juste (Q = 30 ; 70 € / 50 € ; 600 € ; 100 € ; 1 500 € contre 1 600 €).
- La droite « Offre + taxe » se voit à travers les aires État et SP (trait parasite dans les aplats).
- La flèche du décalage de 20 € est placée à Q ≈ 50, hors de la zone d'intérêt (elle serait plus parlante à Q = 30).
- Le tableau final est dense à droite : sept lignes de même taille, sans hiérarchie.

## 15 — Causes de la Première Guerre mondiale (3/5)
Le récit est juste (causes profondes / déclencheur, frise 1871–1914, engrenage du 28 juillet au 4 août, Italie neutre puis dans l'Entente en 1915), mais la mise en images est faible.
- Pas de carte : les « blocs d'alliances » sont des boîtes en colonnes, sans géographie, alors que l'énoncé attend « frise et carte des alliances ». La Serbie et la Belgique flottent sans lien sur ce tableau.
- Les pictogrammes sont peu lisibles ou maladroits : François-Ferdinand porte un chapeau conique asiatique, la « poudrière » est une boîte beige, et un personnage assis sans explication occupe le bas gauche du tableau final.
- Le tableau final « 4 causes profondes » ne rappelle pas les quatre causes, et toute sa moitié gauche est vide. La règle « Allié attaqué : on entre en guerre avec lui » simplifie à l'excès (contredite par l'Italie dans la même leçon).

## 16 — Régulation de la glycémie (3,5/5)
Le réservoir « sang » avec son niveau, la courbe liée avec la consigne, le foie qui libère du glucose, la boucle de régulation (2e tableau) et le tableau insuline / glucagon répondent bien à l'énoncé.
- La courbe de résumé a une cassure anguleuse à t = 5 h et finit à 0,9 g/L sans revenir à la consigne, ce qui contredit « retour vers 1 g/L ».
- Le chiffre « 0,99 g/L » s'affiche au milieu alors que le creux de la courbe est vers 0,75 g/L ; les valeurs (1,5 g/L après un repas, 0,75 g/L à l'effort) sont à la limite du physiologique.
- Retour à la ligne orphelin : « Rétroaction négative : retour vers 1 » puis « g/L » seul. La boucle de régulation n'est pas reprise sur le tableau de résumé.

---

## Défauts récurrents

### Prompt (contenu généré)
1. **Le tableau final perd la scène clé.** Le comptage (07), le circuit (06), les réactions (04), la cote 4 m (03), les annotations (11) et la boucle (16) disparaissent : le dernier tableau, celui que l'élève garde en tête, n'est souvent que du texte.
2. **Le visuel attendu reste en texte.** Les cas η trop petit / trop grand ne laissent aucune trace (09), les gradients ne circulent pas sur le réseau (10), il n'y a pas de carte (15), ni division sur la balance (01), ni bras de levier (03).
3. **Place mal utilisée.** Les scènes sont petites (réseau de 10, personnages de 15) et de grandes zones restent vides (moitié basse de 05, 06, 10, 15 ; moitié gauche de 09).
4. **Annotations et flèches sans ancrage.** Annotations flottantes (12), flèches de gradient détachées (10), « on glisse » sur la mauvaise courbe (13), flèche « ses yeux » qui part du corps (11).
5. **Pictogrammes faux ou mal légendés.** Soleils pour des étoiles (11), chapeau conique et poudrière en boîte (15), « pH-mètre » sur la burette (08), camion hors du pont (04).
6. **Valeurs répétées avec une précision différente.** 2,02 s puis 2,0 s (05) ; 0,16 écrit deux fois et 0,04 sans contexte (02) ; pKa écrit deux fois (08).

### Lecteur (rendu)
1. **Retours à la ligne orphelins** dans les textes manuscrits : « € » (13), « g/L » (16), « x ? » dans la carte « À toi » (01), « sol » dans la feuille (05). Il manque des espaces insécables entre nombre et unité, et une largeur de texte adaptée.
2. **Mélange de polices** entre le MathJax à empattements et le manuscrit dans un même bloc (01, 02, 07, 08, 10) : les formules détonnent avec le reste.
3. **Surlignages imparfaits** : cadre bien plus large que le texte (07), surlignage coupé en une boîte par ligne (13), deux lignes surlignées en même temps en fin de leçon (01).
4. **Collisions non détectées** : la feuille « Repères » sur l'arbre (12), l'étiquette de courbe « J(w) » traversée par la courbe (09), la droite « Offre + taxe » visible à travers les aplats (14).
5. **La carte de question (QCM) reste affichée** sur le tableau final avec la réponse colorée (13), et prend la place du résumé.

## Moyenne des notes globales
**3,78 / 5** (60,5 / 16). Exactitude bonne partout, sauf des approximations en 08, 15 et 16. Les points faibles sont la richesse visuelle sur les notions abstraites (10, 15, 09, 11) et la composition des tableaux finaux.
