# chimie-sup : pH d'une solution d'acide éthanoïque à 0,10 mol/L

- **Énoncé** : L1 chimie : calculer le pH d'une solution d'acide éthanoïque à 0,10 mol/L (pKa = 4,8). Justifier les approximations faites et les vérifier.
- **Domaine / niveau demandé** : Chimie, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier l'équilibre acido-basique et écrire la réaction avec l'eau ; Construire le tableau d'avancement et exprimer Ka ; Poser l'équation du second degré et la résoudre ; Vérifier les approximations (pH, taux d'avancement)

## Plan

1. Le problème (explain, 35 s)
2. La réaction avec l'eau (question, 40 s)
3. Tableau d'avancement et Ka (question, 45 s)
4. Approximation ou équation complète ? (question, 40 s)
5. Calcul du pH (question, 40 s)
6. Vérifier les approximations (question, 40 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « On te donne une solution d'acide éthanoïque à zéro virgule dix mol par litre, dont le pKa vaut quatre virgule huit. Il faut calculer son pH et vérifier nos approximations. »
  - titre d'étape : 1. Le problème
  - texte : **Données** : $C = 0{,}10$ mol/L, $pK_a = 4{,}8$ (donc $K_a = 10^{-4{,}8}$).
  - texte : **Cherché** : le $pH$ de la solution, puis la validité des approximations.
  - box sur t_cherche
- « Le pKa est le cologarithme de Ka : on passe de l'un à l'autre par une puissance de dix. C'est ce qui relie la donnée au calcul. »
  - formule : $$pK_a = -\log K_a$$
  - formule : $$K_a = 10^{-pK_a} = 10^{-4{,}8} \approx 1{,}6\times10^{-5}$$
  - underline sur f_ka2

## Étape 2 : La réaction avec l'eau

- « Deuxième partie : l'acide éthanoïque est dissous dans l'eau, donc il réagit avec elle. Un acide, c'est une espèce qui cède un proton. »
  - titre d'étape : 2. La réaction avec l'eau
  - texte : **Idée clé :** un acide cède un proton H⁺ à l'eau.
  - mark sur t_idee « cède un proton H⁺ »
- « Écrivons la réaction. L'acide, CH₃COOH, cède son proton ; il reste l'ion éthanoate, CH₃COO⁻. Il manque l'espèce formée par l'eau. »
  - formule : $$\mathrm{CH_3COOH} + \mathrm{H_2O} \Leftrightarrow \mathrm{CH_3COO^-} + \ldots$$
  - circle sur f_rea
- « Les deux flèches indiquent un équilibre : la réaction se fait dans les deux sens. L'eau joue ici le rôle inverse de l'acide. »
  - underline sur f_rea
- « Pour bien écrire la réaction, regarde ce que l'eau fait du proton qu'elle reçoit. À toi de jouer. »
  - texte : L'eau reçoit le proton cédé par l'acide.

Mot nouveau : **proton** : Petite particule positive H⁺ ; un acide la cède à une autre espèce.

**Question** (qcm) : Quand l'eau capte le proton cédé par l'acide, quelle espèce se forme à la place des … ?
  - 1. OH⁻
  - 2. H₃O⁺
  - 3. H₂
- Réponse attendue : choix 2 : H₃O⁺
- Indice 1 : L'eau qui gagne un proton devient une espèce chargée positivement.
- Solution :
  - « On pourrait penser à OH⁻, parce que l'eau le contient. Mais ici c'est l'eau qui capte le proton : elle devient H₃O⁺, l'ion oxonium. »
    - texte : Piège : OH⁻ n'est pas formé, car l'eau capte le proton.
    - circle sur t_tente
  - « La réaction complète s'écrit donc avec H₃O⁺ à droite. Le proton est transféré de l'acide à l'eau. »
    - strike : f_rea
    - formule : $$\mathrm{CH_3COOH} + \mathrm{H_2O} \Leftrightarrow \mathrm{CH_3COO^-} + \mathrm{H_3O^+}$$

## Étape 3 : Tableau d'avancement et Ka

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** H₃O⁺
- « Pour suivre la réaction, on dresse un tableau d'avancement. Il compare l'état initial, avant la réaction, et l'état final, quand l'équilibre est atteint. »
  - titre d'étape : 3. Tableau d'avancement et Ka
  - texte : **Idée clé :** on note $x$ la quantité d'acide transformée, appelée avancement.
  - mark sur t_av « on note $x$ la quantité d'acide transformée »
- « Au départ, il n'y a ni ion éthanoate ni ion oxonium. L'eau est en excès, donc sa quantité ne change pas de façon notable. »
  - figure f_tab (683×260) : vide, remplie ensuite
  - dessin group tab_r0 dans f_tab
  - texte dans f_tab : CH₃COOH
  - texte dans f_tab : H₂O
  - texte dans f_tab : CH₃COO⁻
  - texte dans f_tab : H₃O⁺
  - dessin group tab_r1 dans f_tab
  - texte dans f_tab : État initial
  - texte dans f_tab : C
  - texte dans f_tab : excès
  - texte dans f_tab : 0
  - texte dans f_tab : 0
  - dessin group tab_r2 dans f_tab
  - texte dans f_tab : État final
  - texte dans f_tab : C − x
  - texte dans f_tab : excès
  - texte dans f_tab : …
  - texte dans f_tab : …
- « À l'état final, l'acide restant vaut C moins x. Il reste à compléter la case de l'ion éthanoate, dans la ligne de l'état final. »
  - circle sur tab.r2c3
- « Tu as tous les éléments : l'acide restant est C moins x, et l'ion éthanoate se forme à chaque fois qu'une molécule d'acide réagit. À toi de jouer. »

**Question** (completer) : À l'état final, quelle expression faut-il écrire dans la case de CH₃COO⁻ ?
- Réponse attendue : critères : x
- Indice 1 : Chaque molécule d'acide transformée donne un ion éthanoate.
- Solution :
  - « On pourrait penser à C, parce que la solution contient C mol/L au départ. Mais à l'état final, l'ion éthanoate vient de la transformation : il vaut x. »
    - circle sur tab.r2c3
    - texte : Piège : C est la valeur au départ, pas à l'état final.
  - « La case vaut donc x. On peut alors écrire la constante d'acidité, qui ne dépend que des concentrations à l'équilibre. »
    - formule : $$K_a = \frac{x^2}{C - x}$$
    - box sur f_ka_x
    - tick sur f_ka_x

## Étape 4 : Approximation ou équation complète ?

- « Quatrième partie : faut-il résoudre l'équation complète, ou peut-on la simplifier ? Tout dépend de la taille de x par rapport à C. »
  - titre d'étape : 4. Approximation ou équation complète ?
  - texte : **Idée clé :** si x est très petit devant C, on peut simplifier le calcul.
  - mark sur t_app « si x est très petit devant C »
- « L'acide éthanoïque est un acide faible : très peu de molécules réagissent. Donc x reste petit devant C, et l'équation de Ka s'écrit plus simplement. »
  - formule : $$K_a = \frac{x^2}{C - x}$$
  - circle sur f_eq
- « Regarde le dénominateur : si l'on enlève très peu à C, le résultat reste presque celui de C. C'est ce qui permet de simplifier. »
  - formule : $$C - x \approx \ldots$$
  - underline sur f_simp
- « Tu as tout ce qu'il faut au tableau : x est petit devant C. À toi de jouer, en t'appuyant sur cette idée. »

**Question** (predire) : Si x est très petit devant C, à quoi est égal C − x ?
  - 1. C
  - 2. 0
  - 3. 2C
- Réponse attendue : choix 1 : C
- Indice 1 : Si on enlève presque rien à C, que reste-t-il ?
- Solution :
  - « On pourrait penser à 0, parce que l'acide disparaît. Mais x est petit : on n'enlève presque rien, donc C − x reste proche de C. »
    - circle sur f_simp
    - texte : Piège : x n'est pas égal à C, il reste très petit devant lui.
  - « Le dénominateur devient C, et l'équation se simplifie. On obtient une formule directe pour x, qu'il faudra vérifier ensuite. »
    - strike : f_simp
    - formule : $$K_a \approx \frac{x^2}{C}$$
    - box sur f_app
    - tick sur f_app

## Étape 5 : Calcul du pH

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** C
- « Cinquième partie : on connaît presque tout. Le pH mesure la quantité d'ions oxonium, donc on part de la concentration en H₃O⁺ pour l'obtenir. »
  - titre d'étape : 5. Calcul du pH
  - texte : **Idée clé :** le pH se calcule à partir de $[\mathrm{H_3O^+}]$.
  - mark sur t_ph « à partir de $[\mathrm{H_3O^+}]$ »
- « À l'équilibre, la concentration en H₃O⁺ vaut x. Avec l'approximation, x² égale Ka fois C, donc x s'exprime directement. »
  - formule : $$x = \sqrt{K_a\,C}$$
  - underline sur f_x
- « On remplace Ka et C par leurs valeurs. Dix puissance moins quatre virgule huit fois dix puissance moins un se simplifie en dix puissance moins cinq virgule huit. »
  - formule : $$x = \sqrt{10^{-4{,}8}\times 10^{-1}} = \sqrt{10^{-5{,}8}}$$
- « La racine carrée divise l'exposant par deux : x vaut dix puissance moins deux virgule neuf, soit environ un virgule trois millimole par litre. »
  - formule : $$x = 10^{-2{,}9} \approx 1{,}3\times10^{-3}\ \text{mol/L}$$
  - box sur f_x_res
- « Il reste à passer de x au pH, qui est l'opposé du logarithme de x. Tu as tout ce qu'il faut au tableau. À toi de jouer. »
  - formule : $$\mathrm{pH} = -\log x$$
  - circle sur f_ph_def

**Question** (calcul) : Avec $x = 10^{-2{,}9}$, quelle valeur de pH trouve-t-on ?
- Réponse attendue : 2.9 (± 0.05), calcul : `(pKa - log10(C)) / 2`
- Indice 1 : Le pH est l'opposé du logarithme de x : prends l'exposant de la puissance de dix.
- Solution :
  - « On pourrait penser à diviser simplement le pKa par deux, ce qui donne 2,4. Mais le pH vient bien de x, qui tient compte de C : on obtient 2,9. »
    - circle sur f_ph_def
    - texte : Piège : diviser le pKa par deux oublie la concentration C.
  - « Donc le pH vaut deux virgule neuf, ce qui est acide. On vérifiera cette valeur à la dernière partie. »
    - formule : $$\mathrm{pH} = -\log(10^{-2{,}9}) = 2{,}9$$
    - box sur f_ph_res
    - tick sur f_ph_res

## Étape 6 : Vérifier les approximations

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 2,9
- « Dernière partie : on vérifie nos approximations. Sans contrôle, on ne sait pas si la formule simplifiée est acceptable. »
  - titre d'étape : 6. Vérifier les approximations
  - texte : **Idée clé :** une approximation se contrôle après coup, avec un rapport petit.
  - mark sur t_verif « se contrôle après coup »
- « On a supposé que x est petit devant C. Pour le vérifier, il faut comparer x à C, car c'est ce rapport qui décide si l'on a bien enlevé très peu. »
  - texte : **Méthode :** comparer x à C, puis décider si le rapport est petit.
  - underline sur t_crit « comparer x à C »
- « Tu as x et C au tableau, avec leurs valeurs. À toi de jouer. »
  - formule : $$\frac{x}{C} = \ldots$$
  - circle sur f_rapport

**Question** (predire) : Quel rapport faut-il calculer entre x et C pour tester l'approximation ?
  - 1. x / C
  - 2. C / x
  - 3. x − C
- Réponse attendue : choix 1 : x / C
- Indice 1 : On veut savoir quelle part de C est enlevée par x.
- Solution :
  - « On pourrait penser à C / x, parce que c'est aussi un rapport entre les deux. Mais ce rapport serait grand : c'est la part de x dans C qui compte. »
    - circle sur f_rapport
    - texte : Piège : C / x vaut environ 80, il faut x / C.
  - « Avec x égal à 1,3 millimole par litre et C égal à 0,10 mole par litre, le rapport vaut environ 1,3 %. C'est bien inférieur à 5 %, donc l'approximation est valable. »
    - strike : t_tente5
    - formule : $$\frac{x}{C} = \frac{1{,}3\times10^{-3}}{0{,}10} \approx 1{,}3\ \%\ < 5\ \%$$
    - box sur f_valid
    - tick sur f_valid

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** x / C
- « Pour finir, retenons la méthode. Elle servira pour tout acide faible dissous dans l'eau. »
  - titre d'étape : 7. À retenir
  - texte : **À retenir :** pour un acide faible, on suit toujours la même méthode.
- « D'abord, écrire la réaction avec l'eau. Ensuite, dresser le tableau d'avancement, puis écrire Ka en fonction de x. »
  - liste : Écrire la réaction avec l'eau, et repérer H₃O⁺. ; Dresser le tableau d'avancement, puis écrire $K_a = \frac{x^2}{C - x}$. ; Si x est petit devant C, simplifier en $K_a \approx \frac{x^2}{C}$. ; Calculer x, puis le pH, et vérifier $\frac{x}{C} < 5\ \%$.
  - underline sur l_ret « vérifier $\frac{x}{C} < 5\ \%$ »
- « Sur une échelle de pH, la solution se place à deux virgule neuf : elle est nettement acide. »
  - figure f_ph_echelle (560×200) : vide, remplie ensuite
  - dessin arrow echelle dans f_ph_echelle
  - dessin point ph_pt dans f_ph_echelle
  - texte dans f_ph_echelle : pH = 2,9
- « Retiens donc ce réflexe : vérifier l'approximation après le calcul, c'est ce qui rend le résultat fiable. »
  - formule : $$\mathrm{pH} \approx 2{,}9 \quad\text{(acide faible, } C = 0{,}10 \text{ mol/L)}$$
  - box sur f_ret_final

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : column beats[1]: 'f_ka' is 304 px too wide for the text column (624 px)
- s2 · suite · invalide : tex beats[1]: 'f_rea'.tex: unknown command \rightleftharpoons in '\\mathrm{CH_3COOH} + \\mathrm{H_2O} \\rightleftharpoons \\mathrm{CH_3COO^-} + \\ldots' | tex solution[1]: 'f_rea_ok'.tex: unknown command \rightleftharpoons in '\\mathrm{CH_3COOH} + \\mathrm{H_2O} \\rightleftharpoons \\mathrm{CH_3COO^-} + \\mathrm{H_3O^+}'
- s3 · suite · invalide : schema: steps[2].beats[1].do[0].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'
- s3 · s3:reprise_1_partielle · invalide : schema: steps[2]{s3}.beats[1].do[0].el{tab_r0}: in cahier layout a drawing goes in a figure: put 'tab_r0' in the items of a figure, or add "in": "<figure id>" | schema: steps[2]{s3}.beats[1].do[1].el{tab_r0c1}.at: `center` is only for a text in a figure (local coordinates) | schema: steps[2]{s3}.beats[1].do[2].el{tab_r0c2}.at: `center` is only for a text in a figure (local coordinates) | schema: …
- s7 · suite · invalide : schema: steps[6]{s7}.beats[2].do[3].el{lbl_ph}.at: a text in a figure needs `at`: near an element of the figure

- Appels : 12, réparations : 5, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 6.5 min à la voix
- Coût : 0.0204 $
- Rythme et étiquettes : lesson ≈ 6.0 min of voice (target 3 to 4 min for moyen) ; plan of 4.4 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
