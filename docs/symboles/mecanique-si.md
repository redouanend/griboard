# Bibliothèque de symboles : génie mécanique, SI, énergie et thermodynamique

Fichier : `api/app/scenario/symbols/mecanique-si.json` (domaine `mecanique-si`), branche `lib-mecanique`. Aperçu : page `/dev/symboles`. Format : `docs/SCENARIO.md`, « Symboles ».

**56 symboles**, tous dessins originaux Griboard (licence « Griboard (dessin original) »), redessinés d'après les conventions des cours ; aucune source externe copiée.

Conventions communes :
- trait principal 3, traits secondaires et hachures 2 ; corps creux remplis de blanc, pièces en gris clair, fluides en bleu pâle, gaz en jaune pâle ;
- liaisons : solide 1 en noir, raccordé en `s1` (dessous) ; solide 2 en bleu, raccordé en `s2` (ou `s2_left` / `s2_right` sur un arbre) ; `bati=oui` ajoute le bâti hachuré sous `s1` ; axe horizontal par défaut, `rotate` pour l'orienter ;
- organes de circuit : écoulement de gauche (`in`) à droite (`out`) ;
- pas de texte dans les dessins (le M du moteur fait partie de la norme et est tracé en traits) ;
- pas de paramètre nommé `e` (constante d'Euler pour le parseur d'expressions).

Déjà ailleurs (non refaits) : `ressort`, `amortisseur`, `masse`, `poulie`, `plan_incline`, `roue`, `levier`, `encastrement` (appui de poutre) dans `genie-civil.json`.

## Liaisons normalisées (ISO 3952, en 2D)

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:liaison_pivot` | P1 | pivot, articulation, liaison rotoïde | `vue` (face / bout, défaut face); `bati` (non / oui, défaut non) | `center`, `s1`, `s2_left`, `s2_right` |
| `lib:liaison_pivot_glissant` | P1 | pivot glissant, liaison verrou, cylindrique | `vue` (face / bout, défaut face); `bati` (non / oui, défaut non) | `center`, `s1`, `s2_left`, `s2_right` |
| `lib:liaison_glissiere` | P1 | glissière, liaison prismatique, coulisseau | `vue` (face / bout, défaut face); `bati` (non / oui, défaut non) | `center`, `s1`, `s2_left`, `s2_right` |
| `lib:liaison_helicoidale` | P1 | hélicoïdale, vis-écrou, liaison glissière hélicoïdale | `vue` (face / bout, défaut face); `bati` (non / oui, défaut non) | `center`, `s1`, `s2_left`, `s2_right` |
| `lib:liaison_rotule` | P1 | rotule, sphérique, liaison sphérique | `bati` (non / oui, défaut non) | `center`, `s1`, `s2` |
| `lib:liaison_spherique_doigt` | P1 | sphérique à doigt, rotule à doigt | `bati` (non / oui, défaut non) | `center`, `s1`, `s2`, `finger` |
| `lib:liaison_appui_plan` | P1 | appui plan, liaison plane, plan sur plan | `bati` (non / oui, défaut non) | `contact`, `s1`, `s2`, `left`, `right` |
| `lib:liaison_lineaire_annulaire` | P1 | linéaire annulaire, sphère-cylindre | `vue` (face / bout, défaut face); `bati` (non / oui, défaut non) | `center`, `s1`, `s2` |
| `lib:liaison_lineaire_rectiligne` | P1 | linéaire rectiligne, cylindre-plan | `vue` (cote / face, défaut cote); `bati` (non / oui, défaut non) | `contact`, `s1`, `s2`, `left`, `right` |
| `lib:liaison_ponctuelle` | P1 | ponctuelle, sphère-plan, contact ponctuel | `bati` (non / oui, défaut non) | `contact`, `s1`, `s2`, `left`, `right` |
| `lib:liaison_encastrement` | P1 | liaison encastrement, liaison fixe, liaison complète, soudure | — | `center`, `s1`, `s2` |

## Transmissions et mécanismes

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:roue_dentee` | P2 | roue dentée, pignon, engrenage droit, roue | `r` (16…160, défaut 40); `z` (6…24, défaut 12) | `axle`, `top`, `bottom`, `left`, `right`, `pitch_right` |
| `lib:engrenage_cinematique` | P2 | engrenage, train d'engrenages, roues dentées, réducteur | `r1` (8…200, défaut 30); `r2` (8…200, défaut 50) | `c1`, `c2`, `contact`, `top1`, `top2`, `bottom1`, `bottom2` |
| `lib:roue_vis` | P2 | roue et vis sans fin, vis sans fin, roue à vis | `r` (16…200, défaut 40) | `wheel`, `contact`, `worm_left`, `worm_right`, `top` |
| `lib:pignon_cremaillere` | P2 | pignon-crémaillère, crémaillère, pignon et crémaillère | `L` (80…300, défaut 220) | `pinion`, `contact`, `rack_left`, `rack_right`, `rack_bottom`, `top` |
| `lib:poulie_courroie` | P2 | poulie-courroie, courroie, transmission par courroie, poulies | `r1` (10…80, défaut 28); `r2` (10…80, défaut 46); `a` (170…1000, défaut 170) | `c1`, `c2`, `top`, `bottom`, `left`, `right` |
| `lib:came` | P2 | came, came excentrique, excentrique, poussoir | `r` (12…120, défaut 34); `exc` (0…40, défaut 14); `a` (-360…360, défaut 60) | `pivot`, `contact`, `top`, `cam_center`, `bottom` |
| `lib:bielle_manivelle` | P2 | bielle-manivelle, bielle, manivelle, système bielle-manivelle | `r` (10…100, défaut 40); `l` (110…500, défaut 130); `a` (-360…360, défaut 50) | `o`, `a`, `b`, `piston_right`, `guide_end` |
| `lib:pendule` | P2 | pendule, pendule simple, balancier | `L` (40…600, défaut 140); `a` (-80…80, défaut 25); `r` (4…40, défaut 12); `repere` (oui / non, défaut oui) | `pivot`, `bob`, `mid`, `angle`, `bottom` |
| `lib:palan` | P2 | palan, moufle, palan à deux brins, poulie mobile | `H` (40…500, défaut 110); `r` (10…60, défaut 18) | `ceiling`, `effort`, `load`, `upper`, `lower` |
| `lib:engrenage_conique` | P3 | engrenage conique, renvoi d'angle, couple conique | — | `apex`, `s1`, `s2`, `contact`, `wheel1`, `wheel2` |
| `lib:cardan` | P3 | cardan, joint de cardan, joint universel, croisillon | `a` (-60…60, défaut 25) | `center`, `s1`, `s2`, `top`, `bottom` |

## Actionneurs et automatisme

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:verin` | P2 | vérin, vérin pneumatique, vérin hydraulique, actionneur | `L` (60…600, défaut 140); `s` (0…1, défaut 0.5); `effet` (double / simple, défaut double) | `fond`, `tige`, `port_a`, `port_b`, `piston`, `bottom` |
| `lib:moteur` | P2 | moteur, moteur électrique, actionneur rotatif | — | `center`, `shaft`, `left`, `top`, `bottom` |
| `lib:distributeur` | P3 | distributeur, électrovanne, distributeur 4/2, distributeur 3/2 | `type` (4_2 / 3_2, défaut 4_2) | `p`, `t`, `a`, `b`, `solenoid`, `spring` |
| `lib:etape_grafcet` | P3 | étape, étape GRAFCET, GRAFCET, étape initiale | `initiale` (non / oui, défaut non); `active` (non / oui, défaut non) | `center`, `top`, `bottom`, `action` |
| `lib:transition_grafcet` | P3 | transition, transition GRAFCET, réceptivité | — | `center`, `top`, `bottom`, `receptivity` |

## Repères et vecteurs

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:repere_2d` | P1 | repère, axes, base, repère orthonormé | `L` (20…400, défaut 80); `z` (non / sortant / entrant, défaut non) | `o`, `x`, `y` |
| `lib:changement_base` | P1 | changement de base, figure de calcul, rotation de base, figure plane | `L` (40…400, défaut 100); `t` (5…85, défaut 30) | `o`, `x`, `y`, `x1`, `y1`, `angle` |

## Fluides

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:surface_libre` | P1 | surface libre, niveau d'eau, niveau du liquide | `L` (20…800, défaut 60) | `level`, `left`, `right`, `top` |
| `lib:reservoir` | P1 | réservoir, cuve, bassin, citerne | `w` (40…800, défaut 140); `h` (30…700, défaut 120); `niveau` (0.05…1, défaut 0.7); `ferme` (non / oui, défaut non) | `bottom`, `surface`, `left_top`, `right_top`, `outlet`, `inlet`, `center` |
| `lib:conduite` | P1 | conduite, tuyau, canalisation, tube | `L` (40…1400, défaut 200); `D` (8…200, défaut 30); `fleche` (oui / non, défaut oui) | `in`, `out`, `mid`, `top`, `bottom`, `in_top`, `out_top` |
| `lib:venturi` | P1 | venturi, tube de Venturi, rétrécissement | `L` (80…1200, défaut 260); `D` (20…300, défaut 64); `d` (8…280, défaut 30) | `in`, `out`, `s1`, `s2`, `s1_top`, `s2_top` |
| `lib:manometre_u` | P1 | manomètre en U, tube en U, manomètre différentiel | `h` (60…600, défaut 140); `w` (30…300, défaut 60); `dh` (-100…100, défaut 40) | `bottom`, `left_top`, `right_top`, `level_left`, `level_right` |
| `lib:pompe` | P2 | pompe, pompe hydraulique, circulateur | — | `in`, `out`, `center`, `shaft`, `top` |
| `lib:vanne` | P2 | vanne, robinet-vanne, valve | `etat` (ouverte / fermee, défaut ouverte) | `in`, `out`, `center`, `handle` |
| `lib:clapet` | P2 | clapet anti-retour, clapet, valve anti-retour | — | `in`, `out`, `center`, `top` |
| `lib:tuyere` | P3 | tuyère, tuyère de Laval, convergent-divergent | `L` (80…1000, défaut 240); `D` (20…300, défaut 80); `d` (6…200, défaut 26); `Ds` (20…400, défaut 96); `choc` (non / oui, défaut non) | `in`, `throat`, `out`, `throat_top`, `out_top`, `shock` |
| `lib:pitot` | P2 | tube de Pitot, Pitot, sonde de Pitot | `h` (30…400, défaut 90) | `nose`, `bend`, `top` |

## Machines et énergie

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:compresseur` | P1 | compresseur | — | `in`, `out`, `center`, `top`, `bottom`, `shaft_left`, `shaft_right` |
| `lib:turbine` | P2 | turbine, détente motrice | — | `in`, `out`, `center`, `top`, `bottom`, `shaft_left`, `shaft_right` |
| `lib:detendeur` | P1 | détendeur, vanne de détente, organe de détente | — | `in`, `out`, `center`, `top`, `bottom` |
| `lib:echangeur` | P1 | échangeur, échangeur de chaleur, condenseur, évaporateur, serpentin | — | `a_in`, `a_out`, `b_in`, `b_out`, `center` |
| `lib:echangeur_tubes` | P2 | échangeur co-courant, échangeur contre-courant, échangeur tubulaire, tube dans tube | `sens` (co_courant / contre_courant, défaut contre_courant) | `hot_left`, `hot_right`, `cold_left`, `cold_right`, `center`, `top`, `bottom` |
| `lib:chaudiere` | P2 | chaudière, générateur de vapeur, bouilleur, foyer | — | `in`, `out`, `bottom`, `top`, `fire` |
| `lib:ventilateur` | P3 | ventilateur, soufflante, hélice | — | `center`, `left`, `right`, `top`, `bottom` |
| `lib:eolienne` | P3 | éolienne, aérogénérateur | `h` (60…600, défaut 150) | `base`, `hub`, `top`, `mast_mid` |
| `lib:turboreacteur` | P3 | turboréacteur, réacteur, moteur d'avion, turbofan | — | `inlet`, `outlet`, `jet`, `top`, `bottom` |
| `lib:tour_refroidissement` | P3 | tour de refroidissement, centrale, centrale thermique, centrale nucléaire, aéroréfrigérant | `h` (40…500, défaut 120) | `base`, `top`, `plume`, `left`, `right` |

## Thermodynamique

| Symbole | Prio | Alias | Paramètres | Accroches |
|---|---|---|---|---|
| `lib:piston_cylindre` | P1 | piston, cylindre, piston et cylindre, seringue, gaz enfermé | `L` (60…800, défaut 160); `D` (24…300, défaut 70); `x` (0.1…0.9, défaut 0.5) | `fond`, `gaz`, `piston`, `tige`, `top`, `bottom` |
| `lib:gaz_boite` | P1 | gaz, gaz en boîte, molécules, agitation thermique, gaz parfait | `w` (50…600, défaut 130); `h` (40…500, défaut 96); `n` (2…15, défaut 12); `fleches` (oui / non, défaut oui) | `bottom`, `center`, `top`, `left`, `right` |
| `lib:thermometre` | P1 | thermomètre, température | `niveau` (0…1, défaut 0.55) | `bulb`, `top`, `level`, `right` |
| `lib:source_chaude` | P1 | source chaude, réservoir chaud, thermostat chaud, foyer chaud | — | `center`, `top`, `bottom`, `left`, `right` |
| `lib:source_froide` | P1 | source froide, réservoir froid, thermostat froid | — | `center`, `top`, `bottom`, `left`, `right` |

## Points à vérifier

- Les normes ISO 3952 et ISO 1219 sont payantes : les formes sont reconstituées d'après les conventions des cours. En vue de bout, pivot et pivot glissant ont le même dessin ; la ponctuelle ressemble à la linéaire rectiligne en vue `face` (d'où `cote` par défaut).
- La glissière est dessinée sur une barre à double trait pour la distinguer du pivot glissant.
- Le prompt du scénario liste aujourd'hui tous les symboles : avec ce domaine il dépasse la limite de 12 000 tokens (décision du chat principal : index du seul domaine de la leçon).

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `vecteur_sortant` supprimé : même objet, même usage que `vecteur_sortant` (physique).
- `vecteur_entrant` supprimé : même objet, même usage que `vecteur_entrant` (physique).
- `engrenage` renommé `engrenage_cinematique` : objet ou usage différent de picto `engrenage` (pictos).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `distributeur` (refait : deux cases de 40 px, flèches fines, bobine et ressort hors des cases) ; `pitot` (refait : double paroi, prises statiques, flèches d'écoulement) ; `liaison_lineaire_rectiligne` (vue face : axe du cylindre (point) et ligne de contact en trait épais, doc précisé).
- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `thermometre` → `thermometre_labo` (chimie).
- Alias : 6 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
