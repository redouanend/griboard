# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/mistral-large`, captures : `web/e2e/captures/mistral-large`)._

**1 scénario(s) sur 16**, **1 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | valide | 2 | 0 | 1328 | 6 | 9 | 3 | — | — | — | [debut](../../../../web/e2e/captures/mistral-large/recette-01-debut.png) [milieu](../../../../web/e2e/captures/mistral-large/recette-01-milieu.png) [fin](../../../../web/e2e/captures/mistral-large/recette-01-fin.png) | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | absent | | | | | | | | | | | | | | | | |
| 3 | Poutre de 6 m sur deux appuis, charge de 30 kN… | absent | | | | | | | | | | | | | | | | |
| 4 | Un camion de 100 kN traverse un pont de 20 m su… | absent | | | | | | | | | | | | | | | | |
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
**Corrections automatiques (2)**
- fixed s2 [ask:s2]: at.zone: q -> left, now at (x=24, y=323, w=684, h=432) (was: 'ask:s2' overflows zone 'q' (188 px too low))
- fixed s5 [ask:s5]: at.zone: q -> left, now at (x=24, y=323, w=731, h=255) (was: 'ask:s5' overflows zone 'q' (11 px too low))

## Génération — mistral-large

Modèles : mistral-large (`mistralai/mistral-large-4-0`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 01-equation.json | valide | oui | 0 | non | – | 0.0302 | 1.26 | 0.0241 | 243.2 | 252.0 |
| 2 | 02-cone.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.1 |
| 4 | 04-pont.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
| 6 | 06-condensateur.json | echec | non | 1 | non | – | 0.0568 | 0.00 | – | 107.5 | 445.2 |
| 9 | 09-gradient.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
| 10 | 10-retropropagation.json | echec | non | 0 | non | – | 0.0316 | 0.00 | – | 121.7 | 361.7 |
| 12 | 12-corbeau.json | echec | non | 1 | non | – | 0.0509 | 0.00 | – | 234.9 | 507.5 |
| 15 | 15-premiere-guerre.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
