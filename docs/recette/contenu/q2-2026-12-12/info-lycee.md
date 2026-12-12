# info-lycee : Trouver le maximum d'une liste en Python

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : parcourir une liste avec une boucle ; comparer les éléments deux à deux ; compter les comparaisons d'un algorithme

## Plan

1. Le problème (explain, 35 s)
2. Parcourir la liste (question, 45 s)
3. Comparer et garder le plus grand (question, 45 s)
4. Compter les comparaisons (question, 45 s)
5. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « On veut écrire une fonction qui renvoie le plus grand élément d'une liste, sans utiliser la fonction max. Il faut donc le trouver nous-mêmes, en comparant. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : une liste non vide, par exemple [3, 8, 2, 9, 4].
  - texte : **Cherché** : une fonction maximum(liste) qui renvoie le plus grand élément, et le nombre de comparaisons.
  - box sur t_cherche
- « L'idée est simple : on garde un candidat, le premier élément, puis on le compare à chacun des suivants. Si un suivant est plus grand, il devient le candidat. »
  - liste : candidat = premier élément ; pour chaque élément suivant : s'il est plus grand, il devient le candidat ; à la fin, le candidat est le maximum

## Étape 2 : Parcourir la liste

- « Passons au code. Le candidat est le premier élément, mais il reste à regarder tous les autres, un par un. »
  - texte : Candidat : le premier élément, `liste[0]`.
  - circle sur t_cand « liste[0] »
- « On commence donc la fonction par cette ligne. Ensuite, il nous faut une boucle qui passe sur chaque élément de la liste. »
  - texte : def maximum(liste):
  - texte : maximum = liste[0]
- « Une boucle répète une instruction pour chaque élément. Il faut donc choisir la ligne qui prend les éléments de la liste l'un après l'autre. »
  - texte : ...
- « Regarde les trois lignes proposées. À toi de jouer. »

Mot nouveau : **boucle** : Instruction qui répète un bloc de code plusieurs fois de suite.

**Question** (qcm) : Quelle ligne permet de parcourir chaque élément de la liste, un après l'autre ?
  - 1. for element in liste:
  - 2. return liste
  - 3. if element > maximum:
- Réponse attendue : choix 1 : for element in liste:
- Indice 1 : Cherche la ligne qui prend les éléments un par un, avant toute comparaison.
- Solution :
  - « On pourrait penser à if element > maximum, parce que c'est la comparaison. Mais avant de comparer, il faut prendre chaque élément : c'est le rôle de for element in liste. »
    - texte : if element > maximum : compare, mais ne prend pas les éléments.
    - circle sur t_tente
    - texte : for element in liste:
    - box sur code_4

## Étape 3 : Comparer et garder le plus grand

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** for element in liste:
- « Maintenant, la comparaison. Pour chaque élément, on regarde s'il dépasse le candidat actuel. Si oui, il faut le retenir. »
  - titre d'étape : 2. Comparer et garder le plus grand
  - texte : if element > maximum:
- « Prenons la liste [3, 8, 2]. Le candidat vaut d'abord 3, et l'élément suivant est 8. »
  - texte : Exemple : liste = [3, 8, 2], candidat = 3, élément = 8.
  - underline sur ex_liste « élément = 8 »
- « Le test if vérifie si l'élément est plus grand que le candidat. Il ne dit pas encore ce qu'on doit faire ensuite. »
  - texte : Test : 8 est-il plus grand que 3 ?
- « Réfléchis à ce que devient le candidat après ce test. À toi de jouer. »

**Question** (predire) : Après la comparaison de 8 avec le candidat 3, quelle valeur vaut maximum ?
  - 1. 3
  - 2. 8
  - 3. 2
- Réponse attendue : choix 2 : 8
- Indice 1 : Le test est vrai : 8 est plus grand que 3. Que doit faire le programme quand le test est vrai ?
- Solution :
  - « On pourrait penser à 3, parce que c'est le premier candidat. Mais 8 est plus grand : il devient le nouveau candidat, donc maximum vaut 8. »
    - texte : Garder 3 : faux, 8 est plus grand.
    - circle sur t_tente3
    - texte : maximum = element
    - box sur code_6

## Étape 4 : Compter les comparaisons

- « C'est bien ça : j'écris la réponse. »
  - texte : Garder 3 : faux, 8 est plus grand.
- « Il reste à compter le travail. Chaque fois que le test if compare un élément au candidat, on compte une comparaison. »
  - titre d'étape : 3. Compter les comparaisons
  - texte : Une **comparaison** : un passage par le test `if element > maximum`.
  - figure f_comp (560×200) : vide, remplie ensuite
  - texte dans f_comp : 3
  - texte dans f_comp : 8
  - texte dans f_comp : 2
  - texte dans f_comp : 9
  - texte dans f_comp : 4
- « Le premier élément, ici 3, sert de candidat de départ. On ne le compare à rien : on part de lui. »
  - circle sur n0
  - dessin arrow a1 dans f_comp
  - texte dans f_comp : 1
- « Puis chaque élément suivant est comparé au candidat une fois. On ajoute donc une flèche et un numéro à chaque comparaison. »
  - dessin arrow a2 dans f_comp
  - texte dans f_comp : 2
- « Les flèches suivantes marquent les comparaisons restantes, une par élément, jusqu'au dernier. »
  - dessin arrow a3 dans f_comp
  - texte dans f_comp : 3
  - dessin arrow a4 dans f_comp
  - texte dans f_comp : 4
- « Regarde la figure : combien de flèches relient les éléments, et combien d'éléments ne sont pas comparés ? À toi de jouer. »

**Question** (calcul) : Avec une liste de 5 éléments, combien de comparaisons la boucle fait-elle ?
- Réponse attendue : 4 (± 0), calcul : `5 - 1`
- Indice 1 : Le premier élément sert de candidat : est-il comparé à quelque chose ?
- Solution :
  - « On pourrait penser à 5, parce qu'il y a 5 éléments. Mais le premier sert de candidat et n'est comparé à rien : 5 − 1 = 4 comparaisons. »
    - texte : 5 comparaisons : faux, le premier élément n'est pas comparé.
    - circle sur t_tente4
    - formule : $$n - 1 \text{ comparaisons}$$
    - box sur f_comp_res

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 4
- « Retenons l'essentiel. La fonction garde un candidat, le premier élément, puis le remplace chaque fois qu'elle trouve plus grand. »
  - titre d'étape : 4. À retenir
  - liste : candidat = liste[0] ; for element in liste : if element > maximum, alors maximum = element ; renvoyer maximum à la fin
- « Chaque élément sauf le premier est comparé une fois au candidat. Pour une liste de n éléments, il y a donc n − 1 comparaisons. »
  - formule : $$n - 1 \text{ comparaisons}$$
  - box sur f_retenir
- « Tu sais maintenant écrire une recherche de maximum sans max(), et compter son travail. Bravo pour ta participation. »
  - mark sur l_retenir « maximum = element »
- « Sur la liste [3, 8, 2, 9, 4], le candidat passe de 3 à 8, puis à 9, et reste 9 jusqu'au bout. »
  - figure f_fin (560×160) : vide, remplie ensuite
  - texte dans f_fin : 3
  - texte dans f_fin : 8
  - texte dans f_fin : 2
  - texte dans f_fin : 9
  - texte dans f_fin : 4
- « Le candidat change à chaque fois qu'un élément est plus grand, et le 9 est le plus grand de la liste. »
  - circle sur k3

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : length: too_few_figures: the lesson has 1 figure(s) and needs at least 2: step `s5` draws one where it helps (a schema, a graph, an engine, a map); simple shapes drawn freely count (a small tree, points), never a `lib:` symbol that is not the object itself

- Appels : 6, réparations : 1, escalades : 0
- Durée prévue : 3.2 min (plan), ≈ 3.9 min à la voix
- Coût : 0.0125 $
- Rythme et étiquettes : lesson ≈ 3.6 min of voice (target 1.5 to 3 min for court) ; plan of 3.2 min (target 1.5 to 3 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
