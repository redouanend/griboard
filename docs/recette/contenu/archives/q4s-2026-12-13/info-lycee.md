# info-lycee : Maximum d'une liste en Python, sans max() : fonction et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Comprendre le rôle d'une variable qui mémorise le meilleur ; Parcourir une liste avec une boucle for ; Comparer chaque élément au maximum provisoire ; Écrire la fonction maximum complète ; Compter les comparaisons selon n ; Vérifier sur un exemple chiffré

## Plan

1. Le problème et l'idée (explain, 45 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) À ton avis, on fait quoi ? (question, 40 s)
4. 1) Écrire la fonction maximum (question, 55 s)
5. 2) Compter les comparaisons (question, 50 s)
6. 2) Vérifier sur un exemple (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème et l'idée

- « On te demande d'écrire une fonction Python qui trouve le plus grand élément d'une liste, sans utiliser la fonction max. Ensuite, on comptera les comparaisons faites. »
  - titre d'étape : 1. Le problème et l'idée
  - texte : **Données** : une liste non vide de $n$ nombres, pas de max().
  - texte : **Cherché** : la fonction maximum(liste), puis le nombre de comparaisons en fonction de $n$.
  - circle sur t_ch « le nombre de comparaisons »
- « Voici l'idée, comme un concours : on lit les nombres un par un, et on garde en mémoire le champion du moment. Prenons la liste 4, 9, 2, 7. »
  - figure scene (560×300) : vide, remplie ensuite
  - dessin rect c0 dans scene
  - dessin rect c1 dans scene
  - dessin rect c2 dans scene
  - dessin rect c3 dans scene
  - texte dans scene : 4
  - texte dans scene : 9
  - texte dans scene : 2
  - texte dans scene : 7
- « Le champion de départ est le premier élément, car la liste n'est pas vide : il existe toujours. Il est donc forcément le plus grand parmi ceux déjà vus. »
  - texte dans scene : champion = 4
  - texte : **Idée clé** : le champion est le plus grand des éléments déjà lus.
  - mark sur t_idee « le plus grand des éléments déjà lus »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Reprenons notre liste 4, 9, 2, 7. Le champion vaut 4 pour l'instant, et il reste trois éléments que nous n'avons pas encore regardés. »
  - titre d'étape : 2. À ton avis, on fait quoi ?
  - dessin arrow ar_lect dans scene
  - texte dans scene : lu maintenant : 9
- « Je regarde la deuxième case, qui contient 9. Il faut décider si ce nombre change quelque chose pour notre champion, qui vaut 4. »
  - circle sur v1
  - point champ
- « Rappelle-toi la règle d'or : le champion doit toujours être le plus grand de tous les éléments déjà lus, sans exception. »

**Question** (methode) : À ton avis, que fait-on avec le 9 lu et le champion 4 ?
  - 1. On additionne les deux
  - 2. On les compare, le plus grand reste
  - 3. On garde toujours le premier
- Réponse attendue : choix 2 : On les compare, le plus grand reste
- Indice 1 : Le champion doit rester le plus grand des éléments déjà lus.
- Solution :
  - « On pourrait penser garder le premier élément. Mais ici 9 est plus grand que 4 : garder 4 violerait la règle du champion. »
    - texte : Garder toujours le 4 : faux, car 9 > 4.
    - strike : t_faux
  - « La bonne démarche : comparer l'élément lu au champion, et si l'élément est plus grand, il devient le nouveau champion. »
    - texte : **Méthode** : comparer l'élément lu au champion ; s'il est plus grand, il le remplace.
    - box sur t_meth

**Élève simulé (erreur)** : réponse « On additionne les deux » (fausse) → indice 1 vu : « Le champion doit rester le plus grand des éléments déjà lus. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Nous avons posé la règle : on compare l'élément lu au champion, et le plus grand des deux devient le champion. Appliquons-la à la suite de la liste. »
  - « Le 9 a été comparé au 4, et le champion est devenu 9. »
  - « Regarde le tableau : le champion vaut maintenant 9. Pour la case du 2, on applique exactement la même règle, avec le champion actuel. »

## Étape 3 : 1) À ton avis, on fait quoi ?

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** On les compare, le plus grand reste
- « Tu as d'abord pensé à additionner : on peut croire qu'il faut combiner les nombres. Or on cherche un seul des nombres de la liste, pas un nouveau. »
  - titre d'étape : 2. Comparer avec le champion
  - texte : Comparer : $9 > 4$ est **vrai** ou **faux** ?
- « Autre image : deux joueurs se rencontrent, et seul le plus fort reste en piste. »
  - texte dans scene : 9 contre 4
- « Quand le nombre lu est strictement plus grand que le champion, il prend sa place. Sinon, le champion reste en place. »
  - circle sur champ
  - texte : Si lu > champion, alors champion = lu.
- « Continuons avec le troisième élément de la liste, le 2, que nous lisons maintenant. Applique la règle du champion que je viens d'écrire. »
  - circle sur v2

**Question** (calcul) : Le champion vaut 9 et on lit 2 : quel sera le champion ensuite ?
- Réponse attendue : 9 (± 0), calcul : `max(9, 2)`
- Indice 1 : Le 2 est-il plus grand que le champion 9 ?
- Solution :
  - « On pourrait penser que le dernier lu devient champion. Mais 2 est plus petit que 9 : le champion n'est plus le plus grand lu. »
    - texte : Champion = 2 : faux, car 2 < 9.
    - strike : t_faux2
  - « Comme 2 n'est pas plus grand que 9, le champion ne change pas : il reste 9. »
    - texte : 2 < 9 donc le champion reste 9.
    - box sur t_ok2

## Étape 4 : 1) Écrire la fonction maximum

- « C'est bien ça : j'écris le résultat. »
  - texte : 2 < 9 donc le champion reste 9.
- « Traduisons maintenant cette règle en Python. On prend le premier élément comme champion, puis on parcourt toute la liste avec une boucle for, car chaque élément doit être examiné. »
  - titre d'étape : 3. Écrire la fonction maximum
  - texte : def maximum(liste):
  - texte : champion = liste[0]
- « Le premier élément est d'abord le champion : il existe, car la liste est non vide. Ensuite, pour chaque élément lu, on applique la règle du champion. »
  - texte : for x in liste:
  - texte : if x … champion:
  - texte : champion = x
- « La condition du if traduit la règle écrite plus haut : on remplace le champion seulement quand l'élément lu est strictement plus grand que lui. »
  - texte : return champion
  - circle sur t_regle

**Question** (completer) : Quel mot manque à la place de « … » dans la ligne du if : x … champion ?
- Réponse attendue : critères : Le symbole > (strictement plus grand que)
- Indice 1 : Relis la règle : si lu est plus grand que le champion, alors il le remplace.
- Solution :
  - « On pourrait penser au symbole <, mais il remplacerait le champion par un élément plus petit : pour 9 et 4, le champion deviendrait 4, faux. »
    - texte : if x < champion : faux, car 4 < 9 .
    - strike : t_faux3
  - « Il faut donc le symbole plus grand que : si x > champion, alors champion devient x. »
    - texte : if x > champion :
    - box sur t_ok3

**Élève simulé (erreur)** : réponse « l'inverse, je crois » (fausse) → indice 1 vu : « Relis la règle : si lu est plus grand que le champion, alors il le remplace. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Passons à la deuxième question : combien de comparaisons fait cette fonction ? Une comparaison, c'est chaque test x > champion exécuté par le if. »
  - « Sur notre liste 4, 9, 2, 7, la boucle lit chaque case l'une après l'autre. Je marque d'une flèche chaque test fait. »
  - « Dans ce code, la boucle for passe sur toutes les cases, y compris la première, et le if est exécuté une fois par passage. »

## Étape 5 : 2) Compter les comparaisons

- « Tu as hésité sur le sens du symbole : on le confond vite avec son contraire. Retiens que le plus grand reste, donc le champion ne doit jamais baisser. »
  - titre d'étape : 4. Compter les comparaisons
  - texte : Chaque tour de boucle fait **une** comparaison : x > champion.
- « Sur notre liste 4, 9, 2, 7, la boucle lit quatre éléments, et chacun passe par le if. Je note un trait pour chaque comparaison. »
  - texte dans scene : | | | |
  - texte : Liste de 4 éléments : 4 tours, donc 4 comparaisons.
- « Mais le premier élément est déjà le champion : le comparer à lui-même ne sert à rien. Cette comparaison est donc inutile. »
  - circle sur v0
  - circle sur t_cpt « une »
- « Pour une liste de n éléments, on peut donc se limiter aux n moins 1 éléments restants, ce qui fait n moins 1 tours. »
  - texte : On parcourt seulement liste[1:], soit $n-1$ éléments.

**Question** (calcul) : Combien de comparaisons fait-on pour la liste 4, 9, 2, 7 en parcourant liste[1:] ?
- Réponse attendue : 3 (± 0), calcul : `4 - 1`
- Indice 1 : On ne compare pas le premier élément avec lui-même.
- Solution :
  - « On pourrait penser à 4 comparaisons, mais le premier élément n'est jamais comparé à autre chose que lui-même. »
    - texte : 4 comparaisons : faux, le 4 est le départ.
    - strike : t_faux4
  - « Il reste trois éléments à examiner : 9, 2 et 7, donc trois comparaisons. »
    - texte : 4 − 1 = 3 comparaisons
    - box sur t_ok4

## Étape 6 : 2) Vérifier sur un exemple

- « C'est bien ça : j'écris le résultat. »
  - texte : 4 − 1 = 3 comparaisons
- « Vérifions sur la liste 4, 9, 2, 7 en déroulant la fonction. Le champion part de 4, puis on compare 9, 2 et 7, un par un. »
  - titre d'étape : 5. Vérifier sur un exemple
  - texte : Départ : champion = 4
- « Premier tour : 9 est plus grand que 4, donc le champion devient 9. On le note sur la case du 9. »
  - texte : 9 > 4 : champion = 9
- « Deuxième tour : 2 est plus petit que 9, donc le champion reste 9. Le 2 ne change rien, comme tu l'as vu. »
  - texte : 2 > 9 ? non : champion = 9
  - circle sur v2
- « Dernier tour : on lit 7. Rappelle-toi qu'il est comparé au champion du moment, qui vaut 9, jamais à un autre élément. »
  - circle sur v3

**Question** (calcul) : Quelle valeur la fonction renvoie-t-elle à la fin pour 4, 9, 2, 7 ?
- Réponse attendue : 9 (± 0), calcul : `max(4, 9, 2, 7)`
- Indice 1 : Le 7 est-il plus grand que le champion actuel ?
- Solution :
  - « On pourrait penser que le dernier lu, 7, est renvoyé. Mais 7 est plus petit que 9, donc il ne remplace pas le champion. »
    - texte : Résultat = 7 : faux, car 7 < 9.
    - strike : t_faux5
  - « Le champion reste 9 jusqu'au bout : la fonction renvoie 9, et on a fait 3 comparaisons, soit n moins 1. »
    - texte : maximum([4, 9, 2, 7]) = 9
    - box sur t_ok5

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : maximum([4, 9, 2, 7]) = 9
- « Pour finir, retenons la méthode : elle sert pour tout problème où l'on cherche le meilleur élément d'une liste, sans connaître sa position à l'avance. »
  - titre d'étape : 6. À retenir
  - liste : Prendre le premier élément comme champion. ; Parcourir les autres éléments un par un. ; Si l'élément lu est plus grand, il devient champion. ; Renvoyer le champion à la fin.
- « Le premier point est justifié par la liste non vide : liste[0] existe toujours. Le champion est ainsi le plus grand des éléments déjà lus. »
  - underline sur l_ret « premier élément »
- « Pour le coût, chaque élément restant passe par une seule comparaison : n moins 1 comparaisons pour une liste de n éléments, comme sur 4, 9, 2, 7. »
  - texte : Nombre de comparaisons : $n-1$ (3 pour la liste de 4 éléments).
  - box sur t_res

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : strike beats[2]: strike_right: `strike` on `champ`, not written in this step: cross out only the text of an error written just before in the same step (« On pourrait penser… »), never a sentence of an earlier step
- s2 · suite · invalide : given beats[3]: answer_given: the value of the « À toi » question (9) is already said before it, stated: « Le champion vaut alors 9, qui a pris la place du 4. ». Give the premises (data, rule), never their application to the case asked: the student does the step that resists; the value comes in the

Retiré par le code :

- s2 : 'ar_lect2' left out
- s2 : 'lb_lect2' left out
- s2 : sentence cut: 'Je déplace la flèche de lecture sur la case suivante, qui contient 2.'
- s2 : 'ar_vs' left out
- s2 : 'ar_lect2' left out
- s2 : 'lb_lect2' left out
- s2 : sentence cut: 'Ici, le 9 affronte le champion 4 sur la scène.'
- s4 : 'ar_t2' left out
- s4 : 'ar_t3' left out
- s5 : 'ch9' left out

- Appels : 11, réparations : 2, escalades : 0
- Durée prévue : 5.2 min (plan), ≈ 6.1 min à la voix
- Coût : 0.2604 $
- Rythme et étiquettes : lesson ≈ 5.7 min of voice (target 3 to 4 min for moyen) ; plan of 5.2 min (target 3 to 4 min)
