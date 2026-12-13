# maths-lycee-exo : Suite géométrique affine : u_{n+1} = 0,5 u_n + 3

- **Énoncé** : Terminale. On définit la suite (u_n) par u_0 = 2 et u_{n+1} = 0,5 u_n + 3. 1) Calculer u_1 et u_2. 2) On pose v_n = u_n − 6. Montrer que (v_n) est géométrique et donner sa raison. 3) En déduire u_n en fonction de n, puis la limite de (u_n).
- **Domaine / niveau demandé** : Maths, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer les premiers termes d'une suite définie par récurrence ; Reconnaître une suite géométrique à partir d'une suite auxiliaire ; Exprimer le terme général puis passer à la limite

## Plan

1. Le problème et la méthode (explain, 40 s)
2. 1) Calculer u_1 et u_2 (question, 40 s)
3. 2) Montrer que (v_n) est géométrique (question, 50 s)
4. 3) Exprimer u_n puis la limite (question, 50 s)
5. À retenir (explain, 30 s)

## Étape 1 : Le problème et la méthode

- « Une suite définie par récurrence : on part de u_0 = 2, et chaque terme se calcule à partir du précédent par la règle u_{n+1} = 0,5 u_n + 3. »
  - titre d'étape : 1. Le problème et la méthode
  - texte : **Données** : $u_0 = 2$ et $u_{n+1} = 0{,}5\,u_n + 3$.
  - texte : **Cherché** : $u_1$, $u_2$, puis $u_n$ et sa limite.
- « L'idée clé : on va chercher une suite auxiliaire v_n = u_n − 6, qui se comporte comme une suite géométrique. Cette astuce transforme une récurrence affine en une suite simple. »
  - texte : **Idée clé :** poser $v_n = u_n - 6$ pour rendre la suite géométrique.
  - box sur t_idee
- « Pourquoi 6 ? Le point fixe de la récurrence est le nombre L qui vérifie L = 0,5 L + 3, soit L = 6. Retirer ce point fixe fait disparaître la constante. »
  - formule : $$L = 0{,}5\,L + 3 \;\Longrightarrow\; 0{,}5\,L = 3 \;\Longrightarrow\; L = 6$$

## Étape 2 : 1) Calculer u_1 et u_2

- « On passe à la première question. Pour u_1, la règle relie chaque terme au précédent : on part de u_0, qui vaut 2. »
  - titre d'étape : 2. Calculer u_1 et u_2
  - texte : **Règle** : $u_{n+1} = 0{,}5\,u_n + 3$. Pour $n = 0$ : $u_1 = 0{,}5\,u_0 + 3$.
  - formule : $$u_1 = 0{,}5 \times 2 + 3 = 1 + 3 = 4$$
- « Donc u_1 vaut 4 : c'est le deuxième terme de la suite, après u_0. »
  - underline sur f_u1
  - tick sur f_u1
- « Pour u_2, on applique la même règle, mais avec n égal à 1 : le terme de départ devient u_1. »
  - formule : $$u_2 = 0{,}5\,u_1 + 3$$
  - underline sur f_u1
- « Rappel : la règle reste la même, 0,5 fois le terme précédent, plus 3. Le terme qu'on utilise maintenant, c'est celui qui vient d'être trouvé. »
  - texte : Même règle, même coefficients : $0{,}5$ et $3$.

**Question** (calcul) : Quelle est la valeur de $u_2$ ?
- Réponse attendue : 5 (± 0), calcul : `a * (a * u0 + b) + b`
- Indice 1 : Utilise la valeur de u_1 que tu viens de trouver, pas celle de u_0.
- Solution :
  - « On pourrait penser à reprendre u_0 = 2 et retrouver 4, mais ce serait faux : u_2 se calcule à partir de u_1. »
    - texte : 0,5 × 2 + 3 = 4 : c'est $u_1$, pas $u_2$.
  - « La bonne méthode : on remplace u_1 par 4 dans la règle, donc u_2 vaut 0,5 fois 4, plus 3, soit 5. »
    - strike : t_err
    - formule : $$u_2 = 0{,}5 \times 4 + 3 = 2 + 3 = 5$$
    - box sur f_u2

## Étape 3 : 2) Montrer que (v_n) est géométrique

- « C'est bien ça : j'écris le résultat. »
  - formule : $$u_2 = 0{,}5 \times 4 + 3 = 2 + 3 = 5$$
- « Pour montrer qu'une suite est géométrique, on exprime son terme suivant en fonction du terme actuel, et on cherche à obtenir un nombre fixe multiplié par ce terme. »
  - titre d'étape : 3. Montrer que (v_n) est géométrique
  - texte : **Méthode :** calculer $v_{n+1}$ et le mettre sous la forme $q \times v_n$.
- « On part de la définition de v_{n+1}, qui est u_{n+1} moins 6, puis on remplace u_{n+1} par la règle de la récurrence. »
  - formule : $$v_{n+1} = u_{n+1} - 6$$
  - formule : $$v_{n+1} = 0{,}5\,u_n + 3 - 6$$
  - underline sur t_idee
- « On simplifie les constantes : trois moins six donne moins trois. Il reste zéro virgule cinq u_n moins trois. »
  - formule : $$v_{n+1} = 0{,}5\,u_n - 3$$
- « Pour faire apparaître v_n, qui vaut u_n moins 6, on factorise par 0,5 : car 0,5 fois 6 donne bien 3. »
  - formule : $$v_{n+1} = 0{,}5\,(u_n - \,\dots)$$
  - circle sur f_v3

**Question** (completer) : Par quel nombre faut-il compléter la parenthèse : $v_{n+1} = 0{,}5\,(u_n - \dots)$ ?
- Réponse attendue : 6 (± 0), calcul : `3 / a`
- Indice 1 : Développe 0,5 × (u_n − ?) et compare avec 0,5 u_n − 3.
- Solution :
  - « On pourrait penser à écrire 3, en recopiant la constante, mais 0,5 fois 3 donne 1,5 et non 3. Il faut diviser 3 par 0,5. »
    - texte : 0,5 ($u_n$ − 3) = 0,5 $u_n$ − 1,5 ≠ 0,5 $u_n$ − 3
    - strike : t_err3
  - « Donc c'est 6 : on obtient v_{n+1} égal à 0,5 fois v_n. La suite est géométrique, de raison 0,5. »
    - formule : $$v_{n+1} = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
    - box sur f_v5

## Étape 4 : 3) Exprimer u_n puis la limite

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 6
- « Il reste à exprimer u_n. Comme (v_n) est géométrique de raison 0,5, on sait que v_n se calcule à partir de son premier terme v_0. »
  - titre d'étape : 4. Exprimer u_n puis la limite
  - texte : **Rappel :** une suite géométrique de premier terme $v_0$ et de raison $q$ vérifie $v_n = v_0 \times q^n$.
  - formule : $$v_n = v_0 \times 0{,}5^{\,n}$$
- « Le premier terme v_0 se calcule avec la définition de v_n : on prend u_0 et on lui retire 6. »
  - formule : $$v_0 = u_0 - 6$$
  - underline sur f_v0_def
- « Or u_0 vaut 2, c'est la donnée de départ. Il reste à remplacer u_0 par sa valeur dans cette égalité, puis à faire le calcul. »
  - texte : Remplacer $u_0$ par sa valeur : $u_0 = 2$.

**Question** (calcul) : Combien vaut $v_0$ ?
- Réponse attendue : -4 (± 0), calcul : `u0 - 6`
- Indice 1 : Reprends la définition v_0 = u_0 − 6 et la valeur de u_0.
- Solution :
  - « On pourrait penser à écrire 6 − 2, en inversant la soustraction, mais v_0 se lit comme u_0 moins 6. »
    - texte : 6 − 2 = 4 : on a inversé l'ordre de la soustraction.
    - strike : t_err4
  - « Donc v_0 vaut 2 moins 6, soit moins 4. Ce premier terme négatif va servir pour trouver u_n. »
    - formule : $$v_0 = 2 - 6 = −4$$
    - box sur f_v0

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$v_0 = 2 - 6 = −4$$
- « Pour finir, retenons la méthode, car elle sert pour d'autres suites de ce type. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** pour une suite affine $u_{n+1} = a\,u_n + b$ :
- « D'abord, on cherche le point fixe L, qui vérifie L égal à a L plus b. Ensuite, on pose v_n égal à u_n moins L. »
  - liste : Chercher le point fixe $L = aL + b$. ; Poser $v_n = u_n - L$ et calculer $v_{n+1}$. ; Vérifier que $v_{n+1} = a\,v_n$, donc que la suite est géométrique.
  - underline sur l_ret « point fixe »
- « Puis on écrit v_n en fonction de n, et on remonte à u_n en ajoutant L. Si a est entre moins un et un, la limite de v_n est zéro. »
  - texte : Puis $u_n = v_n + L$, et la limite de $u_n$ est $L$ si $|a| < 1$.
  - mark sur t_fin « la limite de $u_n$ est $L$ »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[2]: a question step needs a question
- s3 · s3:reprise_1 · invalide : question: question_rule: step `s3` (qcm): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s3 · s3:reprise_2 · invalide : answer question: tol 0 for 0.5: a student cannot type it exactly
- s3 · s3:reprise_3_partielle · invalide : question: question_rule: step `s3` (calcul): the previous question was `calcul` too: never the same genre twice in a row, take `predire`, `qcm`, `completer`
- s4 · suite · invalide : given beats[2]: answer_given: the value of the « À toi » question (−4) is already written (`f_v0_val`) before it, one operation away (a calculation with numbers only): « v_0 = 2 - 6 ». Give the premises (data, rule), never their application to the case asked: the student does the step that resists;

- Appels : 10, réparations : 4, escalades : 1
- Durée prévue : 3.5 min (plan), ≈ 4.2 min à la voix
- Coût : 0.1050 $
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 7 of 11 gestures aim at what the same beat just wrote
