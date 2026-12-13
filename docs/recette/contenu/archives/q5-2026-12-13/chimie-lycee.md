# chimie-lycee : Le tableau d'avancement : réactif limitant et x_max

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Savoir ce que représente l'avancement x ; Construire un tableau d'avancement à partir de l'équation ; Calculer x_max pour chaque réactif ; Identifier le réactif limitant comme celui qui donne le plus petit x_max ; Lire l'état final du système

## Plan

1. Une recette de cuisine (explain, 40 s)
2. Le tableau d'avancement (explain, 50 s)
3. Qui s'épuise en premier ? (question, 40 s)
4. Calculer x_max (question, 45 s)
5. Le réactif limitant (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Une recette de cuisine

- « Imagine une recette : pour faire une crêpe il faut deux œufs et une tasse de farine. Si tu as dix œufs mais une seule tasse de farine, combien de crêpes peux-tu faire ? »
  - titre d'étape : 1. Une recette de cuisine
  - texte : Pour 1 crêpe : **2 œufs** + **1 tasse de farine**.
  - figure recette (560×300) : vide, remplie ensuite
  - texte dans recette : 10 œufs
  - texte dans recette : 1 tasse de farine
- « La farine est vite épuisée : une seule tasse, donc une seule crêpe. C'est elle qui limite la recette. »
  - circle sur lbl_farine

Mot nouveau : **réactif limitant** : le réactif qui est consommé en premier dans une réaction

## Étape 2 : Le tableau d'avancement

- « Pour suivre la recette, on note x le nombre de crêpes déjà faites. Au départ, x vaut zéro, car rien n'a encore été consommé. »
  - erase : lbl_oeufs, lbl_farine
  - titre d'étape : 2. Le tableau d'avancement
  - texte : Équation : **2 œufs + 1 farine → 1 crêpe**. Avancement : **x**.
  - dessin group tab_r0 dans recette
  - texte dans recette : œufs
  - texte dans recette : farine
  - texte dans recette : crêpes
  - dessin group tab_r1 dans recette
  - texte dans recette : initial
  - texte dans recette : 10
  - texte dans recette : 1
  - texte dans recette : 0
- « On range l'état à chaque instant dans un tableau, ligne après ligne, pour ne rien oublier. C'est le tableau d'avancement. »
  - underline sur t_tab « Avancement »
- « Pour l'état initial, rien n'est encore transformé : on lit directement les quantités de départ, dix œufs et une tasse de farine. »
  - circle sur tab.r1c1
  - circle sur tab.r1c2
- « Après x crêpes, on a consommé deux fois x œufs et x tasses de farine. On retire donc 2x œufs et x farine, et on ajoute x crêpes. »
  - dessin group tab_r2 dans recette
  - texte dans recette : en cours
  - texte dans recette : 10 − 2x
  - texte dans recette : 1 − x
  - texte dans recette : x
- « Retiens bien : x n'est pas une quantité de départ, c'est ce qu'on a fabriqué, et il part toujours de zéro. »
  - texte : Départ : x = 0. Ensuite, x grandit avec la recette.
  - mark sur t_note « x = 0 »

Mot nouveau : **avancement x** : Le nombre de fois que la recette a été réalisée, en partant de zéro.

## Étape 3 : Qui s'épuise en premier ?

- « Une crêpe consomme deux œufs et une tasse de farine. Regarde les colonnes du tableau : elles ne baissent pas au même rythme. »
  - titre d'étape : 3. Qui s'épuise en premier ?
  - texte dans recette : Par crêpe : **2 œufs**, **1 farine**.
  - circle sur tab_r2c1
  - circle sur tab_r2c2
- « Plus la recette avance, plus le stock de chaque ingrédient diminue. Compare ce qui reste dans chaque colonne quand x grandit. »
  - underline sur t_tab « Avancement »

**Question** (predire) : Quand on fait des crêpes, quel ingrédient disparaît en premier ?
  - 1. les œufs, car il y en a le plus
  - 2. la farine
- Réponse attendue : choix 2 : la farine
- Indice 1 : Compare combien chaque crêpe en consomme, et ce qu'il reste au départ.
- Solution :
  - « On pourrait penser aux œufs, puisqu'il y en a dix. Mais une crêpe en prend deux, alors que la farine n'en prend qu'une seule tasse. »
    - texte : On pourrait penser : les œufs, il y en a le plus.
    - strike : err
    - texte : Réponse : **la farine**. Une seule tasse, donc une seule crêpe possible.
    - box sur good

## Étape 4 : Calculer x_max

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** la farine
- « Un ingrédient manque quand son stock restant tombe à zéro. Le stock d'œufs restant, après x crêpes, s'écrit 10 − 2x. »
  - titre d'étape : 4. Calculer x_max
  - formule : $$10 - 2x$$
- « Pour les œufs seuls, on cherche donc la valeur de x qui rend ce stock nul. »
  - underline sur f_stock

Mot nouveau : **x_max** : La plus grande valeur de x possible avant qu'un ingrédient manque.

**Question** (calcul) : Pour les œufs seuls, quelle valeur de x annule 10 − 2x ?
- Réponse attendue : 5 (± 0), calcul : `10 / 2`
- Indice 1 : Le stock devient nul quand 2x est égal à 10.
- Solution :
  - « On pourrait penser à 10, le nombre d'œufs de départ. Mais 10 est le stock initial, pas la valeur de x : chaque crêpe en prend deux. »
    - texte : On pourrait penser : x = 10 (le nombre d'œufs).
    - strike : err_x
    - formule : $$2x = 10 \quad\text{donc}\quad x = 5$$
    - box sur f_xsol

## Étape 5 : Le réactif limitant

- « Du premier coup ! J'écris le résultat. »
  - formule : $$2x = 10 \quad\text{donc}\quad x = 5$$
- « Passons à la farine. Il n'en reste qu'une tasse au départ, et chaque crêpe en consomme une. »
  - titre d'étape : 5. Le réactif limitant
  - formule : $$1 - x$$
- « Pour la farine seule, on suit la même méthode que pour les œufs. »
  - underline sur f_farine

Mot nouveau : **stock restant** : La quantité d'un ingrédient qui reste après un certain nombre de crêpes.

**Question** (calcul) : Pour la farine seule, quelle valeur de x annule 1 − x ?
- Réponse attendue : 1 (± 0), calcul : `1 / 1`
- Indice 1 : Le stock de farine devient nul quand x est égal à la quantité de départ.
- Solution :
  - « On pourrait penser à 0, puisqu'il ne reste presque rien de farine. Mais x mesure les crêpes faites : le stock nul arrive quand x vaut 1, une seule tasse pour une crêpe. »
    - texte : On pourrait penser : x = 0 (il reste peu de farine).
    - strike : err_f
    - formule : $$1 - x = 0 \quad\text{donc}\quad x = 1$$
    - box sur f_fsol

## Étape 6 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$1 - x = 0 \quad\text{donc}\quad x = 1$$
- « Voilà ce qu'il faut retenir de tout ça. Pour chaque ingrédient, on cherche d'abord la valeur de x qui vide son stock. Cette valeur s'appelle x_max. »
  - titre d'étape : 6. À retenir
  - texte : **Méthode** :
- « Ensuite, on compare les x_max entre eux. Le plus petit est le réactif limitant : c'est lui qui s'épuise en premier. »
  - liste : Écrire l'équation et le tableau, avec x = 0 au départ. ; Pour chaque réactif, trouver le x qui annule son stock restant : c'est son $x_{\text{max}}$. ; Comparer les $x_{\text{max}}$ : le plus petit désigne le réactif limitant. ; Prendre ce plus petit $x_{\text{max}}$ comme avancement final.
- « Le réactif limitant fixe donc la fin de la réaction. Les autres ingrédients ne sont pas épuisés : ils restent en excès. »
  - mark sur l_ret « le plus petit »
- « Avec ces quatre gestes, tu sais trouver le réactif limitant de n'importe quelle recette, pas seulement de celle-ci. »
  - underline sur t_ret « Méthode »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : overlap beats[0]: 'lbl_oeufs' and 'tab_r1' overlap; `tab` box (x=17, y=17, w=477, h=123) | overlap beats[0]: 'lbl_oeufs' and 'tab_r1c0' overlap; `tab` box (x=17, y=17, w=477, h=123) | overlap beats[0]: 'lbl_oeufs' and 'tab_r1c1' overlap; `tab` box (x=17, y=17, w=477, h=123) | overlap beats[0]: 'lbl_farine' and 'tab_r1' overlap; `tab` box (x=17, y=17, w=477, h=123) | overlap beats[0]: 'lbl_farine'…
- s6 · suite · invalide : schema: steps[5]{s6}.beats[2].do[0].text: 'Le plus petit $x_{max}$' is not in the text (bold marks ** left out, spaces as written) ('l_ret')

Retiré par le code :

- s4 : 't_xmax' left out
- s5 : 'lbl_limit' left out
- s5 : sentence cut: "Le stock de farine restant après x crêpes s'écrit 1 − x."

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 4.0 min (plan), ≈ 3.7 min à la voix
- Coût : 0.0141 $
- Rythme et étiquettes : steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3']
