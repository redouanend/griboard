# chimie-sup : pH d'une solution d'acide éthanoïque à 0,10 mol/L

- **Énoncé** : L1 chimie : calculer le pH d'une solution d'acide éthanoïque à 0,10 mol/L (pKa = 4,8). Justifier les approximations faites et les vérifier.
- **Domaine / niveau demandé** : Chimie, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Écrire l'équilibre de l'acide faible dans l'eau ; Construire le tableau d'avancement ; Établir l'expression du pH à partir de Ka ; Justifier et vérifier l'approximation des petites quantités ; Calculer le pH et conclure

## Plan

1. 1) Situation et données (explain, 40 s)
2. 2) À ton avis, on fait quoi ? (question, 45 s)
3. 2) Écrire l'équilibre et le tableau d'avancement (question, 50 s)
4. 3) Quelle approximation faire ? (question, 40 s)
5. 4) Calculer le pH (question, 50 s)
6. 5) Vérifier les approximations (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : 1) Situation et données

- « Un acide faible se dissocie peu. Pour trouver le pH, il faut donc savoir quelle part de l'acide réagit avec l'eau. C'est tout l'enjeu de l'équilibre. »
  - texte : **Idée clé :** acide faible = équilibre, pas de réaction totale.
  - underline sur t_idee « acide faible »
- « Pourquoi ne pas écrire directement pH égale moins log de C ? Parce que cela supposerait une réaction totale, ce qui est faux ici : il faudra écrire un équilibre. »
  - texte : **Données** : $C = 0{,}10$ mol/L, $\mathrm{p}K_a = 4{,}8$. **Cherché** : le pH.
  - figure fig_sol (560×320) : vide, remplie ensuite
  - dessin group becher dans fig_sol
  - texte dans fig_sol : CH₃COOH, C = 0,10 mol/L
  - underline sur t_idee « acide faible »

Mot nouveau : **acide faible** : Acide qui ne cède qu'une petite partie de ses protons à l'eau.

## Étape 2 : 2) À ton avis, on fait quoi ?

- « Reprenons le becher : l'acide éthanoïque est dans l'eau, mais une partie seulement réagit avec elle. La flèche rouge montre l'eau qui agit sur l'acide. »
  - dessin arrow fl_eau dans fig_sol
  - texte dans fig_sol : eau
- « Cette réaction n'est pas totale, car l'acide est faible : il cède un proton à l'eau, et les deux sens coexistent. »
  - formule : $$\mathrm{CH_3COOH + H_2O \leftrightarrow}$$
  - formule : $$\mathrm{CH_3COO^- + H_3O^+}$$
- « Pour relier ces concentrations à l'équilibre, on dispose d'une constante, Ka, qui vaut dix puissance moins pKa. »
  - formule : $$K_a = 10^{-\mathrm{p}K_a} = 10^{-4{,}8}$$
  - underline sur f_ka

**Question** (methode) : Pour trouver le pH, quelle démarche suis-tu ?
  - 1. pH = −log(C) directement
  - 2. Équilibre, tableau, Ka
  - 3. Réaction totale d'abord
- Réponse attendue : choix 2 : Équilibre, tableau, Ka
- Indice 1 : Une réaction totale ne convient pas à un acide faible.
- Solution :
  - « On pourrait penser à pH égal moins log de C, mais cela supposerait que tout l'acide réagit. Or l'acide est faible : seule une petite part se dissocie. »
    - texte : On pourrait penser : pH = −log(C)
    - strike : t_err
  - « La bonne démarche : écrire l'équilibre, dresser le tableau d'avancement, puis exprimer Ka avec les concentrations à l'équilibre. »
    - formule : $$\text{équilibre} \rightarrow \text{tableau d'avancement}$$
    - formule : $$K_a = \frac{[\mathrm{H_3O^+}][\mathrm{CH_3COO^-}]}{[\mathrm{CH_3COOH}]}$$
    - box sur f_methode2

## Étape 3 : 2) Écrire l'équilibre et le tableau d'avancement

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Équilibre, tableau, Ka
- « Le becher montre le mélange. Sur la flèche, on note x, la quantité d'acide qui a réagi avec l'eau, en mol/L. »
  - texte dans fig_sol : x = avancement
- « Écrivons l'équation de la réaction, puis le tableau : à l'état initial, l'acide vaut C et les produits valent zéro. »
  - formule : $$\mathrm{CH_3COOH + H_2O \leftrightarrow}$$
  - formule : $$\mathrm{CH_3COO^- + H_3O^+}$$
  - formule : $$\text{Initial : } C \quad 0 \quad 0$$
- « À l'équilibre, il reste C moins x d'acide, et il s'est formé x de chaque produit, car la réaction ne consomme qu'une même quantité de chaque espèce. »
  - formule : $$\text{Équilibre : } C - x \quad x \quad x$$
  - underline sur f_tab1
- « Par définition, la concentration en ions oxonium vaut x à l'équilibre, donc le pH découlera directement de x. »
  - texte : À l'équilibre : $[\mathrm{H_3O^+}] = x$

**Question** (calcul) : Calcule Ka à partir de pKa = 4,8.
- Réponse attendue : 1.6e-05 mol/L (± 5e-07), calcul : `10^(-pKa)`
- Indice 1 : Ka vaut dix puissance moins pKa.
- Solution :
  - « On pourrait penser que Ka égale pKa, mais pKa est un logarithme : il faut repasser à la puissance de dix. »
    - texte : On pourrait penser : Ka = 4,8
    - strike : t_err2
  - « Ka vaut donc dix puissance moins quatre virgule huit, soit environ un virgule six fois dix puissance moins cinq mol/L. »
    - formule : $$K_a = 10^{-4{,}8} \approx 1{,}6 \times 10^{-5}\ \text{mol/L}$$
    - box sur f_ka_val

## Étape 4 : 3) Quelle approximation faire ?

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,000016 mol/L
- « Reprenons le tableau : à l'équilibre, la quantité d'acide restant vaut C moins x. Il reste donc à savoir si x est grand ou petit devant C. »
- « Une règle utile : pour un acide faible, Ka est petit devant la concentration C, donc la dissociation reste limitée. »
  - formule : $$K_a \ll C$$
  - underline sur f_regle

**Question** (methode) : Pour simplifier le calcul de x, quelle approximation fais-tu ?
  - 1. Réaction totale : x = C
  - 2. Négliger x devant C
  - 3. Négliger C devant x
- Réponse attendue : choix 2 : Négliger x devant C
- Indice 1 : Compare la quantité qui disparaît (x) à la quantité restante de départ (C).
- Solution :
  - « On pourrait penser que la réaction est totale, donc x égale C. Mais alors il ne resterait plus d'acide, ce qui contredit un équilibre avec un acide faible. »
    - texte : On pourrait penser : x = C (réaction totale)
    - strike : t_err3
  - « Comme x est très petit devant C, on écrit C moins x environ égal à C. Ce qui donne la relation simplifiée suivante. »
    - formule : $$C - x \approx C \quad\Rightarrow\quad K_a = \frac{x^2}{C}$$
    - box sur f_approx

## Étape 5 : 4) Calculer le pH

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Négliger x devant C
- « Avec Ka égal à x au carré sur C, on isole x : on multiplie par C, puis on prend la racine carrée. »
  - formule : $$x^2 = K_a\, C \quad\Rightarrow\quad x = \sqrt{K_a\, C}$$
  - underline sur f_iso
- « Or x est la concentration en ions oxonium, donc le pH se lit par le logarithme de x, avec un signe moins. »
  - texte dans fig_sol : pH = −log x
  - formule : $$\mathrm{pH} = -\log[\mathrm{H_3O^+}] = -\log x$$
- « Les données sont au tableau : Ka vaut un virgule six fois dix puissance moins cinq, et C vaut zéro virgule dix mol par litre. »
  - formule : $$K_a = 1{,}6\times 10^{-5}\ \text{mol/L}, \quad C = 0{,}10\ \text{mol/L}$$

**Question** (calcul) : Calcule le pH de la solution.
- Réponse attendue : 2.9 (± 0.06), calcul : `(pKa - log10(C)) / 2`
- Indice 1 : Calcule x d'abord, puis prends son logarithme avec un signe moins.
- Solution :
  - « On pourrait penser que x égale Ka fois C, mais il faut la racine carrée, puisque x est au carré dans Ka. »
    - texte : On pourrait penser : x = Ka × C
    - strike : t_err4
  - « Avec x d'environ un virgule trois fois dix puissance moins trois, le pH vaut environ deux virgule neuf. »
    - formule : $$\mathrm{pH} = -\log(1{,}3\times 10^{-3}) \approx 2{,}9$$
    - box sur f_ph_val

## Étape 6 : 5) Vérifier les approximations

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\mathrm{pH} = -\log(1{,}3\times 10^{-3}) \approx 2{,}9$$
- « Il reste à vérifier l'approximation faite à l'étape trois. Elle n'est valable que si l'acide reste très peu dissocié devant sa concentration de départ. »
  - texte : **Critère** : on accepte $C - x \approx C$ si $\dfrac{x}{C} < 5\ \%$.
  - underline sur t_crit « Critère »
- « Le critère compare x à C, et non x seul : une valeur petite en mol par litre peut être grande devant C. »
  - formule : $$\frac{x}{C} = \frac{1{,}3\times 10^{-3}}{0{,}10}$$
- « Avec x trouvé à l'étape précédente, on calcule ce rapport en pourcentage et on le compare au seuil de cinq pour cent. »

**Question** (calcul) : Quel pourcentage de l'acide est dissocié ?
- Réponse attendue : 1.3 % (± 0.05), calcul : `sqrt(10^(-pKa) * C) / C * 100`
- Indice 1 : Calcule x sur C, puis multiplie par 100.
- Solution :
  - « On pourrait penser que x égale 0,0013 mol/L est petit, donc négligeable. Mais une valeur petite en valeur absolue ne prouve rien : il faut la comparer à C. »
    - texte : On pourrait penser : x = 0,0013 mol/L est petit, donc négligeable
    - strike : t_err5
  - « Le rapport vaut environ un virgule trois pour cent, bien inférieur à cinq pour cent : l'approximation est donc justifiée. »
    - formule : $$\frac{x}{C} \approx 1{,}3\ \% < 5\ \%$$
    - box sur f_verif

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 1,3 %
- « Retenons la méthode, en cinq étapes, pour un acide faible dans l'eau. Elle servira pour toute solution du même type. »
  - titre d'étape : 4. À retenir
  - texte : **Méthode** : acide faible dans l'eau.
- « Première étape : écrire l'équilibre de la réaction, puis dresser le tableau d'avancement avec x. »
  - liste : Écrire l'équilibre de la réaction avec l'eau. ; Dresser le tableau d'avancement avec x. ; Écrire Ka avec les concentrations à l'équilibre, puis approcher C − x par C. ; Vérifier que x/C est inférieur à 5 %. ; Calculer pH = −log x.
- « Ensuite, on vérifie l'approximation, car elle n'est pas toujours permise. Enfin, on lit le pH à partir de x. »
  - underline sur l_ret « Vérifier que x/C est inférieur à 5 %. »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[3].el{lbl_c}.at: a text in a figure needs `at`: near an element of the figure
- s1 · s1:reprise_1_partielle · invalide : tex beats[1]: 'eq'.tex: unknown command \rightleftharpoons in '\\mathrm{CH_3COOH + H_2O \\rightleftharpoons CH_3COO^- + H_3O^+}' | column beats[1]: 'eq' is 499 px too wide for the text column (624 px)
- s1 · s1:reprise_2_partielle · invalide : length: situation_missing: step `s1` is the first step of an exercise: draw its situation (a figure: circuit, glassware, crossing, tables and their keys, the list…; or a `table`) with the data of the statement placed on it; each result found is added to it later
- s1 · s1:reprise_3 · invalide : repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Un acide faible se dissocie peu. ». Each beat says something new | repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Pour trouver le pH, il faut donc savoir quelle part de l'acide réagit avec l'eau. ». Each beat says something new | repeat beats[1]: repeated_beat: this beat says again…
- s1 · s1:escalade · invalide : repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Un acide faible se dissocie peu. ». Each beat says something new | repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Pour trouver le pH, il faut donc savoir quelle part de l'acide réagit avec l'eau. ». Each beat says something new | repeat beats[1]: repeated_beat: this beat says again…
- s2_m · suite · invalide : tex beats[1]: 'f_react'.tex: unknown command \rightleftharpoons in '\\mathrm{CH_3COOH + H_2O \\rightleftharpoons CH_3COO^- + H_3O^+}' | column beats[1]: 'f_react' is 499 px too wide for the text column (624 px) | column solution[1]: 'f_methode' is 600 px too wide for the text column (624 px)
- s2 · suite · invalide : column beats[1]: 'f_eq' is 434 px too wide for the text column (624 px)
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (2,9) is one operation away from numbers already written in the step (1,6 + 1,3): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relatio
- s5 · suite · invalide : schema: steps[5]{s5}.beats[0].do[1].text: 'x/C < 5 %' is not in the text (bold marks ** left out, spaces as written) ('t_crit')

Retiré par le code :

- s3 : 't_donnees3' left out

- Appels : 16, réparations : 8, escalades : 1
- Durée prévue : 5.0 min (plan), ≈ 5.3 min à la voix
- Coût : 0.1916 $
- Rythme et étiquettes : lesson ≈ 4.9 min of voice (target 3 to 4 min for moyen) ; plan of 5.0 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 11 of 13 gestures aim at what the same beat just wrote ; reponse_avant: answer already on the board before s2 (f_ka)
