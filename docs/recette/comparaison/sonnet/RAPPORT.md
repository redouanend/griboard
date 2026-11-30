# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/sonnet`, captures : `web/e2e/captures/sonnet`)._

**7 scénario(s) sur 16**, **7 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 3 | 0 | 1401 | 5 | 8 | 3 | — | — | — | [debut](../../../../web/e2e/captures/sonnet/recette-01-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-01-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 0 | 0 | 3669 | 7 | 17 | 2 | t | robinet | — | [debut](../../../../web/e2e/captures/sonnet/recette-02-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-02-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-02-fin.png) | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 0 | 0 | 3001 | 7 | 18 | 2 | x | appui_rouleaux, appui_simple, camion, poutre | — | [debut](../../../../web/e2e/captures/sonnet/recette-04-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-04-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | valide | 0 | 0 | 3405 | 6 | 16 | 2 | t | — | — | [debut](../../../../web/e2e/captures/sonnet/recette-06-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-06-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-06-fin.png) | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | absent | | | | | | | | | | | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | valide | 0 | 0 | 2055 | 6 | 17 | 2 | — | — | tree | [debut](../../../../web/e2e/captures/sonnet/recette-10-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-10-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-10-fin.png) | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | valide | 0 | 0 | 2926 | 7 | 15 | 3 | — | — | flow | [debut](../../../../web/e2e/captures/sonnet/recette-12-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-12-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-12-fin.png) | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | valide | 1 | 0 | 2225 | 5 | 12 | 2 | — | personnage | flow, timeline, tree | [debut](../../../../web/e2e/captures/sonnet/recette-15-debut.png) [milieu](../../../../web/e2e/captures/sonnet/recette-15-milieu.png) [fin](../../../../web/e2e/captures/sonnet/recette-15-fin.png) | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
**Corrections automatiques (3)**
- fixed s2 [ask:s2]: at.zone: q -> left, now at (x=24, y=128, w=746, h=180) (was: 'ask:s2' overflows zone 'q' (10 px too low))
- fixed s3 [ask:s3]: at.zone: q -> left, now at (x=24, y=128, w=632, h=180) (was: 'ask:s3' overflows zone 'q' (10 px too low))
- fixed s4 [ask:s4]: at.zone: q -> full, now at (x=24, y=128, w=467, h=129) (was: 'eq' and 'ask:s4' overlap)

### 02 — `02-cone.json` : valide
Aucune erreur, aucune correction.

### 04 — `04-pont.json` : valide
Aucune erreur, aucune correction.

### 06 — `06-condensateur.json` : valide
Aucune erreur, aucune correction.

### 10 — `10-retropropagation.json` : valide
Aucune erreur, aucune correction.

### 12 — `12-corbeau.json` : valide
Aucune erreur, aucune correction.

### 15 — `15-premiere-guerre.json` : valide
**Corrections automatiques (1)**
- fixed s4 [lab]: at.gap: 8 -> 24 (was: 'archi' and 'lab' overlap; `archi` box (x=244, y=264, w=111, h=346))

## Génération — sonnet

Modèles : sonnet (`claude-sonnet-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | oui | 0 | non | – | 0.0258 | 0.89 | 0.0290 | 5.6 | 13.0 |
| 2 | 02-cone.json | valide | non | 1 | non | – | 0.1363 | 1.62 | 0.0840 | 158.1 | 187.4 |
| 4 | 04-pont.json | valide | oui | 0 | non | – | 0.1506 | 1.75 | 0.0858 | 214.8 | 238.7 |
| 6 | 06-condensateur.json | valide | non | 1 | non | – | 0.2192 | 1.86 | 0.1180 | 118.6 | 145.0 |
| 9 | 09-gradient.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
| 10 | 10-retropropagation.json | valide | oui | 0 | non | – | 0.0777 | 1.75 | 0.0444 | 163.3 | 176.5 |
| 12 | 12-corbeau.json | valide | non | 1 | non | – | 0.2157 | 1.71 | 0.1260 | 231.5 | 268.1 |
| 15 | 15-premiere-guerre.json | partiel | non | 2 | non | s5 | 0.1709 | 1.45 | 0.1179 | 5.3 | 99.8 |
