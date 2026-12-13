# info-lycee : Maximum d'une liste, et nombre de comparaisons

- **Énoncé** : NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ?
- **Domaine / niveau demandé** : Informatique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Écrire une fonction qui parcourt une liste ; Garder un maximum courant et le mettre à jour ; Compter les comparaisons effectuées ; Conclure sur le nombre de comparaisons pour n éléments

## Plan

1. Le problème (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Écrire la fonction maximum (question, 50 s)
4. 2) Trouver le maximum à la main (question, 40 s)
5. 3) Compter les comparaisons (question, 45 s)
6. 4) Nombre de comparaisons pour n éléments (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème

- « On veut le plus grand élément d'une liste, sans utiliser max(). Il faut donc le chercher nous-mêmes, en parcourant la liste. »
  - titre d'étape : 1. Le problème
  - texte : Écrire **maximum(liste)** : renvoyer le plus grand élément, sans max().
  - texte : **Données** : une liste non vide. **Cherché** : son plus grand élément, et le nombre de comparaisons.
- « Prenons une liste concrète : des notes de contrôle. Chaque case est une note, et on cherche la plus haute. »
  - figure fil (560×200) : vide, remplie ensuite
  - dessin group notes_r0 dans fil
  - dessin group notes_legend0_s dans fil
  - dessin group notes_legend1_s dans fil
  - liste : notes : 12, 7, 15, 9, 11

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Reprenons la liste de notes. Je pose une flèche sur la première note, 12 : c'est notre point de départ. »
  - dessin arrow a_dep dans fil
  - texte dans fil : départ : 12
- « Une seule lecture de la liste nous suffit, et on ne peut comparer que deux nombres à la fois. On ne sait pas encore lequel est le plus grand. »
  - texte : Une lecture de gauche à droite. Deux nombres comparés à la fois.
- « Il faut donc garder en mémoire le plus grand vu jusqu'ici, et le mettre à jour quand on tombe sur plus grand. »
  - texte : Mémoire : le plus grand vu jusqu'ici.

**Question** (methode) : À ton avis, on fait quoi pour trouver le maximum ?
  - 1. Garder un maximum courant
  - 2. Comparer chaque paire
  - 3. Trier, lire le dernier
- Réponse attendue : choix 1 : Garder un maximum courant
- Indice 1 : Pense à ce que tu gardes en mémoire pendant que tu avances dans la liste.
- Solution :
  - « On pourrait penser à trier la liste d'abord. Mais trier demande bien plus de comparaisons qu'un seul passage, donc je barre cette idée. »
    - texte : Trier la liste d'abord ? Trop de comparaisons.
    - strike : t_err
  - « La bonne démarche : on garde un maximum courant, on le compare à chaque note, et on le remplace si la note est plus grande. »
    - texte : **Méthode** : garder un maximum courant, le comparer à chaque élément.
    - box sur t_ok

**Élève simulé (erreur)** : réponse « Trier, lire le dernier » (fausse, erreur prévue : « Trier, lire le dernier » (trier la liste semble simple, mais trier demande déjà beaucoup de comparaisons)) → indice 1 vu : « Tu as choisi « Trier, lire le dernier » : trier la liste semble simple, mais trier demande déjà beaucoup de comparaisons. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça. »
  - « Tout à l'heure, tu as répondu trier la liste puis lire le dernier. C'est une idée qui paraît simple, mais trier demande déjà beaucoup de comparaisons. »
  - « Essayons avec les notes 9, 4, 7. Un seul passage suffit : on garde 9, puis on compare 4, puis 7, et le maximum reste 9. »

## Étape 3 : 1) Écrire la fonction maximum

- « C'est bien ça. »
- « Tout à l'heure, tu as répondu trier la liste puis lire le dernier. C'est une idée qui paraît simple, mais trier demande déjà beaucoup de comparaisons. »
  - texte : Trier d'abord : beaucoup de comparaisons, inutile.
- « Essayons avec les notes 9, 4, 7. Un seul passage suffit : on garde 9, puis on compare 4, puis 7, et le maximum reste 9. »
  - formule : $$9 \to 4 \to 7 \quad \max = 9$$
- « Voici la méthode en Python, ligne par ligne. On commence par m égal au premier élément, puis on parcourt la liste. »
  - titre d'étape : 1. Écrire la fonction maximum
  - texte : def maximum(liste):
  - texte : m = liste[0]
  - texte : for x in liste:
- « Pour chaque note x, on la compare au maximum m. Si la condition est vraie, on remplace m par x, sinon on garde m. »
  - texte : if x … m:
  - circle sur c_if « … »
  - texte : m = x
  - texte : return m
- « Sur la figure, m vaut 12 au départ, et la note 15 le fait changer : c'est le nouveau maximum. »
  - texte dans fil : m = 15 : nouveau maximum

**Question** (completer) : Quel symbole de comparaison manque à la place de … dans la ligne if x … m ?
- Réponse attendue : critères : >
- Indice 1 : On veut remplacer m seulement quand x est plus grand que m.
- Solution :
  - « On pourrait penser à écrire le signe inférieur. Mais avec x inférieur à m, on garderait les petites notes : je barre cette idée. »
    - texte : if x < m : garde les petites notes, faux
    - strike : c_err
  - « Il faut le signe supérieur, pour que m soit remplacé par x seulement quand x est plus grand. »
    - texte : if x > m:
    - box sur c_ok

## Étape 4 : 2) Trouver le maximum à la main

- « Reprenons la liste 12, 7, 15, 9, 11. On suit la mémoire m note après note, comme la fonction le fait. »
  - titre d'étape : 2. Trouver le maximum à la main
  - texte : Liste : 12, 7, 15, 9, 11. Au départ, **m = 12**.
  - texte dans fil : m = 12
- « Pour chaque note, on pose la même question : la note est-elle plus grande que m ? Si oui, m prend sa valeur, sinon m ne change pas. »
  - formule : $$\text{si } x > m \text{ alors } m \leftarrow x$$
  - underline sur f_rule
- « La note 7 est plus petite que m égal 12 : on garde 12. On passe à la note suivante. »
  - circle sur notes_r0__2
  - texte : 7 n'est pas plus grand que 12 : m reste 12.
- « Il reste à passer en revue les notes 15, 9 et 11, une à une, avec la même règle. »
  - texte : Continue avec 15, 9, 11, toujours comparées à m.

**Question** (calcul) : Après avoir parcouru toute la liste 12, 7, 15, 9, 11, quelle est la valeur finale de m ?
- Réponse attendue : 15 (± 0), calcul : `max(12, 7, 15, 9, 11)`
- Indice 1 : Regarde chaque note : est-ce qu'elle est plus grande que m au moment où tu la compares ?
- Solution :
  - « On pourrait penser que m garde la dernière note, 11. Mais m ne prend une note que si elle est plus grande : 11 ne remplace pas m, je barre cette idée. »
    - texte : m = 11, la dernière note ? Faux.
    - strike : t_err_2
  - « Le trajet complet donne m égal 12, puis 12, puis 15 : 15 remplace m, et 9 et 11 ne le remplacent plus. La valeur finale est donc 15. »
    - formule : $$m : 12 \to 15 \quad \text{donc} \quad m = 15$$
    - box sur f_fin

**Élève simulé (erreur)** : réponse « 12 » (fausse, erreur prévue : « 12 » (garder le premier élément sans jamais le remplacer)) → indice 1 vu : « Tu as trouvé « 12 » : garder le premier élément sans jamais le remplacer. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 12. C'est une erreur fréquente : on garde le premier élément et on oublie de le remplacer. »
  - « Essayons avec 3, 8, 5. Le maximum change deux fois : 3 devient 8, puis 8 reste, car 5 n'est pas plus grand. »

## Étape 5 : 3) Compter les comparaisons

- « C'est bien ça : j'écris le résultat. »
  - formule : $$m : 12 \to 15 \quad \text{donc} \quad m = 15$$
- « Tout à l'heure, tu as répondu 12. C'est une erreur fréquente : on garde le premier élément et on oublie de le remplacer. »
  - texte : Garder le premier élément, sans le remplacer.
- « Essayons avec 3, 8, 5. Le maximum change deux fois : 3 devient 8, puis 8 reste, car 5 n'est pas plus grand. »
  - formule : $$m : 3 \to 8 \quad (5 < 8)$$
- « Maintenant, on compte les comparaisons faites avec le signe supérieur. Chaque passage de la boucle compare une note à m. »
  - titre d'étape : 3. Compter les comparaisons
  - texte : Compteur de comparaisons : **0** au départ.
- « La première note sert à initialiser m : elle n'est comparée à rien. On ne compte donc pas la première note. »
  - circle sur notes_r0__0
  - texte : Première note : m = 12, aucune comparaison.
- « Ensuite, chaque note restante est comparée une fois à m, la note 7 par exemple, puis la note 15. »
  - dessin arrow a_cmp dans fil
  - texte : Une comparaison par note après la première.

**Question** (calcul) : Combien de comparaisons la fonction maximum fait-elle sur la liste 12, 7, 15, 9, 11 ?
- Réponse attendue : 4 (± 0), calcul : `5 - 1`
- Indice 1 : La première note ne compte pas. Combien de notes restent à comparer à m ?
- Solution :
  - « On pourrait penser à compter 5, une comparaison par note. Mais la première note sert seulement à initialiser m, je barre cette idée. »
    - texte : 5 comparaisons, une par note ? Faux.
    - strike : c_err_cpt
  - « Il reste 5 moins 1 notes comparées à m, donc il y a 4 comparaisons. »
    - formule : $$5 - 1 = 4 \text{ comparaisons}$$
    - box sur f_cmp

## Étape 6 : 4) Nombre de comparaisons pour n éléments

- « Du premier coup ! J'écris le résultat. »
  - formule : $$5 - 1 = 4 \text{ comparaisons}$$
- « Reprenons le compte avec une liste quelconque. On appelle n le nombre d'éléments de la liste. »
  - titre d'étape : 4. Nombre de comparaisons pour n éléments
  - texte : Liste de **n** éléments. Premier élément : initialise m.
  - texte dans fil : n notes
- « Le premier élément sert à initialiser m, sans comparaison. Chacun des autres est comparé une fois à m. »
  - texte : Premier élément : 0 comparaison. Chaque autre : 1 comparaison.
  - circle sur notes_r0__0
- « Sur la figure, on voit bien le même cas : la première note reste à part, et toutes les suivantes sont comparées une fois. »
  - circle sur notes_r0__2
  - circle sur notes_r0__4
- « Donc le total se compte à partir de la deuxième note seulement, et l'on reporte ce nombre pour n éléments. »
  - texte : Total : une comparaison par note, sauf la première.

**Question** (calcul) : Pour une liste de n éléments, combien de comparaisons la fonction maximum fait-elle ?
- Réponse attendue : `n - 1`
- Indice 1 : Reprends ce que tu as trouvé pour 5 notes : la première note ne compte pas.
- Solution :
  - « On pourrait penser à répondre n, une comparaison par élément. Mais la première note ne se compare à rien, je barre cette idée. »
    - texte : n comparaisons, une par élément ? Faux.
    - strike : c_err_n
  - « Il reste n moins 1 éléments comparés à m, donc n moins 1 comparaisons. Pour 5 notes, cela donne bien 4. »
    - formule : $$n - 1 \text{ comparaisons}$$
    - box sur f_cmp_n

## Étape 7 : À retenir

- « Pour finir, retenons la méthode. Elle sert chaque fois qu'on cherche un extremum dans une liste, sans fonction toute faite. »
  - titre d'étape : 5. À retenir
  - liste : Initialiser m avec le premier élément. ; Parcourir les autres éléments une seule fois. ; Remplacer m par x seulement si x est plus grand que m. ; Compter une comparaison par élément après le premier : n − 1 au total.
- « Chaque étape a sa raison. Un seul passage suffit, car on garde en mémoire le plus grand vu jusqu'ici, sans jamais revenir en arrière. »
  - underline sur l_retenir « une seule fois »
- « Et l'erreur à éviter est celle de tout à l'heure : garder le premier élément sans jamais le remplacer. Une note plus grande doit toujours prendre sa place. »
  - texte : Piège : oublier de remplacer m par une note plus grande.
  - mark sur t_piege « oublier de remplacer m »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[1].el.groups: List should have at least 2 items after validation, not 1
- s2 · suite · invalide : schema: steps[2]{s2}.beats[2].do[0].el{t_m15}.at: a text in a figure needs `at`: near an element of the figure

Retiré par le code :

- s1 : 'notes_legend0' left out
- s1 : 'notes_legend1' left out

- Appels : 11, réparations : 2, escalades : 0
- Durée prévue : 4.8 min (plan), ≈ 6.2 min à la voix
- Coût : 0.0210 $
- Rythme et étiquettes : lesson ≈ 5.7 min of voice (target 3 to 4 min for moyen) ; plan of 4.8 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 8 of 14 gestures aim at what the same beat just wrote
