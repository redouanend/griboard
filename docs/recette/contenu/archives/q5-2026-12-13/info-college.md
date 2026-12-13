# info-college : Qu'est-ce qu'un algorithme ?

- **Énoncé** : c'est quoi un algorithme ? on fait du Scratch en 5e
- **Domaine / niveau demandé** : Informatique, collège (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Comprendre ce qu'est un algorithme ; Reconnaître une suite d'instructions ; Voir un exemple simple en Scratch ; Comprendre que l'ordre des instructions compte

## Plan

1. Une recette de cuisine (explain, 35 s)
2. Un algorithme, c'est une suite d'instructions (explain, 45 s)
3. À toi : Un algorithme, c'est une suite d'instructions (question, 45 s)
4. Un exemple en Scratch (question, 45 s)
5. L'ordre compte (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Une recette de cuisine

- « Avant d'être un mot d'informatique, un algorithme est quelque chose que tu connais déjà : une recette de cuisine. »
  - titre d'étape : 1. Une recette de cuisine
  - texte : Une **recette** : une liste d'étapes pour réussir un plat.
- « Une recette dit quoi faire, dans quel ordre, pour arriver au résultat voulu. Un algorithme fait la même chose, mais pour un ordinateur. »
  - liste : Casser les œufs ; Battre les œufs ; Ajouter la farine ; Cuire 20 minutes

## Étape 2 : Un algorithme, c'est une suite d'instructions

- « Un algorithme, c'est une suite d'instructions simples, écrites dans un ordre précis, qui mène à un résultat. La recette en est un exemple. »
  - titre d'étape : 2. Un algorithme, c'est une suite d'instructions
  - texte : **Algorithme** : une suite d'instructions, exécutée dans l'ordre.
  - mark sur t_def « suite d'instructions »
- « Dans Scratch, chaque instruction est un bloc. Tu empiles les blocs, et le lutin les exécute de haut en bas, un par un. »
  - figure f_scratch (560×300) : vide, remplie ensuite
  - dessin rect b1 dans f_scratch
  - dessin rect b2 dans f_scratch
  - dessin rect b3 dans f_scratch
  - texte dans f_scratch : dire Bonjour
- « Le lutin lit le bloc du haut, puis celui d'en dessous, puis le suivant. Il ne saute aucune instruction. »
  - dessin arrow fl1 dans f_scratch
  - dessin arrow fl2 dans f_scratch
- « Donc un programme Scratch est un algorithme : on peut le lire comme une recette, de haut en bas. »
  - texte : Un programme Scratch = un algorithme.
  - box sur t_concl

Mot nouveau : **Algorithme** : Une suite d'instructions simples, dans un ordre précis.

## Étape 3 : À toi : Un algorithme, c'est une suite d'instructions

- « Reprenons la pile de blocs. Ajoutons un quatrième bloc tout en bas, en pointillés pour l'instant, avec un point d'interrogation. »
  - dessin rect b4 dans f_scratch
  - texte dans f_scratch : ?
- « Rappel : le lutin exécute les blocs de haut en bas, un par un, sans en sauter aucun. Il ne passe au suivant qu'une fois le bloc précédent fini. »
  - highlight fl2

**Question** (predire) : Quand le lutin exécute-t-il le nouveau bloc ?
  - 1. en premier
  - 2. en dernier
  - 3. en même temps que le bloc du haut
- Réponse attendue : choix 2 : en dernier
- Indice 1 : Compte les blocs qui sont au-dessus du nouveau bloc.
- Indice 2 : Le lutin ne saute aucun bloc.
- Solution :
  - « On pourrait penser qu'il part en premier, mais ce n'est pas le cas : il attend que les trois blocs du dessus soient finis. »
    - texte : On pourrait penser : en premier
    - strike : t_err
    - texte : Réponse : en dernier, après « dire Bonjour ».
    - box sur t_good

## Étape 4 : Un exemple en Scratch

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** en dernier
- « Voyons un vrai exemple : on demande au lutin de dire Bonjour, puis de faire trois pas, dans cet ordre. »
  - highlight b3
- « Chaque bloc donne un ordre au lutin. Le bloc « avancer de 3 pas » fait avancer le lutin de trois cases dans la direction où il regarde. »
  - dessin arrow move dans f_scratch
  - texte dans f_scratch : 3 pas

**Question** (calcul) : Si le lutin commence à la case 0, à quelle case se trouve-t-il après le programme ?
- Réponse attendue : 3 (± 0), calcul : `3`
- Indice 1 : Le bloc « dire Bonjour » ne bouge pas le lutin.
- Indice 2 : Seul le bloc « avancer de 3 pas » le déplace.
- Solution :
  - « On pourrait penser à 6, en comptant deux fois les trois pas, mais le programme ne fait avancer qu'une fois. »
    - texte : On pourrait penser : 6 cases
    - strike : t_err2
    - texte : Réponse : case 3, un seul bloc de déplacement.
    - box sur t_good2

## Étape 5 : L'ordre compte

- « Du premier coup ! J'écris le résultat. »
  - texte : Réponse : case 3, un seul bloc de déplacement.
- « Regarde maintenant la pile d'origine, puis imagine deux de ses blocs échangés de place. »
  - highlight b1
  - highlight b3
- « Les mêmes blocs sont là, mais ils ne sont plus dans le même ordre. Le lutin lit toujours de haut en bas. »

**Question** (qcm) : Si on échange les blocs « dire Bonjour » et « avancer de 3 pas », le résultat change-t-il ?
  - 1. Non, c'est le même
  - 2. Oui, ça change
  - 3. Ça dépend du lutin
- Réponse attendue : choix 2 : Oui, ça change
- Indice 1 : Le lutin exécute les blocs dans l'ordre où ils sont.
- Indice 2 : Pense à ce qui se passe quand le lutin avance avant ou après avoir dit Bonjour.
- Solution :
  - « On pourrait penser que non, puisque ce sont les mêmes blocs. Mais l'ordre décide de ce que fait le lutin à chaque instant. »
    - texte : On pourrait penser : c'est le même
    - strike : t_err3
    - texte : Réponse : oui, le résultat change avec l'ordre.
    - box sur t_good3

## Étape 6 : À retenir

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Oui, ça change
- « Pour retenir la notion, trois gestes suffisent. D'abord, écrire les instructions simples, puis les mettre dans un ordre précis. »
  - titre d'étape : 3. À retenir
  - liste : Écrire des instructions simples, une par bloc. ; Les mettre dans un ordre précis. ; Lire le programme de haut en bas, sans rien sauter.
  - underline sur l_retenir « dans un ordre précis »
- « Le lutin fait exactement cela : il exécute le bloc du haut, puis le suivant, sans en sauter aucun. »
  - highlight b1
- « Pour vérifier un programme, suis-le pas à pas, comme le lutin le ferait. »
  - texte : Vérifier : suivre le programme bloc après bloc.
  - mark sur t_verif « suivre le programme bloc après bloc »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : schema: steps[1]{s2}.beats[1].do[4].el{x1}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[1]{s2}.beats[1].do[5].el{x2}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[1]{s2}.beats[1].do[6].el{x3}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[1]{s2}.beats[2].say: etc_style: 'ainsi de suite' in "Le…
- s4 · suite · invalide : given beats[0]: answer_given: the answer of the « À toi » question (« Oui, ça change ») is already said before it: « Imagine maintenant qu'on échange deux blocs de la pile, sans rien changer d'autre. ». Make the student search first: this beat prepares the question without its answer; the answer com

Retiré par le code :

- s2 : 'x1' left out
- s2 : 'x2' left out
- s3 : 't_ex' left out
- s4 : 't_ordre' left out

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 3.2 min à la voix
- Coût : 0.0143 $
- Rythme et étiquettes : plan of 3.9 min (target 1.5 to 3 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 7 of 7 gestures aim at what the same beat just wrote
