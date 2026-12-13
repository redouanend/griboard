# maths-sup : Diagonaliser A = [[4, 1], [2, 3]] et calculer Aⁿ

- **Énoncé** : L2 maths : diagonaliser la matrice A = [[4, 1], [2, 3]] (valeurs propres, vecteurs propres, matrices P et D) puis en déduire A^n
- **Domaine / niveau demandé** : Maths, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer les valeurs propres par le polynôme caractéristique ; Déterminer les vecteurs propres associés ; Construire P et D avec A = PDP⁻¹ ; Exprimer Aⁿ à l'aide de P et D

## Plan

1. 1) Le problème et l'idée de diagonalisation (explain, 40 s)
2. 2) À ton avis, on fait quoi ? (question, 45 s)
3. 2) Valeurs propres : résoudre det(A − λI) = 0 (question, 50 s)
4. 3) À toi : trouver le polynôme caractéristique (question, 40 s)
5. 4) Vecteurs propres pour λ = 2 et λ = 5 (question, 50 s)
6. 5) Construire P, D et écrire A = PDP⁻¹ (question, 45 s)
7. 6) Calculer Aⁿ grâce à la diagonalisation (question, 45 s)
8. À retenir (explain, 25 s)

## Étape 1 : 1) Le problème et l'idée de diagonalisation

- « On veut calculer la puissance Aⁿ d'une matrice, ce qui serait long à force de multiplier. L'idée : si on change de base, A devient diagonale, et les puissances d'une matrice diagonale se calculent facilement. »
  - titre d'étape : 1. Le problème et l'idée
  - texte : Diagonaliser $A = \begin{pmatrix}4&1\\2&3\end{pmatrix}$, puis calculer $A^n$.
  - formule : $$A = P\,D\,P^{-1} \quad\Rightarrow\quad A^n = P\,D^n\,P^{-1}$$
  - box sur f_idee
- « Ici, D sera diagonale, donc D puissance n se réduit à élever chaque coefficient de la diagonale à la puissance n. »
  - texte : **Données** : $A$ de taille $2\times2$. **Cherché** : $\lambda$, $P$, $D$, puis $A^n$.
  - mark sur t_diag « Cherché »

## Étape 2 : 2) À ton avis, on fait quoi ?

- « On cherche des vecteurs que la matrice A ne fait qu'étirer, sans les tourner. Pour un vecteur v non nul, on veut que A v soit égal à λ v, où λ est un nombre. »
  - titre d'étape : 2. Valeurs propres
  - formule : $$A\,v = \lambda\,v \quad\text{avec}\quad v \neq 0$$
- « Ce λ s'appelle une valeur propre, et le vecteur v associé s'appelle un vecteur propre. Les deux sont inconnus au départ. »
  - texte : **Inconnues** : λ et v. **Donnée** : la matrice $A$.
  - mark sur t_inc « Inconnues »
- « Le problème, c'est que l'équation mélange la matrice et le vecteur. Il faut une méthode qui ne laisse apparaître que le nombre λ. »
  - texte : Trouver d'abord les λ, sans v.
  - underline sur t_pb « sans v »

**Question** (methode) : Pour trouver les valeurs propres λ, quelle démarche suis-tu ?
  - 1. Calculer A² pour λ
  - 2. det(A − λI) = 0
  - 3. A − λ = 0 terme à terme
- Réponse attendue : choix 2 : det(A − λI) = 0
- Indice 1 : Pense à ce qui doit se passer pour que v non nul existe.
- Solution :
  - « On pourrait penser à annuler A moins λ terme à terme. Ce serait faux : A − λI est une matrice, et ses termes ne sont pas tous égaux à zéro pour un même λ. »
    - texte : On pourrait penser à $A - \lambda = 0$ terme à terme.
    - strike : t_err
  - « La bonne démarche : le système (A − λI) v = 0 a une solution v non nulle seulement si son déterminant est nul. On résout donc det(A − λI) = 0 pour trouver λ. »
    - formule : $$(A - \lambda I)\,v = 0 \;\Rightarrow\; \det(A - \lambda I) = 0$$
    - box sur f_bonne

## Étape 3 : 2) Valeurs propres : résoudre det(A − λI) = 0

- « C'est bien ça : j'écris la réponse. »
  - formule : $$(A - \lambda I)\,v = 0 \;\Rightarrow\; \det(A - \lambda I) = 0$$
- « On écrit la matrice A moins λ fois l'identité : on retire λ sur chaque coefficient de la diagonale, et on garde les autres coefficients. »
  - titre d'étape : 3. Résoudre le déterminant
  - formule : $$A - \lambda I = \begin{pmatrix}4-\lambda&1\\2&3-\lambda\end{pmatrix}$$
- « Pour une matrice 2 × 2 de la forme a b, c d, le déterminant vaut a fois d, moins b fois c. Ce sont les produits en croix. »
  - formule : $$\det\begin{pmatrix}p&q\\r&s\end{pmatrix} = ps - qr$$
  - underline sur f_detrule
- « Le déterminant de A moins λ I est donc un polynôme en λ, de degré deux. On cherche les λ qui l'annulent. »
  - circle sur f_am

**Question** (calcul) : Avec ce déterminant, quelle est la plus petite valeur propre λ ?
- Réponse attendue : 2 (± 0), calcul : `(7 - sqrt(49 - 40)) / 2`
- Indice 1 : Développe (4 − λ)(3 − λ), puis retranche 1 × 2 et cherche les racines du polynôme.
- Solution :
  - « On pourrait penser à oublier le produit 1 fois 2 et à ne garder que (4 − λ)(3 − λ). Ce serait faux : le déterminant doit retrancher ce produit croisé. »
    - texte : On pourrait oublier $1 \times 2$ dans le déterminant.
    - strike : t_err2
  - « Avec le produit croisé retranché, on obtient λ² − 7λ + 10, qui se factorise en (λ − 2)(λ − 5). Les valeurs propres sont donc 2 et 5, la plus petite est 2. »
    - formule : $$(4-\lambda)(3-\lambda) - 2 = \lambda^2 - 7\lambda + 10 = (\lambda - 2)(\lambda - 5)$$
    - box sur f_poly

## Étape 4 : 3) À toi : trouver le polynôme caractéristique

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 2
- « Reprenons le déterminant : le produit des coefficients de la diagonale, moins le produit croisé. »
  - titre d'étape : 4. Le polynôme caractéristique
  - formule : $$\det(A - \lambda I) = (4-\lambda)(3-\lambda) - 1 \times 2$$
- « Le produit des deux termes de la diagonale vaut (4 − λ)(3 − λ). Il faut développer ce produit, puis retrancher le produit croisé 1 fois 2. »
  - underline sur f_det2

**Question** (calcul) : Une fois développé, quel est le terme constant du polynôme (celui sans λ) ?
- Réponse attendue : 10 (± 0), calcul : `4*3-2`
- Indice 1 : Le terme constant vient seulement de 4 fois 3, puis du produit croisé retranché.
- Solution :
  - « On pourrait penser que le terme constant vaut 12, en oubliant le produit croisé. Ce serait faux : le déterminant retranche 1 fois 2, donc il faut enlever 2. »
    - texte : On pourrait garder 12 et oublier $1 \times 2$.
    - strike : t_err3
  - « Le terme constant est donc 4 fois 3, moins 2, ce qui fait 10. C'est bien le constant de λ² − 7λ + 10. »
    - formule : $$4 \times 3 - 1 \times 2 = 12 - 2 = 10$$
    - box sur f_c

## Étape 5 : 4) Vecteurs propres pour λ = 2 et λ = 5

- « C'est bien ça : j'écris le résultat. »
  - formule : $$4 \times 3 - 1 \times 2 = 12 - 2 = 10$$
- « Pour une valeur propre, on remplace λ dans A moins λ I, puis on cherche les vecteurs v = (x, y) qui annulent ce système. »
  - titre d'étape : 5. Vecteurs propres pour λ = 2
  - formule : $$A - 2I = \begin{pmatrix}2&1\\2&1\end{pmatrix}$$
- « La première ligne donne l'équation 2x + y = 0. Les deux lignes disent la même chose, donc une seule équation suffit. »
  - formule : $$2x + y = 0$$
  - underline sur f_eq2

**Question** (calcul) : Pour λ = 2, si x = 1, combien vaut y ?
- Réponse attendue : -2 (± 0), calcul : `-2*1`
- Indice 1 : Isole y dans 2x + y = 0, puis remplace x par 1.
- Solution :
  - « On pourrait penser que y vaut 2, en oubliant le signe moins. Ce serait faux : de 2x + y = 0 on tire y = −2x, donc y vaut −2 quand x vaut 1. »
    - texte : On pourrait écrire $y = 2$ en oubliant le signe.
    - strike : t_err4
  - « Donc le vecteur propre associé à λ = 2 est (1, −2) à un facteur près. »
    - formule : $$v_2 = \begin{pmatrix}1\\-2\end{pmatrix}$$
    - box sur f_v2

## Étape 6 : 5) Construire P, D et écrire A = PDP⁻¹

- « C'est bien ça : j'écris le résultat. »
  - formule : $$v_2 = \begin{pmatrix}1\\-2\end{pmatrix}$$
- « Même méthode pour la deuxième valeur propre, λ = 5 : on remplace λ dans A moins λ I. »
  - titre d'étape : 6. Vecteurs propres pour λ = 5
  - formule : $$A - 5I = \begin{pmatrix}-1&1\\2&-2\end{pmatrix}$$
- « La première ligne donne l'équation −x + y = 0. La deuxième ligne est son double, elle ne apporte rien de nouveau. »
  - formule : $$-x + y = 0$$
  - underline sur f_eq5

**Question** (calcul) : Pour λ = 5, si x = 1, combien vaut y ?
- Réponse attendue : 1 (± 0), calcul : `1`
- Indice 1 : Isole y dans −x + y = 0, puis remplace x par 1.
- Solution :
  - « On pourrait penser que y vaut −1, en oubliant de passer le −x de l'autre côté. Ce serait faux : de −x + y = 0 on tire y = x, donc y vaut 1. »
    - texte : On pourrait écrire $y = -1$ en oubliant le signe de $-x$.
    - strike : t_err5
  - « Le vecteur propre associé à λ = 5 est donc (1, 1). On range les deux vecteurs en colonnes dans P, et les valeurs propres dans D. »
    - formule : $$v_5 = \begin{pmatrix}1\\1\end{pmatrix}$$
    - box sur f_v5
    - formule : $$P = \begin{pmatrix}1&1\\-2&1\end{pmatrix},\quad D = \begin{pmatrix}2&0\\0&5\end{pmatrix}$$

## Étape 7 : 6) Calculer Aⁿ grâce à la diagonalisation

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 1
- « Pour calculer Aⁿ, on passe par P et D : on remplace A par P D P⁻¹ dans chaque facteur, et les P⁻¹ P intérieurs s'annulent. »
  - titre d'étape : 7. Calculer Aⁿ
  - formule : $$A^n = (PDP^{-1})^n = P\,D^n\,P^{-1}$$
  - box sur f_an
- « Comme D est diagonale, D puissance n garde la diagonale et élève chaque coefficient à la puissance n. »
  - formule : $$D^n = \begin{pmatrix}2^n&0\\0&5^n\end{pmatrix}$$
  - underline sur f_dn
- « Il reste à calculer P⁻¹. Pour une matrice 2 × 2, la formule de l'inverse passe par le déterminant de P, placé au dénominateur. »
  - formule : $$P = \begin{pmatrix}1&1\\-2&1\end{pmatrix}$$
  - circle sur f_pmat

**Question** (calcul) : Calcule det(P) pour P = [[1, 1], [−2, 1]].
- Réponse attendue : 3 (± 0), calcul : `1*1 - 1*(-2)`
- Indice 1 : Pour une matrice [[p, q], [r, s]], le déterminant vaut ps − qr. Ici q = 1 et r = −2.
- Solution :
  - « On pourrait penser à 1 × 1 − 1 × 2, en oubliant le signe moins de −2. Ce serait faux : r vaut −2, donc −qr vaut +2, et le déterminant n'est pas nul. »
    - texte : On pourrait écrire $1 \times 1 - 1 \times 2 = -1$.
    - strike : t_err6
  - « Le déterminant vaut donc 1 fois 1, moins 1 fois moins 2, soit 3. Comme il est non nul, P est inversible. »
    - formule : $$\det P = 1\times1 - 1\times(−2) = 3$$
    - box sur f_detp

## Étape 8 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\det P = 1\times1 - 1\times(−2) = 3$$
- « Voici la méthode à retenir, en quatre temps, pour n'importe quelle matrice carrée diagonalisable. »
  - titre d'étape : 8. À retenir
  - liste : Résoudre det(A − λI) = 0 pour trouver les valeurs propres λ. ; Pour chaque λ, résoudre (A − λI)v = 0 pour trouver les vecteurs propres v. ; Mettre les vecteurs propres en colonnes dans P, et les λ sur la diagonale de D. ; Écrire Aⁿ = P Dⁿ P⁻¹, puis calculer Dⁿ coefficient par coefficient.
- « Chaque étape prépare la suivante : sans les valeurs propres, pas de vecteurs ; sans P, pas de P⁻¹. »
  - texte : Ordre à garder : λ, puis v, puis P et D, puis Aⁿ.
  - underline sur t_ordre « Ordre à garder »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : schema: steps[2]{s2}.beats[2].do[0].id: element 'f_bonne' only exists in the solution of step 's2_m'
- s6 · suite · invalide : schema: steps[6]{s6}.beats[2].do[0].id: element 'f_pd' only exists in the solution of step 's5'

Retiré par le code :

- s6 : signalé (one_op) : answer_given: the value of the « À toi » question (3) is one operation away from numbers already written in the step (5 − 2): the student must do the step that

- Appels : 10, réparations : 2, escalades : 0
- Durée prévue : 5.7 min (plan), ≈ 6.3 min à la voix
- Coût : 0.0153 $
- Rythme et étiquettes : lesson ≈ 5.8 min of voice (target 3 to 4 min for moyen) ; plan of 5.7 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 17 of 19 gestures aim at what the same beat just wrote ; box: more than one box in s6
