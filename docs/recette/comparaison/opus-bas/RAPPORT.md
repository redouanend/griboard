# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/opus-bas`, captures : `web/e2e/captures/opus-bas`)._

**8 scénario(s) sur 16**, **8 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 0 | 0 | 2466 | 6 | 11 | 2 | — | — | — | [debut](../../../../web/e2e/captures/opus-bas/recette-01-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-01-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 3162 | 7 | 17 | 3 | t | robinet | — | [debut](../../../../web/e2e/captures/opus-bas/recette-02-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-02-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 0 | 0 | 3700 | 7 | 16 | 3 | a | appui_rouleaux, appui_simple, camion, poutre | — | [debut](../../../../web/e2e/captures/opus-bas/recette-04-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-04-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 3 | 0 | 2783 | 6 | 14 | 2 | t | — | — | [debut](../../../../web/e2e/captures/opus-bas/recette-06-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-06-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | valide | 0 | 0 | 4415 | 8 | 17 | 3 | th | — | — | [debut](../../../../web/e2e/captures/opus-bas/recette-09-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-09-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-09-fin.png) | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 0 | 0 | 1065 | 1 | 2 | 0 | — | — | — | [debut](../../../../web/e2e/captures/opus-bas/recette-10-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-10-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 5 | 0 | 3160 | 5 | 11 | 2 | c | corbeau, renard | flow | [debut](../../../../web/e2e/captures/opus-bas/recette-12-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-12-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 0 | 0 | 5163 | 8 | 28 | 3 | — | personnage | flow | [debut](../../../../web/e2e/captures/opus-bas/recette-15-debut.png) [milieu](../../../../web/e2e/captures/opus-bas/recette-15-milieu.png) [fin](../../../../web/e2e/captures/opus-bas/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
Aucune erreur, aucune correction.

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 04 — `04-pont.json` : valide
Aucune erreur, aucune correction.

### 06 — `06-condensateur.json` : valide
**Corrections automatiques (3)**
- fixed s1 [lbl_e]: at.side: left -> right (was: 'lbl_e' goes 41 px outside the board)
- fixed s1 [lbl_c]: at.side: right -> left (was: 'lbl_c' and 'uarr' overlap)
- fixed s6 [lptau]: at.gap: 12 -> 28 (was: 'ucurve2' and 'lptau' overlap)

### 09 — `09-gradient.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
Aucune erreur, aucune correction.

### 12 — `12-corbeau.json` : valide
**Corrections automatiques (5)**
- fixed s1 [cheese]: color: #B7950B -> #AC8B00 (color #B7950B of 'cheese' has contrast 2.7:1 on the light board, a stroke needs 3:1)
- fixed s3 [cheese2]: color: #B7950B -> #AC8B00 (color #B7950B of 'cheese2' has contrast 2.7:1 on the light board, a stroke needs 3:1)
- fixed s5 [cheese3]: color: #B7950B -> #AC8B00 (color #B7950B of 'cheese3' has contrast 2.7:1 on the light board, a stroke needs 3:1)
- fixed s5 [fall]: at.zone: c3 -> fin3, now at (x=824, y=620, w=613, h=59) (was: 'fall' overflows zone 'c3' (45 px too low))
- fixed s3 [speech]: at.side: left -> above, at.gap: 12 -> 44 (was: 'trunk2' and 'speech' overlap)

### 15 — `15-premiere-guerre.json` : valide
Aucune erreur, aucune correction.

## Génération — opus-bas

Modèles : opus-bas (`claude-opus-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | non | 1 | non | – | 0.3054 | 1.05 | 0.2901 | 41.2 | 69.8 |
| 2 | 02-cone.json | valide | oui | 0 | non | – | 0.1263 | 1.87 | 0.0676 | 19.5 | 45.5 |
| 4 | 04-pont.json | valide | non | 2 | non | – | 0.4854 | 1.79 | 0.2715 | 92.7 | 177.5 |
| 6 | 06-condensateur.json | valide | oui | 0 | non | – | 0.1008 | 1.47 | 0.0685 | 13.8 | 34.4 |
| 9 | 09-gradient.json | valide | non | 1 | non | – | 0.4775 | 1.90 | 0.2510 | 121.3 | 186.9 |
| 10 | 10-retropropagation.json | partiel | non | 2 | non |  ; arrêt après s1 | 0.3556 | 0.20 | 1.7871 | 35.4 | 107.4 |
| 12 | 12-corbeau.json | partiel | non | 2 | non |  ; arrêt après s5 | 0.5187 | 1.22 | 0.4248 | 143.3 | 197.5 |
| 15 | 15-premiere-guerre.json | valide | non | 1 | non | – | 0.5149 | 3.08 | 0.1673 | 141.7 | 206.7 |
