# physique-lycee : La deuxième loi de Newton

- **Énoncé** : La deuxième loi de Newton, terminale spé physique
- **Domaine / niveau demandé** : Physique, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Décrire l'effet d'une force sur le mouvement ; Relier accélération, force et masse ; Énoncer la deuxième loi de Newton ; Appliquer F = m·a avec des unités SI

## Plan

1. Pousser un chariot (explain, 35 s)
2. Masse et accélération (explain, 45 s)
3. Dans quel sens l'accélération ? (question, 30 s)
4. La relation F = m·a (question, 45 s)
5. Un exemple chiffré (question, 45 s)
6. Tester la relation (question, 35 s)
7. À retenir (explain, 30 s)

## Étape 1 : Pousser un chariot

- « Pour mesurer ce qui change, on regarde l'accélération : le changement de vitesse en un temps donné. »
  - texte : Accélération $a$ : variation de la vitesse par unité de temps.
- « Ce qui change, c'est la vitesse : l'accélération indique de combien elle augmente à chaque seconde. »
  - texte : Accélération $a$ : variation de la vitesse par unité de temps.

## Étape 2 : Masse et accélération

- « Reprenons le chariot. Pour le faire accélérer, il faut le pousser : la poussée est une force. Plus la masse du chariot est grande, plus il résiste au changement de vitesse. »
  - titre d'étape : 2. Masse et accélération
  - texte : Un chariot de masse $m$, poussé par une force $\vec{F}$.
  - figure f_chariot (560×300) : vide, remplie ensuite
  - dessin group chariot dans f_chariot
  - dessin arrow force dans f_chariot
  - texte dans f_chariot : F
  - texte dans f_chariot : m
- « Une même poussée n'a pas le même effet selon la masse. Pour une même force, un chariot lourd prend moins de vitesse chaque seconde. »
  - texte : Même force $F$, masse plus grande : accélération plus petite.
  - mark sur t_inertie « accélération plus petite »
- « Donc l'accélération dépend à la fois de la force et de la masse. Je garde ces deux idées pour la suite. »
  - texte : L'accélération dépend de la force **et** de la masse.
  - underline sur t_deux « de la force »

Mot nouveau : **inertie** : Tendance d'un objet à garder sa vitesse tant qu'on ne le pousse pas.

## Étape 3 : Dans quel sens l'accélération ?

- « Le chariot est immobile au départ, sa vitesse vaut zéro. Ensuite, la poussée le fait avancer de plus en plus vite. »
  - texte dans f_chariot : v = 0 au départ
- « La force pousse vers la droite. Pendant que le chariot accélère, sa vitesse augmente vers la droite aussi. »
  - texte : Force $\vec{F}$ : vers la droite. Vitesse : vers la droite, de plus en plus grande.
  - underline sur t_sens « vers la droite »
- « On retient que la vitesse grandit dans le sens de la poussée, et que l'accélération est la variation de cette vitesse. »
  - texte : Accélération $\vec{a}$ : variation de $\vec{v}$, donc du même côté que la variation.

**Question** (predire) : Par rapport à la force $\vec{F}$, l'accélération $\vec{a}$ a-t-elle le même sens ?
  - 1. Même sens que la force
  - 2. Sens opposé à la force
  - 3. Perpendiculaire à la force
- Réponse attendue : choix 1 : Même sens que la force
- Indice 1 : Regarde dans quel sens la vitesse augmente quand le chariot part.
- Solution :
  - « On pourrait penser que l'accélération s'oppose à la force, comme un frein. Ce n'est pas le cas : la vitesse augmente dans le sens de la poussée, donc l'accélération a le même sens que la force. »
    - texte : On pourrait penser : accélération opposée à la force ?
    - strike : t_err
    - texte : Non : $\vec{a}$ a le même sens que $\vec{F}$.
    - box sur t_ok

## Étape 4 : La relation F = m·a

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Même sens que la force
- « Newton relie les trois grandeurs par une règle : la force est égale à la masse multipliée par l'accélération. »
  - titre d'étape : 3. La relation F = m·a
  - formule : $$\vec{F} = m\,\vec{a}$$
  - box sur f_newton
- « Pour avoir l'accélération seule, on isole a dans cette relation, puis on remplace F et m par leurs valeurs. »
  - texte : Isoler $a$ dans la relation, puis remplacer.
  - underline sur t_isole « Isoler »
- « Dans la figure, la poussée est de 6 newtons, et la masse du chariot est de 2 kilogrammes. »
  - texte dans f_chariot : F = 6 N ; m = 2 kg

**Question** (calcul) : Quelle est l'accélération du chariot, en m/s² ?
- Réponse attendue : 3 m/s² (± 0), calcul : `6 / 2`
- Indice 1 : Reprends la règle : l'accélération est la force divisée par la masse.
- Solution :
  - « On pourrait penser à multiplier 6 par 2, mais ce n'est pas possible : le résultat serait en newton-kilogrammes, pas en m/s². »
    - texte : On pourrait penser : a = 6 × 2 = 12 ?
    - strike : t_err2
    - formule : $$a = \frac{6}{2} = 3\ \text{m/s}^2$$
    - box sur f_sol2

## Étape 5 : Un exemple chiffré

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 3 m/s²
- « Reprenons le chariot, mais avec une masse double, et la même poussée de 6 newtons. »
- « Dans la relation a = F sur m, la force reste fixée et la masse est au dénominateur. »
  - formule : $$a = \frac{F}{m}$$
  - underline sur f_rapport
- « Je veux savoir ce qui arrive à a quand m augmente, F restant le même. »
  - texte : Avec la même force, quand la masse double, l'accélération est …

**Question** (completer) : Avec la même force, quand la masse double, l'accélération est …
- Réponse attendue : critères : divisée
- Indice 1 : Regarde où se trouve la masse dans la relation : au numérateur ou au dénominateur ?
- Solution :
  - « On pourrait penser qu'elle double elle aussi, comme la masse. Ce n'est pas le cas : la masse est au dénominateur, donc l'accélération est divisée par deux. »
    - texte : On pourrait penser : a double avec m ?
    - strike : t_err3
    - formule : $$a = \frac{6}{4} = 1{,}5\ \text{m/s}^2$$
    - box sur f_sol3

## Étape 6 : Tester la relation

- « Je reprends le chariot avec une autre masse : 4 kilogrammes, poussé par une force de 10 newtons. »
- « La règle reste la même : l'accélération est la force divisée par la masse, avec des unités SI. »
  - formule : $$a = \frac{F}{m}$$
  - underline sur f_regle2

**Question** (calcul) : Quelle est l'accélération du chariot, en m/s² ?
- Réponse attendue : 2.5 m/s² (± 0.025), calcul : `10 / 4`
- Indice 1 : Divise la force par la masse, en kilogrammes.
- Solution :
  - « On pourrait penser à additionner 10 et 4, mais ce n'est pas une accélération : une somme ne donne pas une grandeur de même nature. »
    - texte : On pourrait penser : a = 10 + 4 = 14 ?
    - strike : t_err4
    - formule : $$a = \frac{10}{4} = 2{,}5\ \text{m/s}^2$$
    - box sur f_sol4

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 2,5 m/s²
- « Retenons la méthode : d'abord, repérer la force et la masse. Ensuite, la relation donne l'accélération, puis on vérifie l'unité. »
  - titre d'étape : 4. À retenir
  - liste : Repérer la force $\vec{F}$ (en newton) et la masse $m$ (en kilogramme). ; Écrire la relation $\vec{F} = m\,\vec{a}$, puis isoler $\vec{a}$ : $a = F / m$. ; Remplacer par les valeurs SI et calculer. ; Vérifier que l'unité obtenue est bien le m/s².
- « Et retiens le sens : l'accélération a toujours le même sens que la force, et une masse double divise l'accélération par deux. »
  - texte : Même sens que $\vec{F}$ ; à force fixée, $a$ est inversement proportionnel à $m$.
  - mark sur t_sens_final « inversement proportionnel à $m$ »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[4].el{lbl_f}.at: a text in a figure needs `at`: near an element of the figure
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0]{s1}.beats[1].do[1].el{lbl_f}.in: unknown element 'f_chariot' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[1].el{lbl_f}.at.near: unknown element 'f' (not drawn before this point)
- s1 · s1:reprise_2_partielle · invalide : repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Pour mesurer ce qui change, on regarde l'accélération : le changement de vitesse en un tem… ». Each beat says something new
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (3) is one operation away from numbers already written in the step (6 ÷ 2): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation appl
- s6 · suite · invalide : answer question: tol 0 for 2.5: a student cannot type it exactly | overlap beats[0]: 'lbl_data' and 'lbl_data2' overlap

Retiré par le code :

- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (3) is one operation away from numbers already written in the step (6 ÷ 2): the student must do the step that
- s5 : 'lbl_m2' left out
- s5 : 'an_s5_1' left out
- s6 : 'lbl_data2' left out

- Appels : 12, réparations : 5, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 3.8 min à la voix
- Coût : 0.0200 $
- Rythme et étiquettes : plan of 4.4 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s6']
- Usage du tableau (signalé) : geste: 12 of 12 gestures aim at what the same beat just wrote ; box: more than one box in s4
