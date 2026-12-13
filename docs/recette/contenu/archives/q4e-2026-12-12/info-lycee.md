# info-lycee : Plus grand élément d'une liste, et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Parcourir une liste avec une boucle for ; Garder un maximum courant et le mettre à jour ; Compter les comparaisons effectuées par un algorithme

## Plan

1. Le problème et la liste (explain, 35 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Écrire la fonction maximum (question, 50 s)
4. Le maximum courant (question, 30 s)
5. 2) Nombre de comparaisons (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le problème et la liste

- « Prenons une liste de cinq nombres. Chaque case porte une valeur, et on la lit de gauche à droite. »
  - liste : L = [3, 8, 2, 9, 5]
- « On veut le plus grand élément d'une liste, sans utiliser la fonction max. Il faut donc parcourir la liste nous-mêmes, élément par élément. »
  - titre d'étape : 1. Le problème et la liste
  - texte : **Donnée** : une liste non vide. **Cherché** : son plus grand élément, sans `max()`.
  - figure fl (560×200) : vide, remplie ensuite
  - dessin rect c0 dans fl
  - dessin rect c1 dans fl
  - dessin rect c2 dans fl
  - dessin rect c3 dans fl
  - dessin rect c4 dans fl
  - texte dans fl : 3
  - texte dans fl : 8
  - texte dans fl : 2
  - texte dans fl : 9
  - texte dans fl : 5
- « Pour trouver le maximum, on garde en mémoire le plus grand vu jusqu'ici, et on le compare à chaque nouvel élément. »
  - texte : **Idée** : garder un maximum courant `m`, le comparer à chaque élément.
  - mark sur t_idee « maximum courant »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Te voilà devant cette liste de cinq nombres, sans le raccourci max. Il faut donc écrire la démarche toi-même. »
  - titre d'étape : 1) À ton avis, on fait quoi ?
- « Pour Python, une boucle for passe sur chaque élément, un par un, de gauche à droite. »
  - texte : Une boucle `for` passe sur **chaque** élément, un par un.
- « On commence au premier élément : le 3 est le seul nombre vu pour l'instant. »
  - texte dans fl : premier vu
  - highlight c0
- « Les trois démarches proposées ci-dessous sont des pistes possibles. Choisis celle qui permet de voir chaque nombre. »

**Question** (methode) : Pour trouver le plus grand élément de la liste, quelle démarche choisis-tu ?
  - 1. Comparer seulement le premier et le dernier élément.
  - 2. Additionner les éléments, puis diviser par leur nombre.
  - 3. Parcourir la liste en gardant le plus grand vu jusqu'ici.
- Réponse attendue : choix 3 : Parcourir la liste en gardant le plus grand vu jusqu'ici.
- Indice 1 : Une bonne démarche doit regarder chaque nombre de la liste au moins une fois.
- Solution :
  - « On pourrait penser à comparer seulement le premier et le dernier. Non : le 8 et le 9 ne seraient jamais comparés, on raterait peut-être le plus grand. »
    - texte : Comparer seulement le premier et le dernier : faux, le 8 et le 9 sont ignorés.
    - strike : t_err
  - « La bonne démarche : on parcourt la liste, on garde le plus grand vu, et on le remplace dès qu'un élément est plus grand. »
    - texte : **Méthode** : parcourir la liste, garder le plus grand vu (le maximum courant `m`), le comparer à chaque élément.
    - box sur t_bonne
    - tick sur t_bonne

**Élève simulé (erreur)** : réponse « Comparer seulement le premier et le dernier élément. » (fausse) → indice 1 vu : « Une bonne démarche doit regarder chaque nombre de la liste au moins une fois. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Voici la fonction à écrire. Le corps de la boucle est déjà prêt : pour chaque élément x, on compare x à m et on remplace m si x est plus grand. »
  - « La ligne qui manque se place juste avant la boucle, puisque m doit exister dès le premier passage. »
  - « Donc il faut décider de la valeur de m avant la boucle, sur la liste L qu'on reçoit en argument. »

## Étape 3 : 1) Écrire la fonction maximum

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Parcourir la liste en gardant le plus grand vu jusqu'ici.
- « Une erreur fréquente consiste à croire que comparer le premier et le dernier suffit. Mais le 8 et le 9 ne seraient jamais regardés, et on peut rater le plus grand. »
  - titre d'étape : 2) Écrire la fonction maximum
  - texte : Comparer seulement premier et dernier : faux, le 8 et le 9 sont ignorés.
  - strike : t_lac
- « Voici la fonction : on prend le premier élément comme maximum, puis on parcourt la liste et on compare chaque élément à m. »
  - liste : def maximum(liste): ; m = liste[0] ; for x in liste: ; if x > m: ; m = x ; return m
- « Commençons : m vaut 3, le premier élément. Ensuite, le 8 arrive, on le compare à m. »
  - highlight c1
- « Règle : si x est plus grand que m, on remplace m par x. Sinon, m ne change pas. »
  - mark sur code_fn « m = x »

**Question** (calcul) : Après avoir vu 3 puis 8, quelle valeur vaut m ?
- Réponse attendue : 8 (± 0), calcul : `8`
- Indice 1 : Compare 8 et l'ancien m, qui vaut 3.
- Solution :
  - « On pourrait penser que m reste 3, puisque c'est le premier élément. Faux : 8 est plus grand que 3, donc m devient 8. »

## Étape 4 : Le maximum courant

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 8
- « Continuons le parcours : le 8 est maintenant le maximum courant, m vaut 8. »
  - texte dans fl : m = 8 (maximum courant)
  - highlight c2
- « Le nombre suivant est le 2. On le compare à m, qui est le maximum courant. »
  - texte : Compare x = 2 avec m.
- « Règle : si x n'est pas plus grand que m, on ne touche pas à m. Le test if x > m est alors faux. »
  - mark sur t_cmp2 « x = 2 »

**Question** (calcul) : Après avoir vu 8 puis 2, quelle valeur vaut m ?
- Réponse attendue : 8 (± 0), calcul : `8`
- Indice 1 : Le 2 est-il plus grand que le maximum courant ?
- Solution :
  - « On pourrait penser que m devient 2, le dernier élément vu. Faux : m ne garde que le plus grand, donc il reste 8. »
    - texte : m devient 2 : faux, 2 n'est pas plus grand que 8.
    - strike : t_err3
    - texte : m reste 8.
    - box sur t_ok3

**Élève simulé (erreur)** : réponse « 2 » (fausse) → indice 1 vu : « Le 2 est-il plus grand que le maximum courant ? » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Passons au nombre de comparaisons. Chaque passage de la boucle fait un test : est-ce que x est plus grand que m ? »
  - « Le premier élément sert déjà de départ : on ne le compare à personne, il est pris comme m. »
  - « Les autres éléments, eux, passent chacun dans la boucle et donnent un test. »

## Étape 5 : 2) Nombre de comparaisons

- « C'est bien ça : j'écris le résultat. »
  - texte : m reste 8.
- « Une erreur fréquente : croire que m prend la valeur du dernier élément vu. Mais m garde le plus grand, comme un record affiché sur un tableau. »
  - titre d'étape : 2) Nombre de comparaisons
  - texte : Record affiché : le 8 reste, même si le 2 arrive après.
  - mark sur t_rec « le 8 reste »
- « Reprenons la liste de cinq nombres. Le premier élément sert de départ : il devient m sans être comparé à rien. »
  - highlight c0
- « Chaque élément suivant est comparé une fois à m. On compte donc les comparaisons à partir du deuxième élément. »

**Question** (calcul) : Pour une liste de 5 éléments, combien de comparaisons la boucle effectue-t-elle ?
- Réponse attendue : 4 (± 0), calcul : `5 - 1`
- Indice 1 : Le premier élément ne sert pas à une comparaison : il est déjà m au départ.
- Indice 2 : Combien reste-t-il d'éléments à comparer après le premier ?
- Solution :
  - « On pourrait penser à 5, un test par élément. Non : le premier élément n'est comparé à rien. Avec n le nombre d'éléments, il reste n moins 1 comparaisons. »
    - texte : 5 comparaisons : faux, le premier élément n'est pas comparé.
    - strike : t_err4
    - formule : $$\text{comparaisons} = n - 1$$
    - box sur f_cmp

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 4
- « Voici la méthode à retenir, en quelques étapes réutilisables pour n'importe quelle liste non vide. »
  - titre d'étape : 3. À retenir
  - liste : Initialiser m avec le premier élément. ; Parcourir les autres éléments avec une boucle for. ; Si x est plus grand que m, remplacer m par x. ; Renvoyer m à la fin de la boucle. ; Compter : le premier élément n'est jamais comparé.
- « Le même schéma sert à chercher un minimum : on change seulement le sens de la comparaison. »
  - texte : Minimum : même schéma, avec si x est plus petit que m.
- « Retiens surtout l'idée : une seule passe sur la liste, et un seul maximum courant à la fois. »
  - mark sur t_min « plus petit que m »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[1].el{fl}: empty_figure: figure 'fl' shows nothing: draw its content in this step (the cells of the grid and a few values, labels, arrows, an engine), or remove the figure
- s2 · suite · invalide : schema: steps[2]{s2}.question.solution[0].do[0].el{t_mauv}.at: a text in a figure needs `at`: near an element of the figure
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (4) is one operation away from numbers already written in the step (8 ÷ 2): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation appl
- s5 · suite · invalide : schema: steps[5]{s5}.beats[2].do[0].text: 'une seule passe' is not in the text (bold marks ** left out, spaces as written) ('t_min')

Retiré par le code :

- s2 : 'lbl_m' left out
- s2 : 'm_lbl' left out
- s2 : 't_mauv' left out
- s2 : 'm_new' left out
- s4 : 'lbl_depart' left out
- s4 : 'lbl_depart' left out
- s4 : 'lbl_cmp' left out
- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (4) is one operation away from numbers already written in the step (8 ÷ 2): the student must do the step that

- Appels : 12, réparations : 4, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 4.2 min à la voix
- Coût : 0.0216 $
- Rythme et étiquettes : lesson ≈ 3.9 min of voice (target 1.5 to 3 min for court) ; plan of 3.8 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 5 of 8 gestures aim at what the same beat just wrote ; objet: step `s2` takes `fl` up by no new drawing (`in`)
