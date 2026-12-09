# Symboles : commerce, gestion, finance (école de commerce, BTS, BUT GEA-TC)

Fichier : `api/app/scenario/symbols/commerce.json` (domaine `commerce-gestion`), branche `lib-commerce`. Aperçu : page `/dev/symboles`. Tous les dessins sont originaux (`source: Griboard`), sans logo ni marque réelle, sans texte dans le dessin : les titres s'écrivent en textes ancrés aux points d'accroche.

Conventions :
- **Cases** (SWOT, BCG, Porter, PESTEL, 4P / 7P, bilan, compte de résultat, entonnoir, persona) : le point qui porte le nom de la case est juste sous son bord haut → titre avec `near: "<id>.<case>", side: "below", gap: 4` (et un chevauchement déclaré avec le symbole).
- **Nombre d'étapes variable** (`entonnoir`, `parcours_client`, `echeancier`) : les points au-delà de `n` retombent sur la dernière étape.
- Au plus 12 points d'accroche par symbole (limite du format).
- Réutilisés d'autres fichiers, non redessinés : `lib:camion` (général), `lib:personnage` (client, vendeur) ; usine et magasin viennent de la conversation « Maths, informatique, économie ».

## Lot 1 (P1 surtout) ✅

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
| `entonnoir` | P1 | n | e1, e2, e3, e4, e5, e6, d1, d2, d3, d4, d5, d6 |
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
| `contrat` | P1 | — | bas, haut, centre, signature, droite, gauche |
| `facture` | P1 | — | bas, haut, centre, total, droite, gauche |
| `caisse_enregistreuse` | P1 | — | sol, ecran, tiroir, haut |
| `carte_bancaire` | P1 | — | centre, haut, bas, puce, gauche, droite |
| `graphique_barres` | P1 | — | origine, haut, droite, centre |
| `graphique_secteurs` | P1 | — | centre, haut, bas, gauche, droite, part1, bord1, part2, bord2, part3, bord3 |
