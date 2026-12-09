# Pictogrammes « imager les mots » (`pictos.json`)

Fichier : `api/app/scenario/symbols/pictos.json` (domaine `pictos`). Aperçu : `/dev/symboles`. Format : `docs/SCENARIO.md`, « Symboles ». Inventaire : `docs/recherche/symboles-par-domaine.md`, « Transverse : imager les mots ».

Règles de ce fichier :
- dessins originaux Griboard (licence « Griboard (dessin original) »), mêmes couleurs que `general.json` ; aucun emprunt à OpenMoji, Noun Project, ARASAAC ;
- gabarit d'environ 100 px ; origine = **sol, au milieu** pour ce qui est posé (bâtiments, véhicules, animaux, meubles), **centre** pour ce qui flotte ou se tient en main (lune, flocon, avion, poisson, abeille, horloge, clé, pièce, billet, pain, gâteau) ;
- pas de `path` : les courbes sont des polygones calculés, pour que `flip` marche partout ;
- `main` sur le remplissage qu'on peut changer par `use.fill` (couleur de la voiture, du pelage, de la couverture…) ;
- santé sans croix rouge ni croix verte (emblèmes protégés) : l'hôpital porte le panneau « H ».

Le prompt ne liste pas les pictos un par un (plafond de 12 000 jetons hors exemples) : une seule ligne donne la règle `lib:<mot>` (nom ou alias français, sans accent, `_` entre les mots, résolu par le code) et les paramètres. Conséquences pour les lots suivants : des **alias français riches** (c'est par eux que le modèle trouve un picto), **peu de paramètres** (chacun coûte de la place dans le prompt), et chaque picto a les accroches `center`, `top`, et `ground` ou `bottom`.

Noms communs pris ici, à **réutiliser** par les autres domaines plutôt que redessinés : `maison`, `magasin`, `bateau`, `montagne`, `ordinateur`, `livre`, `horloge`, `piece`, `billet`. La lampe s'appelle `lampe_chevet` pour laisser `lampe` au symbole électrique (CEI).

## Lot 1 (P1, 40 pictos)

| Thème | Symboles (paramètres) |
|---|---|
| Lieux | `maison`, `ecole`, `hopital`, `magasin` |
| Transports | `velo`, `bus`, `train`, `avion`, `bateau` (la voiture et le camion sont dans `general.json`) |
| Nature et météo | `arbre` (espece : feuillu, sapin), `fleur`, `montagne`, `mer`, `lune`, `pluie`, `flocon`, `goutte`, `feu` (le soleil et le nuage sont dans `general.json`) |
| Animaux | `chien`, `chat`, `oiseau`, `poisson`, `vache`, `cheval`, `abeille` |
| Objets | `telephone`, `ordinateur`, `livre`, `horloge` (h, m), `sac`, `cle`, `lampe_chevet` (etat : eteinte, allumee), `lit`, `table`, `chaise` |
| Argent | `piece`, `billet` |
| Nourriture | `pomme`, `pain`, `gateau` (n parts, k colorées : fractions) |

## Lot 2 (P1, 35 pictos)

| Thème | Symboles (paramètres) |
|---|---|
| Émotions | `emotion` (emotion : content, rit, triste, en_colere, surpris, peur, degout, amoureux, fatigue, pensif, neutre) |
| Concepts et connecteurs | `ampoule`, `point_interrogation`, `point_exclamation`, `coche`, `croix`, `loupe`, `cible` (fleche : oui, non), `engrenage`, `balance_plateaux` (penche : equilibre, gauche, droite), `coeur_picto`, `cerveau`, `oeil_picto`, `sablier`, `globe`, `cadenas` (etat : ferme, ouvert), `lien`, `cycle`, `escalier` |
| Hasard | `de` (face 1 à 6), `urne` (r rouges, b bleues, r + b ≤ 15), `carte` (couleur : coeur, carreau, pique, trefle), `roue_loterie` (n secteurs) |
| Courants | `ballon`, `trophee`, `medaille`, `calendrier`, `enveloppe`, `crayon`, `cadeau`, `etoile`, `eclair`, `arc_en_ciel`, `vent`, `famille` |

Suffixes `_picto` / `_plateaux` : `coeur`, `oeil` et `balance` restent libres pour les symboles de biologie, d'optique et de chimie (balance de labo). `de` (dé) est pris ici : les maths le réutilisent.

Accessoires ajoutés au bonhomme (`general.json`, paramètre `accessoire`) : `stethoscope`, `mallette`, `drapeau` (générique rouge), `micro` (sur pied), `cartable`.

## Lot 3 (P1, 40 pictos ; ballon redessiné)

| Thème | Symboles (paramètres) |
|---|---|
| Nourriture | `banane`, `carotte`, `fromage`, `oeuf`, `lait`, `verre`, `tasse`, `sandwich`, `viande`, `bol`, `assiette`, `raisin`, `fraise`, `tomate` |
| Sport | `raquette`, `haltere`, `chaussure`, `sifflet`, `podium`, `chronometre`, `natation` |
| Santé (sans croix) | `gelule`, `seringue`, `thermometre_medical`, `pansement`, `dent`, `masque`, `savon`, `brosse_a_dents`, `pouls` |
| Travail | `mallette`, `marteau`, `cle_plate`, `tracteur`, `chariot`, `document`, `dossier` |
| Famille | `bebe`, `poussette`, `gateau_anniversaire` (n bougies) |

`thermometre_medical` laisse `thermometre` à la physique.

## Lot 4 (P1/P2, 37 pictos)

| Thème | Symboles |
|---|---|
| Corps (parties visibles ; les organes restent à la biologie) | `main`, `pied`, `oreille`, `nez`, `bouche`, `os`, `muscle`, `empreinte_digitale` |
| Animaux | `lapin`, `cochon`, `mouton`, `poule`, `canard`, `souris`, `lion`, `elephant`, `girafe`, `singe`, `ours`, `serpent`, `tortue`, `grenouille`, `papillon`, `fourmi`, `araignee`, `escargot`, `baleine`, `dauphin`, `pingouin`, `hibou`, `renard`, `loup`, `chevre`, `crabe`, `coccinelle`, `ver_de_terre`, `dinosaure` |

## Lot 5 (P1/P2, 37 pictos)

| Thème | Symboles (paramètres) |
|---|---|
| Plantes et paysage | `feuille`, `champignon`, `cactus`, `palmier`, `herbe`, `pousse`, `volcan`, `ile`, `dunes`, `plage`, `riviere`, `colline` |
| Ciel et météo | `orage`, `brouillard`, `tornade`, `eclaircie`, `etoile_filante`, `planete_picto`, `fusee` |
| Bâtiments et lieux | `immeuble`, `mairie`, `musee`, `bibliotheque`, `gare`, `stade`, `restaurant`, `tente`, `pont`, `phare`, `route`, `feu_tricolore` (couleur : rouge, orange, vert), `sens_interdit`, `banc`, `boite_aux_lettres`, `grange`, `puits`, `moulin` |

Laissés aux autres domaines : `fleuve`, `ville`, `chateau` (histoire-géographie), `usine`, `banque` (économie), lieux de culte (non dessinés ici). `planete_picto` laisse `planete` à la physique.

## Lot 6 (P1/P2, 37 pictos)

| Thème | Symboles |
|---|---|
| Objets du quotidien | `lunettes`, `parapluie`, `ciseaux`, `regle`, `cartable`, `tableau_ecole`, `television`, `radio`, `appareil_photo`, `casque_audio`, `montre_bracelet`, `bougie`, `valise`, `ballon_baudruche`, `lampe_torche`, `poubelle`, `refrigerateur`, `casserole`, `porte`, `fenetre`, `carte_bancaire`, `panier`, `tshirt` |
| Véhicules | `moto`, `helicoptere`, `camion_pompiers`, `trottinette`, `sous_marin`, `montgolfiere`, `paquebot` |
| Outils | `tournevis`, `scie`, `pelle`, `arrosoir`, `pinceau`, `seau`, `echelle` |

## Bilan

**226 pictogrammes** dans `pictos.json` (lots 1 à 6), plus 5 accessoires du bonhomme dans `general.json`. La liste de ce fichier est terminée.

Reste pour atteindre les ≈ 450 entrées du rapport (`docs/recherche/symboles-par-domaine.md`) : à mesurer d'abord sur les mots réellement demandés par les leçons (S07), puis dessiner par lots de la même façon. Pistes : vêtements, instruments de musique (si la musique n'a pas son domaine), métiers par leurs outils, aliments du monde, fournitures scolaires, jeux et jouets, objets anciens pour l'histoire (en accord avec le domaine histoire).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `muscle` (refait : bras fléchi en L, biceps bombé, poing fermé) ; `fourmi` (6 pattes (3 au premier plan, 3 grisées derrière), thorax, 2 antennes) ; `piece` (« € » au centre) ; `lait` (vraie brique à toit en pignon (doc aligné)) ; `natation` (nageur en crawl : bras levé, bonnet rouge, corps sous la ligne d'eau) ; `ballon` (pentagone central net, 5 pièces au bord rentrées dans le cercle) ; `loup` (plus massif, tête levée (hurlement), queue basse) ; `baleine` (corps long, ventre clair strié, queue horizontale à deux lobes) ; `train` (nez profilé, pantographe, bogies) ; `sous_marin` (hélice et gouverne à la place de la queue de poisson) ; `sandwich` (sandwich baguette ; l'ancien dessin devient le nouveau picto `hamburger` (alias hamburger, burger)) ; `emotion` (peur : bouche ovale ouverte ; dégoût : bouche ondulée et langue) ; `palmier` (palmes pleines retombantes).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `telephone` ← `smartphone`, `regle` ← `regle_graduee`, `document` ← `fichier`, `chariot` ← `caddie`, `chariot` ← `chariot_courses`, `balance_plateaux` ← `balance_commerciale`, `balance_plateaux` ← `balance_justice`, `panier` ← `panier_achat`, `cible` ← `cible_marketing`, `dunes` ← `desert`.
- Alias : 175 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
