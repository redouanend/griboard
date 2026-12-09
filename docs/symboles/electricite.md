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
| `transistor_npn` | P2 | `boitier` (oui/non) | base, collecteur, emetteur, label | T₁ |
| `transistor_pnp` | P2 | `boitier` (oui/non) | base, emetteur, collecteur, label | T₂ |
| `mosfet_n` | P2 | `boitier` (oui/non) | grille, drain, source, label | T₁ |
| `mosfet_p` | P2 | `boitier` (oui/non) | grille, source, drain, label | T₂ |
| `thyristor` | P2 |  | anode, cathode, gachette, label | Th |
| `relais` | P2 |  | bobine_a, bobine_b, contact_a, contact_b, label | K₁ |
| `disjoncteur` | P2 |  | a, b, label | Q₁ |
| `sectionneur` | P2 |  | a, b, label | Q₁ |
| `contacteur` | P2 |  | a, b, label | KM1 |
| `moteur_elec` | P2 | `courant` (continu/alternatif) | a, b, label |  |
| `generateur_elec` | P2 | `courant` (continu/alternatif) | a, b, label |  |
| `transformateur` | P2 |  | p1, p2, s1, s2, label | Tr |
| `source_tension_commandee` | P2 | `style` (cei/us) | a, b, label |  |
| `source_courant_commandee` | P2 | `style` (cei/us) | a, b, label |  |
| `antenne` | P3 |  | a, label |  |
| `porte_et` | P2 | `style` (cei/us) | e1, e2, s, label |  |
| `porte_non_et` | P2 | `style` (cei/us) | e1, e2, s, label |  |
| `porte_ou` | P2 | `style` (cei/us) | e1, e2, s, label |  |
| `porte_non_ou` | P2 | `style` (cei/us) | e1, e2, s, label |  |
| `porte_ou_exclusif` | P2 | `style` (cei/us) | e1, e2, s, label |  |
| `porte_non` | P2 | `style` (cei/us) | e, s, label |  |
| `bascule_rs` | P2 |  | s, r, q, q_barre, label |  |
| `bascule_d` | P2 |  | d, h, q, q_barre, label |  |
| `bascule_jk` | P2 |  | j, h, k, q, q_barre, label |  |
| `bascule_t` | P2 |  | t, h, q, q_barre, label |  |
| `photoresistance` | P3 | `style` (cei/us) | a, b, label | LDR |
| `thermistance` | P2 | `style` (cei/us) | a, b, label | CTN |
| `diode_schottky` | P3 |  | anode, cathode, label | D |
| `pont_graetz` | P2 |  | ac1, ac2, plus, moins, label |  |
| `relais_thermique` | P2 |  | a, b, label | F₁ |
| `hacheur` | P2 |  | a, b, label |  |
| `onduleur` | P2 |  | a, b, label |  |
| `redresseur` | P2 |  | a, b, label |  |
| `can` | P3 |  | a, b, label |  |
| `cna` | P3 |  | a, b, label |  |
| `igbt` | P3 | `boitier` (oui/non) | grille, collecteur, emetteur, label | T₁ |
| `triac` | P3 |  | a1, a2, gachette, label | Tr |
| `diac` | P3 |  | a1, a2, label |  |
| `phototransistor` | P3 | `boitier` (oui/non) | collecteur, emetteur, label | T₁ |
| `optocoupleur` | P3 |  | anode, cathode, collecteur, emetteur, label |  |
| `quartz` | P3 |  | a, b, label | Q |
| `cable_blinde` | P3 |  | a, b, blindage, label |  |
| `conducteurs_multiples` | P2 | `n` (2–5) | a, b, label |  |
| `haut_parleur_circuit` | P2 |  | a, b, label |  |
| `microphone_circuit` | P2 |  | a, b, label |  |
| `buzzer` | P3 |  | a, b, label |  |

Licence : dessins originaux Griboard d'après la description des formes normalisées (aucune source tierce copiée).

## Doublons (L2, 09/12)

Noms déjà pris par un domaine fusionné avant (ordre : pictos, sciences, mecanique, electricite, informatique, maths-info-eco, commerce, humanites, medecine).

- `haut_parleur` renommé `haut_parleur_circuit` : objet ou usage différent de `haut_parleur` (physique, symbole normalisé).
- `microphone` renommé `microphone_circuit` : objet ou usage différent de `microphone` (physique).

## Revue L3 (09/12)

D'après `docs/revue/symboles-L2.md` ; résumé dans `docs/SYMBOLES.md`.

- Retouches : `porte_et` (« & » plus grand et lisse (idem `porte_non_et`)) ; `porte_ou` (« ≥1 » plus grand et net (idem `porte_non_ou`)) ; `led` (deux flèches parallèles écartées, petites pointes (idem `photodiode`, `photoresistance`, `phototransistor`)) ; `optocoupleur` (boîtier élargi, deux flèches courtes parallèles) ; `sommateur` (« − » droit (moteur)) ; `microphone_circuit` (bornes du côté opposé à la membrane (accroches a, b à droite)) ; `fleche_courant` (coins nets (moteur)).
- Doublons visuels retirés (le nom reste valide, avec ses accroches) : `point_prelevement` → `noeud_elec` (electricite).
- Symboles gardés qui reprennent un doublon d'un autre domaine : `noeud_elec` ← `etat_initial`.
- Alias : 11 retirés (un mot ne vise qu'un symbole du domaine ; jamais le nom d'un autre symbole).
