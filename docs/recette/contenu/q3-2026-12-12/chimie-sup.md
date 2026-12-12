# chimie-sup : pH d'une solution d'acide éthanoïque à 0,10 mol/L

- **Énoncé** : L1 chimie : calculer le pH d'une solution d'acide éthanoïque à 0,10 mol/L (pKa = 4,8). Justifier les approximations faites et les vérifier.
- **Domaine / niveau demandé** : Chimie, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Écrire l'équilibre de dissociation d'un acide faible ; Construire le tableau d'avancement ; Exprimer Ka en fonction de l'avancement ; Résoudre l'équation du second degré ; Calculer le pH ; Vérifier les approximations

## Plan

1. 1) Lire l'énoncé et choisir la méthode (explain, 40 s)
2. 2) Écrire l'équilibre et le tableau d'avancement (question, 50 s)
3. 3) Exprimer Ka en fonction de x (question, 40 s)
4. 4) Résoudre l'équation et trouver le pH (question, 50 s)
5. 5) Vérifier l'approximation (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : 1) Lire l'énoncé et choisir la méthode

- « L'acide éthanoïque est un acide faible : il ne se dissocie que partiellement dans l'eau. On cherche donc le pH d'un équilibre, pas un calcul direct. »
  - titre d'étape : 1. Lire l'énoncé
  - texte : **Données** : $C = 0{,}10$ mol/L, $\mathrm{p}K_a = 4{,}8$.
  - texte : **Cherché** : le pH de la solution, puis la vérification de l'approximation.
  - figure fig_becher (400×300) : vide, remplie ensuite
  - dessin group becher dans fig_becher
- « Pour un acide faible, la méthode est : écrire l'équilibre, faire un tableau d'avancement, exprimer Ka, puis résoudre. Une fois la méthode posée, le reste suit. »
  - texte : **Méthode** : équilibre → tableau → $K_a$ → équation → pH.
  - underline sur t_methode « Méthode »
- « Je pose la méthode pas à pas : la première ligne sera l'équilibre de dissociation de l'acide dans l'eau. »

## Étape 2 : 2) Écrire l'équilibre et le tableau d'avancement

- « Commençons par la réaction. L'acide cède un proton à l'eau, qui devient l'ion oxonium. La flèche double montre que la réaction a lieu dans les deux sens. »
  - titre d'étape : 2. Équilibre et tableau d'avancement
  - formule : $$\mathrm{CH_3COOH} + \mathrm{H_2O} \leftrightarrow \mathrm{CH_3COO^-} + \mathrm{H_3O^+}$$
- « Pour suivre les quantités, on note x l'avancement, c'est-à-dire la concentration d'acide transformée. Au départ, il y a C d'acide et aucun produit. »
  - texte : On note $x$ la quantité transformée, en mol/L.
  - figure fig_tab (652×245) : vide, remplie ensuite
  - dessin group tab_r0 dans fig_tab
  - texte dans fig_tab : CH₃COOH
  - texte dans fig_tab : CH₃COO⁻
  - texte dans fig_tab : H₃O⁺
  - dessin group tab_r1 dans fig_tab
  - texte dans fig_tab : Initial
  - texte dans fig_tab : C
  - texte dans fig_tab : 0
  - texte dans fig_tab : 0
  - dessin group tab_r2 dans fig_tab
  - texte dans fig_tab : Final
  - texte dans fig_tab : C − x
  - texte dans fig_tab : …
  - texte dans fig_tab : x
- « Dans l'équation, tous les coefficients valent 1. Chaque mole d'acide transformée donne donc une mole de chaque produit. »
  - circle sur tab.r2c2

**Question** (completer) : Quelle expression remplit la case « … » de CH₃COO⁻ à l'état final ?
- Réponse attendue : critères : x
- Indice 1 : Regarde la case H₃O⁺ à l'état final, elle est déjà remplie avec x.
- Solution :
  - « On pourrait penser à C − x, comme pour l'acide. Mais l'ion acétate n'est pas consommé, il apparaît : il vaut donc x. »
    - texte : C − x ?
    - strike : t_wrong
    - texte : CH₃COO⁻ à l'état final : x mol/L
    - box sur t_good

## Étape 3 : 3) Exprimer Ka en fonction de x

- « Pour un équilibre, on écrit une constante. Elle compare ce qui est formé à ce qui reste de l'acide, chacun à sa concentration à l'équilibre. »
  - titre d'étape : 3. Exprimer Ka en fonction de x
  - texte : **Règle** : $K_a$ = produits sur réactif, chacun à sa concentration à l'équilibre.
  - underline sur t_ka_rule « produits sur réactif »
- « Ici, les produits sont l'ion acétate et l'ion oxonium. Le réactif est l'acide éthanoïque. On ne met pas l'eau, dont la concentration reste pratiquement constante. »
  - formule : $$K_a = \frac{[\mathrm{CH_3COO^-}]_{\text{éq}} \times [\mathrm{H_3O^+}]_{\text{éq}}}{[\mathrm{CH_3COOH}]_{\text{éq}}}$$
- « Il reste à lire ces concentrations dans la dernière ligne du tableau : le produit de la colonne de droite, puis la colonne de l'acide. »
  - highlight tab_r2c2
  - texte : Lecture du tableau : acétate $x$, oxonium $x$, acide $C - x$.
  - mark sur t_ka_read « acétate $x$, oxonium $x$, acide $C - x$ »

Mot nouveau : **constante d'acidité** : Nombre qui mesure la force d'un acide : plus il est grand, plus l'acide se dissocie.

**Question** (qcm) : Parmi ces trois expressions, laquelle donne Ka en fonction de x ?
  - 1. x / (C − x)
  - 2. x² / (C − x)
  - 3. (C − x) / x²
- Réponse attendue : choix 2 : x² / (C − x)
- Indice 1 : Les deux produits ont la même concentration, x : combien de fois x apparaît-il au numérateur ?
- Solution :
  - « On pourrait penser à x / (C − x), en oubliant l'un des deux x au numérateur. Mais il y a deux produits, chacun à x : le numérateur est donc x fois x. »
    - formule : $$\frac{x}{C - x}$$
    - strike : f_ka_wrong
    - formule : $$K_a = \frac{x \times x}{C - x} = \frac{x^2}{C - x}$$
    - box sur f_ka_good

## Étape 4 : 4) Résoudre l'équation et trouver le pH

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** x² / (C − x)
- « On a maintenant une équation à résoudre. On remplace le quotient par sa valeur, celle que donne la constante d'acidité. »
  - titre d'étape : 4. Résoudre et trouver le pH
  - formule : $$\frac{x^2}{C - x} = K_a$$
  - texte : Avec $\mathrm{p}K_a = 4{,}8$, on a $K_a = 10^{-4{,}8} \approx 1{,}6 \times 10^{-5}$.
- « Le terme C moins x au dénominateur est celui qui pèse le plus dans la suite du calcul : c'est lui qu'il faut examiner. »
  - circle sur f_eq2
- « Pour une seule étape, on multiplie les deux côtés par C moins x, puis on range tous les termes d'un même côté. »
  - formule : $$x^2 = K_a\,(C - x)$$

**Question** (predire) : Dans le dénominateur, quand x est très petit devant C, C − x est à peu près égal à…
  - 1. C
  - 2. 0
  - 3. x
- Réponse attendue : choix 1 : C
- Indice 1 : Compare x et C : l'acide qui se transforme est-il une petite part ou une grande part de la solution ?
- Solution :
  - « On pourrait penser à 0, en croyant que tout l'acide disparaît. Mais x est petit devant C : l'acide reste presque entier, donc C − x ≈ C. »
    - texte : C − x = 0 ?
    - strike : t_zero
    - formule : $$x^2 \approx K_a\,C = 1{,}6 \times 10^{-5} \times 0{,}10 = 1{,}6 \times 10^{-6}$$
    - box sur f_approx

## Étape 5 : 5) Vérifier l'approximation

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** C
- « Il reste à trouver x. On a x² égal au produit Ka fois C, donc x s'obtient par une racine carrée. »
  - titre d'étape : 5. Vérifier l'approximation
  - formule : $$x = \sqrt{K_a\,C}$$
  - underline sur f_x_root
- « Une concentration est positive, on garde donc la racine positive. L'approximation C moins x égal à C n'est acceptable que si x reste petit devant C. »
  - texte : Test : $\dfrac{x}{C}$ doit être inférieur à $5\ \%$.
  - mark sur t_test « inférieur à $5\ \%$ »
- « Ce test se fait avec la valeur de x que tu vas trouver. Une fois x connu, on le compare à C pour valider l'approximation. »
  - highlight f_x_root

**Question** (calcul) : Quelle est la valeur de $x$, en mol/L, arrondie à deux chiffres significatifs ?
- Réponse attendue : 0.0013 mol/L (± 5e-05), calcul : `sqrt(Ka * C)`
- Indice 1 : Tu as $x^2 = K_a \times C$ : il reste à prendre la racine carrée de $1{,}6 \times 10^{-6}$.
- Solution :
  - « On pourrait s'arrêter à x² égal à 1,6 × 10⁻⁶, et prendre x égal à 1,6 × 10⁻⁶. Mais x² n'est pas x : il faut la racine carrée, soit environ 1,3 × 10⁻³ mol/L. »
    - texte : x = 1,6 × 10⁻⁶ ?
    - strike : t_wrong_x
    - formule : $$x = \sqrt{1{,}6\times10^{-6}} \approx 1{,}3\times10^{-3}\ \text{mol/L}$$
    - box sur f_x_good

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** $x = 0{,}0013$ mol/L
- « Pour un acide faible, retiens d'abord la méthode, parce qu'elle sert à presque tous les exercices de ce type. »
  - titre d'étape : 6. À retenir
  - liste : Écrire l'équilibre de dissociation de l'acide dans l'eau. ; Construire le tableau d'avancement, avec x l'avancement. ; Écrire Ka : produits sur réactif, chacun à sa concentration à l'équilibre. ; Résoudre l'équation en x, puis en déduire le pH.
- « Le pH se déduit de la concentration en ions oxonium, par le logarithme. Le pH n'est pas une donnée de l'énoncé : il vient du calcul. »
  - texte : **Rappel** : $\mathrm{pH} = -\log[\mathrm{H_3O^+}]$, avec $[\mathrm{H_3O^+}] = x$ ici.
  - underline sur t_ph_rule « Rappel »
- « Avant de conclure, vérifie l'approximation : compare x à C. Si x reste petit devant C, le calcul est valable ; sinon, il faut résoudre l'équation complète. »
  - texte : Vérifier : $x / C$ doit rester petit (inférieur à $5\ \%$).
  - mark sur t_check « inférieur à $5\ \%$ »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]: an explain step cannot have a question
- s2 · suite · invalide : tex beats[0]: 'f_eq'.tex: unknown command \rightleftharpoons in '\\mathrm{CH_3COOH} + \\mathrm{H_2O} \\rightleftharpoons \\mathrm{CH_3COO^-} + \\mathrm{H_3O^+}'
- s2 · s2:reprise_1_partielle · invalide : tex beats[0]: 'f_eq'.tex: unknown command \leftrightharpoons in '\\mathrm{CH_3COOH} + \\mathrm{H_2O} \\leftrightharpoons \\mathrm{CH_3COO^-} + \\mathrm{H_3O^+}'
- s2 · s2:reprise_2_partielle · invalide : tex beats[0]: 'f_eq'.tex: unknown command \rightleftarrows in '\\mathrm{CH_3COOH} + \\mathrm{H_2O} \\rightleftarrows \\mathrm{CH_3COO^-} + \\mathrm{H_3O^+}'
- s6 · suite · invalide : schema: steps[5]{s6}.beats[1].do[1].text: 'pH = -log[H3O+]' is not in the text (bold marks ** left out, spaces as written) ('t_ph_rule')

- Appels : 11, réparations : 5, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0165 $
- Rythme et étiquettes : plan of 4.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 0 at most) ; geste: 11 of 13 gestures aim at what the same beat just wrote
