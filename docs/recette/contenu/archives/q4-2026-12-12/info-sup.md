# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Découper le tableau en moitiés jusqu'à des cas triviaux ; Comprendre le coût de la fusion : une passe linéaire par niveau ; Voir que le nombre de niveaux vaut log n ; Conclure : n log n dans tous les cas

## Plan

1. Le problème : trier en découpant (explain, 40 s)
2. Découper : l'arbre des moitiés (explain, 50 s)
3. À toi : Découper : l'arbre des moitiés (question, 45 s)
4. Combien coûte une fusion ? (question, 40 s)
5. Combien de niveaux ? (question, 45 s)
6. Multiplier : n log n (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème : trier en découpant

- « Le tri fusion trie un tableau de n nombres en le coupant en deux moitiés, en triant chaque moitié, puis en fusionnant les deux moitiés triées. »
  - titre d'étape : 1. Le problème : trier en découpant
  - texte : Trier un tableau de **n** nombres par découpage.
  - figure tableau (560×200) : vide, remplie ensuite
  - dessin group arr dans tableau
- « Chaque moitié est elle-même triée par le même procédé : on redécoupe, jusqu'à obtenir des tableaux d'un seul élément, déjà triés. »
  - texte : **Idée clé :** le même découpage se répète sur chaque moitié.
  - mark sur t_idee « le même découpage »

## Étape 2 : Découper : l'arbre des moitiés

- « Première coupure : on sépare le tableau de huit cases en deux moitiés de quatre cases chacune. »
  - titre d'étape : 2. Découper : l'arbre des moitiés
  - dessin line cut1 dans tableau
  - texte dans tableau : ÷ 2
- « On écrit ce découpage avec une flèche : un tableau de taille n donne deux tableaux de taille n sur deux. »
  - formule : $$n \rightarrow \frac{n}{2} + \frac{n}{2}$$
  - underline sur f_split
- « Ensuite, on recoupe chaque moitié de la même façon : deux moitiés de quatre deviennent quatre tableaux de deux. »
  - dessin line cut2a dans tableau
  - dessin line cut2b dans tableau
- « Chaque tableau de deux se coupe enfin en deux cases seules, qui sont déjà triées car il n'y a rien à comparer. »
  - dessin line cut3a dans tableau
  - dessin line cut3b dans tableau
  - dessin line cut3c dans tableau
  - dessin line cut3d dans tableau
- « Il faut donc trois niveaux de coupes pour arriver à des cases seules : huit donne quatre, quatre donne deux, deux donne un. »
  - texte : 8 → 4 → 2 → 1 : **trois niveaux** de coupes.
  - mark sur t_niv « trois niveaux »

## Étape 3 : À toi : Découper : l'arbre des moitiés

- « Reprenons la règle de la coupe : chaque découpage ramène la taille du tableau à sa moitié. »
  - texte dans tableau : Tableau de 32 cases
  - underline sur t_niv « trois niveaux »
- « Un tableau de huit cases a donc donné trois niveaux, car il a fallu diviser par deux trois fois pour atteindre une case. »
  - formule : $$8 \to 4 \to 2 \to 1 \quad (3 \text{ divisions par } 2)$$

**Question** (calcul) : Un tableau de 32 cases : combien de niveaux de coupes faut-il pour arriver à des cases seules ?
- Réponse attendue : 5 (± 0), calcul : `ln(32) / ln(2)`
- Indice 1 : Compte combien de fois il faut diviser par deux pour passer de 32 à 1.
- Solution :
  - « On pourrait penser à trente-deux niveaux, une coupe par case, mais ce n'est pas le cas : chaque niveau divise par deux. »
    - texte : Faux : 32 niveaux (une coupe par case).
    - strike : t_err
  - « Trente-deux devient seize, puis huit, quatre, deux, un : cela fait cinq divisions par deux. »
    - formule : $$32 \to 16 \to 8 \to 4 \to 2 \to 1 \quad \text{soit } 5 \text{ niveaux}$$
    - box sur f_32

## Étape 4 : Combien coûte une fusion ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$32 \to 16 \to 8 \to 4 \to 2 \to 1 \quad \text{soit } 5 \text{ niveaux}$$
- « Fusionner, c'est reprendre deux tableaux déjà triés et les rassembler en un seul, en prenant chaque fois le plus petit des deux premiers. »
  - titre d'étape : 3. Combien coûte une fusion ?
  - texte : **Fusion** : deux tableaux triés → un tableau trié.
  - mark sur t_fus « Fusion »
- « Chaque élément est recopié une seule fois dans le tableau final, et l'on ne revient jamais en arrière. »
  - formule : $$\text{coût} = \text{nombre d'écritures} = n$$
  - underline sur f_cout

**Question** (calcul) : Fusionner deux tableaux triés de 4 cases chacun : combien d'écritures faut-il au total ?
- Réponse attendue : 8 (± 0), calcul : `4 + 4`
- Indice 1 : Chaque case du tableau final est écrite une fois : compte les cases du résultat.
- Solution :
  - « On pourrait penser à 4 écritures, une par case de la petite moitié, mais ce n'est pas le cas : toutes les cases finales sont écrites. »
    - texte : Faux : 4 écritures.
    - strike : t_err3
  - « Le tableau final a 4 plus 4, soit 8 cases : il faut donc 8 écritures, une par élément. »
    - formule : $$4 + 4 = 8 \text{ écritures}$$
    - box sur f_8

## Étape 5 : Combien de niveaux ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$4 + 4 = 8 \text{ écritures}$$
- « Reprenons la coupe : à chaque niveau, la taille du tableau est divisée par deux, jusqu'à arriver à une case seule. »
  - titre d'étape : 4. Combien de niveaux ?
  - texte : Un niveau = une division par deux de la taille.
  - formule : $$n = 16 \text{ cases}$$
  - underline sur f_data
- « Chaque niveau coupe la taille en deux, donc compter les niveaux revient à compter ces coupes jusqu'à une case. »
  - mark sur t_rule4 « Un niveau »

**Question** (calcul) : Un tableau de 16 cases : combien de niveaux de coupes faut-il pour arriver à des cases seules ?
- Réponse attendue : 4 (± 0), calcul : `ln(16) / ln(2)`
- Indice 1 : Divise 16 par 2 à chaque niveau, et compte les niveaux jusqu'à obtenir 1.
- Solution :
  - « On pourrait penser à seize niveaux, une coupe par case, mais ce n'est pas le cas : une coupe ne sépare pas une seule case. »
    - texte : Faux : 16 niveaux.
    - strike : t_err4
  - « La chaîne 16 → 8 → 4 → 2 → 1 compte quatre flèches. Il y a donc quatre niveaux. »
    - formule : $$16 \to 8 \to 4 \to 2 \to 1 \quad \text{soit } 4 \text{ niveaux}$$
    - box sur f_res4

## Étape 6 : Multiplier : n log n

- « C'est bien ça : j'écris le résultat. »
  - formule : $$16 \to 8 \to 4 \to 2 \to 1 \quad \text{soit } 4 \text{ niveaux}$$
- « Chaque niveau coûte n écritures au total, et le nombre de niveaux est le logarithme de n : c'est la multiplication qui donne le coût. »
  - titre d'étape : 5. Multiplier : n log n
  - texte : Coût total = **coût par niveau** × **nombre de niveaux**.
  - mark sur t_mult « coût par niveau »
- « Pour huit cases, on a vu trois niveaux, et chaque niveau fait huit écritures au total. »
  - mark sur t_niv « trois niveaux »
  - formule : $$\text{coût} = n \times \log_2 n$$
  - underline sur f_form

**Question** (calcul) : Pour un tableau de 8 cases, combien d'écritures au total sur les trois niveaux ?
- Réponse attendue : 24 (± 0), calcul : `8 * 3`
- Indice 1 : Un niveau fait 8 écritures : il reste à compter combien de niveaux il y a.
- Solution :
  - « On pourrait penser à 8 écritures seulement, celles d'un seul niveau, mais ce n'est pas le cas : chaque niveau recopie les huit cases. »
    - texte : Faux : 8 écritures.
    - strike : t_err5
  - « Trois niveaux de huit écritures font 3 fois 8, soit 24 écritures au total. »
    - formule : $$3 \times 8 = 24 \text{ écritures}$$
    - box sur f_24

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$3 \times 8 = 24 \text{ écritures}$$
- « Retenons la méthode pour un tri fusion : on découpe, on trie chaque moitié, puis on fusionne. »
  - titre d'étape : 6. À retenir
  - liste : Découper le tableau en deux moitiés, jusqu'à des cases seules. ; Compter les niveaux : log₂ n de coupes. ; Fusionner chaque niveau : n écritures par niveau. ; Multiplier : coût total = n × log₂ n, soit n log n.
- « Ainsi le tri fusion coûte n log n dans tous les cas, car chaque niveau coûte toujours n. »
  - formule : $$\text{coût} = n \log n$$
  - box sur f_fin

## Contrôles et coût

Refus et réparations :

- s2_a · suite · invalide : one_op: answer_given: the value of the « À toi » question (4) is one operation away from numbers already written in the step (8 ÷ 2): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation appl
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (4) is one operation away from numbers already written in the step (8 ÷ 2): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation appl

Retiré par le code :

- s2_a : signalé (one_op) : answer_given: the value of the « À toi » question (5) is one operation away from numbers already written in the step (8 − 3): the student must do the step that

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.8 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0146 $
- Rythme et étiquettes : plan of 4.8 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 13 of 16 gestures aim at what the same beat just wrote
