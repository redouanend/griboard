# Symboles maths, informatique et IA, économie (bloc H)

Fichier : `api/app/scenario/symbols/maths-info-eco.json` (domaine `maths-info-eco`), branche `lib-maths-info-eco`. Aperçu : `/dev/symboles`. Tous dessinés pour Griboard (licence : dessin original), aucun emprunt.

État : lots 1 et 2 validés, lot 3 commité sans relecture (décision du chat principal).

Doublons retirés (déjà dans `pictos.json` sur main) : `magasin`, `cle`, `billet`, `de`, `urne`, `carte_jouer`, `cadenas`, `roue_loterie`. Renommés : `piece` → `piece_pile_face` (pile ou face), `ordinateur` → `ordinateur_bureau` (PC fixe des schémas réseau ; `ordinateur` de pictos = portable). Index du prompt non régénéré (décision du 09/12 : index par domaine de la leçon, session L1).

## Mathématiques
- ✅ `angle_droit` · P1 · lot 1 — Codage de l'angle droit : petit carré au sommet, côtés le long de +x et de −y (tourner avec rotate) ; origine = sommet. Accroches : vertex, label.
- ✅ `codage_egal` (n) · P1 · lot 1 — Codage de longueurs égales : n petits traits obliques (1 à 3) en travers d'un segment horizontal ; origine = milieu du segment codé. Accroches : center, label.
- ✅ `arc_angle` (a, r, n) · P1 · lot 1 — Arc d'angle au sommet : de l'axe +x jusqu'à a degrés vers le haut (sens direct), n arcs (1 à 3) pour coder des angles égaux ; origine = sommet. Accroches : vertex, label, side1, side2.
- ✅ `cube` (a) · P1 · lot 1 — Cube d'arête a en perspective cavalière, arêtes cachées en pointillés ; sommets ABCD (base) et EFGH (dessus) ; origine = A (coin avant gauche du bas). Accroches : a, b, c, d, e, f, g, h, center.
- ✅ `pave` (L, H, P) · P1 · lot 1 — Pavé droit (parallélépipède rectangle) en perspective cavalière : longueur L, hauteur H, profondeur P ; arêtes cachées en pointillés ; sommets ABCD (base) et EFGH ; origine = A. Accroches : a, b, c, d, e, f, g, h, center.
- ✅ `cylindre` · P1 · lot 1 — Cylindre de révolution droit, base en ellipse, demi-cercle caché de la base en pointillés, axe en pointillés ; origine = centre de la base. Accroches : base, top, radius, left, right, axis.
- ✅ `cone` · P1 · lot 1 — Cône de révolution : sommet en haut, base en ellipse (moitié arrière en pointillés), hauteur et rayon tracés ; origine = centre de la base. Accroches : base, apex, radius, height, left, right, slant.
- ✅ `sphere` · P1 · lot 1 — Sphère (boule) : contour, équateur en ellipse (moitié arrière en pointillés), centre et rayon ; origine = centre. Accroches : center, top, bottom, left, right, radius.
- ✅ `pyramide` · P1 · lot 1 — Pyramide à base carrée (ABCD) et sommet S en perspective cavalière ; arêtes cachées et hauteur [SH] en pointillés ; origine = milieu de la base avant. Accroches : a, b, c, d, s, h, apex.
- ✅ `prisme_droit` · P1 · lot 1 — Prisme droit à base triangulaire (ABC en bas, A'B'C' en haut, notés a2, b2, c2) en perspective cavalière, arêtes cachées en pointillés ; origine = A. Accroches : a, b, c, a2, b2, c2, center.
- ✅ `piece_pile_face` (face) · P1 · lot 1 — Pièce de monnaie pour le pile ou face : face = profil d'une tête, pile = chiffre 1 ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `fourche_proba` (n, L, H) · P1 · lot 1 — Élément d'arbre de probabilités : un nœud et n branches (2 à 4) de longueur L, écart vertical H entre les bouts ; b1…b4 = bouts des branches (de haut en bas), p1…p4 = place du poids (probabilité) au-dessus du milieu de chaque branche ; origine = nœud. Chaîner les fourches pour bâtir un arbre (ou utiliser le moteur tree). Accroches : root, b1, p1, b2, p2, b3, p3, b4, p4.
- ✅ `compas` (ecart) · P3 · lot 2 — Compas ouvert d'un écartement ecart : pointe sèche à gauche, mine à droite, charnière en haut ; origine = milieu entre la pointe et la mine (sur le papier). Accroches : needle, pencil, hinge, top, center.
- ✅ `rapporteur` · P3 · lot 2 — Rapporteur demi-cercle (rayon 70) gradué de 10 en 10 degrés, repère central ; origine = centre (à poser sur le sommet de l'angle). Accroches : center, zero, deg180, deg90, top.
- ✅ `equerre` · P3 · lot 2 — Équerre (angle droit en bas à gauche), évidée, graduée sur le bord du bas ; origine = sommet de l'angle droit. Accroches : vertex, end_x, end_y, hyp.
- ✅ `regle_graduee` · P3 · lot 3 — Règle graduée de 12 cm (graduation tous les 10 px, grande tous les 50) ; origine = graduation 0, sur le bord gradué (en haut). Accroches : zero, end, mid, bottom.
- ✅ `venn` (n, univers) · P2 · lot 3 — Diagramme de Venn à 2 ou 3 ensembles (cercles translucides bleu, orange, vert) dans un univers (rectangle, univers = oui) ; accroches a, b, c = places des noms des ensembles, ab, ac, bc, abc = zones communes, u = nom de l'univers ; origine = centre. Accroches : center, a, b, c, ab, ac, bc, abc, u, top, bottom.
- ✅ `croix_point` · P1 · lot 3 — Point marqué d'une croix (×), comme sur une figure de géométrie ; origine = le point. Accroches : point, label, below.
- ✅ `codage_parallele` (n) · P2 · lot 3 — Codage de droites parallèles : n chevrons (1 à 3) pointant vers la droite, à poser sur chaque droite parallèle (tourner avec rotate) ; origine = milieu. Accroches : center, label.
- ✅ `camembert` (p) · P2 · lot 3 — Diagramme circulaire (camembert) avec une part de p % mise en couleur (sens des aiguilles d'une montre depuis le haut) ; accroches part et reste = places des étiquettes ; origine = centre. Accroches : center, part, reste, top, bottom, left, right.

## Informatique et IA
- ✅ `neurone_artificiel` (n) · P1 · lot 1 — Neurone artificiel (perceptron) : n entrées fléchées (1 à 4) vers un disque (somme pondérée et activation, petite sigmoïde dessinée), une sortie fléchée ; x1…x4 = départ des entrées, w1…w4 = place des poids ; origine = centre du disque. Accroches : center, out, x1, w1, x2, w2, x3, w3, x4, w4.
- ✅ `couche_reseau` (n) · P1 · lot 1 — Couche d'un réseau de neurones : n neurones (1 à 6) empilés verticalement, écart 34 ; n1…n6 = centres (de haut en bas) pour y brancher les liaisons ; origine = centre de la couche. Accroches : center, top, bottom, n1, n2, n3, n4, n5, n6.
- ✅ `ordinateur_bureau` · P2 · lot 1 — Ordinateur de bureau : écran sur pied et clavier ; origine = milieu du bas (sous le clavier). Accroches : bottom, screen, top, left, right.
- ✅ `serveur` · P2 · lot 1 — Serveur : baie de trois unités empilées avec voyants verts ; origine = milieu du sol. Accroches : bottom, top, left, right, center.
- ✅ `base_donnees` · P2 · lot 1 — Base de données : cylindre à trois disques (icône usuelle) ; origine = milieu du bas. Accroches : bottom, top, left, right, center.
- ✅ `nuage_informatique` · P2 · lot 1 — Nuage informatique (cloud, Internet) : nuage bleu clair contouré, distinct du nuage météo ; origine = milieu de la base. Accroches : bottom, top, left, right, center.
- ✅ `routeur` · P2 · lot 1 — Routeur (box) : boîtier, deux antennes et voyants ; origine = milieu du bas. Accroches : bottom, left, right, top, center.
- ✅ `fichier` · P2 · lot 2 — Fichier (document) : page au coin replié et lignes de texte ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `robot` · P2 · lot 2 — Robot (IA, agent) : tête carrée à antenne et yeux ronds, corps, bras et jambes ; origine = pieds. Accroches : feet, head, head_top, hand, hand_left, chest.
- ✅ `puce` · P2 · lot 2 — Puce électronique (processeur, circuit intégré) vue de dessus, quatre broches par côté ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `tableau_pixels` (motif) · P2 · lot 2 — Image en pixels : grille 6 × 6, motif = image (quelques pixels gris foncé et clair qui dessinent un sourire) ou vide (grille seule) ; origine = centre. Accroches : center, top, bottom, left, right, corner.
- ✅ `filtre_convolution` · P2 · lot 2 — Filtre (noyau de convolution) 3 × 3 orangé, case centrale plus foncée ; origine = centre. À poser sur un tableau de pixels. Accroches : center, top, bottom, left, right, corner.
- ✅ `commutateur` · P2 · lot 3 — Commutateur réseau (switch) : boîtier plat à huit ports et voyants ; origine = milieu du bas. Accroches : bottom, top, left, right, center.
- ✅ `disque_dur` · P2 · lot 3 — Disque dur (stockage) : boîtier, plateau et bras de lecture ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `wifi` · P2 · lot 3 — Signal sans fil (Wi-Fi) : trois arcs et un point ; origine = le point (en bas). Accroches : source, top, left, right.
- ✅ `cartes_caracteristiques` (n) · P2 · lot 3 — Cartes de caractéristiques (feature maps) d'un réseau convolutif : n carrés empilés en profondeur (2 à 6), décalés vers le haut à droite ; origine = centre du carré de devant. Accroches : center, front, back, top, bottom, left, right.
- ✅ `vecteur_colonne` (n) · P2 · lot 3 — Vecteur colonne (plongement, embedding, sortie d'une couche) : n cases empilées (1 à 8) ; c1…c8 = centres des cases, de haut en bas ; origine = centre. Accroches : center, top, bottom, c1, c2, c3, c4, c5, c6, c7, c8.
- ✅ `terminal` · P2 · lot 3 — Terminal (console, ligne de commande) : fenêtre sombre avec invite > et curseur ; origine = centre. Accroches : center, top, bottom, left, right, prompt.
- ✅ `fenetre_navigateur` · P2 · lot 3 — Fenêtre de navigateur (page web) : barre de titre, barre d'adresse et lignes de contenu ; origine = centre. Accroches : center, top, bottom, left, right, address.

## Économie et gestion
- ✅ `usine` · P2 · lot 1 — Usine : bâtiment à toit en dents de scie, cheminée qui fume, fenêtres ; origine = sol, au milieu. Agent économique « entreprise de production ». Accroches : ground, top, left, right, center, smoke.
- ✅ `banque` · P2 · lot 1 — Banque : façade à fronton et quatre colonnes (temple), médaillon doré ; origine = sol, au milieu. Agent économique « institution financière ». Accroches : ground, top, left, right, center.
- ✅ `menage` · P2 · lot 1 — Ménage : maison (murs, toit rouge, porte, fenêtre) ; origine = sol, au milieu. Agent économique « ménage » (consommation, travail, épargne). Accroches : ground, top, left, right, center, door.
- ✅ `etat` · P2 · lot 1 — État (administrations publiques) : bâtiment à dôme et colonnes surmonté d'un drapeau (couleur principale = drapeau) ; origine = sol, au milieu. Accroches : ground, top, flag, left, right, center.
- ✅ `entreprise` · P2 · lot 1 — Entreprise (siège, bureaux) : immeuble de bureaux à fenêtres en grille et porte vitrée ; origine = sol, au milieu. Agent économique « société non financière ». Accroches : ground, top, left, right, center.
- ✅ `graphique_tendance` (sens) · P2 · lot 1 — Graphique de tendance : petits axes et courbe brisée fléchée, en hausse (vert) ou en baisse (rouge) ; origine = croisement des axes. Accroches : origin, x_axis, y_axis, center.
- ✅ `pieces_monnaie` (n) · P2 · lot 1 — Pile de n pièces de monnaie (1 à 6) vues de biais ; origine = milieu du bas. Accroches : bottom, top, left, right.
- ✅ `marche` · P2 · lot 2 — Marché (étal) : stand à deux poteaux, toile rayée, caisses de fruits ; origine = sol, au milieu. Lieu de rencontre de l'offre et de la demande. Accroches : ground, top, left, right, center, table.
- ✅ `caddie` · P2 · lot 2 — Caddie (chariot de supermarché) vers la droite, poignée à gauche ; origine = sol, au milieu. Consommation. Accroches : ground, handle, top, basket, front.
- ✅ `balance_commerciale` (etat) · P2 · lot 2 — Balance commerciale : balance à deux plateaux, exportations à gauche (accroche exports), importations à droite (imports) ; etat = equilibre, excedent (gauche plus bas) ou deficit (droite plus bas) ; origine = pied. Accroches : foot, pivot, exports, imports, left, right.
- ✅ `contrat` · P2 · lot 2 — Contrat : document à lignes de texte, signature manuscrite et sceau rouge ; origine = centre. Accroches : center, top, bottom, left, right, signature, seal.
- ✅ `tirelire` · P2 · lot 3 — Tirelire cochon (épargne) avec une pièce au-dessus de la fente ; origine = sol, au milieu. Accroches : ground, top, slot, left, right, center.
- ✅ `sac_argent` · P2 · lot 3 — Sac d'argent (capital, richesse, revenu) noué en haut, médaillon doré ; origine = sol, au milieu. Accroches : ground, top, center, left, right.
- ✅ `porte_monnaie` · P2 · lot 3 — Portefeuille (porte-monnaie) en cuir avec rabat et bouton, un billet qui dépasse ; origine = centre. Accroches : center, top, bottom, left, right.
- ✅ `chandelier` (sens) · P3 · lot 3 — Chandelier japonais (cours de bourse sur une période) : mèche haut-bas et corps vert en hausse ou rouge en baisse ; accroches high, low, open, close ; origine = milieu du corps. Accroches : center, high, low, open, close.
- ✅ `conteneur_maritime` · P2 · lot 3 — Conteneur maritime (commerce international, échanges) : caisson orange nervuré ; origine = sol, au milieu. Accroches : ground, top, left, right, center.

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `dossier` supprimé : même objet, même usage que `dossier` (pictos).
- `carte_bancaire` supprimé : même objet, même usage que `carte_bancaire` (pictos).
- `pare_feu` supprimé : même objet, même usage que `pare_feu` (informatique).
- `cle_usb` supprimé : même objet, même usage que `cle_usb` (informatique).
- `regle` renommé `regle_graduee` : objet ou usage différent de picto `regle` (pictos).
- `prisme` renommé `prisme_droit` : objet ou usage différent de `prisme` (physique, optique).
- `conteneur` renommé `conteneur_maritime` : objet ou usage différent de `conteneur` (informatique, Docker).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `disque_dur` → `disque` (informatique), `terminal` → `ecran_terminal` (informatique), `fenetre_navigateur` → `navigateur_web` (informatique), `regle_graduee` → `regle` (pictos), `fichier` → `document` (pictos), `caddie` → `chariot` (pictos), `balance_commerciale` → `balance_plateaux` (pictos).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `camembert` ← `graphique_secteurs`, `graphique_tendance` ← `graphique_courbe`.
- Alias : 7 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
