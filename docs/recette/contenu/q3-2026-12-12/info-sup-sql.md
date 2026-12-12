# info-sup-sql : Requête SQL : moyenne par étudiant (promo 2026, au moins 3 notes)

- **Énoncé** : BUT info 1re année, bases de données. Tables : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note). Écrire une requête SQL qui donne, pour chaque étudiant de la promo 2026, son nom et sa moyenne, en ne gardant que ceux qui ont au moins 3 notes, du meilleur au moins bon.
- **Domaine / niveau demandé** : Informatique, supérieur (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Lire le schéma et repérer les jointures ; Joindre Etudiant et Inscription ; Filtrer la promo avec WHERE ; Grouper par étudiant avec GROUP BY ; Calculer la moyenne avec AVG ; Filtrer les groupes avec HAVING COUNT ; Trier avec ORDER BY DESC

## Plan

1. Ce que demande l'énoncé (explain, 40 s)
2. Relier les tables (question, 40 s)
3. Filtrer la promo 2026 (question, 35 s)
4. Moyenne et nombre de notes (question, 45 s)
5. Garder au moins 3 notes (question, 35 s)
6. Trier du meilleur au moins bon (question, 35 s)
7. À retenir (explain, 25 s)

## Étape 1 : Ce que demande l'énoncé

- « Ton but : pour chaque étudiant de la promo 2026, donner son nom et sa moyenne. On garde seulement ceux qui ont au moins trois notes. »
  - titre d'étape : 1. Ce que demande l'énoncé
  - texte : **Données** : trois tables, Etudiant, Cours, Inscription.
  - texte : **Cherché** : nom, moyenne, avec au moins 3 notes, trié.
  - box sur t_cherche
- « La moyenne d'un étudiant se calcule sur ses notes, qui sont dans la table Inscription. Il faut donc relier les deux tables. »
  - formule : $$\text{Etudiant}(id, nom, promo)$$
  - formule : $$\text{Inscription}(id\_etudiant, id\_cours, note)$$
  - underline sur f_schema
  - underline sur f_schema_2

## Étape 2 : Relier les tables

- « Regarde bien les colonnes des deux tables. »
  - titre d'étape : 2. Relier les tables
  - texte : **Lien** : une ligne de Inscription appartient à un étudiant.
  - circle sur f_schema_2
- « Dans Etudiant, chaque étudiant a un identifiant unique. Dans Inscription, une colonne reprend cet identifiant pour dire à qui appartient la note. »
  - mark sur t_lien « appartient à un étudiant »
  - texte : Identifiant unique d'Etudiant : **id**.
- « Pour écrire la condition, on donne un surnom court à chaque table : e pour Etudiant, i pour Inscription. Ensuite on cite une colonne avec son surnom, comme e.nom. »
  - underline sur t_rappel « id »

Mot nouveau : **clé primaire** : Colonne qui identifie de façon unique chaque ligne d'une table.

**Question** (qcm) : Quelle condition ON relie Etudiant (alias e) et Inscription (alias i) ?
  - 1. e.promo = i.note
  - 2. e.id = i.id_etudiant
  - 3. e.id = i.id_cours
- Réponse attendue : choix 2 : e.id = i.id_etudiant
- Indice 1 : Cherche la colonne d'Inscription qui contient l'identifiant de l'étudiant.
- Solution :
  - « On pourrait penser à comparer la promo et la note, mais ce ne sont pas des identifiants : elles ne désignent pas le même étudiant. »
    - texte : e.promo = i.note
    - strike : t_err
  - « La bonne condition compare l'identifiant d'Etudiant à la colonne id_etudiant d'Inscription. Ce sont elles qui se correspondent. »
    - texte : **ON e.id = i.id_etudiant**
    - box sur t_ok

## Étape 3 : Filtrer la promo 2026

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** id = i.id_etudiant
- « Il faut ne garder que les étudiants de la promo 2026, avant de calculer la moyenne. »
  - titre d'étape : 3. Filtrer la promo 2026
  - texte : FROM Etudiant e JOIN Inscription i ON e.id = i.id_etudiant
- « Une ligne d'Etudiant ne reste que si sa promo vaut 2026. Ce filtre agit sur les lignes, avant le regroupement par étudiant. »
  - texte : Filtre sur les lignes : **e.promo = 2026**.
  - underline sur t_regle « e.promo = 2026 »
- « Les notes conservées sont donc celles des étudiants de cette promo, les autres lignes sont écartées dès le départ. »
  - circle sur t_sql « JOIN »

**Question** (completer) : Quel mot-clé place la condition sur la promo, juste avant elle ?
- Réponse attendue : critères : WHERE
- Indice 1 : Ce mot-clé filtre les lignes, il se place avant GROUP BY.
- Solution :
  - « On pourrait penser à HAVING, mais il filtre des groupes après le regroupement, pas des lignes isolées. »
    - texte : HAVING e.promo = 2026
    - strike : t_err_2
  - « C'est WHERE : il filtre les lignes avant le GROUP BY, donc avant tout calcul de moyenne. »
    - texte : **WHERE** e.promo = 2026
    - box sur t_ok_2

## Étape 4 : Moyenne et nombre de notes

- « Maintenant, on veut une valeur par étudiant : sa moyenne. Il faut donc regrouper ses lignes de notes. »
  - titre d'étape : 4. Moyenne et nombre de notes
  - texte : GROUP BY e.id, e.nom
- « Chaque groupe contient toutes les notes d'un même étudiant. Il reste à choisir la fonction qui résume ces notes en une seule valeur. »
  - texte : SELECT e.nom, … AS moyenne
  - circle sur t_group « GROUP BY »
- « Une telle fonction s'appelle une fonction d'agrégat : elle prend plusieurs lignes et renvoie une seule valeur, par groupe. »
  - underline sur t_select « … »

Mot nouveau : **fonction d'agrégat** : Fonction qui résume plusieurs lignes en une seule valeur.

**Question** (qcm) : Quelle fonction remplace les points de suspension pour obtenir la moyenne des notes ?
  - 1. SUM
  - 2. AVG
  - 3. COUNT
- Réponse attendue : choix 2 : AVG
- Indice 1 : Pense à la moyenne : c'est une somme divisée par le nombre de notes.
- Solution :
  - « On pourrait penser à SUM, mais elle donne seulement la somme des notes, sans la diviser par leur nombre. »
    - texte : SUM(i.note) AS moyenne
    - strike : t_err_4
  - « C'est AVG : elle calcule la moyenne du groupe, somme divisée par le nombre de notes. On écrit AVG(i.note). »
    - texte : **AVG**(i.note) AS moyenne
    - box sur t_ok_4

## Étape 5 : Garder au moins 3 notes

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** AVG
- « Il reste à garder seulement les étudiants qui ont au moins trois notes. Ce nombre se compte sur chaque groupe, pas sur une ligne. »
  - titre d'étape : 5. Garder au moins 3 notes
  - texte : COUNT(i.note) : nombre de notes du groupe
  - underline sur t_count « COUNT(i.note) »
- « Une condition sur une fonction d'agrégat ne peut pas aller dans le filtre des lignes. Elle se place après le regroupement. »
  - texte : GROUP BY e.id, e.nom
  - texte : … COUNT(i.note) >= 3
  - circle sur t_filtre_5 « COUNT(i.note) >= 3 »

Mot nouveau : **HAVING** : Mot-clé SQL qui filtre les groupes déjà formés par GROUP BY.

**Question** (completer) : Quel mot-clé remplace les points de suspension, juste après GROUP BY, pour filtrer les groupes ?
- Réponse attendue : critères : HAVING
- Indice 1 : C'est le mot-clé qui filtre les groupes après le regroupement, et non les lignes.
- Solution :
  - « On pourrait penser à WHERE, mais il ne peut pas compter les notes d'un groupe : il agit sur les lignes avant le regroupement. »
    - texte : WHERE COUNT(i.note) >= 3
    - strike : t_err_5
  - « C'est HAVING : il filtre les groupes après le GROUP BY, donc il voit le nombre de notes de chaque étudiant. »
    - texte : **HAVING** COUNT(i.note) >= 3
    - box sur t_ok_5

## Étape 6 : Trier du meilleur au moins bon

- « Dernière étape : on veut la liste du meilleur au moins bon. Il faut donc trier les lignes obtenues par la moyenne. »
  - titre d'étape : 6. Trier du meilleur au moins bon
  - texte : ORDER BY moyenne ?
- « Le meilleur étudiant est celui qui a la plus grande moyenne. Le tri doit donc partir de la plus grande valeur vers la plus petite. »
  - texte : Plus grande moyenne en premier.
  - underline sur t_rule « Plus grande moyenne en premier. »
- « Le mot-clé qui range les lignes s'écrit après ORDER BY, juste à côté du nom de la colonne à trier. »
  - circle sur t_order « ORDER BY »

Mot nouveau : **ORDER BY** : Mot-clé SQL qui trie les lignes du résultat selon une ou plusieurs colonnes.

**Question** (predire) : Quel mot doit suivre moyenne pour que les plus grandes moyennes viennent en premier ?
  - 1. ASC
  - 2. DESC
- Réponse attendue : choix 2 : DESC
- Indice 1 : ASC signifie croissant ; il faut l'inverse pour partir de la plus grande valeur.
- Solution :
  - « On pourrait penser à ASC, qui est l'ordre par défaut, mais il range du plus petit au plus grand : le moins bon serait en tête. »
    - texte : ORDER BY moyenne ASC
    - strike : t_err_6
  - « C'est DESC, pour décroissant : la plus grande moyenne passe en premier, puis les suivantes. »
    - texte : **ORDER BY moyenne DESC**
    - box sur t_ok_6

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** DESC
- « Voilà la méthode à retenir pour ce genre de requête. Elle sert dès qu'on veut une moyenne par groupe, avec une condition sur le groupe. »
  - titre d'étape : 7. À retenir
  - liste : Joindre les tables avec JOIN … ON clé = clé_étrangère. ; Filtrer les lignes avec WHERE, avant le regroupement. ; Regrouper avec GROUP BY, puis calculer AVG par groupe. ; Filtrer les groupes avec HAVING COUNT(…) >= 3. ; Trier avec ORDER BY moyenne DESC.
- « Relis la requête complète dans l'ordre des clauses : chaque mot-clé a une place fixe, et chacune prépare la suivante. »
  - texte : SELECT e.nom, AVG(i.note) AS moyenne FROM Etudiant e JOIN Inscription i ON e.id = i.id_etudiant WHERE e.promo = 2026 GROUP BY e.id, e.nom HAVING COUNT(i.note) >= 3 ORDER BY moyenne DESC
  - box sur t_complete

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : column beats[1]: 'f_schema' is 577 px too wide for the text column (624 px)
- s2 · suite · invalide : given beats[0]: answer_given: the answer of the « À toi » question (« e.id = i.id_etudiant ») is already said before it: « Il faut une condition qui dise quelle ligne d'Inscription va avec quel étudiant. ». Make the student search first: this beat prepares the question without its answer; the answer | given beats[2]: answer_given: the answer of the « À toi » question (« e.id = i.id_etudiant ») is…

Retiré par le code :

- s2 : sentence cut (given): "Il faut maintenant une condition qui dise quelle ligne d'Inscription va avec quel étudiant."

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 4.7 min à la voix
- Coût : 0.0176 $
- Rythme et étiquettes : lesson ≈ 4.3 min of voice (target 3 to 4 min for moyen) ; plan of 4.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most) ; geste: 13 of 20 gestures aim at what the same beat just wrote
