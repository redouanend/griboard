# maths-lycee-exo : Suite arithmético-géométrique : u_{n+1} = 0,5 u_n + 3

- **Énoncé** : Terminale. On définit la suite (u_n) par u_0 = 2 et u_{n+1} = 0,5 u_n + 3. 1) Calculer u_1 et u_2. 2) On pose v_n = u_n − 6. Montrer que (v_n) est géométrique et donner sa raison. 3) En déduire u_n en fonction de n, puis la limite de (u_n).
- **Domaine / niveau demandé** : Maths, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : calculer les premiers termes d'une suite définie par récurrence ; montrer qu'une suite est géométrique par un calcul de vₙ₊₁ / vₙ ; en déduire l'expression explicite de uₙ ; trouver la limite d'une suite géométrique de raison comprise entre −1 et 1

## Plan

1. Données et objectif (explain, 35 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Calculer u₁ et u₂ (question, 45 s)
4. 2) Montrer que (vₙ) est géométrique (question, 60 s)
5. 3) Expression de uₙ (question, 50 s)
6. 3) Limite de (uₙ) (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Données et objectif

- « On a une suite où chaque terme se calcule à partir du précédent : on prend la moitié, puis on ajoute 3. C'est une récurrence. »
  - titre d'étape : Données et objectif
  - texte : **Données** : $u_0 = 2$ et $u_{n+1} = 0{,}5\,u_n + 3$.
  - texte : **Cherché** : $u_1$, $u_2$, une expression de $u_n$, puis $\lim u_n$.
- « Une suite de ce type a souvent un point fixe, la valeur où la suite se stabilise. Ici il vaut 6, et on va s'appuyer dessus avec vₙ = uₙ − 6. »
  - figure fig_suite (560×573) : vide, remplie ensuite
  - dessin axes ax dans fig_suite ; étiquettes : n · u
  - dessin line fixe dans fig_suite
- « La droite horizontale à 6 est la valeur que visent les termes. Gardons-la en tête pour la suite. »
  - texte dans fig_suite : u = 6
  - box sur t_cherche

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Voici la suite au tableau : le premier terme vaut 2, et chaque terme se déduit du précédent par la règle écrite juste au-dessus. »
  - texte : Règle : chaque terme vient du précédent, $u_{n+1} = 0{,}5\,u_n + 3$.
- « Il n'y a pas encore de formule qui donne directement uₙ en fonction de n. On a seulement cette règle qui relie deux termes voisins. »
  - dessin point p0 dans fig_suite
  - texte dans fig_suite : $u_0 = 2$
- « Le point de départ est donc u₀, placé ici à la hauteur 2, pour n égal à 0. La question porte sur les deux termes suivants. »
  - circle sur t_cherche

**Question** (methode) : Pour calculer u₁ et u₂, on fait quoi ?
  - 1. Formule explicite de $u_n$
  - 2. De proche en proche
  - 3. Multiplier u0 par 0,5
- Réponse attendue : choix 2 : De proche en proche
- Indice 1 : Tu n'as qu'une règle qui relie deux termes voisins, et un premier terme connu.
- Solution :
  - « On pourrait penser à multiplier u₀ par 0,5 : c'est faux, car la règle demande aussi d'ajouter 3 à chaque étape. »
    - texte : On pourrait multiplier u₀ par 0,5 : faux, il manque le +3.
    - strike : err
  - « La bonne démarche : partir de u₀, calculer u₁ à partir de u₀, puis u₂ à partir de u₁. Chaque terme se calcule à partir du précédent. »
    - texte : **Méthode** : calculer de proche en proche, chaque terme à partir du précédent.
    - mark sur meth « de proche en proche »

## Étape 3 : 1) Calculer u₁ et u₂

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** De proche en proche
- « On repart de u₀, qui vaut 2, et de la règle : chaque terme est la moitié du précédent, plus 3. »
  - point p0
- « La règle se lit en deux gestes : on multiplie par 0,5, puis on ajoute 3. Je garde ces deux gestes en tête. »
  - texte dans fig_suite : × 0,5 puis + 3
- « Je rappelle que u₀ vaut 2 et que la règle multiplie le terme précédent par 0,5 puis ajoute 3. »
  - circle sur t_donnees

**Question** (calcul) : Quelle est la valeur de $u_1$ ?
- Réponse attendue : 4 (± 0), calcul : `0.5*2+3`
- Indice 1 : Pars de u₀ = 2, puis applique la règle une fois.
- Solution :
  - « On pourrait penser à faire seulement 0,5 + 3, en oubliant u₀ : c'est faux, car la règle multiplie le terme précédent. »
    - texte : 0,5 + 3 : faux, on oublie u₀ = 2.
    - strike : err_2
  - « Donc on multiplie d'abord u₀ par 0,5, puis on ajoute 3 : u₁ = 4. Je place ce point sur la figure. Pour u₂, on repart de u₁ = 4 et on applique la même règle : moitié de 4, soit 2, puis plus 3. »
    - formule : $$u_1 = 0{,}5 \times 2 + 3 = 1 + 3 = 4$$
    - dessin point p1 dans fig_suite
    - box sur f_u1
    - formule : $$u_2 = 0{,}5 \times 4 + 3 = 2 + 3 = 5$$
    - tick sur f_u2

## Étape 4 : 2) Montrer que (vₙ) est géométrique

- « C'est bien ça : j'écris le résultat. »
  - formule : $$u_1 = 0{,}5 \times 2 + 3 = 1 + 3 = 4$$
  - box sur res_s2
- « Pour cette question, on pose une nouvelle suite, vₙ, qui vaut uₙ moins 6. On la construit à partir de la suite déjà au tableau. »
  - texte : On pose $v_n = u_n - 6$.
  - circle sur fixe
- « Sur la figure, l'écart entre u₀ et la droite à 6 se lit comme une flèche verticale. C'est la valeur de v₀. »
  - dessin arrow ecart dans fig_suite
  - texte dans fig_suite : v₀ = u₀ − 6
- « Le premier terme de la nouvelle suite se calcule donc à partir de u₀, par la même définition vₙ = uₙ − 6. »
  - formule : $$v_0 = u_0 - 6$$

**Question** (calcul) : Quelle est la valeur de $v_0$ ?
- Réponse attendue : -4 (± 0), calcul : `2 - 6`
- Indice 1 : Remplace u₀ par sa valeur, 2, dans vₙ = uₙ − 6.
- Solution :
  - « On pourrait penser à faire 6 − 2 : c'est faux, car vₙ = uₙ − 6 soustrait 6 à uₙ, pas l'inverse. »
    - texte : 6 − 2 : faux, c'est u₀ − 6.
    - strike : err_v
  - « Donc v₀ = 2 − 6 = −4, avec u₀ égal à 2. Ce premier terme sert de point de départ pour montrer que vₙ est géométrique. »
    - formule : $$v_0 = 2 - 6 = −4$$
    - box sur f_v0

## Étape 5 : 3) Expression de uₙ

- « C'est bien ça : j'écris le résultat. »
  - formule : $$v_0 = 2 - 6 = −4$$
  - box sur res_s3
- « On a deux relations sous les yeux : la règle de la suite et la définition de vₙ. Elles vont nous donner l'expression de uₙ. »
  - texte : Règle : $u_{n+1} = 0{,}5\,u_n + 3$, et $v_n = u_n - 6$.
  - circle sur t_donnees
- « Retranchons 6 des deux côtés de la règle, pour faire apparaître vₙ+₁ à gauche. »
  - formule : $$u_{n+1} - 6 = 0{,}5\,u_n + 3 - 6 = 0{,}5\,u_n - 3$$
- « Sur la figure, la flèche de l'écart se réduit de moitié à chaque pas : je l'annote avec le facteur. »
  - texte dans fig_suite : × 0,5 à chaque pas
- « Il reste à écrire 0,5 uₙ moins 3 à l'aide de vₙ, pour retrouver la forme d'une suite géométrique. »
  - texte : On veut écrire $0{,}5\,u_n - 3$ avec $v_n$.
  - circle sur f_m6

**Question** (calcul) : Quelle est la raison $q$ de la suite $(v_n)$ ?
- Réponse attendue : 0.5 (± 0.005), calcul : `0.5`
- Indice 1 : Regarde le facteur qui multiplie uₙ dans la règle : c'est lui qui reste devant vₙ.
- Solution :
  - « On pourrait penser à 3, le nombre ajouté dans la règle : c'est faux, car 3 s'ajoute et ne se multiplie pas. »
    - texte : 3 : faux, c'est ce qu'on ajoute, pas ce qu'on multiplie.
    - strike : err_q
  - « Factorisons par 0,5 : 0,5 uₙ moins 3 vaut 0,5 fois uₙ moins 6, donc uₙ+₁ moins 6 égale 0,5 fois vₙ. »
    - formule : $$v_{n+1} = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
    - box sur f_fact

## Étape 6 : 3) Limite de (uₙ)

- « C'est bien ça : j'écris le résultat. »
  - formule : $$v_{n+1} = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
- « Il reste à savoir où va la suite quand n devient très grand. Pour cela, on exprime vₙ à partir de son premier terme et de sa raison. »
  - formule : $$v_n = v_0 \times q^n = −4 \times 0{,}5^n$$
- « Comme uₙ = vₙ + 6, il suffit de remplacer vₙ par son expression pour obtenir uₙ. »
  - formule : $$u_n = v_n + 6$$
  - underline sur f_un
- « La raison 0,5 est comprise entre −1 et 1. Donc 0,5 puissance n se rapproche de zéro quand n grandit. »
  - texte : Pour $-1 < q < 1$ : $q^n \to 0$ quand $n \to +\infty$.
  - mark sur t_lim_prem « $q^n \to 0$ »

**Question** (calcul) : Quelle est la limite de la suite $(u_n)$ quand $n$ tend vers $+\infty$ ?
- Réponse attendue : 6 (± 0), calcul : `6`
- Indice 1 : Regarde le terme 4 × 0,5 puissance n : que devient-il quand n est très grand ?
- Solution :
  - « On pourrait penser à 0 : c'est faux, car uₙ garde le terme 6, qui ne disparaît pas quand n grandit. »
    - texte : 0 : faux, le terme 6 reste.
    - strike : err_lim
  - « Le terme 4 × 0,5 puissance n tend vers 0, donc uₙ tend vers 6. La limite de la suite (uₙ) est 6. »
    - formule : $$\lim_{n \to +\infty} u_n = 6 - 0 = 6$$
    - box sur f_lim

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\lim_{n \to +\infty} u_n = 6 - 0 = 6$$
  - box sur res_s5
- « Tu as trouvé la limite, et tu as vu pourquoi elle se calcule ainsi. Retenons la méthode, pour les suites de ce type. »
  - titre d'étape : À retenir
- « D'abord, on cherche une suite auxiliaire vₙ = uₙ − a, dont la règle est purement multiplicative : c'est la définition de la suite géométrique. »
  - liste : Chercher le point fixe a, où la suite se stabilise. ; Poser vₙ = uₙ − a et montrer que vₙ₊₁ = q·vₙ. ; Écrire vₙ = v₀ · qⁿ, puis revenir à uₙ = vₙ + a. ; Si −1 < q < 1, qⁿ tend vers 0 : la limite de uₙ est a.
- « Chaque étape a une raison : on retranche le point fixe pour que le terme constant disparaisse, et la raison q dit où la suite va. »
  - underline sur l_retenir « Si −1 < q < 1 »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : question: question_rule: step `s2` (calcul): the solution is short: 2 beats at most
- s4 · suite · invalide : answer question: tol 0 for 0.5: a student cannot type it exactly
- s5 · suite · invalide : given beats[1]: answer_given: the value of the « À toi » question (6) is already written (`f_un`) before it, stated: « u_n = 6 - 4 \times 0{,}5^n ». Give the premises (data, rule), never their application to the case asked: the student does the step that resists; the value comes in the solution

Retiré par le code :

- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (0,5) is one operation away from numbers already written in the step (3 ÷ 6): the student must do the step tha

- Appels : 10, réparations : 3, escalades : 0
- Durée prévue : 5.1 min (plan), ≈ 5.9 min à la voix
- Coût : 0.0186 $
- Rythme et étiquettes : lesson ≈ 5.4 min of voice (target 3 to 4 min for moyen) ; plan of 5.1 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 10 of 17 gestures aim at what the same beat just wrote ; box: more than one box in s3, s4
