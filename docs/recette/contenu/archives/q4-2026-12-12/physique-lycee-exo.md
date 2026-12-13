# physique-lycee-exo : Circuit R-LED : intensité et puissance dans la résistance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Appliquer la loi des mailles dans un circuit série ; Utiliser la loi d'Ohm pour trouver l'intensité ; Calculer une puissance dissipée par effet Joule

## Plan

1. Le circuit et la loi des mailles (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Trouver l'intensité (question, 45 s)
4. 2) Puissance dans la résistance (question, 45 s)
5. À retenir (explain, 25 s)

## Étape 1 : Le circuit et la loi des mailles

- « Une résistance de 220 ohms est en série avec une LED, le tout branché sur un générateur de 9 volts. On veut savoir quel courant circule, puis quelle puissance la résistance dissipe. »
  - titre d'étape : 1. Le circuit et la loi des mailles
  - texte : **Données** : E = 9,0 V ; R = 220 Ω ; tension LED = 2,1 V.
  - figure circ (560×420) : vide, remplie ensuite
  - dessin group gen dans circ
  - dessin group res dans circ
  - dessin group led dans circ
  - dessin line w1 dans circ
  - dessin line w2 dans circ
  - dessin line w3 dans circ
  - dessin line w4 dans circ
  - dessin line w5 dans circ
  - dessin line w6 dans circ
  - dessin line w7 dans circ
- « Je place les données sur le schéma : 9,0 volts pour le générateur, 220 ohms pour la résistance, et 2,1 volts aux bornes de la LED. »
  - texte dans circ : E = 9,0 V
  - texte dans circ : R = 220 Ω
  - texte dans circ : U = 2,1 V
- « On cherche l'intensité I du courant, la même partout car le circuit est en série, puis la puissance dissipée par la résistance. »
  - texte : **Cherché** : I, puis la puissance $P_R$.
  - circle sur t_cher « I »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Le générateur donne 9,0 volts, mais la LED en prend déjà une partie. Il reste donc une tension inconnue pour la résistance. »
  - texte dans circ : $U_R$ = ?
  - circle sur l_e
- « Les trois éléments sont branchés en série, donc le même courant I traverse chacun d'eux. »
  - texte dans circ : Série : même I partout
- « La résistance vaut 220 ohms, et la LED est en série avec elle, sur la même branche du circuit. »
  - underline sur l_r

**Question** (methode) : Quelle démarche te semble juste pour trouver l'intensité I ?
  - 1. Diviser E par R directement
  - 2. Trouver $U_R$, puis I = $U_R$ / R
  - 3. Multiplier E par la tension de la LED
- Réponse attendue : choix 2 : Trouver $U_R$, puis I = $U_R$ / R
- Indice 1 : Pense à ce que la LED prend sur les 9,0 volts du générateur.
- Solution :
  - « On pourrait penser à diviser 9,0 par 220 directement. C'est faux : cela ignore les 2,1 volts pris par la LED. »
    - texte : 9,0 / 220 directement ?
    - strike : err_div
  - « Il faut d'abord trouver la tension aux bornes de la résistance, puis appliquer la loi d'Ohm pour obtenir I. »
    - formule : $$I = \frac{U_R}{R}$$
    - box sur f_meth

## Étape 3 : 1) Trouver l'intensité

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Trouver $U_R$, puis I = $U_R$ / R
- « Je dessine le courant I dans la boucle, pour voir dans quel sens il circule. »
  - dessin arrow arr_i dans circ
  - texte dans circ : I
- « Dans une boucle en série, la tension du générateur se partage : E est égal à U_R plus U_L. »
  - formule : $$E = U_R + U_L$$
  - circle sur l_u
- « Je connais E et U_L. La loi d'Ohm relie ensuite U_R, R et I. »
  - underline sur l_r

**Question** (calcul) : Avec E = 9,0 V, $U_L$ = 2,1 V et R = 220 Ω, quelle est l'intensité I, en ampères ?
- Réponse attendue : 0.031 A (± 0.0007), calcul : `(E - UL) / R`
- Indice 1 : Trouve d'abord U_R avec la relation de la boucle.
- Solution :
  - « On pourrait penser à diviser 9,0 par 220. C'est faux : cela donne 0,041 A et ignore les 2,1 V de la LED. »
    - texte : 9,0 / 220 = 0,041 A ?
    - strike : err2
  - « On commence par U_R, puis on divise par R : I vaut environ 0,031 ampère, soit 31 milliampères. »
    - formule : $$I = \frac{9{,}0 - 2{,}1}{220} \approx 0{,}031 \text{ A}$$
    - box sur f_i

## Étape 4 : 2) Puissance dans la résistance

- « C'est bien ça : j'écris le résultat. »
  - formule : $$I = \frac{9{,}0 - 2{,}1}{220} \approx 0{,}031 \text{ A}$$
- « Maintenant la résistance : elle transforme une partie de l'énergie électrique en chaleur. On parle d'effet Joule. »
  - texte dans circ : $P_R$ = ?
- « Cette puissance dépend de la résistance R et de l'intensité I qui la traverse, car plus le courant est fort, plus la chaleur monte vite. »
  - formule : $$P_R = R \times I^2$$
  - circle sur l_r
- « Je garde R égal à 220 ohms, et l'intensité I trouvée juste avant. »
  - circle sur l_i

**Question** (calcul) : Quelle est la puissance $P_R$ dissipée par la résistance, en watts ?
- Réponse attendue : 0.22 W (± 0.005), calcul : `R * ((E - UL) / R)^2`
- Indice 1 : Utilise P = R × I², avec l'intensité I = 0,031 A trouvée à l'étape précédente.
- Solution :
  - « On pourrait penser à multiplier R par I seulement. C'est faux : 220 × 0,031 donne 6,8, une puissance bien trop grande pour ce petit circuit, et la formule demande I au carré. »
    - texte : 220 × 0,031 = 6,8 W ?
    - strike : err3
  - « Avec I au carré, la puissance vaut environ 0,22 watt. »
    - formule : $$P_R = 220 \times (0{,}031)^2 \approx 0{,}22 \text{ W}$$
    - box sur f_p

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$P_R = 220 \times (0{,}031)^2 \approx 0{,}22 \text{ W}$$
- « Retenons la méthode, qui sert pour tout circuit en série avec une source de tension et une résistance. »
  - titre d'étape : 2. À retenir
  - liste : Trouver la tension de la résistance : $U_R = E - U_{\text{LED}}$ ; Appliquer la loi d'Ohm : $I = U_R / R$ ; Calculer la puissance : $P_R = R \times I^2$
- « Le même courant I traverse tous les éléments en série, donc on le calcule une seule fois. »
  - circle sur l_i
- « Ces trois lignes se réutilisent dans n'importe quel circuit série de ce type. »
  - underline sur l_method

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: the step must have id 's1'
- s1 · s1:reprise_1 · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 562 ; around char 562: «…,"x":240,"y":60},{"type":"use","id":"led","symbol":"lib:led","x":400,"y":150}]}}⟦ici⟧},{"do":"draw","el":{"type":"text","id":"t_don","text":"**Données** : $E = 9{,}0…»
- s1 · s1:reprise_2 · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 562 ; around char 562: «…,"x":240,"y":60},{"type":"use","id":"led","symbol":"lib:led","x":400,"y":150}]}}⟦ici⟧},{"do":"draw","el":{"type":"text","id":"t_don","text":"**Données** : $E = 9{,}0…»
- s1 · s1:reprise_3 · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 562 ; around char 562: «…,"x":240,"y":60},{"type":"use","id":"led","symbol":"lib:led","x":400,"y":150}]}}⟦ici⟧},{"do":"draw","el":{"type":"text","id":"t_don","text":"**Données** : $E = 9{,}0…»
- s3 · suite · invalide : schema: steps[3]{s3}.beats[2].do[0].id: element 'f_i' only exists in the solution of step 's2'

- Appels : 10, réparations : 4, escalades : 1
- Durée prévue : 3.3 min (plan), ≈ 3.3 min à la voix
- Coût : 0.1034 $
- Rythme et étiquettes : lesson ≈ 3.1 min of voice (target 1.5 to 3 min for court) ; plan of 3.3 min (target 1.5 to 3 min)
