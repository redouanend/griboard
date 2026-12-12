# chimie-lycee : Le tableau d'avancement : x max et réactif limitant

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

## Plan

1. Pourquoi un tableau ? (explain, 35 s)
2. Ce qui se passe pendant la réaction (question, 45 s)
3. Le réactif limitant (question, 45 s)
4. Calculer x max (question, 50 s)
5. À retenir (explain, 25 s)

## Étape 1 : Pourquoi un tableau ?

- « Je suis Samuel. Avant de calculer quoi que ce soit, on va comprendre pourquoi les chimistes utilisent un tableau. »
  - titre d'étape : 1. Pourquoi un tableau ?
  - texte : Une réaction chimique transforme des **réactifs** en **produits**. Mais combien de matière est transformée ?
- « Le tableau d'avancement répond à cette question : il suit, étape par étape, la quantité de chaque espèce pendant la réaction. »
  - formule : $$a\,A + b\,B \longrightarrow c\,C + d\,D$$
  - texte : On introduit une grandeur $x$ : **l'avancement**, en moles.
  - mark sur t_avc « l'avancement »
- « Pourquoi c'est utile ? Parce que l'avancement relie toutes les quantités entre elles, grâce aux nombres stœchiométriques a, b, c et d. »
  - texte : Idée clé : tout ce qui est consommé ou formé est proportionnel à $x$.
  - box sur t_ret

## Étape 2 : Ce qui se passe pendant la réaction

- « Prenons une réaction simple : deux moles de A réagissent avec une mole de B pour donner une mole de C. Au départ, on a quatre moles de A et trois moles de B. »
  - titre d'étape : 2. Ce qui se passe pendant la réaction
  - formule : $$2\,A + B \longrightarrow C$$
  - texte : Au départ : $n(A) = 4$ mol, $n(B) = 3$ mol, $n(C) = 0$ mol.
- « Garde en tête ces quatre moles de A : pendant la réaction, cette quantité va changer. »
  - circle sur t_init « $n(A) = 4$ mol »
- « On sait que A est un réactif. À toi de jouer. »

**Question** (predire) : Pendant la réaction, la quantité de A…
  - 1. augmente
  - 2. diminue
  - 3. reste la même
- Réponse attendue : choix 2 : diminue
- Indice 1 : Pense à ce que devient un réactif quand la réaction a lieu.
- Solution :
  - « On pourrait penser qu'elle reste la même, parce que la matière se transforme sans disparaître. Mais A est consommé : sa quantité diminue. »
    - texte : On pourrait penser : reste la même
    - circle sur t_err
    - formule : $$n(A) = 4 - 2x$$
    - underline sur f_na
  - « Donc, à mesure que x augmente, la quantité de A diminue jusqu'à disparaître si la réaction va jusqu'au bout. »
    - texte : Réponse : la quantité de A **diminue**.
    - box sur t_ok

## Étape 3 : Le réactif limitant

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** diminue
- « Reprenons notre réaction. Quand x augmente, A et B sont consommés en même temps, mais pas à la même vitesse : A en consomme deux fois plus. »
  - titre d'étape : 3. Le réactif limitant
  - texte : Tableau d'avancement, avec $x$ en mol :
  - formule : $$n(A) = 4 - 2x$$
  - formule : $$n(B) = 3 - x$$
- « Ces deux lignes disent la même chose : plus x grandit, moins il reste de A et de B. Au bout d'un moment, l'un des deux manque. »
  - underline sur f_na3
  - underline sur f_nb3
- « Le réactif qui manque en premier s'appelle le réactif limitant : c'est lui qui arrête la réaction. Pour trouver l'avancement maximal, on cherche donc quand A s'épuise. »
  - texte : Avancement maximal $x_{\text{max}}$ : quand $n(A) = 0$.
  - mark sur t_max « Avancement maximal »
  - box sur t_max
- « À toi de jouer. »

Mot nouveau : **réactif limitant** : Le réactif qui disparaît en premier et arrête la réaction.

**Question** (calcul) : Pour quelle valeur de $x$ la quantité de A devient-elle nulle ?
- Réponse attendue : 2 mol (± 0), calcul : `4 / 2`
- Indice 1 : Résous 4 − 2x = 0.
- Solution :
  - « On pourrait penser à 4, parce que c'est la quantité de A au départ. Mais 4 est la valeur de n(A) à l'instant zéro, pas l'avancement. »
    - texte : On pourrait penser : x = 4
    - circle sur t_err3
  - « Il faut résoudre 4 moins 2x égale zéro : x vaut deux moles. À partir de là, A est épuisé et la réaction s'arrête. »
    - formule : $$4 - 2x_{\text{max}} = 0 \quad\text{donc}\quad x_{\text{max}} = 2\ \text{mol}$$
    - box sur f_xmax

## Étape 4 : Calculer x max

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 2 mol
- « Reprenons nos deux résultats. Pour A, l'avancement maximal est deux moles. Pour B, il faut trouver la valeur de x qui annule trois moins x. »
  - titre d'étape : 4. Calculer x max
  - texte : Pour A : $x_{\text{max}} = 2$ mol.
  - figure f_tab4 (560×245) : vide, remplie ensuite
  - dessin group tab4_r0 dans f_tab4
  - texte dans f_tab4 : Réactif
  - texte dans f_tab4 : x max
  - dessin group tab4_r1 dans f_tab4
  - texte dans f_tab4 : A
  - texte dans f_tab4 : 2 mol
  - dessin group tab4_r2 dans f_tab4
  - texte dans f_tab4 : B
  - texte dans f_tab4 : 3 mol
- « Chaque réactif donne une valeur de x max. La réaction s'arrête dès que le premier des deux est épuisé. »
  - texte : **Idée clé :** le réactif limitant est celui qui donne le plus petit $x_{\text{max}}$.
  - mark sur t_regle « le plus petit $x_{\text{max}}$ »
- « Tu as les deux valeurs sous les yeux. À toi de jouer. »

**Question** (qcm) : Quel est le réactif limitant ?
  - 1. A
  - 2. B
  - 3. aucun des deux
- Réponse attendue : choix 1 : A
- Indice 1 : Compare les deux valeurs de x max du tableau.
- Solution :
  - « On pourrait penser à B, parce qu'il y en a moins au départ, trois moles contre quatre. Mais ce n'est pas la quantité initiale qui compte : c'est le plus petit x max. »
    - texte : On pourrait penser : B
    - circle sur t_err4
  - « Deux moles pour A, trois moles pour B : A est épuisé le premier, c'est donc lui le réactif limitant. »
    - formule : $$\min(2 ; 3) = 2 \Rightarrow \text{réactif limitant : A}$$
    - box sur f_lim4

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** A
- « Pour finir, retenons l'essentiel. Le tableau d'avancement relie toutes les quantités de matière à une seule grandeur, x. »
  - titre d'étape : 5. À retenir
  - texte : **À retenir :**
  - liste : Chaque quantité de matière s'écrit en fonction de $x$. ; $x_{\text{max}}$ est la valeur de $x$ qui annule la quantité d'un réactif. ; Le réactif limitant est celui qui donne le plus petit $x_{\text{max}}$.
  - figure f_ret5 (560×623) : vide, remplie ensuite
  - dessin group fl5_b1_b dans f_ret5
  - texte dans f_ret5 : Quantités initiales
  - dessin group fl5_b2_b dans f_ret5
  - texte dans f_ret5 : $x_{\text{max}}$ de chaque réactif
  - dessin group fl5_b3_b dans f_ret5
  - texte dans f_ret5 : Plus petit $x_{\text{max}}$
  - dessin group fl5_b4_b dans f_ret5
  - texte dans f_ret5 : Réactif limitant
  - dessin arrow fl5_a0 dans f_ret5
  - dessin arrow fl5_a1 dans f_ret5
  - dessin arrow fl5_a2 dans f_ret5
- « Le raisonnement est simple : on calcule chaque x max, on garde le plus petit, et le réactif correspondant est celui qui s'épuise en premier. »
  - mark sur l_ret5 « le plus petit $x_{\text{max}}$ »
- « Pourquoi le plus petit ? Parce que la réaction s'arrête dès qu'un réactif manque : aller plus loin serait impossible. »
  - box sur l_ret5

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[2]{s3}.beats[2].do[0].text: 'réactif limitant' is not in the text (bold marks ** left out, spaces as written) ('t_tab3')
- s5 · suite · invalide : out_of_figure beats[0]: 'fl5_b2_b' goes 4 px outside figure 'f_ret5' (local frame 0..560 x 0..300); `fl5` box (x=55, y=17, w=1127, h=111) | out_of_figure beats[0]: 'fl5_b3_b' goes 307 px outside figure 'f_ret5' (local frame 0..560 x 0..300); `fl5` box (x=55, y=17, w=1127, h=111) | out_of_figure beats[0]: 'fl5_b3' goes 288 px outside figure 'f_ret5' (local frame 0..560 x 0..300); `fl5` box (x=55, …
- s5 · s5:reprise_1_partielle · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 1062

- Appels : 8, réparations : 3, escalades : 0
- Durée prévue : 3.3 min (plan), ≈ 3.8 min à la voix
- Coût : 0.0129 $
