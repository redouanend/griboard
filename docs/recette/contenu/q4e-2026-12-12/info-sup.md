# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Comprendre la stratégie diviser pour régner du tri fusion ; Compter le travail à chaque niveau de l'arbre de découpe ; Dénombrer le nombre de niveaux : log₂ n ; Conclure à une complexité en Θ(n log n)

## Plan

1. Trier une pile de cartes (explain, 40 s)
2. Découper jusqu'à un seul élément (explain, 50 s)
3. À toi : Découper jusqu'à un seul élément (question, 45 s)
4. Combien de niveaux ? (question, 40 s)
5. Le coût de chaque niveau (question, 50 s)
6. Additionner les niveaux (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Trier une pile de cartes

- « Imagine une pile de huit cartes mélangées à trier. Une méthode naturelle : séparer la pile en deux moitiés, trier chaque moitié, puis fusionner les deux piles triées. »
  - titre d'étape : 1. Trier une pile de cartes
  - texte : Idée : **diviser**, trier les moitiés, puis **fusionner**.
  - figure pile (560×300) : vide, remplie ensuite
  - dessin group c1 dans pile
- « La fusion est le cœur de la méthode : on compare les deux premières cartes des piles, on prend la plus petite, et on recommence jusqu'à épuisement. »
  - texte : **Fusion** : comparer les têtes de deux piles triées, prendre la plus petite.
  - mark sur t_fus « comparer les têtes »

## Étape 2 : Découper jusqu'à un seul élément

- « On ne trie pas toute la pile d'un coup. On la coupe en deux, puis on refait la même chose sur chaque moitié. »
  - titre d'étape : 2. Découper jusqu'à un seul élément
  - texte : **Découper** : couper en deux, puis recommencer sur chaque moitié.
- « Je coupe ici, entre la quatrième et la cinquième carte : quatre cartes à gauche, quatre à droite. »
  - dessin line cut1 dans pile
- « Chaque moitié se coupe de la même façon, puis les moitiés des moitiés, jusqu'à obtenir des piles d'une seule carte. »
  - texte dans pile : 4 cartes
- « Une pile d'une seule carte est déjà triée : il n'y a rien à comparer. On s'arrête donc là. »
  - texte : Une carte seule est déjà triée.
  - mark sur t_base « déjà triée »

## Étape 3 : À toi : Découper jusqu'à un seul élément

- « Reprenons la pile de huit cartes. Chaque pile se coupe en deux, et chaque moitié se coupe encore en deux, jusqu'à ne plus avoir qu'une carte. »
  - titre d'étape : À toi : découper jusqu'à un seul élément
  - texte dans pile : 8 cartes au départ
- « Une coupe de plus double le nombre de piles, car chaque pile donne deux moitiés. »
  - dessin line cut2 dans pile
  - texte : Chaque pile donne **deux moitiés**.

**Question** (calcul) : Combien de piles d'une seule carte obtient-on en découpant les huit cartes ?
- Réponse attendue : 8 (± 0), calcul : `2^3`
- Indice 1 : Compte combien de fois on coupe une pile en deux, en partant de huit cartes.
- Solution :
  - « On pourrait penser à deux, car on n'a coupé qu'une fois. Mais il faut recouper chaque moitié, jusqu'à une carte. »
    - texte : On pourrait penser à 2 piles.
    - strike : err
  - « Il y a trois niveaux de coupes, et on obtient donc huit piles d'une carte. »
    - formule : $$2^3 = 8 \text{ piles}$$
    - box sur res

**Élève simulé (erreur)** : réponse « 2 » (fausse) → indice 1 vu : « Compte combien de fois on coupe une pile en deux, en partant de huit cartes. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Changeons de pile : seize cartes au départ. On garde la même règle, chaque coupe double le nombre de piles. »
  - « Un niveau de coupe transforme une pile en deux moitiés. Je compte les niveaux, pas les cartes. »

## Étape 4 : Combien de niveaux ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$2^3 = 8 \text{ piles}$$
- « Ce n'est pas la bonne idée : on compte les coupes, pas les cartes. »
  - titre d'étape : 3. Combien de niveaux ?
- « Regardons la règle : chaque coupe divise la taille de chaque pile par deux. »
  - mark sur t_regle « deux moitiés »
  - texte : Taille : 8, puis 4, puis 2, puis 1.
- « Autrement dit, on compte combien de fois il faut diviser par deux pour arriver à une carte. »
  - texte : Compter les divisions par 2 jusqu'à 1.

**Question** (predire) : Pour seize cartes, combien de niveaux de découpe faut-il pour arriver à une carte par pile ?
  - 1. 2 niveaux
  - 2. 4 niveaux
  - 3. 8 niveaux
- Réponse attendue : choix 2 : 4 niveaux
- Indice 1 : Divise 16 par 2 à chaque niveau, et compte les niveaux avant d'obtenir 1.
- Solution :
  - « On pourrait penser à 8 niveaux, en prenant la moitié de seize. Mais la moitié n'est pas un niveau : 16, 8, 4, 2, 1 font quatre divisions. »
    - texte : On pourrait penser à 8 niveaux.
    - strike : err3
  - « Il faut quatre divisions par deux pour aller de seize à un, donc quatre niveaux de découpe. »
    - formule : $$16 = 2^4 \Rightarrow 4 \text{ niveaux}$$
    - box sur res3

## Étape 5 : Le coût de chaque niveau

- « C'est bien ça : j'écris la réponse. »
  - formule : $$16 = 2^4 \Rightarrow 4 \text{ niveaux}$$
- « Passons au travail fait à chaque niveau. Une coupe ne laisse personne de côté : chaque carte passe par chaque niveau. »
  - titre d'étape : 4. Le coût de chaque niveau
  - texte : Chaque niveau touche **toutes les cartes** une fois.
  - mark sur t_cout « toutes les cartes »
- « Pour seize cartes, chaque niveau manipule donc seize cartes, et il y a quatre niveaux. »
  - texte : Seize cartes par niveau, quatre niveaux.

**Question** (calcul) : Au total, sur les quatre niveaux, combien de manipulations de cartes fait-on pour seize cartes ?
- Réponse attendue : 64 (± 0), calcul : `16 * 4`
- Indice 1 : Un niveau manipule seize cartes : multiplie ce nombre par le nombre de niveaux.
- Solution :
  - « On pourrait penser à seize, en oubliant qu'il y a quatre niveaux. Mais chaque niveau recommence à seize cartes. »
    - texte : On pourrait penser à 16 manipulations.
    - strike : err4
  - « Seize cartes à chaque niveau, quatre niveaux : on additionne quatre fois seize, soit seize fois quatre. »
    - formule : $$16 \times 4 = 64 \text{ manipulations}$$
    - box sur res4

**Élève simulé (erreur)** : réponse « 16 » (fausse) → indice 1 vu : « Un niveau manipule seize cartes : multiplie ce nombre par le nombre de niveaux. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Reprenons le cas général, avec n cartes. Chaque niveau manipule n cartes, comme pour seize cartes tout à l'heure. »
  - « Le nombre de niveaux est le logarithme en base deux de n, noté log₂ n, car on divise par deux jusqu'à un. »

## Étape 6 : Additionner les niveaux

- « C'est bien ça : j'écris le résultat. »
  - formule : $$16 \times 4 = 64 \text{ manipulations}$$
- « On pourrait croire qu'un seul niveau suffit pour trier. Pourtant, chaque niveau refait le même travail, sur toutes les cartes. »
  - titre d'étape : 5. Additionner les niveaux
  - texte : Un niveau ne suffit pas : **chaque niveau** recommence.
  - mark sur t_lacune « chaque niveau »
- « Prenons huit cartes. Elles se découpent en trois niveaux, car huit se divise par deux trois fois avant d'arriver à un. »
  - texte : 8 cartes : **3 niveaux** de découpe.
- « Chaque niveau manipule les huit cartes une fois. Il faut donc penser à ce que fait un niveau, puis au nombre de niveaux. »
  - formule : $$\text{total} = \text{cartes} \times \text{niveaux}$$

**Question** (calcul) : Pour huit cartes, combien de manipulations de cartes fait-on au total ?
- Réponse attendue : 24 (± 0), calcul : `8 * 3`
- Indice 1 : Un niveau manipule huit cartes : pense à ce qui se passe à chaque niveau, puis au nombre de niveaux.
- Solution :
  - « On pourrait penser à huit, en oubliant les niveaux suivants. Mais chaque niveau refait les huit cartes. »
    - texte : On pourrait penser à 8 manipulations.
    - strike : err5
  - « Huit cartes à chaque niveau, trois niveaux : huit fois trois fait vingt-quatre manipulations. »
    - formule : $$8 \times 3 = 24 \text{ manipulations}$$
    - box sur res5

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$8 \times 3 = 24 \text{ manipulations}$$
- « Retenons la méthode, pour la réutiliser sur une autre pile. D'abord, on découpe en deux, jusqu'à une seule carte. »
  - titre d'étape : 6. À retenir
  - liste : Couper la pile en deux, puis recommencer sur chaque moitié. ; Compter les niveaux de découpe, jusqu'à une seule carte. ; Compter le travail à chaque niveau : toutes les cartes sont touchées. ; Multiplier le travail d'un niveau par le nombre de niveaux.
- « Ensuite, on compte les niveaux, puis le travail de chaque niveau. Le total est le produit des deux. »
  - mark sur l_retenir « Compter le travail à chaque niveau »
- « Cette méthode suit la forme de la découpe : elle ne dépend pas du nombre de cartes choisi. »
  - underline sur f_total

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : one_op: answer_given: the value of the « À toi » question (24) is one operation away from numbers already written in the step (8 × 3): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation app

Retiré par le code :

- s3 : 't_lacune' left out
- s3 : sentence cut: 'Beaucoup de personnes pensent que le nombre de niveaux de découpe est le nombre de cartes divisé par deux.'
- s5 : signalé (one_op) : answer_given: the value of the « À toi » question (24) is one operation away from numbers already written in the step (8 × 3): the student must do the step that

- Appels : 10, réparations : 1, escalades : 0
- Durée prévue : 4.9 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0182 $
- Rythme et étiquettes : plan of 4.9 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 8 of 11 gestures aim at what the same beat just wrote
