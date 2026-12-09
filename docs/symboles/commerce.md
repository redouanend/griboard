# Symboles : commerce, gestion, finance (école de commerce, BTS, BUT GEA-TC)

Fichier : `api/app/scenario/symbols/commerce.json` (domaine `commerce-gestion`), branche `lib-commerce`, tests `api/tests/test_symbols_commerce.py`. Aperçu : page `/dev/symboles`. Tous les dessins sont originaux (`source: Griboard`), sans logo ni marque réelle, sans texte dans le dessin : les titres s'écrivent en textes ancrés aux points d'accroche.

Conventions :
- **Cases** (SWOT, BCG, Ansoff, Porter, PESTEL, 4P / 7P, canvas, bilan, compte de résultat, entonnoir, persona…) : le point qui porte le nom de la case est juste sous son bord haut → titre avec `near: "<id>.<case>", side: "below", gap: 4` (et un chevauchement déclaré avec le symbole).
- **Nombre d'étapes variable** (`entonnoir_conversion`, `parcours_client`, `echeancier`, `gantt`, `cycle_etapes`) : les points au-delà de `n` retombent sur la dernière étape.
- Au plus 12 points d'accroche par symbole (limite du format).
- Réutilisés d'autres fichiers, non redessinés : `lib:camion` (général), `lib:personnage` (client, vendeur, salarié) ; usine, magasin, pièce, billet, banque, marché, IS-LM, AD-AS, circuit économique et indices base 100 relèvent de la conversation « Maths, informatique, économie ».

## Lot 1 : cadres de stratégie et de marketing, finance, organisation ✅

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `swot` | P1 | w, h | forces, faiblesses, opportunites, menaces, interne, externe, positif, negatif, centre, haut, bas |
| `matrice_bcg` | P1 | w, h | vedette, dilemme, vache_a_lait, poids_mort, c_vedette, c_dilemme, c_vache_a_lait, c_poids_mort, axe_croissance, axe_part |
| `bcg_vedette` | P1 | — | centre, haut, bas |
| `bcg_vache_a_lait` | P1 | — | centre, haut, bas |
| `bcg_dilemme` | P1 | — | centre, haut, bas |
| `bcg_poids_mort` | P1 | — | base, haut, centre |
| `bulle_bcg` | P2 | r | centre, haut, bas, gauche, droite |
| `porter_5_forces` | P1 | — | rivalite, entrants, substituts, fournisseurs, clients, f_entrants, f_substituts, f_fournisseurs, f_clients, centre |
| `chaine_valeur` | P1 | — | s1, s2, s3, s4, p1, p2, p3, p4, p5, marge, bas, pointe |
| `pestel` | P1 | — | politique, economique, socioculturel, technologique, ecologique, legal, centre, haut, bas |
| `mix_4p` | P1 | — | cible, centre, produit, prix, communication, distribution |
| `mix_7p` | P2 | — | cible, centre, produit, prix, distribution, communication, personnel, processus, preuve |
| `entonnoir_conversion` | P1 | n | e1, e2, e3, e4, e5, e6, d1, d2, d3, d4, d5, d6 |
| `cycle_vie_produit` | P1 | courbes | origine, axe_temps, axe_ventes, lancement, croissance, maturite, declin, ventes, sommet, profits |
| `persona` | P1 | style | nom, champ1, champ2, champ3, portrait, haut, bas, gauche, droite |
| `parcours_client` | P1 | n, L | e1, e2, e3, e4, e5, e6, e7, debut, fin |
| `bilan` | P1 | a1, a2, a3, p1, p2, p3 | actif, passif, a1, a2, a3, p1, p2, p3, bas_actif, bas_passif, gauche, droite |
| `compte_resultat` | P1 | c, r, resultat | charges, produits, c, p, resultat, bas |
| `compte_en_t` | P1 | w, h | titre, debit, credit, solde_debit, solde_credit, bas |
| `echeancier` | P1 | n, pas | t0, t1, t2, t3, t4, t5, t6, t7, t8, t9, t10, fin |
| `flux_tresorerie` | P1 | L, sens | pied, pointe, milieu |
| `seuil_rentabilite` | P1 | — | origine, axe_x, axe_y, seuil, q_seuil, ca, ct, cf, perte, benefice |
| `offre_demande` | P1 | offre, demande | axe_quantite, axe_prix, equilibre, prix, quantite, offre, demande, offre2, demande2, equilibre2, prix2, quantite2 |
| `interets_composes` | P1 | n, t | debut, fin, axe, origine |
| `case_organigramme` | P1 | w, h | centre, haut, bas, gauche, droite, titre |
| `lien_hierarchique` | P1 | dx, dy | haut, coude, bas |
| `entrepot` | P1 | — | sol, haut, porte, gauche, droite |
| `colis` | P1 | — | sol, haut, centre |
| `bureau` | P1 | — | sol, plateau, ecran, place |
| `reunion` | P1 | — | centre, haut, bas, gauche, droite |
| `poignee_de_main` | P1 | — | centre, haut, bas, gauche, droite |
| `facture` | P1 | — | bas, haut, centre, total, droite, gauche |
| `caisse_enregistreuse` | P1 | — | sol, ecran, tiroir, haut |
| `graphique_barres` | P1 | — | origine, haut, droite, centre |
| `graphique_secteurs` | P1 | — | centre, haut, bas, gauche, droite, part1, bord1, part2, bord2, part3, bord3 |

## Lot 2 : outils de gestion, finance et économie d'entreprise, logistique, point de vente ✅

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `maslow` | P2 | — | n1, l1, n2, l2, n3, l3, n4, l4, n5, l5, sommet, base |
| `ishikawa` | P2 | — | effet, queue, c1, c4, c2, c5, c3, c6 |
| `gantt` | P2 | n | t1, t2, t3, t4, t5, t6, t7, t8, debut, fin, bas |
| `pert_noeud` | P2 | — | numero, tot, tard, centre, gauche, droite, haut, bas |
| `mpm_tache` | P2 | — | nom, tot, tard, centre, gauche, droite, haut, bas |
| `matrice_ansoff` | P2 | — | penetration, dev_produits, dev_marches, diversification, col1, col2, ligne1, ligne2, axe_x, axe_y, centre |
| `matrice_eisenhower` | P3 | — | faire, planifier, deleguer, eliminer, col1, col2, ligne1, ligne2, axe_x, axe_y, centre |
| `cible_marketing` | P2 | — | centre, anneau1, anneau2, anneau3, haut, bas |
| `carte_positionnement` | P2 | w, h | haut, bas, gauche, droite, q1, q2, q3, q4, centre |
| `megaphone` | P2 | — | centre, bouche, droite, gauche |
| `panier_achat` | P2 | — | fond, haut, centre |
| `chariot_courses` | P2 | — | sol, poignee, panier |
| `etiquette_prix` | P2 | — | trou, prix, ficelle |
| `ticket_caisse` | P2 | — | haut, total, centre, bas, droite |
| `terminal_paiement` | P2 | — | bas, ecran, carte, centre, droite |
| `code_barres` | P2 | — | bas, haut, centre, gauche, droite |
| `frng_bfr` | P2 | frng, bfr | frng, bfr, tresorerie, pied_frng, pied_bfr, pied_tresorerie, fin |
| `courbes_couts` | P2 | — | origine, axe_q, axe_cout, cm, cvm, cmg, min_cm, min_cvm |
| `lorenz` | P2 | — | origine, egalite, courbe, aire, coin, axe_x, axe_y |
| `graphique_courbe` | P2 | — | origine, debut, fin, haut, droite |
| `cascade_tresorerie` | P2 | — | b1, b2, b3, b4, b5, base, fin |
| `palette` | P2 | — | sol, dessus, gauche, droite |
| `chariot_elevateur` | P2 | h | sol, fourche, haut, droite |
| `rayonnage` | P2 | — | sol, haut, gauche, droite |
| `calculatrice` | P2 | — | bas, haut, ecran, centre |
| `tampon` | P3 | — | bas, haut, centre |
| `fleche_processus` | P2 | w, h | centre, titre, gauche, droite, haut, bas |
| `matrice_mckinsey` | P3 | — | c11, c12, c13, c21, c22, c23, c31, c32, c33, axe_attrait, axe_atouts, centre |
| `roue_deming` | P3 | — | plan, do, check, act, centre, haut, bas |

## Lot 3 : canvas, processus BPMN, marchés financiers, stocks, pictogrammes ✅

| Symbole | Prio | Paramètres | Points d'accroche |
|---|---|---|---|
| `business_model_canvas` | P2 | — | partenaires, activites, ressources, proposition, relations, canaux, segments, couts, revenus, bas |
| `strategies_generiques` | P2 | — | domination, differenciation, focalisation_couts, focalisation_diff, col1, col2, ligne1, ligne2, axe_x, axe_y, centre |
| `cycle_etapes` | P2 | n | e1, e2, e3, e4, e5, e6, centre |
| `pareto` | P2 | — | origine, axe_y, droite, seuil_80, courbe, b1 |
| `bpmn_debut` | P2 | — | centre, gauche, droite, haut, bas |
| `bpmn_fin` | P2 | — | centre, gauche, droite, haut, bas |
| `bpmn_porte` | P2 | type | centre, gauche, droite, haut, bas |
| `matrice_kraljic` | P3 | — | leviers, strategiques, simples, critiques, axe_enjeu, axe_risque, centre |
| `matrice_risques` | P3 | — | c11, c12, c13, c21, c22, c23, c31, c32, c33, axe_proba, axe_impact, centre |
| `courbe_experience` | P3 | — | origine, axe_y, axe_x, debut, fin |
| `payoff_option` | P3 | type, position | origine, axe_cours, axe_gain, strike, point_mort, prime, fin |
| `frontiere_efficiente` | P3 | — | origine, axe_risque, axe_rendement, min_variance, efficiente, inefficiente |
| `courbe_taux` | P3 | forme | origine, axe_taux, axe_maturite, debut, fin |
| `jauge` | P2 | valeur | centre, pointe, gauche, droite, haut |
| `cv` | P2 | — | bas, haut, centre, photo, droite, gauche |
| `porte_conteneurs` | P2 | — | flottaison, pont, haut, avant, arriere |
| `qr_code` | P3 | — | centre, haut, bas, gauche, droite |
| `pourcentage` | P2 | — | centre, haut, bas, gauche, droite |
| `gestion_stock` | P2 | — | origine, axe_temps, axe_stock, stock_max, stock_securite, point_commande, livraison, commande |
| `decomposition_prix` | P2 | ca, m, tva | pied, cout, marge, tva, ht, ttc |
| `tableau_bord` | P3 | — | bas, haut, centre, gauche, droite |

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `mallette` supprimé : même objet, même usage que `mallette` (pictos).
- `carte_bancaire` supprimé : même objet, même usage que `carte_bancaire` (pictos).
- `conteneur` supprimé : même objet, même usage que `conteneur` (maths-info-eco (`conteneur_maritime`)).
- `contrat` supprimé : même objet, même usage que `contrat` (maths-info-eco).
- `chandelier` supprimé : même objet, même usage que `chandelier` (maths-info-eco).
- `entonnoir` renommé `entonnoir_conversion` : objet ou usage différent de `entonnoir` (chimie, labo).
- `cible` renommé `cible_marketing` : objet ou usage différent de picto `cible` (pictos, objectif).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `code_barres` (barres droites (`path`), barres de garde plus longues) ; `qr_code` (trois repères nets, modules sur une grille de 4 px).
- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `chariot_courses` → `chariot` (pictos), `panier_achat` → `panier` (pictos), `cible_marketing` → `cible` (pictos), `graphique_secteurs` → `camembert` (maths-info-eco), `graphique_courbe` → `graphique_tendance` (maths-info-eco).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `poignee_de_main` ← `poignee_main`.
- Alias : 11 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
