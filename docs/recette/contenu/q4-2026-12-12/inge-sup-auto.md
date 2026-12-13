# inge-sup-auto : Premier ordre : valeur finale, constante de temps et temps de réponse

- **Énoncé** : Automatique, école d'ingé : un système du premier ordre a pour fonction de transfert H(p) = 5 / (1 + 0,2 p). On lui applique un échelon d'entrée de 2 V. Donner la valeur finale de la sortie, la constante de temps, le temps de réponse à 5 %, et tracer l'allure de s(t).
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier gain statique et constante de temps d'un premier ordre ; Déduire la valeur finale d'une réponse à un échelon ; Calculer le temps de réponse à 5 % ; Tracer l'allure de la réponse indicielle

## Plan

1. Le système et ce qu'on cherche (explain, 35 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Valeur finale de la sortie (question, 40 s)
4. Méthode : le gain statique (question, 25 s)
5. 2) Constante de temps (question, 40 s)
6. 3) Temps de réponse à 5 % (question, 45 s)
7. 4) Allure de s(t) et pièges (question, 40 s)
8. À retenir (explain, 25 s)

## Étape 1 : Le système et ce qu'on cherche

- « On a un système du premier ordre, avec un gain et une constante de temps. Son entrée est un échelon de deux volts : on l'allume d'un coup à l'instant zéro. »
  - titre d'étape : 1. Le système et ce qu'on cherche
  - texte : $H(p) = \dfrac{5}{1 + 0{,}2\,p}$, entrée échelon $E = 2$ V.
  - figure fig_sys (560×399) : vide, remplie ensuite
  - dessin group bloc_e_b dans fig_sys
  - texte dans fig_sys : E(p) = 2/p
  - dessin group bloc_h_b dans fig_sys
  - texte dans fig_sys : H(p)
  - dessin group bloc_s_b dans fig_sys
  - texte dans fig_sys : S(p)
  - dessin arrow bloc_a0 dans fig_sys
  - dessin arrow bloc_a1 dans fig_sys
- « On cherche trois choses : la valeur finale de la sortie, la constante de temps, puis le temps de réponse à cinq pour cent. »
  - texte : **Cherché** : $s(\infty)$, $\tau$, $t_{5\%}$.
  - box sur t_cherche

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Le système est en place, et on veut savoir où se stabilise la sortie. Regardons le bloc de sortie S(p), dans la figure. »
  - texte dans fig_sys : $t \to \infty$ : que vaut $s$ ?
- « Le gain est lu dans H(p) : il vaut cinq. L'entrée reste à deux volts pendant tout l'essai. »
  - formule : $$K = 5 \qquad E = 2\ \text{V}$$
  - underline sur f_donn
- « La sortie ne varie plus en régime permanent, et on veut sa valeur à ce moment-là. »
- « Avant de calculer, il faut choisir la bonne démarche. »

Mot nouveau : **régime permanent** : État où la sortie ne varie plus, alors que l'entrée reste constante.

**Question** (methode) : Pour trouver la valeur finale de la sortie, quelle démarche choisis-tu ?
  - 1. Diviser l'entrée 2 V par le gain 5
  - 2. Remplacer p par 0 dans H(p), puis multiplier par 2 V
  - 3. Calculer s(0) en prenant t = 0
- Réponse attendue : choix 2 : Remplacer p par 0 dans H(p), puis multiplier par 2 V
- Indice 1 : Pense à ce que le gain fait à l'entrée en régime permanent.
- Solution :
  - « On pourrait penser à diviser l'entrée par le gain. Mais un gain de cinq amplifie : la sortie doit être plus grande que l'entrée, pas plus petite. »
    - texte : On pourrait penser : 2 / 5 = 0,4 V
    - strike : t_err
  - « La bonne démarche : en régime permanent, on remplace p par zéro dans H(p), puis on multiplie par l'échelon. »
    - formule : $$s(\infty) = H(0) \times E$$
    - box sur f_meth

## Étape 3 : 1) Valeur finale de la sortie

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Remplacer p par 0 dans H(p), puis multiplier par 2 V
- « Reprenons la méthode trouvée : on remplace p par zéro dans H(p), puis on multiplie le résultat par l'échelon. »
  - texte dans fig_sys : H(0) = K
- « Quand p vaut zéro, le dénominateur vaut un : H(0) se réduit donc au gain statique K. »
  - formule : $$H(0) = \dfrac{K}{1 + 0{,}2 \times 0} = K$$
  - underline sur f_h0
- « L'entrée reste à deux volts en régime permanent, et la sortie se calcule avec ce gain et cet échelon. »
  - mark sur f_donn

**Question** (calcul) : Quelle est la valeur finale $s(\infty)$, en volts ?
- Réponse attendue : 10 V (± 0), calcul : `K * E`
- Indice 1 : Le gain vaut 5 et l'entrée vaut 2 V : multiplie les deux.
- Solution :
  - « On pourrait penser à additionner le gain et l'entrée. Mais une sortie qui vaut 7 V ne vient pas d'un produit : la règle est une multiplication. »
    - texte : On pourrait penser : 5 + 2 = 7 V
    - strike : t_err2
  - « Le gain multiplie l'échelon : la valeur finale vaut dix volts. »
    - formule : $$s(\infty) = H(0) \times E = 5 \times 2 = 10\ \text{V}$$
    - box sur f_sinf

## Étape 4 : Méthode : le gain statique

- « C'est bien ça : j'écris le résultat. »
  - formule : $$s(\infty) = H(0) \times E = 5 \times 2 = 10\ \text{V}$$
- « Une remarque avant de passer à la suite : le gain statique K vient de H(0), la valeur de H quand p vaut zéro. »
  - texte : Gain statique : $K = H(0)$
  - box sur t_rappel_k
- « Ce gain décrit ce que le système fait une fois le régime permanent atteint, quand l'entrée ne change plus. »
  - mark sur t_rappel_k « Gain statique »

**Question** (qcm) : Quand p tend vers l'infini, H(p) tend vers quelle valeur ?
  - 1. Vers le gain K
  - 2. Vers zéro
  - 3. Vers l'infini
- Réponse attendue : choix 2 : Vers zéro
- Indice 1 : Regarde ce qui se passe au dénominateur quand p devient très grand.
- Solution :
  - « On pourrait penser que H tend vers le gain. Mais avec p très grand, le dénominateur explose : la fraction tend vers zéro, pas vers K. »
    - texte : On pourrait penser : H(∞) = K
    - strike : t_err3
  - « Ainsi H(∞) vaut zéro : le gain statique se lit en p = 0, et non à l'infini. »
    - formule : $$\lim_{p\to\infty} H(p) = 0$$
    - box sur f_hinf

## Étape 5 : 2) Constante de temps

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Vers zéro
- « Passons à la constante de temps. Elle décide à quelle vitesse la sortie rejoint sa valeur finale. »
  - texte dans fig_sys : Dénominateur de H(p) : $1 + 0{,}2\,p$
- « Pour un premier ordre, le dénominateur s'écrit toujours sous la forme un plus tau fois p. Le tau se lit devant la lettre p. »
  - formule : $$H(p) = \dfrac{K}{1 + \tau\,p}$$
  - underline sur f_forme

Mot nouveau : **constante de temps** : Durée caractéristique qui fixe la rapidité de la réponse d'un système.

**Question** (methode) : Quelle démarche permet de trouver la constante de temps $\tau$ ?
  - 1. Lire le coefficient devant p au dénominateur
  - 2. Prendre le gain K = 5 comme τ
  - 3. Diviser le gain K par 0,2
- Réponse attendue : choix 1 : Lire le coefficient devant p au dénominateur
- Indice 1 : Compare H(p) à la forme générale : quel nombre se trouve devant p ?
- Solution :
  - « On pourrait penser que τ est le gain, car c'est le nombre le plus visible. Mais un gain n'a pas d'unité de temps, alors qu'une constante de temps s'exprime en secondes. »
    - texte : On pourrait penser : τ = K = 5 s
    - strike : t_err4
  - « La bonne démarche : on identifie le coefficient de p au dénominateur, la forme 1 + τp étant celle d'un premier ordre. »
    - formule : $$\tau = \text{coefficient de } p \text{ au dénominateur}$$
    - box sur f_tau_m

## Étape 6 : 3) Temps de réponse à 5 %

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Lire le coefficient devant p au dénominateur
- « Passons au temps de réponse à cinq pour cent : c'est le moment où la sortie est entrée dans une bande autour de sa valeur finale. »
- « Après une constante de temps, la sortie d'un premier ordre a déjà parcouru environ soixante-trois pour cent de son chemin. »
  - formule : $$s(t) = s(\infty)\left(1 - e^{-t/\tau}\right)$$
  - underline sur f_exp

Mot nouveau : **temps de réponse à 5 %** : Durée au bout de laquelle la sortie reste dans une bande de 5 % autour de sa valeur finale.

**Question** (methode) : Pour trouver le temps de réponse à 5 %, quelle démarche choisis-tu avec $\tau = 0{,}2$ s ?
  - 1. Multiplier τ par 3
  - 2. Multiplier τ par 5
  - 3. Diviser τ par 3
- Réponse attendue : choix 1 : Multiplier τ par 3
- Indice 1 : Cherche le multiple de τ pour lequel l'exponentielle e^(−t/τ) tombe à environ 5 %.
- Solution :
  - « On pourrait penser à multiplier τ par 5. Mais à cinq τ, l'écart restant vaut environ 0,7 % : la sortie est déjà entrée dans la bande un peu plus tôt. »
    - texte : On pourrait penser : t = 5τ
    - strike : t_err5
  - « La bonne démarche : e^(−3) vaut environ 5 %, donc le temps de réponse vaut trois constantes de temps, soit 0,6 s. »
    - formule : $$t_{5\%} = 3\tau = 3 \times 0{,}2 = 0{,}6\ \text{s}$$
    - box sur f_t5

## Étape 7 : 4) Allure de s(t) et pièges

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Multiplier τ par 3
- « Traçons maintenant l'allure de la sortie dans le temps, à partir de la formule qu'on vient d'écrire. »
  - figure fig_s (560×448) : vide, remplie ensuite
  - dessin axes ax_s dans fig_s ; étiquettes : t (s) · s (V)
  - dessin curve s_curve dans fig_s ; courbes : y = 10 * (1 - exp(-x / 0.2)) sur [0.0, 't']
  - dessin point s_dot dans fig_s
  - texte : Courbe : $s(t)$ part de zéro et monte vers $s(\infty)$.
- « La tangente à l'origine coupe l'asymptote au bout d'une constante de temps. Sa pente vaut donc la valeur finale divisée par tau. »
  - formule : $$s'(0) = \dfrac{s(\infty)}{\tau}$$
  - underline sur f_pente

**Question** (calcul) : Quelle est la pente de $s(t)$ à l'origine, en V/s ?
- Réponse attendue : 50 V/s (± 0), calcul : `10 / tau`
- Indice 1 : La valeur finale vaut 10 V et τ vaut 0,2 s : fais le quotient des deux.
- Solution :
  - « On pourrait penser à prendre la valeur finale, 10 V. Mais une pente s'exprime en volts par seconde, pas en volts seuls. »
    - texte : On pourrait penser : pente = 10 V
    - strike : t_err6
  - « On divise par tau : dix volts sur zéro virgule deux seconde donnent cinquante volts par seconde. »
    - formule : $$s'(0) = \dfrac{10}{0{,}2} = 50\ \text{V/s}$$
    - box sur f_pente_val

## Étape 8 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$s'(0) = \dfrac{10}{0{,}2} = 50\ \text{V/s}$$
- « On garde la méthode, pas les nombres. Pour un premier ordre, on commence par lire le gain et la constante de temps dans la fonction de transfert. »
  - titre d'étape : 5. À retenir
  - liste : Lire K = H(0) et τ, le coefficient de p au dénominateur. ; Valeur finale : s(∞) = K × E, la sortie ne varie plus. ; Temps de réponse à 5 % : t = 3τ, car e^(−3) vaut environ 5 %. ; Pente à l'origine : s'(0) = s(∞) / τ.
- « Le gain se lit en p égal zéro, et le temps de réponse se lit dans la constante de temps. »
  - underline sur l_retenir « Lire K = H(0) et τ »
- « Dans cet exercice, la sortie a donc une valeur finale, une vitesse de montée et une durée de réponse, tous liés à τ. »
- « Retiens bien cette méthode : elle marche pour tout premier ordre, avec un autre gain ou une autre constante de temps. »
  - mark sur l_retenir « t = 3τ »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[3]{s3}.beats[1].do[0].text: 'régime permanent' is not in the text (bold marks ** left out, spaces as written) ('t_rappel_k')
- s6 · suite · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 610 ; around char 610: «…t","on":"ax_s","x":"t","y":"s","color":"#2E86C1","role":"water"}]},"fade":false}⟦ici⟧},{"do":"draw","el":{"type":"text","id":"t_allure","text":"Courbe : $s(t)$ part …»
- s7 · suite · invalide : schema: steps[7]{s7}.beats[3].do[0].text: 'tous liés à τ' is not in the text (bold marks ** left out, spaces as written) ('l_retenir')

Retiré par le code :

- s2_m : 't_meth' left out
- s5 : 't_bande' left out

- Appels : 11, réparations : 3, escalades : 0
- Durée prévue : 4.9 min (plan), ≈ 5.8 min à la voix
- Coût : 0.0214 $
- Rythme et étiquettes : lesson ≈ 5.3 min of voice (target 3 to 4 min for moyen) ; plan of 4.9 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 13 of 17 gestures aim at what the same beat just wrote ; box: more than one box in s3
