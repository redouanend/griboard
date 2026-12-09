# Bibliothèque de symboles : sciences (`sciences.json`)

Branche `lib-sciences`. Fichier : `api/app/scenario/symbols/sciences.json` (domaine `sciences`). Aperçu : `/dev/symboles`.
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

## Reste à faire (lots suivants, si demandé)

Lunette afocale et dioptre, fentes d'Young, onde sur une corde, cuve à ondes, thermomètre, piston-cylindre ; Büchner, Dean-Stark, verre de montre, cristallisoir, montages composés (titrage, reflux, distillation) en exemples ; bactériophage, organes (rein, estomac), caryotype et arbre généalogique (plutôt des moteurs), figurés de failles et de plis, structure du globe, limites de plaques.

## Note pour la fusion

Ajouter des symboles change l'index généré de `docs/PROMPT_SCENARIO.md` (contrôlé par la CI). En cas de conflit avec une autre bibliothèque, relancer `uv run python -m app.scenario.cli index --write` après la fusion plutôt que résoudre à la main.
