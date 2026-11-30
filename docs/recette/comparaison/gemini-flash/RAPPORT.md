# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/gemini-flash`, captures : `web/e2e/captures/gemini-flash`)._

**2 scénario(s) sur 16**, **2 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 1 | 0 | 2093 | 4 | 7 | 2 | — | — | — | [debut](../../../../web/e2e/captures/gemini-flash/recette-01-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash/recette-01-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | absent | | | | | | | | | | | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | valide | 2 | 0 | 4220 | 6 | 12 | 2 | x | — | — | [debut](../../../../web/e2e/captures/gemini-flash/recette-04-debut.png) [milieu](../../../../web/e2e/captures/gemini-flash/recette-04-milieu.png) [fin](../../../../web/e2e/captures/gemini-flash/recette-04-fin.png) | | | | | | |
| 5 | Une bille tombe de 20 m sans frottement : durée… | absent | | | | | | | | | | | | | | | | |
| 6 | Charge d'un condensateur (R = 1 kΩ, C = 100 µF,… | absent | | | | | | | | | | | | | | | | |
| 7 | Équilibrer la combustion du méthane. | absent | | | | | | | | | | | | | | | | |
| 8 | Titrage de 20 mL d'acide éthanoïque 0,1 mol/L p… | absent | | | | | | | | | | | | | | | | |
| 9 | C'est quoi le gradient descent ? (L3) | absent | | | | | | | | | | | | | | | | |
| 10 | La rétropropagation sur un réseau à une couche… | absent | | | | | | | | | | | | | | | | |
| 11 | Différence entre comparaison et métaphore (lycé… | absent | | | | | | | | | | | | | | | | |
| 12 | Commentaire de « Le Corbeau et le Renard » (La… | absent | | | | | | | | | | | | | | | | |
| 13 | Équilibre offre / demande (L1) | absent | | | | | | | | | | | | | | | | |
| 14 | Effet d'une taxe unitaire sur un marché : prix,… | absent | | | | | | | | | | | | | | | | |
| 15 | Les causes de la Première Guerre mondiale (lycé… | absent | | | | | | | | | | | | | | | | |
| 16 | La régulation de la glycémie (L1) | absent | | | | | | | | | | | | | | | | |

## Détail

### 01 — `01-equation.json` : valide
**Corrections automatiques (1)**
- fixed s3 [eq_res]: at.zone: calc -> q, now at (x=1020, y=676, w=84, h=59) (was: 'ask:s3' and 'eq_res' overlap)

### 04 — `04-pont.json` : valide
**Corrections automatiques (2)**
- fixed s3 [ask:s3]: at.zone: q -> calc, now at (x=860, y=384, w=664, h=369) (was: 'ask:s3' overflows zone 'q' (149 px too low))
- fixed s4 [txt_xsec]: at.side: below -> left (was: 'troncon' and 'txt_xsec' overlap; `troncon` box (x=96, y=268, w=287, h=23))

## Génération — gemini-flash

Modèles : gemini-flash (`gemini-3.8-flash`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | non | 2 | non | – | 0.0362 | 0.80 | 0.0450 | 13.0 | 34.6 |
| 2 | 02-cone.json | echec | non | 0 | non | – | 0.0242 | 0.00 | – | 8.5 | 36.7 |
| 4 | 04-pont.json | valide | non | 2 | non | – | 0.0672 | 1.33 | 0.0506 | 14.0 | 80.6 |
| 6 | 06-condensateur.json | echec | non | 2 | non | – | 0.0595 | 0.00 | – | 12.0 | 65.1 |
| 9 | 09-gradient.json | echec | non | 2 | non | – | 0.0322 | 0.00 | – | 6.8 | 29.5 |
| 10 | 10-retropropagation.json | echec | non | 2 | non | – | 0.0353 | 0.00 | – | 6.4 | 32.0 |
| 12 | 12-corbeau.json | echec | non | 2 | non | – | 0.0342 | 0.00 | – | 12.9 | 36.7 |
| 15 | 15-premiere-guerre.json | echec | non | 2 | non | – | 0.0352 | 0.00 | – | 7.8 | 33.4 |
