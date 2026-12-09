# Revue visuelle de la bibliothèque de symboles Griboard

Revue du 09/12/2026 sur `origin/main` (commit `3dde5f4`, fusion L2). **938 symboles** dans 13 fichiers `api/app/scenario/symbols/*.json`, rendus par la page `/dev/symboles` (thème clair, fond du tableau, trait fait main à 1, points d'accroche masqués, cadrage serré sur le dessin). Aucun code ni symbole n'a été modifié ; aucun appel à une API payante (API lancée avec les fournisseurs simulés).

## Résumé

- **859 symboles OK** (91 %), **43 à retoucher**, **6 à refaire**, **30 doublons visuels** à trancher (dessin correct mais déjà présent sous un autre nom).
- Les erreurs de fond sont rares : une erreur scientifique (`lignes_champ_aimant`), une erreur historique (`bonnet_phrygien`, cocarde inversée) et une ambiguïté de norme (`liaison_lineaire_rectiligne` vue de face = `liaison_ponctuelle`).
- Le défaut le plus fréquent vient du rendu fait main sur les petits détails : flèches de lumière emmêlées (5 composants optoélectroniques), glyphes « & » et « ≥1 » illisibles (4 portes logiques), signe « − » cassé en chevron, pointes de flèche d'arc déformées.
- Schémas contrôlés à l'œil et jugés justes : failles normale et inverse, subduction, pont de Graetz, pile (borne +), réfrigérant (eau par le bas), circulation double, pompe Na/K, sarcomère, offre et demande (déplacements), seuil de rentabilité, matrice BCG, payoff d'options, drapeaux (France, Italie, Belgique, Irlande, Allemagne, UE).

| Fichier | Symboles | OK | À retoucher | À refaire | Doublons |
|---|---:|---:|---:|---:|---:|
| `pictos.json` | 226 | 213 | 12 | 1 | 0 |
| `general.json` | 10 | 10 | 0 | 0 | 0 |
| `genie-civil.json` | 23 | 22 | 1 | 0 | 0 |
| `physique.json` | 51 | 46 | 3 | 2 | 0 |
| `chimie.json` | 59 | 54 | 5 | 0 | 0 |
| `svt.json` | 50 | 49 | 1 | 0 | 0 |
| `mecanique-si.json` | 54 | 50 | 1 | 2 | 1 |
| `electricite.json` | 81 | 68 | 12 | 0 | 1 |
| `informatique.json` | 91 | 83 | 1 | 0 | 7 |
| `maths-info-eco.json` | 55 | 48 | 0 | 0 | 7 |
| `commerce.json` | 85 | 78 | 2 | 0 | 5 |
| `humanites.json` | 84 | 76 | 4 | 1 | 3 |
| `medecine.json` | 69 | 62 | 1 | 0 | 6 |
| **Total** | **938** | **859** | **43** | **6** | **30** |

Gravité : **1** = faux ou méconnaissable, **2** = gêne la lecture, **3** = finition. Un symbole dont seule une variante de paramètre pose problème est compté une fois.

### Limites de la revue

- Chaque symbole est vu avec ses paramètres par défaut, plus les 206 variantes de paramètres à choix (une valeur changée à la fois, planches `variantes-*.png`). Les paramètres numériques (tailles, niveaux, nombres) ne sont vus qu'à leur valeur par défaut.
- Thème clair seulement ; le thème sombre et l'animation de tracé ne sont pas revus.
- Les très petits symboles (`noeud_elec`, `fleche_courant`, `angle_droit`, notes de musique) sont agrandis par le cadrage : leur trait paraît plus épais qu'en situation.
- La justesse scientifique est jugée à l'œil sur le dessin par défaut, pas contre le texte des normes (CEI 60617, ISO 3952, ISO 1219) : les liaisons mécaniques et les symboles électriques US mériteraient une relecture par un enseignant de la matière.

## Constats transverses

1. **Petits traits et effet fait main** : un segment court et épais est cassé en son milieu (« − » de `electron`, `sommateur`, `charge_electrique`), les petites flèches rapprochées fusionnent (`led`, `photodiode`, `photoresistance`, `phototransistor`, `optocoupleur`), les barres droites ondulent (`code_barres`). Un correctif dans le moteur de rendu (pas d'irrégularité sous une longueur seuil, ou un champ `rough: 0` par item) réglerait une quinzaine de symboles d'un coup.
2. **Points d'angle « en boules »** : les polygones épais affichent une boule à chaque sommet (`fleche_courant`, `bemol`, `silence`, `figure_ponctuel`, `allonge_coudee`). Acceptable sur les grands dessins, disgracieux sur les petits.
3. **Deux familles de style** : les pictos, la physique, la chimie et l'électricité sont en polygones au trait épais ; la médecine et une partie de la SVT utilisent des `path` aux courbes lisses et au trait fin, le commerce des schémas de 500 px au trait très fin. Chaque famille est cohérente en elle-même, mais un cœur `medecine` à côté d'un picto `coeur_picto` n'a pas la même main. À décider : accepter (schéma ≠ picto) ou épaissir le trait des `path`.
4. **Doublons visuels** : L2 a rendu les noms uniques, mais 30 dessins existent encore sous deux ou trois noms (3 chariots de courses, 3 balances, 2 poignées de main, 4 cercles vides, cellules sanguines svt / médecine). Ils coûtent des jetons de prompt et font hésiter le modèle.
5. **Alias partagés** (hors périmètre visuel, relevé au passage) : 456 alias français pointent vers au moins deux symboles (« ampoule » → 5 symboles, « balance » → 3, « ballon » → 4, « pile » → 3). À vérifier côté résolution `lib:<mot>`.

## Les 10 problèmes les plus graves

1. `lignes_champ_aimant` (physique, à refaire) : Erreur scientifique : les lignes de champ sont 3 ellipses concentriques qui entourent tout l'aimant sans passer par les pôles ; à gauche du pôle nord le champ serait vertical.
2. `bonnet_phrygien` (humanites, à retoucher) : Erreur historique : cocarde bleue à l'extérieur et rouge au centre (ordre de la cocarde britannique) ; la cocarde tricolore française est bleue au centre, blanche, rouge à l'extérieur.
3. `oeil` (physique, à refaire) : Méconnaissable : contour en amande épais fermé par une tache noire, se lit comme un poisson ou une pince.
4. `distributeur` (mecanique-si, à refaire) : Illisible : cases, flèches, bobine et ressort se chevauchent en un gribouillis (variantes 4_2 et 3_2).
5. `pitot` (mecanique-si, à refaire) : Méconnaissable : un simple trait en L, sans double paroi, sans prise statique ni conduite.
6. `muscle` (pictos, à refaire) : Méconnaissable : le « bras plié » se lit comme une botte ou un pouce (pas d'avant-bras ni de poing distincts, biceps réduit à un petit arc).
7. `silence` (humanites, à refaire) : Valeur par défaut (soupir) illisible : zigzag épais à coins bouletés, méconnaissable ; le demi-soupir et le quart de soupir sont corrects. (Pause et demi-pause sont deux rectangles identiques, ce qui est normal : seule leur position sur la portée les distingue.)
8. `liaison_lineaire_rectiligne` (mecanique-si, à retoucher) : En vue de face, le symbole (cercle posé sur un plan) est identique à `liaison_ponctuelle` : ambiguïté entre deux liaisons différentes.
9. `led` (et `photodiode`, `photoresistance`, `phototransistor`, `optocoupleur`) (electricite, à retoucher) : Les deux flèches de lumière se superposent en un gribouillis.
10. `porte_et` (et `porte_non_et`, `porte_ou`, `porte_non_ou`) (electricite, à retoucher) : Le « & » normalisé est illisible (boucles tracées en segments emmêlés).

## Détail par fichier

### `pictos.json` (226 symboles : 213 OK, 12 à retoucher, 1 à refaire, 0 doublons)

Planches : `pictos-01.png`, `pictos-02.png`, `pictos-03.png`, `pictos-04.png`, `pictos-05.png`, `pictos-06.png`, `pictos-07.png`, `variantes-pictos-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 1 | `muscle` | à refaire | Méconnaissable : le « bras plié » se lit comme une botte ou un pouce (pas d'avant-bras ni de poing distincts, biceps réduit à un petit arc). | Redessiner un bras fléchi en L : épaule, biceps bombé bien marqué, avant-bras relevé, poing fermé. |
| 2 | `fourmi` | à retoucher | Seulement 3 pattes visibles et un thorax minuscule : se lit comme un insecte quelconque. | 6 pattes (3 par côté) partant du thorax, 3 segments nets (tête, thorax, abdomen), 2 antennes. |
| 2 | `piece` | à retoucher | La pièce porte deux traits « = » au centre : aucun sens monétaire, ressemble à un bouton ou à un visage. | Remplacer par un « € » ou un « 1 » (comme `piece_pile_face` côté pile), ou une simple couronne intérieure. |
| 2 | `lait` | à retoucher | Le doc annonce une « brique de lait » mais le dessin est une bouteille à bandes bleues, proche d'une bouteille d'eau. | Dessiner une vraie brique (pavé à toit en pignon) ou une bouteille blanche avec une goutte / un verre de lait ; aligner le doc. |
| 2 | `natation` | à retoucher | Nageur peu lisible à petite taille : une boule blanche et un arc noir posés sur l'eau. | Ajouter un bras en crawl bien détaché, un bonnet coloré et le corps allongé sous la ligne d'eau. |
| 2 | `ballon` | à retoucher | Pentagones noirs écrasés contre le bord et traits qui débordent : ballon de foot brouillon. | Un pentagone central net + 5 demi-pentagones réguliers, coutures fines, rien hors du cercle. |
| 3 | `loup` | à retoucher | Copie grise du `renard` (même silhouette, même pose) : les deux ne se distinguent que par la couleur. | Loup plus massif, tête levée (hurlement) ou queue basse, museau plus long ; garder le renard tel quel. |
| 3 | `baleine` | à retoucher | Silhouette de poisson (queue verticale en triangle) avec un jet : confondable avec `poisson`. | Queue horizontale à deux lobes, ventre clair strié, corps plus long ; garder le jet. |
| 3 | `train` | à retoucher | Une seule voiture à fenêtres : se lit comme un tramway ou un bus sur rail. | Ajouter une motrice profilée + un wagon attelé, ou un pantographe / des bogies visibles. |
| 3 | `sous_marin` | à retoucher | Queue en nageoire de poisson à l'arrière : l'engin ressemble à un poisson jaune. | Remplacer par une hélice et des gouvernes ; garder kiosque et périscope. |
| 3 | `sandwich` | à retoucher | Le nom dit « sandwich » mais le dessin est un hamburger. | Soit renommer / ajouter un picto `hamburger`, soit dessiner un sandwich (baguette ou triangle de pain de mie). |
| 3 | `emotion` (emotion=peur, emotion=degout) | à retoucher | Variantes `peur` et `degout` : bouche en zigzag barrée de croix, illisible à petite taille. | Peur : bouche ouverte ovale ou dents serrées simples ; dégoût : bouche ondulée + langue. |
| 3 | `palmier` | à retoucher | Palmes filiformes : la couronne disparaît à petite taille. | 4 à 6 palmes pleines en polygones verts retombants. |

### `general.json` (10 symboles : 10 OK, 0 à retoucher, 0 à refaire, 0 doublons)

Planches : `general-01.png`

Aucun défaut relevé.

### `genie-civil.json` (23 symboles : 22 OK, 1 à retoucher, 0 à refaire, 0 doublons)

Planches : `genie-civil-mecanique-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `moment` | à retoucher | Pointe de flèche déformée : un seul long trait oblique au bout de l'arc, pas de pointe en V. | Pointe en V symétrique, tangente à l'arc (même correctif que `boucle_automate`). |

### `physique.json` (51 symboles : 46 OK, 3 à retoucher, 2 à refaire, 0 doublons)

Planches : `physique-01.png`, `physique-02.png`, `variantes-physique-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 1 | `lignes_champ_aimant` | à refaire | Erreur scientifique : les lignes de champ sont 3 ellipses concentriques qui entourent tout l'aimant sans passer par les pôles ; à gauche du pôle nord le champ serait vertical. | Tracer des boucles qui sortent de la face nord et rentrent par la face sud (2 à 3 lobes au-dessus, autant en dessous, 1 ligne dans l'axe), flèches du N vers le S à l'extérieur. |
| 1 | `oeil` | à refaire | Méconnaissable : contour en amande épais fermé par une tache noire, se lit comme un poisson ou une pince. | Œil de profil : globe rond, cornée bombée à droite, iris et pupille en coupe, paupières ; ou l'œil réduit des schémas d'optique (cercle + cristallin + rétine). |
| 2 | `spectre_absorption` | à retoucher | Les 4 raies noires ont la même épaisseur que les séparations entre couleurs : on ne distingue pas raies et bords de cases. | Dégradé sans contour entre les couleurs (comme `spectre_continu` sans traits) et raies noires fines et franches. |
| 2 | `electron` | à retoucher | Le signe « − » est rendu en chevron (trait court cassé au milieu par l'effet fait main). | Trait droit : baisser l'irrégularité sur ce segment ou le dessiner en rectangle plein ; idem `charge_electrique` (signe=moins). |
| 3 | `desintegration` | à retoucher | Variante alpha : pointe de flèche à plusieurs traits superposés. | Flèche simple à pointe en V nette, comme en variante gamma. |

### `chimie.json` (59 symboles : 54 OK, 5 à retoucher, 0 à refaire, 0 doublons)

Planches : `chimie-01.png`, `chimie-02.png`, `variantes-chimie-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `sgh05_corrosif` | à retoucher | Pictogramme illisible : éprouvettes, gouttes, main et plaque rongées se fondent en taches noires. | Agrandir et simplifier : deux éprouvettes inclinées, 2 gouttes, une main et une barre nettement séparées, avec l'encoche de corrosion. |
| 3 | `erlenmeyer` | à retoucher | Le liquide dépasse la paroi droite et la ligne de niveau déborde à gauche. | Calculer le polygone du liquide sur les parois (même pente) et le rentrer de l'épaisseur du trait. |
| 3 | `allonge_coudee` | à retoucher | Trait nettement plus épais que le reste de la verrerie : incohérence de style. | Même épaisseur de trait que `tete_distillation` / `refrigerant`. |
| 3 | `dean_stark` | à retoucher | Peu lisible : le bras latéral et le tube gradué se confondent. | Écarter le bras de retour, ajouter le rodage supérieur et marquer les deux phases dans le tube. |
| 3 | `fiole_jaugee` | à retoucher | Silhouette trapue à épaules anguleuses : se lit comme un flacon, pas comme une fiole jaugée. | Panse en poire arrondie, col long et fin, un seul trait de jauge. |

### `svt.json` (50 symboles : 49 OK, 1 à retoucher, 0 à refaire, 0 doublons)

Planches : `svt-01.png`, `svt-02.png`, `variantes-svt-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 3 | `spermatozoide` | à retoucher | Flagelle en dents de scie (polygone anguleux), idem flagelle de `bacterie`. | Flagelle en sinusoïde à plus de points (ou irrégularité réduite) pour une ondulation douce. |

### `mecanique-si.json` (54 symboles : 50 OK, 1 à retoucher, 2 à refaire, 1 doublons)

Planches : `mecanique-si-01.png`, `mecanique-si-02.png`, `variantes-mecanique-si-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 1 | `pitot` | à refaire | Méconnaissable : un simple trait en L, sans double paroi, sans prise statique ni conduite. | Tube à double trait avec embout ouvert face à l'écoulement, coude, prise de pression statique, et une flèche d'écoulement. |
| 1 | `distributeur` (type=3_2) | à refaire | Illisible : cases, flèches, bobine et ressort se chevauchent en un gribouillis (variantes 4_2 et 3_2). | Deux cases carrées bien séparées, flèches droites et croisées fines à l'intérieur, T d'obturation, ressort et commande hors des cases ; élargir le gabarit. |
| 2 | `liaison_lineaire_rectiligne` (vue=face) | à retoucher | En vue de face, le symbole (cercle posé sur un plan) est identique à `liaison_ponctuelle` : ambiguïté entre deux liaisons différentes. | Différencier la vue en bout (par ex. trait de contact marqué sous le cylindre, ou triangle normalisé) et le préciser dans le doc. |
| 3 | `thermometre` | doublon visuel | Même dessin que `thermometre_labo` (chimie) et très proche de `thermometre_medical` (pictos). | Garder un seul thermomètre de sciences (alias pour l'autre nom). |

### `electricite.json` (81 symboles : 68 OK, 12 à retoucher, 0 à refaire, 1 doublons)

Planches : `electricite-01.png`, `electricite-02.png`, `electricite-03.png`, `variantes-electricite-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `porte_et` | à retoucher | Le « & » normalisé est illisible (boucles tracées en segments emmêlés). | Glyphe « & » plus grand, tracé simplifié ou vrai texte ; idem `porte_non_et`. |
| 2 | `porte_non_et` | à retoucher | Même « & » illisible que `porte_et`. | Même correctif. |
| 2 | `led` | à retoucher | Les deux flèches de lumière se superposent en un gribouillis. | Deux flèches parallèles, écartées de 8 px au moins, pointes en V nettes, sortant du composant. |
| 2 | `photodiode` | à retoucher | Flèches de lumière entrantes emmêlées. | Même correctif que `led`, flèches vers le composant. |
| 2 | `photoresistance` (style=us) | à retoucher | Flèches de lumière emmêlées (styles EU et US). | Même correctif. |
| 2 | `phototransistor` (boitier=non) | à retoucher | Flèches de lumière emmêlées, collées au boîtier. | Même correctif. |
| 2 | `optocoupleur` | à retoucher | Flèches internes emmêlées entre la LED et le transistor ; ensemble chargé. | Deux flèches courtes parallèles, élargir un peu le boîtier. |
| 3 | `porte_ou` | à retoucher | « ≥1 » déformé (le ≥ ressemble à un z). | Glyphe plus grand et tracé net ; idem `porte_non_ou`. |
| 3 | `porte_non_ou` | à retoucher | Même « ≥1 » déformé. | Même correctif. |
| 3 | `sommateur` (entree2=haut) | à retoucher | Le « − » est rendu en chevron (trait court cassé). | Trait droit (même correctif que `electron`). |
| 3 | `microphone_circuit` | à retoucher | Les deux fils arrivent du côté de la membrane et la traversent, alors que `microphone` (physique) met le fil à l'opposé du trait tangent : deux conventions. | Aligner sur le symbole normalisé : trait tangent d'un côté, bornes de l'autre. |
| 3 | `fleche_courant` | à retoucher | Triangle plein aux coins « en boules » : disgracieux dès qu'on l'agrandit. | Supprimer les points d'angle sur ce petit polygone plein. |
| 3 | `point_prelevement` | doublon visuel | Définition strictement identique à `noeud_elec` (même disque noir). | En faire un alias de `noeud_elec`. |

### `informatique.json` (91 symboles : 83 OK, 1 à retoucher, 0 à refaire, 7 doublons)

Planches : `informatique-01.png`, `informatique-02.png`, `informatique-03.png`, `variantes-informatique-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `boucle_automate` | à retoucher | Pointe de flèche déformée (même défaut que `moment`). | Pointe en V symétrique tangente à l'arc. |
| 3 | `noeud_arbre` | doublon visuel | Cercle vide identique à `connecteur_iso`, `commit_git`, `etat_automate` (et à `borne_elec`, `articulation`). | Un seul symbole « rond » avec alias, ou différencier (commit plein, connecteur avec lettre). |
| 3 | `connecteur_iso` | doublon visuel | Cercle vide identique à `noeud_arbre`. | Idem. |
| 3 | `commit_git` | doublon visuel | Cercle vide identique à `noeud_arbre`. | Idem (disque plein coloré, par exemple). |
| 3 | `etat_automate` | doublon visuel | Cercle vide identique à `noeud_arbre` (les variantes initial / final sont, elles, distinctes). | Idem. |
| 3 | `etat_initial` | doublon visuel | Disque noir identique à `noeud_elec` / `noeud`. | Acceptable (norme UML) ; à défaut, alias. |
| 3 | `smartphone` | doublon visuel | Même dessin que le picto `telephone`. | Alias vers `telephone`. |
| 3 | `satellite` | doublon visuel | Même dessin que `satellite_artificiel` (physique). | Alias vers `satellite_artificiel`. |

### `maths-info-eco.json` (55 symboles : 48 OK, 0 à retoucher, 0 à refaire, 7 doublons)

Planches : `maths-info-eco-01.png`, `maths-info-eco-02.png`, `variantes-maths-info-eco-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 3 | `disque_dur` | doublon visuel | Même dessin que `disque` (informatique). | Garder un seul nom, l'autre en alias. |
| 3 | `terminal` | doublon visuel | Même dessin que `ecran_terminal` (informatique). | Idem. |
| 3 | `fenetre_navigateur` | doublon visuel | Même dessin que `navigateur_web` (informatique). | Idem. |
| 3 | `regle_graduee` | doublon visuel | Même dessin que le picto `regle`. | Alias vers `regle`. |
| 3 | `fichier` | doublon visuel | Même dessin que le picto `document`. | Alias vers `document`. |
| 3 | `caddie` | doublon visuel | Troisième chariot de courses avec `chariot` (pictos) et `chariot_courses` (commerce). | Un seul chariot, deux alias. |
| 3 | `balance_commerciale` | doublon visuel | Troisième balance à plateaux avec `balance_plateaux` (pictos) et `balance_justice` (humanités). | Garder (plateaux bleu / orange utiles) mais partager la géométrie ; ou alias + couleur. |

### `commerce.json` (85 symboles : 78 OK, 2 à retoucher, 0 à refaire, 5 doublons)

Planches : `commerce-gestion-01.png`, `commerce-gestion-02.png`, `commerce-gestion-03.png`, `variantes-commerce-gestion-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `code_barres` | à retoucher | Barres ondulées par l'effet fait main : l'objet a l'air fondu. | Rectangles pleins droits (irrégularité réduite) et quelques chiffres en dessous. |
| 3 | `qr_code` | à retoucher | Les trois repères d'angle sont des cadres baveux, les modules se chevauchent. | Trois repères nets (carré plein dans un cadre) + une dizaine de modules alignés sur une grille. |
| 3 | `chariot_courses` | doublon visuel | Même objet que `chariot` (pictos) et `caddie`. | Alias. |
| 3 | `panier_achat` | doublon visuel | Même objet que le picto `panier`. | Alias. |
| 3 | `cible_marketing` | doublon visuel | Même dessin que le picto `cible`. | Alias. |
| 3 | `graphique_secteurs` | doublon visuel | Même objet que `camembert` (maths-info-eco). | Garder un seul nom. |
| 3 | `graphique_courbe` | doublon visuel | Même objet que `graphique_tendance` (maths-info-eco). | Garder un seul nom. |

### `humanites.json` (84 symboles : 76 OK, 4 à retoucher, 1 à refaire, 3 doublons)

Planches : `humanites-01.png`, `humanites-02.png`, `humanites-03.png`, `variantes-humanites-01.png`, `variantes-humanites-02.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 1 | `silence` | à refaire | Valeur par défaut (soupir) illisible : zigzag épais à coins bouletés, méconnaissable ; le demi-soupir et le quart de soupir sont corrects. (Pause et demi-pause sont deux rectangles identiques, ce qui est normal : seule leur position sur la portée les distingue.) | Soupir : tracé fin en Z terminé par un crochet, sans points d'angle ; pour pause / demi-pause, dessiner un court trait de ligne de portée pour qu'elles restent lisibles hors portée. |
| 1 | `bonnet_phrygien` | à retoucher | Erreur historique : cocarde bleue à l'extérieur et rouge au centre (ordre de la cocarde britannique) ; la cocarde tricolore française est bleue au centre, blanche, rouge à l'extérieur. | Inverser les deux couleurs : r=6 rouge, r=4 blanc, r=2 bleu. |
| 2 | `double_croche` (hampe=bas) | à retoucher | Les deux crochets se chevauchent en un nœud ; hampe en bas, ils remontent jusqu'à la tête. | Deux crochets parallèles courts et espacés ; hampe en bas, crochets en bas de la hampe, vers la droite, sans toucher la tête. |
| 2 | `poignee_main` | doublon visuel | Même dessin que `poignee_de_main` (commerce) et noms presque identiques : risque de confusion pour le modèle. | Garder un seul symbole ; couleur des manches en paramètre. |
| 3 | `croche` (hampe=bas) | à retoucher | Crochet anguleux ; hampe en bas, il forme une boucle fermée jusqu'à la tête. | Crochet court et courbe ; même correctif en hampe basse. |
| 3 | `bemol` | à retoucher | Panse en pentagone anguleux aux coins bouletés. | Panse arrondie en goutte, trait plus fin. |
| 3 | `balance_justice` | doublon visuel | Même dessin que `balance_plateaux` (pictos). | Alias, ou différencier (glaive). |
| 3 | `desert` | doublon visuel | Même objet que le picto `dunes`. | Alias. |

### `medecine.json` (69 symboles : 62 OK, 1 à retoucher, 0 à refaire, 6 doublons)

Planches : `medecine-01.png`, `medecine-02.png`, `variantes-medecine-01.png`

| Gravité | Symbole | Statut | Défaut | Correction proposée |
|:-:|---|---|---|---|
| 2 | `comprime` | à retoucher | Par défaut (rond, sans barre) : deux cercles concentriques qui se lisent comme une assiette. | Défaut = `secable` (barre de sécabilité), ou vue de trois quarts avec épaisseur. |
| 3 | `hematie` | doublon visuel | Même dessin que `globule_rouge` (svt). | Alias ; garder la variante de profil. |
| 3 | `leucocyte` | doublon visuel | Même dessin par défaut que `globule_blanc` (svt). | Alias ; garder les variantes de type. |
| 3 | `neurone_myelinise` | doublon visuel | Même dessin que `neurone_biologique` (svt). | Alias. |
| 3 | `synapse_med` | doublon visuel | Très proche de `synapse` (svt). | Alias ou fusion avec paramètre de détail. |
| 3 | `enzyme_substrat_med` | doublon visuel | Très proche de `enzyme_substrat` (svt). | Fusion ; garder les états complexe / produits. |
| 3 | `anticorps_med` | doublon visuel | Très proche de `anticorps` (svt). | Fusion ; garder le paramètre antigène. |

## Fichiers produits

- `RAPPORT.md` : ce rapport.
- `Revue symboles.pdf` : résumé, planches annotées, liste des corrections.
- `planches/*.png` : 33 planches par défaut (6 × 6) et 12 planches de variantes, sans annotation.
- `planches/annotees/*.png` : les mêmes, encadrées (rouge = à refaire, orange = à retoucher, bleu = doublon visuel).
