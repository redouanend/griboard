# info-lycee : Plus grand élément d'une liste, et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Écrire une fonction qui parcourt une liste et garde le maximum ; Comprendre le rôle d'une variable de référence ; Compter les comparaisons effectuées par un parcours ; Justifier le nombre de comparaisons pour n éléments

## Plan

1. Le problème et la méthode (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Écrire la fonction maximum (question, 50 s)
4. 2) Trouver le plus grand à la main (question, 40 s)
5. 3) Combien de comparaisons pour n éléments ? (question, 50 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le problème et la méthode

- « L'idée : on garde en mémoire un candidat, le premier élément, et on le remplace chaque fois qu'on rencontre plus grand. »
  - texte : **Idée :** garder un **candidat** et le comparer à chaque élément.
  - mark sur t_idee « candidat »
- « Imagine une liste de notes posée sur la table. On veut trouver la plus grande, sans utiliser la fonction max toute faite. »
  - titre d'étape : Le problème
  - texte : Liste non vide, sans max() : trouver le plus grand élément.
  - figure fil (560×200) : vide, remplie ensuite
  - texte dans fil : 12

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Voici la liste posée sur la table. Son premier élément devient le candidat : c'est le plus grand que l'on connaisse pour l'instant. »
  - texte dans fil : candidat
  - underline sur cand
- « Il reste à parcourir les autres éléments, un par un, sans savoir d'avance lequel est le plus grand. »
  - texte : Parcours : élément après élément.
- « Pour chaque élément rencontré, on le compare au candidat. Si cet élément est plus grand, il prend la place du candidat. »
  - texte : Si élément > candidat, alors candidat = élément.
  - mark sur t_regle « alors candidat = élément »
- « Une seule règle doit marcher pour tous les éléments, quelle que soit la liste. »
  - texte : Démarche à choisir ci-dessous.

**Question** (methode) : À ton avis, on fait quoi pour trouver le plus grand élément ?
  - 1. Comparer seulement les deux premiers
  - 2. Garder un candidat et le comparer à chaque élément
  - 3. Additionner les éléments, puis diviser par n
- Réponse attendue : choix 2 : Garder un candidat et le comparer à chaque élément
- Indice 1 : Pense à ce qui se passe si le plus grand est le dernier élément de la liste.
- Solution :
  - « On pourrait penser à comparer seulement les deux premiers : mais le plus grand peut se trouver à la fin, et il serait oublié. »
    - texte : Comparer seulement les deux premiers : faux, le maximum peut être en fin de liste.
    - strike : t_err
    - texte : **Méthode :** garder un candidat et le comparer à chaque élément.
    - box sur t_bonne

## Étape 3 : 1) Écrire la fonction maximum

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Garder un candidat et le comparer à chaque élément
- « Passons au code. On commence par écrire la ligne qui pose le candidat, puis la boucle qui parcourt la liste. »
  - titre d'étape : 1) Écrire la fonction maximum
  - texte : def maximum(liste):
  - texte : m = liste[0]
- « La boucle passe sur chaque élément x. Dans la condition du si, il manque le nom du candidat : c'est lui qu'on compare à x. »
  - texte : for x in liste:
  - texte : if x > …:
  - texte : m = x
  - texte : return m
- « Sur la figure, le candidat est déjà repéré : la variable m vaut 12, le premier élément de la liste. »
  - texte dans fil : m = 12
  - circle sur l0

**Question** (completer) : Quel nom faut-il écrire à la place des … dans la condition ?
- Réponse attendue : critères : m
- Indice 1 : Le candidat est rangé dans la variable écrite au début, celle qui vaut 12.
- Solution :
  - « On pourrait penser à écrire x dans les deux côtés : mais comparer x à lui-même ne dit rien sur le candidat. »
    - texte : if x > x : faux, on ne compare rien au candidat.
    - strike : c_err
    - texte : if x > m : on compare chaque élément au candidat m.
    - box sur c_bon

## Étape 4 : 2) Trouver le plus grand à la main

- « Reprenons la liste avec d'autres valeurs : après le 12, il y a 5, 19 et 8. On parcourt la liste de gauche à droite. »
  - titre d'étape : 2) Trouver le plus grand à la main
  - texte dans fil : 5
  - texte dans fil : 19
  - texte dans fil : 8
- « Chaque élément est comparé au candidat m. Si l'élément est plus grand, il remplace m ; sinon, m ne change pas. »
  - texte : Si x > m : m prend la valeur de x. Sinon, m ne change pas.
  - mark sur t_rule « m ne change pas »
- « Avec 12 au départ, on regarde 5, puis 19, puis 8, et on note à chaque fois ce que vaut m. »
  - circle sur l0
  - underline sur l2

**Question** (calcul) : Quelle valeur vaut m à la fin du parcours ?
- Réponse attendue : 19 (± 0)
- Indice 1 : Compare chaque élément au candidat m, dans l'ordre : 5, puis 19, puis 8.
- Solution :
  - « On pourrait penser que c'est le dernier élément, 8 : mais 8 n'est pas plus grand que 19, donc m reste 19. »
    - texte : m = 8 (le dernier élément) : faux, 8 < 19.
    - strike : t_err_2
    - texte : Fin du parcours : m = 19, le plus grand élément.
    - box sur t_fin

## Étape 5 : 3) Combien de comparaisons pour n éléments ?

- « C'est bien ça : j'écris le résultat. »
  - texte : Fin du parcours : m = 19, le plus grand élément.
- « Compter les comparaisons, c'est compter combien de fois on pose la question « x est-il plus grand que m ? ». »
  - titre d'étape : 3) Combien de comparaisons pour n éléments ?
  - texte : **Comparaison :** un test « x > m » dans la boucle.
  - mark sur t_count « un test « x > m » »
- « Le premier élément est déjà le candidat m : on ne le compare pas à lui-même, la boucle ne le reprend pas. »
  - texte dans fil : candidat au départ : pas comparé
  - circle sur l0
- « Les autres éléments, eux, sont chacun comparés une fois au candidat. »
  - texte : Éléments restants : tous sauf le premier.
  - underline sur t_rest « sauf le premier »

**Question** (calcul) : Pour une liste de n éléments, combien de comparaisons la fonction fait-elle ?
- Réponse attendue : `n - 1`
- Indice 1 : Compte les éléments qui sont comparés au candidat, en excluant celui du départ.
- Solution :
  - « On pourrait penser à n comparaisons, une par élément : mais le premier élément n'est jamais comparé à lui-même. »
    - texte : n comparaisons : faux, le premier élément n'est pas comparé.
    - strike : t_err_4
    - texte : Il reste n − 1 éléments à comparer : n − 1 comparaisons.
    - box sur t_fin_4

## Étape 6 : À retenir

- « Pour retenir la méthode, il suffit de quatre étapes. On les lit dans l'ordre, comme une recette. »
  - titre d'étape : À retenir
  - liste : Prendre le premier élément comme candidat m. ; Parcourir les autres éléments un par un. ; Si x > m, alors m prend la valeur de x. ; Renvoyer m à la fin du parcours.
- « Cette méthode marche pour toute liste non vide, car chaque élément est comparé au candidat, et le plus grand finit forcément par le remplacer. »
  - texte : Pourquoi ça marche : tout élément est comparé au candidat.
  - mark sur t_pour « tout élément est comparé au candidat »
- « Pour le compte, retiens que la fonction fait n moins un comparaisons : le premier élément sert de départ et n'est pas comparé. »
  - texte : Comparaisons : n − 1 pour une liste de n éléments.
  - underline sur t_compte « n − 1 »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[2].el{l0}.at: a text in a figure needs `at`: near an element of the figure

Retiré par le code :

- s2_m : 'walk' left out

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 3.8 min à la voix
- Coût : 0.0145 $
- Rythme et étiquettes : lesson ≈ 3.5 min of voice (target 1.5 to 3 min for court) ; plan of 4.2 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 12 of 16 gestures aim at what the same beat just wrote
