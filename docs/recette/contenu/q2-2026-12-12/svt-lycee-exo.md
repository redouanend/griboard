# svt-lycee-exo : Gènes liés ou indépendants chez la drosophile ?

- **Énoncé** : Terminale. Chez la drosophile, on croise une lignée pure aux ailes longues et yeux rouges avec une lignée pure aux ailes vestigiales et yeux pourpres. Toute la F1 a des ailes longues et des yeux rouges. On croise ensuite une femelle F1 avec un mâle double récessif et on obtient 1 000 mouches : 410 ailes longues yeux rouges, 405 ailes vestigiales yeux pourpres, 92 ailes longues yeux pourpres, 93 ailes vestigiales yeux rouges. Les deux gènes sont-ils indépendants ou liés ? Expliquer les résultats.
- **Domaine / niveau demandé** : SVT, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

## Plan

1. Le problème (explain, 40 s)
2. Les deux parents et les gamètes (question, 50 s)
3. Les phénotypes les plus fréquents (question, 40 s)
4. Calculer les fréquences de recombinaison (question, 50 s)
5. Conclure : liés ou indépendants ? (explain, 40 s)

## Étape 1 : Le problème

- « Deux gènes, chacun avec deux allèles, et deux lignées pures. On cherche si ces deux gènes se transmettent indépendamment, ou s'ils restent associés. »
  - titre d'étape : 1. Le problème
  - texte : Drosophile : ailes **longues** ou **vestigiales**, yeux **rouges** ou **pourpres**. Question : gènes **indépendants** ou **liés** ?
  - texte : Données : F1 $\times$ double récessif, 1 000 descendants.
  - texte : **Cherché** : les gènes sont-ils liés ? Quelles fréquences de recombinaison ?
  - box sur t_cherche
- « Une lignée pure donne toujours le même phénotype, donc chaque parent a deux allèles identiques pour chaque gène. »
  - texte : Parent 1 (lignée pure) : ailes longues, yeux rouges. Parent 2 : ailes vestigiales, yeux pourpres.
- « La F1 a reçu un allèle de chaque parent pour chaque gène, elle est hétérozygote pour les deux gènes. Ce sont ses gamètes qui vont être testés dans le croisement qui suit, avec le double récessif. »
  - texte : F1 : hétérozygote pour les deux gènes.
  - mark sur t_f1 « hétérozygote pour les deux gènes »

## Étape 2 : Les deux parents et les gamètes

- « Reprenons la F1. Son chromosome venu du parent 1 porte les allèles longues et rouges, et celui venu du parent 2 porte les vestigiales et pourpres. »
  - titre d'étape : 2. Les deux parents et les gamètes
  - texte : Chaque chromosome de la F1 vient d'un parent :
  - formule : $$\frac{L\;R}{l\;r}$$
  - underline sur f_f1
- « Un gamète reçoit un seul chromosome de chaque paire, et il garde les allèles qu'il porte. Les gamètes qui gardent les allèles d'un même chromosome sont appelés parentaux. »
  - texte : **Gamètes parentaux** : ils gardent les allèles d'un même chromosome.
  - mark sur t_parental « gardent les allèles d'un même chromosome »
- « Ce qu'on sait : un chromosome porte L et R, l'autre porte l et r. À toi de jouer. »
  - texte : Rappel : L et R sur un chromosome ; l et r sur l'autre.

Mot nouveau : **gamète** : Cellule sexuelle, qui ne porte qu'un seul allèle par gène.

**Question** (qcm) : Parmi les gamètes de la F1, lesquels gardent les allèles des deux parents ?
  - 1. L et l seulement
  - 2. LR et lr
  - 3. Lr et lR seulement
- Réponse attendue : choix 2 : LR et lr
- Indice 1 : Un gamète parental reprend les allèles d'un même chromosome de la F1.
- Solution :
  - « On pourrait penser à Lr et lR, parce qu'ils sont nouveaux, mais ils mélangent les allèles des deux chromosomes. Les gamètes parentaux sont LR et lr. »
    - texte : Lr et lR : pas parentaux, ils sont nouveaux
    - circle sur t_tentant « Lr et lR »
    - formule : $$LR \text{ et } lr$$
    - box sur f_pa

## Étape 3 : Les phénotypes les plus fréquents

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** LR et lr
- « Regardons maintenant les effectifs des quatre types de mouches. Deux classes sont nettement plus nombreuses que les deux autres. »
  - titre d'étape : 3. Les phénotypes les plus fréquents
  - liste : ailes longues, yeux rouges : **410** ; ailes vestigiales, yeux pourpres : **405** ; ailes longues, yeux pourpres : 92 ; ailes vestigiales, yeux rouges : 93
  - circle sur l_eff « 410 »
  - circle sur l_eff « 405 »
- « Ces deux classes-là ressemblent aux parents de départ, alors que les deux autres ont des combinaisons nouvelles. Je garde cette remarque sous les yeux. »
  - texte : Les deux classes les plus nombreuses = les deux phénotypes parentaux.
  - mark sur t_remarque « les deux phénotypes parentaux »
- « Ce qu'on sait : les effectifs sont sur 1 000 mouches, et les classes les plus fréquentes sont celles qui gardent les allèles d'un même chromosome. À toi de jouer. »
  - texte : Rappel : 410 et 405 sont les effectifs les plus grands.

**Question** (calcul) : Combien de mouches, sur les 1 000, ont l'un de ces deux phénotypes les plus fréquents ?
- Réponse attendue : 815 (± 0), calcul : `410 + 405`
- Indice 1 : Additionne les effectifs des deux classes entourées.
- Solution :
  - « On pourrait penser à 410, parce que c'est le plus grand nombre, mais la question en demande deux. Il faut donc additionner 410 et 405. »
    - texte : 410 seul : il manque l'autre classe
    - circle sur t_tentant3 « 410 seul »
    - formule : $$410 + 405 = 815$$
    - formule : $$815 \text{ mouches sur } 1\,000 \; (81{,}5\ \%)$$
    - box sur f_res3

## Étape 4 : Calculer les fréquences de recombinaison

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 815
- « Il reste les deux petites classes du tableau. Ce sont des mouches qui ont un mélange d'allèles différent de celui des parents : on les appelle des recombinés. »
  - titre d'étape : 4. Calculer les fréquences de recombinaison
  - texte : Gamètes **recombinés** : mélange d'allèles nouveau, absent chez les parents.
  - mark sur t_reco « mélange d'allèles nouveau »
- « Le schéma montre les gamètes de la F1 : deux types parentaux, et deux types recombinés, qui naissent du même chromosome de la F1. »
  - figure f_schema (560×305) : vide, remplie ensuite
  - dessin group fl_b0_b dans f_schema
  - texte dans f_schema : Gamètes de la F1
  - dessin group fl_b1_b dans f_schema
  - texte dans f_schema : LR et lr : parentaux
  - dessin group fl_b2_b dans f_schema
  - texte dans f_schema : Lr et lR : recombinés
  - dessin arrow fl_a0 dans f_schema
  - dessin arrow fl_a1 dans f_schema
- « Dans le tableau, repère les classes qui ne ressemblent à aucun des deux parents. Leur effectif donne le nombre de recombinés. »
  - texte : Rappel : total = 1 000 mouches.
  - circle sur l_eff « 92 »
  - circle sur l_eff « 93 »
- « Ce qu'on sait : le total fait 1 000 mouches, et les recombinés sont dans les deux petites classes. À toi de jouer. »

**Question** (qcm) : Parmi les quatre classes du tableau, lesquelles sont recombinées ?
  - 1. 410 et 405
  - 2. 92 et 93
  - 3. 92 et 410
- Réponse attendue : choix 2 : 92 et 93
- Indice 1 : Les recombinés ne ressemblent à aucun parent : regarde les deux plus petites classes.
- Solution :
  - « On pourrait penser à 410 et 405, parce que ce sont les plus grands effectifs. Mais ce sont les classes parentales, pas les recombinées. »
    - texte : 410 et 405 : parentaux, pas recombinés
    - circle sur t_tent4 « 410 et 405 »
  - « Les recombinées sont donc 92 et 93 : 92 plus 93 fait 185 mouches. La fréquence vaut 185 sur 1 000, soit 18,5 %. »
    - formule : $$92 + 93 = 185$$
    - formule : $$f = \frac{185}{1\,000} \times 100 = 18{,}5\ \%$$
    - box sur f_rec

## Étape 5 : Conclure : liés ou indépendants ?

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** 92 et 93
- « Il reste à conclure. Si les deux gènes étaient indépendants, chaque type de gamète serait aussi fréquent, et les recombinés feraient environ la moitié des mouches. »
  - titre d'étape : 5. Conclure : liés ou indépendants ?
  - texte : **Indépendants** : environ 50 % de recombinés (chaque classe près de 250).
- « Ici, les recombinés ne représentent que 185 mouches sur 1 000. Les parentaux sont largement majoritaires, donc les gènes ne se séparent pas au hasard. »
  - figure f_bar (628×200) : vide, remplie ensuite
  - dessin rect bar_p dans f_bar
  - dessin rect bar_r dans f_bar
  - texte dans f_bar : 81,5 % parentaux
  - texte dans f_bar : 18,5 % recombinés
- « Quand deux gènes sont sur un même chromosome, ils restent souvent ensemble. Ils ne se recombinent que lors d'un crossing-over, donc avec une fréquence inférieure à 50 %. »
  - texte : **Idée clé :** fréquence de recombinaison < 50 % ⇒ gènes **liés**.
  - mark sur t_lies « gènes liés »
- « Donc les gènes sont liés, et leur distance est d'environ 18,5 centimorgans. Les deux classes les plus nombreuses montrent les allèles restés ensemble sur le même chromosome. »
  - formule : $$\text{Gènes liés} : \; f = 18{,}5\ \% \; (\approx 18{,}5\ \text{cM})$$
  - box sur f_res5
- « À retenir : des parentaux majoritaires et des recombinés minoritaires, sous les 50 %, veulent dire des gènes liés sur un même chromosome. »
  - titre d'étape : À retenir
  - texte : Recombinés < 50 % : gènes **liés** sur un même chromosome.
  - underline sur t_ret5 « gènes liés »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : length: step `s1` has 1 beat(s), solution included: a step of the plan has at least 2, 3 to 6 expected (one idea said in 3 to 6 sentences of 15 to 25 words, each beat showing something)
- s5 · suite · invalide : schema: steps[4]{s5}.beats[1].do[3].el{lbl_p}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[4]{s5}.beats[1].do[4].el{lbl_r}.at: a text in a figure needs `at`: near an element of the figure

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.7 min (plan), ≈ 4.2 min à la voix
- Coût : 0.0129 $
