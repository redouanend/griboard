# info-college : Qu'est-ce qu'un algorithme ?

- **Énoncé** : c'est quoi un algorithme ? on fait du Scratch en 5e
- **Domaine / niveau demandé** : Informatique, collège (notion)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Savoir ce qu'est un algorithme ; Reconnaître un algorithme dans la vie courante ; Comprendre l'instruction et l'ordre des instructions ; Voir le lien avec un programme Scratch

## Plan

1. Un algorithme, c'est une recette (explain, 40 s)
2. Des instructions dans l'ordre (explain, 50 s)
3. Un exemple : faire un sandwich (question, 45 s)
4. Le même raisonnement dans Scratch (question, 50 s)
5. À retenir (explain, 30 s)

## Étape 1 : Un algorithme, c'est une recette

- « Un algorithme, c'est une suite d'instructions précises qui permet de réussir une tâche, comme une recette de cuisine. »
  - titre d'étape : 1. Un algorithme, c'est une recette
  - texte : **Algorithme** : une suite d'instructions précises, dans un ordre donné, pour réaliser une tâche.
  - mark sur t_def « suite d'instructions précises »
- « Une recette de crêpes donne des instructions à suivre une par une, et en suivant ces étapes on obtient le résultat voulu. »
  - liste : Verser la farine dans un saladier ; Ajouter les œufs et le lait ; Mélanger jusqu'à obtenir une pâte lisse ; Cuire dans une poêle chaude

## Étape 2 : Des instructions dans l'ordre

- « Un algorithme ne fonctionne que si ses instructions sont dans le bon ordre. Mélanger avant de verser la farine donnerait un résultat raté. »
  - titre d'étape : 2. Des instructions dans l'ordre
  - texte : L'**ordre** des instructions compte : on ne fait pas l'étape 3 avant l'étape 1.
  - mark sur t_ordre « L'ordre des instructions compte »
- « Prenons la recette de crêpes et mélangeons les deux dernières étapes : on cuirait la pâte avant de l'avoir faite. Le résultat serait impossible à obtenir. »
  - liste : Cuire dans une poêle chaude ; Mélanger jusqu'à obtenir une pâte lisse
  - strike : l_faux
  - texte : Cuire avant de mélanger : la pâte n'existe pas encore.
- « Donc un algorithme est une suite d'instructions à exécuter une par une, dans un ordre fixé. Chaque instruction s'appuie sur celle qui la précède. »
  - texte : Une instruction s'exécute **après** celle qui la précède.
  - underline sur t_regle « après »
- « Dans Scratch, c'est pareil : les blocs s'empilent de haut en bas, et le programme les exécute dans cet ordre. »
  - texte : Dans Scratch : les blocs s'exécutent de haut en bas.

## Étape 3 : Un exemple : faire un sandwich

- « Voyons un exemple : faire un sandwich. C'est une recette qui suit le même principe que les crêpes. »
  - titre d'étape : 3. Un exemple : faire un sandwich
  - liste : Prendre deux tranches de pain ; Tartiner le beurre sur une tranche ; … ; Refermer le sandwich
- « Le troisième pas a disparu. Il faut le retrouver en lisant bien l'ordre des autres pas, avant de refermer le sandwich. »
  - circle sur l_sand « … »
- « Une tranche est déjà beurrée et le sandwich n'est pas encore fermé : ce qui va entre les deux tranches vient à ce moment-là. »
  - texte : Ce qui va entre les deux tranches arrive avant de refermer.

**Question** (completer) : Quelle instruction manque à la place des …, entre le beurre et la fermeture ?
- Réponse attendue : critères : jambon
- Indice 1 : Pense à ce qu'on pose sur la tranche beurrée.
- Solution :
  - « On pourrait penser à refermer tout de suite, mais le sandwich serait vide. Il faut d'abord poser la garniture. »
    - strike : t_indice
    - texte : Poser le jambon sur la tranche beurrée, puis refermer.
    - box sur t_sol

## Étape 4 : Le même raisonnement dans Scratch

- « Dans Scratch, un script est une pile de blocs. Le chat exécute chaque bloc dans l'ordre, de haut en bas. »
  - titre d'étape : 4. Le même raisonnement dans Scratch
  - liste : Script A : avancer de 10 pas, puis tourner de 90 degrés ; Script B : tourner de 90 degrés, puis avancer de 10 pas
- « Un bloc « avancer » fait avancer le chat dans la direction vers laquelle il regarde. Un bloc « tourner » change cette direction. »
  - texte : Avancer se fait **dans la direction actuelle** du chat.
  - underline sur t_rule « dans la direction actuelle »

Mot nouveau : **script** : Suite de blocs Scratch empilés, exécutés de haut en bas.

**Question** (predire) : Les deux scripts font-ils arriver le chat au même endroit ?
  - 1. Oui
  - 2. Non
- Réponse attendue : choix 2 : Non
- Indice 1 : Compare la direction dans laquelle le chat regarde quand il avance.
- Solution :
  - « On pourrait penser que oui, car ce sont les mêmes blocs. Mais l'ordre change la direction du déplacement. »
    - strike : t_rule
    - texte : Non : avancer puis tourner ne mène pas au même endroit que tourner puis avancer.
    - box sur t_sol4

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Non
- « Retenons l'essentiel. Pour savoir si une suite d'instructions est un algorithme, on se pose trois questions simples. »
  - titre d'étape : 5. À retenir
  - liste : Les instructions sont-elles précises, sans rien à deviner ? ; Sont-elles dans un ordre fixé ? ; Chaque instruction s'exécute-t-elle après la précédente ?
- « Si la réponse est oui aux trois questions, la suite d'instructions est un algorithme. Dans Scratch, on empile les blocs dans le bon ordre, de haut en bas. »
  - texte : Algorithme = instructions précises, dans un ordre fixé, exécutées une à une.
  - box sur t_fin

## Contrôles et coût

Aucun refus.

- Appels : 5, réparations : 0, escalades : 0
- Durée prévue : 3.6 min (plan), ≈ 2.8 min à la voix
- Coût : 0.0091 $
- Rythme et étiquettes : plan of 3.6 min (target 1.5 to 3 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s4']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 7 of 8 gestures aim at what the same beat just wrote
