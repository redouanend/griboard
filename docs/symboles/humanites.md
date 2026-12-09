# Symboles — humanités (histoire, géographie, droit, lettres, arts)

Fichier : `api/app/scenario/symbols/humanites.json` (domaine `humanites`). Format : `docs/SCENARIO.md`, « Symboles ». Aperçu : `/dev/symboles`.
Tous les dessins sont originaux (Griboard), aucune ressource externe.

Règles du domaine : symboles extrémistes jamais dessinés (étiquette texte) ; personnages réels = `lib:personnage` + accessoire, jamais de visage ; drapeaux nationaux seulement exacts.

État : ✅ fait · ⏳ lot suivant

## Lot 1 (P1) ✅

**Géographie — figurés de croquis**
- `ville` (taille : petite, moyenne, grande, metropole) ; `figure_ponctuel` (forme : rond, carre, triangle, losange, etoile ; taille) ; `port` (ancre) ; `aeroport` (avion vu de dessus).
- `frontiere` (L, trait-point) ; `flux` (L, poids : faible, moyen, fort ; courbe : droit, courbe ; rouge, bleu par `fill` pour un flux maritime) ; `axe` (L, type : route, autoroute, voie_ferree) ; `front` (L, dents côté adversaire).
- `zone` (w, h, motif : aplat, hachures ; couleur = `fill`) ; `rose_des_vents` ; `fleche_nord` ; `echelle` (L, n segments).
- Pictogrammes (P2) : `montagne`, `fleuve` (L), `foret`, `desert`.

**Histoire, pouvoir, droit**
- `couronne`, `epee`, `glaive`, `bouclier`, `epees_croisees`, `parchemin`, `traite` (sceau), `urne`, `drapeau` (générique, couleur = `fill`), `colombe`, `chaine_brisee`.
- `balance_justice` (penche : equilibre, gauche, droite — aussi « pour et contre »), `tribunal` (fronton à colonnes), `hemicycle` (partage : uni, deux), `loi` (code, constitution).

**Lettres**
- `livre` (etat : ouvert, ferme), `plume`, `bulle_dialogue` (w, h, forme : parole, pensee, cri ; pointe à l'origine).

Noms choisis pour éviter les doublons avec les autres domaines : `balance_justice` (la chimie aura sa balance), `usine_xixe` (l'économie aura son usine).

## Lot 2 (P2) ✅

**Histoire — bâtiments, navires, machines** : `chateau_fort`, `temple_antique`, `eglise`, `mosquee`, `pyramide_egypte`, `navire_voile`, `caravelle` (voiles à croix rouge), `canon_ancien`, `usine_xixe`, `train_vapeur`, `avion_ancien` (biplan), `char`.

**Drapeaux exacts** : `drapeau_pays` (pays : france, italie, belgique, irlande, allemagne, union_europeenne), à plat, proportions officielles (France et Italie 2:3, Belgique 13:15, Irlande 1:2, Allemagne 3:5, Europe 2:3 avec douze étoiles sur un cercle de rayon h/3). Couleurs : France bleu #002654 (Pantone 282c, teinte foncée reprise depuis 2020) et rouge #ED2939 ; autres pays, teintes de référence usuelles. Ne pas forcer `color` ni `fill` sur un drapeau exact. Autre pays : `drapeau` générique + étiquette.

**Lettres et arts** : `masque_theatre` (comédie et tragédie), `palette`, `chevalet`.

**Musique** (interligne 10 px, une note monte de 5 px par degré) : `portee` (L ; accroches line1 à line5), `cle_sol` (sur la 2e ligne), `cle_fa` (sur la 4e ligne), `ronde`, `blanche`, `noire`, `croche`, `double_croche` (hampe : haut, bas), `silence` (valeur : pause, demi_pause, soupir, demi_soupir, quart_soupir ; origine = 3e ligne), `diese`, `bemol`, `becarre` (P3).

Noms choisis pour éviter les doublons : `pyramide_egypte` (les maths auront la pyramide solide), `canon_ancien` (la physique peut avoir un canon de tir), `usine_xixe`.
