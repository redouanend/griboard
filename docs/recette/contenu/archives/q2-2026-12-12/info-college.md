# info-college : Qu'est-ce qu'un algorithme ?

- **Énoncé** : c'est quoi un algorithme ? on fait du Scratch en 5e
- **Domaine / niveau demandé** : Informatique, collège (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Comprendre ce qu'est un algorithme ; Reconnaître une suite d'instructions ; Relier un algorithme aux blocs de Scratch

## Plan

1. Une recette de cuisine (explain, 40 s)
2. Une suite d'instructions (question, 50 s)
3. Les blocs de Scratch (question, 45 s)
4. Un exemple : le carré (question, 50 s)
5. À retenir (explain, 30 s)

## Étape 1 : Une recette de cuisine

- « Imagine une recette de gâteau. Elle donne des étapes dans un ordre précis : mélanger, cuire, attendre. Un algorithme, c'est exactement ça : une suite d'instructions claire qui permet de réaliser une tâche. »
  - titre d'étape : 1. Une recette de cuisine
  - texte : **Algorithme** : une suite d'instructions, dans un ordre précis, pour réaliser une tâche.
  - liste : Casser les œufs ; Mélanger la farine et le sucre ; Ajouter les œufs ; Cuire 30 minutes
- « Remarque l'ordre : on ne peut pas cuire avant de mélanger. Dans un algorithme, l'ordre des instructions compte. »
  - underline sur l_recette « Cuire 30 minutes »
  - texte : L'ordre des instructions est important.

## Étape 2 : Une suite d'instructions

- « Reprenons notre recette. On suit les instructions une par une, de haut en bas, et on ne saute aucune ligne. Un ordinateur fait exactement pareil avec un programme. »
  - titre d'étape : 2. Une suite d'instructions
- « Regarde maintenant deux versions du même gâteau, avec les mêmes ingrédients mais un ordre différent. »
  - texte : Ordre 1 : mélanger, puis cuire 30 minutes.
  - texte : Ordre 2 : cuire 30 minutes, puis mélanger.
- « Les ingrédients sont identiques dans les deux cas. Seul l'ordre change, et il faut le garder en tête. »
  - underline sur t_o2 « cuire 30 minutes, puis mélanger »
- « À toi de jouer. »

**Question** (predire) : Avec l'ordre 2, le gâteau est-il réussi ?
  - 1. Oui, il réussit toujours
  - 2. Non, il peut rater
  - 3. Oui, l'ordre ne change rien
- Réponse attendue : choix 2 : Non, il peut rater
- Indice 1 : Pense à ce que contient la pâte quand on la met au four.
- Solution :
  - « On pourrait penser que l'ordre ne change rien, parce que les ingrédients sont les mêmes. Mais la pâte n'est pas encore mélangée quand elle cuit. »
    - texte : Piège : les ingrédients sont les mêmes, donc l'ordre ne compte pas ?
    - circle sur t_pense
  - « Donc l'ordre 2 peut rater : l'ordre des instructions change le résultat, c'est pour cela qu'un algorithme doit être précis. »
    - texte : Bonne réponse : l'ordre 2 peut rater, car l'ordre compte.
    - box sur t_bonne

## Étape 3 : Les blocs de Scratch

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Non, il peut rater
- « Dans Scratch, un programme est fait de blocs qu'on assemble comme des pièces de puzzle. Chaque bloc fait une seule action, par exemple avancer ou tourner. »
  - titre d'étape : 3. Les blocs de Scratch
  - texte : Un programme Scratch = des **blocs** empilés, lus de haut en bas.
- « Voici trois blocs de notre lutin. Chacun fait une action, mais aucun ne dit encore quand le programme commence. »
  - liste : Avancer de 10 pas ; Tourner de 90 degrés ; Répéter 4 fois
- « Si on empile ces blocs au hasard, le lutin ne sait pas par où commencer. Il faut donc un bloc de départ. »
  - underline sur l_blocs « Répéter 4 fois »
- « À toi de jouer. »

Mot nouveau : **bloc** : Une brique de Scratch qui fait une seule action.

**Question** (qcm) : Quel bloc doit se mettre tout en haut pour lancer le programme ?
  - 1. Avancer de 10 pas
  - 2. Quand drapeau vert est cliqué
  - 3. Tourner de 90 degrés
- Réponse attendue : choix 2 : Quand drapeau vert est cliqué
- Indice 1 : Pense à ce qu'on fait au début, quand on veut lancer le programme.
- Solution :
  - « On pourrait penser à avancer de 10 pas, parce que c'est le premier bloc qu'on voit. Mais ce bloc fait seulement un mouvement, il ne dit pas quand démarrer. »
    - texte : Piège : le premier bloc vu est-il le bon départ ?
    - circle sur t_piege
  - « Le bloc de départ est « quand drapeau vert est cliqué » : il lance le programme, puis les autres blocs suivent. »
    - texte : Bonne réponse : « quand drapeau vert est cliqué » lance le programme.
    - box sur t_bonne_2

## Étape 4 : Un exemple : le carré

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Quand drapeau vert est cliqué
- « Voyons un petit programme qui dessine un carré. Le lutin avance, tourne d'un angle droit, et recommence jusqu'à revenir au départ. »
  - titre d'étape : 4. Un exemple : le carré
  - texte : Programme du carré :
  - liste : Quand drapeau vert est cliqué ; Répéter … fois : ; Avancer de 10 pas ; Tourner de 90 degrés
  - figure f_carre (560×380) : vide, remplie ensuite
  - dessin polygon sq dans f_carre
  - dessin point start dans f_carre
  - texte dans f_carre : départ
- « Le lutin commence au point rouge. Chaque tour de boucle trace un côté, puis il tourne d'un quart de tour. »
  - underline sur l_carre « Tourner de 90 degrés »
  - texte : Un tour = 1 côté + 1 virage de 90°.
- « Un carré a quatre côtés et quatre angles droits, donc quatre virages pour revenir au départ. »
  - mark sur t_tour « 1 côté + 1 virage de 90° »
- « À toi de jouer. »

**Question** (completer) : Quel nombre doit remplacer les points de suspension dans « Répéter … fois » ?
- Réponse attendue : 4 (± 0), calcul : `4`
- Indice 1 : Compte les côtés du carré.
- Solution :
  - « On pourrait penser à 10, parce que c'est la longueur d'un côté. Mais 10 est une distance, pas un nombre de répétitions. »
    - texte : Piège : 10 est-il le nombre de répétitions ?
    - circle sur t_piege2
  - « Le bon nombre est quatre : un tour de boucle fait un côté, donc il faut quatre tours pour fermer le carré. »
    - texte : Bonne réponse : 4 tours, un par côté.
    - box sur t_bonne_4

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : Bonne réponse : 4 tours, un par côté.
- « Retenons l'essentiel de cette notion. Un algorithme est une suite d'instructions précises, qui s'exécutent dans un ordre donné. »
  - titre d'étape : 5. À retenir
  - texte : **À retenir** :
- « Une tâche, une suite d'instructions, puis un résultat : c'est le chemin que suit tout algorithme. »
  - figure f_retenir (710×200) : vide, remplie ensuite
  - dessin group fl_b1_b dans f_retenir
  - texte dans f_retenir : Tâche
  - dessin group fl_b2_b dans f_retenir
  - texte dans f_retenir : Instructions
  - dessin group fl_b3_b dans f_retenir
  - texte dans f_retenir : Résultat
  - dessin arrow fl_a0 dans f_retenir
  - dessin arrow fl_a1 dans f_retenir
- « L'ordre compte : changer l'ordre peut changer le résultat, comme pour le gâteau. »
  - liste : Un algorithme suit un ordre précis. ; Un bloc Scratch fait une seule action. ; Le bloc de départ lance le programme.
  - underline sur l_retenir « un ordre précis »
- « Dans Scratch, chaque bloc est une instruction, et l'ensemble forme un algorithme. »
  - box sur l_retenir

## Contrôles et coût

Refus et réparations :

- s4 · suite · invalide : schema: steps[3]{s4}.beats[0].do[6].el{lbl_start}.at: a text in a figure needs `at`: near an element of the figure
- s5 · suite · invalide : schema: steps[4]{s5}.beats[2].do[1].text: "l'ordre" is not in the text (bold marks ** left out, spaces as written) ('l_retenir')

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.6 min (plan), ≈ 3.7 min à la voix
- Coût : 0.0127 $
- Rythme et étiquettes : lesson ≈ 3.4 min of voice (target 1.5 to 3 min for court) ; plan of 3.6 min (target 1.5 to 3 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
