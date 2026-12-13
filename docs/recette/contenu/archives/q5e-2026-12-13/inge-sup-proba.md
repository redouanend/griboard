# inge-sup-proba : Pièces défectueuses : loi binomiale puis Poisson

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître une loi binomiale à ses hypothèses ; Calculer espérance et variance ; Justifier une approximation par Poisson (n grand, p petit) ; Calculer une probabilité cumulée avec la loi approchée

## Plan

1. Le problème et la situation (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Quelle loi pour X ? (question, 45 s)
4. Espérance et variance (question, 40 s)
5. 2) Pourquoi Poisson ? (question, 45 s)
6. 3) Calcul de P(X ≤ 4) (question, 45 s)
7. 4) avec cette approximation (question, 45 s)
8. À retenir (explain, 30 s)

## Étape 1 : Le problème et la situation

- « On contrôle un lot de deux cents pièces. Chacune est défectueuse avec probabilité zéro virgule zéro trois, indépendamment des autres. »
  - titre d'étape : 1. Le problème et la situation
  - texte : **Données** : $n = 200$ pièces, $p = 0{,}03$, indépendance.
  - figure fig_lot (729×372) : vide, remplie ensuite
  - dessin group lot_r0 dans fig_lot
  - dessin group lot_r1 dans fig_lot
  - dessin group lot_r2 dans fig_lot
  - dessin group lot_r3 dans fig_lot
  - dessin group lot_r4 dans fig_lot
  - dessin group lot_r5 dans fig_lot
  - dessin group lot_r6 dans fig_lot
  - dessin group lot_r7 dans fig_lot
  - dessin group lot_r8 dans fig_lot
  - dessin group lot_r9 dans fig_lot
  - dessin group lot_legend0_s dans fig_lot
  - texte dans fig_lot : défectueuses : 3 sur 100 (3 %)
  - dessin group lot_legend1_s dans fig_lot
  - texte dans fig_lot : bonnes : 97 sur 100 (97 %)
- « Notre variable X compte les pièces défectueuses trouvées dans le lot : c'est un nombre de succès sur des tirages répétés. »
  - texte : **Cherché** : la loi de $X$ (nombre de défectueuses).
  - circle sur t_x « la loi de $X$ »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Chaque pièce contrôlée est un essai : elle est défectueuse, ou elle est bonne, et la probabilité d'être défectueuse reste la même. »
  - titre d'étape : 1) À ton avis, on fait quoi ?
  - texte : Une pièce contrôlée = **un essai** : défectueuse ou bonne.
- « On répète ce contrôle sur les deux cents pièces du lot, et on compte les défectueuses trouvées. »
  - texte dans fig_lot : X : nombre de défectueuses, de 0 à 200
  - circle sur lot_x
- « Les pièces sont indépendantes, et la probabilité ne change pas d'une pièce à l'autre. C'est ce que dit la donnée. »
  - underline sur t_donn « indépendance »

**Question** (methode) : Pour trouver la loi de X, quelle démarche choisis-tu ?
  - 1. Additionner 200 et 0,03
  - 2. Multiplier 200 par 0,03
  - 3. Répéter 200 essais à deux issues
- Réponse attendue : choix 3 : Répéter 200 essais à deux issues
- Indice 1 : Compte les répétitions, puis regarde combien d'issues chaque essai a.
- Solution :
  - « On pourrait penser à additionner, mais 200 plus 0,03 ne veut rien dire pour un nombre de pièces. La bonne démarche est la loi binomiale : deux cents essais identiques et indépendants, à deux issues. »
    - texte : On pourrait penser à additionner 200 et 0,03.
    - strike : t_err
    - texte : Méthode : $n$ essais identiques et indépendants, deux issues : loi binomiale.
    - box sur t_meth

**Élève simulé (erreur)** : réponse « Additionner 200 et 0,03 » (fausse, erreur prévue : « Additionner 200 et 0,03 » (on mélange un nombre de pièces avec une probabilité, ce qui n'a pas de sens)) → indice 1 vu : « Tu as choisi « Additionner 200 et 0,03 » : on mélange un nombre de pièces avec une probabilité, ce qui n'a pas de sens. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça. »
  - « Tout à l'heure, tu as répondu qu'il fallait additionner 200 et 0,03. C'est une erreur très courante : on mélange un nombre de pièces avec une probabilité, et ça n'a pas de sens. »
  - « Prends un mini-exemple : 3 pièces, chacune défectueuse avec probabilité 0,5. Compter les défectueuses, c'est répéter 3 contrôles, et chaque contrôle a deux issues. »

## Étape 3 : 1) Quelle loi pour X ?

- « C'est bien ça. »
- « Tout à l'heure, tu as répondu qu'il fallait additionner 200 et 0,03. C'est une erreur très courante : on mélange un nombre de pièces avec une probabilité, et ça n'a pas de sens. »
  - texte : Additionner 200 et 0,03 : on mélange un nombre de pièces et une probabilité.
  - strike : rp_cause
- « Prends un mini-exemple : 3 pièces, chacune défectueuse avec probabilité 0,5. Compter les défectueuses, c'est répéter 3 contrôles, et chaque contrôle a deux issues. »
  - formule : $$3 \text{ essais} \times \{\text{défectueuse ; bonne}\}$$
  - underline sur rp_ex
- « Le lot compte deux cents pièces, et chacune est un essai indépendant. Une pièce défectueuse est un succès, avec la probabilité zéro virgule zéro trois. »
  - titre d'étape : 2) Quelle loi pour X ?
  - texte dans fig_lot : n = 200 essais, p = 0,03 (défectueuse)
  - formule : $$X \sim \mathcal{B}(\ldots\,;\,0{,}03)$$
  - circle sur f_loi
- « Une loi binomiale se note B suivi de n et p, entre parenthèses, avec un point-virgule entre les deux. Le premier paramètre compte les essais, le second la probabilité de succès. »
  - texte : B(n ; p) : **n** essais, **p** probabilité de succès.
  - underline sur t_rule « n essais »

**Question** (completer) : Dans $\mathcal{B}(\ldots\,;\,0{,}03)$, quelle valeur remplace les points de suspension ?
- Réponse attendue : critères : 200
- Indice 1 : Quel est le nombre d'essais, c'est-à-dire le nombre de pièces contrôlées ?
- Solution :
  - « On pourrait penser à inverser les deux paramètres, mais le nombre d'essais vient en premier. Ici, n vaut deux cents et p vaut zéro virgule zéro trois. »
    - texte : On pourrait écrire B(0,03 ; 200).
    - strike : t_err2
    - formule : $$X \sim \mathcal{B}(200\,;\,0{,}03)$$
    - box sur f_loi_ok

## Étape 4 : Espérance et variance

- « Avant la dispersion, on cherche la valeur moyenne qu'on attend sur un lot. Cette valeur s'appelle l'espérance de X. »
  - titre d'étape : 3) Espérance et variance
  - texte : Valeur moyenne attendue : **E(X)**, l'espérance.
  - underline sur t_moy « E(X) »
- « Pour une loi binomiale, l'espérance se calcule par une formule simple : on multiplie le nombre d'essais par la probabilité de succès. »
  - formule : $$E(X) = n\,p$$
  - underline sur f_esp
- « Les données sont toujours là, en haut à gauche : deux cents essais et une probabilité de zéro virgule zéro trois. »

Mot nouveau : **espérance** : valeur moyenne attendue sur un grand nombre de répétitions de l'expérience.

**Question** (calcul) : Quelle est l'espérance E(X) du nombre de pièces défectueuses ?
- Réponse attendue : 6 (± 0), calcul : `n * p`
- Indice 1 : La formule demande n fois p : repère les deux valeurs dans les données.
- Solution :
  - « On pourrait penser à garder seulement la probabilité zéro virgule zéro trois, mais c'est une probabilité, pas un nombre de pièces. Il faut multiplier par n. »
    - texte : On pourrait penser : E(X) = 0,03.
    - strike : t_err3
    - formule : $$E(X) = 200 \times 0{,}03 = 6$$
    - box sur f_esp_ok

**Élève simulé (erreur)** : réponse « 0,03 » (fausse, erreur prévue : « 0,03 » (on garde la probabilité sans multiplier par le nombre d'essais)) → indice 1 vu : « Tu as trouvé « 0,03 » : on garde la probabilité sans multiplier par le nombre d'essais. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 0,03. C'est une erreur fréquente : on garde la probabilité, sans la multiplier par le nombre d'essais. »
  - « Essaye avec un mini-lot de dix pièces, avec une probabilité de zéro virgule cinq : on attend cinq défectueuses, et non zéro virgule cinq. »

## Étape 5 : 2) Pourquoi Poisson ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$E(X) = 200 \times 0{,}03 = 6$$
- « Tout à l'heure, tu as répondu 0,03. C'est une erreur fréquente : on garde la probabilité, sans la multiplier par le nombre d'essais. »
  - texte : Espérance : une probabilité seule ne compte pas des pièces.
- « Essaye avec un mini-lot de dix pièces, avec une probabilité de zéro virgule cinq : on attend cinq défectueuses, et non zéro virgule cinq. »
  - formule : $$10 \times 0{,}5 = 5 \neq 0{,}5$$
  - box sur rp_r2
- « Quand n est grand et p petit, la loi binomiale se ressemble : on peut la remplacer par une loi de Poisson de même moyenne. »
- « Une loi de Poisson se règle avec un seul paramètre, sa moyenne. Ici, la moyenne de X est déjà connue. »
  - formule : $$\mathcal{P}(\lambda) \text{ avec } \lambda = \text{moyenne de } X$$
  - circle sur f_poiss

**Question** (qcm) : Quelle loi de Poisson choisis-tu pour approcher X ?
  - 1. Poisson(6)
  - 2. Poisson(0,03)
  - 3. Poisson(200)
- Réponse attendue : choix 1 : Poisson(6)
- Indice 1 : Le paramètre de Poisson est une moyenne : regarde la valeur de E(X) trouvée à l'étape précédente.
- Solution :
  - « On pourrait penser à garder la probabilité zéro virgule zéro trois comme paramètre, mais une moyenne de pièces ne peut pas valoir une probabilité. »
    - texte : On pourrait penser : Poisson(0,03).
    - strike : t_err4
    - formule : $$X \approx \mathcal{P}(6), \text{ car } \lambda = np = 200 \times 0{,}03 = 6$$
    - box sur f_poiss_ok

## Étape 6 : 3) Calcul de P(X ≤ 4)

- « Du premier coup ! J'écris la réponse. »
  - formule : $$X \approx \mathcal{P}(6), \text{ car } \lambda = np = 200 \times 0{,}03 = 6$$
  - box sur res_s4
- « Il reste à calculer la probabilité que X soit inférieur ou égal à 4. On garde l'approximation de Poisson de moyenne 6. »
  - titre d'étape : 3) Calcul de P(X ≤ 4)
  - texte : **Cherché** : $P(X \le 4)$ avec $X \sim \mathcal{P}(6)$.
  - circle sur t_cherche3
- « Pour une loi de Poisson de paramètre lambda, la probabilité d'une valeur k se calcule avec une formule unique. »
  - formule : $$P(X=k) = e^{-\lambda}\,\frac{\lambda^k}{k!}$$
  - underline sur f_pk
- « Être inférieur ou égal à 4 veut dire que X prend l'une des valeurs 0, 1, 2, 3 ou 4. On additionne donc les cinq probabilités correspondantes. »
  - formule : $$P(X\le 4) = P(X=0)+P(X=1)+P(X=2)$$
  - formule : $$\qquad\;+\,P(X=3)+P(X=4)$$

**Question** (calcul) : Calcule $P(X \le 4)$ avec $X \sim \mathcal{P}(6)$, arrondi à 0,001.
- Réponse attendue : 0.285 (± 0.006), calcul : `exp(-6) * (1 + 6 + 6^2/2 + 6^3/6 + 6^4/24)`
- Indice 1 : Chaque terme vient de la formule du tableau, avec λ = 6 et k de 0 à 4.
- Indice 2 : Tu additionnes cinq termes, tous multipliés par e^(−6).
- Solution :
  - « On pourrait penser à ne calculer que P(X = 4), mais la question demande toutes les valeurs jusqu'à 4. Avec les cinq termes, la somme vaut cent quinze fois e^(−6). »
    - texte : On pourrait penser : P(X ≤ 4) = P(X = 4) ≈ 0,134.
    - strike : t_err5
    - formule : $$P(X\le 4) = e^{-6}(1+6+18+36+54)$$
    - formule : $$= 115\,e^{-6} \approx 0{,}285$$
    - box sur f_calc5b

## Étape 7 : 4) avec cette approximation

- « Du premier coup ! J'écris le résultat. »
  - formule : $$= 115\,e^{-6} \approx 0{,}285$$
  - box sur res_s5
- « L'énoncé ne pose pas de quatrième question : on vérifie le résultat de la question 3 en regardant l'événement contraire. »
  - titre d'étape : 4) Vérifier avec le complémentaire
  - texte : **Cherché** : $P(X > 4)$, pour contrôler le résultat précédent.
  - circle sur t_comp « $P(X > 4)$ »
- « Dire que X dépasse 4, c'est dire que X n'est pas inférieur ou égal à 4. Les deux événements se complètent. »
  - formule : $$P(X>4) = 1 - P(X\le 4)$$
  - underline sur f_comp
- « Le total des probabilités vaut un. On retire donc à un la probabilité trouvée à l'étape précédente. »
  - texte : Valeur utilisée : $P(X \le 4) \approx 0{,}285$ (étape 3).

**Question** (calcul) : Calcule $P(X > 4)$ avec $X \sim \mathcal{P}(6)$, arrondi à 0,001.
- Réponse attendue : 0.715 (± 0.002), calcul : `1 - exp(-6) * (1 + 6 + 6^2/2 + 6^3/6 + 6^4/24)`
- Indice 1 : Reprends la valeur de P(X ≤ 4) de l'étape 3 et retire-la de 1.
- Indice 2 : Ne refais pas les cinq termes : il suffit de soustraire.
- Solution :
  - « On pourrait penser à prendre directement 0,285 comme réponse, mais c'est la probabilité de l'événement contraire. Il faut la retrancher de un. »
    - texte : On pourrait penser : P(X > 4) ≈ 0,285.
    - strike : t_err6
    - formule : $$P(X>4) = 1 - 0{,}285 \approx 0{,}715$$
    - box sur f_comp_ok

## Étape 8 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P(X>4) = 1 - 0{,}285 \approx 0{,}715$$
  - box sur res_s5_q4
- « Retenons la méthode, qui sert pour d'autres exercices de ce type. On commence toujours par identifier la loi. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** en 4 étapes :
- « D'abord, on repère les essais, les deux issues et l'indépendance. Cela donne une loi binomiale, avec n et p. »
  - liste : Identifier la loi : essais indépendants, deux issues, donc B(n ; p). ; Calculer la moyenne : E(X) = np, et la variance avec np(1 − p). ; Approcher par Poisson si n est grand et p petit, avec λ = np. ; Calculer la probabilité cumulée en sommant les termes de 0 à k.
- « Ensuite, on calcule la moyenne, puis on vérifie que l'approximation est permise : n grand, p petit. »
  - underline sur l_ret « Approcher par Poisson »
- « Enfin, pour une probabilité cumulée, on additionne les termes, puis on vérifie avec le complémentaire. »
  - mark sur l_ret « sommant les termes de 0 à k »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : choice_given question: answer_given: the right choice « Loi binomiale » repeats « loi » of the question, which no other choice holds: the answer is read in the choices; word the choices alike (each with that word, or none)
- s2 · suite · invalide : question: question_rule: step `s2` (completer): a free-text answer only for `completer`, with the missing word as its one criterion; otherwise a `number`, an `expr` or a `choice` (judged by the code)
- s4 · s4:remediation · invalide : reprise beats[0]: reprise_cite: the first beat quotes the student's answer ('0,03') and says where it comes from
- s5 · suite · invalide : schema: steps[5]{s5}.beats[0].do[2].text: 'P(X ≤ 4)' is not in the text (bold marks ** left out, spaces as written) ('t_cherche3')
- s5 · s5:reprise_1_partielle · invalide : column beats[2]: 'f_somme' is 495 px too wide for the text column (624 px) | column solution[0]: 'f_calc5' is 309 px too wide for the text column (624 px)
- s6 · suite · invalide : schema: steps[7]{s6}.beats[3].do[0].text: 'vérifier avec le complémentaire' is not in the text (bold marks ** left out, spaces as written) ('l_ret')

Retiré par le code :

- s3 : 'lot_esp' left out
- s4 : 'lot_approx' left out

- Appels : 16, réparations : 5, escalades : 0
- Durée prévue : 5.6 min (plan), ≈ 5.8 min à la voix
- Coût : 0.0302 $
- Rythme et étiquettes : lesson ≈ 5.3 min of voice (target 3 to 4 min for moyen) ; plan of 5.6 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 22 of 25 gestures aim at what the same beat just wrote ; box: more than one box in s4, s5, s5_q4
