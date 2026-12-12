# inge-sup-auto : Réponse d'un premier ordre à un échelon

- **Énoncé** : Automatique, école d'ingé : un système du premier ordre a pour fonction de transfert H(p) = 5 / (1 + 0,2 p). On lui applique un échelon d'entrée de 2 V. Donner la valeur finale de la sortie, la constante de temps, le temps de réponse à 5 %, et tracer l'allure de s(t).
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Lire un gain statique et une constante de temps dans H(p) ; Calculer la valeur finale pour un échelon ; Lier le temps de réponse à 5 % à la constante de temps ; Tracer l'allure d'une réponse indicielle du premier ordre

## Plan

1. Le système et ce qu'on cherche (explain, 40 s)
2. 1) La valeur finale (question, 45 s)
3. Pourquoi la valeur finale vaut 10 V (question, 35 s)
4. 2) La constante de temps (question, 40 s)
5. 3) Le temps de réponse à 5 % (question, 45 s)
6. 4) L'allure de s(t) (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le système et ce qu'on cherche

- « On a un système du premier ordre, de gain 5 et de constante de temps 0,2 s. On lui applique un échelon de 2 volts, et on veut trois choses : la valeur finale, la constante de temps, et le temps de réponse à 5 %. »
  - titre d'étape : Le système et ce qu'on cherche
  - texte : **Données** : $H(p) = \dfrac{5}{1 + 0{,}2\,p}$, échelon $E = 2$ V.
  - texte : **Cherché** : valeur finale, $\tau$, temps de réponse à 5 %, allure de $s(t)$.
- « Première chose à faire : mettre la fonction de transfert sous la forme standard, gain statique K sur un plus tau p. Le dénominateur donne la constante de temps. »
  - formule : $$H(p) = \frac{K}{1 + \tau p} \quad\Rightarrow\quad K = 5,\ \tau = 0{,}2\ \text{s}$$
  - box sur f_forme

## Étape 2 : 1) La valeur finale

- « Regardons maintenant la sortie après un temps très long. Au début elle monte, puis elle se stabilise, et on cherche le niveau où elle s'arrête. »
  - titre d'étape : 1) La valeur finale
  - texte : Quand $t$ devient très grand, $e^{-t/\tau} \to 0$.
- « Le terme exponentiel tend vers zéro, il disparaît de la formule. Il ne reste que le gain multiplié par l'amplitude de l'échelon. »
  - formule : $$s(\infty) = K\,E\,(1 - 0) = K\,E$$
- « Les deux nombres dont on a besoin sont au tableau : le gain K, déjà relevé dans la fonction de transfert, et l'échelon E. »
  - circle sur f_forme
  - texte : Échelon : $E = 2$ V, gain : $K = 5$.

Mot nouveau : **valeur finale** : Valeur vers laquelle la sortie se stabilise après un temps très long.

**Question** (calcul) : Quelle est la valeur finale de la sortie s, en volts ?
- Réponse attendue : 10 V (± 0), calcul : `K * E`
- Indice 1 : Le terme exponentiel est nul, il reste seulement gain fois échelon.
- Indice 2 : Le gain K est sans unité, l'échelon E est en volts.
- Solution :
  - « On pourrait penser que la sortie finale vaut simplement l'échelon, 2 volts. Mais le gain de 5 amplifie le signal : ce n'est pas 2 volts. »
    - texte : Erreur : $s(\infty) = E = 2$ V
    - strike : t_err
  - « La bonne valeur vient du produit : cinq fois deux font dix. La sortie se stabilise donc à dix volts. »
    - formule : $$s(\infty) = K\,E = 5 \times 2 = 10\ \text{V}$$
    - box sur f_sol

## Étape 3 : Pourquoi la valeur finale vaut 10 V

- « C'est bien ça : j'écris le résultat. »
  - formule : $$s(\infty) = K\,E = 5 \times 2 = 10\ \text{V}$$
- « Revenons à la constante de temps, le petit tau de tout à l'heure. Elle indique à quelle vitesse la sortie se rapproche de son niveau final. »
  - titre d'étape : Pourquoi la valeur finale vaut 10 V
  - texte : $\tau$ règle la **vitesse** de montée, pas le niveau.
- « Le niveau final, lui, ne vient que du gain et de l'échelon. Le terme exponentiel s'éteint quelle que soit la valeur de tau. »
  - formule : $$s(\infty) = K\,E$$
  - circle sur f_niveau
- « Prenons maintenant un système plus lent, dont la constante de temps double et vaut 0,4 seconde. »
  - texte : Si $\tau$ double : $\tau = 0{,}4$ s, avec $K$ et $E$ inchangés.
- « Le gain et l'échelon n'ont pas bougé, on a seulement ralenti la montée. Tau n'apparaît plus dans la valeur finale. »

Mot nouveau : **constante de temps** : Durée qui fixe la vitesse de montée de la réponse du système.

**Question** (predire) : Si la constante de temps double, la valeur finale de $s$ change-t-elle ?
  - 1. elle reste 10 V
  - 2. elle double, 20 V
  - 3. elle diminue
- Réponse attendue : choix 1 : elle reste 10 V
- Indice 1 : Regarde quelles grandeurs restent dans la formule de la valeur finale.
- Solution :
  - « On pourrait penser qu'une sortie plus lente monte plus haut, donc 20 volts. C'est faux : la vitesse change, le niveau atteint reste le même. »
    - texte : Erreur : $s(\infty) = 2 \times 10 = 20$ V
    - strike : t_err2
  - « La bonne réponse : la valeur finale ne dépend que de K et de E, donc elle reste à dix volts. »
    - formule : $$s(\infty) = K\,E = 5 \times 2 = 10\ \text{V}$$
    - tick sur f_fin

## Étape 4 : 2) La constante de temps

- « C'est bien ça : j'écris la réponse. »
  - formule : $$s(\infty) = K\,E = 5 \times 2 = 10\ \text{V}$$
- « Passons à la constante de temps. Elle se lit directement dans le dénominateur : tau vaut 0,2 seconde, comme écrit au tableau. »
  - titre d'étape : 2) La constante de temps
  - circle sur f_forme
- « Tau est le temps au bout duquel la sortie a parcouru une partie de sa montée. Regardons ce qu'elle vaut à cet instant précis. »
  - texte : À $t = \tau$ : $e^{-t/\tau} = e^{-1} \approx 0{,}37$.
- « Dans la formule de s(t), on remplace donc le terme exponentiel par zéro virgule trente-sept, et on garde le gain et l'échelon. »
  - formule : $$s(\tau) = K\,E\,(1 - e^{-1})$$

Mot nouveau : **63 %** : Part de la valeur finale atteinte par la sortie à l'instant tau.

**Question** (calcul) : Quelle est la valeur de s à t = τ, en volts ?
- Réponse attendue : 6.32 V (± 0.13), calcul : `K * E * (1 - exp(-1))`
- Indice 1 : Le terme entre parenthèses vaut 1 moins 0,37.
- Indice 2 : Le produit K fois E donne la valeur finale, 10 V.
- Solution :
  - « On pourrait penser que s vaut 10 fois 0,37, soit environ 3,7 volts. Mais c'est le terme exponentiel qu'il faut retrancher de 1, pas garder seul. »
    - texte : Erreur : $s(\tau) = 10 \times 0{,}37 = 3{,}7$ V
    - strike : t_err3
  - « Avec 1 moins 0,37, on obtient 0,63, puis dix fois 0,63 : à tau, la sortie a atteint environ 63 % de sa valeur finale. »
    - formule : $$s(\tau) = 10 \times (1 - 0{,}37) \approx 6{,}3\ \text{V}$$
    - box sur f_sol2

## Étape 5 : 3) Le temps de réponse à 5 %

- « C'est bien ça : j'écris le résultat. »
  - formule : $$s(\tau) = 10 \times (1 - 0{,}37) \approx 6{,}3\ \text{V}$$
- « Le temps de réponse, c'est le moment à partir duquel la sortie reste dans une bande autour de sa valeur finale. Ici la bande est de 5 %. »
  - titre d'étape : 3) Le temps de réponse à 5 %
  - texte : Bande à 5 % : de $9{,}5$ V à $10{,}5$ V, soit $\pm 0{,}5$ V autour de $10$ V.
- « L'écart à la valeur finale vaut K E fois e moins t sur tau. On veut que cet écart soit inférieur à 0,5 volt. »
  - formule : $$\text{écart} = K\,E\,e^{-t/\tau} \le 0{,}5\ \text{V}$$
  - circle sur f_ecart
- « Plus on attend, plus l'exponentielle diminue : on cherche donc le temps t où e moins t sur tau tombe sous 0,05. »
  - texte : $e^{-t/\tau} \le 0{,}05$
  - mark sur t_rappel « $e^{-t/\tau} \le 0{,}05$ »

Mot nouveau : **temps de réponse à 5 %** : Durée au bout de laquelle la sortie reste dans une bande de 5 % autour de sa valeur finale.

**Question** (completer) : Au bout de combien de temps, en secondes, la sortie reste-t-elle dans la bande de 5 % ?
- Réponse attendue : 0.6 s (± 0.012), calcul : `3 * tau`
- Indice 1 : Pense au nombre de constantes de temps nécessaires pour que e moins t sur tau tombe sous 0,05.
- Solution :
  - « On pourrait penser que le temps de réponse est tout simplement tau, soit 0,2 seconde. Mais à tau, la sortie n'a atteint que 63 % : elle est encore loin de la bande. »
    - texte : Erreur : temps de réponse $= \tau = 0{,}2$ s
    - strike : t_err4
  - « Il faut environ trois constantes de temps, car e moins trois vaut environ 0,05. Donc le temps de réponse vaut trois fois tau, soit 0,6 seconde. »
    - formule : $$t_{5\%} = 3\,\tau = 3 \times 0{,}2 = 0{,}6\ \text{s}$$
    - box sur f_sol3

## Étape 6 : 4) L'allure de s(t)

- « C'est bien ça : j'écris le résultat. »
  - formule : $$t_{5\%} = 3\,\tau = 3 \times 0{,}2 = 0{,}6\ \text{s}$$
- « Il reste à voir comment s(t) évolue au cours du temps. On trace la sortie en fonction de t, avec les axes de la figure à droite. »
  - titre d'étape : 4) L'allure de s(t)
  - texte : Axe horizontal : le temps $t$ en s. Axe vertical : la sortie $s$ en V.
  - figure f_graph (560×478) : vide, remplie ensuite
  - dessin axes ax dans f_graph ; étiquettes : t (s) · s (V)
- « On part de zéro à l'instant initial, et on observe la pente de la sortie au début, puis sa pente plus tard. »
  - texte : Pente au départ : $\dfrac{K\,E}{\tau} = \dfrac{10}{0{,}2} = 50$ V/s.

**Question** (predire) : Quelle est l'allure de la courbe de s(t) ?
  - 1. monte puis se stabilise
  - 2. monte sans jamais s'arrêter
  - 3. descend vers zéro
- Réponse attendue : choix 1 : monte puis se stabilise
- Indice 1 : Regarde ce qui se passe quand t devient très grand, dans le terme exponentiel.
- Solution :
  - « On pourrait penser que la sortie continue à monter sans fin, comme une droite. Mais le terme exponentiel disparaît, la pente s'annule, et la sortie reste à dix volts. »
    - texte : Erreur : $s(t)$ croît sans limite
    - strike : t_err5
  - « La bonne allure : une montée rapide au début, puis un palier à dix volts. »
    - dessin curve s_curve dans f_graph ; courbes : y = 10*(1-exp(-x/0.2)) sur [0.0, 1.2]
    - tick sur s_curve

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** monte puis se stabilise
- « Voici la méthode à retenir pour un premier ordre soumis à un échelon. Elle tient en quelques gestes simples, réutilisables sur d'autres exercices. »
  - titre d'étape : À retenir
  - liste : Lire le gain K et la constante de temps τ dans la forme K / (1 + τp). ; La valeur finale vaut K × E, indépendante de τ. ; À t = τ, la sortie a atteint environ 63 % de sa valeur finale. ; Le temps de réponse à 5 % vaut environ 3 τ. ; La courbe monte vite au début, puis se stabilise en palier.
- « Retiens surtout que τ règle la vitesse, et que le gain K règle le niveau final. »
  - mark sur l_retenir « la constante de temps τ »
- « Si tu relis la courbe, tu dois retrouver ces trois repères : le palier à dix volts, le point à 63 %, et le temps de 0,6 seconde. »
  - underline sur l_retenir « palier »

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : question: question_rule: step `s5` (qcm): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s5 · s5:reprise_1 · invalide : question: question_rule: step `s5` (calcul): the previous question was `calcul` too: never the same genre twice in a row, take `predire`, `qcm`, `completer`
- s7 · suite · invalide : schema: steps[6]{s7}.beats[1].do[0].text: 'τ règle la vitesse' is not in the text (bold marks ** left out, spaces as written) ('l_retenir')

- Appels : 10, réparations : 3, escalades : 0
- Durée prévue : 4.6 min (plan), ≈ 5.7 min à la voix
- Coût : 0.0189 $
- Rythme et étiquettes : lesson ≈ 5.3 min of voice (target 3 to 4 min for moyen) ; plan of 4.6 min (target 3 to 4 min)
- Usage du tableau (signalé) : situation: the exercise draws nothing at step 1 ; fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 0 at most) ; geste: 7 of 11 gestures aim at what the same beat just wrote
