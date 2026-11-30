# Points flous du prompt relevés en écrivant les scénarios de recette (S07)

Notes brutes des rédacteurs : 1re écriture (prompt v1), reprise 1, réécriture des échecs (v2), leçons faibles (v3), puis (v4). Corrections du prompt : `docs/DECISIONS.md` (bloc D) ; défauts du validateur et du lecteur : `docs/sessions/S07b.md`, `S07c.md`.

## 03-poutre (OK 1er essai)
- Origine des symboles appui_simple/appui_rouleaux/charge_ponctuelle non donnée (seulement accroches).
- Arc anti-horaire : start > end ? non documenté.
- Éléments d'une solution montrée : occupent-ils la place de la zone ? Comment un check est relié au bon nombre quand un texte en contient plusieurs.
- color permis sur use ?
- Indices (R_A) : LaTeX ou non ?
## 05-chute (OK 2e essai ; erreur : choices hors de question)
- Exemple section 5 sans `choices` dans `question` : rendre explicite.
- Placement {"center":[x,y]} non documenté.
- Hauteurs de ligne text/math, espacement, place des graduations/labels d'axes non données → risque zone_overflow.
- check attendu pour une donnée recopiée (9,8) ? pour les nombres des hints ?
- Liste complète des unités (m/s² ?).
## 11-metaphore (OK 1er essai)
- at {"center":[x,y]} absent de l'index des formes de place.
- Largeur réelle d'un texte / taille d'un bloc flow ou table inconnues → brace sous un mot, étiquettes autour d'un moteur placées à l'aveugle.
- Indexation a<k> (flow) et r<i> (table) : 0 ou 1 ?
- Pas de moyen documenté d'annoter un mot dans une phrase (attendu « exemples annotés »).
## 09-gradient (OK 1er essai)
- Contradiction : « LaTeX pour lettres grecques » vs « jamais $…$ autour d'une lettre seule ».
- at center non documenté (encore).
- Textes dans un repère : chevauchement avec axes (boîte ou traits) ? place des xlabel/ylabel.
- {{expr}} : expression quelconque (floor(k)) ou seulement un nom ?
- Vérif des liaisons : bornes produit de plusieurs variables ou une par une ?
- check : quel nombre lu dans un texte qui en contient plusieurs ; virgule décimale française comprise ?
- Oscillation via formule continue juste aux k entiers (à juger visuellement).
## 02-cone (OK 1er essai)
- Biais connu : l'énoncé 2 est l'exemple complet du prompt → ne teste pas la créativité.
- Réponse expr : peut-on utiliser le nom d'une def animée (h) comme variable symbolique ? comparaison ?
- at center non documenté (encore).
- Texte dans un repère axes : chevauchement à déclarer ?
- Solution montrée dans la même zone que l'étape suivante : empilement ?
- Encombrement de lib:robinet, place des ylabel non donnés.
- clock rate : unités par seconde ?
## 07-methane (OK 2e essai ; erreur : id obligatoire dans header.symbols et group, non dit)
- Indices chimiques : LaTeX \mathrm{CH_4} ? (prompt réserve LaTeX aux exposants…)
- Étiquette dans/sur un dessin : at center contredit « jamais de coordonnées pour un texte ».
- table sans checks : vérifier les comptages des cellules ?
- total false par défaut ? hauteur d'une ligne de table en taille m (~56 px supposé).
- Chevauchements internes à un symbole/group exemptés ?
- Encadré QCM 3 choix ≈ 320 px : difficile à placer → donner sa hauteur.
## 04-pont (OK 1er essai)
- Origine et taille réelle des symboles (appuis, camion) absentes de l'index.
- at zone réutilise-t-il la place des éléments effacés ? encadré « À toi » vs zone d'une solution.
- solution avec animate : état de la variable à l'étape suivante incertain (dépend si montrée).
- Avertir : une étiquette {{…}} visible peut donner la réponse d'une question.
- Cote/flèche de longueur nulle aux bornes acceptée ?
## 06-condensateur (OK 1er essai)
- Pas de lib: électricité (résistance, condensateur, pile, interrupteur) → main libre. (Prévu : 1er lot de pictos électricité.)
- guide n'accepte pas `on` (unités du repère) → conversion à la main.
- Unités acceptées dans answer : V, Ω, F, ms, mA ?
- LaTeX : indices u_C, lettre grecque seule ; xlabel/ylabel, hints, lignes de note ?
- clock qui tourne au changement de tableau : effet ?
- Doublon : solutions montrées + redessin obligatoire à l'étape suivante → la zone calc se remplit.
## 10-retropropagation (OK 1er essai)
- Emprise des moteurs tree network / flow (largeur, hauteur, layer_labels, sens de gap) non donnée → pas de flèches libres entre couches.
- Parties désignables des neurones de network (au-delà de l<k>) ?
- defs dépendant des seules consts : permis ? (validateur OK)
- Position de l'encadré « À toi » dans sa zone ; règle « quelques lettres sur une rangée » floue.
- LaTeX accepté dans les boîtes flow et dans choices ?
## 14-taxe (OK 2e essai ; erreur : >20 overlaps par étape, limite non écrite) — calculs vérifiés à la main : justes
- Limite de 20 overlaps/étape non documentée ; prévoir une déclaration groupée (graphes d'éco).
- curve.fn avec variable animée : permis ? (validateur OK)
- at center non documenté (encore).
- Polygone d'aire nulle à tau=0 : règle de contact ?
- Rangement de calc quand une solution n'est pas montrée.
- Un check par nombre quand un texte en a plusieurs ?
## 15-premiere-guerre (OK 4e essai)
- lane exige registers : non dit ; emplacement des étiquettes (dessus/dessous de l'axe).
- w de timeline ne compte pas la colonne des étiquettes de registre (débordement) → bug ou doc ?
- Hauteurs des moteurs (timeline, flow, registres) et de lib:personnage non données.
- use compte-t-il comme « dernier élément de la zone » pour {"zone":…} ?
- reveal limité à la même étape → redessiner tout un moteur ; prévoir de compléter un moteur d'une étape antérieure.
- at center non documenté (encore). Pas de paramètre de sens (flip) pour un personnage.
- À vérifier : collision Agadir/Sarajevo (~71 px), libellés de flèches dans 100 px.
## 16-glycemie (OK 2e essai ; erreur : id obligatoire dans header.symbols items — 2e fois)
- a<k> de flow : 0 ou 1 ? (2e fois) → pas de reveal sur les flèches.
- flow : gap entre rangées ? hauteur des boîtes ? étiquettes de flèche dans un petit écart ?
- xlabel/ylabel et graduations : emprise (encore).
- animate dans solution : effet sur la suite (2e fois). Deux animate dans un même temps ?
- « À toi » et solution dans la même zone (encore).
- Unité g acceptée ? Couleurs par rôle pour deux grandeurs opposées non physiques.
- À vérifier : emprise du flow, bonhomme scale 1.2 à côté du soleil (b3).
## 12-corbeau (OK au 8e lancement, > 5 essais du brief)
- a<k> de flow commence à 0 (confirmé par le validateur) → l'écrire.
- id obligatoire dans header.symbols (3e fois) → l'écrire + l'exemple.
- BUG validateur : gap de flow < 30 fait disparaître le moteur, erreur trompeuse « no engine 'etapes' drawn before » à l'étape suivante → message clair sur gap.
- Une boîte oval agrandit toutes les rangées (×1,45), étiquettes de flèche ajoutent de la hauteur → donner une règle de hauteur (≈ N px par boîte).
- Lettres : pas de couleur pour les procédés (pris #B05B00, mise en garde) ; pas de symboles d'animaux dans lib:.
## 13-offre-demande (OK 3e essai ; erreur : guide max 4 links, non écrit)
- Calculs vérifiés : 10-P = P-2 → P=6, Q=4 ; 12-P=P-2 → P=7, Q=5. Justes.
- at center vs « jamais de coordonnées pour un texte » (contradiction, encore).
- Limite 4 links par guide non écrite.
- Hauteur de lib:personnage à scale 1 (encore).
- axes : graduations/labels dans les chevauchements ? courbe dans son repère à déclarer ? guide avec links doit-il aussi déclarer ?
- solution : éléments restent-ils, effaçables ?
- Deux animate dans un même temps : enchaînés ou simultanés ? (2e fois)
- Unité €/kg ? Disposition des choix courts (hauteur de l'encadré).
## 08-titrage (OK 2e essai ; erreur : id obligatoire dans symbols — 4e fois)
- fn avec defs dépendant d'une variable ? paramétrage px/py avec var non expliqué.
- if() évalue-t-il les deux branches ?
- Notation 1e-14 dans une expression non décrite.
- Unité mL ? guide sans `on` (2e fois). Limite 200 caractères de fn gênante pour le pH exact.

# Reprise 1
## 09 : valide en 1 reprise (ax3 descendu de 14 px)
- Les étiquettes d'un axes (ylabel, haut de l'axe y) dépassent au-dessus de la boîte y → dire « y ≥ 230 sous le coin des miniatures » ou donner la hauteur de ces étiquettes.
## 10 : valide en 1 reprise (^\top → ^{T}, \odot → \circ)
- Donner la liste des commandes LaTeX acceptées, ou au moins : transposée ^{T}, produit terme à terme \circ (ou ajouter \top et \odot à la liste blanche).
## 13 : valide en 1 reprise (cap3 below → above)
- Donner la marge sous un axes (nom de l'axe x + graduations, ~60-80 px ?) ou « bas du repère au-dessus de y ≈ 700 pour une légende dessous ».
## 03 : valide en 1 reprise (erase f_forces en s7)
- Règle simple : « une zone calc de h px tient ≈ N lignes m, solutions comprises ; efface les anciennes lignes avant d'en ajouter » ; dire comment se rangent les éléments d'une solution non montrée et ce qui se passe au débordement.
## 11 : valide en 1 reprise (gap des flow 70 → 40, s2 et s3 ; s3 touché pour l'alignement, hors consigne stricte)
- Largeur d'un flow horizontal : la boîte réelle dépasse n×box_w+(n−1)×gap → donner la formule (marges, élargissement au texte) ou l'empreinte calculée dans le rapport du validateur.
## 08 : valide en 2 reprises (eq_note/eq_def/eq_rel/ve_sol enchaînés par near au lieu de zone eq)
- Cause probable côté code : la correction auto a déplacé eq_reac (241 px trop large) de la zone eq vers scene, puis les textes de la zone eq le chevauchent. À vérifier : une correction « autre zone » ne devrait pas laisser un chevauchement avec la zone d'origine.
- Prompt : donner la largeur max d'une formule math dans une zone (ou conseiller de couper une équation chimique longue).
## 16 : valide en 2 reprises (couleur band_ax, ax plus court + zone q, boîte norm du flow déplacée col 4 → 3 ; s4 touchée par conséquence)
- À contrôler sur capture : la boucle de régulation garde-t-elle un sens lisible après le déplacement de `norm` ?
- Formule d'encombrement d'un flow (largeur des boîtes ≈ 12,5 px/caractère en s, oval plus large, pas entre colonnes > box_w + gap).
- Encombrement sous un axes (graduations, xlabel) (3e fois).
- Contraste : la `color` d'une forme pleine est contrôlée comme un trait (3:1), même pour un aplat → le dire (ou proposer `fill` seul clair + `color` foncé).
## 04 : ÉCHEC après 2 reprises (1 err : ask:s6 QCM trop haut pour q 436×344 → auto-fix vers calc puis déborde)
- L'encadré QCM dans une zone étroite dépasse 344 px (chips une par rangée ?) → donner la formule de hauteur de l'encadré (label + question + rangées de choix) ou une table (largeur de zone → hauteur).
- La suggestion « use zone left » ne regarde pas ce qui occupe déjà la zone (code).
- Encombrement de xlabel sous axes (encore).
## 05 : ÉCHEC après 2 reprises (1 err : sol_v chevauche ax_z)
- Le prompt ne dit pas que les éléments d'une solution gardent leur place dans l'empilement de la zone pour la suite (c'est écrit dans timeline.py : « the space they take is kept even when the solution is not shown »).
- Encombrement d'un axes hors boîte (encore).
## 12 : ÉCHEC après 2 reprises (1 err : ask:s4 chevauche a9 ; 8 erreurs sur 9 corrigées)
- Hauteur réelle d'une ligne de texte en zone (taille m + écart), hauteur d'un flow (boîtes, taille, gap, défaut).
- Un texte qui ne tient plus dans sa zone est rangé ailleurs par l'auto-fix → crée out_of_board/overlap en cascade.
- #FAFAF7 (fond) refusé même pour un détail posé sur un aplat foncé (contraste mesuré contre le tableau, pas contre l'aplat).
## 14 : ÉCHEC après 2 reprises (3 err sur 7 ; sol2 dans calc, lbl_ps2 entre deux droites trop proches)
- La boîte d'un axes inclut xlabel/ylabel (marges haut/bas).
- Hauteur réelle d'une étiquette s.
- Rangement des éléments de solution dans une zone (semble ne pas avancer → sol1/sol2) — à vérifier côté code.
- L'encadré « À toi » reste affiché pendant la solution → la solution doit éviter sa zone.
- Une courbe animée balaie toute la bande entre départ et arrivée : aucune étiquette dans cette bande.
## 15 : valide en 2 reprises (effacements avant question, cartes box_w/gap réduits, dates en s, fin remonté)
- BUG (2e fois) : gap < 30 → « no engine 'fin' drawn before », erreur trompeuse.
- Taille réelle d'un flow right (dépasse box_w+gap) et d'une timeline (selon les voies).
- Position de l'encadré « À toi » dans sa zone ; peut-il en sortir ?
- Le validateur pourrait donner la boîte englobante des moteurs dans ses messages.

# Prompt v2, régénération des échecs
## 05 v2 : valide (1er jet valide avec 1 fix, puis 0 fix à la 2e validation)
- Hauteur des lignes : la marge de 8 px du texte manquait dans la v2 → corrigé (s 46, m 59, l 78).
- curve.fn peut-il utiliser les consts ? tol dans checks ? effacer libère-t-il la place dans une zone ? sens de rotate pour lib:fleche_force.
## 04 v2 : valide (1er jet valide avec 1 fix ; 3 validations) — calculs vérifiés à la main : R2 = 25, M = 375, Mmax = 500 justes
- Repères de hauteur de l'encadré valables pour une question d'une ligne → précisé.
- check couvre-t-il tous les nombres d'un texte ? color sur un use ? animate dans une solution ? emprise d'une dimension.
- Garder une scène d'un tableau à l'autre : il faut tout redessiner (pas de copie).
## 14 v2 : valide (3 validations ; 6 overlaps non déclarés, puis > 20 overlaps) — calculs vérifiés : Q*=40 P*=60, SC=SP=800 ; taxe 20 → Q=30, SC=SP=450, recette 600, perte sèche 100, total 1500. Justes.
- Limite de 20 overlaps absente du §8 → ajoutée, avec le conseil d'étiquette déportée.
- Effacer libère-t-il la place ? (oui : rangement sous le dernier élément visible) → écrit.
- val.py n'affichait pas la nature des corrections automatiques → ajouté.
## 12 v2 : valide (2 validations ; encadré de s6 trop haut pour q3 → zones échangées)
- Où se déplie une note, s'empilent-elles ? flip autour de l'origine ? pas d'animaux dans lib: ; vers longs en s.

# Prompt v3, régénération des leçons faibles
## 11 v3 : valide (2 validations ; encadré QCM 255 px en zone large, le prompt disait 192 → corrigé « 192 à 255, prévois la valeur haute »)
- lib:soleil : couleur par défaut #C98A00 sous 3:1 → ajouté à S07b (bibliothèque).
- flow : dir right par défaut ? ids de boîtes uniques dans la leçon ? near left/right d'un moteur centré sur quoi ? largeur minimale de case pour aligner deux flow.
## 03 v3 : invalide après 3 validations → BUG validateur : near vers l'accroche d'un use à x lié (expression) refusé (Anchor.box floats), erreurs d'union illisibles. Contourné par Claude : near "charge" (le use entier). Ajouté à S07b.
## 10 v3 : valide (3 validations ; id f_L majuscule refusé ; contacts arêtes/cercles ; QCM plus haut que prévu)
- Donner l'emprise de tree network (x+30+k·max(gap,140), 44 px par neurone).
- QCM : donner la largeur d'une pastille.
## 16 v3 : valide dès le 1er jet (0 fix).
## 09 v3 : valide (2 validations ; contacts courbe/repère non déclarés → dire qu'une curve touche son axes : à déclarer)
## 15 v3 : ÉCHEC (box_w 640 > 600 masqué par « no engine drawn before » pendant 2 validations ; puis 23 chevauchements autour de la frise) → version v2 gardée (valide, notée 3,5).
- Frise mesurée : ≈ 190 px avec une rangée, + 85 par rangée, 450–600 avec 2 registres → ajouté au prompt.
- Bornes des champs des moteurs (box_w ≤ 600, w…) absentes de l'index → S07b (index avec bornes).
## 06 v3 : valide (2 validations) ; 13 v3 : valide (2 validations) — calculs vérifiés : P=20 Q=40 ; P'=24 Q'=48.
## 12 v3 : valide (3 validations ; zone vers +10 px, a9 hors tableau puis sur l'encadré)
- Largeur réelle des textes s plus grande que 0,52 × taille selon le rédacteur (à vérifier : police la plus large) ; coupure d'un near à 480 px → ajoutée au prompt.
- Pas d'animaux ni d'arbre dans lib: (bibliothèque, bloc H).

# Prompt v4, réécriture des leçons sous 4 (r4)
## 11 v4 : valide (2 validations ; hauteur d'un table sous-estimée de moitié)
- lib:soleil a l'alias « étoile » dans l'index alors que le prompt dit « pas lib:soleil » → retirer l'alias (bibliothèque) ou créer lib:etoile.
- Pas d'accroche sur les mots d'un texte (souligner, relier une annotation à un mot) → fonctionnalité à prévoir (« mot accrochable » ou action souligner).
- Hauteur d'un table à documenter (ligne ≈ ?).
## 16 v4 : BUG validateur (plantage KeyError zone_of sur un texte `center` à déplacer, régression de S07b) → corrigé par Claude (branche fix-validateur-center + test) ; reprise lancée avec la vraie liste d'erreurs.
- BUG moteur flow : en grille 2×2 (row/col, dir right), les étiquettes des flèches verticales touchent les boîtes du même flow (cell_h ne compte pas les étiquettes en dir right).
## 04 v4 : valide (2 validations) — R1 = 100 − 5a, Mmax = PL/4 = 500 : justes.
- color sur un use : permis ? ; bornes d'une variable qui déplace un symbole = demi-longueur du symbole (conseil).
## 13 v4 : valide (2 validations) — p=5 Q=50 ; p'=6 Q'=65 : justes. lib:soleil corrigé à chaque usage (S07b n'a pas changé sa couleur ? à vérifier).
## 15 v4 : valide (2 validations) — flow avec seulement col empile en colonne (il faut row: 0) ; timeline sans jours/mois ; center plus large que 0,52 × taille.
## 10 v4 : valide dès le 1er jet — réseau dessiné à la main faute de parties nommées des neurones du moteur network ; pas de couleur « gradient ».
## 16 v4 : valide après 1 reprise (gap des flow agrandis, étiquettes raccourcies, zone de texte au-dessus des flow)
- À mettre dans le prompt (après S07c, limite 10 500) : « gap ≥ largeur de la plus longue étiquette de flèche + 30 » ; rangée de boîtes s sur 2 lignes avec oval ≈ 150 px ; flow avec seulement col → il faut aussi row.
## 09 v4 : valide (2 validations, 1 fix) — w1 = 0,6 (w0 = 0, η = 0,1) ; η = 1 → 0 ↔ 6 oscille ; η = 1,1 diverge : justes.
