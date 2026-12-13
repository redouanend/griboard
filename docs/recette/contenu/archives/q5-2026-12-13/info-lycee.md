# info-lycee : Plus grand élément d'une liste, et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Écrire une fonction qui parcourt une liste et garde un maximum ; Expliquer pourquoi on initialise avec le premier élément ; Compter les comparaisons faites par un parcours de n éléments

## Plan

1. Le problème et l'idée (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Écrire la fonction (question, 45 s)
4. Combien de comparaisons ? (question, 40 s)
5. Bilan et pièges (explain, 30 s)

## Étape 1 : Le problème et l'idée

- « Prenons la liste 3, 8, 5, 1. On parcourt les éléments de gauche à droite, et le candidat devient 8. »
  - liste : candidat = 3 ; 8 > 3 : candidat = 8 ; 5 < 8 : on ne change rien ; 1 < 8 : on ne change rien
  - circle sur l_ex « 8 »
- « Prenons la liste 3, 8, 5, 1. On parcourt les éléments de gauche à droite, et le candidat devient 8. »
  - liste : candidat = 3 ; 8 > 3 : candidat = 8 ; 5 < 8 : on ne change rien ; 1 < 8 : on ne change rien
  - circle sur l_ex_2 « 8 »

## Étape 2 : À ton avis, on fait quoi ?

- « Reprenons notre liste, 3, 8, 5, 1. Il faut en ressortir un seul nombre, le plus grand, sans utiliser max(). »
  - underline sur l_ex « candidat »
  - texte : Données : liste non vide, pas de max(). **Cherché** : le plus grand élément.
- « On ne regarde jamais qu'un élément à la fois, donc il faut retenir quelque chose en chemin. »
  - texte : On garde en mémoire le meilleur trouvé jusqu'ici.
- « Pour chaque élément, il faut décider si le candidat reste le même ou s'il change. Tout dépend de la comparaison entre les deux. »

**Question** (methode) : Pour trouver le plus grand élément, quelle démarche choisis-tu ?
  - 1. Additionner les éléments
  - 2. Garder le plus petit
  - 3. Garder le plus fort
- Réponse attendue : choix 3 : Garder le plus fort
- Indice 1 : Pense à ce que tu gardes en mémoire pendant que tu parcours la liste.
- Solution :
  - « On pourrait penser à additionner, mais 17 n'est pas dans la liste : on cherche un élément, pas une somme. »
    - texte : On pourrait penser à additionner les éléments.
    - strike : t_err
  - « La bonne démarche : on garde le candidat, on le compare à chaque élément, et on le remplace s'il est plus grand. »
    - texte : Garder un candidat, comparer, remplacer si plus grand.
    - box sur t_ok

## Étape 3 : Écrire la fonction

- « Du premier coup, c'est ça. »
- « Le candidat démarre au premier élément, pour avoir une valeur de départ. Ensuite on parcourt la liste et on remplace le candidat seulement quand l'élément est plus grand. »
  - liste : def maximum(liste): ; candidat = liste[0] ; for x in liste: ; if x > candidat: ; candidat = x ; return candidat
  - underline sur code « candidat = liste[0] »
- « Le test if x > candidat est la comparaison de notre méthode. Le return renvoie le candidat une fois la liste parcourue. »
  - circle sur code « if x > candidat »
- « Testons la fonction sur la liste 4, 9, 2 : on suit le candidat élément par élément. »
  - texte : Liste : 4, 9, 2. Trace : candidat = 4, puis 9 > 4 donc 9, puis 2 < 9.

**Question** (calcul) : Que renvoie maximum([4, 9, 2]) ?
- Réponse attendue : 9 (± 0), calcul : `9`
- Indice 1 : Suis le candidat : il change seulement quand un élément est plus grand.
- Solution :
  - « On pourrait penser que la fonction renvoie le premier élément, 4 : mais le test if x > candidat remplace 4 par 9. »
    - texte : On pourrait penser à renvoyer 4, le premier élément.
    - strike : t_err2
  - « Le return est exécuté après la boucle, donc il renvoie le dernier candidat gardé : 9. »
    - texte : maximum([4, 9, 2]) renvoie 9.
    - box sur t_ok2

## Étape 4 : Combien de comparaisons ?

- « Du premier coup ! J'écris le résultat. »
  - texte : maximum([4, 9, 2]) renvoie 9.
- « Regardons le test à l'intérieur de la boucle. Il est exécuté une fois pour chaque élément de la liste, le premier compris. »
  - circle sur code « if x > candidat »
- « Chaque passage fait donc une seule comparaison, entre x et le candidat du moment. »
  - texte : 1 passage de la boucle = 1 comparaison x > candidat.

**Question** (calcul) : Pour une liste de n éléments, combien de comparaisons fait la fonction maximum ?
- Réponse attendue : `n`
- Indice 1 : Compte les passages de la boucle, et rappelle-toi que le premier élément passe aussi dans la boucle.
- Solution :
  - « On pourrait penser à n − 1, puisque le premier élément sert de candidat. Mais la boucle parcourt toute la liste, donc le premier est aussi comparé à lui-même. »
    - texte : On pourrait penser à n − 1 comparaisons.
    - strike : t_err3
  - « Il y a donc un test par élément : la fonction fait n comparaisons. »
    - texte : n comparaisons pour une liste de n éléments.
    - box sur t_ok3

## Étape 5 : Bilan et pièges

- « Retenons la méthode : on garde un candidat, on le compare à chaque élément, et on le remplace seulement s'il est plus grand. »
  - titre d'étape : 4. Bilan et pièges
  - texte : Méthode : candidat = premier élément, puis comparer et remplacer.
  - mark sur t_bilan « comparer et remplacer »
- « Le piège classique : initialiser le candidat à 0. Avec la liste −5, −2, la fonction renverrait 0, qui n'est pas dans la liste. »
  - texte : candidat = 0 : renvoie 0 pour −5, −2, faux.
  - strike : t_piege
- « Le bon départ est le premier élément de la liste, car il en fait partie et la liste n'est pas vide. »
  - texte : Départ : liste[0], un élément réel de la liste.
  - box sur t_ok4

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[2].el.symbol: unknown library symbol 'lib:rectangle' (close: lib:arc_angle, lib:echange, lib:regle, lib:triangle)
- s2_m · suite · invalide : given beats[2]: answer_given: the answer of the « À toi » question (« Remplacer si plus grand ») is already said before it: « Un élément ne peut remplacer le meilleur trouvé que s'il est plus grand que lui. ». Make the student search first: this beat prepares the question without its answer; the ans | choice_given question: answer_given: the right choice « Remplacer si plus grand » repeats « gran…

Retiré par le code :

- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « Prenons la liste 3, 8, 5, 1. ». Each beat says something new
- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « On parcourt les éléments de gauche à droite, et le candidat devient 8. ». Each beat says someth

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.3 min (plan), ≈ 3.2 min à la voix
- Coût : 0.0147 $
- Rythme et étiquettes : plan of 3.3 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 8 of 11 gestures aim at what the same beat just wrote
