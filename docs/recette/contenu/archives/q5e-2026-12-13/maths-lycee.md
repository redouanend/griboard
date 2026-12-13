# maths-lycee : La dérivée : la vitesse de changement

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Pente moyenne d'une courbe ; Limite du taux d'accroissement ; Tangente et nombre dérivé

## Plan

1. Une courbe qui monte (explain, 40 s)
2. La pente d'une sécante (explain, 50 s)
3. À toi : La pente d'une sécante (question, 45 s)
4. La tangente, pente instantanée (question, 50 s)
5. Le nombre dérivé (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Une courbe qui monte

- « La dérivée sert à mesurer à quelle vitesse une grandeur change, à un instant précis. Imagine l'eau qui monte dans un verre. »
  - titre d'étape : 1. Une courbe qui monte
  - texte : La dérivée : **la vitesse de changement** d'une grandeur, à un instant précis.
  - figure fig_cone (560×448) : vide, remplie ensuite
  - dessin axes ax dans fig_cone ; étiquettes : t (s) · h (cm)
  - dessin curve c dans fig_cone ; courbes : y = x^2 sur [0.0, 4.0]
- « Sur cette courbe, la hauteur h dépend du temps t. Plus la courbe est raide, plus l'eau monte vite. »
  - texte : Plus la courbe est **raide**, plus ça change vite.
  - mark sur t_courbe « raide »

## Étape 2 : La pente d'une sécante

- « Pour mesurer une vitesse moyenne, on prend deux points de la courbe, puis on regarde comment la hauteur change entre eux. »
  - titre d'étape : 2. La pente d'une sécante
  - dessin point pa dans fig_cone
  - texte dans fig_cone : A
- « Le point B est à trois secondes, et sa hauteur est de neuf centimètres. »
  - dessin point pb dans fig_cone
  - texte dans fig_cone : B
- « La droite qui relie A et B s'appelle une sécante : elle coupe la courbe en deux points. »
  - dessin line sec dans fig_cone
  - texte : **Sécante** : droite qui coupe la courbe en deux points.
- « Sa pente se calcule comme un rapport : la variation de h divisée par la variation de t. »
  - formule : $$\frac{\Delta h}{\Delta t} = \frac{9 - 1}{3 - 1}$$
- « Donc la pente moyenne entre A et B vaut quatre centimètres par seconde. »
  - texte : Pente moyenne entre A et B : **4 cm/s**
  - underline sur t_res « 4 cm/s »

Mot nouveau : **sécante** : Droite qui coupe une courbe en deux points.

## Étape 3 : À toi : La pente d'une sécante

- « Reprenons la même idée sur deux autres points, pour voir si la méthode tient toujours. »
  - titre d'étape : À toi : La pente d'une sécante
- « Le point C est à une demi-seconde, à un quart de centimètre de haut. Le point D est plus loin. »
  - dessin point pd dans fig_cone
  - texte dans fig_cone : D
- « Je relie C et D par une sécante, et je note ce qui change entre les deux points. »
  - texte : Sécante **CD**
- « La pente se lit toujours comme la variation de h divisée par la variation de t, entre les deux points. »
  - formule : $$\frac{\Delta h}{\Delta t} = \frac{h_D - h_C}{t_D - t_C}$$

**Question** (calcul) : Quelle est la pente moyenne entre C et D, en cm/s ?
- Réponse attendue : 3 cm/s (± 0), calcul : `(6.25-0.25)/(2.5-0.5)`
- Indice 1 : Repère la hauteur de C et celle de D, puis la différence des temps.
- Solution :
  - « On pourrait penser à diviser 6 par 2,5, ce qui donne 2,4. C'est faux : 2,5 est un temps, pas une variation de t. »
    - texte : On pourrait penser : 6 / 2,5 = 2,4
    - strike : t_err
  - « La variation de t vaut 2,5 moins 0,5, soit 2 secondes. La variation de h vaut 6,25 moins 0,25, soit 6 centimètres. Donc la pente vaut 3 cm/s. »
    - formule : $$\frac{6{,}25 - 0{,}25}{2{,}5 - 0{,}5} = \frac{6}{2} = 3\ \text{cm/s}$$
    - box sur f_sol2

**Élève simulé (erreur)** : réponse « 2,4 » (fausse, erreur prévue : « 2,4 » (on divise par le temps de D au lieu de la variation de t)) → indice 1 vu : « Tu as trouvé « 2,4 » : on divise par le temps de D au lieu de la variation de t. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 2,4. C'est une erreur fréquente : tu as divisé par le temps de D, alors qu'il faut diviser par la variation de t. »
  - « Prenons un autre exemple, avec F à une seconde et G à quatre secondes. Le dénominateur est bien la différence, trois secondes, et pas quatre. »

## Étape 4 : La tangente, pente instantanée

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{6{,}25 - 0{,}25}{2{,}5 - 0{,}5} = \frac{6}{2} = 3\ \text{cm/s}$$
- « Tout à l'heure, tu as répondu 2,4. C'est une erreur fréquente : tu as divisé par le temps de D, alors qu'il faut diviser par la variation de t. »
  - texte : Ta réponse : 2,4. On a divisé par un temps seul, pas par Δt.
- « Prenons un autre exemple, avec F à une seconde et G à quatre secondes. Le dénominateur est bien la différence, trois secondes, et pas quatre. »
  - formule : $$\frac{\Delta h}{\Delta t} = \frac{7 - 1}{4 - 1} = 2\ \text{cm/s}$$
- « Gardons le point A et rapprochons peu à peu le point B. Je place un point E, plus proche de A, et je trace la sécante AE. »
  - titre d'étape : 3. La tangente, pente instantanée
  - dessin point pe dans fig_cone
  - dessin line sec_ae dans fig_cone
- « Les deux points A et E sont proches. La sécante AE est plus raide, ou moins raide, que la sécante AB. »
  - texte : Sécante **AE**, avec E proche de A.
- « Quand le second point se rapproche encore de A, la sécante tourne autour de A, jusqu'à une position limite. »
  - texte : Quand E se rapproche de A, la sécante tourne autour de A.

**Question** (predire) : Quand E se rapproche de A, vers quelle droite la sécante AE tend-elle ?
  - 1. la sécante AB
  - 2. la tangente en A
  - 3. l'axe des temps
- Réponse attendue : choix 2 : la tangente en A
- Indice 1 : Pense à la droite qui ne touche la courbe qu'en A, au lieu de la couper.
- Solution :
  - « On pourrait penser que la sécante reste la même. C'est faux : elle change à chaque position de E, elle ne se fige pas. »
    - texte : On pourrait penser : la sécante ne bouge pas.
    - strike : t_err2
  - « La droite limite touche la courbe en A sans la couper : c'est la tangente en A. Sa pente est la pente instantanée. »
    - texte : Tangente en A : pente instantanée.
    - mark sur t_tan « Tangente en A »

## Étape 5 : Le nombre dérivé

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** la tangente en A
- « Quand E se rapproche de A, la sécante AE devient la tangente. Pour le voir, je place E à un dixième de seconde de A. »
  - titre d'étape : 4. Le nombre dérivé
  - dessin point pe2 dans fig_cone
  - texte dans fig_cone : E
- « Le point E a pour abscisse 1,1 seconde, et sa hauteur vaut 1,21 centimètre. Le point A reste à 1 seconde, à 1 centimètre. »
  - formule : $$E\,(1{,}1 ;\ 1{,}21)\qquad A\,(1 ;\ 1)$$
- « La pente de la sécante se calcule toujours avec la variation de h sur la variation de t, entre A et E. »
  - formule : $$\frac{\Delta h}{\Delta t} = \frac{h_E - h_A}{t_E - t_A}$$

**Question** (calcul) : Quelle est la pente de la sécante AE, en cm/s ?
- Réponse attendue : 2.1 cm/s (± 0.05), calcul : `(1.1^2-1)/(1.1-1)`
- Indice 1 : Divise la variation de h par la variation de t, comme pour la sécante AB.
- Solution :
  - « On pourrait penser à diviser 1,21 par 1,1, ce qui donne 1,1. C'est faux : ce calcul ne compare pas deux points, il ignore le point A. »
    - texte : On pourrait penser : 1,21 / 1,1 = 1,1
    - strike : t_err4
  - « La pente est la variation de h divisée par la variation de t : 0,21 divisé par 0,1, soit 2,1 cm/s. »
    - formule : $$\frac{0{,}21}{0{,}1} = 2{,}1\ \text{cm/s}$$
    - box sur f_sol4

**Élève simulé (erreur)** : réponse « 1,1 » (fausse, erreur prévue : « 1,1 » (on divise la hauteur de E par son temps, sans soustraire le point A)) → indice 1 vu : « Tu as trouvé « 1,1 » : on divise la hauteur de E par son temps, sans soustraire le point A. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 1,1. Cette erreur vient de la division de la hauteur de E par son temps, sans retirer le point A. »
  - « Essayons avec un autre point : A à deux secondes, à quatre centimètres, puis E à deux et demi, à six centimètres et un quart. Diviser 6,25 par 2,5 ne donne pas la pente entre les deux. »

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{0{,}21}{0{,}1} = 2{,}1\ \text{cm/s}$$
- « Tout à l'heure, tu as répondu 1,1. Cette erreur vient de la division de la hauteur de E par son temps, sans retirer le point A. »
  - texte : Ta réponse : 1,1. On a divisé une hauteur par un temps, sans variation.
- « Essayons avec un autre point : A à deux secondes, à quatre centimètres, puis E à deux et demi, à six centimètres et un quart. Diviser 6,25 par 2,5 ne donne pas la pente entre les deux. »
  - formule : $$\frac{6{,}25 - 4}{2{,}5 - 2} = \frac{2{,}25}{0{,}5} = 4{,}5\ \text{cm/s}$$
- « Pour retenir la méthode, il faut la suivre dans l'ordre. D'abord, on prend deux points proches de la courbe. »
  - titre d'étape : 5. À retenir
  - liste : Prendre deux points A et E, proches sur la courbe. ; Calculer la pente de la sécante AE : variation de h divisée par variation de t. ; Rapprocher E de A et observer la valeur qui se stabilise.
- « Ensuite, on fait tendre le second point vers le premier. La sécante se transforme alors en tangente, et sa pente devient la pente instantanée. »
  - texte : La pente instantanée en A s'appelle le **nombre dérivé** en A.
  - mark sur t_ret2 « nombre dérivé »
- « Enfin, la dérivée mesure ainsi la vitesse de changement d'une grandeur, à un instant précis, et pas seulement sur un intervalle. »
  - texte : Dérivée = vitesse de changement **à un instant précis**.
  - box sur t_ret3

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[3]{s3}.question.solution[1].do[1].text: 'la tangente en A' is not in the text (bold marks ** left out, spaces as written) ('t_limite')
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (2,1) is one operation away from numbers already written in the step (0,21 ÷ 0,1): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relati

Retiré par le code :

- s2_a : 'pc' left out
- s2_a : 'lc' left out
- s2_a : 'sec2' left out
- s3 : 'tan' left out

- Appels : 10, réparations : 2, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 5.1 min à la voix
- Coût : 0.0170 $
- Rythme et étiquettes : lesson ≈ 4.7 min of voice (target 1.5 to 3 min for court) ; plan of 4.2 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 7 of 7 gestures aim at what the same beat just wrote
