# Bibliothèque de symboles : sciences (`physique.json`, `chimie.json`, `svt.json`)

Branche `lib-sciences`. **Depuis L2 (09/12), le fichier `sciences.json` est coupé en trois domaines** pour tenir sous 18 000 jetons (base + domaine ; `sciences.json` seul en faisait ≈ 22 300, et ≈ 18 700 même sans aucun alias) : `api/app/scenario/symbols/physique.json` (lots 1 et 3 : optique, ondes, électromagnétisme, atome, spectres, champs, astronomie ; 51), `chimie.json` (verrerie du lot 1, pictogrammes SGH du lot 2, lot 4 ; 59) et `svt.json` (SVT et géologie des lots 2 et 5 ; 50). Aucun symbole retiré par la coupe. Aperçu : `/dev/symboles`.
Tous les dessins sont originaux (`source: Griboard`, `licence: Griboard (dessin original)`) ; les pictogrammes SGH sont redessinés d'après la description réglementaire, sans copier de fichier.

Conventions :
- trait principal 3, détails 2, graduations 1,5 (gris `#6B7280`) ; liquide `#BFE0F7` = couleur principale (`fill` du `use` le recolore) ;
- verrerie : paramètre `niveau` (fraction 0 à 1, ou `jauge` / `vide`, `moitie` / `vide`) ; origine au fond (ou à la pointe pour burette, pipette, ampoule, entonnoir) ;
- montages : accroches `pince` (où la pince de `potence_labo` serre), `col`, `rodage`, `plaque` (agitateur), `plateau` (balance), `ballon` (chauffe-ballon), `eau_entree` / `eau_sortie` (réfrigérant), `prise` (pH-mètre) ↔ `cable` (sonde) ;
- noms précis pour éviter les doublons avec les autres domaines (`ecran_optique`, `balance_labo`, `potence_labo`, `solenoide`, `ballon_fond_rond`) ; les noms courants sont dans les alias ;
- `ballon_fond_rond`, `tube_essai`, `chauffe_ballon` contiennent un `path` : pas de `flip` (symétriques de toute façon).

## Lot 1 — optique, ondes, électromagnétisme, atome, matériel de labo (43)

| Symbole | Prio | Paramètres | Accroches |
|---|---|---|---|
| `lentille_convergente` | P1 | h, f, axe (oui/non) | O, F, F2 (F′), top, bottom, axe_gauche, axe_droite |
| `lentille_divergente` | P1 | h, f, axe | O, F, F2 (F′, à gauche), top, bottom, axe_gauche, axe_droite |
| `miroir_plan` | P1 | h | center, top, bottom, normale |
| `miroir_spherique` | P1 | R, type (concave/convexe) | S, C, F, top, bottom |
| `prisme` | P1 | a | base, apex, face_gauche, face_droite, center |
| `rayon_lumineux` | P1 | L | start, end, mid |
| `source_lumineuse` | P1 | — | center, base, left, right |
| `laser` | P1 | — | out, back, top |
| `ecran_optique` | P1 | h | center, top, bottom, foot |
| `oeil` | P2 | — | center, pupille, back |
| `fibre_optique` | P1 | — | in, out, gaine, coeur |
| `diapason` | P1 | vibre | foot, top, branche_gauche, branche_droite |
| `haut_parleur` | P1 | son | center, front, in1, in2 |
| `microphone` | P1 | — | center, front, out |
| `aimant_droit` | P1 | L | center, nord, sud, N, S, top, bottom |
| `aimant_u` | P2 | — | entrefer, nord, sud, top |
| `vecteur_sortant` (⊙) | P1 | — | center, right, top |
| `vecteur_entrant` (⊗) | P1 | — | center, right, top |
| `solenoide` | P1 | L, n | center, in, out, axe_gauche, axe_droite, top |
| `spire` | P2 | — | center, in, out, top, axe_gauche, axe_droite |
| `atome` | P1 | n (couches) | noyau, electron, couche_ext, right |
| `noyau_atomique` | P1 | — | center, proton, neutron, top, right |
| `niveaux_energie` | P1 | n, w, H | n1…n6, axe_E, label |
| `photon` | P1 | L | start, end, mid |
| `becher` | P1 | w, h, niveau | bottom, top, bec, left_top, right_top, surface, center, right |
| `erlenmeyer` | P1 | w, h, niveau | bottom, top, col, surface, center, right |
| `fiole_jaugee` | P1 | niveau (jauge/vide), bouchon | bottom, top, jauge, col, center, right |
| `eprouvette_graduee` | P1 | h, niveau | bottom, top, bec, surface, right |
| `burette` | P1 | L, niveau | tip, top, robinet, pince, surface, right |
| `pipette_jaugee` | P1 | niveau (vide/jauge) | tip, top, bulb, jauge, right |
| `ballon_fond_rond` | P1 | niveau (moitie/vide) | bottom, center, col, rodage, pince, right |
| `tube_essai` | P1 | niveau | bottom, top, surface, right, pince |
| `refrigerant` | P1 | eau (flèches) | bottom, top, eau_entree, eau_sortie, pince, center |
| `ampoule_decanter` | P1 | — | tip, top, phase_haut, phase_bas, interface, robinet, pince, right |
| `bec_bunsen` | P1 | flamme | base, top, flamme, flamme_top, gaz, chauffe |
| `agitateur_magnetique` | P1 | — | base, plaque, bouton_gauche, bouton_droit, right |
| `barreau_aimante` | P2 | — | bottom, center |
| `ph_metre` | P1 | — | base, ecran, prise, top, right |
| `sonde_ph` | P1 | — | tip, top, cable, pince, right |
| `balance_labo` | P1 | — | base, plateau, ecran, right |
| `potence_labo` | P1 | H, yp (hauteur de la pince) | base, pince, tige, top, sous_pince |
| `chauffe_ballon` | P1 | — | base, ballon, bouton, right |
| `entonnoir` | P2 | filtre | tip, top, pince, right |

## Lot 2 — pictogrammes SGH, SVT, géologie (31)

Pictogrammes SGH (P1) : losange à bord rouge, symbole noir, origine au centre, accroches center, top, right, bottom, left. Alias : code (`SGH01`…), nom du danger, équivalent anglais (`GHS01`…).
`sgh01_explosif`, `sgh02_inflammable`, `sgh03_comburant`, `sgh04_gaz_sous_pression`, `sgh05_corrosif`, `sgh06_toxique`, `sgh07_nocif`, `sgh08_danger_sante`, `sgh09_environnement`.

| Symbole | Prio | Paramètres | Accroches |
|---|---|---|---|
| `cellule_animale` | P1 | — | membrane, cytoplasme, noyau, nucleole, mitochondrie, golgi, ribosome, center |
| `cellule_vegetale` | P1 | — | paroi, membrane, vacuole, noyau, chloroplaste, cytoplasme, center |
| `noyau_cellule` | P1 | — | enveloppe, nucleole, chromatine, center |
| `mitochondrie` | P1 | — | membrane_externe, membrane_interne, crete, matrice, center |
| `chloroplaste` | P1 | — | enveloppe, granum, thylakoide, stroma, center |
| `stomate` | P1 | o (ouvert/ferme) | ostiole, cellule_de_garde, epiderme, top, right |
| `adn` | P1 | — | start, end, brin1, brin2, base, top, bottom |
| `chromosome` | P1 | type (double/simple) | centromere, chromatide, bras, top, bottom |
| `neurone_biologique` | P1 | — | corps_cellulaire, noyau, dendrite, axone, gaine_myeline, noeud_ranvier, terminaison, bouton, center |
| `synapse` | P1 | — | presynaptique, vesicule, fente, neurotransmetteur, recepteur, postsynaptique |
| `globule_rouge` | P1 | — | center, bord, top |
| `anticorps` | P1 | — | site_gauche, site_droit, center, fc |
| `coeur_schema` | P1 | — | oreillette_droite, oreillette_gauche, ventricule_droit, ventricule_gauche, veine_cave, veines_pulmonaires, artere_pulmonaire, aorte, apex |
| `poumons` | P1 | — | trachee, bronche_droite, bronche_gauche, poumon_droit, poumon_gauche, base, top |
| `plante` | P1 | fleur | collet, sol, tige, feuille, racine, fleur, sommet |
| `feuille_plante` | P1 | — | petiole, base, limbe, nervure, apex, bord |
| `racine_plante` | P1 | — | collet, racine_secondaire, poils_absorbants, coiffe, right |
| `bacterie` | P2 | — | paroi, membrane, chromosome, plasmide, flagelle, pili, ribosome, center |
| `virus` | P2 | — | enveloppe, spicule, capside, genome, center |
| `boite_petri` | P2 | — | center, bord, colonie, gelose |
| `couches_geologiques` | P1 | w | surface, couche1…couche4 (grès, calcaire, argile, socle), base, left |
| `volcan_coupe` | P1 | eruption | cratere, cheminee, chambre_magmatique, cone, coulee, panache, sol, top |

`coeur_schema` et `poumons` suivent la convention des schémas de face : le côté droit du corps est à gauche du dessin.

## Lot 3 — physique : diffraction, ondes, spectres, champs, astronomie, radioactivité (29)

| Symbole | Prio | Paramètres | Accroches |
|---|---|---|---|
| `dioptre_plan` | P1 | L | I, normale_haut, normale_bas, milieu1, milieu2, right |
| `fente_diffraction` | P1 | a | fente, top, bottom, bord_haut, bord_bas |
| `fentes_young` | P1 | a, b | center, fente1, fente2, top, bottom |
| `reseau_diffraction` | P2 | — | center, top, bottom |
| `polariseur` | P2 | — | center, axe, bord |
| `onde_sinusoidale` | P1 | lam (λ), A | start, end, crete, creux, crete2, lambda_debut, lambda_fin, amplitude |
| `corde_vibrante` | P2 | L, n (fuseaux), A | gauche, droite, ventre, noeud, center |
| `vibreur` | P2 | — | attache, base, fils, top |
| `cuve_ondes` | P1 | — | source, front, lambda_debut, lambda_fin, bord, gauche, haut, bas |
| `onde_plane` | P2 | lam | start, direction, lambda_debut, lambda_fin |
| `spectre_continu` | P1 | — | violet, rouge, top, bottom |
| `spectre_emission` | P1 | — | raie1…raie4, left, right, bottom |
| `spectre_absorption` | P1 | — | raie1…raie4, left, right, bottom |
| `lampe_spectrale` | P2 | — | out, base, top |
| `prisme_dispersion` | P1 | — | incident, entree, sortie, rouge, vert, violet, apex, base |
| `charge_electrique` | P1 | signe (plus/moins) | center, right, top |
| `lignes_champ_charge` | P1 | signe | charge, ligne, E, right |
| `champ_uniforme` | P1 | — | center, plaque_plus, plaque_moins, E, top, bottom |
| `lignes_champ_aimant` | P1 | — | center, nord, sud, ligne, B, right |
| `boussole` | P1 | — | center, nord, sud, right |
| `rails_laplace` | P1 | — | entree_haut, entree_bas, tige, force, rail_haut, rail_bas, B |
| `orbite_elliptique` | P2 | — | center, astre, planete, perihelie, aphelie, foyer2, bottom |
| `satellite_artificiel` | P2 | — | center, panneau_gauche, panneau_droit, antenne, right |
| `lunette_astronomique` | P2 | — | pieds, objectif, oculaire, monture |
| `desintegration` | P1 | type (alpha/beta/gamma) | noyau, particule, fleche, bottom |
| `electron` | P2 | — | center, right |
| `lunette_afocale` | P1 | — | O1, O2, F1, F1p (F′1), F2, F2p (F′2), top1, top2 |

## Lot 4 — chimie : verrerie et montages complémentaires, CCM, électrochimie, protection (31)

| Symbole | Prio | Paramètres | Accroches |
|---|---|---|---|
| `thermometre_labo` | P1 | niveau | bulbe, bottom, top, niveau, pince, right |
| `fiole_a_vide` | P1 | — | bottom, col, vide, surface, center, right |
| `entonnoir_buchner` | P1 | — | tip, joint, filtre, top, right |
| `verre_de_montre` | P2 | — | bottom, center, right |
| `cristallisoir` | P1 | niveau | bottom, top, surface, left_top, right_top, objet |
| `bain_glace` | P2 | — | bottom, objet, glace, right_top |
| `spatule` | P2 | — | manche, cuillere, center |
| `coupelle_pesee` | P2 | — | bottom, center, solide, right |
| `dean_stark` | P2 | — | ballon, refrigerant, robinet, eau, collecteur, pince |
| `colonne_vigreux` | P1 | — | bottom, top, pince, right |
| `tete_distillation` | P1 | thermometre | bottom, thermometre, sortie, bulbe, top |
| `allonge_coudee` | P2 | — | entree, sortie, coude |
| `support_elevateur` | P2 | — | base, plateau, molette |
| `flacon_compte_gouttes` | P1 | — | bottom, top, etiquette, right |
| `pissette` | P1 | — | bottom, bec, top, center, right |
| `pipette_pasteur` | P1 | — | tip, top, poire, right |
| `poire_aspiration` | P1 | — | bas, poire, top, right |
| `plaque_ccm` | P1 | — | bottom, depot, ligne_depot, front, tache_A, tache_B, melange, top |
| `cuve_ccm` | P1 | — | bottom, eluant, plaque, couvercle, right |
| `lampe_uv` | P2 | — | fenetre, top, faisceau |
| `conductimetre` | P1 | — | base, ecran, prise, top, right |
| `cellule_conductimetrique` | P1 | — | tip, top, cable, plaques, pince |
| `pont_salin` | P1 | — | top, gauche, droite |
| `lame_metallique` | P1 | — (fill = métal) | bottom, borne, center, right |
| `pile_electrochimique` | P1 | — | anode, cathode, pont, recepteur, borne_moins, borne_plus, solution_gauche, solution_droite, bottom |
| `electrolyseur` | P1 | — | anode, cathode, generateur, borne_plus, borne_moins, electrolyte, bottom |
| `lunettes_protection` | P1 | — | center, right, top |
| `gants_protection` | P1 | — | poignet, paume, doigts, right |
| `hotte` | P1 | — | bottom, paillasse, vitre, conduit, right |
| `flacon_reactif` | P1 | — | bottom, top, etiquette, pictogramme, right |
| `baguette_verre` | P2 | — | bottom, top, center |

## Lot 5 — SVT complémentaire et géologie (28)

| Symbole | Prio | Paramètres | Accroches |
|---|---|---|---|
| `rein` | P2 | — | cortex, medullaire, bassinet, uretere, artere, veine, center |
| `cerveau_anatomie` | P2 | — | lobe_frontal, lobe_occipital, cortex, cervelet, tronc_cerebral, center |
| `estomac` | P2 | — | oesophage, cardia, fundus, corps, pylore, duodenum, center |
| `villosite_intestinale` | P2 | — | base, epithelium, capillaire, chylifere, sommet |
| `alveoles_pulmonaires` | P1 | — | bronchiole, alveole, capillaire, sang_pauvre, sang_riche, top |
| `vaisseau_sanguin` | P2 | type (artere/veine) | center, lumiere, paroi, bord |
| `globule_blanc` | P1 | — | center, noyau, membrane, top |
| `lymphocyte` | P1 | recepteurs | center, noyau, membrane, recepteur |
| `plaquettes_sanguines` | P2 | — | center, right |
| `spermatozoide` | P1 | — | tete, acrosome, piece_intermediaire, flagelle, right |
| `ovocyte` | P1 | — | center, noyau, cytoplasme, zone_pellucide, corona, membrane |
| `membrane_plasmique` | P1 | — | bicouche, tete_hydrophile, queue_hydrophobe, proteine, exterieur, interieur, right |
| `arnm` | P1 | — | debut (5′), fin, codon, base, center |
| `ribosome_traduction` | P1 | — | ribosome, arnm, petite_sous_unite, grande_sous_unite, chaine, acide_amine, right |
| `enzyme_substrat` | P1 | complexe | enzyme, site_actif, substrat, right, bottom |
| `graine` | P2 | — | tegument, cotyledon, embryon, center |
| `fleur_coupe` | P1 | — | pedoncule, sepale, petale, etamine, anthere, pistil, ovaire, ovule, stigmate, style |
| `grain_pollen` | P2 | — | center, bord |
| `levure` | P2 | — | cellule_mere, bourgeon, noyau, vacuole, right |
| `bacteriophage` | P2 | — | tete, adn, queue, fibres, fixation, top |
| `champignon_coupe` | P2 | — | chapeau, lamelles, pied, mycelium, sol |
| `faille_normale` | P1 | — | faille, compartiment_gauche, compartiment_droit, rejet, surface, bottom |
| `faille_inverse` | P1 | — | faille, compartiment_gauche, compartiment_droit, rejet, surface, bottom |
| `pli` | P1 | t (anticlinal/synclinal) | charniere, flanc_gauche, flanc_droit, plan_axial, couche1…couche3 |
| `structure_terre` | P1 | — | croute, manteau, noyau_externe, graine, right, left, bottom |
| `subduction` | P1 | — | fosse, plaque_oceanique, plaque_continentale, volcan, manteau, ocean, plongement |
| `dorsale` | P1 | — | axe, plaque_gauche, plaque_droite, magma, ocean, manteau |
| `seisme` | P1 | — | epicentre, foyer, faille, ondes, surface |

`champignon_coupe` contient un `path` (chapeau) : pas de `flip`.

## Total

162 symboles dessinés (lot 1 : 43, lot 2 : 31, lot 3 : 29, lot 4 : 31, lot 5 : 28) ; 160 après L2 (deux doublons supprimés), répartis en physique 51, chimie 59, svt 50. Ce qui relève des moteurs (caryotype, arbre généalogique, échiquier de croisement, chaînes trophiques, diagrammes) n'est pas dessiné en symbole.

## Note pour la fusion

Ajouter des symboles change l'index généré de `docs/PROMPT_SCENARIO.md` (contrôlé par la CI). En cas de conflit avec une autre bibliothèque, relancer `uv run python -m app.scenario.cli index --write` après la fusion plutôt que résoudre à la main.

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `fusee` supprimé : même objet, même usage que `fusee` (pictos).
- `appareil_photo` supprimé : même objet, même usage que `appareil_photo` (pictos).
- `cerveau` renommé `cerveau_anatomie` : objet ou usage différent de le picto `cerveau` (pictos) reste l'icône.
- `champignon` renommé `champignon_coupe` : objet ou usage différent de picto `champignon` (pictos).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

**physique**

- Retouches : `lignes_champ_aimant` (refait : lignes qui sortent du nord et rentrent par le sud) ; `oeil` (refait : œil en coupe de profil) ; `spectre_absorption` (bandes de couleur sans contour, raies noires franches (`path`, sans tremblé)) ; `electron` (« − » droit (moteur)) ; `desintegration` (pointe de flèche nette (moteur)).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `satellite_artificiel` ← `satellite`.
- Alias : 8 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).

**chimie**

- Retouches : `sgh05_corrosif` (éprouvettes inclinées dessinées, gouttes, main et barre séparées, encoches) ; `erlenmeyer` (liquide rentré dans les parois) ; `allonge_coudee` (trait de 2 au lieu de 2,5) ; `dean_stark` (bras latéral écarté, rodage en haut, deux phases dans le tube) ; `fiole_jaugee` (panse ronde, col long et fin, un trait de jauge).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `thermometre_labo` ← `thermometre`.
- Alias : 7 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).

**svt**

- Retouches : `spermatozoide` (flagelle en sinusoïde douce (et celui de `bacterie`)).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `globule_rouge` ← `hematie`, `globule_blanc` ← `leucocyte`, `neurone_biologique` ← `neurone_myelinise`, `synapse` ← `synapse_med`, `enzyme_substrat` ← `enzyme_substrat_med`, `anticorps` ← `anticorps_med`.
- Alias : 15 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
