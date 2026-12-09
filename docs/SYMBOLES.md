# Bibliothèque de symboles, par domaine

**Inventaire complet et priorisé par domaine : `docs/recherche/symboles-par-domaine.md`** (recherche du 29/11/2026). Le détail de chaque domaine (paramètres, accroches, choix de dessin) est dans `docs/symboles/<domaine>.md` ; ce fichier en est le résumé (mis à jour en L3, 09/12/2026).

Trois couches : la bibliothèque intégrée (`lib:…`), les symboles définis par le scénario (`header.symbols`) quand il en manque un, et le dessin libre. Aperçu : page `/dev/symboles` (points d'accroche en rouge). Format : `docs/SCENARIO.md`, « Symboles ».

Fichiers : `api/app/scenario/symbols/<domaine>.json` (nom du fichier = domaine). **Base du prompt** (toujours envoyée) : `general`, `genie-civil` et la règle des `pictos` (`lib:<mot>`) ; les autres domaines ne sont envoyés qu'aux leçons de leur matière (`api/app/generation/domains.py`, L1). Un nom `lib:` est unique dans toute la bibliothèque (L2 : `pictos` garde les siens, puis l'ordre de fusion des bibliothèques).

## Résumé

| Domaine | Symboles |
|---|---|
| general | 10 |
| genie-civil | 23 |
| pictos | 227 |
| physique | 51 |
| chimie | 59 |
| svt | 50 |
| mecanique-si | 53 |
| electricite | 80 |
| informatique | 85 |
| maths-info-eco | 48 |
| commerce | 80 |
| humanites | 81 |
| medecine | 63 |
| **total** | **910** |

## Revue visuelle et nettoyage (L3, 09/12/2026)

D'après `docs/revue/symboles-L2.md` (revue du 09/12 : 6 à refaire, 43 à retoucher, 30 doublons visuels). Avant / après : `docs/retours/L3/`.

- **Refaits** (noms, paramètres et accroches gardés ; positions parfois déplacées) : `lignes_champ_aimant` (les lignes sortent du pôle nord et rentrent par le sud, flèches du N vers le S à l'extérieur, une ligne dans l'axe), `oeil` (coupe de profil : globe, cornée, iris, cristallin, rétine, nerf optique), `distributeur` (cases de 40 px, flèches fines à petites pointes, bobine et ressort hors des cases), `pitot` (double paroi, prises statiques, flèches d'écoulement), `muscle` (bras fléchi, biceps, poing), `silence` (soupir lisible ; pause et demi-pause avec un bout de ligne de portée).
- **Retouchés** (43) : voir la section « Revue L3 » de chaque `docs/symboles/<domaine>.md` ; `moment` (genie-civil) : pointe en V tangente à l’arc. Nouveau picto `hamburger` (l'ancien dessin de `sandwich`, qui devient un sandwich baguette).
- **Moteur** : un morceau de trait (entre deux coins) de moins de 24 px est tracé droit, sans tremblé ni dépassement (`SHORT_RUN`, `web/src/lib/board/rough.ts`) : « − » droits, petites pointes de flèches nettes. Les traits plus longs sont identiques au pixel près (mêmes tirages aléatoires).
- **Doublons visuels** : 29 symboles retirés, leur nom devient un nom de l'ancien symbole gardé (ordre : pictos, physique, chimie, svt, mécanique-si, électricité, informatique, maths-info-eco, commerce, humanités, médecine). Champ `compat` du symbole gardé, jamais envoyé au modèle : `noms` (anciens noms et leurs mots, résolus avant les alias), `anchors` (par ancien nom : ses accroches, placées sur le dessin gardé ; un `lib:<ancien nom>` garde exactement ses anciennes accroches), `params` (ancien paramètre → nouveaux : `balance_commerciale` `etat`, `enzyme_substrat` `complexe`). Les quatre symboles de médecine plus riches donnent leur dessin et leurs paramètres au symbole SVT : `globule_rouge` (`vue`), `globule_blanc` (`type`), `anticorps` (`antigene`), `enzyme_substrat` (`etat`).
- **Alias** : dans un même domaine (et dans la base `general` + `genie-civil` + `pictos`), un mot ne vise qu'un symbole ; un alias égal au nom d'un autre symbole est retiré (le nom gagne toujours). 360 alias retirés sur 292 symboles ; gardé sur le symbole dont le nom correspond au mot, sinon le picto, sinon celui qui le cite le plus tôt. Test : `api/tests/test_l3_symboles.py`. Un mot peut encore viser deux domaines différents (155 mots, ex. « prix ») : la résolution reste globale (le premier rang l'emporte).

| Retiré | Gardé | | Retiré | Gardé |
|---|---|---|---|---|
| `thermometre` | `thermometre_labo` | | `balance_commerciale` | `balance_plateaux` |
| `point_prelevement` | `noeud_elec` | | `balance_justice` | `balance_plateaux` |
| `noeud_arbre` | `etat_automate` | | `panier_achat` | `panier` |
| `connecteur_iso` | `etat_automate` | | `cible_marketing` | `cible` |
| `commit_git` | `etat_automate` | | `graphique_secteurs` | `camembert` |
| `etat_initial` | `noeud_elec` | | `graphique_courbe` | `graphique_tendance` |
| `smartphone` | `telephone` | | `poignee_main` | `poignee_de_main` |
| `satellite` | `satellite_artificiel` | | `desert` | `dunes` |
| `disque_dur` | `disque` | | `hematie` | `globule_rouge` |
| `terminal` | `ecran_terminal` | | `leucocyte` | `globule_blanc` |
| `fenetre_navigateur` | `navigateur_web` | | `neurone_myelinise` | `neurone_biologique` |
| `regle_graduee` | `regle` | | `synapse_med` | `synapse` |
| `fichier` | `document` | | `enzyme_substrat_med` | `enzyme_substrat` |
| `caddie` | `chariot` | | `anticorps_med` | `anticorps` |
| `chariot_courses` | `chariot` | |   |   |

## general

Fichier `general.json` (domaine `general`).

| Nombre | Noms |
|---|---|
| 10 | `robinet`, `filet_eau`, `recipient`, `fleche_force`, `repere_sol`, `voiture`, `camion`, `soleil`, `nuage`, `personnage` |

## genie-civil

Fichier `genie-civil.json` (domaine `genie-civil-mecanique`).

| Nombre | Noms |
|---|---|
| 23 | `appui_simple`, `appui_rouleaux`, `articulation`, `encastrement`, `appui_elastique`, `charge_ponctuelle`, `charge_repartie`, `charge_triangulaire`, `moment`, `poutre`, `poutre_treillis`, `noeud`, `cable`, `tirant`, `sol`, `mur`, `ressort`, `amortisseur`, `masse`, `poulie`, `plan_incline`, `roue`, `levier` |

## pictos

Fichier `pictos.json` (domaine `pictos`). Détail : `docs/symboles/pictos.md`.

| Nombre | Noms |
|---|---|
| 227 | `maison`, `ecole`, `hopital`, `magasin`, `velo`, `bus`, `train`, `avion`, `bateau`, `arbre`, `fleur`, `montagne`, `mer`, `lune`, `pluie`, `flocon`, `goutte`, `feu`, `chien`, `chat`, `oiseau`, `poisson`, `vache`, `cheval`, `abeille`, `telephone`, `ordinateur`, `livre`, `horloge`, `sac`, `cle`, `lampe_chevet`, `lit`, `table`, `chaise`, `piece`, `billet`, `pomme`, `pain`, `gateau`, `emotion`, `ampoule`, `point_interrogation`, `point_exclamation`, `coche`, `croix`, `loupe`, `cible`, `engrenage`, `balance_plateaux`, `coeur_picto`, `cerveau`, `oeil_picto`, `sablier`, `globe`, `cadenas`, `lien`, `cycle`, `escalier`, `de`, `urne`, `carte`, `roue_loterie`, `ballon`, `trophee`, `medaille`, `calendrier`, `enveloppe`, `crayon`, `cadeau`, `etoile`, `eclair`, `arc_en_ciel`, `vent`, `famille`, `banane`, `carotte`, `fromage`, `oeuf`, `lait`, `verre`, `tasse`, `sandwich`, `hamburger`, `viande`, `bol`, `assiette`, `raisin`, `fraise`, `tomate`, `raquette`, `haltere`, `chaussure`, `sifflet`, `podium`, `chronometre`, `natation`, `gelule`, `seringue`, `thermometre_medical`, `pansement`, `dent`, `masque`, `savon`, `brosse_a_dents`, `pouls`, `mallette`, `marteau`, `cle_plate`, `tracteur`, `chariot`, `document`, `dossier`, `bebe`, `poussette`, `gateau_anniversaire`, `main`, `pied`, `oreille`, `nez`, `bouche`, `os`, `muscle`, `empreinte_digitale`, `lapin`, `cochon`, `mouton`, `poule`, `canard`, `souris`, `lion`, `elephant`, `girafe`, `singe`, `ours`, `serpent`, `tortue`, `grenouille`, `papillon`, `fourmi`, `araignee`, `escargot`, `baleine`, `dauphin`, `pingouin`, `hibou`, `renard`, `loup`, `chevre`, `crabe`, `coccinelle`, `ver_de_terre`, `dinosaure`, `feuille`, `champignon`, `cactus`, `palmier`, `herbe`, `pousse`, `volcan`, `ile`, `dunes`, `plage`, `riviere`, `colline`, `orage`, `brouillard`, `tornade`, `eclaircie`, `etoile_filante`, `planete_picto`, `fusee`, `immeuble`, `mairie`, `musee`, `bibliotheque`, `gare`, `stade`, `restaurant`, `tente`, `pont`, `phare`, `route`, `feu_tricolore`, `sens_interdit`, `banc`, `boite_aux_lettres`, `grange`, `puits`, `moulin`, `lunettes`, `parapluie`, `ciseaux`, `regle`, `cartable`, `tableau_ecole`, `television`, `radio`, `appareil_photo`, `casque_audio`, `montre_bracelet`, `bougie`, `valise`, `ballon_baudruche`, `lampe_torche`, `poubelle`, `refrigerateur`, `casserole`, `porte`, `fenetre`, `carte_bancaire`, `panier`, `tshirt`, `moto`, `helicoptere`, `camion_pompiers`, `trottinette`, `sous_marin`, `montgolfiere`, `paquebot`, `tournevis`, `scie`, `pelle`, `arrosoir`, `pinceau`, `seau`, `echelle` |

## physique

Fichier `physique.json` (domaine `physique`). Détail : `docs/symboles/sciences.md`.

| Nombre | Noms |
|---|---|
| 51 | `lentille_convergente`, `lentille_divergente`, `miroir_plan`, `miroir_spherique`, `prisme`, `rayon_lumineux`, `source_lumineuse`, `laser`, `ecran_optique`, `oeil`, `fibre_optique`, `diapason`, `haut_parleur`, `microphone`, `aimant_droit`, `aimant_u`, `vecteur_sortant`, `vecteur_entrant`, `solenoide`, `spire`, `atome`, `noyau_atomique`, `niveaux_energie`, `photon`, `dioptre_plan`, `fente_diffraction`, `fentes_young`, `reseau_diffraction`, `polariseur`, `onde_sinusoidale`, `corde_vibrante`, `vibreur`, `cuve_ondes`, `onde_plane`, `spectre_continu`, `spectre_emission`, `spectre_absorption`, `lampe_spectrale`, `prisme_dispersion`, `charge_electrique`, `lignes_champ_charge`, `champ_uniforme`, `lignes_champ_aimant`, `boussole`, `rails_laplace`, `orbite_elliptique`, `satellite_artificiel`, `lunette_astronomique`, `desintegration`, `electron`, `lunette_afocale` |

## chimie

Fichier `chimie.json` (domaine `chimie`). Détail : `docs/symboles/sciences.md`.

| Nombre | Noms |
|---|---|
| 59 | `becher`, `erlenmeyer`, `fiole_jaugee`, `eprouvette_graduee`, `burette`, `pipette_jaugee`, `ballon_fond_rond`, `tube_essai`, `refrigerant`, `ampoule_decanter`, `bec_bunsen`, `agitateur_magnetique`, `barreau_aimante`, `ph_metre`, `sonde_ph`, `balance_labo`, `potence_labo`, `chauffe_ballon`, `entonnoir`, `sgh01_explosif`, `sgh02_inflammable`, `sgh03_comburant`, `sgh04_gaz_sous_pression`, `sgh05_corrosif`, `sgh06_toxique`, `sgh07_nocif`, `sgh08_danger_sante`, `sgh09_environnement`, `thermometre_labo`, `fiole_a_vide`, `entonnoir_buchner`, `verre_de_montre`, `cristallisoir`, `bain_glace`, `spatule`, `coupelle_pesee`, `dean_stark`, `colonne_vigreux`, `tete_distillation`, `allonge_coudee`, `support_elevateur`, `flacon_compte_gouttes`, `pissette`, `pipette_pasteur`, `poire_aspiration`, `plaque_ccm`, `cuve_ccm`, `lampe_uv`, `conductimetre`, `cellule_conductimetrique`, `pont_salin`, `lame_metallique`, `pile_electrochimique`, `electrolyseur`, `lunettes_protection`, `gants_protection`, `hotte`, `flacon_reactif`, `baguette_verre` |

## svt

Fichier `svt.json` (domaine `svt`). Détail : `docs/symboles/sciences.md`.

| Nombre | Noms |
|---|---|
| 50 | `cellule_animale`, `cellule_vegetale`, `noyau_cellule`, `mitochondrie`, `adn`, `chromosome`, `neurone_biologique`, `globule_rouge`, `chloroplaste`, `stomate`, `synapse`, `anticorps`, `coeur_schema`, `poumons`, `plante`, `feuille_plante`, `racine_plante`, `bacterie`, `virus`, `boite_petri`, `couches_geologiques`, `volcan_coupe`, `rein`, `cerveau_anatomie`, `estomac`, `villosite_intestinale`, `alveoles_pulmonaires`, `vaisseau_sanguin`, `globule_blanc`, `lymphocyte`, `plaquettes_sanguines`, `spermatozoide`, `ovocyte`, `membrane_plasmique`, `arnm`, `ribosome_traduction`, `enzyme_substrat`, `graine`, `fleur_coupe`, `grain_pollen`, `levure`, `bacteriophage`, `champignon_coupe`, `faille_normale`, `faille_inverse`, `pli`, `structure_terre`, `subduction`, `dorsale`, `seisme` |

## mecanique-si

Fichier `mecanique-si.json` (domaine `mecanique-si`). Détail : `docs/symboles/mecanique-si.md`.

| Nombre | Noms |
|---|---|
| 53 | `liaison_pivot`, `liaison_pivot_glissant`, `liaison_glissiere`, `liaison_helicoidale`, `liaison_rotule`, `liaison_spherique_doigt`, `liaison_appui_plan`, `liaison_lineaire_annulaire`, `liaison_lineaire_rectiligne`, `liaison_ponctuelle`, `liaison_encastrement`, `surface_libre`, `reservoir`, `conduite`, `venturi`, `manometre_u`, `pompe`, `compresseur`, `turbine`, `detendeur`, `vanne`, `echangeur`, `echangeur_tubes`, `chaudiere`, `piston_cylindre`, `gaz_boite`, `source_chaude`, `source_froide`, `roue_dentee`, `engrenage_cinematique`, `roue_vis`, `pignon_cremaillere`, `poulie_courroie`, `came`, `bielle_manivelle`, `verin`, `moteur`, `pendule`, `palan`, `clapet`, `tuyere`, `pitot`, `ventilateur`, `eolienne`, `repere_2d`, `changement_base`, `engrenage_conique`, `cardan`, `distributeur`, `etape_grafcet`, `transition_grafcet`, `turboreacteur`, `tour_refroidissement` |

## electricite

Fichier `electricite.json` (domaine `electricite`). Détail : `docs/symboles/electricite.md`.

| Nombre | Noms |
|---|---|
| 80 | `fil_elec`, `noeud_elec`, `croisement_fils`, `borne_elec`, `masse_elec`, `terre_elec`, `rail_vcc`, `fleche_tension`, `fleche_courant`, `source_tension`, `source_courant`, `source_alternative`, `pile_elec`, `resistance`, `resistance_variable`, `potentiometre`, `condensateur`, `condensateur_polarise`, `bobine`, `fusible`, `interrupteur`, `bouton_poussoir`, `lampe_elec`, `diode`, `led`, `photodiode`, `zener`, `voltmetre`, `amperemetre`, `ohmmetre`, `oscilloscope`, `ali`, `bloc_transfert`, `sommateur`, `transistor_npn`, `transistor_pnp`, `mosfet_n`, `mosfet_p`, `thyristor`, `relais`, `disjoncteur`, `sectionneur`, `contacteur`, `moteur_elec`, `generateur_elec`, `transformateur`, `source_tension_commandee`, `source_courant_commandee`, `antenne`, `porte_et`, `porte_non_et`, `porte_ou`, `porte_non_ou`, `porte_ou_exclusif`, `porte_non`, `bascule_rs`, `bascule_d`, `bascule_jk`, `bascule_t`, `photoresistance`, `thermistance`, `diode_schottky`, `pont_graetz`, `relais_thermique`, `hacheur`, `onduleur`, `redresseur`, `can`, `cna`, `igbt`, `triac`, `diac`, `phototransistor`, `optocoupleur`, `quartz`, `cable_blinde`, `conducteurs_multiples`, `haut_parleur_circuit`, `microphone_circuit`, `buzzer` |

## informatique

Fichier `informatique.json` (domaine `informatique`). Détail : `docs/symboles/informatique.md`.

| Nombre | Noms |
|---|---|
| 85 | `switch_reseau`, `pare_feu`, `modem`, `point_acces_wifi`, `antenne_relais`, `cable_reseau`, `paquet`, `trame`, `pile_osi`, `pile_tcpip`, `etiquette_ip`, `topologie_etoile`, `topologie_bus`, `topologie_anneau`, `topologie_maillee`, `cases_memoire`, `pointeur`, `noeud_liste`, `pile_donnees`, `file_donnees`, `table_hachage`, `processus`, `thread`, `cpu`, `disque`, `conteneur`, `machine_virtuelle`, `repartiteur_charge`, `file_messages`, `interface_api`, `microservice`, `pipeline_cicd`, `depot_git`, `cluster`, `classe_uml`, `acteur_uml`, `cas_utilisation`, `systeme_uml`, `etat_uml`, `etat_final`, `decision_uml`, `barre_synchro`, `lien_uml`, `ligne_de_vie`, `note_uml`, `paquetage_uml`, `entite_er`, `association_er`, `attribut_er`, `sous_programme`, `cle_chiffrement`, `certificat`, `attaque`, `hamecon`, `bouclier`, `bogue`, `mot_de_passe`, `barrette_ram`, `ecran_terminal`, `liaison_sans_fil`, `echange_requete`, `signal_numerique`, `tas_tableau`, `grille_2d`, `noeud_double`, `etat_automate`, `boucle_automate`, `von_neumann`, `pile_couches`, `zone_reseau`, `baie_serveurs`, `tunnel_vpn`, `navigateur_web`, `bucket_stockage`, `pod`, `port_rj45`, `interblocage`, `memoire_cache`, `ddos`, `clavier`, `souris_ordinateur`, `cle_usb`, `activation_uml`, `fragment_uml`, `composant_uml` |

## maths-info-eco

Fichier `maths-info-eco.json` (domaine `maths-info-eco`). Détail : `docs/symboles/maths-info-eco.md`.

| Nombre | Noms |
|---|---|
| 48 | `angle_droit`, `codage_egal`, `arc_angle`, `cube`, `pave`, `cylindre`, `cone`, `sphere`, `pyramide`, `prisme_droit`, `piece_pile_face`, `fourche_proba`, `neurone_artificiel`, `couche_reseau`, `ordinateur_bureau`, `serveur`, `base_donnees`, `nuage_informatique`, `routeur`, `usine`, `banque`, `menage`, `etat`, `entreprise`, `graphique_tendance`, `pieces_monnaie`, `compas`, `rapporteur`, `equerre`, `robot`, `puce`, `tableau_pixels`, `filtre_convolution`, `marche`, `contrat`, `venn`, `croix_point`, `codage_parallele`, `commutateur`, `wifi`, `cartes_caracteristiques`, `vecteur_colonne`, `tirelire`, `sac_argent`, `porte_monnaie`, `chandelier`, `conteneur_maritime`, `camembert` |

## commerce

Fichier `commerce.json` (domaine `commerce-gestion`). Détail : `docs/symboles/commerce.md`.

| Nombre | Noms |
|---|---|
| 80 | `swot`, `matrice_bcg`, `bcg_vedette`, `bcg_vache_a_lait`, `bcg_dilemme`, `bcg_poids_mort`, `bulle_bcg`, `porter_5_forces`, `chaine_valeur`, `pestel`, `mix_4p`, `mix_7p`, `entonnoir_conversion`, `cycle_vie_produit`, `persona`, `parcours_client`, `bilan`, `compte_resultat`, `compte_en_t`, `echeancier`, `flux_tresorerie`, `seuil_rentabilite`, `offre_demande`, `interets_composes`, `case_organigramme`, `lien_hierarchique`, `entrepot`, `colis`, `bureau`, `reunion`, `poignee_de_main`, `facture`, `caisse_enregistreuse`, `graphique_barres`, `maslow`, `ishikawa`, `gantt`, `pert_noeud`, `mpm_tache`, `matrice_ansoff`, `matrice_eisenhower`, `carte_positionnement`, `megaphone`, `etiquette_prix`, `ticket_caisse`, `terminal_paiement`, `code_barres`, `frng_bfr`, `courbes_couts`, `lorenz`, `cascade_tresorerie`, `palette`, `chariot_elevateur`, `rayonnage`, `calculatrice`, `tampon`, `fleche_processus`, `matrice_mckinsey`, `roue_deming`, `business_model_canvas`, `strategies_generiques`, `cycle_etapes`, `pareto`, `bpmn_debut`, `bpmn_fin`, `bpmn_porte`, `matrice_kraljic`, `matrice_risques`, `courbe_experience`, `payoff_option`, `frontiere_efficiente`, `courbe_taux`, `jauge`, `cv`, `porte_conteneurs`, `qr_code`, `pourcentage`, `gestion_stock`, `decomposition_prix`, `tableau_bord` |

## humanites

Fichier `humanites.json` (domaine `humanites`). Détail : `docs/symboles/humanites.md`.

| Nombre | Noms |
|---|---|
| 81 | `ville`, `figure_ponctuel`, `port`, `aeroport`, `frontiere`, `flux`, `axe`, `front`, `zone`, `rose_des_vents`, `fleche_nord`, `echelle_graphique`, `fleuve`, `foret`, `couronne`, `epee`, `glaive`, `bouclier_ecu`, `parchemin`, `traite`, `urne_vote`, `drapeau`, `epees_croisees`, `colombe`, `chaine_brisee`, `tribunal`, `hemicycle`, `loi`, `bulle_dialogue`, `plume`, `chateau_fort`, `temple_antique`, `eglise`, `mosquee`, `pyramide_egypte`, `navire_voile`, `caravelle`, `canon_ancien`, `usine_xixe`, `train_vapeur`, `avion_ancien`, `char`, `masque_theatre`, `drapeau_pays`, `palette_peintre`, `chevalet`, `portee`, `cle_sol`, `cle_fa`, `ronde`, `blanche`, `noire`, `croche`, `double_croche`, `silence`, `diese`, `bemol`, `becarre`, `explosion`, `bonnet_phrygien`, `barricade`, `tranchee`, `barbeles`, `mur_briques`, `missile`, `galere`, `cathedrale`, `colonne`, `arc_architecture`, `clavier_piano`, `facade_maritime`, `detroit`, `derrick`, `mine`, `parasol`, `epi`, `barrage`, `marteau_juge`, `iceberg`, `encrier`, `main_levee` |

## medecine

Fichier `medecine.json` (domaine `medecine`). Détail : `docs/symboles/medecine.md`.

| Nombre | Noms |
|---|---|
| 63 | `coeur_coupe`, `circulation_double`, `appareil_respiratoire`, `alveole`, `rein_coupe`, `nephron`, `potentiel_action`, `ecg`, `courbe_glycemie`, `membrane_bicouche`, `recepteur_ligand`, `canal_ionique`, `plaquette`, `comprime`, `seringue_graduee`, `perfusion`, `courbe_concentration`, `stethoscope`, `tensiometre`, `microscope`, `vertebre`, `crane`, `squelette`, `oeil_coupe`, `cerveau_lobes`, `oreille_coupe`, `peau_coupe`, `dent_coupe`, `foie`, `estomac_med`, `tube_digestif`, `articulation_synoviale`, `muscle_squelettique`, `fibre_musculaire`, `sarcomere`, `epithelium`, `os_long`, `colonne_vertebrale`, `boucle_regulation`, `cerveau_coupe`, `moelle_coupe`, `vaisseau_coupe`, `appareil_urinaire`, `bassin`, `main_os`, `coeur_externe`, `reflexe_myotatique`, `ilot_langerhans`, `thyroide`, `spirogramme`, `courbe_dose_effet`, `courbe_michaelis`, `courbe_pression_arterielle`, `reponse_immunitaire`, `pompe_na_k`, `ampoule_injectable`, `flacon_medicament`, `inhalateur`, `otoscope`, `oxymetre`, `marteau_reflexe`, `tube_prelevement`, `lame_lamelle` |
