# info-sup-sql : Moyenne par étudiant en SQL : filtrer et trier un groupe

- **Énoncé** : BUT info 1re année, bases de données. Tables : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note). Écrire une requête SQL qui donne, pour chaque étudiant de la promo 2026, son nom et sa moyenne, en ne gardant que ceux qui ont au moins 3 notes, du meilleur au moins bon.
- **Domaine / niveau demandé** : Informatique, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Lire le schéma : trois tables et leurs clés ; Joindre Etudiant et Inscription ; Calculer une moyenne par étudiant avec GROUP BY ; Filtrer les groupes avec HAVING, pas WHERE ; Trier le résultat avec ORDER BY

## Plan

1. Le problème et les tables (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Relier étudiants et notes (question, 45 s)
4. Pourquoi GROUP BY ? (question, 35 s)
5. Filtrer les groupes : HAVING (question, 40 s)
6. Trier du meilleur au moins bon (question, 30 s)
7. Écrire la requête complète (question, 45 s)
8. À retenir (explain, 25 s)

## Étape 1 : Le problème et les tables

- « Voici trois tables : les étudiants, les cours, et une table Inscription qui dit quel étudiant a quelle note dans quel cours. On veut une moyenne par étudiant. »
  - titre d'étape : 1. Le problème et les tables
  - texte : **Cherché :** pour chaque étudiant de la promo 2026, son nom et sa moyenne (3 notes minimum).
  - figure fig_tables (618×340) : vide, remplie ensuite
  - dessin rect box_etu dans fig_tables
  - texte dans fig_tables : Etudiant(id, nom, promo)
  - dessin rect box_ins dans fig_tables
  - texte dans fig_tables : Inscription(id_etudiant, id_cours, note)
- « La clé qui relie les deux tables est l'identifiant de l'étudiant : il apparaît dans Etudiant, et il apparaît aussi dans Inscription. »
  - dessin arrow ar_cle dans fig_tables
  - texte dans fig_tables : id_etudiant = id

## Étape 2 : À ton avis, on fait quoi ?

- « Ana suit trois cours, donc elle a trois lignes dans Inscription, une note par ligne. Je mets ses notes à côté de la table. »
- « Une moyenne se calcule sur un ensemble de notes. Les notes d'une même personne doivent donc former un seul groupe. »
  - texte : Une moyenne = un groupe de notes.
- « On veut une moyenne pour chaque étudiant, pas une seule moyenne de toutes les notes mélangées. »
  - texte : Pas une moyenne de tout le tableau.
- « Ana a plusieurs lignes dans Inscription, une par cours suivi : c'est là que se joue le choix. »

**Question** (methode) : Pour obtenir une moyenne par étudiant, quelle démarche choisis-tu ?
  - 1. Moyenne globale unique
  - 2. Grouper par étudiant
  - 3. Filtrer par cours d'abord
- Réponse attendue : choix 2 : Grouper par étudiant
- Indice 1 : Pense à ce qu'un étudiant représente dans la table Inscription.
- Solution :
  - « On pourrait penser à une seule moyenne de toutes les notes du tableau. »
    - texte : On pourrait penser à une moyenne globale unique.
    - strike : t_err
  - « Une seule valeur ne dit rien de chaque étudiant : il faut un groupe de lignes par étudiant. »
    - texte : **Méthode :** regrouper les lignes par étudiant, puis calculer une moyenne par groupe.

## Étape 3 : Relier étudiants et notes

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Grouper par étudiant
- « Pour relier un étudiant à ses notes, on part de son identifiant dans Etudiant, puis on le cherche dans Inscription. »
  - texte dans fig_tables : Ana : 3 lignes dans Inscription
- « En SQL, on écrit la jointure ainsi : les deux tables, puis une condition qui compare les deux identifiants. »
  - texte : FROM Etudiant e JOIN Inscription i ON e.id = i.…
  - underline sur t_sql « JOIN »
- « Le point de départ de la condition est la colonne de Inscription qui pointe vers un étudiant. »
  - mark sur t_sql « i.… »

Mot nouveau : **JOIN** : Relie deux tables sur une colonne qu'elles ont en commun.

**Question** (completer) : Quel mot manque à la place des points de suspension ?
- Réponse attendue : critères : id_etudiant
- Indice 1 : C'est la colonne de Inscription qui porte l'identifiant de l'étudiant.
- Solution :
  - « On pourrait penser à écrire le nom de l'étudiant, mais la table Inscription n'a pas de colonne nom. »
    - texte : On pourrait penser à i.nom : faux, Inscription n'a pas de nom.
    - strike : t_err_2
  - « La condition compare l'identifiant de chaque étudiant à la colonne id_etudiant de Inscription. »
    - texte : ON e.id = i.id_etudiant
    - box sur t_ok

## Étape 4 : Pourquoi GROUP BY ?

- « Ana a trois notes, Rami en a deux, et la table Inscription les contient toutes ensemble. Une fonction d'agrégat comme AVG reçoit toutes ces lignes d'un coup. »
  - texte dans fig_tables : Toutes les lignes d'Inscription
- « Sans GROUP BY, AVG ne sépare rien : il prend toutes les lignes reçues et n'en fait qu'une moyenne. »
  - texte : SELECT AVG(note) FROM Inscription
  - underline sur t_avg « AVG(note) »
  - mark sur t_avg « AVG(note) »

**Question** (predire) : Sans GROUP BY, combien de lignes renvoie cette requête ?
  - 1. Une seule ligne
  - 2. Une ligne par étudiant
  - 3. Une ligne par note
- Réponse attendue : choix 1 : Une seule ligne
- Indice 1 : Regarde ce que fait AVG : il reçoit toutes les lignes et renvoie une seule valeur.
- Solution :
  - « On pourrait penser à une ligne par étudiant, car l'énoncé parle de moyenne par étudiant. »
    - texte : On pourrait penser à une ligne par étudiant.
    - strike : t_err_3
  - « Non : la requête ne dit pas à AVG de former des groupes. Sans GROUP BY, il n'y a qu'un seul groupe, donc une seule ligne. »
    - texte : Sans GROUP BY : une seule ligne.
    - box sur t_ok_3

## Étape 5 : Filtrer les groupes : HAVING

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Une seule ligne
- « On compte les notes par étudiant, après le regroupement. »
- « Un filtre sur une ligne s'applique avant le regroupement. Un filtre sur le résultat d'un groupe, lui, doit venir après GROUP BY. »
  - texte : SELECT e.nom, AVG(i.note) FROM Etudiant e JOIN Inscription i ON e.id = i.id_etudiant GROUP BY e.nom

Mot nouveau : **HAVING** : Filtre les groupes après le calcul, selon une condition sur leur total ou leur moyenne.

**Question** (qcm) : Pour ne garder que les étudiants avec au moins 3 notes, quelle clause ajoutes-tu après GROUP BY ?
  - 1. WHERE COUNT(*) >= 3
  - 2. HAVING COUNT(*) >= 3
  - 3. ORDER BY COUNT(*) >= 3
- Réponse attendue : choix 2 : HAVING COUNT(*) >= 3
- Indice 1 : Le compte porte sur un groupe, donc le filtre doit venir après le regroupement.
- Solution :
  - « On pourrait penser à WHERE, puisque c'est le mot qui filtre. Mais WHERE s'applique aux lignes avant le regroupement, et COUNT n'existe pas encore à ce stade. »
    - texte : On pourrait penser à WHERE COUNT(*) >= 3 : faux, COUNT n'existe pas encore.
    - strike : t_where_err
  - « C'est HAVING qui filtre les groupes après le calcul : il garde les étudiants dont le compte vaut au moins 3. »
    - texte : HAVING COUNT(*) >= 3
    - box sur t_ok_4

## Étape 6 : Trier du meilleur au moins bon

- « C'est bien ça : j'écris la réponse. »
  - texte : HAVING COUNT(*) >= 3
- « Il reste à ordonner le résultat. »
  - texte : ... GROUP BY e.nom HAVING COUNT(*) >= 3 ORDER BY AVG(i.note) …
  - underline sur t_sql5 « ORDER BY »
- « Le mot qui suit la colonne indique le sens du tri : c'est lui qui décide si la plus grande moyenne vient en premier. »
  - mark sur t_sql5 « AVG(i.note) »

**Question** (completer) : Quel mot manque après AVG(i.note) pour aller du meilleur au moins bon ?
- Réponse attendue : critères : DESC
- Indice 1 : Le tri croissant part de la plus petite valeur ; ici il faut partir de la plus grande.
- Solution :
  - « On pourrait penser à ASC, qui semble naturel pour trier une liste. Mais ASC range du plus petit au plus grand. »
    - texte : On pourrait penser à ORDER BY AVG(i.note) ASC : faux, c'est du moins bon au meilleur.
    - strike : t_err_5
  - « Il faut le sens décroissant, avec DESC : la plus grande moyenne arrive en tête. »
    - texte : ORDER BY AVG(i.note) DESC
    - box sur t_ok_5

## Étape 7 : Écrire la requête complète

- « Tu as déjà vu chacun de ces morceaux au tableau. Il reste à les assembler, et la place de chaque clause dans la requête compte. »
  - underline sur t_sql5 « ORDER BY »
- « Il reste à les assembler. SQL ne lit pas la requête dans l'ordre où on l'écrit : la place de chaque clause compte. »

**Question** (predire) : Dans quel ordre doivent se suivre ces trois morceaux, après la jointure ?
  - 1. Groupe, filtre, tri
  - 2. Filtre, groupe, tri
  - 3. Groupe, tri, filtre
- Réponse attendue : choix 1 : Groupe, filtre, tri
- Indice 1 : Un filtre sur les groupes ne peut venir qu'après la création des groupes.
- Solution :
  - « On pourrait penser à un filtre d'abord, puisque HAVING vient juste après. Mais HAVING filtre des groupes qui n'existent pas encore. »
    - texte : On pourrait penser à : filtre, groupe, tri. Faux, les groupes n'existent pas encore.
    - strike : t_err_6
  - « Il faut d'abord grouper, puis filtrer les groupes, puis trier le résultat. »
    - texte : GROUP BY, puis HAVING, puis ORDER BY
    - box sur t_ok_6

## Étape 8 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Groupe, filtre, tri
- « Voici la méthode à retenir. Elle sert pour toute requête qui calcule une moyenne par groupe, pas seulement pour celle-ci. »
  - titre d'étape : 2. À retenir
  - texte : **Méthode :** quatre étapes dans cet ordre.
- « D'abord, je joins les deux tables sur l'identifiant. Ensuite, je regroupe les lignes par étudiant, puis je filtre les groupes, et je trie le résultat. »
  - liste : JOIN : relier Etudiant et Inscription sur l'identifiant. ; GROUP BY : regrouper les lignes par étudiant. ; HAVING : filtrer les groupes, par exemple COUNT(*) >= 3. ; ORDER BY ... DESC : trier du meilleur au moins bon.
  - box sur l_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[0].el.from: unknown anchor 'box_etu'
- s3 · suite · invalide : schema: steps[3]{s3}.beats[0].do[0].el{t_all}.at: a text in a figure needs `at`: near an element of the figure
- s6 · suite · invalide : given beats[0]: answer_given: the answer of the « À toi » question (« Groupe, filtre, tri ») is already said before it: « la jointure, le regroupement, le filtre sur les groupes et le tri. ». Make the student search first: this beat prepares the question without its answer; the answer comes in the s

Retiré par le code :

- s2_m : 'box_ana' left out
- s2_m : 'tx_ana' left out
- s3 : sentence cut (given): "Une fonction d'agrégat réduit un ensemble de lignes à une seule valeur, sauf si on lui demande de grouper."
- s4 : 't_grp' left out
- s4 : sentence cut: 'Ana a trois notes, Rami en a deux.'
- s5 : 't_order' left out
- s5 : sentence cut: 'ORDER BY trie les lignes selon une colonne, ici la moyenne calculée.'

- Appels : 11, réparations : 3, escalades : 0
- Durée prévue : 5.1 min (plan), ≈ 5.0 min à la voix
- Coût : 0.0217 $
- Rythme et étiquettes : lesson ≈ 4.5 min of voice (target 3 to 4 min for moyen) ; plan of 5.1 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3', 's6']
- Usage du tableau (signalé) : geste: 10 of 13 gestures aim at what the same beat just wrote ; objet: step `s2_m` takes `fig_tables` up by no new drawing (`in`)
