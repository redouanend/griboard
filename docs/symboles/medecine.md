# Bibliothèque de symboles : médecine et santé (bloc H)

Fichier : `api/app/scenario/symbols/medecine.json` (domaine `medecine`), branche `lib-medecine`. Aperçu : page `/dev/symboles`. Format : `docs/SCENARIO.md`, « Symboles ».

Style : schémas de manuel au trait de feutre, jamais réalistes ni sanglants ; pas de croix rouge ni d'emblème protégé, pas de nudité, pas de blessure. Code couleur : sang riche en O2 en rouge, pauvre en O2 en bleu ; os crème, nerf jaune, myéline lilas ; courbes de mesure en bleu, pointillés gris pour les repères. Pas de texte dans les dessins : les légendes se posent sur les points d'accroche (`near: "<id>.<point>"`). Tous les symboles : dessin original Griboard.

Limites : 32 dessins et 12 points d'accroche par symbole ; un symbole dessiné avec `path` ne peut pas être retourné (`flip`).

## Doublons possibles avec « Physique, chimie, SVT » (`sciences.json`)

Ici, le niveau supérieur (PASS, LAS, études de santé), avec des noms distincts pour ne pas entrer en collision : `neurone_myelinise` (≈ neurone), `hematie` (≈ globule rouge), `coeur_coupe` (≈ cœur), `appareil_respiratoire` (≈ poumons), `membrane_bicouche` (≈ membrane de la cellule). À trancher à la fusion.

## ✅ Anatomie

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `coeur_coupe` | P1 | — | od, og, vd, vg, septum, apex, valve_tricuspide, valve_mitrale, vcs, aorte, artere_pulmonaire, veines_pulmonaires |
| `circulation_double` | P1 | — | od, og, vd, vg, poumons, organes, artere_pulmonaire, veines_pulmonaires, aorte, veines_caves |
| `appareil_respiratoire` | P1 | — | trachee, bronche_droite, bronche_gauche, poumon_droit, poumon_gauche, lobe_superieur_droit, lobe_moyen, lobe_inferieur_droit, lobe_superieur_gauche, lobe_inferieur_gauche, incisure_cardiaque, base |
| `alveole` | P1 | — | bronchiole, air, paroi, capillaire, o2, co2, sang_arrive, sang_repart, hematie |
| `rein_coupe` | P1 | — | capsule, cortex, medullaire, pyramide, bassinet, hile, uretere, artere_renale, veine_renale |
| `nephron` | P1 | — | glomerule, capsule_bowman, arteriole_afferente, arteriole_efferente, tube_proximal, anse_descendante, anse_ascendante, anse_henle, tube_distal, tube_collecteur, urine |
| `foie` | P1 | — | lobe_droit, lobe_gauche, ligament_falciforme, vesicule_biliaire, canal_choledoque, veine_porte, artere_hepatique, hile, haut |
| `estomac_med` | P1 | — | oesophage, cardia, fundus, corps, antre, pylore, duodenum, petite_courbure, grande_courbure |
| `tube_digestif` | P1 | — | oesophage, foie, vesicule_biliaire, estomac, pancreas, intestin_grele, colon_ascendant, colon_transverse, colon_descendant, appendice, rectum |
| `cerveau_lobes` | P1 | — | lobe_frontal, lobe_parietal, lobe_occipital, lobe_temporal, cervelet, tronc_cerebral, sillon_central, scissure_laterale, avant, haut |
| `cerveau_coupe` | P1 | — | cortex, corps_calleux, thalamus, hypothalamus, hypophyse, mesencephale, pont, bulbe, cervelet, moelle_epiniere, avant, haut |
| `oeil_coupe` | P1 | — | cornee, pupille, iris, cristallin, ligament_suspenseur, corps_vitre, retine, sclerotique, fovea, nerf_optique |
| `oreille_coupe` | P1 | — | pavillon, conduit_auditif, tympan, osselets, oreille_moyenne, trompe_eustache, vestibule, canaux_semicirculaires, cochlee, nerf_auditif, os_temporal |
| `peau_coupe` | P1 | — | epiderme, derme, hypoderme, poil, follicule, glande_sebacee, muscle_arrecteur, glande_sudoripare, pore, vaisseaux, recepteur, adipocyte |
| `dent_coupe` | P1 | — | couronne, email, dentine, pulpe, canal, racine, apex, collet, gencive, os_alveolaire |

## ✅ Squelette et muscles

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `squelette` | P1 | — | feet, head_top, crane, colonne, clavicule, cotes, bassin, humerus, main, femur, tibia, pied |
| `crane` | P1 | — | frontal, parietal, temporal, orbite_droite, orbite_gauche, ouverture_nasale, zygomatique, maxillaire, dents, mandibule, menton |
| `colonne_vertebrale` | P1 | — | cervicales, thoraciques, lombaires, sacrum, coccyx, haut, avant, arriere |
| `vertebre` | P1 | moelle : non, oui | corps, avant, foramen, pedicule, apophyse_transverse_gauche, apophyse_transverse_droite, lame, apophyse_epineuse |
| `os_long` | P1 | — | epiphyse_proximale, diaphyse, epiphyse_distale, os_spongieux, os_compact, cavite_medullaire, cartilage_articulaire, bas |
| `articulation_synoviale` | P1 | — | os_superieur, os_inferieur, cartilage, cavite, liquide_synovial, capsule, haut, bas |
| `muscle_squelettique` | P1 | — | ventre, faisceau, tendon_origine, tendon_insertion, bas |
| `sarcomere` | P1 | etat : relache, contracte | strie_z, strie_z_droite, actine, myosine, ligne_m, bande_a, bande_i |

## ✅ Histologie et cellules

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `hematie` | P1 | vue : face, profil | centre, bord, haut, bas |
| `leucocyte` | P1 | type : polynucleaire, eosinophile, lymphocyte, monocyte | centre, noyau, membrane, haut |
| `plaquette` | P1 | etat : repos, activee | centre, bord, haut |
| `neurone_myelinise` | P1 | — | corps_cellulaire, noyau, dendrite, cone_emergence, axone, myeline, noeud_ranvier, terminaison, bouton_synaptique |
| `synapse_med` | P1 | — | bouton_presynaptique, mitochondrie, vesicule, exocytose, membrane_presynaptique, fente, neurotransmetteur, recepteur, membrane_postsynaptique, neurone_postsynaptique |
| `epithelium` | P1 | type : pavimenteux, cubique, prismatique | cellule, noyau, pole_apical, membrane_basale, microvillosites, bas |
| `fibre_musculaire` | P1 | — | fibre, noyau, strie, myofibrille, gauche |

## ✅ Physiologie

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `potentiel_action` | P1 | — | origine, axe_temps, axe_potentiel, repos, seuil, zero_mv, stimulation, depolarisation, pic, repolarisation, hyperpolarisation |
| `ecg` | P1 | n (1 à 6) | debut, fin, p, q, r, s, t, r_suivant, intervalle_pr, segment_st |
| `courbe_glycemie` | P1 | profil : sain, diabetique, les_deux | origine, axe_temps, axe_glycemie, repas, pic_sain, pic_diabetique, un_g_l, zone_normale |
| `boucle_regulation` | P1 | — | variable, capteur, centre, effecteur, retrocontrole, milieu |

## ✅ Biochimie

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `enzyme_substrat_med` | P1 | etat : libre, complexe, produits | enzyme, site_actif, substrat, complexe |
| `membrane_bicouche` | P1 | L (64 à 240) | gauche, droite, exterieur, interieur, tete, queues |
| `recepteur_ligand` | P1 | etat : libre, lie | recepteur, site_liaison, ligand, exterieur, interieur, signal, membrane |
| `canal_ionique` | P1 | etat : ferme, ouvert | pore, ion, sous_unite, porte, exterieur, interieur, sortie, membrane |

## ✅ Pharmacologie

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `comprime` | P1 | forme : rond, secable, ovale | centre, bord, haut |
| `seringue_graduee` | P1 | V (0.1 à 1) | aiguille, embout, corps, contenu, piston, ailette |
| `perfusion` | P1 | — | crochet, poche, chambre, regulateur, tubulure, graduation |
| `courbe_concentration` | P1 | voie : orale, iv | origine, axe_temps, axe_concentration, cmax, tmax, pic, elimination, c0 |

## ✅ Instruments

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `stethoscope` | P1 | — | pavillon, embout_gauche, embout_droit, lyre, tubulure, haut |
| `tensiometre` | P1 | — | brassard, manometre, aiguille, poire, tubulure, haut |
| `microscope` | P1 | — | pied, lampe, platine, lame, objectif, revolver, tube, oculaire, vis, potence |

## ✅ Autres

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `anticorps_med` | P1 | antigene : non, oui | site_fixation_gauche, site_fixation_droit, charniere, fragment_constant, chaine_lourde, chaine_legere, antigene |
| `moelle_coupe` | P1 | — | substance_grise, substance_blanche, corne_dorsale, corne_ventrale, canal_central, racine_dorsale, ganglion_spinal, racine_ventrale, nerf_spinal, nerf_spinal_droit, dorsal, ventral |
| `vaisseau_coupe` | P2 | type : artere, veine, capillaire | lumiere, paroi, exterieur, haut, bas |
| `appareil_urinaire` | P2 | — | rein_droit, rein_gauche, surrenale, hile, uretere, vessie, uretre, haut |
| `bassin` | P2 | — | aile_iliaque, crete_iliaque, sacrum, coccyx, cotyle, foramen_obture, symphyse_pubienne, ischion, haut, droite |
| `main_os` | P2 | — | carpe, metacarpe, phalange_proximale, phalange_moyenne, phalange_distale, pouce, radius, ulna |
| `coeur_externe` | P2 | — | aorte, tronc_pulmonaire, vcs, oreillette_droite, ventricule_droit, ventricule_gauche, apex, coronaire_droite, interventriculaire, circonflexe |
| `reflexe_myotatique` | P2 | — | moelle, synapse, ganglion, neurone_sensitif, motoneurone, neurone_moteur, fuseau, muscle, plaque_motrice, etirement, gauche |
| `ilot_langerhans` | P2 | — | ilot, cellule_beta, cellule_alpha, capillaire, bord |
| `thyroide` | P2 | — | isthme, lobe_droit, lobe_gauche, trachee, larynx |
| `spirogramme` | P2 | — | origine, axe_temps, axe_volume, volume_courant, vri, vre, volume_residuel, inspiration_max, expiration_max |
| `courbe_dose_effet` | P3 | courbes : une, deux | origine, axe_dose, axe_effet, emax, ce50, demi_effet, point_ce50, decalee |
| `courbe_michaelis` | P3 | — | origine, axe_substrat, axe_vitesse, vmax, km, demi_vmax, point_km |
| `courbe_pression_arterielle` | P3 | n (1 à 4) | origine, axe_temps, axe_pression, systolique, diastolique, pic, incisure |
| `reponse_immunitaire` | P2 | — | origine, axe_temps, axe_anticorps, premier_contact, second_contact, reponse_primaire, reponse_secondaire |
| `pompe_na_k` | P2 | — | pompe, sodium, potassium, atp, exterieur, interieur, membrane |
| `ampoule_injectable` | P2 | — | fond, liquide, corps, col, tete |
| `flacon_medicament` | P2 | — | fond, bouchon, etiquette, corps |
| `inhalateur` | P2 | — | bas, cartouche, embout, corps, nuage |
| `otoscope` | P3 | — | pointe, speculum, tete, oculaire, manche |
| `oxymetre` | P3 | — | ecran, doigt, pince, capteur, bas |
| `marteau_reflexe` | P3 | — | bout, manche, tete, pointe, cote |
| `tube_prelevement` | P3 | contenu : sang, centrifuge | fond, bouchon, contenu, plasma, culot |
| `lame_lamelle` | P3 | — | lame, lamelle, echantillon, depoli, bas |

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `gelule` supprimé : même objet, même usage que `gelule` (pictos).
- `thermometre_medical` supprimé : même objet, même usage que `thermometre_medical` (pictos).
- `ampoule` renommé `ampoule_injectable` : objet ou usage différent de l'ampoule d'idée `ampoule` (pictos).
- `seringue` renommé `seringue_graduee` : objet ou usage différent de picto `seringue` (pictos).
- `synapse` renommé `synapse_med` : objet ou usage différent de `synapse` (svt).
- `anticorps` renommé `anticorps_med` : objet ou usage différent de `anticorps` (svt).
- `estomac` renommé `estomac_med` : objet ou usage différent de `estomac` (svt).
- `enzyme_substrat` renommé `enzyme_substrat_med` : objet ou usage différent de `enzyme_substrat` (svt).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `comprime` (rond vu de trois quarts avec son épaisseur (sécable et ovale inchangés)).
- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `hematie` → `globule_rouge` (svt), `leucocyte` → `globule_blanc` (svt), `neurone_myelinise` → `neurone_biologique` (svt), `synapse_med` → `synapse` (svt), `enzyme_substrat_med` → `enzyme_substrat` (svt), `anticorps_med` → `anticorps` (svt).
- Alias : 24 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
