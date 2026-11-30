# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/haiku`, captures : `web/e2e/captures/haiku`)._

**7 scénario(s) sur 16**, **7 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 0 | 0 | 902 | 5 | 9 | 2 | — | — | — | [debut](../../../../web/e2e/captures/haiku/recette-01-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-01-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 1 | 0 | 1714 | 5 | 10 | 2 | — | — | — | [debut](../../../../web/e2e/captures/haiku/recette-02-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-02-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 1 | 0 | 1528 | 5 | 11 | 1 | a | appui_simple, charge_ponctuelle, poutre | — | [debut](../../../../web/e2e/captures/haiku/recette-04-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-04-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 0 | 0 | 1782 | 5 | 13 | 1 | t | — | — | [debut](../../../../web/e2e/captures/haiku/recette-06-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-06-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | absent | | | | | | | | | | | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 0 | 0 | 1278 | 5 | 10 | 1 | — | — | — | [debut](../../../../web/e2e/captures/haiku/recette-10-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-10-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 0 | 0 | 1435 | 7 | 10 | 3 | — | — | — | [debut](../../../../web/e2e/captures/haiku/recette-12-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-12-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 0 | 0 | 1559 | 6 | 10 | 1 | — | — | — | [debut](../../../../web/e2e/captures/haiku/recette-15-debut.png) [milieu](../../../../web/e2e/captures/haiku/recette-15-milieu.png) [fin](../../../../web/e2e/captures/haiku/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
Aucune erreur, aucune correction.

### 02 — `02-cone.json` : valide
**Corrections automatiques (1)**
- fixed s1 [lbl_r]: at.gap: 16 -> 32 (was: 'rim' and 'lbl_r' overlap)

### 04 — `04-pont.json` : valide
**Corrections automatiques (1)**
- fixed s7 [concl]: at.zone: calc -> q, now at (x=824, y=600, w=706, h=148) (was: 'concl' overflows zone 'calc' (82 px too low))

### 06 — `06-condensateur.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
Aucune erreur, aucune correction.

### 12 — `12-corbeau.json` : valide
Aucune erreur, aucune correction.

### 15 — `15-premiere-guerre.json` : valide
Aucune erreur, aucune correction.

## Génération — haiku

Modèles : haiku (`claude-haiku-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | oui | 0 | non | – | 0.0045 | 0.70 | 0.0065 | 12.8 | 20.2 |
| 2 | 02-cone.json | valide | non | 1 | non | – | 0.0060 | 1.04 | 0.0058 | 31.5 | 43.8 |
| 4 | 04-pont.json | partiel | non | 2 | non | s5, s6 | 0.0086 | 1.06 | 0.0081 | 45.3 | 62.6 |
| 6 | 06-condensateur.json | valide | oui | 0 | non | – | 0.0066 | 1.10 | 0.0060 | 51.0 | 56.4 |
| 9 | 09-gradient.json | echec | non | 2 | non | – | 0.0054 | 0.00 | – | 20.7 | 38.9 |
| 10 | 10-retropropagation.json | valide | non | 1 | non | – | 0.0052 | 0.88 | 0.0059 | 31.6 | 38.8 |
| 12 | 12-corbeau.json | valide | non | 1 | non | – | 0.0033 | 1.03 | 0.0032 | 13.8 | 23.6 |
| 15 | 15-premiere-guerre.json | valide | oui | 0 | non | – | 0.0030 | 1.02 | 0.0030 | 19.9 | 25.8 |
