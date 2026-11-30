# Rapport de recette du prompt

_Généré le 30/11/2026 par `uv run python -m app.scenario.cli recette` (scénarios : `docs/recette/comparaison/opus`, captures : `web/e2e/captures/opus`)._

**1 scénario(s) sur 16**, **1 valide(s)** (0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.

Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; **Rep.** nombre de reprises.

| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées | Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Résoudre 3x + 5 = 20. | absent | | | | | | | | | | | | | | | | |
| 2 | Un réservoir conique (hauteur 10 ft, rayon 4 ft… | valide | 1 | 0 | 3381 | 8 | 18 | 3 | t | robinet | — | [debut](../../../../web/e2e/captures/opus/recette-02-debut.png) [milieu](../../../../web/e2e/captures/opus/recette-02-milieu.png) [fin](../../../../web/e2e/captures/opus/recette-02-fin.png) | | | | | | |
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

### 02 — `02-cone.json` : valide
**Corrections automatiques (1)**
- fixed s5 [ask:s5]: at.zone: q -> calc, now at (x=560, y=225, w=487, h=231) (was: 'ask:s5' overflows zone 'q' (51 px too low))

## Génération — opus

Modèles : opus (`claude-opus-5-5`).

| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt | $ | min | $ / min | 1re étape (s) | Total (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 02-cone.json | valide | oui | 0 | non | – | 0.1496 | 2.03 | 0.0736 | 146.8 | 181.6 |
| 6 | 06-condensateur.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
| 10 | 10-retropropagation.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
| 15 | 15-premiere-guerre.json | echec | non | 0 | non | – | 0.0000 | 0.00 | – | 0.0 | 240.0 |
