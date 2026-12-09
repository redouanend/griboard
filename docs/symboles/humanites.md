# Symboles — humanités (histoire, géographie, droit, lettres, arts)

Fichier : `api/app/scenario/symbols/humanites.json` (domaine `humanites`). Format : `docs/SCENARIO.md`, « Symboles ». Aperçu : `/dev/symboles`.
Tous les dessins sont originaux (Griboard), aucune ressource externe.

Règles du domaine : symboles extrémistes jamais dessinés (étiquette texte) ; personnages réels = `lib:personnage` + accessoire, jamais de visage ; drapeaux nationaux seulement exacts.

État : ✅ fait · ⏳ lot suivant

## Lot 1 (P1) ✅

**Géographie — figurés de croquis**
- `ville` (taille : petite, moyenne, grande, metropole) ; `figure_ponctuel` (forme : rond, carre, triangle, losange, etoile ; taille) ; `port` (ancre) ; `aeroport` (avion vu de dessus).
- `frontiere` (L, trait-point) ; `flux` (L, poids : faible, moyen, fort ; courbe : droit, courbe ; rouge, bleu par `fill` pour un flux maritime) ; `axe` (L, type : route, autoroute, voie_ferree) ; `front` (L, dents côté adversaire).
- `zone` (w, h, motif : aplat, hachures ; couleur = `fill`) ; `rose_des_vents` ; `fleche_nord` ; `echelle_graphique` (L, n segments).
- Pictogrammes (P2) : `fleuve` (L), `foret`, `desert`.

**Histoire, pouvoir, droit**
- `couronne`, `epee`, `glaive`, `bouclier_ecu`, `epees_croisees`, `parchemin`, `traite` (sceau), `urne_vote`, `drapeau` (générique, couleur = `fill`), `colombe`, `chaine_brisee`.
- `balance_justice` (penche : equilibre, gauche, droite — aussi « pour et contre »), `tribunal` (fronton à colonnes), `hemicycle` (partage : uni, deux), `loi` (code, constitution).

**Lettres**
- `plume`, `bulle_dialogue` (w, h, forme : parole, pensee, cri ; pointe à l'origine).

Noms choisis pour éviter les doublons avec les autres domaines : `balance_justice` (la chimie aura sa balance), `usine_xixe` (l'économie aura son usine).

## Lot 2 (P2) ✅

**Histoire — bâtiments, navires, machines** : `chateau_fort`, `temple_antique`, `eglise`, `mosquee`, `pyramide_egypte`, `navire_voile`, `caravelle` (voiles à croix rouge), `canon_ancien`, `usine_xixe`, `train_vapeur`, `avion_ancien` (biplan), `char`.

**Drapeaux exacts** : `drapeau_pays` (pays : france, italie, belgique, irlande, allemagne, union_europeenne), à plat, proportions officielles (France et Italie 2:3, Belgique 13:15, Irlande 1:2, Allemagne 3:5, Europe 2:3 avec douze étoiles sur un cercle de rayon h/3). Couleurs : France bleu #002654 (Pantone 282c, teinte foncée reprise depuis 2020) et rouge #ED2939 ; autres pays, teintes de référence usuelles. Ne pas forcer `color` ni `fill` sur un drapeau exact. Autre pays : `drapeau` générique + étiquette.

**Lettres et arts** : `masque_theatre` (comédie et tragédie), `palette_peintre`, `chevalet`.

**Musique** (interligne 10 px, une note monte de 5 px par degré) : `portee` (L ; accroches line1 à line5), `cle_sol` (sur la 2e ligne), `cle_fa` (sur la 4e ligne), `ronde`, `blanche`, `noire`, `croche`, `double_croche` (hampe : haut, bas), `silence` (valeur : pause, demi_pause, soupir, demi_soupir, quart_soupir ; origine = 3e ligne), `diese`, `bemol`, `becarre` (P3).

Noms choisis pour éviter les doublons : `pyramide_egypte` (les maths auront la pyramide solide), `canon_ancien` (la physique peut avoir un canon de tir), `usine_xixe`.

## Lot 3 (compléments du rapport, P1 à P3) ✅

Ajoutés d'après `docs/recherche/symboles-par-domaine.md` (sections histoire, géographie, lettres, droit, arts).

**Histoire** : `explosion` (P1), `bonnet_phrygien`, `barricade`, `tranchee` (coupe), `barbeles` (L), `mur_briques` (mur de Berlin ; `mur` est déjà pris par le génie civil), `missile`, `galere`, `cathedrale`.

**Géographie** : `facade_maritime` (L, P1), `detroit` (P1), `derrick`, `mine` (marteaux croisés), `parasol` (tourisme), `epi` (agriculture), `barrage`.

**Droit et politique** : `poignee_main` (accord, alliance, P1), `main_levee` (vote, serment, P1), `marteau_juge` (P3, iconographie anglo-saxonne : préférer `balance_justice` et `glaive`).

**Lettres, philo, arts** : `iceberg` (inconscient, P1), `encrier`, `colonne` (ordre : dorique, ionique, corinthien), `arc_architecture` (type : plein_cintre, brise), `clavier_piano` (une octave, accroches do à si).

Non dessinés, volontairement : poing levé et Marianne (visage ou geste trop proche d'une personne ; bonhomme + accessoire à la place), symboles extrémistes (étiquette texte), schémas qui relèvent des moteurs (pyramide de Kelsen, schéma actantiel, chorèmes, fonds de carte).

**Total du domaine : 87 symboles** (lot 1 : 34, lot 2 : 28, lot 3 : 25).

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `montagne` supprimé : même objet, même usage que `montagne` (pictos).
- `livre` supprimé : même objet, même usage que `livre` (pictos).
- `porte_conteneurs` supprimé : même objet, même usage que `porte_conteneurs` (commerce).
- `urne` renommé `urne_vote` : objet ou usage différent de `urne` (pictos, probabilités).
- `echelle` renommé `echelle_graphique` : objet ou usage différent de l'échelle `echelle` (pictos).
- `bouclier` renommé `bouclier_ecu` : objet ou usage différent de `bouclier` (informatique, sécurité).
- `palette` renommé `palette_peintre` : objet ou usage différent de `palette` (commerce, manutention).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `silence` (refait : soupir lisible ; pause et demi-pause avec un bout de ligne de portée) ; `bonnet_phrygien` (cocarde : bleu au centre, blanc, rouge à l'extérieur) ; `croche` (crochet court et courbe, aussi hampe en bas) ; `double_croche` (deux crochets parallèles espacés, aussi hampe en bas) ; `bemol` (panse arrondie, trait plus fin).
- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `balance_justice` → `balance_plateaux` (pictos), `poignee_main` → `poignee_de_main` (commerce), `desert` → `dunes` (pictos).
- Alias : 65 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
