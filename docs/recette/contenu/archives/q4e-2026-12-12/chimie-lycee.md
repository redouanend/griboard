# chimie-lycee : Le tableau d'avancement : x max et le réactif limitant

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Comprendre ce que représente l'avancement x ; Remplir un tableau d'avancement ; Déterminer x max ; Identifier le réactif limitant

## Plan

1. Pourquoi un tableau d'avancement (explain, 35 s)
2. Remplir le tableau pas à pas (explain, 45 s)
3. Qu'est-ce que x max ? (question, 40 s)
4. Le réactif limitant (question, 40 s)
5. Trouver le réactif limitant (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Pourquoi un tableau d'avancement

- « Imagine une recette de crêpes : deux œufs pour trois verres de lait. Si tu n'as que deux œufs, tu ne peux pas en faire plus que deux recettes. »
  - titre d'étape : 1. Pourquoi un tableau d'avancement
  - texte : Une recette : **2 œufs + 3 lait** pour une fournée.
  - figure recette (560×300) : vide, remplie ensuite
  - dessin group oeufs dans recette
- « En chimie c'est pareil : on mélange des réactifs dans des quantités données, et la réaction s'arrête quand l'un d'eux est épuisé. »
  - texte : **Idée clé :** la réaction s'arrête quand un réactif est épuisé.
  - mark sur t_idee « épuisé »
- « Le tableau d'avancement sert à suivre, quantité par quantité, ce qui se passe pendant la réaction. »
  - texte : Le **tableau d'avancement** suit chaque quantité de matière.

## Étape 2 : Remplir le tableau pas à pas

- « Pour la recette chimique, on écrit d'abord l'équation : deux moles de dihydrogène réagissent avec une mole de dioxygène pour donner de l'eau. »
  - titre d'étape : 2. Remplir le tableau pas à pas
  - formule : $$2\,\mathrm{H_2} + \mathrm{O_2} \rightarrow 2\,\mathrm{H_2O}$$
  - figure tabfig (560×200) : vide, remplie ensuite
  - dessin group tab_r0 dans tabfig
  - texte dans tabfig : H₂
  - texte dans tabfig : O₂
  - texte dans tabfig : H₂O
  - dessin group tab_r1 dans tabfig
  - texte dans tabfig : initial
  - texte dans tabfig : 4
  - texte dans tabfig : 3
  - texte dans tabfig : 0
  - dessin group tab_r2 dans tabfig
  - texte dans tabfig : en cours
  - texte dans tabfig : 4 − 2x
  - texte dans tabfig : 3 − x
  - texte dans tabfig : 2x
- « On écrit sous chaque espèce sa quantité de départ, en mol : quatre moles de dihydrogène et trois moles de dioxygène. L'eau n'existe pas encore, donc zéro. »
  - underline sur eq
- « Quand la réaction avance, chaque quantité change selon son coefficient. On note x cet avancement, en mol. »
  - formule : $$\text{quantité restante} = \text{départ} \pm \text{coefficient} \times x$$
  - box sur f_rule
- « Pourquoi quatre moins deux x pour le dihydrogène ? Parce que l'équation en consomme deux moles pour chaque x. »
  - dessin arrow a_h2 dans recette
  - texte : 2 mol de H₂ par x
- « Le dioxygène ne se consomme qu'une fois par x, donc il perd x, et l'eau formée gagne deux x. Garde cette règle pour la suite. »
  - mark sur f_rule

Mot nouveau : **avancement** : Nombre de fois que l'équation a eu lieu, exprimé en mol.

## Étape 3 : Qu'est-ce que x max ?

- « On part du principe que le dihydrogène sera le premier réactif épuisé. Un réactif est épuisé quand sa quantité restante tombe à zéro. »
  - titre d'étape : 3. Qu'est-ce que x max ?
  - texte : **x max** : l'avancement maximal, celui où un réactif est épuisé.
  - mark sur t_xmax « l'avancement maximal »
- « Sur la figure de la recette, je place la question à côté de la flèche du dihydrogène, celle qui consomme deux moles par x. »
  - texte dans recette : H₂ épuisé ?
- « Donc on lit la case entourée, celle du dihydrogène en cours. Quand H₂ est épuisé, sa quantité restante tombe à zéro. »
  - circle sur tab_r2c1
  - formule : $$n(\mathrm{H_2})_{\text{restant}} = 0 \quad\text{quand H}_2\text{ est épuisé}$$

Mot nouveau : **x max** : Plus grand avancement possible avant qu'un réactif soit épuisé.

**Question** (calcul) : Quelle est la valeur de x quand le dihydrogène est épuisé ? (en mol)
- Réponse attendue : 2 mol (± 0), calcul : `4 / 2`
- Indice 1 : Quand H₂ est épuisé, sa quantité restante vaut 0 : écris 4 − 2x = 0.
- Solution :
  - « On pourrait penser à x égal à quatre, en oubliant le coefficient deux. Ce serait faux : chaque x consomme deux moles de H₂. »
    - texte : On pourrait penser : x = 4 (on oublie le 2).
    - strike : err_x4
    - formule : $$4 - 2x = 0 \quad\text{donc}\quad x_{\max} = \frac{4}{2} = 2\ \text{mol}$$
    - box sur f_xmax

**Élève simulé (erreur)** : réponse « 4 » (fausse) → indice 1 vu : « Quand H₂ est épuisé, sa quantité restante vaut 0 : écris 4 − 2x = 0. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Dans une réaction, les réactifs se consomment ensemble, mais souvent l'un s'épuise avant les autres. Celui qui s'épuise le premier arrête toute la réaction. »
  - « Pour chaque réactif, on calcule l'avancement qui l'épuiserait : sa quantité de départ divisée par son coefficient. »
  - « Le plus petit des x max donne le réactif limitant, car il atteint zéro avant les autres. C'est la règle à appliquer ici. »

## Étape 4 : Le réactif limitant

- « C'est bien ça : j'écris le résultat. »
  - formule : $$4 - 2x = 0 \quad\text{donc}\quad x_{\max} = \frac{4}{2} = 2\ \text{mol}$$
- « Tout à l'heure tu as répondu quatre. C'est une idée fréquente : on prend la quantité de départ telle quelle, sans regarder le coefficient. »
  - titre d'étape : 4. Le réactif limitant
  - texte : Attention : 4 mol de H₂ de départ ne donnent pas un avancement de 4 mol.
  - mark sur t_lacune « ne donnent pas un avancement de 4 mol »
- « Une autre image : une recette qui demande deux œufs par crêpe. Avec quatre œufs, tu fais deux crêpes, pas quatre. »
  - texte dans recette : 4 œufs → 2 crêpes
- « Donc pour chaque réactif, on calcule l'avancement qu'il permettrait : sa quantité divisée par son coefficient. Le plus petit de ces avancements l'emporte. »
  - formule : $$x_{\text{réactif}} = \frac{n_{\text{départ}}}{\text{coefficient}}$$
  - box sur f_limit

Mot nouveau : **réactif limitant** : Réactif qui s'épuise le premier et arrête la réaction.

**Question** (calcul) : Avec 3 mol de O₂ au départ, quel avancement x permet-il au maximum ? (en mol)
- Réponse attendue : 3 mol (± 0), calcul : `3 / 1`
- Indice 1 : Le coefficient de O₂ dans l'équation est 1.
- Solution :
  - « On pourrait penser à diviser par le coefficient de H₂, soit 1,5 mol. Ce serait faux : c'est le coefficient de O₂ qui compte ici, et il vaut 1. »
    - texte : On pourrait penser : 3 / 2 = 1,5 mol.
    - strike : err_o2
    - formule : $$x_{\text{O}_2} = \frac{3}{1} = 3\ \text{mol}$$
    - box sur f_o2

## Étape 5 : Trouver le réactif limitant

- « C'est bien ça : j'écris le résultat. »
  - formule : $$x_{\text{O}_2} = \frac{3}{1} = 3\ \text{mol}$$
- « Avec les deux réactifs, on obtient deux avancements possibles : deux moles avec le dihydrogène, trois moles avec le dioxygène. »
  - titre d'étape : 5. Trouver le réactif limitant
  - formule : $$x_{\mathrm{H_2}} = 2\ \text{mol} \qquad x_{\mathrm{O_2}} = 3\ \text{mol}$$
- « Rappelle-toi la règle : le plus petit des deux avancements l'emporte, car la réaction s'arrête dès qu'un réactif manque. »
  - texte dans recette : le plus petit gagne

**Question** (predire) : Parmi H₂ et O₂, quel est le réactif limitant ?
  - 1. H₂
  - 2. O₂
- Réponse attendue : choix 1 : H₂
- Indice 1 : Compare les deux avancements trouvés : lequel est le plus petit ?
- Solution :
  - « On pourrait penser au réactif dont il reste le moins de moles au départ, O₂. Ce serait faux : c'est le plus petit avancement qui décide. »
    - texte : On pourrait penser : O₂, il a le moins de moles.
    - strike : err_o2_lim
    - texte : Réactif limitant : H₂ (x max = 2 mol)
    - box sur f_lim

**Élève simulé (erreur)** : réponse « O₂ » (fausse) → indice 1 vu : « Compare les deux avancements trouvés : lequel est le plus petit ? » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Pour finir, retenons la méthode en trois temps, à réutiliser pour n'importe quelle réaction. »
  - « Chaque étape répond à une question précise : que vaut x, jusqu'où peut aller la réaction, et qui s'épuise en premier. »
  - « Si tu gardes ces trois étapes en tête, le tableau d'avancement te donnera x max et le réactif limitant sans effort. »

## Étape 6 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** H₂
- « Ta réponse O₂ montre une idée fréquente : on croit que le réactif avec le moins de moles au départ est forcément le limitant. Ce n'est pas le cas. »
  - titre d'étape : 6. À retenir
  - texte : Erreur : le moins de moles au départ décide.
  - strike : t_lacune2
- « Imagine une équipe de danse : vingt filles, cinq garçons, et un duo demande un garçon et une fille. Il n'y a que cinq duos possibles, même si les filles sont plus nombreuses. »
  - texte dans recette : le garçon limite les duos
- « Donc on retient la méthode en quatre temps : écrire le tableau, diviser chaque quantité par son coefficient, garder le plus petit résultat, puis nommer le réactif qui l'a donné. »
  - liste : Écrire le tableau d'avancement avec les quantités de départ. ; Pour chaque réactif, calculer sa quantité divisée par son coefficient. ; Garder le plus petit de ces avancements : c'est x max. ; Le réactif qui a donné ce plus petit avancement est le réactif limitant.
  - mark sur m_list « le plus petit de ces avancements »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : out_of_figure beats[0]: 'tab_r0' goes 146 px outside figure 'recette' (local frame 0..560 x 0..300); `tab` box (x=277, y=7, w=429, h=181) | out_of_figure beats[0]: 'tab_r0c2' goes 35 px outside figure 'recette' (local frame 0..560 x 0..300); `tab` box (x=277, y=7, w=429, h=181) | out_of_figure beats[0]: 'tab_r0c3' goes 131 px outside figure 'recette' (local frame 0..560 x 0..300); `tab` box (x=27…
- s3 · suite · invalide : given beats[2]: answer_given: the value of the « À toi » question (2) is already written (`f_h2zero`) before it, one operation away (a calculation with numbers only): « n(\mathrm{H_2})_{\text{restant}} = 4 - 2x ». Give the premises (data, rule), never their application to the case asked: the student
- s4 · suite · invalide : column solution[0]: 'f_lim' is 3 px too wide for the text column (624 px)
- s6 · suite · invalide : schema: steps[5]{s6}.beats[2].do[0].text: 'x max et le réactif limitant' is not in the text (bold marks ** left out, spaces as written) ('l_retenir')

- Appels : 12, réparations : 4, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 4.2 min à la voix
- Coût : 0.0207 $
- Usage du tableau (signalé) : geste: 9 of 12 gestures aim at what the same beat just wrote ; box: more than one box in s4 ; reponse_avant: answer already on the board before s3 (tab_r2c1)
