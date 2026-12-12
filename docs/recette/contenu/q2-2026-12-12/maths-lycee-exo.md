# maths-lycee-exo : Suite arithmético-géométrique : u_{n+1} = 0,5 u_n + 3

- **Énoncé** : Terminale. On définit la suite (u_n) par u_0 = 2 et u_{n+1} = 0,5 u_n + 3. 1) Calculer u_1 et u_2. 2) On pose v_n = u_n − 6. Montrer que (v_n) est géométrique et donner sa raison. 3) En déduire u_n en fonction de n, puis la limite de (u_n).
- **Domaine / niveau demandé** : Maths, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer les premiers termes d'une suite définie par récurrence ; Montrer qu'une suite est géométrique et donner sa raison ; Exprimer le terme général à partir de la suite auxiliaire ; Déterminer la limite d'une suite géométrique de raison comprise entre −1 et 1

## Plan

1. Ce que dit l'énoncé (explain, 40 s)
2. Calculer u_1 et u_2 (question, 40 s)
3. Montrer que v_n est géométrique (question, 60 s)
4. Exprimer u_n puis sa limite (question, 60 s)
5. À retenir (explain, 30 s)

## Étape 1 : Ce que dit l'énoncé

- « On a une suite qui part de u zéro égal à deux, et chaque terme se calcule à partir du précédent : on prend la moitié, puis on ajoute trois. »
  - titre d'étape : 1. Ce que dit l'énoncé
  - texte : **Données** : $u_0 = 2$ et $u_{n+1} = 0{,}5\,u_n + 3$.
  - texte : **Cherché** : $u_1$, $u_2$, puis la raison de $v_n = u_n - 6$, puis $u_n$ et sa limite.
- « Une suite définie ainsi par récurrence est une suite dont chaque terme dépend du précédent. Pour la suite auxiliaire, on pose une nouvelle suite qui simplifie le problème. »
  - texte : **Idée clé :** on transforme la suite pour la rendre géométrique.
  - mark sur t_idee « géométrique »

## Étape 2 : Calculer u_1 et u_2

- « Passons au calcul des premiers termes. La formule dit comment passer d'un terme au suivant : on prend la moitié du précédent, puis on ajoute trois. Car c'est exactement ce que dit la récurrence. »
  - titre d'étape : 2. Calculer u_1 et u_2
  - texte : Pour passer à $u_{n+1}$, on applique : $u_{n+1} = 0{,}5\,u_n + 3$.
- « Pour trouver u un, on prend n égal à zéro. Donc on remplace u zéro par sa valeur, deux, dans la formule. »
  - formule : $$u_1 = 0{,}5 \times u_0 + 3 = 0{,}5 \times 2 + 3$$
- « Le calcul à faire tient sur une seule ligne. Il faut bien respecter l'ordre : la multiplication d'abord, puis l'addition. »
  - texte : Ordre : d'abord la multiplication, ensuite l'addition.
  - mark sur t_ordre « d'abord la multiplication »
- « À toi de jouer. Tu as tout ce qu'il faut au tableau. »

**Question** (calcul) : Quelle est la valeur de $u_1$ ?
- Réponse attendue : 4 (± 0), calcul : `0.5*2+3`
- Indice 1 : Multiplie d'abord u_0 par 0,5, puis ajoute 3.
- Solution :
  - « On pourrait penser à ajouter 0,5 à 2, ce qui donne 2,5 : c'est faux, car la formule multiplie u zéro par 0,5. Le bon calcul donne 0,5 fois 2, soit 1, puis 1 plus 3, soit 4. »
    - circle sur t_ordre
    - formule : $$u_1 = 0{,}5 \times 2 + 3 = 1 + 3 = 4$$
    - tick sur f_u1_sol
    - box sur f_u1_sol

## Étape 3 : Montrer que v_n est géométrique

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 4
- « Passons à la suite v. Pour montrer qu'elle est géométrique, on compare v indice n plus un à v indice n, car une suite géométrique se multiplie toujours par le même nombre. »
  - titre d'étape : 3. Montrer que v_n est géométrique
  - texte : **Définition :** ($v_n$) est géométrique si $v_{n+1} = q \times v_n$ pour un nombre $q$ fixe, la **raison**.
- « Par définition de v, on remplace n par n plus un. On obtient v indice n plus un égale u indice n plus un moins six. »
  - formule : $$v_{n+1} = u_{n+1} - 6$$
- « Ensuite on remplace u indice n plus un par la formule de la récurrence. Les parenthèses sont là pour ne rien oublier. »
  - formule : $$v_{n+1} = (0{,}5\,u_n + 3) - 6$$
- « Tout est au tableau : la nouvelle expression et la définition de v indice n. À toi de jouer. »

Mot nouveau : **raison** : Le nombre par lequel on multiplie pour passer d'un terme au suivant.

**Question** (qcm) : Quelle est la raison $q$ de la suite $(v_n)$ ?
  - 1. 3
  - 2. 0,5
  - 3. −3
- Réponse attendue : choix 2 : 0,5
- Indice 1 : Regarde ce qui reste de $0{,}5\,u_n$ une fois le $-6$ regroupé avec le $+3$. Peux-tu le factoriser en $v_n$ ?
- Solution :
  - « On pourrait penser à 3, la constante de la formule, mais ce n'est pas la raison. On a 0,5 u_n moins 3, qu'on factorise par 0,5 : 0,5 fois (u_n moins 6), soit 0,5 fois v_n. La raison vaut bien 0,5. »
    - circle sur f_v2
    - formule : $$v_{n+1} = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
    - tick sur f_res
    - box sur f_res

## Étape 4 : Exprimer u_n puis sa limite

- « C'est bien ça : j'écris la réponse. »
  - formule : $$v_{n+1} = 0{,}5\,(u_n - 6) = 0{,}5\,v_n$$
- « Il reste à trouver u indice n. Comme v est géométrique de raison 0,5, on sait que v indice n vaut v zéro fois 0,5 puissance n. »
  - titre d'étape : 4. Exprimer u_n puis sa limite
  - texte : **Formule** : $v_n = v_0 \times q^n$, avec $q = 0{,}5$.
- « Car une suite géométrique se multiplie par q à chaque étape, donc on part de son premier terme, v zéro. Il faut donc connaître v zéro. »
  - figure fig_u (560×420) : vide, remplie ensuite
  - dessin line axe0 dans fig_u
  - dessin line g6 dans fig_u
  - texte dans fig_u : limite : 6
  - dessin point p0 dans fig_u
  - dessin point p1 dans fig_u
  - dessin point p2 dans fig_u
  - texte dans fig_u : u_0 = 2
  - texte dans fig_u : u_1 = 4
  - texte dans fig_u : u_2 = 5
- « Rappelle-toi la définition de v : elle part de u zéro. Tout est au tableau, et la figure montre les premiers termes qui se rapprochent de la droite. »
  - texte : **Définition** : $v_0 = u_0 - 6$.
- « À toi de jouer. »

**Question** (calcul) : Quelle est la valeur de $v_0$ ?
- Réponse attendue : -4 (± 0), calcul : `2-6`
- Indice 1 : Pour v zéro, on part de u zéro, qui vaut 2, puis on lui retire 6.
- Solution :
  - « On pourrait penser à 6 moins 2, soit 4, mais c'est l'inverse : v zéro est u zéro moins 6, donc 2 moins 6 vaut moins 4. »
    - circle sur t_v0
    - formule : $$v_0 = u_0 - 6 = 2 - 6 = −4$$
    - tick sur f_v0
    - box sur f_v0

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** −4
- « Récapitulons la méthode. On crée une suite auxiliaire v qui est géométrique, puis on revient à u en ajoutant 6, car v est u moins 6. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** : poser $v_n = u_n - 6$, montrer que $v_{n+1} = q\,v_n$, puis revenir à $u_n$.
  - mark sur t_recap « poser $v_n = u_n - 6$ »
- « Pour la forme finale, on part de v zéro égal à moins quatre, de raison un demi. Donc v indice n vaut moins quatre fois un demi puissance n. »
  - formule : $$u_n = 6 - 4\left(0{,}5\right)^n$$
- « Car zéro virgule cinq est compris entre moins un et un, ses puissances tendent vers zéro. Donc u tend vers six. »
  - figure fig_fin (560×300) : vide, remplie ensuite
  - dessin line axe_fin dans fig_fin
  - dessin line lim6 dans fig_fin
  - texte dans fig_fin : limite : 6
- « Retiens cette règle : si la raison est entre moins un et un, la suite géométrique tend vers zéro, et u tend vers six. »
  - texte : Si $-1 < q < 1$, alors $q^n \to 0$, donc $u_n \to 6$.
  - box sur t_regle

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : schema: steps[1]: a question step needs a question

- Appels : 6, réparations : 1, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 4.1 min à la voix
- Coût : 0.0102 $
- Rythme et étiquettes : steps with fewer than 3 or more than 6 beats: ['s1']
