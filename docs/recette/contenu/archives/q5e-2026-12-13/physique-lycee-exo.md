# physique-lycee-exo : Résistance et LED en série : intensité et puissance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Appliquer la loi des mailles en série ; Appliquer la loi d'Ohm ; Calculer une puissance P = U·I

## Plan

1. Le circuit et les données (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Calculer l'intensité (question, 45 s)
4. Trouver la tension aux bornes de R (question, 35 s)
5. 2) Calculer la puissance dans R (question, 45 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le circuit et les données

- « On a une résistance et une LED branchées en série sur un générateur de 9,0 volts. Le même courant traverse les deux composants. »
  - titre d'étape : 1. Le circuit et les données
  - texte : **Données** : $E = 9{,}0$ V, $R = 220$ Ω, $U_{\text{LED}} = 2{,}1$ V.
  - figure fc (560×300) : vide, remplie ensuite
  - dessin group gen dans fc
  - dessin group res dans fc
  - dessin group led dans fc
  - texte : **Cherché** : l'intensité $I$, puis la puissance $P_R$ dans la résistance.
- « Sur le schéma, on place les données : la tension du générateur, celle de la LED, et la valeur de R. »
  - texte : E = 9,0 V
  - texte : $U_{\text{LED}}$ = 2,1 V
  - texte : R = 220 Ω

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Le même courant traverse la LED et la résistance, puisqu'elles sont en série. La flèche bleue montre ce courant I, qu'on cherche. »
  - titre d'étape : 2. À ton avis, on fait quoi ?
  - dessin arrow i_arrow dans fc
  - texte dans fc : $I$ ?
- « La LED prend une partie des 9,0 volts du générateur. La résistance prend le reste de la tension. »
  - circle sur an_s1_2
  - texte : Dans un circuit en série, les tensions s'ajoutent : $E = U_R + U_{\text{LED}}$.
- « Et la loi d'Ohm relie la tension aux bornes d'une résistance à son courant : U égale R fois I. »
  - formule : $$U_R = R \cdot I$$

**Question** (methode) : Pour trouver l'intensité I, quelle démarche choisis-tu ?
  - 1. I = E / R
  - 2. I = (E − $U_{\text{LED}}$) / R
  - 3. I = $U_{\text{LED}}$ / R
- Réponse attendue : choix 2 : I = (E − $U_{\text{LED}}$) / R
- Indice 1 : Quelle tension reste-t-il vraiment aux bornes de R ?
- Solution :
  - « On pourrait penser à diviser la tension du générateur par R. Ce n'est pas bon : la LED prend déjà 2,1 volts, R ne reçoit pas tout. »
    - texte : On pourrait penser à $I = E / R$, avec toute la tension du générateur.
    - strike : err_m
  - « La bonne démarche : la loi des mailles donne la tension restante sur R, puis la loi d'Ohm donne I. On isole U_R dans l'addition, puis on divise par R. »
    - texte : **Méthode** : loi des mailles, tension restante sur R, puis loi d'Ohm.
    - box sur m_meth

**Élève simulé (erreur)** : réponse « I = E / R » (fausse, erreur non prévue) → indice 1 vu : « Quelle tension reste-t-il vraiment aux bornes de R ? » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça. »
  - « Tout à l'heure, tu as répondu « E / R ». Tout à l'heure, tu as répondu que I vaut E sur R. Cette idée vient de la tension du générateur, qu'on prend en entier, sans penser à la LED. »
  - « Imagine une pile de 5 volts avec une LED qui en prend 2 : il ne reste que 3 volts à la résistance. »

## Étape 3 : 1) Calculer l'intensité

- « C'est bien ça. »
- « Tout à l'heure, tu as répondu « E / R ». Tout à l'heure, tu as répondu que I vaut E sur R. Cette idée vient de la tension du générateur, qu'on prend en entier, sans penser à la LED. »
- « Imagine une pile de 5 volts avec une LED qui en prend 2 : il ne reste que 3 volts à la résistance. »
- « Il reste à passer aux nombres, en suivant la méthode qu'on vient de choisir. La tension aux bornes de R est encore inconnue. »
  - titre d'étape : 1) Calculer l'intensité
  - texte dans fc : $U_R$ = ?
- « Les données restent les mêmes : neuf volts pour le générateur, deux volts un dixième pour la LED, deux cent vingt ohms pour R. »
  - texte : $E = 9{,}0$ V ; $U_{\text{LED}} = 2{,}1$ V ; $R = 220$ Ω.
  - mark sur t_data2 « $U_{\text{LED}} = 2{,}1$ V »

**Question** (calcul) : Donne l'intensité I du courant, en ampères.
- Réponse attendue : 0.031 A (± 0.001), calcul : `(E - UL) / R`
- Indice 1 : Calcule d'abord la tension restante sur R, puis divise-la par R.
- Indice 2 : Garde 2 chiffres significatifs, comme les données.
- Solution :
  - « On pourrait penser à diviser 9,0 par 220 directement. Ce n'est pas bon : ce résultat serait bien trop grand par rapport à la LED. »
    - texte : On pourrait penser à $I = 9{,}0 / 220 \approx 0{,}041$ A.
    - strike : err_i
  - « La tension de R vaut E moins U_LED : neuf volts moins deux volts un dixième. Puis on divise cette tension par R. »
    - formule : $$U_R = E - U_{\text{LED}} = 9{,}0 - 2{,}1 = 6{,}9 \text{ V}$$
    - formule : $$I = \frac{U_R}{R} = \frac{6{,}9}{220}$$
    - formule : $$I \approx 0{,}031 \text{ A}$$
    - box sur f_i

## Étape 4 : Trouver la tension aux bornes de R

- « Du premier coup ! J'écris le résultat. »
  - formule : $$I \approx 0{,}031 \text{ A}$$
- « Vérifions maintenant la tension aux bornes de R, celle que nous avons trouvée en haut du tableau. »
  - titre d'étape : Trouver la tension aux bornes de R
  - circle sur t_ur
- « La loi d'Ohm donne la tension aux bornes d'une résistance : U_R égale R fois I. Avec notre courant, on peut donc retrouver U_R. »
  - formule : $$U_R = R \cdot I$$
- « Le courant trouvé est arrondi à 0,031 A. Le résultat doit donc rester proche de la tension trouvée plus haut. »
  - mark sur an_s1_3 « R = 220 Ω »

**Question** (calcul) : Avec I = 0,031 A et R = 220 Ω, quelle tension $U_R$ trouves-tu, en volts ?
- Réponse attendue : 6.9 V (± 0.1), calcul : `E - UL`
- Indice 1 : Multiplie la résistance R par l'intensité I.
- Indice 2 : Le résultat doit être proche de 7 volts.
- Solution :
  - « On pourrait penser à reprendre les 9,0 volts du générateur. Ce n'est pas bon : la LED en garde 2,1, donc R n'en reçoit que 6,9. »
    - texte : On pourrait penser à $U_R = 9{,}0$ V.
    - strike : err_ur
  - « Le calcul avec I donne bien environ 6,9 volts, à l'arrondi près sur I. »
    - formule : $$U_R = 220 \times 0{,}031 \approx 6{,}9 \text{ V}$$
    - box sur f_ur_ok

**Élève simulé (erreur)** : réponse « 9,0 V » (fausse, erreur prévue : « 9,0 V » (on reprend la tension du générateur sans retirer celle de la LED)) → indice 1 vu : « Tu as trouvé « 9,0 V » : on reprend la tension du générateur sans retirer celle de la LED. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 9,0 V. C'est une erreur fréquente : on reprend la tension du générateur sans retirer celle de la LED. »
  - « Imagine une pile de 5 volts avec une LED qui en garde 2 : la résistance ne reçoit que 3 volts, pas les 5 complets. »

## Étape 5 : 2) Calculer la puissance dans R

- « C'est bien ça : j'écris le résultat. »
  - formule : $$U_R = 220 \times 0{,}031 \approx 6{,}9 \text{ V}$$
- « Tout à l'heure, tu as répondu 9,0 V. C'est une erreur fréquente : on reprend la tension du générateur sans retirer celle de la LED. »
  - texte : Tu as pris 9,0 V : la LED n'a pas été retirée.
  - strike : rp_cause
- « Imagine une pile de 5 volts avec une LED qui en garde 2 : la résistance ne reçoit que 3 volts, pas les 5 complets. »
  - formule : $$5 - 2 = 3 \text{ V}$$
- « Passons à la deuxième question : la puissance dissipée dans la résistance. Elle montre la chaleur que R produit en fonctionnant. »
  - titre d'étape : 2) Calculer la puissance dans R
  - texte dans fc : $P_R$ = ?
- « Pour une résistance, la puissance se calcule avec la tension à ses bornes et l'intensité qui la traverse. »
  - formule : $$P = U_R \cdot I$$
- « On connaît déjà U_R, environ 6,9 volts, et I, environ 0,031 ampère. »
  - mark sur t_data2 « $U_{\text{LED}} = 2{,}1$ V »

**Question** (calcul) : Calcule la puissance $P_R$ dissipée dans la résistance, en watts.
- Réponse attendue : 0.22 W (± 0.01), calcul : `(E - UL)^2 / R`
- Indice 1 : Utilise P = U_R × I, et remplace I par U_R / R pour ne garder que des tensions.
- Indice 2 : Garde 2 chiffres significatifs, comme les données.
- Solution :
  - « On pourrait penser à prendre les 9,0 volts du générateur. Ce n'est pas bon : R ne reçoit que 6,9 volts, la puissance doit suivre sa propre tension. »
    - texte : On pourrait penser à $P = 9{,}0 \times 0{,}031 \approx 0{,}28$ W.
    - strike : err_p
  - « Avec la tension de R, on obtient 6,9 fois 6,9 sur 220, soit environ 0,22 watt. »
    - formule : $$P_R = \frac{U_R^2}{R} = \frac{6{,}9^2}{220} \approx 0{,}22 \text{ W}$$
    - formule : $$P_R \approx 0{,}22 \text{ W}$$
    - box sur f_pr

## Étape 6 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P_R \approx 0{,}22 \text{ W}$$
- « Retenons la méthode, elle marche pour tout circuit en série. On la range en quatre gestes simples. »
  - titre d'étape : 3. À retenir
  - texte : **Méthode** pour un circuit en série :
- « Première étape : dans une série, les tensions s'ajoutent. La tension du générateur est partagée entre les composants. »
  - circle sur t_rule
- « Ensuite, on retire les tensions connues pour trouver celle de la résistance. Puis la loi d'Ohm donne le courant. »
  - liste : Tension de R : E moins les autres tensions. ; Courant : I = $U_R$ / R. ; Puissance : P = $U_R$ × I.
- « Le courant est le même partout dans une série. Une seule intensité suffit donc pour tout le circuit. »
  - texte : Même courant I partout en série.
  - mark sur r_same « Même courant I partout en série. »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : tex question: 'ask:s2_m'.choices[1]: a word as a subscript is written in italics | tex question: 'ask:s2_m'.choices[2]: a word as a subscript is written in italics
- s2 · s2:remediation · invalide : column beats[1]: 'rp_ex' is 318 px too wide for the text column (624 px)
- s2 · s2:remediation_1 · invalide : reprise beats[0]: reprise_cite: the first beat quotes the student's answer ('E / R') and says where it comes from
- s4 · suite · invalide : schema: steps[4]{s4}.beats[2].do[0].id: element 'f_i' only exists in the solution of step 's2'

Retiré par le code :

- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (0,22) is one operation away from numbers already written in the step (6,9 × 0,031): the student must do the s

- Appels : 11, réparations : 2, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 5.0 min à la voix
- Coût : 0.0181 $
- Rythme et étiquettes : lesson ≈ 4.6 min of voice (target 1.5 to 3 min for court) ; plan of 3.9 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 6 of 11 gestures aim at what the same beat just wrote
