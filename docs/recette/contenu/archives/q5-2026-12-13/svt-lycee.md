# svt-lycee : Méiose et brassage génétique

- **Énoncé** : méiose et brassage génétique, terminale spé SVT
- **Domaine / niveau demandé** : SVT, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Définir méiose et cellule haploïde ; Suivre les deux divisions successives ; Expliquer le brassage génétique ; Calculer le nombre de gamètes possibles

## Plan

1. Pourquoi diviser ses cellules sans perdre de chromosomes (explain, 35 s)
2. Les étapes de la méiose (explain, 45 s)
3. Brassage intrachromosomique et interchromosomique (question, 50 s)
4. Combien de combinaisons possibles (question, 30 s)
5. Méiose et fécondation : deux étapes complémentaires (question, 35 s)
6. À retenir (explain, 25 s)

## Étape 1 : Pourquoi diviser ses cellules sans perdre de chromosomes

- « Dans un corps humain, chaque cellule possède 46 chromosomes, soit 23 paires : une paire vient du père, l'autre de la mère. »
  - titre d'étape : 1. Pourquoi diviser ses cellules sans perdre de chromosomes
  - texte : Une cellule humaine : **46 chromosomes**, soit **23 paires**.
  - figure f_cell (560×380) : vide, remplie ensuite
  - dessin group cel dans f_cell
- « Quand une cellule se divise pour faire un gamète, comme un spermatozoïde ou un ovule, il faut diviser ce nombre par deux. Sinon, à la fécondation, le nombre doublerait à chaque génération. »
  - texte : Gamète : **23 chromosomes** (haploïde, notée n).
  - mark sur t_half « 23 chromosomes »
- « La méiose est justement la division qui produit des cellules haploïdes, à partir d'une cellule diploïde à 2n chromosomes. »
  - formule : $$2n \rightarrow n \quad \text{(méiose)}$$
  - box sur f_def

## Étape 2 : Les étapes de la méiose

- « La méiose se fait en deux divisions successives. Avant elles, chaque chromosome a déjà copié son ADN, ce qui donne deux chromatides. »
  - titre d'étape : 2. Les étapes de la méiose
  - texte : Avant la méiose : chaque chromosome est **copié** (deux chromatides).
  - dessin line pere dans f_cell
  - dessin line mere dans f_cell
  - texte dans f_cell : père
  - texte dans f_cell : mère
- « Ces deux chromosomes forment une paire d'homologues : même taille, mêmes gènes, mais un seul vient du père et l'autre de la mère. »
  - circle sur pere
  - circle sur mere
  - texte : Une paire d'**homologues** : un chromosome du père, un de la mère.
- « Première division : chaque paire d'homologues se sépare. Chaque cellule fille reçoit donc un seul chromosome de chaque paire. »
  - dessin arrow sep1 dans f_cell
  - texte : Division 1 : les homologues se **séparent** (2n → n).
  - mark sur t_div1 « les homologues se séparent »
- « Deuxième division : les deux chromatides de chaque chromosome se séparent. Il n'y a pas de nouvelle copie d'ADN entre les deux divisions. »
  - texte : Division 2 : les **chromatides** se séparent (n → n).
  - strike : t_steps
- « Au final, une cellule à 2n chromosomes donne quatre cellules haploïdes, à n chromosomes chacune. »
  - formule : $$1 \text{ cellule } 2n \;\rightarrow\; 4 \text{ cellules } n$$
  - box sur f_bilan

Mot nouveau : **homologues** : Deux chromosomes de même taille et portant les mêmes gènes, l'un du père, l'autre de la mère.

## Étape 3 : Brassage intrachromosomique et interchromosomique

- « Passons au brassage : la méiose mélange les gènes de deux façons, à l'intérieur d'un chromosome puis entre les chromosomes. »
  - titre d'étape : 3. Brassage intrachromosomique et interchromosomique
  - texte : Brassage **interchromosomique** : chaque paire se répartit au hasard.
- « Prenons une deuxième paire, en vert. Dans la cellule, elle peut envoyer son chromosome paternel vers un pôle, et la première paire fait pareil, indépendamment. »
  - dessin line pere2 dans f_cell
  - dessin line mere2 dans f_cell
- « Le brassage intrachromosomique a lieu pendant la première division : deux chromatides d'une même paire peuvent échanger des morceaux. C'est le crossing-over. »
  - texte : **Crossing-over** : échange de morceaux entre chromatides homologues.
  - mark sur t_intra « Crossing-over »
  - dessin arrow cross1 dans f_cell
- « Règle à retenir : chaque paire d'homologues se sépare au hasard, indépendamment des autres paires. Le crossing-over, lui, mélange les gènes d'un même chromosome. »
  - texte : Chaque paire part **au hasard**, indépendamment des autres.
  - texte : On pourrait penser : deux gamètes d'un même père sont identiques.

**Question** (predire) : Deux gamètes produits par un même père sont-ils forcément identiques ?
  - 1. Oui, toujours identiques
  - 2. Non, ils peuvent différer
  - 3. Seulement si père = mère
- Réponse attendue : choix 2 : Non, ils peuvent différer
- Indice 1 : Pense au hasard de la répartition de chaque paire d'homologues.
- Solution :
  - « On pourrait penser que oui, mais ce n'est pas le cas : chaque paire part au hasard, donc les gamètes peuvent différer. »
    - strike : t_err
    - texte : **Non** : ils peuvent différer, car chaque paire se répartit au hasard.
    - box sur t_ans

## Étape 4 : Combien de combinaisons possibles

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Non, ils peuvent différer
- « Pour une paire d'homologues, il y a deux possibilités : le chromosome envoyé dans le gamète vient du père ou de la mère. »
  - titre d'étape : 4. Combien de combinaisons possibles
  - texte : Une paire : **2 choix** (père ou mère).
- « Comme chaque paire se répartit indépendamment des autres, on multiplie les choix d'une paire à l'autre. Deux choix pour la première, deux pour la deuxième, par exemple. »
  - formule : $$2 \times 2 \times 2 \times \cdots$$
  - dessin arrow choix2 dans f_cell
- « Chaque paire donne donc un facteur 2, et le nombre de facteurs égale le nombre de paires, soit 23 dans l'espèce humaine. »
  - formule : $$2^{n} \text{ avec } n = 23$$
  - mark sur f_puis

**Question** (calcul) : Combien de gamètes différents un humain peut-il produire par brassage interchromosomique seul ?
- Réponse attendue : 8.38861e+06 (± 0), calcul : `2^23`
- Indice 1 : Multiplie 2 par lui-même autant de fois qu'il y a de paires.
- Solution :
  - « On pourrait penser à 46, le nombre de chromosomes, mais ce n'est pas un nombre de combinaisons : chaque paire multiplie les choix. »
    - texte : On pourrait penser : 46 gamètes (un par chromosome).
    - strike : t_err2
    - formule : $$2^{23} = 8\,388\,608$$
    - box sur f_ans

## Étape 5 : Méiose et fécondation : deux étapes complémentaires

- « Du premier coup ! J'écris le résultat. »
  - formule : $$2^{23} = 8\,388\,608$$
- « Passons à la fécondation : un spermatozoïde et un ovule se rencontrent et fusionnent pour former une seule cellule. »
  - titre d'étape : 5. Méiose et fécondation : deux étapes complémentaires
  - texte : Fécondation : un **spermatozoïde** et un **ovule** fusionnent.
- « Chacun des deux gamètes apporte 23 chromosomes, comme on l'a vu avec la méiose. La cellule issue de leur fusion est appelée cellule-œuf. »

**Question** (qcm) : Après fécondation, combien de chromosomes possède la cellule-œuf ?
  - 1. 23 chromosomes
  - 2. 46 chromosomes
  - 3. 92 chromosomes
- Réponse attendue : choix 2 : 46 chromosomes
- Indice 1 : Compte les chromosomes apportés par chacun des deux gamètes.
- Solution :
  - « On pourrait penser que la cellule-œuf garde 23 chromosomes, comme un gamète. Mais elle reçoit ceux des deux gamètes : elle a donc deux lots. »
    - texte : On pourrait penser : la cellule-œuf garde 23 chromosomes.
    - strike : t_err5
    - formule : $$23 + 23 = 46$$
    - box sur f_fec

## Étape 6 : À retenir

- « Du premier coup ! J'écris la réponse. »
  - formule : $$23 + 23 = 46$$
- « Pour retenir la méiose, suis toujours la même méthode en quatre temps, dans cet ordre. »
  - titre d'étape : 6. À retenir
  - liste : Partir d'une cellule à **2n** chromosomes, avec chaque chromosome copié. ; Première division : séparer les **homologues**, donc 2n devient n. ; Deuxième division : séparer les **chromatides**, donc on obtient 4 cellules à n. ; Mélanger : chaque paire part au hasard, et le crossing-over mélange les gènes.
- « Cette méthode explique pourquoi les gamètes sont tous différents, alors qu'ils viennent d'un même individu. »
  - mark sur l_ret « chaque paire part au hasard »
- « Enfin, la fécondation rétablit le nombre 2n : deux gamètes à n chromosomes redonnent une cellule à 2n. »
  - formule : $$n + n = 2n$$
  - box sur f_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : tex beats[2]: 'f_def'.tex: unknown command \xrightarrow in '2n \\xrightarrow{\\text{méiose}} n'
- s4 · suite · invalide : schema: steps[3]{s4}.beats[1].say: etc_style: 'ainsi de suite' in 'Comme chaque paire se répartit indépendamment des autres, on': end the list, or say « par exemple » before it (never « etc. », « ainsi de suite »)

Retiré par le code :

- s3 : 'tri2' left out
- s4 : 'choix1' left out
- s5 : 'fus1' left out
- s5 : 'fus2' left out

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 3.7 min (plan), ≈ 4.1 min à la voix
- Coût : 0.0149 $
- Usage du tableau (signalé) : geste: 10 of 13 gestures aim at what the same beat just wrote
