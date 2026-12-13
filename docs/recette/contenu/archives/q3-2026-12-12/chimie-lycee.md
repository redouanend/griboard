# chimie-lycee : Le tableau d'avancement : x_max et le réactif limitant

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Comprendre ce qu'est l'avancement x ; Construire un tableau d'avancement ; Calculer x_max pour chaque réactif ; Identifier le réactif limitant

## Plan

1. L'idée : une recette de cuisine (explain, 40 s)
2. Construire le tableau (explain, 45 s)
3. Qu'est-ce que x_max ? (question, 45 s)
4. Le réactif limitant (question, 50 s)
5. Lire le résultat (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : L'idée : une recette de cuisine

- « Imagine une recette : deux œufs pour un gâteau, mais tu n'en as que trois. Tu ne peux pas faire plus que ce que tes ingrédients permettent. »
  - titre d'étape : 1. L'idée : une recette
  - texte : Une réaction se comporte comme une **recette** : on consomme les ingrédients pour former des produits.
  - figure fig_recette (560×300) : vide, remplie ensuite
  - dessin group bol dans fig_recette
- « Ici, l'avancement x mesure combien de « recettes » on a réalisées. Il part de zéro et augmente au fil de la réaction. »
  - formule : $$x = \text{nombre de fois que la réaction a eu lieu}$$
  - underline sur f_x

## Étape 2 : Construire le tableau

- « Pour suivre la réaction, on range toutes les quantités dans un tableau d'avancement : une ligne par étape, une colonne par espèce chimique. »
  - titre d'étape : 2. Construire le tableau
  - texte : **Tableau d'avancement** : une ligne par état, une colonne par espèce.
  - figure f_tab (799×316) : vide, remplie ensuite
  - dessin group tab_r0 dans f_tab
  - texte dans f_tab : état
  - texte dans f_tab : 2 H₂
  - texte dans f_tab : O₂
  - texte dans f_tab : 2 H₂O
  - dessin group tab_r1 dans f_tab
  - texte dans f_tab : initial
  - texte dans f_tab : 4
  - texte dans f_tab : 3
  - texte dans f_tab : 0
- « La première ligne est l'état initial, avant la réaction. Rien n'a encore réagi, donc l'avancement x vaut zéro. »
  - circle sur tab.r1c1
- « La deuxième ligne est l'état en cours : à chaque avancée x, on retire les quantités consommées et on ajoute les formées. »
  - dessin group tab_r2 dans f_tab
  - texte dans f_tab : en cours
  - texte dans f_tab : 4 − 2x
  - texte dans f_tab : 3 − x
  - texte dans f_tab : 2x
  - formule : $$−2x\;(\mathrm{H_2}),\quad -x\;(\mathrm{O_2}),\quad +2x\;(\mathrm{H_2O})$$
- « Les coefficients donnent ces chiffres : deux moles d'hydrogène sont consommées par x, une mole d'oxygène, et deux moles d'eau sont formées. »
  - underline sur f_rule
- « La troisième ligne est l'état final, celui où la réaction s'arrête. On la remplira bientôt avec le x maximal, que tu vas découvrir. »
  - dessin group tab_r3 dans f_tab
  - texte dans f_tab : final
  - texte dans f_tab : 4 − 2x_max
  - texte dans f_tab : 3 − x_max
  - texte dans f_tab : 2x_max
- « Le tableau est prêt : il relie chaque quantité à x. Retiens bien ce lien, il sert à chaque exercice de réaction. »
  - box sur f_rule

## Étape 3 : Qu'est-ce que x_max ?

- « Ouvrons la notion de x maximal. L'avancement x augmente tant que les ingrédients le permettent, et il s'arrête quand l'un d'eux est épuisé. »
  - titre d'étape : 3. Qu'est-ce que x_max ?
  - texte : **$x_{\text{max}}$** : la valeur de x au moment où un réactif est épuisé.
  - mark sur t_xmax « un réactif est épuisé »
- « Chaque avancée consomme donc les réactifs selon leurs coefficients. Regarde la ligne en cours : les quantités de H₂ et de O₂ diminuent avec x. »
  - circle sur tab_r2c1
  - circle sur tab_r2c2
- « Le coefficient 2 devant H₂ veut dire qu'une avancée retire deux moles de dihydrogène, pas une seule. »
  - texte : Chaque avancée : −2x de H₂ (coefficient 2).
  - underline sur t_rule_h2 « −2x de H₂ »
- « Au départ, il y a 4 moles de H₂. On regarde ce qui reste de H₂ après une avancée x égale à 1 mol. »
  - texte : Départ : 4 mol de H₂. Avancée : x = 1 mol.

**Question** (calcul) : Quand x vaut 1 mol, combien reste-t-il de dihydrogène H₂ ?
- Réponse attendue : 2 mol (± 0), calcul : `4 - 2 * 1`
- Indice 1 : Regarde le coefficient devant x dans la ligne de H₂ du tableau.
- Solution :
  - « On pourrait penser à trois, en ne retirant qu'une mole de H₂. Mais le 2 compte : une avancée en retire deux, donc il reste deux moles. »
    - texte : On pourrait penser : 4 − 1 = 3 mol
    - strike : t_err
    - formule : $$4 - 2 \times 1 = 2 \text{ mol}$$
    - box sur f_h2

## Étape 4 : Le réactif limitant

- « C'est bien ça : j'écris le résultat. »
  - formule : $$4 - 2 \times 1 = 2 \text{ mol}$$
- « Passons au réactif limitant : c'est celui qui s'épuise le premier, et qui fixe donc la valeur de x maximal. »
  - titre d'étape : 4. Le réactif limitant
  - texte : **Réactif limitant** : celui qui s'épuise le premier.
  - mark sur t_lim « celui qui s'épuise le premier »
- « Comparer les quantités de départ ne suffit pas, car chaque réactif est consommé à un rythme différent. Il faut tenir compte des coefficients. »
  - texte : Départ : 4 mol de H₂ et 3 mol de O₂.
  - circle sur tab_r1c1
  - circle sur tab_r1c2
- « Pour chaque réactif, on calcule l'avancée qu'il permettrait : sa quantité divisée par son coefficient dans l'équation. »
  - texte : Méthode : quantité ÷ coefficient, pour chaque réactif.
  - underline sur t_method « quantité ÷ coefficient »

**Question** (qcm) : Parmi H₂ et O₂, lequel est le réactif limitant ?
  - 1. H₂
  - 2. O₂
  - 3. aucun des deux
- Réponse attendue : choix 1 : H₂
- Indice 1 : Calcule la quantité divisée par le coefficient pour chacun des deux réactifs.
- Solution :
  - « On pourrait penser à O₂, car c'est la plus petite quantité : 3 mol contre 4. Mais le coefficient de H₂ est 2 : il en consomme deux fois plus par avancée. »
    - texte : On pourrait penser : O₂ (3 < 4)
    - strike : t_err2
    - formule : $$\frac{4}{2} = 2 \text{ mol}  \quad (\mathrm{H_2})$$
    - formule : $$\frac{3}{1} = 3 \text{ mol}  \quad (\mathrm{O_2})$$
    - formule : $$x_{\max} = 2 \text{ mol} : \mathrm{H_2} \text{ est le réactif limitant}$$
    - box sur f_lim

## Étape 5 : Lire le résultat

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** H₂
- « Revenons au tableau : la ligne finale s'écrit avec x_max, et on connaît maintenant sa valeur grâce au réactif limitant. »
  - titre d'étape : 5. Lire le résultat
  - circle sur tab_r3c1
  - texte : Ligne finale : on remplace $x_{\max}$ par sa valeur.
  - underline sur t_final « par sa valeur »
- « Le tableau relie chaque quantité à x : la case de H₂ vaut donc 4 moins deux fois x_max, avec x_max égal à deux moles. »
  - mark sur tab_r3c1 « 4 − 2x_max »

**Question** (completer) : Dans la case finale de H₂, combien reste-t-il de dihydrogène ?
- Réponse attendue : 0 mol (± 0), calcul : `4 - 2 * 2`
- Indice 1 : Remplace x_max par 2 mol dans la case 4 − 2x_max.
- Solution :
  - « On pourrait penser à deux moles, en oubliant le coefficient 2 devant x_max. Or ce coefficient retire deux fois x_max, soit quatre moles au total. »
    - texte : On pourrait penser : 2 mol (coefficient oublié)
    - strike : t_err3
    - formule : $$4 - 2 \times 2 = 0 \text{ mol}$$
    - box sur f_h2_fin

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$4 - 2 \times 2 = 0 \text{ mol}$$
- « Pour finir, voici la méthode à retenir. Elle sert à chaque réaction de ce type, quelle que soit la recette. »
  - titre d'étape : 6. À retenir
  - liste : Écrire le tableau d'avancement : état initial, en cours, final. ; Exprimer chaque quantité en fonction de x, avec les coefficients. ; Calculer quantité ÷ coefficient pour chaque réactif. ; Retenir le plus petit résultat : c'est $x_{\text{max}}$, et le réactif associé est limitant. ; Remplacer $x_{\text{max}}$ dans la ligne finale pour obtenir les quantités restantes.
- « Le réactif limitant est celui qui donne la plus petite valeur de quantité divisée par coefficient. Ce n'est pas forcément celui qui a la plus petite quantité de départ. »
  - mark sur l_retenir « plus petit résultat »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : column beats[2]: 'f_rule' is 196 px too wide for the text column (624 px)
- s5 · suite · invalide : schema: steps[4]{s5}.beats[0].do[3].text: 'on remplace $x_{max}$ par sa valeur' is not in the text (bold marks ** left out, spaces as written) ('t_final')
- s6 · suite · invalide : schema: steps[5]{s6}.beats[1].do[0].ids[0]: element 't_err2' only exists in the solution of step 's4' | schema: steps[5]{s6}.beats[1].do[1].text: 'la plus petite valeur' is not in the text (bold marks ** left out, spaces as written) ('l_retenir')
- s6 · s6:reprise_1_partielle · invalide : schema: steps[5]{s6}.beats[1].do[0].text: 'plus petite valeur' is not in the text (bold marks ** left out, spaces as written) ('l_retenir')

- Appels : 10, réparations : 4, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 4.1 min à la voix
- Coût : 0.0139 $
- Rythme et étiquettes : plan of 4.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 0 at most) ; reponse_avant: answer already on the board before s3 (tab_r2c1, tab_r3c1)
