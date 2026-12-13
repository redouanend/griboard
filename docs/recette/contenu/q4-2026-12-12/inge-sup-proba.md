# inge-sup-proba : Loi de X et approximation de Poisson

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître une loi binomiale et ses paramètres ; Calculer l'espérance et la variance ; Justifier l'approximation de Poisson ; Calculer une probabilité cumulée avec la loi de Poisson

## Plan

1. Le problème et sa loi (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Loi, espérance, variance (question, 45 s)
4. 2) Pourquoi Poisson ? (question, 45 s)
5. 3) Calcul de P(X ≤ 4) (question, 45 s)
6. 4) avec cette approximation (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème et sa loi

- « On contrôle une production : on prélève 200 pièces, chacune étant défectueuse avec la probabilité 0,03, indépendamment des autres. On compte le nombre X de défectueuses. »
  - titre d'étape : 1. Le problème et sa loi
  - texte : **Données** : $n = 200$ pièces, $p = 0{,}03$, indépendance. **Cherché** : la loi de $X$, puis $P(X \le 4)$.
  - figure fil (729×372) : vide, remplie ensuite
  - dessin group lot_r0 dans fil
  - dessin group lot_r1 dans fil
  - dessin group lot_r2 dans fil
  - dessin group lot_r3 dans fil
  - dessin group lot_r4 dans fil
  - dessin group lot_r5 dans fil
  - dessin group lot_r6 dans fil
  - dessin group lot_r7 dans fil
  - dessin group lot_r8 dans fil
  - dessin group lot_r9 dans fil
  - dessin group lot_legend0_s dans fil
  - texte dans fil : défectueuses : 3 sur 100 (3 %)
  - dessin group lot_legend1_s dans fil
  - texte dans fil : bonnes : 97 sur 100 (97 %)
- « Chaque pièce est un essai à deux issues, défectueuse ou non, identiques et indépendants. Le nombre de succès sur n essais suit donc une loi binomiale. »
  - box sur t_enonce
  - formule : $$X \sim \mathcal{B}(200\,;\,0{,}03)$$

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Une pièce est soit défectueuse, soit bonne : c'est un essai à deux issues. On en prélève 200 et on compte les défectueuses. »
  - titre d'étape : 1) À ton avis, on fait quoi ?
  - texte : Essai : pièce défectueuse ou bonne. Répété **200 fois**.
- « Je note les données dans la figure : 200 essais, et une chance sur 33 environ, soit 0,03, pour chacun. »
  - texte dans fil : n = 200 essais, p = 0,03
- « Chaque pièce ne dépend pas des autres : c'est l'indépendance annoncée dans l'énoncé. »
  - texte : Essais **indépendants**, même probabilité 0,03.
- « Le nombre de succès sur n essais identiques et indépendants : c'est la situation qu'il nous faut identifier. »
  - underline sur t_indep « indépendants »

**Question** (methode) : Pour trouver la loi de X, quelle démarche choisis-tu ?
  - 1. Calculer seulement 200 × 0,03
  - 2. Reconnaître une loi binomiale
  - 3. Prendre une loi uniforme
- Réponse attendue : choix 2 : Reconnaître une loi binomiale
- Indice 1 : Pense à ce qu'on compte : des pièces défectueuses sur 200 pièces.
- Solution :
  - « On pourrait penser à multiplier 200 par 0,03 et s'arrêter là. Mais ce calcul donne seulement une moyenne, pas la loi de X. »
    - texte : On pourrait penser : 200 × 0,03, et c'est fini.
    - strike : err
  - « Il faut d'abord reconnaître la loi, puis lire n et p pour en tirer l'espérance et la variance. »
    - texte : **Méthode :** 1. vérifier les conditions de la loi binomiale. 2. lire n et p. 3. appliquer E(X) = np et V(X) = np(1 − p).
    - mark sur meth « loi binomiale »

## Étape 3 : 1) Loi, espérance, variance

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Reconnaître une loi binomiale
- « Le nombre de défectueuses suit une loi binomiale, avec ses deux paramètres n et p. Son espérance est la moyenne attendue de X sur un grand nombre de prélèvements. »
  - texte : **Espérance** : la moyenne attendue de X.
- « Pour une loi binomiale, l'espérance vaut n fois p, et la variance vaut n fois p fois 1 moins p. Ce sont les deux règles à appliquer. »
  - formule : $$E(X) = n \cdot p \qquad V(X) = n \cdot p \cdot (1-p)$$
  - texte dans fil : E(X) = n · p
- « Je reprends les données déjà placées dans la figure : n égale 200, et p égale 0,03. »
  - underline sur lbl_np « n = 200 essais, p = 0,03 »

Mot nouveau : **espérance** : La moyenne du nombre obtenu si l'on refait l'expérience un très grand nombre de fois.

**Question** (calcul) : Combien vaut E(X) ?
- Réponse attendue : 6 (± 0), calcul : `n * p`
- Indice 1 : Relis la règle de l'espérance : c'est n fois p.
- Solution :
  - « On pourrait penser à ajouter n et p : 200 plus 0,03. Ce n'est pas possible, car on ne peut pas additionner un nombre de pièces et une probabilité. »
    - texte : On pourrait penser : 200 + 0,03 = 200,03.
    - strike : err_2
  - « Pour une loi binomiale, l'espérance se multiplie : 200 fois 0,03 donne 6 pièces défectueuses attendues. »
    - formule : $$E(X) = np = 200 \times 0{,}03 = 6$$
    - box sur f_esp

## Étape 4 : 2) Pourquoi Poisson ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$E(X) = np = 200 \times 0{,}03 = 6$$
  - box sur res_s2
- « Calculer une binomiale avec n = 200 est lourd. On veut une loi plus simple à manipuler, et c'est là que Poisson peut intervenir. »
  - titre d'étape : 2) Pourquoi Poisson ?
  - texte : **Question** : approcher $X$ par une loi plus simple.
- « Je regarde les deux nombres qui gouvernent la binomiale : le nombre d'essais n, et la probabilité p de chaque essai. »
  - circle sur lbl_np « n = 200 »
- « L'approximation dépend de ces deux valeurs, et de leur produit np, qui vaut déjà 6 pour nous. »
  - underline sur lbl_form « E(X) = n · p »

**Question** (methode) : Pour approcher X par une loi de Poisson, quelle situation des deux paramètres est la bonne ?
  - 1. n grand et p petit
  - 2. n petit et p grand
  - 3. n et p égaux à 0,5
- Réponse attendue : choix 1 : n grand et p petit
- Indice 1 : Regarde la valeur de p dans l'énoncé : est-elle proche de 0 ou de 1 ?
- Solution :
  - « On pourrait penser que p = 0,5 rend la loi plus équilibrée, donc plus facile à approcher. Non : avec p = 0,5 on reste en pleine binomiale, sans simplification. »
    - texte : On pourrait penser : p = 0,5 est plus facile.
    - strike : err_3
  - « L'approximation marche quand n est grand et p petit : n vaut 200 et p vaut 0,03, donc on passe à la loi de Poisson de paramètre λ = np. »
    - formule : $$X \approx \mathcal{P}(\lambda) \quad \text{avec} \quad \lambda = np = 200 \times 0{,}03 = 6$$
    - box sur f_pois

## Étape 5 : 3) Calcul de P(X ≤ 4)

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** n grand et p petit
  - box sur res_s3
- « Pour P(X ≤ 4), on ne prend pas une seule valeur : on additionne les probabilités de toutes les valeurs de 0 à 4. »
  - titre d'étape : 3) Calcul de P(X ≤ 4)
  - texte : **P(X ≤ 4)** = P(X = 0) + P(X = 1) + … + P(X = 4)
- « Pour une loi de Poisson de paramètre lambda, chaque terme vaut e puissance moins lambda, fois lambda puissance k, sur k factoriel. »
  - formule : $$P(X = k) = e^{-\lambda}\,\frac{\lambda^k}{k!}$$
  - texte dans fil : λ = 6
- « Ici lambda vaut 6, c'est le produit np trouvé plus haut. Je le reporte dans la formule de chaque terme. »
  - circle sur f_pk

**Question** (calcul) : Calcule P(X ≤ 4) avec la loi de Poisson de paramètre 6, à 0,001 près.
- Réponse attendue : 0.285 (± 0.006), calcul : `exp(-6) * (1 + 6 + 6^2/2 + 6^3/6 + 6^4/24)`
- Indice 1 : Calcule les cinq termes k = 0, 1, 2, 3 et 4, puis additionne-les.
- Indice 2 : Le facteur e puissance moins 6 est le même pour tous les termes.
- Solution :
  - « On pourrait penser que P(X ≤ 4) se réduit à P(X = 4). Ce n'est pas le cas : « au plus 4 » inclut 0, 1, 2 et 3. »
    - texte : On pourrait penser : P(X ≤ 4) = P(X = 4).
    - strike : err_4
  - « Avec lambda égal à 6, on additionne les cinq termes : cela donne e puissance moins 6 fois 115, soit environ 0,285. »
    - formule : $$P(X \le 4) = e^{-6}\,(1 + 6 + 18 + 36 + 54)$$
    - formule : $$= 115\,e^{-6} \approx 0{,}285$$
    - box sur f_cum

## Étape 6 : 4) avec cette approximation

- « C'est bien ça : j'écris le résultat. »
  - formule : $$= 115\,e^{-6} \approx 0{,}285$$
  - box sur res_s4
- « L'approximation tient parce que n est grand et p petit. Ces deux conditions doivent rester vraies pour que le résultat soit fiable. »
  - texte : Condition : **n grand**, **p petit**.
  - underline sur t_lim « p petit »
- « Je reprends la règle de λ, qui vaut n fois p. Si p change, λ change aussi, donc il faut revérifier les deux conditions. »
  - circle sur lbl_lam

**Question** (qcm) : Si p valait 0,5 au lieu de 0,03, l'approximation par Poisson resterait-elle valable ?
  - 1. Oui, car λ reste petit
  - 2. Non, car p n'est plus petit
  - 3. Oui, car n est grand
- Réponse attendue : choix 2 : Non, car p n'est plus petit
- Indice 1 : Relis la condition sur p : est-il encore petit avec 0,5 ?
- Solution :
  - « On pourrait penser que n grand suffit à tout. Ce n'est pas le cas : sans p petit, la binomiale ne se rapproche plus de la loi de Poisson. »
    - texte : On pourrait penser : n grand suffit, toujours.
    - strike : err_4q
  - « Les deux conditions sont nécessaires : avec p égal à 0,5, l'approximation n'est plus fiable. »
    - texte : Les deux conditions sont nécessaires ensemble.
    - box sur ok_4q

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Non, car p n'est plus petit
  - box sur res_s4_q4
- « Voici la méthode à retenir pour une loi de probabilité sur un nombre de succès. Elle se fait en trois temps. »
  - titre d'étape : À retenir
  - liste : Reconnaître la situation : essais identiques et indépendants, deux issues. ; Lire n et p, puis calculer E(X) = np et V(X) = np(1 − p). ; Si n est grand et p petit, approcher par Poisson avec λ = np. ; Pour P(X ≤ k), additionner les termes P(X = j) pour j de 0 à k.
- « Garde ces quatre étapes : elles servent à tout exercice de ce type. »
  - mark sur l_ret « Reconnaître la situation »
  - tick sur l_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].question.solution: Field required
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0]: an explain step cannot have a question
- s2_m · suite · invalide : schema: steps[1]{s2_m}.question.solution[1].do[1].text: 'Reconnaître' is not in the text (bold marks ** left out, spaces as written) ('meth')
- s2 · suite · invalide : schema: steps[2]{s2}.beats[1].do: product_letters: the voice says « n fois p » and the board writes np (read as a unit): write n·p (LaTeX n \cdot p)
- s4 · suite · invalide : column solution[1]: 'f_cum' is 76 px too wide for the text column (624 px)
- s4_q4 · suite · invalide : schema: the plan must go on with step 's4_q4'
- s4_q4 · s4_q4:reprise_1 · invalide : schema: steps[5]{s4_q4}.beats[1].do[0].id: element 'f_pois' only exists in the solution of step 's3'

Retiré par le code :

- s3 : 'lbl_pois' left out

- Appels : 14, réparations : 7, escalades : 0
- Durée prévue : 4.9 min (plan), ≈ 5.3 min à la voix
- Coût : 0.0269 $
- Rythme et étiquettes : lesson ≈ 4.8 min of voice (target 3 to 4 min for moyen) ; plan of 4.9 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 10 of 18 gestures aim at what the same beat just wrote ; box: more than one box in s3, s4, s4_q4
