# Symboles maths, informatique et IA, économie (bloc H)

Fichier : `api/app/scenario/symbols/maths-info-eco.json` (domaine `maths-info-eco`), branche `lib-maths-info-eco`. Aperçu : `/dev/symboles`. Tous dessinés pour Griboard (licence : dessin original), aucun emprunt.

État : ✅ lot 1 (30, validé) · 🔎 lot 2 (17, à valider). Index des symboles du prompt (`docs/PROMPT_SCENARIO.md`) **non régénéré** sur cette branche : à faire par le chat principal à la fusion (le prompt dépasse alors la limite de 12 000 jetons, point à trancher).

## Mathématiques
- ✅ `angle_droit` · P1 — Codage de l'angle droit : petit carré au sommet, côtés le long de +x et de −y (tourner avec rotate) ; origine = sommet. Accroches : vertex, label.
- ✅ `codage_egal` (n) · P1 — Codage de longueurs égales : n petits traits obliques (1 à 3) en travers d'un segment horizontal ; origine = milieu du segment codé. Accroches : center, label.
- ✅ `arc_angle` (a, r, n) · P1 — Arc d'angle au sommet : de l'axe +x jusqu'à a degrés vers le haut (sens direct), n arcs (1 à 3) pour coder des angles égaux ; origine = sommet. Accroches : vertex, label, side1, side2.
- ✅ `cube` (a) · P1 — Cube d'arête a en perspective cavalière, arêtes cachées en pointillés ; sommets ABCD (base) et EFGH (dessus) ; origine = A (coin avant gauche du bas). Accroches : a, b, c, d, e, f, g, h, center.
- ✅ `pave` (L, H, P) · P1 — Pavé droit (parallélépipède rectangle) en perspective cavalière : longueur L, hauteur H, profondeur P ; arêtes cachées en pointillés ; sommets ABCD (base) et EFGH ; origine = A. Accroches : a, b, c, d, e, f, g, h, center.
- ✅ `cylindre` · P1 — Cylindre de révolution droit, base en ellipse, demi-cercle caché de la base en pointillés, axe en pointillés ; origine = centre de la base. Accroches : base, top, radius, left, right, axis.
- ✅ `cone` · P1 — Cône de révolution : sommet en haut, base en ellipse (moitié arrière en pointillés), hauteur et rayon tracés ; origine = centre de la base. Accroches : base, apex, radius, height, left, right, slant.
- ✅ `sphere` · P1 — Sphère (boule) : contour, équateur en ellipse (moitié arrière en pointillés), centre et rayon ; origine = centre. Accroches : center, top, bottom, left, right, radius.
- ✅ `pyramide` · P1 — Pyramide à base carrée (ABCD) et sommet S en perspective cavalière ; arêtes cachées et hauteur [SH] en pointillés ; origine = milieu de la base avant. Accroches : a, b, c, d, s, h, apex.
- ✅ `prisme` · P1 — Prisme droit à base triangulaire (ABC en bas, A'B'C' en haut, notés a2, b2, c2) en perspective cavalière, arêtes cachées en pointillés ; origine = A. Accroches : a, b, c, a2, b2, c2, center.
- ✅ `de` (face) · P1 — Dé à six faces vu de face, face visible = 1 à 6 (points) ; origine = centre de la face. Accroches : center, top, bottom, left, right.
- ✅ `piece` (face) · P1 — Pièce de monnaie pour le pile ou face : face = profil d'une tête, pile = chiffre 1 ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `urne` (rouges, bleues, vertes) · P1 — Urne ouverte avec des boules rouges, bleues et vertes (0 à 5 de chaque) ; origine = milieu du fond. Accroches : bottom, top, left, right, out.
- ✅ `carte_jouer` (couleur) · P1 — Carte à jouer vue de face, couleur cœur, carreau, pique ou trèfle (sans valeur écrite : l'ajouter en étiquette au coin) ; origine = centre. Accroches : center, corner, top, bottom, left, right.
- ✅ `fourche_proba` (n, L, H) · P1 — Élément d'arbre de probabilités : un nœud et n branches (2 à 4) de longueur L, écart vertical H entre les bouts ; b1…b4 = bouts des branches (de haut en bas), p1…p4 = place du poids (probabilité) au-dessus du milieu de chaque branche ; origine = nœud. Chaîner les fourches pour bâtir un arbre (ou utiliser le moteur tree). Accroches : root, b1, p1, b2, p2, b3, p3, b4, p4.
- 🔎 `compas` (ecart) · P3 — Compas ouvert d'un écartement ecart : pointe sèche à gauche, mine à droite, charnière en haut ; origine = milieu entre la pointe et la mine (sur le papier). Accroches : needle, pencil, hinge, top, center.
- 🔎 `rapporteur` · P3 — Rapporteur demi-cercle (rayon 70) gradué de 10 en 10 degrés, repère central ; origine = centre (à poser sur le sommet de l'angle). Accroches : center, zero, deg180, deg90, top.
- 🔎 `equerre` · P3 — Équerre (angle droit en bas à gauche), évidée, graduée sur le bord du bas ; origine = sommet de l'angle droit. Accroches : vertex, end_x, end_y, hyp.
- 🔎 `roue_loterie` (n) · P1 — Roue de loterie partagée en n secteurs égaux (2 à 12), flèche repère en haut ; origine = centre. Accroches : center, pointer, top, bottom, left, right.

## Informatique et IA
- ✅ `neurone_artificiel` (n) · P1 — Neurone artificiel (perceptron) : n entrées fléchées (1 à 4) vers un disque (somme pondérée et activation, petite sigmoïde dessinée), une sortie fléchée ; x1…x4 = départ des entrées, w1…w4 = place des poids ; origine = centre du disque. Accroches : center, out, x1, w1, x2, w2, x3, w3, x4, w4.
- ✅ `couche_reseau` (n) · P1 — Couche d'un réseau de neurones : n neurones (1 à 6) empilés verticalement, écart 34 ; n1…n6 = centres (de haut en bas) pour y brancher les liaisons ; origine = centre de la couche. Accroches : center, top, bottom, n1, n2, n3, n4, n5, n6.
- ✅ `ordinateur` · P2 — Ordinateur de bureau : écran sur pied et clavier ; origine = milieu du bas (sous le clavier). Accroches : bottom, screen, top, left, right.
- ✅ `serveur` · P2 — Serveur : baie de trois unités empilées avec voyants verts ; origine = milieu du sol. Accroches : bottom, top, left, right, center.
- ✅ `base_donnees` · P2 — Base de données : cylindre à trois disques (icône usuelle) ; origine = milieu du bas. Accroches : bottom, top, left, right, center.
- ✅ `nuage_informatique` · P2 — Nuage informatique (cloud, Internet) : nuage bleu clair contouré, distinct du nuage météo ; origine = milieu de la base. Accroches : bottom, top, left, right, center.
- ✅ `routeur` · P2 — Routeur (box) : boîtier, deux antennes et voyants ; origine = milieu du bas. Accroches : bottom, left, right, top, center.
- 🔎 `fichier` · P2 — Fichier (document) : page au coin replié et lignes de texte ; origine = centre. Accroches : center, top, bottom, left, right.
- 🔎 `dossier` · P2 — Dossier (répertoire) jaune avec onglet ; origine = centre. Accroches : center, top, bottom, left, right.
- 🔎 `cadenas` (etat) · P2 — Cadenas fermé ou ouvert (anse soulevée), trou de serrure ; origine = milieu du bas. Accroches : bottom, top, center, left, right.
- 🔎 `cle` · P2 — Clé : anneau à gauche, tige et deux dents ; origine = centre de la clé (horizontale, tourner avec rotate). Accroches : center, ring, tip, left, top.
- 🔎 `robot` · P2 — Robot (IA, agent) : tête carrée à antenne et yeux ronds, corps, bras et jambes ; origine = pieds. Accroches : feet, head, head_top, hand, hand_left, chest.
- 🔎 `puce` · P2 — Puce électronique (processeur, circuit intégré) vue de dessus, quatre broches par côté ; origine = centre. Accroches : center, top, bottom, left, right.
- 🔎 `tableau_pixels` (motif) · P2 — Image en pixels : grille 6 × 6, motif = image (quelques pixels gris foncé et clair qui dessinent un sourire) ou vide (grille seule) ; origine = centre. Accroches : center, top, bottom, left, right, corner.
- 🔎 `filtre_convolution` · P2 — Filtre (noyau de convolution) 3 × 3 orangé, case centrale plus foncée ; origine = centre. À poser sur un tableau de pixels. Accroches : center, top, bottom, left, right, corner.

## Économie et gestion
- ✅ `usine` · P2 — Usine : bâtiment à toit en dents de scie, cheminée qui fume, fenêtres ; origine = sol, au milieu. Agent économique « entreprise de production ». Accroches : ground, top, left, right, center, smoke.
- ✅ `banque` · P2 — Banque : façade à fronton et quatre colonnes (temple), médaillon doré ; origine = sol, au milieu. Agent économique « institution financière ». Accroches : ground, top, left, right, center.
- ✅ `menage` · P2 — Ménage : maison (murs, toit rouge, porte, fenêtre) ; origine = sol, au milieu. Agent économique « ménage » (consommation, travail, épargne). Accroches : ground, top, left, right, center, door.
- ✅ `etat` · P2 — État (administrations publiques) : bâtiment à dôme et colonnes surmonté d'un drapeau (couleur principale = drapeau) ; origine = sol, au milieu. Accroches : ground, top, flag, left, right, center.
- ✅ `entreprise` · P2 — Entreprise (siège, bureaux) : immeuble de bureaux à fenêtres en grille et porte vitrée ; origine = sol, au milieu. Agent économique « société non financière ». Accroches : ground, top, left, right, center.
- ✅ `graphique_tendance` (sens) · P2 — Graphique de tendance : petits axes et courbe brisée fléchée, en hausse (vert) ou en baisse (rouge) ; origine = croisement des axes. Accroches : origin, x_axis, y_axis, center.
- ✅ `pieces_monnaie` (n) · P2 — Pile de n pièces de monnaie (1 à 6) vues de biais ; origine = milieu du bas. Accroches : bottom, top, left, right.
- ✅ `billet` · P2 — Billet de banque : rectangle vert, cadre intérieur, médaillon central et coins ; origine = centre. Accroches : center, top, bottom, left, right, corner.
- 🔎 `magasin` · P2 — Magasin (commerce) : boutique à store rayé rouge et blanc, vitrine et porte ; origine = sol, au milieu. Accroches : ground, top, sign, left, right, door.
- 🔎 `marche` · P2 — Marché (étal) : stand à deux poteaux, toile rayée, caisses de fruits ; origine = sol, au milieu. Lieu de rencontre de l'offre et de la demande. Accroches : ground, top, left, right, center, table.
- 🔎 `caddie` · P2 — Caddie (chariot de supermarché) vers la droite, poignée à gauche ; origine = sol, au milieu. Consommation. Accroches : ground, handle, top, basket, front.
- 🔎 `balance_commerciale` (etat) · P2 — Balance commerciale : balance à deux plateaux, exportations à gauche (accroche exports), importations à droite (imports) ; etat = equilibre, excedent (gauche plus bas) ou deficit (droite plus bas) ; origine = pied. Accroches : foot, pivot, exports, imports, left, right.
- 🔎 `contrat` · P2 — Contrat : document à lignes de texte, signature manuscrite et sceau rouge ; origine = centre. Accroches : center, top, bottom, left, right, signature, seal.
