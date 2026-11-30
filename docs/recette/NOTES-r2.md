# Recette du prompt : notes du correcteur indépendant

Notation sur 5 (demi-points permis), d'après les captures début / milieu / fin (thème clair) ; les scénarios JSON n'ont servi qu'à vérifier le texte dit et l'ordre des actions. Le validateur a déjà accepté les 16 : la note juge ce qu'un élève voit.

| N° | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|
| 01 Équation | 5 | 4 | 4 | 5 | 4 |
| 02 Cône | 5 | 5 | 3 | 4 | 4 |
| 03 Poutre | 5 | 3 | 3 | 4 | 3,5 |
| 04 Pont | 5 | 4 | 3 | 4 | 4 |
| 05 Chute | 5 | 4 | 3 | 4 | 4 |
| 06 Condensateur | 5 | 4 | 3 | 4 | 3,5 |
| 07 Méthane | 5 | 5 | 4 | 4 | 4,5 |
| 08 Titrage | 4 | 5 | 4 | 5 | 4,5 |
| 09 Gradient | 4 | 3 | 3 | 4 | 3 |
| 10 Rétropropagation | 5 | 3 | 3 | 4 | 3,5 |
| 11 Métaphore | 5 | 3 | 3 | 4 | 3,5 |
| 12 Corbeau | 4 | 4 | 3 | 4 | 3,5 |
| 13 Offre / demande | 5 | 3 | 3 | 4 | 3,5 |
| 14 Taxe | 5 | 5 | 4 | 5 | 4,5 |
| 15 1re Guerre mondiale | 4 | 3 | 3 | 4 | 3,5 |
| 16 Glycémie | 4 | 3 | 3 | 4 | 3,5 |

**Moyenne des notes globales : 60,5 / 16 ≈ 3,8 / 5.**

Lecture d'ensemble : les calculs sont justes partout. Les scènes de sciences « dures » (02, 07, 08, 14) sont vraiment vivantes, avec des variables liées. Ce qui fait baisser les notes, c'est surtout la mise en page vue par l'élève : sous-titre posé sur le contenu, ordre de lecture cassé, tableaux finaux sans image, éléments périmés. Les leçons « notion » (09 à 13, 15, 16) illustrent nettement moins que les exercices.

---

## 01 Équation 3x + 5 = 20 (4)
- La balance est une bonne image, mais à la fin on ne voit pas « 1 sac = 5 billes » : les 15 billes ne sont jamais réparties en 3 tas de 5, alors que c'est le geste clé. Les « billes » sont dessinées comme des carrés.
- Le quart haut-gauche est vide pendant toute la leçon, et la balance est reléguée en bas à gauche.
- Dans la colonne de calcul, la ligne $x = \frac{15}{3} = 5$ est en police MathJax (serif), alors que les autres lignes sont manuscrites. Le surlignage de « 3x + 5 = 20 » à la fin n'a pas de raison visible.

## 02 Réservoir conique (4)
- Au milieu, le sous-titre recouvre l'axe des t et ses graduations (0, 20, 40, 60, 80).
- À la fin, « vitesse : 0,04 ft/min » (valeur en direct à h = 9,8) est placée juste sous « dh/dt|h=5 ≈ 0,16 ft/min ». L'élève lit deux vitesses contradictoires. Le résultat 0,16 est en plus écrit deux fois (au centre et à droite).
- La cote « 4 ft » flotte au-dessus du cône au lieu d'être sur le rayon, et le filet d'eau du robinet la traverse. Le point h = 5 n'est pas marqué sur la courbe h(t), alors que c'est l'instant demandé.

## 03 Poutre sur deux appuis (3,5)
- L'ordre de lecture est cassé : la vérification « En B : 20 × 6 = 30 × 4 = 120 kN·m » apparaît en haut, au-dessus de « Moments en A », parce qu'elle occupe la place de la ligne « Forces : R_A + R_B = 30 » effacée. Du coup, « R_A = 30 − 10 » renvoie à une équation qui n'est plus au tableau.
- Les flèches R_A et R_B commencent 70 px sous les appuis : elles ne touchent pas la poutre. L'arc rouge « moment » coupe la poutre près de A, et il est difficile de comprendre de quel moment il s'agit.
- La scène est statique : rien ne bouge, aucun bras de levier n'est dessiné. La phrase finale (« Plus la charge est près d'un appui… ») n'est illustrée par rien.

## 04 Camion sur un pont (4)
- L'étiquette « R1 = 75 kN » est collée au bord gauche (x ≈ 8), loin sous sa flèche, et la flèche R1 ne touche pas l'appui.
- À la fin (a = 19 m), la cabine du camion dépasse de l'appui B, hors du pont. Sur le dernier tableau, R1 et R2 ne sont plus visibles : on ne voit pas « R1/R2 qui changent », pourtant demandé par l'énoncé.
- Un grand trou vide sépare « donc M_max = 500 » de l'encadré final (place laissée par la question). Au début, le sous-titre recouvre la cote « L = 20 m ».

## 05 Chute libre (4)
- Au milieu, le sous-titre masque le sol et l'étiquette « sol : z = 0 ».
- Le tableau 2 redessine une petite scène (axe z, bille, P) en bas à droite et laisse toute la moitié gauche-bas vide. La bille est un heptagone et non un disque (rendu).
- À la fin, le calcul de t (√(40/9,8)) n'est plus visible (il est dans la miniature) : l'élève ne voit que les résultats.

## 06 Condensateur (3,5)
- L'étiquette de l'axe vertical s'affiche brute : « $u_C$ (V) ». C'est un bug visible par l'élève (lecteur : le LaTeX n'est pas rendu dans les étiquettes d'axes).
- Le circuit disparaît dès le tableau 2 : la courbe n'est jamais vue à côté du circuit. Rien n'indique la charge en cours (pas de courant, pas de remplissage du condensateur).
- On lit deux fois de suite « τ = 1000 × 0,0001 = 0,1 s » puis « τ = RC = 0,1 s = 100 ms », et un trou vide sépare « u_C(τ) ≈ 3,16 V » de la conclusion.

## 07 Combustion du méthane (4,5)
- Au milieu, le sous-titre recouvre la ligne O du tableau de comptage, au moment précis où le tuteur parle de l'oxygène.
- Les atomes sont des octogones (rendu des cercles). Dans H₂O, les H chevauchent fortement le O.
- Le tableau de comptage n'est plus là à la fin : il est remplacé par une phrase « Bilan ». L'équation équilibrée est centrée, alors que tout le reste est aligné à gauche. Toute la moitié basse est vide.

## 08 Titrage acide éthanoïque (4,5)
- Au début, l'étiquette « pH-mètre » est posée sur le robinet de la burette. La vraie sonde, le trait épais dans le bécher, n'a pas d'étiquette : c'est une erreur de légende (Ex.).
- Le titre de la note repliée est tronqué : « Demi-équivalen » (lecteur). Au début, la pointe de la burette est loin au-dessus du bécher.
- Dans la question, les boutons A, B et C ont trois largeurs différentes (ajustées au texte), ce qui donne un aspect irrégulier. Le pH à l'équivalence (≈ 8,7) n'est pas écrit, seul le point E l'est.

## 09 Descente de gradient (3)
- Le tableau final est contradictoire : « trop grand : ça diverge » reste affiché à côté de « η = 0,25 » et « w = 3,97 » (bille au fond). Le cas « trop petit » a été effacé, si bien que l'élève ne voit jamais les deux cas côte à côte.
- La bille ne laisse aucune trace de ses pas : pas de zigzag de divergence ni de petits pas visibles. Le tableau 2 (« La règle de mise à jour ») n'a aucune image : le pas w : 2 → 3 n'est pas montré sur la courbe.
- Au début, le sous-titre recouvre la graduation « 2 » de l'axe w. Sur le tableau final, un trou vide sépare « trop grand » de « bon η ».

## 10 Rétropropagation (3,5)
- Le réseau est minuscule (nœuds de 30 px) et aucun gradient ne « remonte » le long des arêtes : il n'y a qu'un texte « ← rétropropagation ». Un « L » rouge flotte, isolé, à droite de la sortie.
- Au tableau 2, « ∂L/∂W₁ = δ₁xᵀ » est placé tout en haut, avant δ₂ dont il dépend : l'ordre de lecture est inversé. La ligne « z₁ = W₁x + b₁ » est petite et grise.
- L'exemple chiffré final (graphe de calcul) est bon, mais w₂ = 3 et y = 1 ne sont lisibles que dans la note repliée « Données ». ∂L/∂w₁ = 0,75 est écrit deux fois.

## 11 Comparaison et métaphore (3,5)
- Le premier tableau est vide aux trois quarts : un petit soleil au centre et une Léa minuscule en bas à gauche, sans lien visuel avec la phrase « Ton sourire est un soleil ».
- Au milieu, le sous-titre recouvre le lac et son reflet, qui sont la meilleure image de la leçon.
- Le tableau final s'intitule « À toi de transformer » mais montre le tableau récapitulatif. La réponse « Ses yeux brillent comme des étoiles » flotte à gauche, sans rappel de la phrase de départ. La conclusion « ressemble à… ou est ? » est sibylline.

## 12 Le Corbeau et le Renard (3,5)
- Au début, la scène est rejetée à droite et l'étiquette « Maître Renard » est cachée par le sous-titre. Toute la moitié gauche est vide.
- Le plan final est une liste plate : « • I. », « • 1. » et « • 2. » sont au même niveau, avec puces et numéros mélangés. La hiérarchie du plan est illisible (lecteur ou prompt : pas de liste imbriquée).
- Le vers 8 (« Se rapporte à votre plumage ») est le seul vers du discours sans surlignage. L'annotation « sans mentir : ironie » est approximative (c'est une fausse garantie de sincérité, une antiphrase au mieux).

## 13 Offre et demande (3,5)
- Le premier tableau est presque vide : deux bonshommes de 70 px en bas, et le producteur est caché par le sous-titre.
- Au milieu, le sous-titre recouvre les graduations 0 et 5 de l'axe Q. Les courbes D et D′ ne sont pas étiquetées (seule O l'est), et le nouvel équilibre n'est pas marqué.
- Le tableau final n'a que du texte, sans aucun graphe. Le surlignage jaune de la liste est décalé : il commence au milieu de la première ligne et s'arrête avant la dernière (lecteur).

## 14 Taxe unitaire (4,5)
- Le bilan « 450 + 450 + 600 = 1500 € (avant : 1600 €) » s'affiche tout en haut de la colonne, au-dessus de « Taxe : 20 € par unité » et de ses prémisses. Le lecteur a rempli une place libérée, ce qui casse l'ordre de lecture.
- Le titre de la note repliée est tronqué : « Données (chois » (lecteur). Au début et au milieu, le sous-titre masque les graduations 40 à 100 et « Q (unités) ».
- La nouvelle offre (violette) disparaît sous les aires colorées entre Q = 0 et 30. L'ancienne offre grise traverse le rectangle « État ».

## 15 Causes de la Première Guerre mondiale (3,5)
- L'énoncé demandait une « carte des alliances ». Le scénario l'annonce (« l'Europe de 1914 en carte simplifiée ») mais montre des boîtes sans géographie, avec des flèches orientées pour des relations symétriques. La frise (miniature) est clairsemée, avec de tout petits points.
- Au début, l'étiquette « poudrière » est cachée par le sous-titre. Sur le tableau final, un bonhomme assis à un bureau flotte en bas au centre sans aucune explication, et « Sarajevo = le déclencheur » est écrit deux fois.
- Sur le tableau des blocs, le lien Russie → Serbie (le cœur de l'engrenage) est absent. La moitié gauche du tableau final est vide.

## 16 Régulation de la glycémie (3,5)
- Au milieu, les barres d'insuline et de glucagon sont quasi invisibles (un trait vert et un trait violet en bas), et l'étiquette « glucagon » est cachée par le sous-titre. La boucle hormonale ne se voit donc pas sur ce tableau.
- Le schéma « glucose du sang ⇄ foie (glycogène) » est effacé avant la dernière question, et le tableau final n'a plus que du texte. L'encadré « À toi » reste affiché alors que la solution « 1 g/L × 5 L = 5 g » est déjà écrite à gauche.
- « Pas assez d'insuline : diabète » est réducteur en L1 : cela ignore l'insulinorésistance du diabète de type 2 (Ex.). La jauge (tube) n'a pas de graduation : elle ne montre pas où se situent 0,7 et 1,1 g/L.

---

## Défauts récurrents

1. **Le sous-titre recouvre le bas du tableau (lecteur + prompt).** La bulle de sous-titre (y ≈ 715 à 770) masque axes, graduations et étiquettes en 02, 04, 05, 07, 09, 11, 12, 13, 14, 15 et 16 : sol, « Maître Renard », « poudrière », « glucagon », ligne O du tableau, lac. Le lecteur devrait réserver cette bande, ou décaler le sous-titre sous la zone de dessin. Le prompt devrait interdire d'y dessiner.
2. **Ordre de lecture cassé et trous visibles (lecteur).** Une nouvelle ligne de la zone calc vient remplir une place libérée au-dessus des précédentes : vérification au-dessus du calcul en 03, bilan au-dessus des prémisses en 14, ∂L/∂W₁ avant δ₂ en 10. À l'inverse, la disparition d'un encadré de question laisse un grand trou (04, 06, 09). Le placement devrait toujours ajouter à la suite de la dernière ligne et tasser les trous.
3. **Tableaux finaux sans image et grandes zones vides (prompt).** La dernière scène est souvent effacée ou omise : 09 (règle sans courbe), 11, 12, 13 (bilan sans graphe), 15, 16 (schéma du foie effacé). Plusieurs tableaux laissent la moitié de l'espace vide (01, 11 et 13 au début, 12 et 15 à la fin). Le prompt devrait exiger que chaque tableau garde une image qui porte l'idée, et équilibrer les zones.
4. **Éléments périmés ou contradictoires laissés au tableau (prompt).** Exemples : « trop grand : ça diverge » à côté de η = 0,25 (09), « vitesse 0,04 » sous « 0,16 » (02), équation des forces effacée mais encore utilisée (03), titre « À toi de transformer » sur un récapitulatif (11), résultats écrits deux fois (02, 06, 10, 15). Il faut une vérification de l'état final du tableau : chaque élément visible est-il encore vrai et utile ?
5. **Étiquettes et flèches détachées de leur objet (prompt, éventuellement validateur).** Exemples : réactions qui ne touchent pas les appuis (03, 04), « R1 » collé au bord (04), « 4 ft » hors du rayon (02), « pH-mètre » sur la burette (08), « L » isolé (10), camion qui dépasse du pont (04), courbes D/D′ sans nom (13). Le prompt devrait imposer l'ancrage par `near`/`at` sur l'objet, et le validateur pourrait vérifier qu'une flèche de force touche son point d'application.

Défauts de rendu du lecteur, hors scénario :
- Le LaTeX n'est pas rendu dans les étiquettes d'axes : « $u_C$ (V) » en 06.
- Les cercles sont dessinés en polygones à 7 ou 8 côtés : bille (05), atomes (07), neurones (10), soleil (11).
- Les titres des notes repliées sont tronqués : « Demi-équivalen » (08), « Données (chois » (14).
- Le surlignage d'une liste est mal calé (13).
- Il n'y a pas de liste imbriquée pour un plan (12).
- Les polices sont mélangées sur une même ligne (manuscrit et MathJax serif) : 01, 03, 08. C'est surtout visible pour les unités (« kN », « mL »).
- Les boutons de choix ont des largeurs inégales (08, 13).
