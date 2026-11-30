# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/cascade`, captures : `web/e2e/captures/cascade`)._

**8 scénario(s) sur 16**, **8 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 0 | 0 | 969 | 5 | 8 | 2 | — | — | — | [debut](../../../../web/e2e/captures/cascade/recette-01-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-01-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 3531 | 7 | 18 | 2 | t | robinet | — | [debut](../../../../web/e2e/captures/cascade/recette-02-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-02-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 0 | 0 | 1646 | 6 | 11 | 2 | x | appui_simple, camion, poutre | — | [debut](../../../../web/e2e/captures/cascade/recette-04-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-04-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 0 | 0 | 1283 | 5 | 9 | 1 | t | — | — | [debut](../../../../web/e2e/captures/cascade/recette-06-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-06-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | valide | 0 | 0 | 1125 | 4 | 8 | 1 | k | — | — | [debut](../../../../web/e2e/captures/cascade/recette-09-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-09-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-09-fin.png) | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 0 | 0 | 1487 | 6 | 14 | 1 | — | — | tree | [debut](../../../../web/e2e/captures/cascade/recette-10-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-10-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 0 | 0 | 1652 | 6 | 11 | 3 | — | — | — | [debut](../../../../web/e2e/captures/cascade/recette-12-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-12-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 0 | 0 | 940 | 4 | 7 | 1 | — | — | — | [debut](../../../../web/e2e/captures/cascade/recette-15-debut.png) [milieu](../../../../web/e2e/captures/cascade/recette-15-milieu.png) [fin](../../../../web/e2e/captures/cascade/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
Aucune erreur, aucune correction.

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 04 — `04-pont.json` : valide
Aucune erreur, aucune correction.

### 06 — `06-condensateur.json` : valide
Aucune erreur, aucune correction.

### 09 — `09-gradient.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
Aucune erreur, aucune correction.

### 12 — `12-corbeau.json` : valide
Aucune erreur, aucune correction.

### 15 — `15-premiere-guerre.json` : valide
Aucune erreur, aucune correction.

## Génération — cascade

Modèles : haiku (`claude-haiku-5-5`) → sonnet (`claude-sonnet-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | oui | 0 | non | – | 0.0019 | 0.65 | 0.0029 | 10.7 | 14.3 |
| 2 | 02-cone.json | valide | non | 2 | oui (haiku: invalide après 2 reprise(s), 3 erreur(s) (out_of_board,reserved,zone_overflow)) | – | 0.1546 | 1.73 | 0.0892 | 50.3 | 118.1 |
| 4 | 04-pont.json | valide | non | 1 | non | – | 0.0058 | 1.18 | 0.0049 | 36.2 | 44.2 |
| 6 | 06-condensateur.json | valide | oui | 0 | non | – | 0.0028 | 0.91 | 0.0031 | 18.4 | 23.3 |
| 9 | 09-gradient.json | valide | non | 2 | non | – | 0.0061 | 0.75 | 0.0081 | 25.8 | 44.2 |
| 10 | 10-retropropagation.json | valide | non | 1 | non | – | 0.0055 | 1.36 | 0.0040 | 29.5 | 40.0 |
| 12 | 12-corbeau.json | valide | non | 1 | non | – | 0.0045 | 1.26 | 0.0036 | 15.6 | 32.0 |
| 15 | 15-premiere-guerre.json | valide | non | 2 | non | – | 0.0036 | 0.88 | 0.0042 | 9.4 | 24.3 |
