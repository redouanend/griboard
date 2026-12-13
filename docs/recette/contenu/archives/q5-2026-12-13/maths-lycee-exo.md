# maths-lycee-exo : Suite arithmético-géométrique : u_{n+1} = 0,5 u_n + 3

- **Énoncé** : Terminale. On définit la suite (u_n) par u_0 = 2 et u_{n+1} = 0,5 u_n + 3. 1) Calculer u_1 et u_2. 2) On pose v_n = u_n − 6. Montrer que (v_n) est géométrique et donner sa raison. 3) En déduire u_n en fonction de n, puis la limite de (u_n).
- **Domaine / niveau demandé** : Maths, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer les premiers termes d'une suite définie par récurrence ; Montrer qu'une suite est géométrique en exhibant le quotient constant ; Exprimer le terme général d'une suite géométrique ; Déterminer la limite d'une suite géométrique de raison comprise entre −1 et 1

## Plan

1. Ce qu'on cherche (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Calculer u_1 et u_2 (question, 50 s)
4. 2) Montrer que (v_n) est géométrique (question, 60 s)
5. 3) Exprimer u_n en fonction de n (question, 50 s)
6. 3) La limite de (u_n) (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Ce qu'on cherche

- « On a une suite qui part de deux et qui se calcule de proche en proche : chaque terme vient du précédent, en le multipliant par une moitié puis en ajoutant trois. »
  - titre d'étape : Ce qu'on cherche
  - texte : Suite : $u_0 = 2$ et $u_{n+1} = 0{,}5\,u_n + 3$.
  - figure fil (560×408) : vide, remplie ensuite
  - dessin axes ax dans fil ; étiquettes : n · u_n
  - dessin line ligne6 dans fil
- « Je trace la droite horizontale à six : les termes semblent s'en approcher. On va le démontrer, en passant par la suite auxiliaire v_n. »
  - texte : Ce qui se passe à long terme : les termes tendent vers **6**.
  - mark sur t_l « tendent vers 6 »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Le premier terme, u₀, vaut 2. Pour passer à u₁, la règle dit quoi faire avec u₀ : multiplier par une moitié, puis ajouter 3. »
  - titre d'étape : 1) À ton avis, on fait quoi ?
  - texte : Règle : $u_{n+1} = 0{,}5\,u_n + 3$, avec $u_0 = 2$.
  - dessin point p0 dans fil
  - texte dans fil : u₀ = 2
- « Pour trouver u₁, on remplace n par 0 dans la règle. Le terme u₀ entre donc dans la formule, à la place de u_n. »
  - highlight t_rule
  - circle sur t_rule
- « Ce qui compte, c'est l'ordre des opérations que la règle décrit, pas le résultat final. »

**Question** (methode) : Pour calculer u₁ à partir de u₀, quelle démarche suit-on ?
  - 1. (u₀ + 3) ÷ 0,5
  - 2. 0,5 × u₀ + 3
  - 3. u₀ + 3 + 1
- Réponse attendue : choix 2 : 0,5 × u₀ + 3
- Indice 1 : Regarde la règle : que fait-elle à u_n avant d'ajouter 3 ?
- Solution :
  - « On pourrait penser à diviser par 0,5 d'abord, mais ce n'est pas la règle : elle multiplie u₀ par une moitié. »
    - texte : Erreur fréquente : (u₀ + 3) ÷ 0,5
    - strike : t_err
  - « La bonne démarche : on remplace n par 0 dans la règle, puis on multiplie u₀ par 0,5 et on ajoute 3. »
    - formule : $$u_1 = 0{,}5 \times u_0 + 3$$
    - box sur f_meth

## Étape 3 : 1) Calculer u_1 et u_2

- « Du premier coup, c'est ça. »
- « Pour aller de u₀ à u₁, on applique la règle une fois. Pour aller de u₁ à u₂, on l'applique une seconde fois, mais au terme qu'on vient d'obtenir. »
  - titre d'étape : 1) Calculer u₁ et u₂
  - texte : Chaque terme se calcule à partir du précédent : $u_0 \to u_1 \to u_2$.
- « Le terme u₁ n'est pas encore au tableau : il faut le calculer d'abord, puis le réutiliser pour trouver u₂. »
  - highlight t_chain
- « Ne reprends donc pas u₀ pour calculer u₂, sinon tu sautes une étape de la suite. »
  - circle sur t_chain

**Question** (calcul) : Quelle est la valeur de u₂ ?
- Réponse attendue : 5 (± 0), calcul : `0.5 * (0.5 * 2 + 3) + 3`
- Indice 1 : Calcule u₁ avec la règle, puis reprends ce résultat comme nouveau terme pour trouver u₂.
- Solution :
  - « On pourrait penser à refaire le calcul avec u₀ : cela donne 4, mais c'est u₁, pas u₂. »
    - texte : Erreur fréquente : u₂ = 0,5 × 2 + 3 = 4
    - strike : t_err_2
  - « La règle donne d'abord u₁ = 4, puis u₂ = 0,5 × 4 + 3 = 5. Les deux points se placent sur la courbe. »
    - formule : $$u_1 = 0{,}5 \times 2 + 3 = 4$$
    - formule : $$u_2 = 0{,}5 \times 4 + 3 = 5$$
    - dessin point p1 dans fil
    - dessin point p2 dans fil
    - box sur f_u2

## Étape 4 : 2) Montrer que (v_n) est géométrique

- « Du premier coup ! J'écris le résultat. »
  - formule : $$u_2 = 0{,}5 \times 4 + 3 = 5$$
  - box sur res_s2
- « Pour montrer qu'une suite est géométrique, il faut un quotient constant : on exprime v_{n+1} et on le compare à v_n. »
  - titre d'étape : 2) Montrer que (v_n) est géométrique
  - formule : $$v_n = u_n - 6$$
- « Par définition, v_{n+1} = u_{n+1} − 6. Et la règle de la suite donne u_{n+1} = 0,5 u_n + 3. »
  - highlight f_def
  - texte : Données : $v_{n+1} = u_{n+1} - 6$ et $u_{n+1} = 0{,}5\,u_n + 3$.

**Question** (calcul) : Écris v_{n+1} en fonction de $u_n$.
- Réponse attendue : `u_n/2 - 3`
- Indice 1 : Remplace u_{n+1} par 0,5 u_n + 3 dans v_{n+1} = u_{n+1} − 6, puis simplifie.
- Solution :
  - « On pourrait penser à oublier le −6 et écrire v_{n+1} = 0,5 u_n + 3, mais v_{n+1} contient bien le −6 de la définition. »
    - texte : Erreur fréquente : v_{n+1} = 0,5 $u_n$ + 3
    - strike : t_err_3
  - « On obtient v_{n+1} = 0,5 u_n + 3 − 6 = 0,5 u_n − 3, puis, en factorisant par 0,5, v_{n+1} = 0,5 (u_n − 6) = 0,5 v_n. »
    - formule : $$v_{n+1} = 0{,}5\,u_n - 3 = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
    - box sur f_calc

## Étape 5 : 3) Exprimer u_n en fonction de n

- « Puisque v_n est géométrique de raison 0,5, on peut écrire v_n directement en fonction de n, à partir de son premier terme v₀. »
  - titre d'étape : 3) Exprimer u_n en fonction de n
  - formule : $$v_n = v_0 \times 0{,}5^{\,n}$$
- « Il reste à trouver v₀. La définition v_n = u_n − 6 vaut aussi pour n = 0, et u₀ est donné au départ. »
  - highlight f_geo
  - texte : Donnée : $u_0 = 2$.
  - texte : Règle : $v_0 = u_0 - 6$.

**Question** (calcul) : Quelle est la valeur de v₀ ?
- Réponse attendue : -4 (± 0), calcul : `2 - 6`
- Indice 1 : Pars de v₀ = u₀ − 6, et remplace u₀ par sa valeur.
- Solution :
  - « On pourrait penser à retrancher 2 à 6, mais v₀ est u₀ moins 6, dans cet ordre. »
    - texte : Erreur fréquente : v₀ = 6 − 2 = 4
    - strike : t_err_4
  - « Donc v₀ = u₀ − 6 = 2 − 6 = −4. Avec v₀ connu, on remplace dans l'écriture générale. »
    - formule : $$v_0 = u_0 - 6 = 2 - 6 = −4$$
    - tick sur f_v0

## Étape 6 : 3) La limite de (u_n)

- « Du premier coup ! J'écris le résultat. »
  - formule : $$v_0 = u_0 - 6 = 2 - 6 = −4$$
- « Il reste la limite de u_n quand n devient très grand. On sait que v_n = −4 × 0,5^n, et que u_n = v_n + 6. »
  - titre d'étape : 3) La limite de (u_n)
  - formule : $$v_n = −4 \times 0{,}5^{\,n}$$
- « Le nombre 0,5 est compris entre 0 et 1. Quand on élève un tel nombre à une puissance de plus en plus grande, le résultat se rapproche de zéro. »
  - highlight f_lim_v
  - formule : $$0 < 0{,}5 < 1 \quad\Rightarrow\quad 0{,}5^{\,n} \to 0$$

**Question** (calcul) : Quelle est la limite de $u_n$ quand n tend vers +∞ ?
- Réponse attendue : 6 (± 0), calcul : `-4 * 0 + 6`
- Indice 1 : Écris u_n = v_n + 6, puis regarde ce que devient v_n quand 0,5^n tend vers 0.
- Solution :
  - « On pourrait penser que u_n tend vers −4, comme v_n. Or u_n = v_n + 6 : la limite de v_n est 0, donc celle de u_n vaut 6. »
    - texte : Erreur fréquente : limite de $u_n$ = −4
    - strike : t_err_5
  - « Donc u_n = 6 − 4 × 0,5^n, et quand 0,5^n tend vers 0, u_n tend vers 6, la limite cherchée. »
    - formule : $$u_n = 6 - 4 \times 0{,}5^{\,n} \;\longrightarrow\; 6$$
    - box sur f_lim_u

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$u_n = 6 - 4 \times 0{,}5^{\,n} \;\longrightarrow\; 6$$
  - box sur res_s5
- « Retenons la méthode, qui marche pour toute suite de ce type. »
  - titre d'étape : À retenir
  - liste : Suite définie par récurrence : calcule les premiers termes un à un. ; Pour montrer qu'une suite est géométrique, exprime le terme suivant et vérifie que le quotient est constant. ; Suite géométrique de premier terme $v_0$ et de raison $q$ : $v_n = v_0 \times q^n$. ; Si $-1 < q < 1$, alors $q^n \to 0$ : la limite se lit à partir de la constante ajoutée.
- « Ces quatre gestes suffisent à traiter ce type d'exercice du début à la fin. »
  - mark sur l_retenir « Suite géométrique de premier terme »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : schema: steps[1]{s2_m}.beats[1].do[1].text: '$u_n$' is not in the text (bold marks ** left out, spaces as written) ('t_rule') | schema: steps[1]{s2_m}.beats[0].do[2].el{f_m}: empty_figure: figure 'f_m' shows nothing: draw its content in this step (the cells of the grid and a few values, labels, arrows, an engine), or remove the figure
- s2 · suite · invalide : schema: steps[2].beats[0].do[2].el.from: unknown anchor 'p0'
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (−4) is one operation away from numbers already written in the step (2 − 6): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation app

Retiré par le code :

- s2 : 'ar01' left out
- s3 : 'lbl_v0' left out
- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (−4) is one operation away from numbers already written in the step (2 − 6): the student must do the step that

- Appels : 10, réparations : 3, escalades : 0
- Durée prévue : 5.3 min (plan), ≈ 4.7 min à la voix
- Coût : 0.0178 $
- Rythme et étiquettes : lesson ≈ 4.3 min of voice (target 3 to 4 min for moyen) ; plan of 5.3 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s4']
- Usage du tableau (signalé) : geste: 7 of 10 gestures aim at what the same beat just wrote ; box: more than one box in s3
