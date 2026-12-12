# info-lycee : Plus grand élément d'une liste, et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Parcourir une liste avec une boucle ; Garder le plus grand élément trouvé ; Compter les comparaisons effectuées

## Plan

1. Le problème (explain, 40 s)
2. Écrire la fonction (question, 60 s)
3. Parcourir et comparer (question, 50 s)
4. Compter les comparaisons (question, 50 s)
5. À retenir (explain, 30 s)

## Étape 1 : Le problème

- « On veut le plus grand nombre d'une liste, sans utiliser la fonction max. Il faut donc comparer les éléments deux à deux, comme on le ferait à la main. »
  - titre d'étape : 1. Le problème
  - texte : Écrire **maximum(liste)** qui renvoie le plus grand élément, **sans max()**.
  - texte : **Cherché** : le plus grand élément, puis le nombre de comparaisons pour n éléments.
- « Prenons une petite liste pour fixer les idées : 3, 7, 2, 9. On garde un candidat et on le remplace quand on trouve plus grand. »
  - liste : liste : 3, 7, 2, 9 ; candidat au départ : 3

## Étape 2 : Écrire la fonction

- « Il faut maintenant une fonction complète. On commence par sa ligne d'en-tête, puis on prépare un candidat. »
  - titre d'étape : 2. Écrire la fonction
  - texte : def maximum(liste):
- « Le candidat est la valeur qu'on garde en mémoire comme plus grand élément pour l'instant. Il change chaque fois qu'on trouve mieux. »
  - texte : candidat = …
- « On sait que la liste n'est pas vide, donc elle contient au moins un élément. Et ses nombres peuvent être négatifs. »
  - texte : Hypothèses : liste **non vide**, nombres parfois **négatifs**.
  - underline sur t_hyp « non vide »
- « Il reste à remplir les points de la ligne du candidat : c'est la valeur de départ, celle avec laquelle on commence à comparer. »
  - circle sur code_cand « … »

**Question** (qcm) : Quelle valeur prend le candidat au départ ?
  - 1. 0
  - 2. le premier élément
  - 3. le dernier élément
- Réponse attendue : choix 2 : le premier élément
- Indice 1 : Imagine une liste où tous les nombres sont négatifs.
- Solution :
  - « On pourrait penser à 0, mais avec la liste −5, −2, −9, le candidat 0 resterait le plus grand à tort. Le candidat doit être un élément réel de la liste. »
    - texte : Faux : 0 n'est pas dans la liste −5 ; −2 ; −9.
    - strike : t_err
  - « Le premier élément est forcément dans la liste, et la liste n'est pas vide : on écrit donc candidat égal à liste indice zéro. »
    - texte : candidat = liste[0]
    - box sur t_bon

## Étape 3 : Parcourir et comparer

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** le premier élément
- « Maintenant on parcourt la liste, élément par élément, avec une boucle. Chaque élément x est comparé au candidat. »
  - titre d'étape : 3. Parcourir et comparer
  - texte : for x in liste:
- « Si x est plus grand que le candidat, x devient le nouveau candidat. Sinon, on ne change rien. »
  - texte : if x > candidat:
  - texte : candidat = x
- « On reprend l'exemple 3, 7, 2, 9 : le candidat vaut 3, et le premier élément comparé est 7. »
  - liste : candidat = 3 ; x = 7 : 7 > 3 est vrai
  - circle sur code_if « x > candidat »

**Question** (calcul) : Après la comparaison de 7 avec 3, quelle valeur vaut le candidat ?
- Réponse attendue : 7 (± 0), calcul : `max(3, 7)`
- Indice 1 : La condition x > candidat est vraie : que fait alors le programme ?
- Solution :
  - « On pourrait penser à garder 3, mais la condition est vraie, donc le candidat doit être mis à jour. »
    - texte : Faux : 3 reste en mémoire alors que 7 est plus grand.
    - strike : t_err_2
  - « Puisque 7 est plus grand que 3, le candidat devient 7 : c'est la mise à jour de la boucle. »
    - texte : candidat = 7
    - box sur t_bon_2

## Étape 4 : Compter les comparaisons

- « C'est bien ça : j'écris le résultat. »
  - texte : candidat = 7
- « Pour compter les comparaisons, on regarde ce que fait la boucle à chaque passage. Chaque tour compare un élément x au candidat. »
  - titre d'étape : 4. Compter les comparaisons
  - texte : Une comparaison = un test **x > candidat**.
  - underline sur t_compte « x > candidat »
- « La boucle passe sur chaque élément de la liste, sans exception, y compris le premier. Le candidat est donc comparé à tous les éléments. »
  - liste : tour 1 : x = 3 ; tour 2 : x = 7 ; tour 3 : x = 2 ; tour 4 : x = 9
- « Pour la liste 3, 7, 2, 9, on fait donc un test pour chaque tour de boucle. »
  - circle sur l_tours « tour 4 »

**Question** (predire) : Combien de tests x > candidat sont faits sur la liste 3, 7, 2, 9 ?
- Réponse attendue : 4 (± 0), calcul : `4`
- Indice 1 : Compte les tours de la boucle, un par élément.
- Solution :
  - « On pourrait penser à 3, en oubliant le premier élément. Mais la boucle teste aussi 3 contre lui-même : 3 > 3 est faux, et le test est bien fait. »
    - texte : Faux : 3 n'est pas exclu, il est aussi testé.
    - strike : t_err_3
  - « Il y a un test par élément, donc quatre tests pour quatre éléments. »
    - texte : 4 comparaisons pour 4 éléments
    - box sur t_bon_3

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : 4 comparaisons pour 4 éléments
- « Pour retenir cette méthode, il suffit de trois gestes. On les répète dans le même ordre pour n'importe quelle liste. »
  - titre d'étape : 5. À retenir
  - liste : Candidat = premier élément de la liste. ; Pour chaque élément x : si x > candidat, alors candidat = x. ; Compter un test par élément : pour n éléments, n comparaisons.
- « Le premier geste donne un point de départ réel, pas 0, car 0 peut ne pas être dans la liste. »
  - underline sur l_retenir « premier élément de la liste »
- « Le deuxième geste est la boucle : on ne garde que le plus grand vu jusqu'ici. »
  - circle sur l_retenir « candidat = x »
- « Le troisième geste répond à la question de comptage : une comparaison par élément, donc n au total. »
  - tick sur l_retenir

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : question: question_rule: step `s3` (predire): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s4 · suite · invalide : schema: steps[3].question.answer.expr: String should match pattern '^[0-9A-Za-z_ +\-*/^().,<>=!]+$'

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 3.7 min à la voix
- Coût : 0.0127 $
- Rythme et étiquettes : lesson ≈ 3.4 min of voice (target 1.5 to 3 min for court) ; plan of 3.8 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most)
