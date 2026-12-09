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

## Lot 2 (P2) ⏳
Château fort, temple antique, église, mosquée, pyramide, navire à voile, caravelle, canon, usine du XIXe (`usine_xixe`), train à vapeur, avion ancien, char ; drapeaux nationaux exacts ; masque de théâtre ; arts et musique (palette, chevalet, portée, clés de sol et de fa, ronde, blanche, noire, croche, double croche, silences, dièse, bémol).
