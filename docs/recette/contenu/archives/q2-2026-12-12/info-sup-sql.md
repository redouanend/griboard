# info-sup-sql : Moyennes par étudiant en SQL : filtrer, grouper, trier

- **Énoncé** : BUT info 1re année, bases de données. Tables : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note). Écrire une requête SQL qui donne, pour chaque étudiant de la promo 2026, son nom et sa moyenne, en ne gardant que ceux qui ont au moins 3 notes, du meilleur au moins bon.
- **Domaine / niveau demandé** : Informatique, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Lire un énoncé de requête et repérer les tables et les liaisons ; Filtrer avec WHERE puis regrouper avec GROUP BY ; Calculer une moyenne et compter avec des fonctions d'agrégation ; Filtrer des groupes avec HAVING ; Trier avec ORDER BY et assembler la requête complète

## Plan

1. Le problème (explain, 40 s)
2. Qui on garde, qui on regroupe (question, 40 s)
3. Le filtre sur la promo et les notes (question, 45 s)
4. Calculer la moyenne et compter (question, 45 s)
5. Filtrer les groupes, trier le résultat (question, 45 s)
6. Assembler la requête (question, 50 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème

- « Ici on doit interroger une base de données avec SQL. On a trois tables : les étudiants, les cours, et les inscriptions qui relient les deux. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note).
- « Il faut, pour chaque étudiant de la promo 2026, son nom et sa moyenne. On ne garde que ceux qui ont au moins trois notes, et on les classe du meilleur au moins bon. »
  - texte : **Cherché** : pour chaque étudiant de la promo 2026, nom et moyenne des notes, avec au moins 3 notes, trié par moyenne décroissante.
  - box sur t_cherche
- « Le cœur du sujet, c'est la notion de regroupement : on calcule une moyenne par étudiant, pas une moyenne générale. »
  - texte : **Idée clé :** une moyenne par étudiant veut dire regrouper les lignes de Inscription par étudiant.
  - mark sur t_idee « regrouper les lignes de Inscription par étudiant »

## Étape 2 : Qui on garde, qui on regroupe

- « Reprenons nos trois tables. Une ligne de la table Inscription, c'est une seule note, et un étudiant en a plusieurs. »
  - titre d'étape : 2. Qui on garde, qui on regroupe
  - texte : Une ligne de Inscription = une note d'un étudiant.
  - underline sur s2_rappel « une note »
- « Le filtre sur la promo garde ou jette chaque ligne, une à une. Mais on veut une moyenne par étudiant, donc un résultat par étudiant. »
  - texte : **Idée clé :** une ligne du résultat = un étudiant.
  - mark sur s2_regle « une ligne du résultat = un étudiant »
- « Il faut donc rassembler toutes les notes d'un même étudiant avant de calculer sa moyenne, comme on rangerait des copies par nom. »
  - texte : Rassembler les notes de chaque étudiant, puis calculer.
- « À toi de jouer. »

**Question** (qcm) : Quelle clause SQL rassemble les lignes d'un même étudiant pour n'avoir qu'une ligne par étudiant ?
  - 1. WHERE
  - 2. GROUP BY
  - 3. ORDER BY
- Réponse attendue : choix 2 : GROUP BY
- Indice 1 : Cherche la clause qui crée des paquets de lignes, un paquet par étudiant.
- Solution :
  - « Non, WHERE garde ou jette chaque ligne sans rien rassembler. Pour une ligne par étudiant, on écrit GROUP BY id_etudiant, car il range les notes par étudiant. »
    - texte : On pourrait penser à WHERE, parce que c'est lui qui filtre. Mais il ne regroupe pas.
    - circle sur s2_faux
  - « Donc la bonne clause est GROUP BY, suivie de l'identifiant de l'étudiant. »
    - texte : Clause retenue : GROUP BY id_etudiant
    - box sur s2_bon

## Étape 3 : Le filtre sur la promo et les notes

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** GROUP BY
- « On commence par le filtre sur la promo. WHERE agit ligne par ligne, avant tout regroupement : il garde ou jette chaque étudiant. »
  - titre d'étape : 3. Le filtre sur la promo et les notes
  - texte : WHERE e.promo = …
  - circle sur s3_where « … »
- « Pour lier les tables, on joint Etudiant et Inscription par l'identifiant de l'étudiant, avec ON e.id = i.id_etudiant. »
  - texte : FROM Etudiant e JOIN Inscription i ON e.id = i.id_etudiant
  - underline sur s3_join « ON e.id = i.id_etudiant »
- « Une fois la jointure faite, chaque ligne porte la promo de son étudiant. Le filtre peut donc tester cette colonne. »
  - mark sur s3_where « e.promo »
- « À toi de jouer. »

**Question** (calcul) : Quelle valeur faut-il écrire à la place du … pour garder seulement la promo demandée ?
- Réponse attendue : 2026 (± 0)
- Indice 1 : Relis l'énoncé : quelle promo doit-on garder ?
- Solution :
  - « On pourrait penser à 2025, parce que c'est l'année d'avant. Mais l'énoncé demande la promo 2026. »
    - texte : Erreur tentante : 2025, l'année précédente.
    - circle sur s3_faux
  - « Donc on écrit WHERE e.promo = 2026, et seules les lignes de cette promo sont gardées. »
    - texte : WHERE e.promo = 2026
    - box sur s3_bon

## Étape 4 : Calculer la moyenne et compter

- « C'est bien ça : j'écris le résultat. »
  - texte : WHERE e.promo = 2026
- « Pour chaque étudiant, on veut une moyenne. Ce calcul porte sur la colonne des notes, une fois les lignes regroupées par étudiant. »
  - titre d'étape : 4. Calculer la moyenne et compter
  - texte : SELECT e.nom, … (i.note) AS moyenne
  - circle sur s4_select « … »
- « Chaque groupe garde son nom, et reçoit une seule valeur calculée à partir de ses notes. »
  - texte : **Idée clé :** un groupe = un nom + une valeur calculée.
  - mark sur s4_regle « une valeur calculée »
- « Il faut aussi savoir combien de notes chaque groupe contient, car on ne garde que ceux qui en ont au moins trois. »
  - texte : Compter les notes de chaque groupe.
  - underline sur s4_compte « Compter les notes »
- « À toi de jouer. »

Mot nouveau : **fonction d'agrégation** : Fonction qui calcule une valeur à partir d'un groupe de lignes.

**Question** (completer) : Quel mot faut-il écrire à la place du … pour obtenir la moyenne des notes de chaque étudiant ?
- Réponse attendue : critères : AVG
- Indice 1 : Cherche le nom de la fonction SQL qui donne une moyenne.
- Solution :
  - « On pourrait penser à SUM, parce que ça additionne les notes. Mais SUM donne une somme, pas une moyenne. »
    - texte : Erreur tentante : SUM, qui donne une somme.
    - circle sur s4_faux
  - « Donc on écrit AVG(i.note) : c'est la moyenne des notes de chaque groupe. »
    - texte : SELECT e.nom, AVG(i.note) AS moyenne
    - box sur s4_bon

## Étape 5 : Filtrer les groupes, trier le résultat

- « Le filtre sur la promo porte sur chaque ligne. Mais le critère « au moins trois notes » porte sur tout un groupe, après le regroupement. »
  - titre d'étape : 5. Filtrer les groupes, trier le résultat
  - texte : … COUNT(i.note) >= 3
  - circle sur s5_cond « … »
- « On compte donc les notes de chaque groupe, et on garde seulement les groupes où ce compte atteint trois. »
  - texte : **Idée clé :** le filtre porte sur le groupe, pas sur la ligne.
  - mark sur s5_regle « sur le groupe, pas sur la ligne »
- « Il reste à trier le résultat du meilleur au moins bon, une fois les groupes filtrés. »
  - texte : Trier la moyenne, du plus grand au plus petit.
  - underline sur s5_tri « du plus grand au plus petit »
- « À toi de jouer. »

**Question** (qcm) : Quelle clause ne garde que les étudiants qui ont au moins 3 notes ?
  - 1. WHERE
  - 2. HAVING
  - 3. ORDER BY
- Réponse attendue : choix 2 : HAVING
- Indice 1 : WHERE agit ligne par ligne. Cherche la clause qui agit après le regroupement.
- Solution :
  - « On pourrait penser à WHERE, parce que c'est lui qui filtre. Mais il ne voit pas le compte d'un groupe, il agit avant le regroupement. »
    - texte : Erreur tentante : WHERE, qui agit ligne par ligne.
    - circle sur s5_faux
  - « Donc on écrit HAVING COUNT(i.note) >= 3, puis ORDER BY moyenne DESC pour trier. »
    - texte : HAVING COUNT(i.note) >= 3 ORDER BY moyenne DESC
    - box sur s5_bon

## Étape 6 : Assembler la requête

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** HAVING
- « Assemblons maintenant la requête. Les clauses s'écrivent dans un ordre précis, qui suit le chemin des données : d'abord les lignes, puis les groupes, puis le tri. »
  - titre d'étape : 6. Assembler la requête
  - figure s6_fig (560×640) : vide, remplie ensuite
  - dessin group s6flow_b1_b dans s6_fig
  - texte dans s6_fig : FROM … JOIN
  - dessin group s6flow_b2_b dans s6_fig
  - texte dans s6_fig : WHERE promo = 2026
  - dessin group s6flow_b3_b dans s6_fig
  - texte dans s6_fig : GROUP BY id
  - dessin group s6flow_b4_b dans s6_fig
  - texte dans s6_fig : HAVING COUNT >= 3
  - dessin group s6flow_b5_b dans s6_fig
  - texte dans s6_fig : ORDER BY … DESC
  - dessin arrow s6flow_a0 dans s6_fig
  - dessin arrow s6flow_a1 dans s6_fig
  - dessin arrow s6flow_a2 dans s6_fig
  - dessin arrow s6flow_a3 dans s6_fig
- « Chaque flèche est une étape : on joint les tables, on filtre les lignes, on regroupe, on filtre les groupes, puis on trie. »
  - circle sur s6flow.b3
- « Dans le tri, il manque encore la colonne sur laquelle on classe. C'est celle qu'on a nommée dans le SELECT. »
  - texte : ORDER BY … DESC
  - circle sur s6_fin « … »
- « À toi de jouer. »

**Question** (completer) : Quel mot remplace le … pour trier les étudiants par leur moyenne ?
- Réponse attendue : critères : moyenne
- Indice 1 : Regarde le nom donné avec AS dans le SELECT.
- Solution :
  - « On pourrait penser à nom, parce que c'est ce qu'on affiche. Mais on trie sur la moyenne, pas sur le nom. »
    - texte : Erreur tentante : nom, la colonne affichée.
    - circle sur s6_faux
  - « Donc la requête complète se termine par ORDER BY moyenne DESC, du meilleur au moins bon. »
    - texte : SELECT e.nom, AVG(i.note) AS moyenne FROM Etudiant e JOIN Inscription i ON e.id = i.id_etudiant WHERE e.promo = 2026 GROUP BY e.id, e.nom HAVING COUNT(i.note) >= 3 ORDER BY moyenne DESC
    - box sur s6_bon

## Étape 7 : À retenir

- « Retenons l'essentiel. Le filtre des lignes vient avant le regroupement, et le filtre des groupes vient après. »
  - titre d'étape : 7. À retenir
  - texte : **Ordre des clauses :** FROM, WHERE, GROUP BY, HAVING, ORDER BY.
  - mark sur s7_ordre « FROM, WHERE, GROUP BY, HAVING, ORDER BY »
- « WHERE agit sur chaque ligne. GROUP BY rassemble les lignes. HAVING agit sur les groupes, car il voit leur compte et leur moyenne. »
  - figure s7_fig (420×330) : vide, remplie ensuite
  - texte dans s7_fig : 1. FROM … JOIN
  - dessin arrow s7_a1 dans s7_fig
  - texte dans s7_fig : 2. WHERE : sur chaque ligne
  - dessin arrow s7_a2 dans s7_fig
  - texte dans s7_fig : 3. GROUP BY : on rassemble
  - dessin arrow s7_a3 dans s7_fig
  - dessin arrow s7_a4 dans s7_fig
  - texte dans s7_fig : 5. ORDER BY : on trie
- « Donc, pour une moyenne par étudiant, on regroupe par étudiant, on filtre les groupes, puis on trie le résultat. »
  - texte : Une moyenne par groupe : GROUP BY, puis HAVING pour filtrer, puis ORDER BY pour trier.
  - underline sur s7_rappel « GROUP BY »

## Contrôles et coût

Refus et réparations :

- s6 · suite · invalide : out_of_figure beats[1]: 'ordre_b3_b' goes 6 px outside figure 'f_ordre' (local frame 0..560 x 0..440); `ordre` box (x=37, y=36, w=241, h=766) | out_of_figure beats[1]: 'ordre_b4_b' goes 174 px outside figure 'f_ordre' (local frame 0..560 x 0..440); `ordre` box (x=37, y=36, w=241, h=766) | out_of_figure beats[1]: 'ordre_b4' goes 161 px outside figure 'f_ordre' (local frame 0..560 x 0..440); `ordre…
- s6 · s6:reprise_1_partielle · invalide : length: too_few_figures: the lesson has 0 figure(s) and needs at least 2: step `s6` draws one where it helps (a schema, a graph, an engine, a map); simple shapes drawn freely count (a small tree, points), never a `lib:` symbol that is not the object itself
- s6 · s6:reprise_2 · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 1141
- s6 · s6:reprise_3 · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 1141
- s6 · s6:escalade · invalide : schema: steps[5].beats[0].do[2].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$' | schema: steps[5].beats[0].do[2].el.gap: Input should be greater than or equal to 30
- s7 · suite · invalide : schema: steps[6]{s7}.beats[1].do[1].el{s7_c1}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[6]{s7}.beats[1].do[3].el{s7_c2}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[6]{s7}.beats[1].do[5].el{s7_c3}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[6]{s7}.beats[1].do[7].el{s7_c4}.at: a text in …
- s7 · s7:reprise_1_partielle · invalide : overlap beats[1]: 's7_c1' and 's7_a1' overlap | overlap beats[1]: 's7_c2' and 's7_a2' overlap | overlap beats[1]: 's7_c3' and 's7_a3' overlap | overlap beats[1]: 's7_c4' and 's7_a4' overlap | overlap beats[1]: 's7_a4' and 's7_c5' overlap

Retiré par le code :

- s7 : 's7_c4' left out

- Appels : 14, réparations : 6, escalades : 1
- Durée prévue : 4.9 min (plan), ≈ 5.4 min à la voix
- Coût : 0.2770 $
- Rythme et étiquettes : lesson ≈ 4.9 min of voice (target 3 to 4 min for moyen) ; plan of 4.9 min (target 3 to 4 min)
