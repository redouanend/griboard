# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Le principe diviser pour régner du tri fusion ; Le coût d'un niveau de découpe est proportionnel à n ; Le nombre de niveaux de découpe vaut log₂ n ; Le coût total est n log n

## Plan

1. Trier en découpant (explain, 40 s)
2. Un exemple pas à pas (explain, 50 s)
3. À toi : Un exemple pas à pas (question, 45 s)
4. Combien de niveaux ? (question, 45 s)
5. Coût par niveau (question, 45 s)
6. Le total : n log n (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Trier en découpant

- « Le tri fusion suit la stratégie diviser pour régner : on coupe la liste en deux moitiés, on trie chaque moitié, puis on fusionne les deux listes triées. »
  - titre d'étape : 1. Trier en découpant
  - texte : **Diviser** en deux, **trier** chaque moitié, **fusionner**.
  - figure arbre (560×342) : vide, remplie ensuite
- « Prenons la liste de huit valeurs. Chaque ligne de l'arbre montre la liste coupée en morceaux de plus en plus petits. »
  - dessin group arb_r_b dans arbre
  - texte dans arbre : [8 valeurs]
  - dessin group arb_g_e dans arbre
  - dessin group arb_g_b dans arbre
  - texte dans arbre : [4]
  - dessin group arb_g1_e dans arbre
  - dessin group arb_g1_b dans arbre
  - texte dans arbre : [2]
  - dessin group arb_g2_e dans arbre
  - dessin group arb_g2_b dans arbre
  - texte dans arbre : [2]
  - dessin group arb_d_e dans arbre
  - dessin group arb_d_b dans arbre
  - texte dans arbre : [4]
  - dessin group arb_d1_e dans arbre
  - dessin group arb_d1_b dans arbre
  - texte dans arbre : [2]
  - dessin group arb_d2_e dans arbre
  - dessin group arb_d2_b dans arbre
  - texte dans arbre : [2]
- « Un tableau de un seul élément est trié par définition : on remonte alors en fusionnant les paires, puis les quadruplets. »
  - texte : Fusion : deux listes triées donnent une liste triée en un parcours.
  - mark sur t_fin « un parcours »

## Étape 2 : Un exemple pas à pas

- « Reprenons la liste de huit valeurs : cinq, deux, quatre, sept, un, trois, deux, six. Elle est en haut de l'arbre. »
  - titre d'étape : 2. Un exemple pas à pas
  - texte dans arbre : 5 2 4 7 1 3 2 6
- « On la coupe en deux moitiés : à gauche cinq, deux, quatre, sept ; à droite un, trois, deux, six. »
  - texte dans arbre : 5 2 4 7
  - texte dans arbre : 1 3 2 6
- « Chaque moitié de quatre se coupe encore en deux : cinq deux d'un côté, quatre sept de l'autre. »
  - texte dans arbre : 5 2
  - texte dans arbre : 4 7
- « À chaque niveau, les mêmes valeurs sont seulement réparties : on ne perd rien, on ne les compte jamais deux fois. »
- « Ce total de huit reste le même à chaque étage de l'arbre. C'est lui qui fera le coût du tri. »

## Étape 3 : À toi : Un exemple pas à pas

- « Regarde le bas de l'arbre : chaque morceau d'une seule valeur est déjà trié, puisqu'il n'y a rien à comparer. »
  - titre d'étape : À toi : Un exemple pas à pas
- « Le tableau de départ contient huit valeurs, et on le coupe jusqu'à obtenir ces morceaux. »
  - highlight arb_r

**Question** (calcul) : Combien de morceaux d'une seule valeur obtient-on en partant de huit valeurs ?
- Réponse attendue : 8 (± 0), calcul : `8`
- Indice 1 : Compte les cases tout en bas de l'arbre, une par valeur.
- Solution :
  - « On pourrait penser à quatre, la moitié de huit. Mais la coupe continue jusqu'en bas. »
    - texte : On pourrait penser à 4 : la moitié de 8.
    - strike : err_txt
  - « Chaque valeur finit seule dans son morceau : huit valeurs donnent huit morceaux d'une valeur. »
    - formule : $$8 \text{ valeurs} \Rightarrow 8 \text{ morceaux d'une valeur}$$
    - box sur f_huit

## Étape 4 : Combien de niveaux ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$8 \text{ valeurs} \Rightarrow 8 \text{ morceaux d'une valeur}$$
- « Retenons la règle : chaque coupe partage la liste en deux moitiés, donc la taille d'un morceau est divisée par deux. »
  - titre d'étape : 3. Combien de niveaux ?
- « Suivons la taille des morceaux ligne par ligne, en partant de huit valeurs. »
  - formule dans arbre : $$8 \to 4 \to 2 \to 1$$
- « Chaque flèche correspond à une ligne de l'arbre : on compte les flèches, pas les morceaux du bas. »
  - circle sur f_suite

**Question** (calcul) : Combien de coupes successives faut-il pour réduire huit valeurs à des morceaux d'une seule valeur ?
- Réponse attendue : 3 (± 0), calcul : `ln(8) / ln(2)`
- Indice 1 : Compte les flèches dans la suite de tailles au tableau.
- Solution :
  - « Mais huit est une taille, pas un nombre de coupes. »
  - « Il y a trois flèches, donc trois coupes : huit vaut deux puissance trois, et chaque coupe divise par deux. »
    - formule : $$8 = 2^3 \quad\text{donc}\quad 3 \text{ niveaux de coupe}$$
    - box sur f_trois

## Étape 5 : Coût par niveau

- « Du premier coup ! J'écris le résultat. »
  - formule : $$8 = 2^3 \quad\text{donc}\quad 3 \text{ niveaux de coupe}$$
- « Quand on fusionne deux listes triées, on compare les premières valeurs, et la plus petite part dans la liste finale. »
  - titre d'étape : 4. Coût par niveau
- « Chaque comparaison fait sortir une valeur de sa liste : on ne compare donc jamais plus de fois qu'il n'y a de valeurs à placer, moins une. »
- « Prenons deux listes de deux valeurs chacune, soit quatre valeurs à fusionner au total. »
  - highlight arb_d1

**Question** (calcul) : Au plus combien de comparaisons pour fusionner deux listes de deux valeurs ?
- Réponse attendue : 3 (± 0), calcul : `4 - 1`
- Indice 1 : Applique la règle au tableau : nombre de valeurs moins un.
- Solution :
  - « On pourrait penser à quatre, le nombre de valeurs. Mais la dernière valeur n'a pas besoin d'être comparée. »
  - « Une fois une liste épuisée, l'autre est déjà triée et se recopie telle quelle : il faut donc trois comparaisons au plus. »
    - formule : $$4 - 1 = 3 \text{ comparaisons au plus}$$
    - box sur f_fus

## Étape 6 : Le total : n log n

- « Du premier coup ! J'écris le résultat. »
  - formule : $$4 - 1 = 3 \text{ comparaisons au plus}$$
- « Il faut maintenant additionner le travail de tous les niveaux, pas seulement celui d'un étage. »
  - titre d'étape : 5. Le total : n log n
- « Chaque niveau fusionne toutes les valeurs de la liste : il demande environ n comparaisons, soit huit pour huit valeurs. »
- « Il y a trois niveaux de coupe, comme on l'a compté plus haut, et chacun coûte le même travail. »
  - highlight f_suite

**Question** (calcul) : Au total, combien de comparaisons pour trier huit valeurs sur les trois niveaux ?
- Réponse attendue : 24 (± 0), calcul : `3 * 8`
- Indice 1 : Un niveau coûte huit comparaisons : combien pour trois niveaux ?
- Solution :
  - « On pourrait penser à huit, en ne comptant qu'un seul niveau. Mais chaque niveau repasse sur toutes les valeurs. »
    - texte : On pourrait penser à 8 : un seul niveau.
    - strike : err_s5
  - « Trois niveaux à huit comparaisons chacun donnent le total, soit n fois log₂ n. »
    - formule : $$n \times \log_2 n = 8 \times 3 = 24$$
    - box sur f_tot

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$n \times \log_2 n = 8 \times 3 = 24$$
- « Pour retenir la méthode, on la range en quatre gestes simples, à refaire pour n'importe quelle liste. »
  - titre d'étape : 6. À retenir
- « D'abord, on coupe en deux jusqu'à des morceaux d'une seule valeur : le nombre de niveaux vaut log₂ n. »
  - liste : Couper en deux jusqu'à une valeur : log₂ n niveaux. ; Fusionner un niveau : au plus n comparaisons. ; Additionner le coût de tous les niveaux. ; Multiplier : n × log₂ n, donc en n log n.
- « Ensuite, chaque niveau se fusionne en au plus n comparaisons : c'est le coût d'un étage. »
  - underline sur l_ret « au plus n comparaisons »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[3]{s3}.question.solution[0].do[0].el{err_s3}.at: a text in a figure needs `at`: near an element of the figure
- s4 · suite · invalide : schema: steps[4]{s4}.question.solution[0].do[0].el{err_fus}.at: a text in a figure needs `at`: near an element of the figure
- s5 · suite · invalide : schema: steps[5]{s5}.beats[1].do[0].el{f_niv}.at: a text in a figure needs `at`: near an element of the figure

Retiré par le code :

- s2 : 'cnt' left out
- s2_a : 'q_bas' left out
- s3 : 'err_s3' left out
- s3 : sentence cut: 'On pourrait penser à huit, le nombre de valeurs.'
- s4 : 'rule_fus' left out
- s4 : 'err_fus' left out
- s5 : 'f_niv' left out

- Appels : 10, réparations : 3, escalades : 0
- Durée prévue : 5.0 min (plan), ≈ 4.6 min à la voix
- Coût : 0.0160 $
- Rythme et étiquettes : lesson ≈ 4.2 min of voice (target 3 to 4 min for moyen) ; plan of 5.0 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 5 of 7 gestures aim at what the same beat just wrote ; objet: step `s2_a` takes `arbre` up by no new drawing (`in`)
