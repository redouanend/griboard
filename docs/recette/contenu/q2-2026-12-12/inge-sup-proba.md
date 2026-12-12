# inge-sup-proba : Loi de X, approximation de Poisson

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître une loi binomiale et ses paramètres ; Calculer E(X) et V(X) ; Justifier l'approximation par une loi de Poisson ; Calculer une probabilité avec cette loi

## Plan

1. Le problème (explain, 40 s)
2. La loi de X (question, 45 s)
3. Espérance et variance (question, 45 s)
4. Quelle loi de Poisson ? (question, 45 s)
5. Calculer P(X ≤ 4) (question, 50 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « Une machine fabrique des pièces, dont 3 % sont défectueuses, chaque pièce indépendamment des autres. On en prélève 200 et on compte les défectueuses, c'est X. »
  - titre d'étape : 1. Le problème
  - texte : Une pièce est défectueuse avec probabilité $p = 0{,}03$, indépendamment. On prélève $n = 200$ pièces, $X$ = nombre de défectueuses.
  - texte : **Données** : $n = 200$, $p = 0{,}03$. **Cherché** : la loi de $X$, $E(X)$, $V(X)$, puis $P(X \le 4)$.
  - box sur t_donnees
- « Chaque pièce est défectueuse ou non : c'est une épreuve à deux issues. On répète cette épreuve 200 fois, de façon indépendante, et X compte les succès. »
  - texte : **Idée clé :** X compte les défectueuses sur $n$ épreuves indépendantes, avec la même probabilité $p$ à chaque fois.
  - mark sur t_idee « même probabilité $p$ à chaque fois »
- « Autrement dit, X ne peut prendre que des valeurs entières, de 0 défectueuse jusqu'à 200. »
  - texte : X prend des valeurs entières, de 0 à 200.

## Étape 2 : La loi de X

- « Passons à la première question de l'énoncé, celle sur la loi de X. On reprend ce qu'on a au tableau : une pièce est défectueuse ou non. »
  - titre d'étape : 2. La loi de X
  - texte : Une épreuve : pièce **défectueuse** (probabilité $p = 0{,}03$) ou non. Cette épreuve est répétée $n = 200$ fois, de façon indépendante.
- « Chaque épreuve a deux issues, et ses paramètres sont fixés : le nombre de répétitions et la probabilité du succès. X compte les succès sur l'ensemble des répétitions. »
  - mark sur t_loi_rappel « de façon indépendante »
  - texte : X compte les succès sur les 200 répétitions.
  - circle sur t_loi_x « X compte les succès »
- « Tu as tout ce qu'il faut au tableau pour identifier la loi de X. À toi de jouer. »

**Question** (qcm) : Quelle loi suit X ?
  - 1. Binomiale B(200 ; 0,03)
  - 2. Poisson de paramètre 6
  - 3. Uniforme sur [0 ; 200]
- Réponse attendue : choix 1 : Binomiale B(200 ; 0,03)
- Indice 1 : Chaque pièce est une épreuve à deux issues, répétée 200 fois.
- Indice 2 : Regarde combien d'épreuves sont répétées et la probabilité de chacune.
- Solution :
  - « On pourrait penser à la loi de Poisson de paramètre 6, parce que 200 fois 0,03 vaut 6. Mais ce n'est qu'une approximation : la loi exacte est binomiale, de paramètres n = 200 et p = 0,03. »
    - texte : Piège : Poisson de paramètre 6 n'est qu'une approximation, pas la loi exacte.
    - strike : t_piege
    - formule : $$X \sim \mathcal{B}(200 ;\, 0{,}03)$$
    - box sur f_loi
  - « Donc X suit la loi binomiale de paramètres 200 et 0,03. C'est la loi exacte du nombre de défectueuses, et elle servira à calculer l'espérance et la variance. »
    - tick sur f_loi

## Étape 3 : Espérance et variance

- « C'est bien ça : j'écris la réponse. »
  - formule : $$X \sim \mathcal{B}(200 ;\, 0{,}03)$$
- « Deuxième question : l'espérance et la variance de X. Pour une loi binomiale, il existe deux formules à retenir, qui ne demandent aucun calcul compliqué. »
  - titre d'étape : 3. Espérance et variance
  - texte : Pour $X \sim \mathcal{B}(n ; p)$, on utilise les formules suivantes :
  - formule : $$E(X) = n\,p$$
  - formule : $$V(X) = n\,p\,(1-p)$$
- « L'espérance, c'est la moyenne attendue : on multiplie le nombre d'épreuves par la probabilité du succès. Regarde la formule de l'espérance, et repère les deux paramètres dedans. »
  - circle sur f_esp
  - mark sur f_esp
- « La variance reprend le même produit n p, puis le multiplie par la probabilité de l'échec, 1 moins p. Donc les deux formules partagent le même début. »
  - underline sur f_var
- « Tu as donc tout ce qu'il faut pour l'espérance : n vaut 200 et p vaut 0,03. À toi de jouer. »

Mot nouveau : **espérance** : La valeur moyenne qu'on obtient sur un grand nombre de répétitions.

**Question** (calcul) : Combien vaut E(X) ?
- Réponse attendue : 6 (± 0), calcul : `n*p`
- Indice 1 : Applique la formule de l'espérance : multiplie n par p.
- Indice 2 : Multiplie 200 par 0,03 : tu peux le faire en pensant à 3 centièmes de 200.
- Solution :
  - « On pourrait penser à 200 fois 0,97, parce qu'on confond la probabilité du succès avec celle de l'échec. Ici, c'est bien p qu'il faut, donc 200 fois 0,03. »
    - texte : Piège : 200 × 0,97 utilise l'échec, pas le succès.
    - strike : t_piege_esp
    - formule : $$E(X) = 200 \times 0{,}03 = 6$$
    - box sur f_sol_esp
  - « Donc, en moyenne, on attend 6 pièces défectueuses sur 200. La variance se calcule de la même façon, avec le facteur 1 moins p en plus. »
    - tick sur f_sol_esp

## Étape 4 : Quelle loi de Poisson ?

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 6
- « Troisième question : pourquoi approcher X par une loi de Poisson ? Le calcul exact avec la binomiale est lourd pour 200 pièces, donc on cherche une loi plus simple. »
  - titre d'étape : 4. Quelle loi de Poisson ?
  - texte : Calcul exact avec $\mathcal{B}(200 ; 0{,}03)$ : coefficients très lourds à calculer à la main.
- « Pour approcher, il faut que certaines conditions soient remplies. Regarde les valeurs de n et de p écrites au tableau, et ce qu'elles disent de l'échantillon et du défaut. »
  - circle sur t_donnees « $n = 200$ »
- « Le paramètre de la Poisson est λ = n p, c'est-à-dire la moyenne déjà trouvée à la question précédente. À toi de jouer. »

**Question** (qcm) : Quelle condition rend l'approximation de Poisson valable ici ?
  - 1. n grand et p petit
  - 2. p proche de 1
  - 3. n petit
- Réponse attendue : choix 1 : n grand et p petit
- Indice 1 : Pense à la taille de l'échantillon et à la rareté du défaut.
- Indice 2 : Une loi de Poisson sert surtout pour des événements rares répétés souvent.
- Solution :
  - « On pourrait penser à p proche de 1, parce qu'on compte les défectueuses. Mais un défaut proche de certain ne serait pas rare : c'est l'inverse qu'il faut, n grand et p petit. »
    - texte : Piège : p proche de 1 n'est pas la condition, un défaut rare est nécessaire.
    - strike : t_piege_poi
    - formule : $$n \ge 30,\quad p \le 0{,}1,\quad \lambda = np = 6$$
    - box sur f_lam
  - « Ici n vaut 200 et p vaut 0,03 : les deux conditions sont remplies, donc on prend X approximativement égale à une loi de Poisson de paramètre 6. »
    - tick sur f_lam

## Étape 5 : Calculer P(X ≤ 4)

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** n grand et p petit
- « Dernière question : calculer P(X ≤ 4) avec la loi de Poisson de paramètre 6. Cette probabilité regroupe plusieurs cas, de 0 à 4 pièces défectueuses. »
  - titre d'étape : 5. Calculer P(X ≤ 4)
  - texte : On veut la probabilité que X prenne une valeur de 0 à 4.
  - figure f_pois (512×408) : vide, remplie ensuite
  - dessin axes ax dans f_pois ; étiquettes : k · P(X = k)
  - dessin rect zone dans f_pois
- « On écrit la somme terme par terme : pour chaque k entre 0 et 4, on ajoute e moins 6, fois 6 puissance k, sur k factorielle. »
  - formule : $$P(X \le 4) = \sum_{k=0}^{4} e^{-6}\,\frac{6^k}{k!}$$
  - underline sur f_form
- « Il ne reste qu'à calculer les cinq termes et les additionner. À toi de jouer. »

**Question** (calcul) : Quelle est la valeur de P(X ≤ 4), arrondie à 0,001 près ?
- Réponse attendue : 0.285 (± 0.002), calcul : `exp(-6)*(1+6+6^2/2+6^3/6+6^4/24)`
- Indice 1 : Calcule les cinq termes : 6^k sur k factorielle, pour k de 0 à 4, puis additionne-les.
- Indice 2 : Factorise e moins 6 : il multiplie la somme entière.
- Solution :
  - « On pourrait penser à ne garder que le terme pour k égal à 4, parce que c'est la borne. Mais P(X ≤ 4) additionne tous les termes de 0 à 4, et il faut aussi le facteur e moins 6. »
    - texte : Piège : ne pas garder que le terme k = 4.
    - strike : t_piege_cum
    - formule : $$P(X \le 4) = e^{-6}\,(1 + 6 + 18 + 36 + 54)$$
  - « Les cinq termes donnent 115 entre parenthèses, donc la probabilité vaut environ 0,285. Refais le calcul de tête pour vérifier le total. »
    - formule : $$= e^{-6} \times 115 \approx 0{,}285$$
    - box sur f_cum_res
    - tick sur f_cum_res

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,285
- « Pour finir, retenons l'essentiel de l'exercice. Le nombre de défectueuses suit une loi binomiale, et on peut l'approcher par une loi de Poisson quand n est grand et p petit. »
  - titre d'étape : 6. À retenir
  - texte : **À retenir :**
  - liste : $X \sim \mathcal{B}(n ; p)$ : $E(X) = np$ et $V(X) = np(1-p)$. ; Si $n$ est grand et $p$ petit : $X \approx \mathcal{P}(np)$. ; Ici $\lambda = 6$ et $P(X \le 4) \approx 0{,}285$.
  - mark sur l_ret « $P(X \le 4) \approx 0{,}285$ »
- « Je te l'explique simplement, sans dessin. »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : length: step `s1` has 1 beat(s), solution included: a step of the plan has at least 2, 3 to 6 expected (one idea said in 3 to 6 sentences of 15 to 25 words, each beat showing something)
- s2 · suite · invalide : schema: steps[1]{s2}.beats[1].do[0].text: 'n = 200 fois, de façon indépendante' is not in the text (bold marks ** left out, spaces as written) ('t_loi_rappel') | schema: steps[1]{s2}.beats[1].do[1].text: 'X compte les succès' is not in the text (bold marks ** left out, spaces as written) ('t_loi_rappel')
- s5 · suite · invalide : column solution[0]: 'f_cum_res' is 345 px too wide for the text column (624 px)
- s5 · s5:reprise_1_partielle · invalide : question: question_rule: step `s5` (calcul): the solution is short: 2 beats at most
- s6 · suite · invalide : schema: steps[5].beats[1].do[1].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'
- s6 · s6:reprise_1_partielle · invalide : out_of_figure beats[1]: 'flret_b2_b' goes 16 px outside figure 'fret' (local frame 0..560 x 0..200); `flret` box (x=33, y=17, w=787, h=73) | out_of_figure beats[1]: 'flret_b3_b' goes 260 px outside figure 'fret' (local frame 0..560 x 0..200); `flret` box (x=33, y=17, w=787, h=73) | out_of_figure beats[1]: 'flret_b3' goes 241 px outside figure 'fret' (local frame 0..560 x 0..200); `flret` box (x=3…
- s6 · s6:reprise_2_partielle · invalide : schema: steps[5].beats[1].do[0].el{fret}.figure: a large figure goes under the current text: no `with`

Retiré par le code :

- s6 : figure 'fret' left out
- s6 : 'flret' left out
- s6 : sentence cut: 'Le schéma résume le chemin : on part de la binomiale exacte, puis on passe à la Poisson pour calculer vite.'

- Appels : 13, réparations : 7, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 5.2 min à la voix
- Coût : 0.0199 $
- Rythme et étiquettes : lesson ≈ 4.8 min of voice (target 3 to 4 min for moyen) ; plan of 4.2 min (target 3 to 4 min)
