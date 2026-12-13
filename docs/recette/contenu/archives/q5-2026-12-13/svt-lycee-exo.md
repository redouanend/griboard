# svt-lycee-exo : Liaison génétique chez la drosophile : indépendants ou liés ?

- **Énoncé** : Terminale. Chez la drosophile, on croise une lignée pure aux ailes longues et yeux rouges avec une lignée pure aux ailes vestigiales et yeux pourpres. Toute la F1 a des ailes longues et des yeux rouges. On croise ensuite une femelle F1 avec un mâle double récessif et on obtient 1 000 mouches : 410 ailes longues yeux rouges, 405 ailes vestigiales yeux pourpres, 92 ailes longues yeux pourpres, 93 ailes vestigiales yeux rouges. Les deux gènes sont-ils indépendants ou liés ? Expliquer les résultats.
- **Domaine / niveau demandé** : SVT, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier les phénotypes parentaux et recombinés ; Calculer la fréquence des recombinés ; Conclure sur l'indépendance ou la liaison des gènes

## Plan

1. Le problème (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Quels sont les parentaux ? (question, 45 s)
4. Quelle est la fréquence des recombinés ? (question, 50 s)
5. Indépendance ou liaison ? (question, 45 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le problème

- « Une femelle hétérozygote croisée avec un mâle double récessif : on lit directement dans ses descendants les gamètes qu'elle a produits. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : F1 femelle × mâle double récessif ; 1 000 descendants.
- « Quatre classes apparaissent : deux très nombreuses, deux très peu nombreuses. Ce sont les gamètes produits par la femelle. »
  - liste : ailes longues, yeux rouges : 410 ; ailes vestigiales, yeux pourpres : 405 ; ailes longues, yeux pourpres : 92 ; ailes vestigiales, yeux rouges : 93
- « Pour savoir si les gènes sont liés, il faut distinguer les phénotypes parentaux, ceux de la F1, des recombinés, nés d'un échange entre les deux gènes. »
  - circle sur l_classes « 92 »
  - circle sur l_classes « 93 »

## Étape 2 : À ton avis, on fait quoi ?

- « Reprenons la liste. Chaque ligne est un type de gamète produit par la femelle, et elles ne pèsent pas toutes pareil dans le total. »
  - circle sur l_classes « 410 »
  - texte : **Parentaux** : même combinaison que la F1. **Recombinés** : combinaison nouvelle.
- « Une combinaison nouvelle ne peut venir que d'un échange entre les deux gènes, pendant la méiose. Cet échange concerne seulement une partie des gamètes. »
  - texte : Recombinés = gamètes nés d'un échange.
- « Il faut donc savoir quelles classes sont parentales, puis compter les autres. Les quatre effectifs ajoutés donnent bien les 1 000 mouches. »
  - texte : 410 + 405 + 92 + 93 = 1 000

**Question** (methode) : Pour savoir si les gènes sont liés, quelle démarche suit-on ?
  - 1. Diviser 1000 par 4
  - 2. Trouver les parentaux
  - 3. Calculer 410 / 1000
- Réponse attendue : choix 2 : Trouver les parentaux
- Indice 1 : Pense à ce qui distingue une combinaison parentale d'une recombinée.
- Solution :
  - « On pourrait penser à diviser 1 000 par quatre. Mais les effectifs ne sont pas égaux : cette idée ne tient pas. »
    - texte : Diviser 1 000 par 4 : idée fausse, les effectifs sont inégaux.
    - strike : t_err
  - « La bonne démarche : repérer les classes parentales, puis compter les recombinés pour en tirer une fréquence. »
    - texte : **Méthode** : repérer les parentaux, puis compter les recombinés.
    - mark sur t_method « repérer les parentaux »

## Étape 3 : Quels sont les parentaux ?

- « Du premier coup, c'est ça. »
- « Les lignées pures de départ donnent deux combinaisons de caractères. La F1 les a réunies, et ce sont ces deux combinaisons qu'on cherche dans la liste. »
  - texte : Lignée 1 : ailes longues, yeux rouges
  - texte : Lignée 2 : ailes vestigiales, yeux pourpres
- « Un gamète parental garde la combinaison d'une lignée pure. Un gamète recombiné mélange les caractères autrement. »
  - texte : Parental = combinaison d'une lignée pure. Recombiné = combinaison nouvelle.
- « Il faut donc reconnaître, dans les quatre lignes du tableau, celles qui reprennent exactement ces deux combinaisons. »
  - circle sur l_classes « ailes longues, yeux rouges »
  - underline sur l_classes « ailes vestigiales, yeux pourpres »

**Question** (qcm) : Quelles sont les classes parentales ?
  - 1. Longues rouges et vestigiales pourpres
  - 2. Longues pourpres et vestigiales rouges
  - 3. Les deux plus petites classes
- Réponse attendue : choix 1 : Longues rouges et vestigiales pourpres
- Indice 1 : Compare chaque ligne du tableau aux deux lignées pures de départ.
- Solution :
  - « On pourrait penser que les deux plus petites classes sont les parentaux. Ce n'est pas le cas : l'effectif ne dit pas d'où vient la combinaison. »
    - texte : Les deux petites classes sont parentales : idée fausse, c'est la combinaison qui compte.
    - strike : t_err2
  - « Les parentaux sont donc les deux classes très nombreuses : ailes longues yeux rouges, et ailes vestigiales yeux pourpres. »
    - texte : Parentaux : ailes longues yeux rouges (410) et ailes vestigiales yeux pourpres (405).
    - box sur t_par

## Étape 4 : Quelle est la fréquence des recombinés ?

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Longues rouges et vestigiales pourpres
- « Les recombinés sont les deux classes restantes, celles qui ne reprennent pas les combinaisons des lignées pures. »
  - underline sur t_m3 « 92 + 93 »
  - texte : Recombinés : 92 + 93 mouches.
- « Une fréquence se calcule comme une part du total : on divise l'effectif concerné par l'effectif total, puis on multiplie par cent pour l'écrire en pourcentage. »
  - texte : Fréquence = effectif concerné / effectif total × 100
- « L'effectif total est celui de la femelle croisée : mille mouches au total, toutes classes confondues. »
  - texte : Total = 1 000 mouches.

**Question** (calcul) : Quelle est la fréquence des recombinés, en pourcentage ?
- Réponse attendue : 18.5 % (± 0.4), calcul : `R / N * 100`
- Indice 1 : Additionne d'abord les deux effectifs recombinés, puis divise par le total.
- Solution :
  - « On pourrait penser que 92 seul suffit, mais il faut compter les deux classes recombinées ensemble. »
    - texte : Prendre seulement 92 mouches : incomplet, il manque la classe 93.
    - strike : t_err3
  - « On additionne donc les deux classes, on divise par mille, puis on multiplie par cent. »
    - formule : $$f = \frac{92 + 93}{1000} \times 100 = \frac{185}{1000} \times 100 = 18{,}5\ \%$$
    - box sur f_freq

## Étape 5 : Indépendance ou liaison ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$f = \frac{92 + 93}{1000} \times 100 = \frac{185}{1000} \times 100 = 18{,}5\ \%$$
- « Deux gènes sont indépendants si, à la méiose, ils se séparent au hasard : chaque combinaison de gamètes a alors la même chance. »
  - texte : Indépendants : 4 classes de gamètes, 25 % chacune.
- « Si les gènes sont liés, ils restent ensemble sur le même chromosome. Les recombinés sont alors plus rares, bien moins de la moitié du total. »
  - texte : Liés : recombinés nettement moins de 50 %.
- « Ces deux repères suffisent pour trancher, à partir de la fréquence trouvée à l'étape précédente. »

**Question** (predire) : D'après la fréquence des recombinés, les gènes sont-ils indépendants ou liés ?
  - 1. Indépendants
  - 2. Liés
- Réponse attendue : choix 2 : Liés
- Indice 1 : Compare la fréquence des recombinés à 25 %, la valeur attendue si les gènes sont indépendants.
- Solution :
  - « On pourrait penser que 18,5 % est proche de 25 %, donc indépendants. Mais sur 1 000 mouches, cet écart est trop grand pour être dû au hasard. »
    - texte : 18,5 % ≈ 25 %, donc indépendants : idée fausse, l'écart est net.
    - strike : t_err4
  - « Comme 18,5 % est nettement inférieur à 25 %, les recombinés sont rares : les gènes sont donc liés. »
    - texte : Conclusion : 18,5 % < 25 %, les gènes sont liés.
    - box sur t_concl

## Étape 6 : À retenir

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Liés
- « Voici la méthode à garder pour tout croisement de test sur deux gènes. Elle tient en quatre gestes, dans cet ordre. »
  - titre d'étape : 5. À retenir
  - liste : Repérer les parentaux : les classes qui reprennent les lignées pures. ; Compter les recombinés : les classes restantes, additionnées. ; Calculer la fréquence : recombinés divisés par le total, puis fois 100. ; Comparer à 25 % : nettement moins, les gènes sont liés ; environ 25 %, ils sont indépendants.
- « Le dernier geste est celui qui tranche : on compare la fréquence des recombinés à la valeur attendue pour des gènes indépendants. »
  - mark sur l_retenir « Comparer à 25 % »

## Contrôles et coût

Aucun refus.

- Appels : 6, réparations : 0, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0120 $
- Rythme et étiquettes : plan of 4.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (0 figure(s), back in 0 at most)
