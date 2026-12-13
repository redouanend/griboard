# chimie-lycee : Le tableau d'avancement : x max et réactif limitant

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Lire une équation comme une recette ; Construire le tableau d'avancement ; Comprendre x max comme la valeur qui épuise un réactif ; Identifier le réactif limitant ; Calculer la quantité de produit formé

## Plan

1. Le problème : combien de produit ? (explain, 35 s)
2. La recette et le tableau (explain, 50 s)
3. Chaque ligne du tableau (question, 40 s)
4. Qui s'arrête le premier ? (question, 40 s)
5. Le réactif limitant (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le problème : combien de produit ?

- « Imagine une recette de pâte à crêpes : il faut des œufs et de la farine. Si tu n'as que quatre œufs, tu ne feras qu'une quantité limitée de pâte, quoi qu'il arrive. »
  - titre d'étape : 1. Le problème : combien de produit ?
  - texte : Une réaction chimique marche comme une **recette** : elle consomme des ingrédients et fabrique un produit.
  - figure recette (560×380) : vide, remplie ensuite
  - dessin group oeufs dans recette
  - texte dans recette : 4 œufs
  - dessin group farine dans recette
  - texte dans recette : 1 kg de farine
- « Dans une réaction, c'est pareil : chaque réactif a une quantité de départ, et on veut savoir quelle quantité de produit on peut vraiment obtenir. »
  - texte : **Cherché** : la quantité maximale de produit formé.
  - box sur t_q

## Étape 2 : La recette et le tableau

- « Une réaction suit une recette écrite avec des nombres : deux molécules de dihydrogène pour une d'oxygène donnent deux molécules d'eau. »
  - titre d'étape : 2. La recette et le tableau
  - formule : $$2\,\mathrm{H_2} + \mathrm{O_2} \rightarrow 2\,\mathrm{H_2O}$$
- « Pour suivre la recette, on compte combien de fois on la suit : c'est l'avancement x. Au départ, aucune fois, donc x vaut zéro. »
  - texte : Avancement **x** : nombre de fois que la recette est suivie. Au départ, $x = 0$.
- « Le tableau range ce qui se passe pour chaque espèce. La première ligne donne les quantités au départ, la seconde ce qui reste après x recettes. »
  - dessin group tab_r0 dans recette
  - texte dans recette : H₂
  - texte dans recette : O₂
  - texte dans recette : H₂O
  - dessin group tab_r1 dans recette
  - texte dans recette : Départ
  - texte dans recette : 4
  - texte dans recette : 3
  - texte dans recette : 0
  - dessin group tab_r2 dans recette
  - texte dans recette : Après x
  - texte dans recette : 4 − 2x
  - texte dans recette : 3 − x
  - texte dans recette : 2x
- « Pourquoi 4 moins 2x pour le dihydrogène ? Parce que chaque recette en consomme deux : après x recettes, il en reste 4 moins 2x. »
  - mark sur eq
- « Le même raisonnement donne 2x pour l'eau : chaque recette en fabrique deux. Le produit grandit pendant que les réactifs diminuent. »
  - formule : $$n(\mathrm{H_2O}) = 2x$$

Mot nouveau : **avancement** : nombre de fois que la recette a été suivie, noté x

## Étape 3 : Chaque ligne du tableau

- « Regarde la ligne du dihydrogène dans le tableau : elle dit qu'il reste quatre moins deux x moles, après x recettes. »
  - titre d'étape : 3. Chaque ligne du tableau
- « Ici on fixe l'avancement à une recette, donc x vaut un. Le tableau donne la règle, il reste à l'appliquer. »
  - texte dans recette : x = 1
  - circle sur tab_r2c1

**Question** (calcul) : Après une recette (x = 1), combien reste-t-il de dihydrogène ?
- Réponse attendue : 2 mol (± 0), calcul : `4 - 2 * 1`
- Indice 1 : Regarde la case « 4 − 2x » du tableau et remplace x par 1.
- Solution :
  - « On pourrait penser qu'on retranche seulement x, soit quatre moins un, trois. Mais chaque recette consomme deux dihydrogène, donc on retranche deux fois x. »

## Étape 4 : Qui s'arrête le premier ?

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 2 mol
- « Quand on suit la recette, les deux réactifs diminuent à la fois. Mais l'un des deux finit par manquer le premier, et il arrête la réaction. »
  - titre d'étape : 4. Qui s'arrête le premier ?
  - texte : Un réactif est **vide** quand sa quantité restante tombe à zéro.
- « Le tableau donne ces quantités en fonction de x : pour le dihydrogène, 4 moins 2x ; pour le dioxygène, 3 moins x. »
  - formule : $$n(\mathrm{H_2}) = 4 - 2x$$
  - formule : $$n(\mathrm{O_2}) = 3 - x$$

**Question** (predire) : Quand on suit la recette, quel réactif est vide en premier ?
  - 1. le dihydrogène
  - 2. le dioxygène
  - 3. les deux en même temps
- Réponse attendue : choix 1 : le dihydrogène
- Indice 1 : Pour chaque réactif, cherche la valeur de x qui fait tomber sa quantité à zéro.
- Solution :
  - « On pourrait penser au dioxygène, parce qu'il y en a le moins au départ. Mais chaque recette en consomme un seul et le dihydrogène en consomme deux. »
    - texte : Erreur : « c'est le dioxygène, il y en a le moins. »
    - strike : sol_err
  - « Le dihydrogène tombe à zéro quand 4 moins 2x vaut zéro, donc x égale deux. Le dioxygène ne tombe à zéro que pour x égale trois. »
    - formule : $$x = 2 \quad\text{contre}\quad x = 3$$
    - box sur f_stop

## Étape 5 : Le réactif limitant

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** le dihydrogène
- « Le dihydrogène est le réactif limitant : il s'épuise le premier, quand x vaut deux. Cette valeur de x s'appelle x max. »
  - titre d'étape : 5. Le réactif limitant
- « Comme l'eau se forme à raison de deux molécules par recette, sa quantité maximale suit directement x max. »
  - formule : $$n(\mathrm{H_2O})_{\max} = 2\,x_{\max}$$
  - circle sur tab_r2c3

Mot nouveau : **réactif limitant** : réactif qui s'épuise le premier et arrête la réaction

**Question** (calcul) : Combien de moles d'eau se forment au maximum ?
- Réponse attendue : 4 mol (± 0), calcul : `2 * 2`
- Indice 1 : Reprends la formule n(H₂O) = 2x et remplace x par x max, qui vaut 2.
- Solution :
  - « On pourrait penser à deux moles, la valeur de x max. Mais x max n'est pas une quantité d'eau : chaque recette en fabrique deux. »
    - texte : Erreur : « il se forme 2 mol d'eau, comme x max. »
    - strike : sol_err2
  - « Donc on multiplie x max par deux : deux fois deux, soit quatre moles d'eau au maximum. »
    - formule : $$n(\mathrm{H_2O})_{\max} = 2 \times 2 = 4\ \text{mol}$$
    - box sur f_res_eau

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$n(\mathrm{H_2O})_{\max} = 2 \times 2 = 4\ \text{mol}$$
- « Pour retenir la méthode, tu peux suivre quatre gestes. Le premier : écrire la recette équilibrée, avec les coefficients devant chaque espèce. »
  - titre d'étape : 6. À retenir
- « Le deuxième : remplir le tableau d'avancement en fonction de x, ligne par ligne, puis chercher pour chaque réactif la valeur de x qui le fait tomber à zéro. »
  - liste : Écrire la recette équilibrée avec ses coefficients. ; Remplir le tableau d'avancement en fonction de x. ; Pour chaque réactif, trouver le x qui l'annule : le plus petit de ces x est x max. ; Le réactif qui atteint ce x max en premier est le réactif limitant.
  - underline sur l_retenir « le plus petit »
- « Le troisième geste est le plus important : on garde le plus petit des x trouvés, car c'est lui qui arrête la réaction en premier. »

## Contrôles et coût

Aucun refus.

Retiré par le code :

- s3 : 't_x1' left out
- s3 : 't_err' left out
- s3 : 'f_h2_1' left out
- s5 : 't_xmax' left out

- Appels : 6, réparations : 0, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 4.0 min à la voix
- Coût : 0.0116 $
- Rythme et étiquettes : steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3']
- Usage du tableau (signalé) : geste: 4 of 7 gestures aim at what the same beat just wrote ; reponse_avant: answer already on the board before s3 (tab_r2c1)
