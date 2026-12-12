# svt-lycee : Méiose et brassage génétique

- **Énoncé** : méiose et brassage génétique, terminale spé SVT
- **Domaine / niveau demandé** : SVT, lycée (notion)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Pourquoi la méiose divise le nombre de chromosomes par deux ; Le brassage intrachromosomique par crossing-over ; Le brassage interchromosomique par la répartition aléatoire des paires ; Combiner les deux pour compter les gamètes possibles

## Plan

1. Pourquoi diviser par deux ? (explain, 35 s)
2. Deux paires de chromosomes (explain, 45 s)
3. Le crossing-over (question, 40 s)
4. Combien de gamètes différents ? (question, 40 s)
5. À retenir (explain, 25 s)

## Étape 1 : Pourquoi diviser par deux ?

- « Ton corps est fait de cellules qui ont chacune le même nombre de chromosomes. Avant de se reproduire, il faut que chaque parent apporte la moitié de ce nombre, sinon le nombre doublerait à chaque génération. »
  - titre d'étape : 1. Pourquoi diviser par deux ?
  - texte : Cellule somatique : **2n** chromosomes. Gamète : **n** chromosomes.
  - figure f_cycle (707×300) : vide, remplie ensuite
  - dessin group cell_s dans f_cycle
  - texte dans f_cycle : 2n
- « Le fécondation réunit deux gamètes : n plus n donne 2n. La méiose est donc l'étape qui fait passer de 2n à n, c'est elle qui maintient le nombre constant d'une génération à l'autre. »
  - dessin group flux_b1_b dans f_cycle
  - texte dans f_cycle : 2n
  - dessin group flux_b2_b dans f_cycle
  - texte dans f_cycle : méiose
  - dessin group flux_b3_b dans f_cycle
  - texte dans f_cycle : n
  - dessin arrow flux_a0 dans f_cycle
  - dessin arrow flux_a1 dans f_cycle

## Étape 2 : Deux paires de chromosomes

- « Regarde la cellule de tout à l'heure : elle contient 2n chromosomes, donc n paires. Chaque paire est formée de deux chromosomes homologues, un venu du père, un venu de la mère. »
  - titre d'étape : 2. Deux paires de chromosomes
  - texte : Pour n = 2 : **2 paires**, soit **4 chromosomes**.
  - figure f_paires (560×300) : vide, remplie ensuite
  - texte dans f_paires : père
  - texte dans f_paires : mère
  - dessin line p1a dans f_paires
  - dessin line p2a dans f_paires
  - dessin line m1a dans f_paires
  - dessin line m2a dans f_paires
- « Les deux chromosomes d'une paire ont la même taille et portent les mêmes gènes, rangés aux mêmes endroits. Ce ne sont pas des copies identiques : ils peuvent porter des versions différentes d'un même gène. »
  - mark sur t_paires « 2 paires »
  - texte : Même taille, mêmes gènes aux mêmes places, mais des **versions** différentes (allèles).
- « Pendant la méiose, ces paires se séparent : chaque gamète reçoit un seul chromosome de chaque paire. Il faut donc choisir, pour chaque paire, quel chromosome part dans le gamète. »
  - texte : Méiose : **une paire se sépare**, un chromosome par paire va dans le gamète.
  - strike : t_meme
- « Attention à une erreur fréquente : on pourrait croire que les deux chromosomes d'une paire sont identiques. Ce n'est pas le cas, car ils viennent de deux parents différents, comme deux exemplaires d'un même livre imprimés à des éditions différentes. »
  - texte : Retenir : chaque gamète a **n** chromosomes, un par paire.
  - box sur t_rule
- « Dans la notion suivante, on verra que ce choix se fait au hasard, paire par paire. Que se passe-t-il si une paire porte, par exemple, deux versions différentes du même gène ? »
  - point t_paires

Mot nouveau : **chromosome homologue** : Chromosome qui porte les mêmes gènes qu'un autre, venu du père ou de la mère.

## Étape 3 : Le crossing-over

- « Dans la paire du haut, les deux chromosomes ne restent pas toujours intacts. Pendant la méiose, ils peuvent se rapprocher et se croiser. »
  - titre d'étape : 3. Le crossing-over
  - texte : **Crossing-over** : échange de segments entre homologues.
  - dessin ellipse zone_co dans f_paires
- « Au point de croisement, le père et la mère échangent un morceau de leurs chromosomes. Les gènes situés de part et d'autre du point restent à leur place, mais la suite change de parent. »
  - circle sur zone_co
  - mark sur t_co « Crossing-over »
- « Un chromosome qui a échangé un morceau est dit recombiné. Chaque chromosome recombiné est donc composé de segments venant de deux origines. »
  - texte : Chromosome **recombiné** : morceaux du père et de la mère.
- « Le crossing-over est la règle : deux homologues échangent des segments au même endroit, et le gamène reçoit le chromosome obtenu. »
  - point zone_co

**Question** (predire) : Un chromosome recombiné porte des gènes venant de quel(s) parent(s) ?
  - 1. d'un seul parent
  - 2. des deux parents
  - 3. d'aucun parent
- Réponse attendue : choix 2 : des deux parents
- Indice 1 : Pense aux morceaux échangés au point de croisement.
- Solution :
  - « On pourrait penser qu'il garde un seul parent, mais ce n'est pas le cas : le morceau échangé vient de l'autre homologue. »
    - strike : t_recomb
    - texte : Réponse : **des deux parents**, car le segment échangé vient de l'autre chromosome.
    - box sur t_bonne

## Étape 4 : Combien de gamètes différents ?

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** des deux parents
- « Reprenons nos deux paires de chromosomes. Pour chaque paire, le chromosome qui part dans le gamète est tiré au hasard, du côté du père ou de la mère. »
  - titre d'étape : 4. Combien de gamètes différents ?
  - texte : Pour chaque paire : **2 choix** possibles (père ou mère).
  - circle sur lbl_pere
  - circle sur lbl_mere
- « Le tirage de la première paire ne change pas celui de la seconde. Les choix sont donc indépendants. »
  - texte : Les paires se tirent **indépendamment** les unes des autres.
  - mark sur t_indep « indépendamment »
- « Pour chaque choix fait sur la première paire, la seconde offre encore ses deux choix. Les choix se multiplient entre eux. »
  - formule : $$\text{choix pour la paire 1} \times \text{choix pour la paire 2}$$
  - underline sur f_mult

**Question** (calcul) : Pour n = 2, combien de gamètes différents le brassage interchromosomique peut-il produire ?
- Réponse attendue : 4 (± 0), calcul : `2 ^ n`
- Indice 1 : Compte les choix possibles pour la paire 1, puis multiplie par ceux de la paire 2.
- Solution :
  - « On pourrait penser qu'il y a seulement 2 gamètes, un par paire. Ce serait oublier que chaque choix de la première paire se combine avec chaque choix de la seconde. »
    - strike : t_tirage
    - formule : $$2 \times 2 = 4 \text{ gamètes}$$
    - box sur f_sol

## Étape 5 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$2 \times 2 = 4 \text{ gamètes}$$
- « Pour réussir ce type de question, suis toujours la même méthode. Trois gestes suffisent, et tu peux les reprendre pour n'importe quel couple de chromosomes. »
  - titre d'étape : 5. À retenir
  - liste : Compter les paires de chromosomes homologues (n paires pour 2n chromosomes). ; Repérer les endroits où un crossing-over peut recombiner les segments. ; Multiplier les choix : 2 par paire, donc 2 à la puissance n, sans compter deux fois.
- « Le premier geste consiste à compter les paires. Pour n égal à deux, il y en a deux, donc quatre chromosomes au départ. »
  - circle sur t_paires
- « Le deuxième geste concerne le crossing-over : il recombine les segments d'une même paire, au point de croisement. Il ne crée pas de chromosome nouveau à partir de rien. »
  - underline sur t_co « Crossing-over »
- « Le troisième geste est le tirage : chaque paire envoie un seul chromosome, au hasard, et les paires se tirent indépendamment. Tu multiplies alors les choix, comme pour le cas à deux paires. »
  - mark sur f_mult
- « Erreur classique : croire que le crossing-over double le nombre de gamètes. Il ne fait que mélanger les versions des gènes, et le nombre de gamètes vient du seul tirage. »
  - strike : t_recomb
  - texte : Le brassage augmente la diversité, mais le nombre de gamètes vient des choix par paire.
  - tick sur l_methode

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0].beats[1].do[0].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'

- Appels : 6, réparations : 1, escalades : 0
- Durée prévue : 3.1 min (plan), ≈ 4.4 min à la voix
- Coût : 0.0103 $
- Rythme et étiquettes : lesson ≈ 4.2 min of voice (target 3 to 4 min for moyen)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 1 at most)
