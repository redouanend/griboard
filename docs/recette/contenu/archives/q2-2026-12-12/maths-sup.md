# maths-sup : Diagonaliser A = [[4, 1], [2, 3]] puis calculer Aⁿ

- **Énoncé** : L2 maths : diagonaliser la matrice A = [[4, 1], [2, 3]] (valeurs propres, vecteurs propres, matrices P et D) puis en déduire A^n
- **Domaine / niveau demandé** : Maths, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : valeurs propres par le polynôme caractéristique ; vecteurs propres associés à chaque valeur propre ; construction de P et D avec A = PDP⁻¹ ; puissance Aⁿ = PDⁿP⁻¹

## Plan

1. Le problème (explain, 40 s)
2. Valeurs propres : det(A − λI) = 0 (question, 50 s)
3. Vecteurs propres pour chaque valeur (question, 60 s)
4. Les matrices P et D (question, 40 s)
5. Calculer Aⁿ grâce à P et D (question, 50 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « On veut diagonaliser la matrice A, c'est-à-dire trouver une base dans laquelle elle devient diagonale, ce qui rend les puissances faciles à calculer. »
  - titre d'étape : 1. Le problème
  - texte : Matrice : $A = \begin{pmatrix}4&1\\2&3\end{pmatrix}$. **Données** : A. **Cherché** : valeurs propres, vecteurs propres, P, D, puis $A^n$.
  - box sur t_enonce
- « L'idée de la méthode : chercher les vecteurs qui ne changent de direction que par un facteur, les vecteurs propres. »
  - texte : **Idée clé :** un vecteur propre $v$ vérifie $Av = \lambda v$, avec $\lambda$ la valeur propre.
  - mark sur t_idee « un vecteur propre »

## Étape 2 : Valeurs propres : det(A − λI) = 0

- « Pour une valeur propre, on remplace Av par λ fois v, où λ est un nombre. Or une matrice ne se soustrait pas directement à un nombre : il faut le transformer en matrice. »
  - titre d'étape : 2. Valeurs propres
  - texte : Il faut écrire $\lambda$ comme une matrice : $\lambda I$, où $I$ est la matrice identité.
- « Ainsi Av = λv devient (A − λI) v = 0. Comme le vecteur v est non nul, la matrice A − λI doit annuler un vecteur non nul. »
  - formule : $$Av = \lambda v \quad\text{donc}\quad (A - \lambda I)\,v = 0$$
  - underline sur f_av
- « Voici la matrice A − λI, écrite case par case, avec 4 − λ et 3 − λ sur la diagonale. »
  - formule : $$A - \lambda I = \begin{pmatrix} 4-\lambda & 1 \\ 2 & 3-\lambda \end{pmatrix}$$
- « Tu as maintenant la matrice A − λI et la condition sur v. À toi de jouer. »

Mot nouveau : **valeur propre** : Nombre λ tel que A agit sur un vecteur v comme une simple multiplication par λ.

**Question** (qcm) : Quelle équation faut-il écrire pour trouver les valeurs propres λ ?
  - 1. det(A − λI) = 0
  - 2. A = λI
  - 3. det(A) = λ
- Réponse attendue : choix 1 : det(A − λI) = 0
- Indice 1 : Rappelle-toi : une matrice qui envoie un vecteur non nul sur zéro n'est pas inversible.
- Solution :
  - « On pourrait penser à A = λI, mais c'est faux : λI est une matrice très particulière, et ce n'est pas la condition ici. La bonne équation est det(A − λI) = 0, car une matrice non inversible annule un vecteur non nul. »
    - texte : On pourrait penser à A = λI : faux, ce n'est pas la condition.
    - circle sur t_err
    - formule : $$\det(A - \lambda I) = 0$$
    - box sur f_good

## Étape 3 : Vecteurs propres pour chaque valeur

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\det(A - \lambda I) = 0$$
- « Pour trouver les valeurs propres, on calcule le déterminant de A − λI. On obtient un polynôme du second degré en λ, qu'on développe ligne par ligne. »
  - titre d'étape : 3. Vecteurs propres
  - formule : $$\det(A-\lambda I) = (4-\lambda)(3-\lambda) - 2 = \lambda^2 - 7\lambda + 10$$
- « Ce polynôme doit s'annuler. Ses racines sont deux et cinq : ce sont les deux valeurs propres de A. »
  - formule : $$\lambda^2-7\lambda+10=0 \quad\text{donc}\quad \lambda_1 = 2,\ \lambda_2 = 5$$
  - box sur f_roots
- « Pour chaque valeur propre, on cherche un vecteur v non nul tel que (A − λI) v = 0. Prenons λ égal à cinq. »
  - formule : $$A - 5I = \begin{pmatrix}-1 & 1 \\ 2 & −2\end{pmatrix}$$
- « La première ligne donne l'équation −v₁ + v₂ = 0 : elle relie les deux composantes de v. »
  - formule : $$-v_1 + v_2 = 0$$
  - underline sur f_ligne
- « On fixe v₁ à 1 pour obtenir un vecteur précis. À toi de jouer. »

**Question** (calcul) : Avec λ = 5 et v₁ = 1, combien vaut v₂ ?
- Réponse attendue : 1 (± 0), calcul : `1`
- Indice 1 : Remplace v₁ par 1 dans l'équation −v₁ + v₂ = 0.
- Solution :
  - « On pourrait penser à v₂ = 5, la valeur propre, parce qu'elle apparaît dans la matrice. Mais la ligne donne −1 + v₂ = 0, donc v₂ = 1. »
    - texte : On pourrait penser à v₂ = 5 : faux, c'est la valeur propre, pas une composante.
    - circle sur t_err_2
    - formule : $$−1 + v_2 = 0 \quad\text{donc}\quad v_2 = 1$$
    - box sur f_v2

## Étape 4 : Les matrices P et D

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 1
- « Nous avons maintenant un vecteur propre pour chaque valeur propre. Il faut les ranger dans deux matrices, P et D. »
  - titre d'étape : 4. Les matrices P et D
  - texte : On range les vecteurs propres dans **P**, et les valeurs propres dans **D**.
- « Dans P, chaque vecteur propre devient une colonne. Dans D, chaque valeur propre se place sur la diagonale, au même rang que son vecteur. »
  - texte : Même rang : la colonne de P et la valeur de D doivent correspondre.
  - underline sur t_rang « Même rang »
- « Rappel : pour λ = 5, on a trouvé le vecteur (1 ; 1). Avec D = diag(5 ; 2), à toi de jouer. »

Mot nouveau : **matrice de passage** : Matrice P dont les colonnes sont les vecteurs propres de A.

**Question** (qcm) : Si D = diag(5 ; 2), quelle est la première colonne de P ?
  - 1. (1 ; 1)
  - 2. (1 ; −2)
  - 3. (2 ; −4)
- Réponse attendue : choix 1 : (1 ; 1)
- Indice 1 : Regarde quelle valeur propre est en première place dans D, puis son vecteur.
- Solution :
  - « On pourrait penser à (1 ; −2), parce que c'est le premier vecteur calculé. Mais la première colonne doit correspondre à 5 : c'est donc (1 ; 1). »
    - texte : On pourrait penser à (1 ; −2) : faux, c'est le vecteur de λ = 2.
    - circle sur t_err_4
  - « Donc P a pour colonnes (1 ; 1) puis (1 ; −2), et D = diag(5 ; 2) : on vérifie que AP = PD. »
    - formule : $$P = \begin{pmatrix}1&1\\1&-2\end{pmatrix}, \quad D = \begin{pmatrix}5&0\\0&2\end{pmatrix}$$
    - box sur f_p

## Étape 5 : Calculer Aⁿ grâce à P et D

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** (1 ; 1)
- « Si A égale P D P⁻¹, alors A² égale P D P⁻¹ P D P⁻¹. Comme P⁻¹ P vaut l'identité, il reste P D² P⁻¹. »
  - titre d'étape : 5. Calculer Aⁿ
  - formule : $$A^2 = PDP^{-1}\,PDP^{-1} = PD^2P^{-1}$$
  - underline sur f_a2
- « Le même raisonnement donne Aⁿ égale P Dⁿ P⁻¹ pour tout n. Le gros calcul de Aⁿ se réduit à une puissance de la matrice diagonale D. »
  - figure f_chain (560×150) : vide, remplie ensuite
  - dessin group chain_b1_b dans f_chain
  - texte dans f_chain : P
  - dessin group chain_b2_b dans f_chain
  - texte dans f_chain : Dⁿ
  - dessin group chain_b3_b dans f_chain
  - texte dans f_chain : P⁻¹
  - dessin arrow chain_a0 dans f_chain
  - dessin arrow chain_a1 dans f_chain
- « Pour une matrice diagonale, on élève chaque coefficient à la puissance n. Avec D égale diag(5 ; 2), il suffit donc de calculer les puissances de 5 et de 2. »
  - formule : $$D^n = \begin{pmatrix}5^n&0\\0&2^n\end{pmatrix}$$
  - box sur f_dn
- « Tu as D sous les yeux, et la formule Aⁿ égale P Dⁿ P⁻¹. À toi de jouer. »

**Question** (calcul) : Avec D = diag(5 ; 2), combien vaut le coefficient en haut à gauche de D² ?
- Réponse attendue : 25 (± 0), calcul : `5^2`
- Indice 1 : Pour une matrice diagonale, chaque coefficient se met au carré tout seul.
- Solution :
  - « On pourrait penser à 10, en multipliant 5 par 2. Mais D² se calcule coefficient par coefficient : le haut à gauche est 5², soit 25. »
    - texte : On pourrait penser à 10 : faux, on multiplie 5 par lui-même.
    - circle sur t_err_5
    - formule : $$D^2 = \begin{pmatrix}25&0\\0&4\end{pmatrix}$$
    - box sur f_d2

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 25
- « Pour finir, retenons la méthode complète. On écrit A sous la forme P D P⁻¹, puis on élève D à la puissance n. »
  - titre d'étape : 6. À retenir
  - texte : **Méthode** : on écrit $A = PDP^{-1}$, puis on en déduit $A^n$.
  - formule : $$A^n = P\,D^n\,P^{-1}$$
  - box sur f_ret
- « Le schéma résume les trois étapes : on passe par P, puis par Dⁿ, puis par P⁻¹. Chaque flèche se lit de gauche à droite. »
  - figure f_recap (560×150) : vide, remplie ensuite
  - dessin rect r1 dans f_recap
  - dessin rect r2 dans f_recap
  - dessin rect r3 dans f_recap
  - dessin arrow a1 dans f_recap
  - dessin arrow a2 dans f_recap
  - texte dans f_recap : P
  - texte dans f_recap : Dⁿ
  - texte dans f_recap : P⁻¹
- « Retiens-le : on diagonalise une seule fois, puis chaque puissance devient un calcul simple sur les coefficients de D. »
  - texte : Autrement dit : on ne calcule plus Aⁿ directement, seulement Dⁿ.
  - mark sur t_ret2 « seulement Dⁿ »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[1].text: 'Av = λv' is not in the text (bold marks ** left out, spaces as written) ('t_idee')

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 5.0 min à la voix
- Coût : 0.0154 $
- Rythme et étiquettes : lesson ≈ 4.6 min of voice (target 3 to 4 min for moyen) ; plan of 4.4 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
