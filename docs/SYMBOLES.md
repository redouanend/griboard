# Bibliothèque de symboles, par domaine

**Inventaire complet et priorisé par domaine : `docs/recherche/symboles-par-domaine.md`** (recherche du 29/11/2026 : sept couches, symboles normalisés, moteurs, bonhomme, pictogrammes, licences, feuille de route). La liste ci-dessous est un résumé ; le rapport fait foi.

Trois couches : la bibliothèque intégrée (`lib:…`), les symboles définis par le scénario (`header.symbols`) quand il en manque un, et le dessin libre. La bibliothèque grandit domaine par domaine ; les symboles que le modèle redessine souvent passent en priorité.

État : ✅ fait · ⏳ plus tard (bloc H)

Fichiers : `api/app/scenario/symbols/genie-civil.json`, `general.json` ; aperçu : page `/dev/symboles` (points d'accroche en rouge). Format : `docs/SCENARIO.md`, « Symboles ».

## ✅ Génie civil et mécanique des structures (S05b)
✅ `appui_simple`, `appui_rouleaux`, `articulation`, `encastrement`, `appui_elastique`, `charge_ponctuelle` (L), `charge_repartie` (L, n, H), `charge_triangulaire` (L, n, H), `moment` (r), `poutre` (L, h), `poutre_treillis` (L, h, n panneaux), `noeud`, `cable` (L, flèche s), `tirant` (L), `sol` (L, hachuré), `mur` (h, e, hachuré). ⏳ fondation.

## ✅ Mécanique (S05b)
✅ `ressort` (L), `amortisseur` (L), `masse` (a), `poulie` (r), `plan_incline` (L, h), `roue` (r), `levier` (L, a : position du pivot). ⏳ pendule, engrenage, vérin.

## ✅ Général (S05b)
✅ `robinet`, `filet_eau` (L), `recipient` (w, h), `fleche_force` (L), `repere_sol`, `voiture`, `camion` (caisse = couleur principale), `soleil`, `nuage`.

## ✅ Bonhomme et accessoires (S05b, complété en S05c)
✅ `personnage` : **age** bebe, enfant, ado, jeune, adulte, age (âgé) ; **sexe** homme, femme (cheveux, robe) ; **posture** debout, marche, assis, montre, court, leve_main, porte (tient une caisse) ; **expression** (10) content, neutre, triste, surpris, en_colere, malade, pensif, parle, rit, fatigue ; **etat** aucun, sain, malade (thermomètre), lunettes, fumeur, eleve (sac à dos) ; **accessoire** (16) aucun, canne, sac, livre, casquette, couronne, casque_soldat, bicorne, chapeau, blouse (médecin), tablier, casque_chantier, toque, sacoche, epee, pancarte. `flip` pour le tourner. Points d'accroche : `feet`, `head_top`, `head`, `hand`, `hand_up`, `waist`, `sign` (centre de la pancarte), utilisables par `from` / `to` et par `near` (`"roi.feet"`).
- **Personnages réels** : bonhomme générique + accessoire d'époque + étiquette du nom (`near: "<id>.feet"`), jamais de portrait (décision).
- **Foules et proportions** : moteurs `crowd` et `icon_array` (`docs/SCENARIO.md`, « Moteurs »).
- ⏳ Autres accessoires (lot suivant) : stéthoscope, mallette, drapeau, micro, cartable.

## ⏳ Électricité et électronique
Pile, générateur, résistance, condensateur, bobine, interrupteur, lampe, diode, LED, transistor, ampèremètre, voltmètre, masse, fil et nœud, transformateur, moteur, porte logique (ET, OU, NON).

## ⏳ Physique (ondes, optique, thermo)
Lentille convergente et divergente, miroir, prisme, rayon lumineux, source, écran, œil, onde, diapason, aimant et lignes de champ, thermomètre, piston et cylindre, gaz en boîte.

## ⏳ Chimie de labo
Bécher, erlenmeyer, burette, pipette, ballon, tube à essai, éprouvette graduée, entonnoir, agitateur, bec Bunsen, balance, flacon, montage de titrage et de distillation.

## ⏳ Chimie moléculaire
Atomes et liaisons (déjà prévus avec le moteur molécules), orbitales, flèches de mécanisme, cycle benzénique, tableau périodique simplifié.

## ⏳ Biologie et santé
Cellule animale et végétale, ADN, neurone, cœur, poumons, rein, organe générique, bactérie, virus, enzyme, membrane, chaîne alimentaire.

## ⏳ Informatique et IA
Neurone artificiel, couche de réseau, ordinateur, serveur, base de données, nuage, flèche de flux, matrice, arbre, graphe et nœud, pile et file, tableau mémoire.

## ⏳ Économie et gestion
Graphique offre-demande (repère prêt), usine, magasin, pièce et billet, banque, ménage, État, flèches de flux.

## ⏳ Histoire et géographie
Carte simplifiée, frise chronologique, château, couronne, épée, bateau, drapeau générique, montagne, fleuve, ville.

## ⏳ Mathématiques
Rapporteur, compas, équerre, angle marqué, codage des longueurs égales, angle droit, solides (cube, cylindre, cône, sphère, pyramide), diagramme de Venn, arbre de probabilités, dé, pièce.

## ⏳ Littérature et langues
Livre, plume, bulle de dialogue, masque de théâtre, schéma actantiel (repère prêt).
