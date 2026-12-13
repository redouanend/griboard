# inge-sup-proba : Loi de X, approximation de Poisson et calcul de P(X ≤ 4)

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître une loi binomiale à ses hypothèses ; Calculer espérance et variance d'une loi binomiale ; Justifier l'approximation par une loi de Poisson ; Calculer une probabilité cumulée avec la loi de Poisson

## Plan

1. Le problème : 200 pièces, 3 % de défauts (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Loi de X, espérance et variance (question, 45 s)
4. 2) Pourquoi une loi de Poisson ? (question, 40 s)
5. Le paramètre λ = n·p (question, 30 s)
6. 3) Calcul de P(X ≤ 4) (question, 45 s)
7. 4) avec cette approximation (question, 45 s)
8. À retenir (explain, 25 s)

## Étape 1 : Le problème : 200 pièces, 3 % de défauts

- « On contrôle une production : chaque pièce a 3 chances sur 100 d'être défectueuse, et les pièces sont indépendantes les unes des autres. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : $n = 200$ pièces, $p = 0{,}03$ (indépendance).
  - figure fig_pieces (560×200) : vide, remplie ensuite
  - dessin group pile dans fig_pieces
- « On prélève 200 pièces et X compte les défectueuses. La question est : quelle est la loi de X ? »
  - texte : **Cherché** : la loi de $X$, puis $P(X \le 4)$.
  - circle sur t_cherche « la loi de $X$ »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Avant de calculer, il faut choisir la bonne loi. Regarde la situation : on teste les pièces une par une, et on compte celles qui sont défectueuses. »
  - texte : On teste chaque pièce : défectueuse ou non.
  - texte dans fig_pieces : X : nombre de défectueuses
- « Chaque pièce a la même chance d'être défectueuse, 0,03, et le résultat d'une pièce n'influence pas les autres. »
  - texte : Chaque pièce : même probabilité $p = 0{,}03$, indépendamment des autres.
  - underline sur t_hyp « indépendamment des autres »
- « Retenons ce qui compte : 200 pièces, chacune testée une seule fois, avec la même chance, et deux résultats possibles par pièce. »
  - texte : Rappel : 200 épreuves, 2 issues, même $p$, indépendantes.

**Question** (methode) : Pour trouver la loi de X, quelle démarche choisis-tu ?
  - 1. Additionner 200 × 0,03
  - 2. Loi binomiale B(n, p)
  - 3. Loi normale (n grand)
- Réponse attendue : choix 2 : Loi binomiale B(n, p)
- Indice 1 : Compte les épreuves et les issues possibles de chaque épreuve.
- Solution :
  - « On pourrait penser à une loi normale, parce que 200 est grand. Mais une grande taille ne suffit pas : il faut que la probabilité ne soit pas trop petite. »
    - texte : Loi normale : « 200 est grand »
    - strike : err_norm
  - « La bonne démarche : X compte les succès de n épreuves identiques et indépendantes, à deux issues. C'est une loi binomiale de paramètres n et p. »
    - texte : **Méthode :** X suit une loi binomiale $B(n, p)$.
    - box sur m_bin

**Élève simulé (erreur)** : réponse « Additionner 200 × 0,03 » (fausse) → indice 1 vu : « Compte les épreuves et les issues possibles de chaque épreuve. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Pour une loi binomiale, l'espérance se calcule avec une règle simple : on multiplie le nombre d'épreuves par la probabilité de succès. »
  - « La variance, elle, garde le facteur 1 moins p, car une pièce qui n'est pas défectueuse fait aussi varier le compte. »
  - « Dans notre figure, on écrit la loi de X à côté de la pile : n égale deux cents, p égale zéro virgule zéro trois. »

## Étape 3 : 1) Loi de X, espérance et variance

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Loi binomiale B(n, p)
- « Attention au piège : 200 fois 0,03 donne un nombre, mais ce nombre ne décrit pas toute la loi de X. »
  - texte : Un nombre seul n'est pas une loi : la loi donne toutes les valeurs possibles et leurs chances.
- « Pour une loi binomiale B(n, p), la moyenne de X, son espérance, vaut n fois p. »
  - formule : $$E(X) = n\,p$$
  - texte dans fig_pieces : n = 200, p = 0,03
- « Les valeurs de n et de p sont celles de l'énoncé, déjà posées sur la figure des pièces. »
  - texte : Rappel : $n = 200$, $p = 0{,}03$.
  - circle sur lbl_np « n = 200, p = 0,03 »

Mot nouveau : **espérance** : La moyenne théorique de X, celle qu'on obtient sur de très nombreux essais.

**Question** (calcul) : Quelle est l'espérance E(X) ?
- Réponse attendue : 6 (± 0), calcul : `n * p`
- Indice 1 : Reprends la formule E(X) = n p et les deux valeurs posées sur la figure.
- Solution :
  - « On pourrait penser à 200 fois 0,97, parce que 0,97 est la chance d'une pièce saine. Ce calcul donne le nombre de pièces saines, pas de défectueuses. »
    - texte : 200 × 0,97 : nombre de pièces saines
    - strike : err_097
  - « Avec n égal à 200 et p égal à 0,03, on obtient six pièces défectueuses en moyenne. »
    - formule : $$E(X) = n\,p = 6 \text{ pièces}$$
    - box sur f_esp_val

## Étape 4 : 2) Pourquoi une loi de Poisson ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$E(X) = n\,p = 6 \text{ pièces}$$
  - box sur res_s2
- « Maintenant, 200 pièces : c'est beaucoup, et la probabilité de défaut est petite. Cela ressemble à une situation de Poisson. »
  - texte : Approximation possible si : $n$ grand et $p$ petit.
  - texte dans fig_pieces : n grand, p petit
- « Une règle usuelle : n supérieur à 30, p inférieur à 0,1, et le produit n p reste modéré, pas trop grand. »
  - liste : $n \ge 30$ ; $p \le 0{,}1$ ; $n\,p$ modéré
  - underline sur l_regles « $p \le 0{,}1$ »
- « Le paramètre de Poisson, noté lambda, se déduit de n et de p : c'est le produit de ces deux valeurs. »
  - formule : $$\lambda = n\,p$$

Mot nouveau : **loi de Poisson** : Loi qui compte des événements rares sur un intervalle, avec un paramètre lambda.

**Question** (qcm) : Quelle loi de Poisson utilises-tu pour approcher X ?
  - 1. Poisson de paramètre 0,03
  - 2. Poisson de paramètre 6
  - 3. Poisson de paramètre 200
- Réponse attendue : choix 2 : Poisson de paramètre 6
- Indice 1 : Le paramètre se calcule avec n et p, pas avec un seul des deux.
- Solution :
  - « On pourrait penser à Poisson de paramètre 200, parce que 200 est le nombre de pièces. Mais 200 est n : le paramètre, lui, doit combiner n et p. »
    - texte : Poisson de paramètre 200 : c'est $n$ seul
    - strike : err_200
  - « Avec lambda égal à n p, soit deux cents fois zéro virgule zéro trois, on obtient six. X suit donc approximativement la loi de Poisson de paramètre six. »
    - formule : $$\lambda = n\,p = 200 \times 0{,}03 = 6$$
    - box sur f_lam

**Élève simulé (erreur)** : réponse « Poisson de paramètre 0,03 » (fausse) → indice 1 vu : « Le paramètre se calcule avec n et p, pas avec un seul des deux. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Une loi de Poisson de paramètre λ a pour espérance λ : c'est la règle qui relie ce paramètre à la moyenne. »
  - « Ici, λ vaut n p, c'est-à-dire 6. On peut donc comparer la moyenne de la loi approchée à celle de X. »

## Étape 5 : Le paramètre λ = n·p

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\lambda = n\,p = 200 \times 0{,}03 = 6$$
  - box sur res_s3
- « Une erreur fréquente : prendre p seul comme paramètre, parce que c'est le nombre donné pour une pièce. Or p décrit une seule pièce, pas l'ensemble des 200. »
  - texte : λ = p = 0,03 : faux
  - strike : err_lam
  - texte : Le paramètre mesure l'ensemble : il faut combiner n et p.
- « Prenons un petit exemple : vingt pièces, chacune avec quatre chances sur dix d'être défectueuse. Le nombre moyen de défectueuses est huit. »
  - formule : $$\lambda = n\,p = 20 \times 0{,}4 = 8$$
  - box sur ex_lam
- « Le paramètre se lit donc sur le produit de n par p, et pas sur une seule des deux valeurs. »
  - circle sur ex_lam
  - texte : **Méthode :** λ = n × p, avec n le nombre d'épreuves et p la probabilité de chacune.

**Question** (calcul) : Pour n = 100 pièces et p = 0,02, combien vaut λ ?
- Réponse attendue : 2 (± 0), calcul : `100 * 0.02`
- Indice 1 : Multiplie le nombre de pièces par la probabilité de chacune.
- Solution :
  - « On pourrait penser que λ vaut 0,02, puisque c'est la probabilité donnée. Mais 0,02 est p : un seul défaut sur une pièce ne donne pas le paramètre de l'ensemble. »
    - texte : λ = 0,02 : c'est p
    - strike : err_002
  - « Avec n égal à cent et p égal à zéro virgule zéro deux, on obtient deux. »
    - formule : $$\lambda = n\,p = 100 \times 0{,}02 = 2$$
    - box sur f_lam2

## Étape 6 : 3) Calcul de P(X ≤ 4)

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\lambda = n\,p = 100 \times 0{,}02 = 2$$
- « Pour X inférieur ou égal à 4, on additionne les chances de 0, 1, 2, 3 et 4 pièces défectueuses. »
  - texte : **Cumul** : $P(X \le 4) = \sum_{k=0}^{4} P(X=k)$.
  - circle sur t_cumul « $P(X \le 4) = \sum_{k=0}^{4} P(X=k)$ »
- « Pour une loi de Poisson de paramètre lambda, chaque terme se calcule avec la même formule, en changeant seulement le k. »
  - formule : $$P(X=k) = e^{-\lambda}\,\dfrac{\lambda^k}{k!}$$
- « On reprend la formule avec lambda égal à 6, pour les cinq termes, et on met e à la moins six en facteur. »
  - formule : $$P(X \le 4) = e^{-6}\left(1 + 6 + \dfrac{6^2}{2!} + \dfrac{6^3}{3!} + \dfrac{6^4}{4!}\right)$$
- « Il reste à calculer le crochet, puis à le multiplier par e à la moins six, qui vaut environ zéro virgule zéro zéro deux cent quarante-huit. »
  - underline sur f_sum

**Question** (calcul) : Quelle est la valeur de $P(X \le 4)$, arrondie au millième ?
- Réponse attendue : 0.285 (± 0.006), calcul : `exp(-n*p)*(1+n*p+(n*p)^2/2+(n*p)^3/6+(n*p)^4/24)`
- Indice 1 : Calcule d'abord le crochet : 1 + 6 + 18 + 36 + 54.
- Indice 2 : Ensuite multiplie par e à la puissance moins 6.
- Solution :
  - « On pourrait penser que P(X ≤ 4) est seulement P(X = 4), parce que 4 est la limite. Mais X ≤ 4 couvre aussi 0, 1, 2 et 3 défectueuses. »
    - texte : P(X ≤ 4) = P(X = 4) : faux
    - strike : err_p4
  - « Le crochet vaut 115, et on obtient zéro virgule deux huit cinq environ. »
    - formule : $$P(X \le 4) = e^{-6} \times 115 \approx 0{,}285$$
    - box sur f_res

## Étape 7 : 4) avec cette approximation

- « C'est bien ça : j'écris le résultat. »
  - formule : $$P(X \le 4) = e^{-6} \times 115 \approx 0{,}285$$
  - box sur res_s5
- « On garde l'approximation de Poisson de paramètre six. Regardons maintenant la probabilité qu'il n'y ait aucune pièce défectueuse dans le lot. »
  - formule : $$P(X=0) = e^{-\lambda}\,\dfrac{\lambda^0}{0!} = e^{-\lambda}$$
- « Avec lambda égal à six, il ne reste que l'exponentielle de moins six : tous les autres facteurs valent un. »

**Question** (calcul) : Avec l'approximation de Poisson de paramètre 6, combien vaut $P(X=0)$, arrondie à 10⁻⁴ près ?
- Réponse attendue : 0.00248 (± 5e-05), calcul : `exp(-n*p)`
- Indice 1 : Dans la formule, λ⁰ et 0! valent tous les deux 1.
- Indice 2 : Il reste e puissance moins λ, avec λ égal à n p.
- Solution :
  - « On pourrait penser que P(X = 0) vaut zéro virgule trois, la probabilité d'une défectueuse. Mais c'est la probabilité qu'aucune pièce ne soit défectueuse, qui est beaucoup plus petite. »
    - texte : P(X = 0) = 0,03 : faux
    - strike : err_p0
  - « Avec e puissance moins six, on obtient zéro virgule zéro zéro deux quatre huit environ. »
    - formule : $$P(X=0) = e^{-6} \approx 0{,}00248$$
    - box sur f_p0_res

## Étape 8 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$P(X=0) = e^{-6} \approx 0{,}00248$$
  - box sur res_s5_q4
- « Retenons la méthode, qui marche pour d'autres exercices de contrôle de qualité. D'abord, on identifie la loi grâce aux hypothèses de l'énoncé. »
  - titre d'étape : À retenir
  - liste : Compter les épreuves identiques et indépendantes : n, avec p la même chance à chaque fois. ; Lire la loi : X suit une loi binomiale B(n, p), donc E(X) = n p. ; Vérifier l'approximation : n grand et p petit, puis λ = n p. ; Additionner les termes de la loi de Poisson pour obtenir P(X ≤ k).
  - underline sur l_retenir « λ = n p »
- « Ensuite, on vérifie que l'approximation est permise, puis on calcule λ avec n et p. »
  - circle sur l_retenir « n grand et p petit »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : question: question_rule: step `s2` (calcul): the solution is short: 2 beats at most
- s2 · suite · invalide : one_op: answer_given: the value of the « À toi » question (6) is one operation away from numbers already written in the step (200 × 0,03): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (2) is one operation away from numbers already written in the step (10 ÷ 5): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation app
- s5 · suite · invalide : column beats[0]: 't_cumul' is 504 px too wide for the text column (624 px)
- s5_q4 · suite · invalide : schema: the step must have id 's5_q4'

Retiré par le code :

- s2 : signalé (one_op) : answer_given: the value of the « À toi » question (6) is one operation away from numbers already written in the step (200 × 0,03): the student must do the step
- s5_q4 : sentence cut (given): 'P(X=0) = e^{-6} \\approx 0{,}0025'

- Appels : 15, réparations : 5, escalades : 0
- Durée prévue : 5.2 min (plan), ≈ 6.1 min à la voix
- Coût : 0.0296 $
- Rythme et étiquettes : lesson ≈ 5.6 min of voice (target 3 to 4 min for moyen) ; plan of 5.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 16 of 20 gestures aim at what the same beat just wrote ; box: more than one box in s3, s4, s5_q4
