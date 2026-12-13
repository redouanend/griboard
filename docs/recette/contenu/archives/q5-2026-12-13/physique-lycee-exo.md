# physique-lycee-exo : Circuit R-LED : intensité et puissance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

## Plan

1. Le circuit et les données (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Intensité : loi des mailles (question, 45 s)
4. 1) Calcul de l'intensité (question, 40 s)
5. 2) Puissance de la résistance (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le circuit et les données

- « On a une pile de 9,0 volts, une résistance de 220 ohms et une LED en série. La LED a une tension de 2,1 volts à ses bornes. »
  - titre d'étape : Le circuit et les données
  - texte : **Données** : $E = 9{,}0$ V, $R = 220\ \Omega$, $U_{\text{LED}} = 2{,}1$ V.
  - figure fc (560×330) : vide, remplie ensuite
  - dessin group pile dans fc
  - dessin group res dans fc
  - dessin group led dans fc
- « Les trois composants sont en série, donc le même courant les traverse tous. »
  - texte : Montage **en série** : même courant $I$ partout.
  - mark sur t_serie « en série »
- « On cherche d'abord l'intensité I, puis la puissance dissipée par la résistance. »
  - texte : **Cherché** : l'intensité $I$, puis la puissance $P_R$.
  - circle sur t_cherche « $P_R$ »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Revenons au circuit : la pile fournit 9,0 volts, et la LED en garde 2,1 pour elle. »
  - texte dans fc : $U_{\text{LED}}$ = 2,1 V
- « La résistance reçoit donc ce qui reste de la tension de la pile. C'est cette tension inconnue qu'il faut trouver d'abord. »
  - texte dans fc : $U_R$ = ?
  - circle sur lbl_ur « $U_R$ = ? »
- « Rappelle-toi la loi d'Ohm : elle relie la tension aux bornes d'une résistance, son courant et sa valeur. »
  - texte : Rappel : la **loi d'Ohm** relie $U_R$, $I$ et $R$.
  - mark sur t_ohm « loi d'Ohm »

Mot nouveau : **loi d'Ohm** : Relation qui lie la tension aux bornes d'une résistance à son courant et à sa valeur.

**Question** (methode) : Pour trouver l'intensité I, quelle démarche choisis-tu en premier ?
  - 1. E / R, avec E = 9,0 V
  - 2. Trouver $U_R$, puis Ohm
  - 3. $U_{\text{LED}} / R$, avec 2,1 V
- Réponse attendue : choix 2 : Trouver $U_R$, puis Ohm
- Indice 1 : Les trois composants sont en série : la tension de la pile se répartit entre eux.
- Solution :
  - « On pourrait penser à diviser les 9,0 volts par 220 ohms : c'est faux, car ces 9,0 volts sont aux bornes de tout le circuit. »
    - texte : On pourrait diviser 9,0 V par 220 Ω.
    - strike : t_err
  - « La bonne démarche : la tension de la pile se répartit entre la LED et la résistance, donc on cherche d'abord la tension de la résistance, puis on applique la loi d'Ohm. »
    - texte : **Méthode** : trouver $U_R$ d'abord, puis appliquer la loi d'Ohm pour $I$.
    - mark sur t_ok « trouver $U_R$ d'abord »

## Étape 3 : 1) Intensité : loi des mailles

- « Du premier coup, c'est ça. »
- « Ce que tu as trouvé à l'étape précédente se fait avec la loi des mailles. Une maille est une boucle fermée du circuit. »
  - texte : **Loi des mailles** : dans une maille en série, la tension de la pile se répartit.
  - formule dans fc : $$E = U_R + U_{\text{LED}}$$
  - underline sur f_mail
- « La pile fournit E. Elle se partage entre la résistance et la LED, donc E est la somme de ces deux tensions. »
  - texte dans fc : E = 9,0 V
  - circle sur lbl_mail « E = 9,0 V »
- « On isole U_R en retirant la tension de la LED de chaque côté de l'égalité. »
  - texte : Je veux $U_R$ seul, donc je retire $U_{\text{LED}}$ des deux côtés.
  - mark sur t_isole « $U_R$ seul »

**Question** (calcul) : Quelle est la tension $U_R$ aux bornes de la résistance, en volts ?
- Réponse attendue : 6.9 V (± 0.1), calcul : `E - UL`
- Indice 1 : Retire la tension de la LED à celle de la pile.
- Solution :
  - « On pourrait penser que la résistance a toute la tension de la pile, soit 9,0 V : c'est faux, la LED en prend une part. »
    - texte : On pourrait prendre $U_R$ = 9,0 V.
    - strike : t_err2
  - « Avec E = U_R + U_LED, on obtient U_R = E − U_LED, soit 9,0 − 2,1 = 6,9 V. »
    - formule : $$U_R = E - U_{\text{LED}} = 9{,}0 - 2{,}1 = 6{,}9\ \text{V}$$
    - box sur f_ur

## Étape 4 : 1) Calcul de l'intensité

- « Du premier coup ! J'écris le résultat. »
  - formule : $$U_R = E - U_{\text{LED}} = 9{,}0 - 2{,}1 = 6{,}9\ \text{V}$$
- « La résistance a donc 6,9 volts à ses bornes. Il faut relier cette tension au courant qui la traverse. »
  - texte dans fc : $I$ = ?
  - circle sur lbl_i « $I$ = ? »
- « La loi d'Ohm relie la tension, le courant et la résistance. Elle s'écrit ainsi : »
  - formule : $$U_R = R \times I$$
  - underline sur f_ohm
- « Les données sont au tableau : la résistance vaut 220 ohms, et la tension $U_R$ vaut 6,9 volts. »
  - texte : $U_R$ = 6,9 V et $R$ = 220 Ω.
  - mark sur t_donnees2 « 6,9 V »

**Question** (calcul) : Quelle est l'intensité $I$ du courant dans le circuit, en ampères ?
- Réponse attendue : 0.031 A (± 0.001), calcul : `(E - UL) / R`
- Indice 1 : Dans U_R = R × I, il faut isoler I : regarde comment on fait passer R de l'autre côté.
- Solution :
  - « On pourrait penser à diviser la tension de la LED, 2,1 V, par R : c'est faux, la LED n'est pas aux bornes de la résistance. »
    - texte : On pourrait prendre $U_{\text{LED}} / R$ = 2,1 / 220.
    - strike : t_err3
  - « Avec U_R = R × I, on divise les deux côtés par R : I vaut 6,9 divisé par 220. Cela donne environ 0,031 ampère, soit 31 milliampères, avec deux chiffres significatifs comme les données. »
    - formule : $$I = \frac{U_R}{R} = \frac{6{,}9}{220}$$
    - formule : $$I \approx 0{,}031\ \text{A}$$
    - box sur f_i

## Étape 5 : 2) Puissance de la résistance

- « Du premier coup ! J'écris le résultat. »
  - formule : $$I \approx 0{,}031\ \text{A}$$
- « Il reste à trouver la puissance dissipée par la résistance, c'est-à-dire l'énergie qu'elle transforme chaque seconde en chaleur. »
  - texte dans fc : $P_R$ = ?
  - circle sur lbl_p « $P_R$ = ? »
- « Pour une résistance, la puissance se calcule avec la tension à ses bornes et le courant qui la traverse : P = U × I. »
  - formule : $$P_R = U_R \times I$$
  - underline sur f_puis
- « On a déjà U_R = 6,9 V et I = 0,031 A ; les deux sont au tableau. »
  - mark sur t_donnees2 « 6,9 V »

**Question** (calcul) : Quelle est la puissance $P_R$ dissipée par la résistance, en watts ?
- Réponse attendue : 0.22 W (± 0.009), calcul : `(E - UL)^2 / R`
- Indice 1 : Multiplie la tension U_R par l'intensité I, en gardant les valeurs exactes de l'étape précédente.
- Solution :
  - « On pourrait penser à prendre seulement l'intensité, 0,031 W : c'est faux, car une puissance se calcule avec la tension et le courant ensemble. »
    - texte : On pourrait prendre $P_R$ = $I$ = 0,031 W.
    - strike : t_err4
  - « On multiplie la tension par l'intensité : 6,9 fois 0,031 donne environ 0,22 watt, soit deux chiffres significatifs. »
    - formule : $$P_R = U_R \times I \approx 6{,}9 \times 0{,}031 \approx 0{,}22\ \text{W}$$
    - box sur f_pr

## Étape 6 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P_R = U_R \times I \approx 6{,}9 \times 0{,}031 \approx 0{,}22\ \text{W}$$
- « Voilà la méthode à garder pour tout circuit en série. Elle marche dans n'importe quel exercice de ce type. »
  - liste : Repérer le courant : en série, il est le même partout. ; Écrire la loi des mailles : la tension de la pile se répartit. ; Isoler la tension inconnue, puis appliquer la loi d'Ohm. ; Calculer la puissance avec tension et courant, sans arrondir trop tôt.
- « Chaque étape répond à une question : d'abord quel courant, puis quelle tension, enfin quelle puissance. »
  - mark sur l_retenir « loi des mailles »
  - underline sur l_retenir « Isoler la tension inconnue »
- « Pourquoi cet ordre ? La loi d'Ohm ne donne I qu'une fois la tension de la résistance connue, donc la maille vient avant. »
  - mark sur l_retenir « Calculer la puissance »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : tex question: 'ask:s2_m'.choices[2]: a word as a subscript is written in italics
- s2 · suite · invalide : schema: steps[2]{s2}.beats[0].do[1].el{f_mail}.at: a text in a figure needs `at`: near an element of the figure
- s3 · suite · invalide : question: question_rule: step `s3` (calcul): the solution is short: 2 beats at most

Retiré par le code :

- s2_m : signalé (choice_given) : answer_given: the right choice « Trouver $U_R$, puis Ohm » repeats « trouv » of the question, which no other choice holds: the answer is read in the choices; wo
- s3 : signalé (one_op) : answer_given: the value of the « À toi » question (0,031) is one operation away from numbers already written in the step (6,9 ÷ 220): the student must do the st

- Appels : 9, réparations : 3, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 4.4 min à la voix
- Coût : 0.0180 $
- Rythme et étiquettes : lesson ≈ 4.1 min of voice (target 1.5 to 3 min for court) ; plan of 3.9 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 16 of 20 gestures aim at what the same beat just wrote
