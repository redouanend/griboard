# info-sup-sql : Moyenne par étudiant en SQL : promo 2026, au moins 3 notes

- **Énoncé** : BUT info 1re année, bases de données. Tables : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note). Écrire une requête SQL qui donne, pour chaque étudiant de la promo 2026, son nom et sa moyenne, en ne gardant que ceux qui ont au moins 3 notes, du meilleur au moins bon.
- **Domaine / niveau demandé** : Informatique, supérieur (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Lire les trois tables et leurs clés ; Joindre Etudiant et Inscription ; Filtrer la promo avec WHERE ; Calculer une moyenne avec GROUP BY et AVG ; Garder les groupes de 3 notes ou plus avec HAVING ; Trier du meilleur au moins bon avec ORDER BY

## Plan

1. Ce que l'on cherche (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Relier les étudiants à leurs notes (question, 45 s)
4. 2) Garder la promo 2026 (question, 35 s)
5. 3) Calculer la moyenne par étudiant (question, 45 s)
6. 4) Ne garder que 3 notes ou plus (question, 40 s)
7. 5) Trier du meilleur au moins bon (question, 35 s)
8. À retenir (explain, 25 s)

## Étape 1 : Ce que l'on cherche

- « On cherche donc : le nom, la moyenne des notes, seulement pour la promo 2026, avec au moins trois notes, du plus haut au plus bas. »
  - texte : **Cherché** : nom, moyenne, promo 2026, au moins 3 notes, tri décroissant.
  - box sur t_but
- « Trois tables : les étudiants, les cours, et les inscriptions qui relient un étudiant à une note dans un cours. On veut une requête qui donne la moyenne par étudiant. »
  - titre d'étape : Ce que l'on cherche
  - figure tables (1552×300) : vide, remplie ensuite
  - dessin group etu_r0 dans tables
  - texte dans tables : id
  - texte dans tables : nom
  - texte dans tables : promo
  - dessin group etu_r1 dans tables
  - texte dans tables : 1
  - texte dans tables : 1
  - texte dans tables : Ana
  - texte dans tables : 2026
  - dessin group etu_r2 dans tables
  - texte dans tables : 2
  - texte dans tables : 2
  - texte dans tables : Luc
  - texte dans tables : 2025
  - dessin group ins_r0 dans tables
  - texte dans tables : id_etudiant
  - texte dans tables : id_cours
  - texte dans tables : note
  - dessin group ins_r1 dans tables
  - texte dans tables : 1
  - texte dans tables : 1
  - texte dans tables : 10
  - texte dans tables : 14
  - dessin group ins_r2 dans tables
  - texte dans tables : 2
  - texte dans tables : 1
  - texte dans tables : 11
  - texte dans tables : 9
  - box sur t_but

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Première question de méthode. Tes données sont dans deux tables, et il faut rattacher chaque note à son étudiant. »
  - texte dans tables : lien : Inscription.id_etudiant = Etudiant.id
- « Chaque note est dans Inscription, avec le numéro de l'étudiant. Le nom, lui, est dans Etudiant, sous le même numéro. »
  - underline sur ins_r0c1
  - underline sur etu_r0c1
- « Relier deux tables sur une colonne commune s'appelle une jointure. »
  - circle sur lien
- « Donc, pour une même personne, plusieurs notes doivent être regroupées avant de calculer une moyenne. »

**Question** (methode) : Pour obtenir la moyenne de chaque étudiant, quelle démarche choisis-tu ?
  - 1. Additionner toutes les notes de la table Inscription, sans lien
  - 2. Relier les deux tables par id = id_etudiant, puis regrouper par étudiant
  - 3. Lire la table Etudiant seule et calculer la moyenne de ses lignes
- Réponse attendue : choix 2 : Relier les deux tables par id = id_etudiant, puis regrouper par étudiant
- Indice 1 : Regarde dans quelle table se trouve la note, et dans quelle table se trouve le nom.
- Solution :
  - « On pourrait penser à additionner toutes les notes sans lien. Ça donnerait un seul total, sans savoir à qui il appartient. »
    - texte : On pourrait penser à additionner toutes les notes sans lien.
    - strike : err_sans_lien
  - « La bonne démarche : relier les tables par l'identifiant, puis regrouper les notes de chaque étudiant. »
    - texte : Bonne démarche : jointure par id = id_etudiant, puis regroupement par étudiant.
    - box sur bonne

## Étape 3 : 1) Relier les étudiants à leurs notes

- « Du premier coup, c'est ça. »
- « Reprenons les deux tables. Dans Etudiant, Ana a le numéro 1 : c'est sa clé, celle qui relie la ligne au reste. »
  - texte dans tables : Ana : id = 1
  - circle sur etu_r1c0
- « Dans Inscription, chaque ligne porte un id_etudiant. Une ligne qui affiche 1 dans cette colonne concerne donc Ana. »
  - underline sur ins_r1c1
  - underline sur ins_r2c1
- « La jointure fait exactement ce tri : elle associe chaque note à la ligne Etudiant de même numéro. »
  - mark sur lien « id_etudiant »

**Question** (calcul) : Combien de lignes de Inscription concernent Ana ?
- Réponse attendue : 2 (± 0), calcul : `2`
- Indice 1 : Regarde la colonne id_etudiant d'Inscription et compte les lignes qui valent 1.
- Solution :
  - « On pourrait penser qu'une seule ligne suffit, celle qu'on lit dans Etudiant. Mais la note n'y est pas. »
    - texte : On pourrait penser à une seule ligne, lue dans Etudiant.
    - strike : err_une
  - « Deux lignes ont id_etudiant égal à 1 : les notes 14 et 9 d'Ana. La jointure les rattache toutes les deux. »
    - texte : Deux lignes : les notes 14 et 9 d'Ana.
    - box sur bonne_s2

## Étape 4 : 2) Garder la promo 2026

- « Du premier coup ! J'écris le résultat. »
  - texte : **Résultat :** 2
- « Maintenant, on ne veut que la promo 2026. Cette information est une colonne de la table Etudiant, à côté du nom. »
  - circle sur etu_r0c3
  - texte dans tables : promo 2026 : on garde
- « Ana est en 2026, elle reste. Luc est en 2025, il sort du calcul avant même qu'on regroupe quoi que ce soit. »
  - underline sur etu_r1c3
  - underline sur etu_r2c3
- « Une condition sur une colonne d'une seule table se teste ligne par ligne, avant le regroupement par étudiant. »
  - mark sur garde « on garde »

**Question** (qcm) : Pour ne garder que la promo 2026, quelle condition écris-tu ?
  - 1. WHERE promo = 2026
  - 2. HAVING promo = 2026
  - 3. ORDER BY promo
- Réponse attendue : choix 1 : WHERE promo = 2026
- Indice 1 : La condition porte sur une ligne d'Etudiant, pas sur un groupe de notes.
- Solution :
  - « On pourrait penser à HAVING, puisque c'est une condition. Mais HAVING filtre les groupes après le calcul de la moyenne, et promo n'est pas un résultat de calcul. »
    - texte : HAVING promo = 2026
    - strike : err_having
  - « La bonne clause est WHERE : elle filtre les lignes avant le regroupement. »
    - texte : WHERE promo = 2026
    - box sur bonne_s3

## Étape 5 : 3) Calculer la moyenne par étudiant

- « Du premier coup ! J'écris la réponse. »
  - texte : WHERE promo = 2026
- « Regardons le paquet d'Ana : ses deux notes, 14 et 9, sont regroupées pour n'en faire qu'une moyenne. »
  - underline sur ins_r1c3
  - underline sur ins_r2c3
  - texte dans tables : Ana : 14 et 9, un seul paquet
- « Une moyenne, c'est la somme des notes du paquet divisée par leur nombre. Au lieu de le faire à la main, SQL a une fonction prête pour ce calcul. »
  - texte : SELECT nom, … (note) FROM … GROUP BY nom
  - circle sur req « … »
- « Cette fonction s'applique à la colonne note, dans le même SELECT que le nom. »
  - mark sur req « (note) »

**Question** (completer) : Quel mot manque à la place des points de suspension ?
- Réponse attendue : critères : AVG
- Indice 1 : C'est une fonction qui donne la moyenne d'un groupe de valeurs.
- Solution :
  - « On pourrait penser à SUM, qui donne la somme. Mais 23 n'est pas une moyenne : il faut diviser par le nombre de notes. »
    - texte : SUM(note) donnerait 23 pour Ana.
    - strike : err_sum
  - « La bonne fonction est AVG : elle calcule la moyenne du paquet, ici 11,5 pour Ana. »
    - texte : AVG(note)
    - box sur bonne_s4

## Étape 6 : 4) Ne garder que 3 notes ou plus

- « Après le regroupement, chaque paquet d'étudiant a un nombre de notes. Il faut pouvoir le compter, pas seulement calculer sa moyenne. »
  - texte dans tables : Ana : 2 notes dans le paquet
  - circle sur paquet
- « Ana a deux notes, donc son paquet compte deux lignes. Pour la garder, il faut regarder ce nombre après le regroupement. »
  - underline sur compte
- « Une condition sur un groupe s'écrit après GROUP BY, dans une clause qui teste le groupe entier. »
  - mark sur req « GROUP BY nom »
- « Cette clause s'appelle HAVING, et elle s'écrit avec une fonction de groupe : COUNT compte les notes de chaque paquet. »
  - texte : HAVING COUNT(note) >= 3

Mot nouveau : **COUNT** : Fonction SQL qui compte le nombre de lignes d'un groupe.

**Question** (qcm) : Est-elle gardée par HAVING COUNT(note) >= 3 ?
  - 1. Oui, elle est gardée
  - 2. Non, elle est éliminée
  - 3. Ça dépend de sa moyenne
- Réponse attendue : choix 2 : Non, elle est éliminée
- Indice 1 : Compare le nombre de notes d'Ana avec le seuil 3 du HAVING.
- Solution :
  - « On pourrait penser que la moyenne décide. Mais la condition porte sur le nombre de notes, pas sur leur valeur. »
    - texte : Ça dépend de sa moyenne
    - strike : err_moy
  - « Deux notes, c'est moins que trois : le groupe d'Ana est éliminé, quelle que soit sa moyenne. »
    - texte : 2 < 3 : Ana est éliminée.
    - box sur bonne_s5

## Étape 7 : 5) Trier du meilleur au moins bon

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Non, elle est éliminée
- « Il reste à ordonner le résultat. Le tri se fait toujours après le regroupement, sur une colonne du résultat. »
  - texte : … ORDER BY moyenne …
  - circle sur ord « ORDER BY moyenne »
- « Par défaut, ORDER BY range les valeurs du plus petit au plus grand. Or on veut commencer par la meilleure moyenne. »
- « Le sens du tri se précise juste après le nom de la colonne, par un mot-clé. »
  - mark sur ord « moyenne »

**Question** (completer) : Quel mot manque à la place des points de suspension ?
- Réponse attendue : critères : DESC
- Indice 1 : Le mot-clé qui signifie « décroissant » en SQL.
- Solution :
  - « On pourrait penser à ASC, puisqu'il trie aussi. Mais ASC range du plus petit au plus grand : Luc passerait avant Ana. »
    - texte : ORDER BY moyenne ASC
    - strike : err_asc
  - « Pour commencer par la plus grande moyenne, on écrit DESC, abréviation de descending. »
    - texte : ORDER BY moyenne DESC
    - box sur bonne_s6

## Étape 8 : À retenir

- « Retenons la méthode, qui sert pour toute requête de ce type : on relie, on filtre les lignes, on regroupe, on filtre les groupes, puis on trie. »
  - liste : Relier les tables avec la clé : JOIN ... ON id = id_etudiant. ; Filtrer les lignes avant le regroupement : WHERE promo = 2026. ; Regrouper par étudiant et calculer : GROUP BY nom, AVG(note). ; Filtrer les groupes après calcul : HAVING COUNT(note) >= 3. ; Trier le résultat : ORDER BY moyenne DESC.
- « Retiens surtout la différence entre WHERE, qui filtre les lignes, et HAVING, qui filtre les groupes déjà calculés. »
  - mark sur ret « WHERE »
  - mark sur ret « HAVING »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[1].el.rows[0].label: String should have at least 1 character | schema: steps[0].beats[1].do[1].el.rows[1].label: String should have at least 1 character
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0].beats[1].do[2].el.head: 4 headers expected (corner + columns)
- s3 · suite · invalide : schema: steps[3]{s3}.beats[2].do[0].text: 'avant le regroupement' is not in the text (bold marks ** left out, spaces as written) ('garde')
- s6 · suite · invalide : schema: steps[6]{s6}.beats[2].do[0].text: 'après le nom de la colonne' is not in the text (bold marks ** left out, spaces as written) ('ord')

Retiré par le code :

- s1 : sentence cut (repeat): 'On cherche donc : le nom, la moyenne des notes, seulement pour la promo 2026, avec au moins trois notes, du plus haut au plus bas.'

- Appels : 12, réparations : 4, escalades : 0
- Durée prévue : 5.2 min (plan), ≈ 5.7 min à la voix
- Coût : 0.0256 $
- Rythme et étiquettes : lesson ≈ 5.2 min of voice (target 3 to 4 min for moyen) ; plan of 5.2 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s7']
- Usage du tableau (signalé) : box: more than one box in s1
