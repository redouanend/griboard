# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/gemini-flash-lite`, captures : `web/e2e/captures/gemini-flash-lite`)._

**6 scénario(s) sur 16**, **6 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 1 | 0 | 453 | 2 | 3 | 1 | — | — | — | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-01-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-01-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 880 | 5 | 5 | 1 | — | — | — | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-02-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-02-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | absent | | | | | | | | | | | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 0 | 0 | 495 | 2 | 4 | 0 | — | — | — | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-06-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-06-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | absent | | | | | | | | | | | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 1 | 0 | 875 | 4 | 8 | 0 | — | — | tree | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-10-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-10-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 2 | 0 | 1791 | 5 | 10 | 1 | — | — | — | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-12-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-12-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 1 | 0 | 351 | 1 | 2 | 0 | — | — | icon_array | [debut](../../../../web/e2e/captures/gemini-flash-lite/recette-15-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash-lite/recette-15-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash-lite/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
**Corrections automatiques (1)**
- fixed step2 [sol]: at.zone: calc -> q, now at (x=400, y=645, w=112, h=78) (was: 'ask:step2' and 'sol' overlap)

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 06 — `06-condensateur.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
**Corrections automatiques (1)**
- fixed s1 [t1]: at.zone: left -> full, now at (x=24, y=128, w=920, h=78) (was: 't1' and 'net_l0' overlap; `net` box (x=213, y=315, w=314, h=166))

### 12 — `12-corbeau.json` : valide
**Corrections automatiques (2)**
- fixed s4 [ask:s4]: at.zone: q -> right, now at (x=824, y=196, w=705, h=357) (was: 'ask:s4' overflows zone 'q' (291 px too low))
- fixed s2 [citation1]: at.side: below -> right (was: 'citation1' goes 30 px outside the board)

### 15 — `15-premiere-guerre.json` : valide
**Corrections automatiques (1)**
- fixed s1 [rivals]: at.zone: left -> scene, now at (x=552, y=128, w=448, h=177) (was: 'eur_r0' and 'rivals' overlap; `eur` box (x=201, y=298, w=238, h=172))

## Génération — gemini-flash-lite

Modèles : gemini-flash-lite (`gemini-3.1-flash-lite`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | oui | 0 | non | – | 0.0055 | 0.32 | 0.0171 | 2.2 | 2.9 |
| 2 | 02-cone.json | valide | non | 1 | non | – | 0.0069 | 0.53 | 0.0131 | 2.1 | 8.1 |
| 4 | 04-pont.json | echec | non | 2 | non | – | 0.0098 | 0.00 | – | 3.4 | 11.8 |
| 6 | 06-condensateur.json | partiel | non | 2 | non | s4, s3 | 0.0100 | 0.39 | 0.0257 | 3.2 | 13.9 |
| 9 | 09-gradient.json | echec | non | 2 | non | – | 0.0072 | 0.00 | – | 2.7 | 8.0 |
| 10 | 10-retropropagation.json | partiel | non | 2 | non | s5 | 0.0112 | 0.72 | 0.0155 | 2.4 | 15.2 |
| 12 | 12-corbeau.json | valide | non | 1 | non | – | 0.0076 | 1.04 | 0.0073 | 2.4 | 10.0 |
| 15 | 15-premiere-guerre.json | partiel | non | 2 | non |  ; arrêt après s1 | 0.0077 | 0.25 | 0.0313 | 1.7 | 10.3 |
