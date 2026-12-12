# maths-sup : Diagonaliser A = [[4, 1], [2, 3]] et calculer A^n

- **Énoncé** : L2 maths : diagonaliser la matrice A = [[4, 1], [2, 3]] (valeurs propres, vecteurs propres, matrices P et D) puis en déduire A^n
- **Domaine / niveau demandé** : Maths, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer les valeurs propres par le polynôme caractéristique ; Trouver les vecteurs propres associés à chaque valeur propre ; Former les matrices P et D et vérifier A = PDP⁻¹ ; Calculer P⁻¹ puis A^n par la formule A^n = P D^n P⁻¹

## Plan

1. Le problème et l'idée (explain, 40 s)
2. 1) Valeurs propres (question, 50 s)
3. Calcul du polynôme (question, 40 s)
4. 2) Vecteurs propres (question, 50 s)
5. 3) Matrices P et D (question, 45 s)
6. 4) Calcul de A^n (question, 50 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème et l'idée

- « Ton exercice demande de diagonaliser une matrice A, puis d'en déduire A à la puissance n. L'idée : si A se simplifie en une matrice diagonale D, les puissances de D sont faciles à calculer. »
  - titre d'étape : 1. Le problème et l'idée
  - texte : Diagonaliser $A = \begin{pmatrix}4&1\\2&3\end{pmatrix}$, puis calculer $A^n$.
  - formule : $$A = \begin{pmatrix}4&1\\2&3\end{pmatrix}$$
- « Diagonaliser revient à trouver une base de vecteurs propres. Dans cette base, A agit simplement, par une multiplication sur chaque axe. »
  - texte : **Idée clé :** on cherche $P$ et $D$ tels que $A = PDP^{-1}$, avec $D$ diagonale.
  - box sur t_idee

## Étape 2 : 1) Valeurs propres

- « Une valeur propre est un nombre λ pour lequel A multiplie un vecteur non nul sans le tourner. Pour la trouver, on part de la matrice A moins λ fois l'identité. »
  - titre d'étape : 2) Valeurs propres
  - texte : **Définition :** $A x = \lambda x$, avec $x \neq 0$.
  - formule : $$A-\lambda I=\begin{pmatrix}4-\lambda&1\\2&3-\lambda\end{pmatrix}$$
- « Si x n'est pas nul, la matrice A moins λ I ne peut pas être inversible. Son déterminant doit donc être nul. »
  - formule : $$\det(A-\lambda I)=0$$
  - underline sur m_dec
- « Pour une matrice deux par deux, le déterminant se calcule en multipliant les diagonales, puis en soustrayant le produit des deux termes restants. »
  - texte : Règle : $\det\begin{pmatrix}a&b\\c&d\end{pmatrix}=ad-bc$
  - mark sur t_rule « $\det\begin{pmatrix}a&b\\c&d\end{pmatrix}=ad-bc$ »

**Question** (qcm) : Quel est le polynôme caractéristique de A ?
  - 1. λ² − 7λ + 14
  - 2. λ² − 7λ + 10
  - 3. λ² + 7λ + 10
- Réponse attendue : choix 2 : λ² − 7λ + 10
- Indice 1 : Multiplie les deux diagonales de A − λI, puis soustrais le produit des deux autres termes.
- Solution :
  - « On pourrait oublier le moins devant le produit des termes 1 et 2 : on obtiendrait λ² − 7λ + 14. C'est faux, car on soustrait bien le produit 2 fois 1, soit 2. »
    - texte : Erreur : oublier de soustraire 2, donc $\lambda^2-7\lambda+14$.
    - strike : t_err
  - « Avec (4 − λ)(3 − λ), puis moins 2, on obtient le bon polynôme. »
    - formule : $$\det(A-\lambda I)=(4-\lambda)(3-\lambda)-2=\lambda^2-7\lambda+10$$
    - box sur m_poly

## Étape 3 : Calcul du polynôme

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\det(A-\lambda I)=(4-\lambda)(3-\lambda)-2=\lambda^2-7\lambda+10$$
- « Il reste à trouver les valeurs de λ qui annulent ce polynôme. C'est une équation du second degré, qu'on résout avec le discriminant. »
  - titre d'étape : 3) Calcul du polynôme
  - formule : $$\lambda^2-7\lambda+10=0$$
- « Pour une équation de la forme a λ² + b λ + c égale zéro, on calcule d'abord le discriminant, puis les racines. »
  - formule : $$\Delta=b^2-4ac,\qquad \lambda=\frac{-b\pm\sqrt{\Delta}}{2a}$$
  - underline sur m_rule
- « Le signe de Delta indique combien de racines réelles existent : deux si Delta est strictement positif, aucune s'il est négatif. »
  - texte : Δ > 0 : deux racines réelles distinctes.
  - mark sur t_sign « deux racines réelles distinctes »

**Question** (calcul) : Quelle est la plus grande valeur propre de A ?
- Réponse attendue : 5 (± 0), calcul : `(7 + sqrt(49 - 40)) / 2`
- Indice 1 : Calcule d'abord Δ = b² − 4ac avec a = 1, b = −7 et c = 10.
- Solution :
  - « On pourrait penser à prendre (7 − 3) / 2, soit 2, comme plus grande racine. C'est faux : avec le signe plus, on obtient (7 + 3) / 2, soit 5, qui est bien plus grand que 2. »
    - texte : Erreur : garder le signe moins, donc $\frac{7-3}{2}=2$.
    - strike : t_err_2
  - « La plus grande racine vient du signe plus, ce qui donne bien cinq. »
    - formule : $$\lambda_1=\frac{7+\sqrt{9}}{2}=\frac{7+3}{2}=5$$
    - box sur m_lambda1

## Étape 4 : 2) Vecteurs propres

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\lambda_1=\frac{7+\sqrt{9}}{2}=\frac{7+3}{2}=5$$
- « Pour chaque valeur propre, on cherche un vecteur x non nul qui vérifie (A − λI) x = 0. Ce vecteur s'appelle un vecteur propre. »
  - titre d'étape : 2) Vecteurs propres
  - formule : $$(A-\lambda I)\,x=0,\qquad x\neq 0$$
  - underline sur m_vp
- « Pour une valeur propre donnée, ce système a une infinité de solutions : ses lignes sont proportionnelles. On garde donc une seule direction. »
  - texte : Un vecteur propre est défini à un facteur près.
  - mark sur t_dir « à un facteur près »

**Question** (qcm) : Quel vecteur est un vecteur propre de A pour λ = 5 ?
  - 1. (1, 1)
  - 2. (1, −2)
  - 3. (2, 1)
- Réponse attendue : choix 1 : (1, 1)
- Indice 1 : Remplace λ par 5 dans A − λI, puis cherche les vecteurs (x, y) qui annulent les deux lignes.
- Solution :
  - « On pourrait penser à prendre (1, −2), qui vient du calcul pour λ = 2. C'est faux : A(1, −2) donne (2, −4), soit 2 fois (1, −2), donc ce vecteur correspond à λ = 2. »
    - texte : Erreur : prendre $(1,-2)$, qui est associé à $\lambda=2$.
    - strike : t_err_3
  - « Pour (1, 1), on vérifie : A(1, 1) donne (5, 5), soit 5 fois (1, 1). C'est bien un vecteur propre pour λ = 5. »
    - formule : $$A\begin{pmatrix}1\\1\end{pmatrix}=\begin{pmatrix}5\\5\end{pmatrix}=5\begin{pmatrix}1\\1\end{pmatrix}$$
    - box sur m_v1

## Étape 5 : 3) Matrices P et D

- « C'est bien ça : j'écris la réponse. »
  - formule : $$A\begin{pmatrix}1\\1\end{pmatrix}=\begin{pmatrix}5\\5\end{pmatrix}=5\begin{pmatrix}1\\1\end{pmatrix}$$
- « On range les deux vecteurs propres en colonnes dans une matrice P. Le vecteur (1, −2) convient pour λ = 2, car A(1, −2) donne (2, −4), soit 2 fois (1, −2). »
  - titre d'étape : 3) Matrices P et D
  - formule : $$P=\begin{pmatrix}1&1\\1&-2\end{pmatrix}$$
  - texte : Colonne 1 : vecteur pour λ = 5. Colonne 2 : vecteur pour λ = 2.
- « La matrice D est diagonale : elle porte les valeurs propres sur sa diagonale, dans le même ordre que les colonnes de P. »
  - formule : $$D=\begin{pmatrix}5&0\\0&2\end{pmatrix}$$
  - underline sur m_d
- « Une fois P et D écrites, il faut P inversée pour écrire A = P D P⁻¹. Calculer P⁻¹ demande d'abord le déterminant de P. »
  - texte : Déterminant : $ad-bc$, comme pour une matrice de A.
  - mark sur t_det « $ad-bc$ »

**Question** (calcul) : Combien vaut det(P) ?
- Réponse attendue : -3 (± 0), calcul : `1*(-2) - 1*1`
- Indice 1 : Dans P, a = 1, b = 1, c = 1, d = −2. Calcule ad − bc.
- Solution :
  - « On pourrait oublier le signe moins de la diagonale et écrire 1 × 2 − 1 × 1, soit 1. C'est faux : d vaut −2, donc ad vaut −2, et det(P) vaut −3. »
    - texte : Erreur : écrire $d=2$ au lieu de $d=-2$, donc $\det P=1$.
    - strike : t_err_4
  - « Avec ad égal à −2 et bc égal à 1, on obtient le bon déterminant. »
    - formule : $$\det P = (1)(−2)-(1)(1) = −3$$
    - box sur m_detp

## Étape 6 : 4) Calcul de A^n

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\det P = (1)(−2)-(1)(1) = −3$$
- « Avec P et D connues, on peut écrire A à la puissance n. Le passage par la base des vecteurs propres donne la formule clé. »
  - titre d'étape : 4) Calcul de A^n
  - formule : $$A^n = P\,D^n\,P^{-1}$$
  - underline sur m_an
- « Le produit de deux matrices diagonales se fait terme à terme sur la diagonale. Donc chaque coefficient de D est élevé à la puissance n. »
  - texte : Diagonale : chaque terme est élevé à la puissance $n$.
  - mark sur t_diag « élevé à la puissance $n$ »

**Question** (qcm) : Quelle est la matrice $D^n$ ?
  - 1. diag(5n, 2n)
  - 2. diag(5^n, 2^n)
  - 3. diag(5·n, 2·n)
- Réponse attendue : choix 2 : diag(5^n, 2^n)
- Indice 1 : Chaque coefficient diagonal de D est élevé à la puissance n, pas multiplié par n.
- Solution :
  - « On pourrait penser à multiplier chaque coefficient par n, donc 5n et 2n. C'est faux : D^n se calcule en puissance, car D² vaut diag(25, 4), pas diag(10, 4). »
    - texte : Erreur : multiplier par $n$ au lieu d'élever à la puissance $n$.
    - strike : t_err_5
  - « Chaque coefficient est donc élevé à la puissance n, ce qui donne la matrice D puissance n. »
    - formule : $$D^n=\begin{pmatrix}5^n&0\\0&2^n\end{pmatrix}$$
    - box sur m_dn

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$D^n=\begin{pmatrix}5^n&0\\0&2^n\end{pmatrix}$$
- « Retiens la méthode, car elle marche pour toute matrice diagonalisable. D'abord, les valeurs propres viennent de det(A − λI) = 0. »
  - titre d'étape : À retenir
  - liste : **Valeurs propres** : résoudre $\det(A-\lambda I)=0$. ; **Vecteurs propres** : pour chaque λ, résoudre $(A-\lambda I)x=0$ avec $x\neq 0$. ; **Matrices P et D** : vecteurs propres en colonnes de P, valeurs propres sur la diagonale de D, dans le même ordre. ; **Vérification** : contrôler que $AP=PD$ avant de calculer $P^{-1}$.
- « Ensuite, la puissance se calcule vite : A puissance n vaut P, D puissance n, puis P inversée. Cette formule ne sert que si P est inversible, donc si ses colonnes sont indépendantes. »
  - texte : **Puissance** : $A^n = P\,D^n\,P^{-1}$, avec $D^n$ diagonale aux puissances $n$.
  - mark sur t_last « $A^n = P\,D^n\,P^{-1}$ »

## Contrôles et coût

Aucun refus.

- Appels : 7, réparations : 0, escalades : 0
- Durée prévue : 5.1 min (plan), ≈ 5.4 min à la voix
- Coût : 0.0123 $
- Rythme et étiquettes : lesson ≈ 5.0 min of voice (target 3 to 4 min for moyen) ; plan of 5.1 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 17 of 17 gestures aim at what the same beat just wrote
