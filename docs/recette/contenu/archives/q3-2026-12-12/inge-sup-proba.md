# inge-sup-proba : Pièces défectueuses : loi binomiale, approximation de Poisson

- **Énoncé** : École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation.
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître une loi binomiale à ses hypothèses ; Calculer E(X) et V(X) pour une loi binomiale ; Justifier une approximation par une loi de Poisson ; Calculer une probabilité cumulée avec la loi de Poisson

## Plan

1. 1) Reconnaître la loi de X (explain, 45 s)
2. 1) Calculer E(X) et V(X) (question, 40 s)
3. 2) Choisir la loi de Poisson (question, 45 s)
4. 2) Justifier l'approximation (question, 35 s)
5. 3) Calculer P(X ≤ 4) (question, 50 s)
6. À retenir (explain, 25 s)

## Étape 1 : 1) Reconnaître la loi de X

- « Une machine fabrique des pièces, et chacune est défectueuse avec probabilité 0,03, indépendamment des autres. On en prélève 200 et X compte les défectueuses. »
  - titre d'étape : 1) Reconnaître la loi de X
  - texte : **Données** : $n = 200$ pièces, $p = 0{,}03$, indépendance.
  - texte : **Cherché** : la loi de $X$, puis $E(X)$ et $V(X)$.
- « Pour reconnaître une loi binomiale, on vérifie trois choses : un nombre fixe d'épreuves, deux issues seulement, et une probabilité constante et indépendante. »
  - liste : $n$ épreuves identiques et indépendantes ; deux issues : défectueuse ou non ; même probabilité $p$ à chaque tirage
  - tick sur l_hyp
- « Ces trois conditions sont vraies ici. Donc X suit une loi binomiale de paramètres 200 et 0,03. »
  - formule : $$X \sim \mathcal{B}(200\ ;\ 0{,}03)$$
  - box sur f_loi

## Étape 2 : 1) Calculer E(X) et V(X)

- « Passons à la moyenne. Pour une loi binomiale, l'espérance est le nombre moyen de succès sur n épreuves, et elle se calcule avec une seule multiplication. »
  - titre d'étape : 1) Calculer E(X) et V(X)
  - formule : $$E(X) = n\,p$$
- « Ici, le nombre d'épreuves n vaut 200, et la probabilité d'une défectueuse p vaut 0,03. »
  - texte : Rappel : $n = 200$ et $p = 0{,}03$.
  - underline sur f_esp_rule

**Question** (calcul) : Combien vaut $E(X)$ ?
- Réponse attendue : 6 (± 0), calcul : `n * p`
- Indice 1 : Multiplie le nombre de pièces par la probabilité qu'une pièce soit défectueuse.
- Solution :
  - « On pourrait penser à multiplier par 0,97, la part des pièces saines. Mais E(X) compte les défectueuses, donc on garde p. »
    - texte : On pourrait penser à $n(1-p)$ : c'est le nombre de pièces saines.
    - strike : t_err
    - formule : $$E(X) = 200 \times 0{,}03 = 6$$
    - box sur f_calc
    - tick sur f_calc

## Étape 3 : 2) Choisir la loi de Poisson

- « C'est bien ça : j'écris le résultat. »
  - formule : $$E(X) = 200 \times 0{,}03 = 6$$
- « Quand n est grand et p petit, une loi binomiale peut s'approcher par une loi de Poisson. Celle-ci ne dépend que d'un seul paramètre, noté lambda. »
  - titre d'étape : 2) Choisir la loi de Poisson
  - formule : $$X \approx \mathcal{P}(\lambda)$$
- « Pour que l'approximation tienne, la Poisson doit avoir la même moyenne que X. On l'impose donc à lambda. »
  - texte : Même moyenne que $X$ : on impose $\lambda = E(X)$.
  - underline sur f_pois
- « Une loi de Poisson de paramètre lambda a pour espérance exactement lambda. Ce lien est la clé de l'approximation. »
  - formule : $$E\big(\mathcal{P}(\lambda)\big) = \lambda$$
  - underline sur f_pois_esp

**Question** (qcm) : Quelle loi de Poisson approche $X$ ?
  - 1. Poisson(0,03)
  - 2. Poisson(6)
  - 3. Poisson(200)
- Réponse attendue : choix 2 : Poisson(6)
- Indice 1 : Quelle valeur as-tu trouvée pour E(X) à l'étape précédente ?
- Solution :
  - « On pourrait penser à garder p = 0,03, mais c'est la probabilité d'une seule pièce, pas le nombre moyen de défectueuses. »
    - texte : On pourrait penser à $\lambda = p = 0{,}03$ : c'est une probabilité, pas une moyenne.
    - strike : t_err_2
    - formule : $$\lambda = np = 200 \times 0{,}03 = 6$$
    - box sur f_lam
    - tick sur f_lam

## Étape 4 : 2) Justifier l'approximation

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\lambda = np = 200 \times 0{,}03 = 6$$
- « Reste à savoir quand l'approximation est fiable. Les étapes déjà au tableau donnent l'idée : la Poisson doit reproduire la moyenne de X. »
  - titre d'étape : 2) Justifier l'approximation
  - texte : Règle usuelle : l'approximation est bonne si $n \geq 30$, $p \leq 0{,}1$ et $np \leq 10$.
- « Ces trois conditions se lisent sur les données : n est grand, p est petit, et leur produit reste modéré. Chacune compte. »
  - liste : $n \geq 30$ : beaucoup d'épreuves ; $p \leq 0{,}1$ : événement rare ; $np \leq 10$ : moyenne modérée
  - underline sur t_cond
- « Pourquoi ? Une loi binomiale se rapproche de Poisson quand les succès sont rares sur un grand nombre d'épreuves. »
  - underline sur l_cond

**Question** (predire) : Avec $n = 200$ et $p = 0{,}03$, l'approximation par Poisson est-elle justifiée ?
  - 1. Oui
  - 2. Non
  - 3. On ne peut pas savoir
- Réponse attendue : choix 1 : Oui
- Indice 1 : Compare chacun des trois nombres n, p et np aux seuils de la règle.
- Solution :
  - « On pourrait penser que n grand suffit. Mais il faut aussi que p soit petit et que np reste modéré, sinon la moyenne est trop éloignée. »
    - texte : On pourrait penser que $n$ grand suffit : c'est insuffisant seul.
    - strike : t_err_3
    - formule : $$200 \geq 30,\quad 0{,}03 \leq 0{,}1,\quad 6 \leq 10 \;\Rightarrow\; \text{oui}$$
    - box sur f_valid
    - tick sur f_valid

## Étape 5 : 3) Calculer P(X ≤ 4)

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Oui
- « Il reste à calculer la probabilité. Pour une loi de Poisson de paramètre lambda, chaque probabilité suit une même formule, qu'on écrit au tableau. »
  - titre d'étape : 3) Calculer P(X ≤ 4)
  - formule : $$P(X=k) = e^{-\lambda}\,\frac{\lambda^k}{k!}$$
  - texte : Ici $\lambda = 6$.
- « P(X ≤ 4) signifie que X vaut 0, 1, 2, 3 ou 4. On additionne donc les probabilités de ces cinq cas. »
  - formule : $$P(X\le 4)=\sum_{k=0}^{4} P(X=k)$$
  - underline sur f_somme
- « Chaque terme vient de la même formule, en changeant seulement k. Le facteur e à la puissance moins six est commun : on le met en facteur. »
  - formule : $$P(X\le 4)= e^{-6}\left(\frac{6^0}{0!}+\frac{6^1}{1!}+\frac{6^2}{2!}+\frac{6^3}{3!}+\frac{6^4}{4!}\right)$$
- « Les puissances de six et les factorielles donnent des entiers. Je les additionne à la main pour obtenir la somme entre parenthèses. »
  - formule : $$1+6+18+36+54 = 115$$
  - box sur f_nums
- « Il ne reste plus qu'à multiplier cette somme par e à la puissance moins six, en gardant le facteur commun. »
  - texte : Facteur commun $e^{-6}$, somme entre parenthèses : $115$.

**Question** (calcul) : Combien vaut $P(X \leq 4)$ arrondi à 3 décimales ?
- Réponse attendue : 0.285 (± 0.006), calcul : `115 * exp(-6)`
- Indice 1 : Multiplie la somme 115 par e à la puissance moins six.
- Indice 2 : Ta calculatrice donne e à la puissance moins six, environ 0,0025.
- Solution :
  - « On pourrait penser ne garder que le terme P(X = 4). Mais P(X ≤ 4) additionne les cinq cas, donc il faut toute la somme. »
    - texte : On pourrait penser à ne garder que $P(X=4)$ : c'est insuffisant.
    - strike : t_err_4
    - formule : $$P(X\le 4)=115\,e^{-6}\approx 0{,}285$$
    - box sur f_res
    - tick sur f_res

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$P(X\le 4)=115\,e^{-6}\approx 0{,}285$$
- « Retenons la méthode, qui sert pour tout exercice de ce type. D'abord, on vérifie les hypothèses pour reconnaître la loi binomiale. »
  - titre d'étape : À retenir
  - liste : Vérifier les hypothèses : épreuves identiques, indépendantes, deux issues. ; Lire n et p, puis calculer E(X) = np et V(X) = np(1 − p). ; Vérifier les conditions n ≥ 30, p ≤ 0,1 et np ≤ 10 avant d'approcher. ; Prendre λ = np pour la loi de Poisson, puis additionner les probabilités demandées.
- « Ensuite, on calcule les moyennes, puis on choisit lambda égal à np. Les conditions disent si l'approximation tient. »
  - underline sur l_retenir
- « Enfin, pour une cumulée comme P(X ≤ 4), on additionne les cas un par un, sans en oublier. »
  - tick sur l_retenir

## Contrôles et coût

Aucun refus.

- Appels : 6, réparations : 0, escalades : 0
- Durée prévue : 4.0 min (plan), ≈ 4.2 min à la voix
- Coût : 0.0111 $
- Rythme et étiquettes : steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2']
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 8 of 13 gestures aim at what the same beat just wrote ; box: more than one box in s5
