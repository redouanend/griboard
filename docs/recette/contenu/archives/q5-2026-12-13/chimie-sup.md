# chimie-sup : pH d'une solution d'acide éthanoïque à 0,10 mol/L

- **Énoncé** : L1 chimie : calculer le pH d'une solution d'acide éthanoïque à 0,10 mol/L (pKa = 4,8). Justifier les approximations faites et les vérifier.
- **Domaine / niveau demandé** : Chimie, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Écrire l'équilibre de dissociation d'un acide faible ; Exprimer la constante Ka en fonction de l'avancement ; Mettre en équation et résoudre pour [H3O+] ; Calculer le pH et vérifier les approximations

## Plan

1. Le problème et la situation (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) L'équilibre de dissociation (question, 40 s)
4. 2) Exprimer Ka à l'équilibre (question, 40 s)
5. 3) Calculer le pH (question, 50 s)
6. 4) Vérifier les approximations (question, 40 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le problème et la situation

- « On dispose d'une solution d'acide éthanoïque à zéro virgule dix mol par litre. Son pKa vaut quatre virgule huit, il s'agit donc d'un acide faible. »
  - titre d'étape : Données et cherché
  - texte : **Données** : $C = 0{,}10$ mol/L, $\mathrm{p}K_a = 4{,}8$. **Cherché** : le pH.
  - figure fig_sol (560×420) : vide, remplie ensuite
  - dessin group becher dans fig_sol
- « Un acide faible ne se dissocie que partiellement. Il faudra donc tenir compte de l'équilibre, et non supposer que toute la matière se dissocie. »
  - texte : **Idée clé :** acide faible, donc dissociation partielle.
  - mark sur t_idee « dissociation partielle »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Reprenons la solution du tableau. L'acide éthanoïque est versé dans l'eau à zéro virgule dix mol par litre, et on ne sait pas encore quelle quantité d'ions se forme. »
  - texte dans fig_sol : CH₃COOH, $C = 0{,}10$ mol/L
- « Une fois dans l'eau, une partie des molécules d'acide cède un proton à l'eau. Elles deviennent des ions éthanoate et des ions hydronium. »
- « Un acide faible se dissocie donc seulement en partie. La constante Ka relie les concentrations à l'équilibre, et le pKa donne directement la valeur de Ka. »

**Question** (methode) : Pour trouver le pH de cette solution, quelle démarche choisis-tu ?
  - 1. pH = −log(C) direct
  - 2. Équilibre, puis tableau
  - 3. Diviser pKa par C
- Réponse attendue : choix 2 : Équilibre, puis tableau
- Indice 1 : Pense à ce qui se passe quand l'acide ne se dissocie qu'en partie.
- Solution :
  - « On pourrait penser à calculer le pH directement avec la concentration, comme pour un acide fort. Ce n'est pas possible : seule une partie de l'acide se dissocie, donc la concentration en ions n'est pas égale à C. »
    - texte : On pourrait penser : pH = −log(C) directement
    - strike : t_err
  - « La bonne démarche : écrire l'équilibre de dissociation, puis un tableau d'avancement pour exprimer chaque concentration, puis écrire Ka avec ces concentrations. »
    - texte : **Méthode :** équilibre → tableau d'avancement → expression de Ka
    - mark sur t_method « tableau d'avancement »

## Étape 3 : 1) L'équilibre de dissociation

- « Du premier coup, c'est ça. »
- « Quand on verse l'acide dans l'eau, les deux réagissent. Il s'établit alors un équilibre, où l'acide, sa base conjuguée et les ions hydronium coexistent. »
  - texte dans fig_sol : CH₃COOH + H₂O ⇌ CH₃COO⁻ + H₃O⁺
  - formule : $$\mathrm{CH_3COOH + H_2O \rightleftharpoons}$$
  - formule : $$\mathrm{CH_3COO^- + H_3O^+}$$
  - underline sur m_eq
- « La constante Ka se construit avec les concentrations à l'équilibre : on multiplie celles des produits, puis on divise par celle de l'acide restant. Par définition, Ka vaut dix puissance moins pKa. »
  - formule : $$K_a = \frac{[\mathrm{CH_3COO^-}]\,[\mathrm{H_3O^+}]}{[\mathrm{CH_3COOH}]} = 10^{-\mathrm{p}K_a}$$
  - box sur m_ka
- « Le pKa est le logarithme de Ka changé de signe. Ka se retrouve donc en remontant de pKa à la puissance dix. »
  - texte : **Idée clé :** pKa = −log(Ka), donc Ka = 10^(−pKa).
  - mark sur t_ka_idee « Ka = 10^(−pKa) »

Mot nouveau : **constante d'équilibre** : nombre qui relie les concentrations des produits et des réactifs à l'équilibre

**Question** (calcul) : Quelle est la valeur de Ka, en notation scientifique ?
- Réponse attendue : 1.58e-05 (± 1e-06), calcul : `10^(-pKa)`
- Indice 1 : Ka est une puissance de dix : garde le signe moins de l'exposant.
- Solution :
  - « On pourrait penser que Ka vaut simplement 4,8, la valeur du pKa. Ce n'est pas le cas, car le pKa est un logarithme : Ka vaut dix puissance moins 4,8. »
    - texte : On pourrait penser : Ka = 4,8
    - strike : t_err2
  - « En remplaçant, on obtient une valeur de l'ordre de dix puissance moins cinq, soit environ un virgule six fois dix puissance moins cinq. »
    - formule : $$K_a = 10^{-4{,}8} \approx 1{,}6 \times 10^{-5}$$
    - box sur res_ka

## Étape 4 : 2) Exprimer Ka à l'équilibre

- « Du premier coup ! J'écris le résultat. »
  - texte : **Résultat :** 0,000016
- « Pour suivre l'évolution, on note x la quantité d'acide qui s'est dissociée, en mol/L. Le tableau d'avancement donne alors les concentrations à l'équilibre. »
  - texte dans fig_sol : Avancement : x mol/L se dissocie
  - formule : $$[\mathrm{CH_3COOH}]_{\text{éq}} = C - x$$
  - formule : $$[\mathrm{H_3O^+}]_{\text{éq}} = [\mathrm{CH_3COO^-}]_{\text{éq}} = x$$
  - underline sur m_tab1
- « Chaque molécule dissociée donne un ion éthanoate et un ion hydronium. L'acide restant est donc ce qui n'a pas réagi, c'est-à-dire C moins x. »
  - texte : **Idée clé :** l'acide restant vaut C − x, les ions formés valent x.
  - mark sur t_idee2 « C − x »
- « On reporte ces trois concentrations dans l'expression de Ka vue tout à l'heure. Les deux x se multiplient au numérateur. »
  - formule : $$K_a = \frac{x \cdot x}{C - x} = \frac{x^2}{C - x}$$
  - box sur m_ka_x

**Question** (calcul) : Dans le tableau, quelle est la concentration d'acide restant à l'équilibre, en fonction de C et x ?
- Réponse attendue : `C - x`
- Indice 1 : Pars de la concentration initiale C et retire ce qui s'est dissocié.
- Solution :
  - « On pourrait penser que l'acide restant vaut simplement C, comme au début. Ce n'est pas le cas : une partie a réagi, donc il faut retirer x. »
    - texte : On pourrait penser : [CH₃COOH] = C
    - strike : t_err3
  - « L'acide restant est bien C moins x, et c'est la valeur à reporter au dénominateur de Ka. »
    - formule : $$[\mathrm{CH_3COOH}]_{\text{éq}} = C - x$$
    - box sur res_c_x

## Étape 5 : 3) Calculer le pH

- « Le tableau donne maintenant toutes les concentrations à l'équilibre. Il reste à trouver x, puis à en tirer le pH. »
- « L'équation de Ka contient x au carré, et au dénominateur C moins x. Si la dissociation reste faible, x est petit devant C. »
  - formule : $$K_a = \frac{x^2}{C - x}$$
- « Dans ce cas, C moins x est presque égal à C. L'équation se simplifie donc en x² égal à Ka fois C. »
  - formule : $$x^2 \approx K_a \cdot C \quad\Rightarrow\quad x \approx \sqrt{K_a C}$$
  - box sur m_approx
- « Une fois x trouvé, il donne la concentration en ions hydronium, et le pH se calcule à partir de cette concentration. »
  - texte : **Idée clé :** pH = −log[H₃O⁺], avec [H₃O⁺] = x.
  - mark sur t_ph_idee « pH = −log[H₃O⁺] »

**Question** (calcul) : Avec $x \approx \sqrt{K_a C}$ et $[\mathrm{H_3O^+}] = x$, quel est le pH de la solution ?
- Réponse attendue : 2.9 (± 0.05), calcul : `-log10(sqrt(10^(-pKa) * C))`
- Indice 1 : Calcule d'abord x avec la racine, puis prends le logarithme de x changé de signe.
- Solution :
  - « On pourrait penser que le pH vaut directement 1, car la concentration de l'acide est 0,10 mol/L. Ce n'est pas le cas : un acide faible ne libère qu'une petite part de ses ions, donc x est bien plus petit que C. »
    - texte : On pourrait penser : pH = −log(C) = 1
    - strike : t_err4
  - « Le pH, sans unité, vaut donc environ deux virgule neuf, ce qui est acide, mais moins acide qu'un acide fort à la même concentration. »
    - formule : $$\mathrm{pH} = -\log\sqrt{K_a C} \approx 2{,}9$$
    - box sur res_ph

## Étape 6 : 4) Vérifier les approximations

- « Du premier coup ! J'écris le résultat. »
  - formule : $$\mathrm{pH} = -\log\sqrt{K_a C} \approx 2{,}9$$
- « Il reste à vérifier l'approximation faite tout à l'heure, en comparant x à C. Si x est très petit devant C, on pouvait bien négliger x au dénominateur. »
  - formule : $$\frac{x}{C}$$
  - underline sur m_rapport
- « Pour que l'approximation soit acceptable, on demande que x soit inférieur à 5 % de C. On exprime donc le rapport en pourcentage. »
  - texte : **Critère :** $\frac{x}{C} < 5\ \%$ pour valider l'approximation.
  - mark sur t_crit « Critère »

**Question** (calcul) : Est-il inférieur à 5 % ?
- Réponse attendue : 1.26 % (± 0.03), calcul : `sqrt(10^(-pKa) * C) / C * 100`
- Indice 1 : Reprends x ≈ √(Ka C), puis divise par C et multiplie par 100.
- Solution :
  - « On pourrait penser que x est forcément égal à C, donc que l'approximation est fausse. Ce n'est pas le cas : on compare le rapport, pas les deux valeurs elles-mêmes. »
    - texte : On pourrait penser : x ≈ C, approximation fausse
    - strike : t_err5
  - « Le rapport vaut environ 1,3 %, bien inférieur à 5 %. L'approximation est donc valide, et le calcul du pH est correct. »
    - formule : $$\frac{x}{C} \approx 1{,}3\ \%$$
    - box sur res_rapport

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - texte : **Résultat :** 1,26 %
- « Retenons la méthode, valable pour tout acide faible : on écrit l'équilibre, on dresse le tableau d'avancement, puis on écrit Ka. »
  - titre d'étape : 5. À retenir
  - liste : Écrire l'équilibre de dissociation. ; Dresser le tableau d'avancement avec x. ; Écrire Ka, puis simplifier si x est petit devant C. ; Calculer x, puis pH = −log[H₃O⁺]. ; Vérifier que x/C est inférieur à 5 %.
- « Si cette vérification échoue, l'approximation n'est pas valable : il faut alors résoudre l'équation complète, sans négliger x. »
  - mark sur l_retenir « inférieur à 5 % »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : column beats[0]: 'm_eq' is 499 px too wide for the text column (624 px)
- s2 · s2:reprise_1_partielle · invalide : column beats[0]: 'm_eq' is 212 px too wide for the text column (624 px)
- s5 · suite · invalide : schema: steps[5]{s5}.beats[1].do[1].text: '5 %' is not in the text (bold marks ** left out, spaces as written) ('t_crit')

Retiré par le code :

- s2_m : 't_eq' left out
- s2_m : 't_lim' left out
- s4 : 't_ph' left out
- s4 : 'an_s4_1' left out
- s5 : 't_test' left out

- Appels : 10, réparations : 3, escalades : 0
- Durée prévue : 4.7 min (plan), ≈ 5.6 min à la voix
- Coût : 0.0185 $
- Rythme et étiquettes : lesson ≈ 5.1 min of voice (target 3 to 4 min for moyen) ; plan of 4.7 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 16 of 17 gestures aim at what the same beat just wrote ; box: more than one box in s2, s3, s4
