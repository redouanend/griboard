# maths-sup : Diagonaliser A = [[4, 1], [2, 3]] puis calculer Aⁿ

- **Énoncé** : L2 maths : diagonaliser la matrice A = [[4, 1], [2, 3]] (valeurs propres, vecteurs propres, matrices P et D) puis en déduire A^n
- **Domaine / niveau demandé** : Maths, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Trouver les valeurs propres d'une matrice 2×2 ; Trouver les vecteurs propres associés ; Construire P et D, et vérifier A = PDP⁻¹ ; Déduire Aⁿ à partir de la diagonalisation

## Plan

1. Le problème (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Les valeurs propres (question, 45 s)
4. 2) À ton avis, on fait quoi pour les vecteurs propres ? (question, 30 s)
5. 3) Les vecteurs propres (question, 50 s)
6. 4) Construire P et D (question, 40 s)
7. 5) Déduire Aⁿ (question, 45 s)
8. À retenir (explain, 30 s)

## Étape 1 : Le problème

- « Pourquoi c'est utile ? Une matrice diagonale se puissance très facilement : on élève simplement chaque coefficient à la puissance n. On va donc se ramener à elle. »
  - formule : $$A = PDP^{-1} \quad\Rightarrow\quad A^n = P\,D^n\,P^{-1}$$
  - box sur f_idee
- « Pourquoi c'est utile ? Une matrice diagonale se puissance très facilement : on élève simplement chaque coefficient à la puissance n. On va donc se ramener à elle. »
  - formule : $$A = PDP^{-1} \quad\Rightarrow\quad A^n = P\,D^n\,P^{-1}$$
  - box sur f_idee_2

## Étape 2 : 1) À ton avis, on fait quoi ?

- « On reprend la matrice A, avec ses quatre coefficients : quatre et un sur la première ligne, deux et trois sur la seconde. »
  - formule : $$A = \begin{pmatrix} 4 & 1 \\ 2 & 3 \end{pmatrix}$$
- « Diagonaliser, c'est trouver des vecteurs que A ne fait que dilater, sans les tourner. Le facteur de dilatation s'appelle une valeur propre, notée λ. »
  - texte : Idée : A **étire** certains vecteurs sans les tourner.
- « Pour un vecteur v non nul, la règle est : A v égale λ v, donc (A moins λ I) v égale zéro. »
  - formule : $$Av = \lambda v \quad\Rightarrow\quad (A - \lambda I)\,v = 0$$
  - underline sur m_regle

**Question** (methode) : Pour trouver les valeurs propres λ de A, quelle démarche fais-tu ?
  - 1. Calculer A² puis diviser
  - 2. Résoudre det(A − λI) = 0
  - 3. Inverser la matrice A
- Réponse attendue : choix 2 : Résoudre det(A − λI) = 0
- Indice 1 : Regarde la règle écrite au tableau : (A − λI) v = 0 avec v non nul.
- Solution :
  - « On pourrait penser à calculer A² puis diviser, mais ça ne donne aucune équation en λ. Ce n'est pas la bonne démarche. »
    - texte : On pourrait penser à calculer A² puis diviser.
    - strike : t_err
  - « Il faut que A moins λ I annule un vecteur non nul, donc elle n'est pas inversible : son déterminant doit être nul. »
    - formule : $$\det(A - \lambda I) = 0$$
    - box sur m_det

## Étape 3 : 1) Les valeurs propres

- « Du premier coup, c'est ça. »
- « Reprenons la règle : il faut que A moins λ I ait un déterminant nul. Pour une matrice 2 par 2, le déterminant se calcule en faisant le produit des diagonales, puis en retranchant le produit des deux autres coefficients. »
  - formule : $$\det\begin{pmatrix} a & b \\ c & d \end{pmatrix} = ad - bc$$
  - underline sur m_det_form
- « Ici, a vaut quatre moins λ, b vaut un, c vaut deux, et d vaut trois moins λ. On remplace dans la formule, pour voir ce que λ doit vérifier. »
  - formule : $$\det(A - \lambda I) = (4-\lambda)(3-\lambda) - 1 \times 2$$
- « Le déterminant doit être nul, donc l'expression obtenue doit s'annuler. C'est une équation du second degré en λ, à résoudre. »

**Question** (calcul) : Quelle est la plus grande valeur propre de A ?
- Réponse attendue : 5 (± 0), calcul : `(7 + sqrt(49 - 40)) / 2`
- Indice 1 : Développe (4 − λ)(3 − λ), puis cherche deux nombres dont le produit fait 10 et la somme 7.
- Solution :
  - « On pourrait penser que les valeurs propres sont les coefficients de la diagonale, quatre et trois. Ce n'est pas le cas : le déterminant mélange les coefficients. »
    - texte : On pourrait penser que les valeurs propres sont 4 et 3.
    - strike : t_err2
  - « En développant, on obtient λ carré moins sept λ plus dix égale zéro, qui se factorise en (λ moins deux) fois (λ moins cinq). Les valeurs propres sont donc deux et cinq, la plus grande est cinq. »
    - formule : $$\lambda^2 - 7\lambda + 10 = (\lambda - 2)(\lambda - 5) = 0$$
    - formule : $$\lambda_1 = 2, \quad \lambda_2 = 5$$
    - box sur m_val

## Étape 4 : 2) À ton avis, on fait quoi pour les vecteurs propres ?

- « Du premier coup, c'est ça. »
- « On connaît maintenant les deux valeurs propres, deux et cinq. Il reste à trouver les vecteurs v qui leur correspondent. »
  - formule : $$\lambda_1 = 2, \quad \lambda_2 = 5$$
- « Rappelons la règle du tableau : pour un vecteur propre v non nul, on a (A moins λ I) v égale zéro. »
  - underline sur m_regle
- « Chaque valeur propre donne donc un système linéaire à deux inconnues, les coordonnées de v. »
  - circle sur m_vp

**Question** (methode) : Pour trouver les vecteurs propres v, quelle démarche fais-tu ?
  - 1. Calculer det(A) pour trouver v
  - 2. Remplacer λ par chaque valeur dans (A − λI) v = 0 et résoudre
  - 3. Diviser chaque coefficient de A par λ
- Réponse attendue : choix 2 : Remplacer λ par chaque valeur dans (A − λI) v = 0 et résoudre
- Indice 1 : Le vecteur v doit vérifier (A − λI) v = 0 pour une valeur de λ précise.
- Solution :
  - « On pourrait penser à calculer le déterminant de A pour trouver v. Ce n'est pas la bonne démarche : le déterminant donne un nombre, pas un vecteur. »
    - texte : On pourrait penser à calculer det(A) pour trouver v.
    - strike : t_err3
  - « Il faut remplacer λ par deux, puis par cinq, dans le système, et résoudre chacun pour trouver v. »
    - formule : $$\text{pour chaque } \lambda : \quad (A - \lambda I)\,v = 0$$
    - box sur m_meth

## Étape 5 : 3) Les vecteurs propres

- « Du premier coup, c'est ça. »
- « Prenons la première valeur propre, deux. On remplace λ par deux dans A moins λ I. »
  - formule : $$A - 2I = \begin{pmatrix} 2 & 1 \\ 2 & 1 \end{pmatrix}$$
  - circle sur m_am2
- « On cherche v non nul qui annule cette matrice. On fixe la première coordonnée à un, et on note y la seconde. »
  - formule : $$v = \begin{pmatrix} 1 \\ y \end{pmatrix}$$
- « Le produit de la matrice par v doit donner le vecteur nul : chaque ligne donne une équation sur y. »
  - underline sur m_v

**Question** (calcul) : Pour λ = 2, quelle est la seconde coordonnée y de v = (1, y) ?
- Réponse attendue : -2 (± 0), calcul : `-2`
- Indice 1 : La première ligne de (A − 2I) v donne 2 × 1 + 1 × y = 0.
- Solution :
  - « On pourrait penser que y vaut deux, en gardant le signe du coefficient. Ce n'est pas le cas : la ligne donne deux plus y égale zéro. »
    - texte : On pourrait penser que y vaut 2.
    - strike : t_err4
  - « Donc y vaut moins deux, et le vecteur propre associé à deux est un égal à moins deux fois v. »
    - formule : $$v = \begin{pmatrix} 1 \\ −2 \end{pmatrix}$$
    - box sur m_vp2

## Étape 6 : 4) Construire P et D

- « Du premier coup, c'est ça. »
- « Nous avons maintenant deux vecteurs propres, un pour chaque valeur propre. Ils vont former les colonnes d'une matrice P. »
  - formule : $$\lambda_1 = 2 \;\to\; v_1 = \begin{pmatrix} 1 \\ −2 \end{pmatrix}, \qquad \lambda_2 = 5 \;\to\; v_2 = \begin{pmatrix} 1 \\ 1 \end{pmatrix}$$
  - circle sur m_vps
- « La matrice diagonale D porte les valeurs propres sur sa diagonale, dans le même ordre que les vecteurs. »
  - formule : $$D = \begin{pmatrix} \lambda_1 & 0 \\ 0 & \lambda_2 \end{pmatrix}$$
- « Le produit P D P moins un doit redonner A, car on a remplacé A par la diagonale, changée de base. »
  - underline sur m_dform

**Question** (methode) : Comment construis-tu la matrice P à partir de v₁ et v₂ ?
  - 1. v₁ et v₂ en lignes de P
  - 2. Les valeurs propres en colonnes de P
  - 3. v₁ et v₂ en colonnes de P
- Réponse attendue : choix 2 : Les valeurs propres en colonnes de P
- Indice 1 : Regarde comment v₁ et v₂ sont écrits : ce sont des colonnes de deux coordonnées.
- Solution :
  - « On pourrait penser à mettre les valeurs propres dans P. Ce n'est pas le cas : P contient les vecteurs, D contient les valeurs. »
    - texte : On pourrait penser à mettre les valeurs propres dans P.
    - strike : t_err5
  - « On range v₁ et v₂ en colonnes de P, dans le même ordre que leurs valeurs propres dans D. »
    - formule : $$P = \begin{pmatrix} 1 & 1 \\ −2 & 1 \end{pmatrix}$$
    - box sur m_p

## Étape 7 : 5) Déduire Aⁿ

- « Du premier coup, c'est ça. »
- « Nous avons A égale P D P moins un, avec D diagonale. Une matrice diagonale se puissance facilement, car il suffit d'élever chaque coefficient de la diagonale. »
  - formule : $$A = P\,D\,P^{-1}$$
  - underline sur m_dform
- « Pour élever A à la puissance n, on écrit A fois A, n fois. Entre deux facteurs voisins, le P moins un et le P se rencontrent. »
  - circle sur m_pdp

**Question** (methode) : Pour calculer Aⁿ, quelle expression utilises-tu ?
  - 1. Élever chaque coefficient de A à la puissance n
  - 2. Calculer Aⁿ = Pⁿ Dⁿ P⁻ⁿ
  - 3. Calculer Aⁿ = P Dⁿ P⁻¹
- Réponse attendue : choix 3 : Calculer Aⁿ = P Dⁿ P⁻¹
- Indice 1 : Repère-toi sur la ligne A = P D P⁻¹ écrite au tableau : seule la matrice D est facile à élever.
- Solution :
  - « On pourrait penser à élever chaque coefficient de A à la puissance n. Ce n'est pas vrai : la puissance d'une somme ou d'un produit de matrices ne se distribue pas sur les coefficients. »
    - texte : On pourrait penser à élever chaque coefficient de A à la puissance n.
    - strike : t_err6
  - « Les puissances se simplifient : seule D est élevée à la puissance n, P et P moins un restent une seule fois. »
    - formule : $$A^n = P\,D^n\,P^{-1}$$
    - box sur m_an

## Étape 8 : À retenir

- « Du premier coup, c'est ça. »
- « Retenons la méthode, en quatre gestes que tu pourras refaire sur une autre matrice 2 par 2. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode de diagonalisation :**
- « D'abord, on résout det(A moins λI) égale zéro : ce sont les valeurs propres. »
  - liste : Résoudre det(A − λI) = 0 : on trouve les valeurs propres λ. ; Pour chaque λ, résoudre (A − λI) v = 0 : on trouve les vecteurs propres v. ; Mettre les vecteurs en colonnes de P, et les λ sur la diagonale de D, dans le même ordre. ; Pour calculer Aⁿ, écrire $A^n$ = P Dⁿ P⁻¹ : seule D est élevée à la puissance n.
  - underline sur l_ret « $A^n$ = P Dⁿ P⁻¹ »
- « Chaque geste répond à la question précédente : on trouve λ, puis v, puis on range P et D, et enfin on puissance D seule. »
  - tick sur l_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[1].el{fig_mat}: empty_figure: figure 'fig_mat' shows nothing: draw its content in this step (the cells of the grid and a few values, labels, arrows, an engine), or remove the figure
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0].beats[1].do[0].el.rows[0].label: String should have at least 1 character | schema: steps[0].beats[1].do[0].el.rows[1].label: String should have at least 1 character
- s1 · s1:reprise_2_partielle · invalide : schema: steps[0]{s1}.beats[1].do[0].el{mat_r0}.in: unknown element 'fig_mat' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[1].el{mat_r0c0}.in: unknown element 'fig_mat' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[2].el{mat_r0c1}.in: unknown element 'fig_mat' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{mat_r0c2}.in: unknown element…
- s2 · suite · invalide : question: question_rule: step `s2` (calcul): the solution is short: 2 beats at most
- s3 · suite · invalide : choice_given question: answer_given: the right choice « Remplacer λ par chaque valeur propre dans (A − λI) v = 0 et … » repeats « propr » of the question, which no other choice holds: the answer is read in the choices; word the choices alike (each with that word, or none)

Retiré par le code :

- s1 : figure 'fig_mat2' left out
- s1 : 'mat' left out
- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « Pourquoi c'est utile ? ». Each beat says something new
- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « Une matrice diagonale se puissance très facilement : on élève simplement chaque coefficien… ».
- s2 : signalé (one_op) : answer_given: the value of the « À toi » question (5) is one operation away from numbers already written in the step (2 + 3): the student must do the step that

- Appels : 13, réparations : 5, escalades : 0
- Durée prévue : 5.4 min (plan), ≈ 6.3 min à la voix
- Coût : 0.0210 $
- Rythme et étiquettes : lesson ≈ 5.8 min of voice (target 3 to 4 min for moyen) ; plan of 5.4 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 13 of 19 gestures aim at what the same beat just wrote ; box: more than one box in s1
