# info-college : Qu'est-ce qu'un algorithme ?

- **Énoncé** : c'est quoi un algorithme ? on fait du Scratch en 5e
- **Domaine / niveau demandé** : Informatique, collège (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Savoir ce qu'est un algorithme ; Reconnaître un algorithme dans une recette ; Lire un algorithme simple pas à pas ; Relier un script Scratch à un algorithme

## Plan

1. Une recette de cuisine (explain, 35 s)
2. Un algorithme pas à pas (explain, 45 s)
3. À toi : Un algorithme pas à pas (question, 45 s)
4. Le rôle des instructions (question, 35 s)
5. Scratch, c'est un algorithme (question, 35 s)
6. À retenir (explain, 25 s)

## Étape 1 : Une recette de cuisine

- « Imagine que tu veux faire des crêpes. Tu suis une recette : une liste d'étapes, dans un ordre précis, pour obtenir le résultat. »
  - titre d'étape : 1. Une recette de cuisine
  - texte : **Un algorithme** : une suite d'étapes précises pour obtenir un résultat.
  - liste : Casser les œufs ; Mélanger avec la farine ; Verser du lait ; Cuire dans une poêle
- « Si tu changes l'ordre, ça ne marche plus : tu ne peux pas cuire la pâte avant de la mélanger. »
  - strike : l_recette
  - texte : l'ordre compte

## Étape 2 : Un algorithme pas à pas

- « Un algorithme se lit pas à pas : on exécute une instruction, puis la suivante, sans jamais en sauter une. C'est ce qu'un ordinateur fait aussi. »
  - titre d'étape : 2. Un algorithme pas à pas
  - texte : On exécute **une instruction après l'autre**, dans l'ordre.
  - highlight l_recette
- « Prenons la recette : la première instruction dit de casser les œufs. Tant qu'elle n'est pas faite, on ne passe pas à la suivante. »
  - texte : Étape 1 : casser les œufs (fait)
  - tick sur t_i1
- « Chaque instruction doit être assez simple pour qu'on sache la faire sans réfléchir. Dire « faire une bonne pâte » ne suffit pas : il faut dire quoi mélanger, et combien. »
  - texte : Instruction précise = on sait la faire
- « Quand la recette est terminée, le résultat est là. Si l'ordre change ou qu'une étape manque, le résultat change ou disparaît. »
  - circle sur l_recette « Cuire dans une poêle »

Mot nouveau : **algorithme pas à pas** : Une suite d'instructions simples, exécutées une par une, dans l'ordre.

## Étape 3 : À toi : Un algorithme pas à pas

- « Samuel te propose un petit test. Regarde bien le tableau de la recette, puis réponds calmement. »
  - titre d'étape : À toi : Un algorithme pas à pas
  - texte : Recette des crêpes, dans l'ordre : casser, mélanger, verser, cuire.
  - highlight l_recette
- « Si on inverse les deux premières instructions, on mélange avant de casser les œufs, ce qui n'est pas possible. »
  - texte : Ordre inversé : mélanger, puis casser les œufs.
  - cross sur t_q_inv « mélanger, puis casser »

**Question** (methode) : Si on inverse « casser les œufs » et « mélanger », que se passe-t-il ?
  - 1. La recette marche toujours
  - 2. On ne peut plus mélanger ce qui n'existe pas encore
  - 3. La cuisson devient plus rapide
- Réponse attendue : choix 2 : On ne peut plus mélanger ce qui n'existe pas encore
- Indice 1 : Pense à ce qui doit exister avant de pouvoir être mélangé.
- Solution :
  - « On pourrait penser que l'ordre ne compte pas, mais la farine ne se mélange pas à des œufs qu'on n'a pas encore cassés. »
    - strike : t_q_inv
    - box sur t_q_intro

## Étape 4 : Le rôle des instructions

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** On ne peut plus mélanger ce qui n'existe pas encore
- « Reprenons la recette. Chaque instruction doit pouvoir se faire sans qu'on ait à deviner la suite. »
  - titre d'étape : 3. Le rôle des instructions
  - texte : Rôle d'une instruction : dire **quoi faire**, sans deviner.
  - highlight l_recette
- « Une instruction vague, comme « faire une bonne pâte », laisse l'ordinateur ou le cuisinier dans le doute. »
  - texte : « Faire une bonne pâte » : que faire, exactement ?

Mot nouveau : **instruction** : Une action précise qu'on exécute dans un algorithme.

**Question** (predire) : Pour qu'une instruction soit utile dans un algorithme, il faut surtout qu'elle…
  - 1. soit vague, pour laisser le choix
  - 2. soit assez simple pour être faite sans réfléchir
  - 3. puisse être faite dans n'importe quel ordre
- Réponse attendue : choix 2 : soit assez simple pour être faite sans réfléchir
- Indice 1 : Pense à ce qu'on peut faire tout de suite, sans chercher ce que l'auteur voulait dire.
- Solution :
  - « On pourrait penser qu'une consigne vague suffit, mais l'ordinateur ne peut pas deviner ce qu'on veut. Il faut une instruction claire. »
    - texte : Une consigne vague suffit : faux.
    - strike : t_err
    - box sur t_simple

## Étape 5 : Scratch, c'est un algorithme

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** soit assez simple pour être faite sans réfléchir
- « Passons à Scratch, que tu connais déjà. Un script est une liste de blocs posés les uns sous les autres. »
  - titre d'étape : 4. Scratch, c'est un algorithme
  - texte : Un **script Scratch** : des blocs empilés, lus de haut en bas.
  - liste : avancer de 10 pas ; tourner de 90 degrés ; dire Bonjour
- « Chaque bloc fait une seule action précise, et le lutin les exécute dans l'ordre, de haut en bas, sans en sauter. »
  - highlight l_blocs
  - circle sur l_blocs

Mot nouveau : **script** : Suite de blocs d'instructions qu'un programme exécute dans l'ordre.

**Question** (qcm) : Un script Scratch, c'est un algorithme ?
  - 1. C'est seulement un jeu
  - 2. C'est une suite d'instructions ordonnées
  - 3. Il manque des chiffres
- Réponse attendue : choix 2 : C'est une suite d'instructions ordonnées
- Indice 1 : Regarde ce que fait le lutin : il suit des instructions, les unes après les autres.
- Solution :
  - « On pourrait penser qu'un jeu n'est pas un algorithme, mais le lutin suit une suite d'instructions précises : c'est bien un algorithme. »
    - texte : Un jeu n'est pas un algorithme : faux.
    - strike : t_err_2
    - texte : Un script Scratch est un algorithme : une suite d'instructions ordonnées.
    - box sur t_ok

## Étape 6 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** C'est une suite d'instructions ordonnées
- « Pour finir, retenons la méthode. Un algorithme se reconnaît à trois choses, qu'on peut vérifier à chaque fois. »
  - titre d'étape : 5. À retenir
  - liste : Une suite d'instructions précises ; Un ordre à respecter, de haut en bas ; Chaque instruction faisable sans réfléchir
- « Si une de ces trois conditions manque, ce n'est plus un algorithme : l'ordinateur ou le cuisinier ne sait pas quoi faire. »
  - highlight l_retenir
  - tick sur l_retenir

## Contrôles et coût

Refus et réparations :

- s4 · suite · invalide : schema: steps[4]{s4}.beats[1].do[1].text: "dans l'ordre" is not in the text (bold marks ** left out, spaces as written) ('l_blocs')

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 3.7 min (plan), ≈ 3.2 min à la voix
- Coût : 0.0114 $
- Rythme et étiquettes : plan of 3.7 min (target 1.5 to 3 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most)
