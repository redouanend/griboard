# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Comprendre le principe « diviser pour régner » du tri fusion ; Compter le coût de la fusion de deux listes triées ; Voir pourquoi chaque niveau de découpe coûte n ; Déduire la complexité n log n par sommation sur les niveaux

## Plan

1. Diviser pour régner (explain, 40 s)
2. Fusionner deux listes triées (explain, 50 s)
3. Coût d'un niveau (question, 35 s)
4. Compter les niveaux (question, 45 s)
5. Le total : n log n (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Diviser pour régner

- « Le découpage se répète jusqu'à obtenir des listes d'un seul élément, qui sont déjà triées. Puis on fusionne en remontant. »
  - texte : Cas de base : une liste de **1 élément** est déjà triée.
  - mark sur t_base « déjà triée »
- « Le découpage se répète jusqu'à obtenir des listes d'un seul élément, qui sont déjà triées. Puis on fusionne en remontant. »
  - texte : Cas de base : une liste de **1 élément** est déjà triée.
  - mark sur t_base_2 « déjà triée »

## Étape 2 : Fusionner deux listes triées

- « Il reste à savoir comment on recolle deux listes déjà triées. L'idée : on compare les deux premiers éléments et on garde le plus petit. »
  - titre d'étape : 2. Fusionner deux listes triées
  - texte : Deux listes triées : on compare les **têtes**, on prend le plus petit.
  - figure f_fus (560×300) : vide, remplie ensuite
  - texte dans f_fus : A : 2 5 9
  - texte dans f_fus : B : 3 4 8
  - texte dans f_fus : C :
- « Je compare 2 et 3 : 2 est plus petit, donc je le range en premier dans C. Il ne reste plus qu'à recommencer avec la tête suivante. »
  - texte dans f_fus : 2
  - mark sur t_fus « on prend le plus petit »
- « Ensuite je compare 5 et 3 : 3 sort, puis 5 contre 4, donc 4 sort. Chaque comparaison range un élément, et on ne revient jamais en arrière. »
  - texte dans f_fus : 2 3 4
  - box sur t_c2
- « Un détail important : chaque comparaison range exactement un élément, donc la fusion de deux listes de total n éléments fait au plus n comparaisons. »
  - formule : $$\text{coût de la fusion} \le n \text{ comparaisons}$$
  - underline sur f_cout

Mot nouveau : **fusion** : Assembler deux listes déjà triées en une seule liste triée, en comparant les premiers éléments.

## Étape 3 : Coût d'un niveau

- « Regardons un niveau entier de l'arbre. Les listes sont coupées en morceaux, mais ensemble elles contiennent toujours les n éléments de départ. »
  - titre d'étape : 3. Coût d'un niveau
  - texte : Un niveau : des listes disjointes, qui contiennent **n éléments au total**.
  - mark sur t_niv « n éléments au total »
- « Chaque fusion d'un niveau traite seulement les éléments de ses deux listes, et chaque élément n'appartient qu'à une seule liste de ce niveau. »
  - formule : $$\text{coût d'un niveau} = \sum \text{(éléments fusionnés)}$$
  - underline sur f_niv

**Question** (calcul) : Pour un niveau entier de l'arbre, combien de comparaisons faut-il au plus ?
- Réponse attendue : `n`
- Indice 1 : Compte les éléments de chaque fusion du niveau, puis additionne-les.
- Solution :
  - « On pourrait penser à n² comparaisons, car chaque élément serait comparé à tous les autres. C'est faux : on ne fusionne que deux listes à la fois, et chaque élément ne sert qu'une fois par niveau. »
    - strike : t_niv
    - formule : $$\text{au plus } n \text{ comparaisons par niveau}$$
    - box sur f_bon

## Étape 4 : Compter les niveaux

- « Maintenant, combien de niveaux l'arbre contient-il ? À chaque niveau, les listes sont coupées en deux, donc leur taille est divisée par deux. »
  - titre d'étape : 4. Compter les niveaux
  - texte : Taille des listes, divisée par deux : $n$, puis $\frac{n}{2}$, puis $\frac{n}{4}$, …
  - mark sur t_taille « Taille des listes »
- « On s'arrête quand chaque liste ne contient plus qu'un élément. Il faut donc compter combien de divisions par deux mènent de n jusqu'à 1. »
  - formule : $$\text{on s'arrête quand la taille vaut } 1$$
  - underline sur f_stop

**Question** (qcm) : Pour n éléments, combien de niveaux l'arbre contient-il ?
  - 1. n niveaux
  - 2. n / 2 niveaux
  - 3. log₂ n niveaux
- Réponse attendue : choix 3 : log₂ n niveaux
- Indice 1 : Compte combien de fois il faut diviser par deux pour arriver à 1.
- Solution :
  - « On pourrait penser à n niveaux, en comptant un niveau par élément. C'est faux : la taille est divisée par deux à chaque niveau, elle diminue donc très vite. »
    - texte : n niveaux
    - strike : t_faux
  - « Après k niveaux, la taille vaut n divisé par 2 à la puissance k. Elle vaut 1 quand 2 à la puissance k égale n, donc k vaut log₂ n. »
    - formule : $$\frac{n}{2^k} = 1 \iff k = \log_2 n$$
    - box sur f_bon_2

## Étape 5 : Le total : n log n

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** log₂ n niveaux
- « Il reste à assembler les deux résultats. Chaque niveau coûte au plus n comparaisons, et l'arbre a log₂ n niveaux. »
  - titre d'étape : 5. Le total : n log n
  - formule : $$\text{total} = \sum_{\text{niveaux}} \text{coût d'un niveau}$$
  - underline sur f_somme
- « On additionne donc le coût de chaque niveau sur tous les niveaux de l'arbre, sans oublier aucun niveau. »
  - texte : Coût par niveau : au plus **n**. Nombre de niveaux : **log₂ n**.
  - mark sur t_rappel « au plus n »

**Question** (calcul) : Pour trier n éléments, combien de comparaisons au plus faut-il au total, en fonction de n ?
- Réponse attendue : `n * ln(n) / ln(2)`
- Indice 1 : Multiplie le coût d'un niveau par le nombre de niveaux.
- Solution :
  - « On pourrait penser à n comparaisons au total, car chaque élément n'est comparé qu'une fois. C'est faux : chaque niveau refait n comparaisons, et il y a plusieurs niveaux. »
    - texte : n comparaisons au total
    - strike : t_faux_s5
  - « On multiplie le coût d'un niveau par le nombre de niveaux : le total est au plus n fois log₂ n, soit n log n. »
    - formule : $$\text{total} \le n \cdot \log_2 n$$
    - box sur f_bon_s5

## Étape 6 : À retenir

- « Voici ce qu'il faut retenir de cette notion, en quelques étapes réutilisables. »
  - titre d'étape : 6. À retenir
  - liste : Diviser la liste en deux moitiés, jusqu'à des listes d'un élément. ; Fusionner deux listes triées en comparant les têtes. ; Compter au plus n comparaisons par niveau. ; Multiplier par le nombre de niveaux, log₂ n.
- « Le point clé : la taille est divisée par deux à chaque niveau, mais chaque niveau garde n éléments au total. C'est ce qui donne n log n. »
  - formule : $$\text{tri fusion} : \; O(n \log n) \text{ comparaisons}$$
  - box sur f_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[2].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'
- s4 · suite · invalide : schema: steps[3]{s4}.beats[0].do[2].text: 'divisée par deux' is not in the text (bold marks ** left out, spaces as written) ('t_taille')

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 3.7 min à la voix
- Coût : 0.0119 $
- Rythme et étiquettes : steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3', 's4', 's6']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 0 at most) ; geste: 14 of 15 gestures aim at what the same beat just wrote
