# inge-sup-auto : Premier ordre : valeur finale, constante de temps et temps de réponse

- **Énoncé** : Automatique, école d'ingé : un système du premier ordre a pour fonction de transfert H(p) = 5 / (1 + 0,2 p). On lui applique un échelon d'entrée de 2 V. Donner la valeur finale de la sortie, la constante de temps, le temps de réponse à 5 %, et tracer l'allure de s(t).
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Reconnaître un système du premier ordre à sa forme standard ; Calculer la valeur finale d'une réponse indicielle ; Identifier la constante de temps ; Déterminer le temps de réponse à 5 % ; Tracer l'allure de la réponse

## Plan

1. Le système et l'échelon (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Valeur finale de la sortie (question, 40 s)
4. 2) Quelle méthode pour la valeur finale ? (question, 35 s)
5. 3) Constante de temps (question, 40 s)
6. 4) Temps de réponse à 5 % (question, 45 s)
7. 5) Allure de s(t) (question, 45 s)
8. À retenir (explain, 30 s)

## Étape 1 : Le système et l'échelon

- « Le système est un premier ordre : sa fonction de transfert vaut cinq sur un plus zéro virgule deux p. On lui applique un échelon de deux volts, donc l'entrée saute à deux volts et y reste. »
  - titre d'étape : 1. Le système et l'échelon
  - formule : $$H(p) = \frac{5}{1 + 0{,}2\,p}$$
  - figure fig_reponse (560×448) : vide, remplie ensuite
  - dessin axes ax dans fig_reponse ; étiquettes : t (s) · s (V)
  - dessin line entree dans fig_reponse
- « Pour lire ce système, on met la fonction de transfert sous la forme standard : un gain statique, et un dénominateur un plus tau p. »
  - formule : $$H(p) = \frac{K}{1 + \tau p} \quad\text{avec}\quad K = 5,\ \tau = 0{,}2\ \text{s}$$
  - underline sur f_std

Mot nouveau : **échelon** : une entrée qui passe brusquement d'une valeur à une autre, puis reste constante.

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Regardons la sortie quand le temps devient très grand, une fois la montée terminée. »
  - texte dans fig_reponse : t très grand
- « Je rappelle nos données : une fonction de transfert, et un échelon d'entrée de deux volts. »
  - texte : **Données** : $H(p)=\frac{5}{1+0{,}2\,p}$ et $E = 2$ V.
- « Plusieurs démarches semblent possibles pour atteindre ce régime final, et elles ne donnent pas toutes un résultat correct. »
- « Rappelle-toi que le régime permanent est l'état où le système a déjà fini de bouger. »

**Question** (methode) : Pour trouver la valeur finale de la sortie, quelle démarche appliques-tu à la fonction de transfert ?
  - 1. p tend vers l'infini
  - 2. p tend vers 0
  - 3. p = 1 / τ
- Réponse attendue : choix 2 : p tend vers 0
- Indice 1 : Pense à ce que devient la sortie quand le temps est très grand, une fois la montée finie.
- Indice 2 : Un temps très grand correspond à quel type de valeur pour p ?
- Solution :
  - « On pourrait penser à faire tendre p vers l'infini, mais alors H tend vers zéro : le système ne fait plus rien. »
    - texte : On pourrait penser à p → ∞
    - strike : t_err
  - « Un temps très grand correspond à un p très petit : on fait donc tendre p vers zéro, c'est le théorème de la valeur finale. »
    - formule : $$\lim_{t\to\infty} s(t) = \lim_{p\to 0} p\,S(p)$$
    - box sur f_meth

## Étape 3 : 1) Valeur finale de la sortie

- « Du premier coup, c'est ça. »
- « Commençons par l'entrée : un échelon d'amplitude E a pour transformée E sur p, car il saute à E et reste là. »
  - formule : $$E(p) = \frac{E}{p}$$
- « Dans la figure, je place le gain statique : à régime permanent, la sortie suit l'entrée multipliée par ce gain. »
  - texte dans fig_reponse : gain statique K
- « Règle à retenir : la valeur finale de s(t) vaut le gain statique fois l'entrée finale, soit H de zéro fois E. »
  - formule : $$s(\infty) = H(0)\cdot E$$
  - underline sur f_regle

**Question** (calcul) : Quelle est la valeur finale de la sortie s(∞), en volts ?
- Réponse attendue : 10 V (± 0), calcul : `K * E`
- Indice 1 : Reprends le gain statique K et la valeur de l'entrée E.
- Indice 2 : Multiplie le gain par la tension d'entrée.
- Solution :
  - « On pourrait penser que la sortie finale vaut simplement le gain, soit 5 V, mais on a oublié l'entrée de deux volts. »
    - texte : On pourrait penser à s(∞) = 5 V
    - strike : t_err2
  - « Il faut multiplier le gain par l'entrée : cinq fois deux font dix, donc la sortie finale vaut dix volts. »
    - formule : $$s(\infty) = 5 \times 2 = 10\ \text{V}$$
    - box sur f_res

## Étape 4 : 2) Quelle méthode pour la valeur finale ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$s(\infty) = 5 \times 2 = 10\ \text{V}$$
- « Le théorème de la valeur finale ne marche que si la sortie atteint vraiment un régime final, c'est-à-dire si elle ne diverge pas. »
  - texte dans fig_reponse : condition : régime final existe ?
- « Ça dépend donc de la place des pôles de H(p) dans le plan complexe, c'est-à-dire de la stabilité du système. »
  - formule : $$\text{pôles}\ \Rightarrow\ \text{stabilité}$$
- « Un système stable a tous ses pôles d'un côté précis de l'axe imaginaire, et c'est ce côté-là qui compte. »
  - underline sur f_stab

**Question** (qcm) : Pour appliquer le théorème de la valeur finale, où doivent se trouver les pôles du système ?
  - 1. à droite de l'axe imaginaire
  - 2. à gauche de l'axe imaginaire
  - 3. sur l'axe imaginaire
- Réponse attendue : choix 2 : à gauche de l'axe imaginaire
- Indice 1 : Un système qui diverge n'a pas de valeur finale : pense à la partie réelle du pôle.
- Indice 2 : Un pôle stable a une partie réelle négative.
- Solution :
  - « On pourrait penser que le théorème marche toujours, même quand la sortie part à l'infini, mais alors il n'y a pas de valeur finale à calculer. »
    - texte : On pourrait penser que le théorème marche toujours
    - strike : t_err3
  - « Les pôles doivent être à gauche de l'axe imaginaire, c'est-à-dire de partie réelle négative : alors la sortie se stabilise. »
    - formule : $$\mathrm{Re}(p) < 0$$
    - box sur f_cond

## Étape 5 : 3) Constante de temps

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** à gauche de l'axe imaginaire
- « Maintenant, la rapidité de la réponse. Pour un premier ordre, elle se lit dans le dénominateur de la fonction de transfert. »
- « Le dénominateur a la forme un plus tau fois p, où tau est une durée exprimée en secondes. »
  - formule : $$1 + \tau\,p$$
  - underline sur f_forme
- « Dans notre fonction, le dénominateur est un plus zéro virgule deux fois p, donc on compare les deux écritures terme à terme. »
  - texte : **Données** : $1 + 0{,}2\,p$ comparé à $1 + \tau\,p$

Mot nouveau : **constante de temps** : durée qui mesure la rapidité avec laquelle la sortie répond à l'entrée.

**Question** (methode) : Quel élément du dénominateur donne la constante de temps τ ?
  - 1. le numérateur 5
  - 2. le coefficient devant p
  - 3. le 1 du dénominateur
- Réponse attendue : choix 2 : le coefficient devant p
- Indice 1 : Compare la forme 1 + τp avec le dénominateur de H(p).
- Indice 2 : Cherche le nombre qui multiplie la lettre p.
- Solution :
  - « On pourrait penser que τ est le numérateur 5, mais le numérateur donne le gain statique, pas une durée. »
    - texte : On pourrait penser à τ = 5
    - strike : t_err4
  - « Le coefficient devant p est la constante de temps : ici τ vaut zéro virgule deux seconde, comme la forme standard l'avait montré. »
    - formule : $$\tau = 0{,}2\ \text{s}$$
    - box sur f_tau

## Étape 6 : 4) Temps de réponse à 5 %

- « Du premier coup, c'est ça. »
- « Passons maintenant au temps de réponse : c'est le moment où la sortie est assez proche de sa valeur finale pour qu'on la considère stable. »
- « Dans la figure, je trace la bande de plus ou moins cinq pour cent autour de dix volts, entre neuf virgule cinq et dix virgule cinq. »
  - dessin line bande_haut dans fig_reponse
- « Rappel de la règle : la sortie entre dans la bande quand l'écart restant à la valeur finale vaut cinq pour cent de cette valeur. »
  - formule : $$\frac{s(t)}{s(\infty)} = 1 - e^{-t/\tau} \quad\text{et}\quad e^{-t/\tau} = 0{,}05$$
  - underline sur f_seuil

**Question** (calcul) : Quel est le temps de réponse à 5 %, en secondes ?
- Réponse attendue : 0.6 s (± 0.1), calcul : `0.2 * ln(20)`
- Indice 1 : Passe au logarithme népérien les deux membres de e^(−t/τ) = 0,05.
- Indice 2 : Le logarithme de 1/0,05 vaut ln(20), à multiplier par τ.
- Solution :
  - « On pourrait penser que le temps de réponse est simplement la constante de temps, soit 0,2 s, mais une seule constante de temps ne laisse la sortie qu'à environ 63 %. »
    - texte : On pourrait penser à t = τ = 0,2 s
    - strike : t_err5
  - « On prend le logarithme : t vaut tau fois ln de vingt, soit environ zéro virgule six seconde. »
    - formule : $$t_5 = \tau\ln 20 = 0{,}2 \times 3{,}0 \approx 0{,}6\ \text{s}$$
    - box sur f_t5

## Étape 7 : 5) Allure de s(t)

- « Du premier coup ! J'écris le résultat. »
  - formule : $$t_5 = \tau\ln 20 = 0{,}2 \times 3{,}0 \approx 0{,}6\ \text{s}$$
- « Avant de tracer quoi que ce soit, regarde la figure : l'axe du temps, l'axe de la tension, et la valeur finale de dix volts. »
- « Rappelle-toi la constante de temps de zéro virgule deux seconde : elle fixe la vitesse à laquelle la sortie se rapproche de sa valeur finale. »
- « Imagine la sortie partant de zéro : elle monte, puis elle se rapproche de dix volts sans jamais le dépasser. »

**Question** (predire) : Quelle est l'allure de la courbe s(t) entre zéro et dix volts ?
  - 1. une droite qui monte
  - 2. une courbe qui monte vite puis s'aplatit
  - 3. une courbe qui descend
- Réponse attendue : choix 2 : une courbe qui monte vite puis s'aplatit
- Indice 1 : Pense à la sortie qui part de zéro et ne dépasse pas sa valeur finale.
- Indice 2 : La vitesse de montée diminue-t-elle quand la sortie se rapproche de dix volts ?
- Solution :
  - « On pourrait penser à une droite qui monte, mais la vitesse de montée baisse à mesure que la sortie se rapproche de dix volts. »
  - « La courbe monte vite au début, puis s'aplatit jusqu'à dix volts : c'est une exponentielle croissante, qui suit s(t) égal dix fois un moins e à la moins cinq t. »
    - animate t → 1.2
    - formule : $$s(t) = 10\,(1 - e^{-5t})$$
    - box sur f_allure

## Étape 8 : À retenir

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** une courbe qui monte vite puis s'aplatit
- « Pour un premier ordre, la méthode tient en cinq gestes, à reprendre dans cet ordre sur n'importe quel exercice de ce type. »
  - titre d'étape : 6. À retenir
  - liste : Mettre H(p) sous la forme K / (1 + τp) pour lire K et τ. ; Valeur finale : s(∞) = K × E, car le régime final suit le gain statique. ; Constante de temps : τ est le coefficient devant p dans le dénominateur. ; Temps de réponse à 5 % : t₅ = τ ln 20, soit environ 3 τ. ; Allure : une montée exponentielle de zéro vers s(∞), qui s'aplatit.
- « Retiens surtout l'ordre : on lit K et τ d'abord, car tout le reste en dépend. »
  - underline sur l_method « Mettre H(p) sous la forme K / (1 + τp) »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : schema: steps[1].question.hints: Field required
- s2 · suite · invalide : one_op: answer_given: the value of the « À toi » question (10) is one operation away from numbers already written in the step (5 × 2): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation app
- s3 · suite · invalide : column solution[1]: 'f_cond' is 226 px too wide for the text column (624 px)
- s6 · suite · invalide : overlap beats[0]: 't_grand' and 'ligne_finale' overlap | overlap solution[0]: 'ax' and 't_err6' overlap | overlap solution[1]: 't_grand' and 's_curve' overlap

Retiré par le code :

- s4 : 't_rapid' left out
- s5 : 't_cherche' left out
- s5 : 'bande_bas' left out
- s6 : 't_finale' left out
- s6 : 't_err6' left out
- s6 : 's_curve' left out

- Appels : 12, réparations : 4, escalades : 0
- Durée prévue : 5.3 min (plan), ≈ 6.2 min à la voix
- Coût : 0.0268 $
- Rythme et étiquettes : lesson ≈ 5.7 min of voice (target 3 to 4 min for moyen) ; plan of 5.3 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 10 of 12 gestures aim at what the same beat just wrote
