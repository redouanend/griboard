# inge-sup-auto : Premier ordre : gain statique, constante de temps, temps de réponse

- **Énoncé** : Automatique, école d'ingé : un système du premier ordre a pour fonction de transfert H(p) = 5 / (1 + 0,2 p). On lui applique un échelon d'entrée de 2 V. Donner la valeur finale de la sortie, la constante de temps, le temps de réponse à 5 %, et tracer l'allure de s(t).
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier le gain statique K et la constante de temps τ ; Calculer la valeur finale d'un système du premier ordre soumis à un échelon ; Calculer le temps de réponse à 5 % ; Tracer l'allure de la réponse s(t)

## Plan

1. Le problème (explain, 40 s)
2. Identifier K et τ (question, 40 s)
3. Valeur finale de la sortie (question, 40 s)
4. Temps de réponse à 5 % (question, 45 s)
5. Allure de s(t) (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « La forme générale d'un premier ordre est un gain K sur un plus tau p. En identifiant terme à terme, on lit directement K et tau. »
  - formule : $$H(p) = \dfrac{K}{1 + \tau p}$$
  - formule : $$\dfrac{5}{1 + 0{,}2\,p} \;\Rightarrow\; K = 5,\quad \tau = 0{,}2\ \text{s}$$
  - box sur f_id
- « La forme générale d'un premier ordre est un gain K sur un plus tau p. En identifiant terme à terme, on lit directement K et tau. »
  - texte : **Données** : $H(p) = \dfrac{5}{1+0{,}2\,p}$, échelon d'entrée $e(t) = 2$ V.
  - texte : **Cherché** : $s_\infty$, $\tau$, $t_{5\%}$ et l'allure de $s(t)$.
  - box sur f_id

## Étape 2 : Identifier K et τ

- « On a lu K et τ d'un coup d'œil. Vérifions pourquoi cette lecture est juste, en regardant ce que vaut H quand p est nul. »
  - titre d'étape : 2. Identifier K et τ
  - texte : Pour $p = 0$, on regarde $H(0)$.
- « Quand p vaut zéro, le terme τp disparaît au dénominateur. Il ne reste que K, le gain statique. »
  - formule : $$H(0) = \dfrac{K}{1 + \tau \cdot 0} = K$$
  - underline sur f_p0
- « Le coefficient qui multiplie p dans le dénominateur, lui, donne la constante de temps τ, exprimée en secondes. »
  - texte : Dans le dénominateur, le coefficient de $p$ est $\tau$, en secondes.
- « Tu as maintenant la règle : le nombre seul est le gain, le coefficient de p est le temps. À toi de jouer. »

Mot nouveau : **gain statique** : Rapport entre la sortie et l'entrée quand le régime permanent est atteint.

**Question** (qcm) : Dans $H(p) = \dfrac{5}{1+0{,}2\,p}$, quelle est la constante de temps τ ?
  - 1. 0,2 s
  - 2. 5
  - 3. 1
- Réponse attendue : choix 1 : 0,2 s
- Indice 1 : Regarde le nombre qui multiplie p dans le dénominateur.
- Solution :
  - « On pourrait penser à 5, parce que c'est le nombre du haut. Mais 5 est le gain K : τ est le coefficient de p, donc 0,2 s. »
    - texte : Erreur fréquente : 5 est K, pas τ.
    - formule : $$\tau = 0{,}2\ \text{s}$$
    - box sur f_tau

## Étape 3 : Valeur finale de la sortie

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\tau = 0{,}2\ \text{s}$$
- « Passons à la valeur finale : c'est la valeur que prend la sortie quand elle ne bouge plus, une fois le régime permanent atteint. »
  - titre d'étape : 3. Valeur finale de la sortie
  - texte : **Cherché** : la valeur finale $s_\infty$ de la sortie, en volts.
- « On connaît déjà le gain statique K, qui vaut 5. Il reste à savoir ce que l'entrée impose à la sortie. »
  - texte : Gain statique : $K = 5$. Entrée : échelon de $E = 2$ V.
- « Le gain agit sur l'entrée, puis la sortie se stabilise à une valeur finale. Tout est écrit au tableau. »
  - underline sur t_gain
- « À toi de jouer. »

**Question** (calcul) : Quelle est la valeur finale $s_\infty$ de la sortie, en volts ?
- Réponse attendue : 10 V (± 0), calcul : `E * K`
- Indice 1 : Le gain K multiplie l'entrée : quelle est la valeur de l'entrée ?
- Solution :
  - « On pourrait penser à 5 V, parce que c'est le gain. Mais le gain multiplie l'entrée : 5 × 2 donne 10 V. »
    - texte : Erreur fréquente : 5 est le gain, pas la sortie.
    - formule : $$s_\infty = K \cdot E = 5 \times 2 = 10\ \text{V}$$
    - box sur f_sinf

## Étape 4 : Temps de réponse à 5 %

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 10 V
- « Passons au temps de réponse à 5 %. C'est le moment où la sortie est à moins de 5 % de sa valeur finale, et elle y reste. »
  - titre d'étape : 4. Temps de réponse à 5 %
  - texte : **Cherché** : le temps $t_{5\%}$ pour que la sortie soit à 5 % près de $s_\infty$.
- « Pour un premier ordre, la sortie suit une exponentielle. Il faut donc écrire la formule de s(t) avant de chercher le moment. »
  - formule : $$s(t) = s_\infty\left(1 - e^{-t/\tau}\right)$$
- « Être à 5 % de la valeur finale veut dire qu'il reste 5 % à parcourir. Ce reste s'écrit avec l'exponentielle. »
  - formule : $$e^{-t/\tau} = 0{,}05$$
  - underline sur f_reste
- « On connaît τ, il reste à traduire ce reste en nombre de constantes de temps. À toi de jouer. »

Mot nouveau : **temps de réponse** : Durée nécessaire à la sortie pour rester dans une marge autour de sa valeur finale.

**Question** (predire) : Quel est le temps de réponse $t_{5\%}$, en secondes ?
- Réponse attendue : 0.6 s (± 0.01), calcul : `3 * tau`
- Indice 1 : Il faut un nombre entier de τ : essaie 3, puis calcule e^(−3).
- Solution :
  - « On pourrait penser à τ, soit 0,2 s, parce que c'est la constante de temps. Mais à un τ, la sortie n'a fait que 63 % du chemin : il en faut trois. »
    - texte : Erreur fréquente : τ seul ne suffit pas, il reste 37 % à parcourir.
    - formule : $$e^{-3} \approx 0{,}05$$
    - formule : $$t_{5\%} = 3\tau = 3 \times 0{,}2 = 0{,}6\ \text{s}$$
    - box sur f_t5

## Étape 5 : Allure de s(t)

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,6 s
- « Dernière étape : l'allure de la courbe. Imagine une montée qui ralentit à mesure qu'elle se rapproche d'un palier horizontal. »
  - titre d'étape : 5. Allure de s(t)
  - texte : Allure de la sortie $s(t)$ : départ à zéro, puis palier.
  - figure fig_s5 (560×448) : vide, remplie ensuite
  - dessin axes ax5 dans fig_s5 ; étiquettes : t (s) · s (V)
  - dessin curve c5 dans fig_s5 ; courbes : y = 10 * (1 - exp(-x / 0.2)) sur [0.0, 1.2]
  - dessin line reg dans fig_s5
  - texte dans fig_s5 : 10 V
  - underline sur lbl_reg
  - highlight c5
- « Le palier horizontal, à dix volts, est la valeur finale. La courbe part de zéro, monte vite, puis s'aplatit en s'en approchant. »
  - underline sur lbl_reg
  - highlight c5
- « Repère maintenant le temps τ, soit 0,2 seconde, sur l'axe horizontal, avec un trait vertical. »
  - dessin line vt dans fig_s5
  - formule : $$t = \tau = 0{,}2\ \text{s}$$
- « Il reste à savoir quelle part du palier la sortie a déjà atteinte à ce moment-là. À toi de jouer. »

**Question** (calcul) : Après un temps τ, quelle part (en %) de la valeur finale la sortie a-t-elle atteinte ?
- Réponse attendue : 63 % (± 1), calcul : `100 * (1 - exp(-1))`
- Indice 1 : Regarde la courbe au point où le trait vertical la coupe.
- Solution :
  - « On pourrait penser à 37 %, parce que e^(−1) vaut environ 0,37. Mais 0,37 est ce qui reste à parcourir : la sortie a fait 63 % du chemin. »
    - texte : Erreur fréquente : 37 % est ce qui reste, pas ce qui est atteint.
    - formule : $$s(\tau) = 10\,(1 - e^{-1}) \approx 6{,}3\ \text{V}$$
    - tick sur f_s_tau

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 63 %
- « Pour finir, retiens les idées clés d'un premier ordre. Tout découle d'une seule forme : un gain K sur un plus τp. »
  - titre d'étape : 6. À retenir
  - formule : $$H(p) = \dfrac{K}{1 + \tau p}$$
  - underline sur f_rec
- « Le gain K donne la valeur finale, s∞ égale K fois E, soit dix volts. Le coefficient de p donne τ, en secondes. »
  - liste : Gain : $s_\infty = K \cdot E = 10$ V ; Constante de temps : $\tau = 0{,}2$ s
  - tick sur l_rec
- « À 5 %, la sortie est atteinte après trois constantes de temps : t vaut trois tau, soit six dixièmes de seconde. »
  - formule : $$t_{5\%} = 3\tau = 0{,}6\ \text{s}$$
  - box sur f_rec2
- « La courbe monte vite au début, puis ralentit en se rapprochant de son palier. Avec ces repères, tu sais tracer s(t). »
  - figure fig_ret (560×200) : vide, remplie ensuite
  - dessin group bloc dans fig_ret
  - texte dans fig_ret : H(p) = K / (1 + τp)
  - mark sur f_rec

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : schema: steps[4]{s5}.beats[0].do[6].el{lbl_reg}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[4]{s5}.beats[2].do[0].el{vt}: in cahier layout a drawing goes in a figure: put 'vt' in the items of a figure, or add "in": "<figure id>"

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 4.5 min à la voix
- Coût : 0.0156 $
- Rythme et étiquettes : lesson ≈ 4.2 min of voice (target 3 to 4 min for moyen) ; steps with fewer than 3 or more than 6 beats: ['s1']
