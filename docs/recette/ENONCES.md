# Jeu d'énoncés de la recette (S07, puis S08)

Même jeu pour la recette à la main sur claude.ai (S07) et pour la comparaison des modèles par l'API (S08). Chaque domaine a un énoncé **simple** et un **complexe**. Brouillon, à valider dans le chat Claude avant le bloc D. **S08p** : l'énoncé 2 (réservoir conique) était celui de l'exemple `reservoir` du prompt, il mesurait une recopie : remplacé par une cuve cylindrique couchée.

| # | Domaine | Niveau | Mode | Énoncé | Ce que le tableau doit montrer |
|---|---|---|---|---|---|
| 1 | Maths | simple | Mon exercice | Résoudre 3x + 5 = 20. | étapes d'isolement de x, une question de vérification |
| 2 | Maths | complexe | Mon exercice | Une cuve cylindrique couchée (rayon 1 m, longueur 5 m) se remplit à 0,2 m³/min. À quelle vitesse monte l'eau quand sa hauteur vaut h = 0,5 m ? Et quand la cuve est à moitié pleine ? (réponses : largeur de la surface 2√(h(2 − h)), dh/dt = 0,2 / (5 × √3) ≈ 0,023 m/min, puis 0,02 m/min, le plus lent) | la section circulaire qui se remplit, la largeur de la surface qui grandit puis rétrécit, la courbe h(t) liée (lente au milieu) |
| 3 | Génie civil | simple | Mon exercice | Poutre de 6 m sur deux appuis, charge de 30 kN à 2 m de l'appui gauche : réactions d'appui ? | poutre, flèches de forces, équilibre des moments |
| 4 | Génie civil | complexe | Mon exercice | Un camion de 100 kN traverse un pont de 20 m sur deux appuis : moment fléchissant sous le camion selon sa position, et valeur maximale ? | camion qui avance, R1/R2 qui changent, diagramme M(x) qui se construit |
| 5 | Physique | simple | Mon exercice | Une bille tombe de 20 m sans frottement : durée de chute et vitesse à l'arrivée ? | chute animée, graphes z(t) et v(t) |
| 6 | Physique | complexe | Mon exercice | Charge d'un condensateur (R = 1 kΩ, C = 100 µF, E = 5 V) : u_C(t), constante de temps, valeur à t = τ ? | circuit, courbe exponentielle liée au temps, τ marqué |
| 7 | Chimie | simple | Mon exercice | Équilibrer la combustion du méthane. | molécules ou formules, comptage des atomes de chaque côté |
| 8 | Chimie | complexe | Mon exercice | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L par la soude 0,1 mol/L : allure de la courbe de pH, volume à l'équivalence, pKa ? | burette qui verse, courbe pH(V) liée, demi-équivalence |
| 9 | IA / info | simple | Une notion | C'est quoi le gradient descent ? (L3) | bille qui descend une courbe de coût, learning rate trop grand / trop petit |
| 10 | IA / info | complexe | Une notion | La rétropropagation sur un réseau à une couche cachée (M1) | graphe du réseau, gradients qui remontent couche par couche |
| 11 | Littéraire | simple | Une notion | Différence entre comparaison et métaphore (lycée) | exemples annotés, schéma comparé |
| 12 | Littéraire | complexe | Mon exercice | Commentaire de « Le Corbeau et le Renard » (La Fontaine) : la stratégie du renard | texte annoté, étapes de la manipulation, plan possible |
| 13 | Économie | simple | Une notion | Équilibre offre / demande (L1) | deux courbes, point d'équilibre, déplacement d'une courbe |
| 14 | Économie | complexe | Mon exercice | Effet d'une taxe unitaire sur un marché : prix, quantités, perte sèche | courbes qui se décalent, aires de surplus colorées |
| 15 | Histoire | simple | Une notion | Les causes de la Première Guerre mondiale (lycée) | frise et carte des alliances |
| 16 | Biologie | complexe | Une notion | La régulation de la glycémie (L1) | boucle de régulation, niveaux qui montent et descendent |
| 17 | Maths | exercice complet | Mon exercice | Exercice de bac. Soit f la fonction définie sur ℝ par f(x) = (x + 1)e^(−x). 1. Déterminer les limites de f en −∞ et en +∞. 2. Calculer f′(x) et dresser le tableau de variations de f. 3. Donner l'équation de la tangente à la courbe au point d'abscisse 0. 4. Montrer que l'équation f(x) = 0,5 admet une unique solution α sur [0 ; +∞[ et en donner un encadrement à 10⁻² près. 5. Vérifier que F(x) = −(x + 2)e^(−x) est une primitive de f et calculer l'aire sous la courbe entre 0 et 1. (Terminale) | courbe de f qui se construit, signe de f′ et tableau de variations, tangente, α encadré sur la courbe, aire coloriée |
| 18 | Physique | exercice complet | Mon exercice | Un ballon est lancé depuis le sol avec une vitesse v₀ = 15 m/s sous un angle de 40° au-dessus de l'horizontale ; on prend g = 9,8 m/s² et on néglige les frottements. 1. Établir les équations horaires x(t) et y(t). 2. En déduire l'équation de la trajectoire. 3. Calculer la hauteur maximale atteinte. 4. Calculer la portée. 5. Un mur de 3 m de haut se trouve à 15 m du point de lancement : le ballon passe-t-il au-dessus ? (L1) | ballon animé sur sa trajectoire, vecteur vitesse et composantes, flèche et portée marquées, le mur et la hauteur du ballon à x = 15 m |
| 19 | Automatique | complexe | Mon exercice | Commande par retour d'état (S13u). Système d'ordre 2 : ẋ = Ax + Bu avec A = [[0, 1], [−2, −3]], B = [[0], [1]], u = −Kx. Déterminer K = (k₁ k₂) pour placer les pôles en boucle fermée en −4 et −5. | A − BK écrit, **det(sI − (A − BK))** développé en s² + (3 + k₂)s + (2 + k₁), polynôme voulu (s + 4)(s + 5) = s² + 9s + 20 développé, identification, k₁ = 18, k₂ = 6 encadrés ; aucune étape de la méthode sautée |
| 20 | Maths | simple | Une notion | Somme des termes d'une suite géométrique dont le premier terme est U_p (S13zb) : le plan donne la somme de U_p à U_n, jamais de U_0 ; en cours de leçon, « non, je veux à partir de Up » barre les lignes inutiles du « Au programme » et écrit la nouvelle suite | formule de la somme de U_p à U_n, nombre de termes n − p + 1 |
| 21 | Géographie | simple | Une notion | Quelle est la capitale du Sénégal ? (S13z2) | la silhouette simplifiée du Sénégal, Dakar placée sur la côte et nommée, le drapeau en formes simples (bandes verte, jaune, rouge, étoile verte au centre) ; au moins 2 figures |
| 22 | Musique | simple | Une notion | Les figures de notes (S13z2) | la portée dessinée (5 lignes), la ronde, la blanche, la noire et la croche dessinées avec leur durée (4, 2, 1, ½ temps) ; au moins 2 figures |

## Grille de notation (par scénario)

- JSON valide du premier coup (oui / non, nombre de reprises)
- Exactitude (calculs, faits)
- Richesse visuelle (scène vivante, variables liées, couleurs)
- Lisibilité (rien ne se chevauche, taille des textes)
- Pédagogie (questions au bon moment, indices utiles)
- Note globale sur 5, défauts notés
