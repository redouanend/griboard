# inge-sup-proba : Loi binomiale, approximation par Poisson

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : reconnaître une loi binomiale ; calculer espérance et variance ; justifier une approximation de Poisson ; calculer une probabilité cumulée

## Plan

1. Données et loi de X (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Loi, espérance et variance (question, 50 s)
4. 2) Pourquoi Poisson ? (question, 40 s)
5. 3) Calculer P(X ≤ 4) (question, 50 s)
6. Vérifier par le contraire (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Données et loi de X

- « Une machine fabrique des pièces, et chacune est défectueuse avec la probabilité 0,03. On en prélève 200, et X compte les défectueuses parmi elles. »
  - titre d'étape : 1. Données et loi de X
  - texte : **Données** : $n = 200$, $p = 0{,}03$, pièces indépendantes.
  - figure fig_pieces (728×372) : vide, remplie ensuite
  - dessin group lot_r0 dans fig_pieces
  - dessin group lot_r1 dans fig_pieces
  - dessin group lot_r2 dans fig_pieces
  - dessin group lot_r3 dans fig_pieces
  - dessin group lot_r4 dans fig_pieces
  - dessin group lot_r5 dans fig_pieces
  - dessin group lot_r6 dans fig_pieces
  - dessin group lot_r7 dans fig_pieces
  - dessin group lot_r8 dans fig_pieces
  - dessin group lot_r9 dans fig_pieces
  - dessin group lot_legend0_s dans fig_pieces
  - texte dans fig_pieces : défectueuses : 6 sur 100 (6 %)
  - dessin group lot_legend1_s dans fig_pieces
  - texte dans fig_pieces : bonnes : 94 sur 100 (94 %)
- « Chaque pièce se traite comme un essai : défectueuse ou non, deux issues seulement. Comme les essais sont indépendants et la probabilité constante, X suit une loi binomiale. »
  - texte : Chaque pièce : succès (défectueuse) de probabilité $p$, avec $n$ essais indépendants.
  - mark sur t_loi « indépendants »

Mot nouveau : **loi binomiale** : loi du nombre de succès sur un nombre fixe d'essais indépendants.

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Avant de calculer quoi que ce soit, il faut savoir quelle loi suit X. On ne choisit pas une formule au hasard : on regarde d'abord la situation. »
  - underline sur t_donnees « indépendantes »
- « Et on répète cet essai 200 fois, avec la même probabilité à chaque fois. »
- « Le lot compte 200 pièces, et X compte les défectueuses parmi elles. »
  - texte : X = nombre de défectueuses sur 200 pièces

**Question** (methode) : Pour donner la loi de X, quelle démarche suis-tu ?
  - 1. Approcher par une normale
  - 2. Repérer le schéma répété
  - 3. Calculer 200 × 0,03 seul
- Réponse attendue : choix 2 : Repérer le schéma répété
- Indice 1 : Regarde le nombre de résultats possibles pour une pièce, et ce qui se répète.
- Solution :
  - « On pourrait penser à approcher par une normale, car 200 est grand. Mais l'approximation ne vient qu'après : il faut d'abord repérer le schéma de la situation. »
    - texte : Approcher par une normale, car n est grand
    - strike : t_err
  - « Ici, on a deux issues par essai, des essais indépendants, une probabilité p constante et un nombre n d'essais fixé. C'est ce schéma qu'il faut repérer en premier. »
    - texte : Démarche : vérifier deux issues, indépendance, p constant, n fixé.
    - mark sur t_good « vérifier deux issues, indépendance, p constant, n fixé »

## Étape 3 : 1) Loi, espérance et variance

- « Du premier coup, c'est ça. »
- « Puisque X suit une loi binomiale, on connaît sa moyenne et sa variance par une formule directe. Pour n essais de probabilité p, X est notée B(n ; p). »
  - formule : $$X \sim \mathcal{B}(200\ ;\ 0{,}03)$$
  - box sur f_loi
- « Pour une loi binomiale, l'espérance vaut n fois p, et la variance vaut n fois p fois un moins p. »
  - formule : $$E(X) = n \cdot p \qquad V(X) = n \cdot p \cdot (1-p)$$
  - underline sur f_esp
- « Les valeurs de n et p sont dans le cadre des données, et elles se placent dans la formule. »
  - texte dans fig_pieces : X ~ B(200 ; 0,03)

**Question** (calcul) : Combien vaut $E(X)$ ?
- Réponse attendue : 6 (± 0), calcul : `n * p`
- Indice 1 : Multiplie le nombre de pièces prélevées par la probabilité de défaut.
- Solution :
  - « On pourrait penser à multiplier n par 1 moins p, car la formule de la variance a ce facteur. Mais ici on demande l'espérance, qui ne contient que n fois p. »
    - texte : E(X) = n(1 − p)
    - strike : t_err_e
  - « On remplace n par 200 et p par 0,03 dans E(X) = np, puis on multiplie. »
    - formule : $$E(X) = 200 \times 0{,}03 = 6$$
    - box sur f_sub_e

## Étape 4 : 2) Pourquoi Poisson ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$E(X) = 200 \times 0{,}03 = 6$$
  - box sur res_s2
- « Une loi de Poisson décrit le nombre d'événements rares. Elle sert donc à approcher une binomiale dans certains cas. »
  - titre d'étape : 2. Pourquoi Poisson ?
  - texte : Approximation : $\mathcal{B}(n ; p) \approx \mathcal{P}(\lambda)$ avec $\lambda = np$.
  - underline sur t_poisson « $\mathcal{B}(n ; p) \approx \mathcal{P}(\lambda)$ »
- « Ici la pièce défectueuse est rare : p vaut 0,03. Et le lot est grand, avec 200 pièces. »
  - texte dans fig_pieces : p = 0,03 : rare
- « Il faut savoir laquelle des deux conditions permet l'approximation. Regarde bien quelle situation de n et p la rend valable. »
  - circle sur lbl_rare

**Question** (methode) : Pour approcher la binomiale par une Poisson, quelle condition faut-il sur n et p ?
  - 1. n petit et p grand
  - 2. n grand et p petit
  - 3. p égal à 0,5
- Réponse attendue : choix 2 : n grand et p petit
- Indice 1 : Une Poisson compte des événements rares dans beaucoup d'essais.
- Solution :
  - « On pourrait penser à prendre p grand, car le lot a l'air important. Mais une Poisson sert aux événements rares : un p grand ne convient pas. »
    - texte : Condition : n petit et p grand
    - strike : t_err_pois
  - « La bonne condition est n grand et p petit, car alors np reste modéré et la loi binomiale se comporte comme une Poisson. »
    - texte : Condition : n grand et p petit (np modéré)
    - box sur t_good_pois

## Étape 5 : 3) Calculer P(X ≤ 4)

- « Du premier coup, c'est ça. »
- « Il faut maintenant la probabilité que X soit au plus égal à 4. Cela regroupe les lots avec 0, 1, 2, 3 ou 4 défectueuses. »
  - titre d'étape : 3. Calculer P(X ≤ 4)
  - texte : $P(X \le 4) = \sum_{k=0}^{4} P(X=k)$
  - underline sur t_cum « $P(X \le 4) = \sum_{k=0}^{4} P(X=k)$ »
- « Chaque terme vient de la loi de Poisson de paramètre lambda, égal à n fois p, soit 6. »
  - formule : $$P(X=k) = \frac{e^{-\lambda}\,\lambda^{k}}{k!}, \qquad \lambda = 6$$
  - underline sur f_pois
- « Seul k change, de 0 à 4. On reporte la zone sur la figure des pièces. »
  - texte dans fig_pieces : zone : X de 0 à 4
- « Il reste à additionner les cinq termes, sans en oublier aucun. »
  - circle sur t_cum

**Question** (calcul) : Combien vaut $P(X \le 4)$, arrondi à 0,001 ?
- Réponse attendue : 0.285 (± 0.006), calcul : `exp(-6) * (1 + 6 + 6^2/2 + 6^3/6 + 6^4/24)`
- Indice 1 : Additionne les cinq probabilités de k = 0 à k = 4.
- Solution :
  - « On pourrait penser que P(X ≤ 4) se réduit à P(X = 4). Mais P(X = 4) ne compte que les lots à exactement quatre défectueuses, pas les lots à moins. »
    - texte : P(X ≤ 4) = P(X = 4)
    - strike : t_err_c
  - « On additionne donc les cinq termes, ce qui donne un nombre proche de 0,285. »
    - formule : $$P(X \le 4) = e^{-6}\left(1 + 6 + \frac{6^2}{2} + \frac{6^3}{6} + \frac{6^4}{24}\right) \approx 0{,}285$$
    - box sur f_sol_c

## Étape 6 : Vérifier par le contraire

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P(X \le 4) = e^{-6}\left(1 + 6 + \frac{6^2}{2} + \frac{6^3}{6} + \frac{6^4}{24}\right) \approx 0{,}285$$
  - box sur res_s4
- « Pour vérifier, on regarde l'événement contraire de X inférieur ou égal à 4. Il s'agit de X supérieur ou égal à 5. »
  - titre d'étape : 4. Vérifier par le contraire
  - texte : Contraire : $X \ge 5$, et la somme des deux probabilités vaut 1.
  - underline sur t_contr « la somme des deux probabilités vaut 1 »
- « Les deux événements se complètent, donc leurs probabilités se complètent jusqu'à 1. »
  - formule : $$P(X \ge 5) = 1 - P(X \le 4)$$
  - underline sur f_contr

**Question** (calcul) : Combien vaut $P(X \ge 5)$, arrondi à 0,001 ?
- Réponse attendue : 0.715 (± 0.002), calcul : `1 - exp(-6) * (1 + 6 + 6^2/2 + 6^3/6 + 6^4/24)`
- Indice 1 : Reprends la valeur de P(X ≤ 4) trouvée à l'étape précédente, puis retranche-la de 1.
- Solution :
  - « On pourrait penser que P(X ≥ 5) vaut P(X = 5). Mais ce terme ne compte qu'un seul cas, alors que X ≥ 5 regroupe tous les lots à cinq défectueuses ou plus. »
    - texte : P(X ≥ 5) = P(X = 5)
    - strike : t_err_contr
  - « On retranche donc P(X ≤ 4) à 1, ce qui donne environ 0,715. »
    - formule : $$P(X \ge 5) = 1 - 0{,}285 \approx 0{,}715$$
    - box sur f_sol_contr

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P(X \ge 5) = 1 - 0{,}285 \approx 0{,}715$$
- « Pour retenir la méthode, pense à quatre gestes simples. D'abord, reconnaître le schéma répété, avec deux issues, des essais indépendants et p constant. »
  - titre d'étape : 4. À retenir
  - liste : Repérer le schéma : deux issues, indépendance, p constant, n fixé. ; Calculer E(X) = np et V(X) = np(1 − p). ; Approcher par Poisson de paramètre λ = np si n est grand et p petit. ; Pour P(X ≤ k), additionner les termes, ou passer par le contraire 1 − P(X ≥ k + 1).
  - mark sur l_retenir « Repérer le schéma »
- « Ensuite, les formules de l'espérance et de la variance se lisent directement sur les paramètres n et p. »
  - underline sur l_retenir « Calculer E(X) = np »
- « Puis, l'approximation par Poisson ne se justifie que si n est grand et p petit, car np reste alors modéré. »
  - circle sur l_retenir « n est grand et p petit »
- « Enfin, une probabilité cumulée se calcule en additionnant les termes, ou en passant par le contraire quand c'est plus court. »
  - underline sur l_retenir « passer par le contraire »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : schema: steps[2]{s2}.beats[1].do: product_letters: the voice says « n fois p » and the board writes np (read as a unit): write n·p (LaTeX n \cdot p)
- s4 · suite · invalide : column beats[0]: 't_cum' is 495 px too wide for the text column (624 px)
- s4 · s4:reprise_1_partielle · invalide : question: question_rule: step `s4` (calcul): `ask` is one short sentence (200 characters at most)
- s4_q4 · suite · invalide : schema: the plan must go on with step 's4_q4'

Retiré par le code :

- s2_m : 't_deux_issues' left out
- s2_m : sentence cut: 'Chaque pièce donne seulement deux résultats : défectueuse, ou bonne.'

- Appels : 11, réparations : 4, escalades : 0
- Durée prévue : 5.0 min (plan), ≈ 5.3 min à la voix
- Coût : 0.0249 $
- Rythme et étiquettes : lesson ≈ 4.9 min of voice (target 3 to 4 min for moyen) ; plan of 5.0 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 16 of 22 gestures aim at what the same beat just wrote ; box: more than one box in s2, s3, s4_q4 ; objet: step `s2_m` takes `fig_pieces` up by no new drawing (`in`)
