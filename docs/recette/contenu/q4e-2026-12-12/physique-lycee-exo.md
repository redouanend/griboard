# physique-lycee-exo : Circuit R-LED : intensité et puissance dans la résistance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : echec (step s2_m: refused after the repairs (1 error(s): schema []: steps[1]{s2_m}.beats[1].do[0].el{ur_arr}: in cahier layout a drawing goes in a figure: put 'ur_arr' in the items of a figure, or add "in":…)

## Plan

1. Le circuit et ce qu'on cherche (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Calculer l'intensité (question, 45 s)
4. Calculer I : à toi (question, 30 s)
5. 2) Puissance dans la résistance (question, 40 s)
6. Calculer P : à toi (question, 30 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le circuit et ce qu'on cherche

- « On branche en série une résistance et une LED sur un générateur de 9,0 volts. Le même courant traverse les deux éléments, l'un après l'autre. »
  - titre d'étape : 1. Le circuit et ce qu'on cherche
  - figure circ (560×300) : vide, remplie ensuite
  - dessin group gen dans circ
  - dessin group res dans circ
  - dessin group led dans circ
- « La tension du générateur se répartit entre la résistance et la LED : 9,0 volts au total, dont 2,1 volts aux bornes de la LED. »
  - texte : **Données** : $E = 9{,}0$ V, $R = 220\ \Omega$, $U_{\text{LED}} = 2{,}1$ V.
- « On cherche l'intensité I du courant, puis la puissance P dissipée dans la résistance. »
  - texte : **Cherché** : $I$, puis $P_R$.
  - circle sur cherche « $I$ »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : tex question: 'ask:s2_m'.choices[1]: a word as a subscript is written in italics | tex question: 'ask:s2_m'.choices[2]: a word as a subscript is written in italics | overlap question: 'donnees' and 'ask:s2_m' overlap
- s2_m · s2_m:reprise_1_partielle · invalide : overlap question: 'donnees' and 'ask:s2_m' overlap
- s2_m · s2_m:reprise_2_partielle · invalide : overlap question: 'donnees' and 'ask:s2_m' overlap
- s2_m · s2_m:reprise_3_partielle · invalide : overlap question: 'donnees' and 'ask:s2_m' overlap
- s2_m · s2_m:escalade · invalide : schema: steps[1]{s2_m}.beats[1].do[0].el{ur_arr}: in cahier layout a drawing goes in a figure: put 'ur_arr' in the items of a figure, or add "in": "<figure id>"
- s2_m · s2_m:reprise_1 · invalide : schema: steps[1]{s2_m}.beats[1].do[0].el{ur_arr}: in cahier layout a drawing goes in a figure: put 'ur_arr' in the items of a figure, or add "in": "<figure id>"

- Appels : 7, réparations : 4, escalades : 1
- Durée prévue : 0.7 min (plan), ≈ 0.5 min à la voix
- Coût : 0.1929 $
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 0 at most)
