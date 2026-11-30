# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/scenarios`, captures : `web/e2e/captures/recette`)._

**16 scénario(s) sur 16**, **16 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

**Notation de la passe r2 (30/11/2026, correcteur indépendant sur les 48 captures, détail : `NOTES-r2.md`) : moyenne 3,8/5**, sous le seuil de 4 ; 16/16 valides, aucun faux calcul. Reprises : prompt v1 + reprises, ou réécriture avec le prompt v2 (04, 05, 12, 14).

Colonnes de notation (sur 5) remplies par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 0 | 0 | 2353 | 7 | 15 | 3 | k | cinq, sacs | — | [debut](../../web/e2e/captures/recette/recette-01-debut.png) [milieu](../../web/e2e/captures/recette/recette-01-milieu.png) [fin](../../web/e2e/captures/recette/recette-01-fin.png) | 0 | 5 | 4 | 4 | 5 | 4 |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 3642 | 8 | 17 | 3 | t | robinet | — | [debut](../../web/e2e/captures/recette/recette-02-debut.png) [milieu](../../web/e2e/captures/recette/recette-02-milieu.png) [fin](../../web/e2e/captures/recette/recette-02-fin.png) | 0 | 5 | 5 | 3 | 4 | 4 |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | valide | 1 | 0 | 3024 | 8 | 18 | 4 | — | appui_rouleaux, appui_simple, poutre | — | [debut](../../web/e2e/captures/recette/recette-03-debut.png) [milieu](../../web/e2e/captures/recette/recette-03-milieu.png) [fin](../../web/e2e/captures/recette/recette-03-fin.png) | 1 | 5 | 3 | 3 | 4 | 3,5 |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 0 | 0 | 4251 | 9 | 22 | 3 | a | appui_rouleaux, appui_simple, camion, poutre | — | [debut](../../web/e2e/captures/recette/recette-04-debut.png) [milieu](../../web/e2e/captures/recette/recette-04-milieu.png) [fin](../../web/e2e/captures/recette/recette-04-fin.png) | 1 | 5 | 4 | 3 | 4 | 4 |
| 5 | Une bille tombe de 20 m sans frottement : durée… | valide | 0 | 0 | 3922 | 7 | 19 | 3 | t | sol | — | [debut](../../web/e2e/captures/recette/recette-05-debut.png) [milieu](../../web/e2e/captures/recette/recette-05-milieu.png) [fin](../../web/e2e/captures/recette/recette-05-fin.png) | 1 | 5 | 4 | 3 | 4 | 4 |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 1 | 0 | 4029 | 7 | 19 | 3 | t | — | — | [debut](../../web/e2e/captures/recette/recette-06-debut.png) [milieu](../../web/e2e/captures/recette/recette-06-milieu.png) [fin](../../web/e2e/captures/recette/recette-06-fin.png) | 0 | 5 | 4 | 3 | 4 | 3,5 |
| 7 | Équilibrer la combustion du méthane. | valide | 2 | 0 | 4869 | 8 | 23 | 3 | — | ch4, co2, h2o, o2 | table | [debut](../../web/e2e/captures/recette/recette-07-debut.png) [milieu](../../web/e2e/captures/recette/recette-07-milieu.png) [fin](../../web/e2e/captures/recette/recette-07-fin.png) | 0 | 5 | 5 | 4 | 4 | 4,5 |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | valide | 3 | 0 | 5361 | 9 | 26 | 3 | V | burette, recipient | — | [debut](../../web/e2e/captures/recette/recette-08-debut.png) [milieu](../../web/e2e/captures/recette/recette-08-milieu.png) [fin](../../web/e2e/captures/recette/recette-08-fin.png) | 2 | 4 | 5 | 4 | 5 | 4,5 |
| 9 | C'est quoi le gradient descent ? (L3) | valide | 0 | 0 | 3397 | 8 | 22 | 3 | k | — | — | [debut](../../web/e2e/captures/recette/recette-09-debut.png) [milieu](../../web/e2e/captures/recette/recette-09-milieu.png) [fin](../../web/e2e/captures/recette/recette-09-fin.png) | 1 | 4 | 3 | 3 | 4 | 3 |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 2 | 0 | 3790 | 9 | 25 | 3 | — | — | flow, tree | [debut](../../web/e2e/captures/recette/recette-10-debut.png) [milieu](../../web/e2e/captures/recette/recette-10-milieu.png) [fin](../../web/e2e/captures/recette/recette-10-fin.png) | 1 | 5 | 3 | 3 | 4 | 3,5 |
| 11 | Différence entre comparaison et métaphore (lycé… | valide | 10 | 0 | 3809 | 9 | 25 | 3 | — | nuage, personnage, soleil | flow, table | [debut](../../web/e2e/captures/recette/recette-11-debut.png) [milieu](../../web/e2e/captures/recette/recette-11-milieu.png) [fin](../../web/e2e/captures/recette/recette-11-fin.png) | 1 | 5 | 3 | 3 | 4 | 3,5 |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 2 | 0 | 4401 | 8 | 23 | 4 | chute | arbre, corbeau, fromage, renard | flow | [debut](../../web/e2e/captures/recette/recette-12-debut.png) [milieu](../../web/e2e/captures/recette/recette-12-milieu.png) [fin](../../web/e2e/captures/recette/recette-12-fin.png) | 1 | 4 | 4 | 3 | 4 | 3,5 |
| 13 | Équilibre offre / demande (L1) | valide | 2 | 0 | 5213 | 9 | 29 | 3 | d, p | personnage | — | [debut](../../web/e2e/captures/recette/recette-13-debut.png) [milieu](../../web/e2e/captures/recette/recette-13-milieu.png) [fin](../../web/e2e/captures/recette/recette-13-fin.png) | 1 | 5 | 3 | 3 | 4 | 3,5 |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | valide | 1 | 0 | 4974 | 8 | 23 | 3 | tx | — | — | [debut](../../web/e2e/captures/recette/recette-14-debut.png) [milieu](../../web/e2e/captures/recette/recette-14-milieu.png) [fin](../../web/e2e/captures/recette/recette-14-fin.png) | 2 | 5 | 5 | 4 | 5 | 4,5 |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 1 | 0 | 5072 | 9 | 31 | 3 | — | personnage | flow, timeline | [debut](../../web/e2e/captures/recette/recette-15-debut.png) [milieu](../../web/e2e/captures/recette/recette-15-milieu.png) [fin](../../web/e2e/captures/recette/recette-15-fin.png) | 2 | 4 | 3 | 3 | 4 | 3,5 |
| 16 | La régulation de la glycémie (L1) | valide | 10 | 0 | 4565 | 8 | 23 | 3 | t | foie, personnage, soleil | flow | [debut](../../web/e2e/captures/recette/recette-16-debut.png) [milieu](../../web/e2e/captures/recette/recette-16-milieu.png) [fin](../../web/e2e/captures/recette/recette-16-fin.png) | 2 | 4 | 3 | 3 | 4 | 3,5 |

## Détail

### 01 — `01-equation.json` : valide
Aucune erreur, aucune correction.

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 03 — `03-poutre.json` : valide
**Corrections automatiques (1)**
- fixed s7 [sol_verif]: zone calc -> right ('sol_verif' overflows zone 'calc' (70 px too low))

### 04 — `04-pont.json` : valide
Aucune erreur, aucune correction.

### 05 — `05-chute.json` : valide
Aucune erreur, aucune correction.

### 06 — `06-condensateur.json` : valide
**Corrections automatiques (1)**
- fixed s7 [r_u]: zone calc -> q2 ('r_u' overflows zone 'calc' (2 px too low))

### 07 — `07-methane.json` : valide
**Corrections automatiques (2)**
- fixed s4 [eq2]: zone eq2 -> full ('eq2' overflows zone 'eq2' (8 px too low))
- fixed s6 [eq3]: zone eq3 -> scene ('eq3' overflows zone 'eq3' (8 px too low))

### 08 — `08-titrage.json` : valide
**Corrections automatiques (3)**
- fixed s2 [eq_reac]: zone eq -> scene ('eq_reac' overflows zone 'eq' (241 px too wide))
- fixed s6 [phe_txt]: zone calc -> right ('phe_txt' overflows zone 'calc' (24 px too low))
- fixed s3 [ve_sol]: side below -> left ('ask:s3' and 've_sol' overlap)

### 09 — `09-gradient.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
**Corrections automatiques (2)**
- fixed s5 [f_dw1]: zone calc2 -> scene ('f_dw1' overflows zone 'calc2' (43 px too low))
- fixed s7 [v_l]: gap 16 -> 32 ('chain_bl_b' and 'v_l' overlap)

### 11 — `11-metaphore.json` : valide
**Corrections automatiques (10)**
- fixed s1 [sun__1]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__1' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__2]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__2' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__3]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__3' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__4]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__4' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__5]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__5' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__6]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__6' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__7]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__7' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__8]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__8' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s1 [sun__9]: color #C98A00 -> #BF8300 (color #C98A00 of 'sun__9' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s5 [l2]: side below -> above ('l1' and 'l2' overlap)

### 12 — `12-corbeau.json` : valide
**Corrections automatiques (2)**
- fixed s4 [ask:s4]: zone q2 -> right ('ask:s4' overflows zone 'q2' (87 px too low))
- fixed s6 [lecon]: zone sol3 -> scene ('etapes_f4_b' and 'lecon' overlap)

### 13 — `13-offre-demande.json` : valide
**Corrections automatiques (2)**
- fixed s8 [cap3]: side above -> below ('cap3' is in the thumbnail corner)
- fixed s8 [cap4]: side below -> above ('cap4' is in the subtitle band)

### 14 — `14-taxe.json` : valide
**Corrections automatiques (1)**
- fixed s8 [bil2]: zone calc -> right ('bil2' overflows zone 'calc' (29 px too low))

### 15 — `15-premiere-guerre.json` : valide
**Corrections automatiques (1)**
- fixed s4 [ask:s4]: zone q -> scene ('frise_axis' and 'ask:s4' overlap)

### 16 — `16-glycemie.json` : valide
**Corrections automatiques (10)**
- fixed s6 [matin__1]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__1' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__2]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__2' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__3]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__3' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__4]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__4' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__5]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__5' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__6]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__6' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__7]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__7' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__8]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__8' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s6 [matin__9]: color #C98A00 -> #BF8300 (color #C98A00 of 'matin__9' has contrast 2.8:1 on the light board, a stroke needs 3:1)
- fixed s5 [defn]: zone def -> scene ('boucle_basse_b' and 'defn' overlap)
