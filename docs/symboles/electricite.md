# Électricité, électronique, automatique (bloc H, branche `lib-electricite`)

Fichier : `api/app/scenario/symbols/electricite.json` (domaine `electricite`). Symboles CEI 60617 redessinés (formes normalisées, dessin original Griboard) ; variante américaine par le paramètre `style` (`cei` par défaut, `us`) là où les deux traditions diffèrent. Aperçu : `/dev/symboles`.

Conventions :
- dipôles horizontaux de 80 px, origine au centre, bornes `a` (gauche) et `b` (droite) ; tourner avec `rotate` ;
- point `label` pour l'étiquette (R₁, U, I…) ; champ `exemple` : l'étiquette type, écrite à la main sur la planche ;
- les noms génériques portent le suffixe `_elec` (`masse_elec`, `terre_elec`, `pile_elec`, `noeud_elec`, `lampe_elec`, `borne_elec`, `fil_elec`) pour ne pas entrer en collision avec les autres domaines (mécanique, informatique, géographie) ; les noms simples restent dans les alias ;
- lettres normalisées (V, A, Ω, ∞, ~, +, −) tracées au trait : un symbole ne contient pas de texte.

| Symbole | Prio | Paramètres | Points d'accroche | Exemple |
|---|---|---|---|---|
| `fil_elec` | P1 | `L` (10–800) | a, b, mid |  |
| `noeud_elec` | P1 |  | c |  |
| `croisement_fils` | P1 | `style` (cei/us) | gauche, droite, haut, bas |  |
| `borne_elec` | P1 |  | c, label | A |
| `masse_elec` | P1 |  | a, label |  |
| `terre_elec` | P1 |  | a, label |  |
| `rail_vcc` | P1 |  | a, label | +Vcc |
| `fleche_tension` | P1 | `L` (20–400) | queue, pointe, label | U |
| `fleche_courant` | P1 |  | c, label | I |
| `source_tension` | P1 | `style` (cei/us) | a, b, label | E |
| `source_courant` | P1 | `style` (cei/us) | a, b, label | I₀ |
| `source_alternative` | P1 |  | a, b, label | u(t) |
| `pile_elec` | P1 |  | plus, moins, label | E |
| `resistance` | P1 | `style` (cei/us) | a, b, label | R₁ |
| `resistance_variable` | P1 | `style` (cei/us) | a, b, label | Rv |
| `potentiometre` | P1 | `style` (cei/us) | a, b, curseur, label | P |
| `condensateur` | P1 |  | a, b, label | C |
| `condensateur_polarise` | P1 | `style` (cei/us) | plus, moins, label | C |
| `bobine` | P1 |  | a, b, label | L |
| `fusible` | P2 | `style` (cei/us) | a, b, label | F |
| `interrupteur` | P1 | `etat` (ouvert/ferme) | a, b, label | K |
| `bouton_poussoir` | P1 | `contact` (ouvert/ferme) | a, b, poussoir, label | BP |
| `lampe_elec` | P1 | `style` (cei/us) | a, b, label | L₁ |
| `diode` | P1 |  | anode, cathode, label | D |
| `led` | P1 |  | anode, cathode, label | DEL |
| `photodiode` | P2 |  | anode, cathode, label | D |
| `zener` | P2 |  | anode, cathode, label | Dz |
| `voltmetre` | P1 |  | a, b, label |  |
| `amperemetre` | P1 |  | a, b, label |  |
| `ohmmetre` | P1 |  | a, b, label |  |
| `oscilloscope` | P1 |  | voie_a, voie_b, masse, label |  |
| `ali` | P1 | `haut` (moins/plus) | e_plus, e_moins, s, vcc, vee, label |  |
| `bloc_transfert` | P1 | `w` (30–400), `h` (24–200) | e, s, haut, bas, centre | H(p) |
| `sommateur` | P1 | `signe` (moins/plus), `entree2` (bas/haut) | e, bas, haut, s |  |
| `point_prelevement` | P1 |  | c |  |

Licence : dessins originaux Griboard d'après la description des formes normalisées (aucune source tierce copiée).
