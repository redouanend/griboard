# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/sonnet-bas`, captures : `web/e2e/captures/sonnet-bas`)._

**8 scénario(s) sur 16**, **8 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 0 | 0 | 1109 | 4 | 7 | 2 | — | — | — | [debut](../../../../web/e2e/captures/sonnet-bas/recette-01-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-01-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 1960 | 5 | 11 | 1 | — | — | — | [debut](../../../../web/e2e/captures/sonnet-bas/recette-02-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-02-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 1 | 0 | 2017 | 6 | 12 | 2 | a | appui_rouleaux, appui_simple | — | [debut](../../../../web/e2e/captures/sonnet-bas/recette-04-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-04-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 0 | 0 | 2225 | 5 | 10 | 2 | t | — | — | [debut](../../../../web/e2e/captures/sonnet-bas/recette-06-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-06-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | valide | 0 | 0 | 1995 | 4 | 11 | 1 | — | personnage | — | [debut](../../../../web/e2e/captures/sonnet-bas/recette-09-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-09-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-09-fin.png) | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 0 | 0 | 1799 | 5 | 14 | 1 | — | — | tree | [debut](../../../../web/e2e/captures/sonnet-bas/recette-10-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-10-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 1 | 0 | 1811 | 5 | 12 | 1 | — | corbeau, renard | flow | [debut](../../../../web/e2e/captures/sonnet-bas/recette-12-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-12-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 1 | 0 | 1570 | 5 | 12 | 2 | — | — | flow, table, timeline | [debut](../../../../web/e2e/captures/sonnet-bas/recette-15-debut.png) [milieu](../../../../web/e2e/captures/sonnet-bas/recette-15-milieu.png) [fin](../../../../web/e2e/captures/sonnet-bas/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
Aucune erreur, aucune correction.

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 04 — `04-pont.json` : valide
**Corrections automatiques (1)**
- fixed s1 [la]: at.side: below -> above (was: 'la' and 'dima' overlap)

### 06 — `06-condensateur.json` : valide
Aucune erreur, aucune correction.

### 09 — `09-gradient.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
Aucune erreur, aucune correction.

### 12 — `12-corbeau.json` : valide
**Corrections automatiques (1)**
- fixed s5 [ask:s5]: at.zone: calc -> right, now at (x=824, y=128, w=751, h=231) (was: 'fl_c_b' and 'ask:s5' overlap; `fl` box (x=105, y=373, w=1467, h=97))

### 15 — `15-premiere-guerre.json` : valide
**Corrections automatiques (1)**
- fixed s3 [ask:s3]: at.zone: q -> right, now at (x=824, y=128, w=738, h=255) (was: 'ask:s3' overflows zone 'q' (15 px too low))

## Génération — sonnet-bas

Modèles : sonnet-bas (`claude-sonnet-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | non | 1 | non | – | 0.0843 | 0.67 | 0.1253 | 5.7 | 21.4 |
| 2 | 02-cone.json | valide | oui | 0 | non | – | 0.0369 | 1.08 | 0.0342 | 5.6 | 17.0 |
| 4 | 04-pont.json | valide | non | 1 | non | – | 0.0678 | 1.09 | 0.0623 | 7.3 | 31.5 |
| 6 | 06-condensateur.json | valide | non | 2 | non | – | 0.0792 | 1.09 | 0.0725 | 7.5 | 27.5 |
| 9 | 09-gradient.json | partiel | non | 2 | non |  ; arrêt après s4 | 0.2386 | 1.28 | 0.1870 | 138.4 | 161.6 |
| 10 | 10-retropropagation.json | valide | oui | 0 | non | – | 0.0311 | 1.64 | 0.0189 | 4.8 | 16.5 |
| 12 | 12-corbeau.json | partiel | non | 2 | non | s3 | 0.0805 | 1.10 | 0.0730 | 6.0 | 35.0 |
| 15 | 15-premiere-guerre.json | valide | non | 2 | non | – | 0.0574 | 1.12 | 0.0511 | 4.9 | 20.3 |
