# physique-lycee-exo : Résistance et LED en série : courant et puissance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Appliquer la loi des mailles à un circuit série ; Appliquer la loi d'Ohm pour trouver une intensité ; Calculer une puissance électrique ; Vérifier la cohérence d'un résultat

## Plan

1. Le circuit et ce qu'on cherche (explain, 40 s)
2. La loi d'additivité des tensions (question, 40 s)
3. 1) Calculer l'intensité I (question, 45 s)
4. 2) Calculer la puissance dans R (question, 45 s)
5. Vérifier et interpréter (question, 35 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le circuit et ce qu'on cherche

- « On connaît la tension de la pile, E égale neuf volts, la résistance R de deux cent vingt ohms, et la tension aux bornes de la LED, UL égale deux virgule un volts. »
  - texte : **Données** : E = 9,0 V ; R = 220 Ω ; $U_L$ = 2,1 V.
- « On connaît la tension de la pile, E égale neuf volts, la résistance R de deux cent vingt ohms, et la tension aux bornes de la LED, UL égale deux virgule un volts. »
  - figure fc (560×300) : vide, remplie ensuite
  - dessin group pile dans fc
  - dessin group res dans fc
  - dessin group led dans fc
  - dessin line w1 dans fc
  - dessin line w1b dans fc
  - dessin line w2 dans fc
  - dessin line w2b dans fc
  - dessin line w3 dans fc
  - dessin line w3b dans fc
  - dessin line w3c dans fc
- « Ce qu'on cherche : l'intensité I qui traverse le circuit, puis la puissance dissipée dans la résistance. »
  - texte : **Cherché** : I, puis $P_R$.
  - circle sur tcher « I »

## Étape 2 : La loi d'additivité des tensions

- « Le circuit est en série : le même courant traverse la LED puis la résistance, en formant une boucle fermée. On appelle cette boucle une maille. »
  - texte : **Maille** : la boucle fermée du circuit, ici le circuit entier.
- « Dans une maille, la tension de la pile se partage entre les dipôles. Donc E est égale à la somme des tensions de chacun. »
  - formule : $$E = U_R + U_L$$
  - underline sur f_loi
- « Autrement dit, les deux tensions s'additionnent pour donner la tension de la pile. Je marque U_R sur la résistance, c'est la grandeur qui nous manque. »
  - texte dans fc : $U_R$ = ?
- « Tu connais E et U_L, et la résistance est en série avec la LED. La loi des mailles relie donc toutes les tensions de ce circuit. »

Mot nouveau : **maille** : Boucle fermée d'un circuit, qui relie les dipôles entre eux.

**Question** (calcul) : Quelle est la tension $U_R$ aux bornes de la résistance ?
- Réponse attendue : 6.9 V (± 0.14), calcul : `E - UL`
- Indice 1 : Repars de l'égalité du tableau : quelle tension est connue, et laquelle manque ?
- Solution :
  - « On pourrait penser à additionner 9,0 et 2,1, pour obtenir 11,1 volts. Mais la pile ne donne que 9,0 volts : la résistance doit donc avoir une tension plus petite. »
    - formule : $$9{,}0 + 2{,}1 = 11{,}1$$
    - strike : f_err
  - « Je veux U_R seul, donc je retire la tension de la LED à la tension de la pile : 9,0 moins 2,1 donne 6,9 volts. »
    - formule : $$U_R = E - U_L = 9{,}0 - 2{,}1 = 6{,}9 \text{ V}$$
    - box sur f_ur

## Étape 3 : 1) Calculer l'intensité I

- « C'est bien ça : j'écris le résultat. »
  - formule : $$U_R = E - U_L = 9{,}0 - 2{,}1 = 6{,}9 \text{ V}$$
- « Je connais maintenant la tension aux bornes de la résistance. Pour trouver le courant, j'utilise la loi d'Ohm, qui relie tension, résistance et intensité. »
  - titre d'étape : 2. Calculer l'intensité I
  - texte : **Loi d'Ohm** : la tension aux bornes d'une résistance vaut sa résistance fois l'intensité.
- « Cela s'écrit U_R égale R fois I. Pour avoir I seul, je divise les deux côtés par R, car c'est R qui multiplie I. »
  - formule : $$U_R = R \times I \quad\text{donc}\quad I = \frac{U_R}{R}$$
- « Je remplace U_R par sa valeur, 6,9 volts, et R par 220 ohms. Il ne reste plus qu'une division à faire. »

**Question** (completer) : Quelle est l'intensité I du courant, arrondie à deux chiffres significatifs ?
- Réponse attendue : 0.031 A (± 0.001), calcul : `UR / R`
- Indice 1 : Compare avec la pile : 9 V sur 220 Ω ne peut pas donner un courant de 31 A.
- Solution :
  - « On pourrait penser à diviser la tension de la pile, 9,0 volts, par R. Mais la résistance n'a que 6,9 volts : c'est U_R qu'il faut utiliser. »
    - formule : $$\frac{9{,}0}{220} = 0{,}041 \text{ A}$$
    - strike : f_err2
  - « Avec U_R égal à 6,9 volts, I vaut 6,9 divisé par 220, soit zéro virgule zéro trois un ampère, c'est-à-dire 31 milliampères. »
    - formule : $$I = \frac{6{,}9}{220} \approx 0{,}031 \text{ A}$$
    - box sur f_i

## Étape 4 : 2) Calculer la puissance dans R

- « C'est bien ça : j'écris le résultat. »
  - formule : $$I = \frac{6{,}9}{220} \approx 0{,}031 \text{ A}$$
- « Il reste la puissance dissipée dans la résistance. Une puissance dit combien d'énergie le dipôle transforme chaque seconde en chaleur. »
  - titre d'étape : 3. Calculer la puissance dans R
  - texte : **Puissance** : elle se calcule avec la tension et l'intensité du même dipôle.
- « La résistance a une tension de 6,9 volts et un courant de 0,031 ampère. Ces deux grandeurs suffisent pour la puissance. »
  - formule : $$U_R = 6{,}9 \text{ V} \qquad I = 0{,}031 \text{ A}$$
- « Une tension multipliée par une intensité donne des volts fois des ampères, c'est-à-dire des watts. C'est l'unité de la puissance. »

**Question** (qcm) : Parmi ces formules, laquelle donne la puissance $P_R$ dans la résistance ?
  - 1. $P_R = U_R \times I$
  - 2. $P_R = U_R / I$
  - 3. $P_R = U_R + I$
- Réponse attendue : choix 1 : $P_R = U_R \times I$
- Indice 1 : Regarde l'unité : des volts fois des ampères donnent des watts, des volts divisés par des ampères donnent des ohms.
- Solution :
  - « On pourrait penser à diviser la tension par l'intensité, comme dans la loi d'Ohm. Mais U divisé par I donne des ohms, pas des watts : cette formule est fausse. »
    - formule : $$P_R = \frac{U_R}{I}$$
    - strike : f_err3
  - « La bonne formule multiplie la tension par l'intensité : P_R égale U_R fois I, soit 6,9 fois 0,031, ce qui donne environ 0,21 watt. »
    - formule : $$P_R = U_R \times I = 6{,}9 \times 0{,}031 \approx 0{,}21 \text{ W}$$
    - box sur f_p

## Étape 5 : Vérifier et interpréter

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** $P_R = U_R \times I$
- « Vérifions avec la LED. Elle aussi transforme de l'énergie en lumière et en chaleur, elle a donc sa propre puissance. »
  - titre d'étape : 4. Vérifier et interpréter
  - texte : **Vérification** : la LED est traversée par le même courant I.
- « Pour la LED, la tension vaut 2,1 volts et l'intensité reste 0,031 ampère, car c'est le même courant dans toute la boucle. »
  - formule : $$U_L = 2{,}1 \text{ V} \qquad I = 0{,}031 \text{ A}$$

**Question** (calcul) : Quelle est la puissance $P_L$ dissipée par la LED ?
- Réponse attendue : 0.066 W (± 0.002), calcul : `UL * UR / R`
- Indice 1 : Utilise la même formule que pour la résistance, mais avec la tension de la LED.
- Solution :
  - « On pourrait reprendre la puissance de la résistance, 0,21 watt. Mais la LED a sa propre tension, 2,1 volts : ce n'est pas la même puissance. »
    - formule : $$P_L = 0{,}21 \text{ W}$$
    - strike : f_err4
  - « Je multiplie la tension de la LED par le courant : 2,1 fois 0,031 donne environ 0,066 watt, soit 66 milliwatts. »
    - formule : $$P_L = U_L \times I = 2{,}1 \times 0{,}031 \approx 0{,}066 \text{ W}$$
    - box sur f_pl

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$P_L = U_L \times I = 2{,}1 \times 0{,}031 \approx 0{,}066 \text{ W}$$
- « Retenons la méthode, qui marche pour tout circuit série de ce type. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** pour un circuit série :
- « D'abord, la loi des mailles : la tension de la pile est la somme des tensions des dipôles. Elle donne la tension qui manque. »
  - liste : Loi des mailles : E = $U_R$ + $U_L$, pour trouver la tension inconnue. ; Loi d'Ohm : $U_R$ = R × I, pour trouver l'intensité. ; Puissance : P = U × I, avec la tension et le courant du même dipôle.
- « Ensuite, la loi d'Ohm relie la tension, la résistance et le courant. Enfin, la puissance se calcule avec la tension et l'intensité du même dipôle. »
  - underline sur l_method « même dipôle »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : circuit beats[1]: dipole 'pile' (pile_elec) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0].beats[1].do[1].el.to: unknown anchor 'pile.a'
- s1 · s1:reprise_2_partielle · invalide : schema: steps[0].beats[1].do[1].el.to: unknown anchor 'pile.plus'
- s1 · s1:reprise_3_partielle · invalide : schema: steps[0]{s1}.beats[1].do[0].ids[0]: unknown element 'w3' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[1].el{w_pa}.in: unknown element 'fc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[2].el{w_pb}.in: unknown element 'fc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{w3b}.in: unknown element 'fc' (not drawn before this point)
- s3 · suite · invalide : question: question_rule: step `s3` (qcm): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s3 · s3:reprise_1 · invalide : question: question_rule: step `s3` (calcul): the previous question was `calcul` too: never the same genre twice in a row, take `predire`, `qcm`, `completer`

Retiré par le code :

- s3 : sentence cut (given): 'I = \\frac{6{,}9}{220} = \\dots'

- Appels : 12, réparations : 5, escalades : 1
- Durée prévue : 3.8 min (plan), ≈ 4.9 min à la voix
- Coût : 0.1035 $
- Rythme et étiquettes : lesson ≈ 4.5 min of voice (target 3 to 4 min for moyen)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 1 at most) ; geste: 6 of 7 gestures aim at what the same beat just wrote
