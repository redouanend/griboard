# svt-lycee-exo : Liaison génétique chez la drosophile : indépendants ou liés ?

- **Énoncé** : Terminale. Chez la drosophile, on croise une lignée pure aux ailes longues et yeux rouges avec une lignée pure aux ailes vestigiales et yeux pourpres. Toute la F1 a des ailes longues et des yeux rouges. On croise ensuite une femelle F1 avec un mâle double récessif et on obtient 1 000 mouches : 410 ailes longues yeux rouges, 405 ailes vestigiales yeux pourpres, 92 ailes longues yeux pourpres, 93 ailes vestigiales yeux rouges. Les deux gènes sont-ils indépendants ou liés ? Expliquer les résultats.
- **Domaine / niveau demandé** : SVT, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Interpréter un test-cross à partir des effectifs ; Distinguer phénotypes parentaux et recombinés ; Calculer un taux de recombinaison ; Conclure sur l'indépendance ou la liaison des gènes

## Plan

1. Le problème (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Lire le test-cross (question, 45 s)
4. 1) Identifier les phénotypes parentaux et recombinés (question, 35 s)
5. 2) Calculer le taux de recombinaison (question, 40 s)
6. 3) Conclure : liés ou indépendants ? (question, 35 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « Une femelle hétérozygote pour les deux gènes est croisée avec un mâle double récessif. Lisons l'énoncé ensemble. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : F1 femelle $\frac{+}{+}\,\frac{+}{+}$ ... croisée avec un mâle double récessif, 1 000 descendants.
  - figure fig_cross (560×300) : vide, remplie ensuite
  - dessin group femelle dans fig_cross
  - dessin group male dans fig_cross
  - texte dans fig_cross : femelle F1 (ailes longues, yeux rouges)
  - texte dans fig_cross : mâle (ailes vestigiales, yeux pourpres)
- « Le test-cross donne 1 000 descendants. Il y a quatre classes de phénotypes, de tailles très différentes. »
  - liste : 410 ailes longues, yeux rouges ; 405 ailes vestigiales, yeux pourpres ; 92 ailes longues, yeux pourpres ; 93 ailes vestigiales, yeux rouges

## Étape 2 : À ton avis, on fait quoi ?

- « Reprenons les quatre classes au tableau. Chacune correspond à une combinaison d'ailes et de couleur des yeux. »
- « Si les deux gènes sont indépendants, chaque combinaison de phénotypes a la même chance d'apparaître. »
  - texte : **Indépendants** : chaque combinaison a la même chance.
  - mark sur t_rule « la même chance »
- « Il reste à décider comment comparer. »
  - texte : Total : 1 000 mouches, 4 classes.
- « Tu as les quatre effectifs observés et la règle de l'indépendance. Choisis la démarche qui exploite les quatre classes. »

**Question** (methode) : À ton avis, on fait quoi ?
  - 1. Regarder un seul gène
  - 2. Comparer chaque classe à 250
  - 3. Comparer 410 et 405
- Réponse attendue : choix 2 : Comparer chaque classe à 250
- Indice 1 : Un seul gène ne dit rien sur ce qui se passe avec l'autre gène.
- Solution :
  - « On pourrait penser à regarder un seul gène, mais un seul gène ne dit rien sur la liaison, qui concerne les deux. »
    - texte : On pourrait penser à regarder un seul gène.
    - strike : t_err
  - « La bonne démarche : si les gènes sont indépendants, chaque classe devrait avoir 1 000 divisé par 4 mouches. On compare chaque effectif observé à cette valeur attendue. »
    - texte : **Méthode** : comparer chaque effectif observé à l'effectif attendu si les gènes sont indépendants.
    - mark sur t_method « l'effectif attendu si les gènes sont indépendants »

## Étape 3 : Lire le test-cross

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Comparer chaque classe à 250
- « Gardons la règle de tout à l'heure, et appliquons-la aux quatre classes de mouches. »
  - texte : **Effectif attendu** par classe, si les gènes sont indépendants : …
- « Les 1 000 mouches sont réparties entre les quatre classes, et chacune a la même chance. »
- « Une répartition égale découpe le total en parts égales, une part par classe. »
  - mark sur t_attendu « Effectif attendu »

Mot nouveau : **effectif attendu** : Nombre d'individus qu'on prévoit dans une classe si la règle testée est vraie.

**Question** (calcul) : Combien de mouches attend-on dans chaque classe si les gènes sont indépendants ?
- Réponse attendue : 250 (± 0), calcul : `N / 4`
- Indice 1 : Il y a quatre classes et 1 000 mouches au total.
- Solution :
  - « On pourrait penser à diviser par deux, pour 500 mouches. Mais il y a quatre classes, pas deux. »
    - texte : On pourrait penser à diviser par deux : 500.
    - strike : t_err2
  - « Chaque classe reçoit donc 1 000 divisé par 4 mouches, soit 250. »
    - formule : $$E = \frac{1\,000}{4} = 250 \text{ mouches}$$
    - box sur f_att

## Étape 4 : 1) Identifier les phénotypes parentaux et recombinés

- « C'est bien ça : j'écris le résultat. »
  - formule : $$E = \frac{1\,000}{4} = 250 \text{ mouches}$$
- « Reprenons la liste des quatre classes. Chaque ligne associe une forme des ailes à une couleur des yeux. »
  - circle sur l_eff « 410 ailes longues, yeux rouges »
- « Les parents d'origine ont chacun une association : longues et rouges d'un côté, vestigiales et pourpres de l'autre. »
  - texte : **Parentaux** : ailes longues-yeux rouges, ou vestigiales-yeux pourpres.
  - mark sur t_parents « Parentaux »
- « Une classe recombinée, elle, mélange les deux caractères, ailes d'un parent et yeux de l'autre. »
  - texte : **Recombinés** : ailes longues-yeux pourpres, ou vestigiales-yeux rouges.

**Question** (qcm) : Quelles sont les deux classes parentales ?
  - 1. les deux plus nombreuses
  - 2. les deux moins nombreuses
  - 3. une de chaque taille
- Réponse attendue : choix 1 : les deux plus nombreuses
- Indice 1 : Compare les effectifs des quatre lignes avec les associations que tu viens de lire.
- Solution :
  - « On pourrait penser que les parentaux sont les moins nombreux, mais ce serait l'inverse : ils gardent les associations des parents, donc ils sont majoritaires. »
    - texte : On pourrait penser : les parentaux sont les moins nombreux.
    - strike : t_err3
  - « Les parentaux sont donc les deux classes les plus nombreuses : 410 et 405 mouches. »
    - texte : Parentaux : 410 et 405 mouches, les deux plus nombreuses.
    - box sur t_res3

## Étape 5 : 2) Calculer le taux de recombinaison

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** les deux plus nombreuses
- « Reprenons les deux classes recombinées, celles qui mélangent les deux caractères. »
  - texte : Recombinés : **92** + **93** mouches.
  - mark sur t_recomb_eff « 92 »
- « Le taux de recombinaison est la part des recombinés dans le total des descendants. »
  - formule : $$\text{taux} = \frac{\text{recombinés}}{\text{total}} \times 100$$
- « Le total, lui, est donné par l'énoncé : 1 000 mouches. »
  - texte : Total : $N = 1\,000$ mouches.

**Question** (calcul) : Quel est le taux de recombinaison, en pourcentage ?
- Réponse attendue : 18.5 % (± 0.4), calcul : `(92 + 93) / N * 100`
- Indice 1 : Additionne d'abord les deux classes recombinées, puis divise par le total.
- Solution :
  - « On pourrait penser à prendre seulement la classe 92, mais les deux classes recombinées comptent ensemble. »
    - texte : On pourrait penser : seulement 92 mouches.
    - strike : t_err4
  - « Recombinés : 92 + 93 = 185 mouches, puis 185 divisé par 1 000, soit 18,5 %. »
    - formule : $$\text{taux} = \frac{185}{1\,000} \times 100 = 18{,}5\ \%$$
    - box sur f_taux_res

## Étape 6 : 3) Conclure : liés ou indépendants ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\text{taux} = \frac{185}{1\,000} \times 100 = 18{,}5\ \%$$
- « Si les gènes sont indépendants, la moitié des descendants sont recombinés, donc 500 mouches sur 1 000. »
  - texte : **Indépendants** : recombinés attendus = 50 %, soit 500 mouches.
- « Nous, nous avons observé 185 recombinés, soit 18,5 %. Cet écart est grand, il ne peut pas venir du hasard seul. »
  - mark sur t_indep « 50 % »
- « Regarde bien les deux nombres côte à côte, 50 % attendus contre 18,5 % observés. »
  - texte : Attendu : 50 %. Observé : 18,5 %.

**Question** (qcm) : Les deux gènes sont-ils indépendants ou liés ?
  - 1. indépendants
  - 2. liés
  - 3. on ne peut pas savoir
- Réponse attendue : choix 2 : liés
- Indice 1 : Compare le pourcentage observé de recombinés à celui attendu si les gènes sont indépendants.
- Solution :
  - « On pourrait penser que, puisque les quatre classes existent, les gènes sont indépendants. Mais les classes existent dans les deux cas : ce qui compte, c'est l'écart aux effectifs attendus. »
    - texte : On pourrait penser : les quatre classes existent, donc indépendants.
    - strike : t_err5
  - « Les recombinés sont 18,5 % au lieu de 50 %, donc les gènes sont liés : ils ont tendance à rester ensemble lors de la méiose. »
    - texte : **Conclusion** : gènes **liés**, car 18,5 % de recombinés, et non 50 %.
    - box sur t_concl

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** liés
- « Retiens la méthode, elle sert pour tout test-cross. Elle tient en quatre gestes simples. »
  - titre d'étape : 6. À retenir
- « D'abord, repère les deux classes parentales : ce sont les plus nombreuses, car elles gardent les associations des parents. »
  - liste : Repérer les parentaux : les deux classes les plus nombreuses. ; Repérer les recombinés : les deux autres classes. ; Calculer le taux : recombinés divisés par le total, puis multiplier par 100. ; Comparer au cas indépendant : 50 % de recombinés attendus.
- « Si le taux est nettement inférieur à 50 %, les gènes sont liés. »
  - mark sur l_ret « Comparer au cas indépendant »

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : schema: steps[5]{s5}.beats[1].do[0].id: element 'f_taux_res' only exists in the solution of step 's4'
- s6 · suite · invalide : schema: steps[6]{s6}.beats[2].do[0].text: 'nettement inférieur à 50 %' is not in the text (bold marks ** left out, spaces as written) ('l_ret')

Retiré par le code :

- s2_m : 't_cls' left out
- s2_m : sentence cut: 'Le test-cross nous donne donc le nombre total de mouches et le nombre de classes.'
- s2 : 't_donnees2' left out

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 4.6 min à la voix
- Coût : 0.0170 $
- Rythme et étiquettes : lesson ≈ 4.1 min of voice (target 3 to 4 min for moyen) ; plan of 4.4 min (target 3 to 4 min)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 0 at most) ; geste: 8 of 12 gestures aim at what the same beat just wrote ; objet: step `s2_m` takes `fig_cross` up by no new drawing (`in`); objet: step `s2` takes `fig_cross` up by no new drawing (`in`)
