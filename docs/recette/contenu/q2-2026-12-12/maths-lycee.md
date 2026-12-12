# maths-lycee : La dérivée, concrètement

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Comprendre la dérivée comme vitesse instantanée ; Relier la dérivée à la pente de la tangente ; Savoir la noter f'(a)

## Plan

1. Une vitesse qui change (explain, 40 s)
2. Prédire la pente (question, 30 s)
3. Le taux de variation (question, 45 s)
4. La dérivée en un point (question, 45 s)
5. À retenir (explain, 25 s)

## Étape 1 : Une vitesse qui change

- « Imagine une voiture dont le compteur de distance change sans arrêt. À chaque instant, sa vitesse n'est pas la même. »
  - titre d'étape : 1. Une vitesse qui change
  - texte : Une voiture roule : sa **distance** parcourue change avec le temps.
  - figure fig_route (560×200) : vide, remplie ensuite
  - dessin group car dans fig_route
- « La dérivée répond à une question précise : quelle est la vitesse de la voiture à un instant donné, pile à cet instant ? »
  - texte : **Question** : quelle est la vitesse **à un instant précis** ?
  - mark sur t_q « à un instant précis »

## Étape 2 : Prédire la pente

- « On range la distance parcourue sur un graphique : le temps en horizontal, la distance en vertical. Chaque point dit où est la voiture à un instant donné. »
  - titre d'étape : 2. Prédire la pente
  - texte : Graphique : **temps** en horizontal, **distance** en vertical.
  - figure fig_dist (560×445) : vide, remplie ensuite
  - dessin axes ax_d dans fig_dist ; étiquettes : t (s) · d (m)
- « Imagine que la voiture démarre doucement, puis qu'elle accélère de plus en plus. Sa courbe sur le graphique va donc changer d'allure. »
  - texte : Au début elle roule doucement, puis elle **accélère**.
- « L'inclinaison de la courbe s'appelle la pente. Réfléchis bien à ce qui arrive à cette pente quand la voiture accélère. »

Mot nouveau : **pente** : Inclinaison d'une courbe : plus elle est raide, plus la pente est grande.

**Question** (predire) : Quand la voiture accélère, la pente de la courbe va-t-elle augmenter, diminuer ou rester la même ?
  - 1. elle augmente
  - 2. elle diminue
  - 3. elle reste la même
- Réponse attendue : choix 1 : elle augmente
- Indice 1 : Imagine si la courbe se redresse ou s'aplatit quand la voiture va de plus en plus vite.
- Solution :
  - « On pourrait penser qu'elle reste la même, parce qu'une voiture roule toujours. Mais la courbe se redresse : la pente augmente. »
    - texte : Erreur fréquente : « la pente reste la même ».
    - dessin curve d_curve dans fig_dist ; courbes : y = x^2 sur [0.0, 3.0]
    - texte : La courbe se redresse : la pente **augmente**.
    - mark sur t_pente « augmente »
  - « Plus la courbe est raide à un instant, plus la voiture va vite à cet instant. »
    - underline sur t_pente « augmente »

## Étape 3 : Le taux de variation

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** elle augmente
- « Pour savoir à quelle vitesse la distance change sur un intervalle, on compare deux points de la courbe. C'est le taux de variation. »
  - titre d'étape : 3. Le taux de variation
  - texte : **Taux de variation** : variation de la distance divisée par variation du temps.
- « Je prends l'instant une seconde et l'instant deux secondes. Je place les deux points correspondants sur la courbe. »
  - dessin point pa dans fig_dist
  - texte dans fig_dist : A
  - dessin point pb dans fig_dist
  - texte dans fig_dist : B
- « Je relie A et B par une droite. Sa pente mesure la vitesse moyenne entre ces deux instants. »
  - dessin line sec_ab dans fig_dist
- « Entre une seconde et deux secondes, la distance passe de un mètre à quatre mètres. On divise donc la variation de distance par la variation de temps. »
  - formule : $$\frac{\Delta d}{\Delta t} = \frac{4 - 1}{2 - 1}$$
  - underline sur f_taux
- « À toi de jouer, en gardant les deux points A et B en tête. »

Mot nouveau : **taux de variation** : Rapport entre la variation d'une grandeur et la durée qui s'est écoulée.

**Question** (calcul) : Quel est le taux de variation entre A et B, en mètres par seconde ?
- Réponse attendue : 3 m/s (± 0.05), calcul : `(4 - 1) / (2 - 1)`
- Indice 1 : Calcule d'abord la variation de la distance, puis la variation du temps.
- Solution :
  - « On pourrait penser à quatre divisé par deux, égal à deux, parce qu'on prend seulement les valeurs finales. Ce n'est pas la variation. »
    - formule : $$\frac{4}{2} = 2 \text{ m/s}$$
    - circle sur f_faux
  - « Il faut soustraire : quatre moins un, puis deux moins un. Le résultat juste est trois mètres par seconde. »
    - formule : $$\frac{4 - 1}{2 - 1} = 3 \text{ m/s}$$
    - box sur f_bon

## Étape 4 : La dérivée en un point

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 3 m/s
- « Regarde maintenant un seul point de la courbe, le point A. On trace la droite qui touche la courbe en A sans la traverser : c'est la tangente. »
  - titre d'étape : 4. La dérivée en un point
  - dessin point pt_a dans fig_dist
  - texte dans fig_dist : A
- « La tangente en A a une pente bien précise. Cette pente, c'est la vitesse exacte de la voiture à l'instant une seconde. »
  - dessin line tan_a dans fig_dist
  - texte : **Tangente en A** : elle donne la vitesse à cet instant.
  - mark sur t_tan « la vitesse à cet instant »
- « On appelle cette pente le nombre dérivé, noté f′(1). Pour une pente déjà calculée, on sait lire la courbe. »
  - formule : $$f'(a) = \text{pente en } a$$
  - underline sur f_notation
- « Ici la courbe suit la formule a au carré. Sa pente en a est égale à deux fois a. Regarde bien A et la tangente tracée. »
  - formule : $$f(a) = a^2 \quad \text{et} \quad f'(a) = 2a$$
- « À toi de jouer, avec a égal à 1. »

Mot nouveau : **tangente** : Droite qui touche la courbe en un seul point, sans la traverser à cet endroit.

**Question** (qcm) : Si a = 1, la pente de la tangente en A, c'est-à-dire f′(1), vaut combien ?
  - 1. 1
  - 2. 2
  - 3. 3
- Réponse attendue : choix 2 : 2
- Indice 1 : Rappelle-toi : f′(a) = 2a. Remplace a par 1.
- Solution :
  - « On pourrait penser à 1, parce que a² vaut 1 quand a vaut 1. Mais ça, c'est la hauteur du point A, pas la pente. »
    - texte : Erreur : confondre hauteur f(1) = 1 et pente f′(1).
    - circle sur t_err4
  - « La pente vaut deux fois a, soit deux fois un, égal à deux. La bonne réponse est donc deux. »
    - formule : $$f'(1) = 2 \times 1 = 2$$
    - box sur f_res4

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$f'(1) = 2 \times 1 = 2$$
- « Pour finir, retenons l'essentiel de cette notion. La dérivée en un point est la vitesse exacte à cet instant. »
  - titre d'étape : 5. À retenir
  - texte : **Dérivée en a** : pente de la tangente à la courbe au point d'abscisse $a$.
  - mark sur t_ret « pente de la tangente »
- « On la note f′(a). Elle vient du taux de variation : on rapproche les deux points jusqu'à ce qu'ils se confondent. »
  - formule : $$f'(a) = \lim_{h \to 0} \frac{f(a+h) - f(a)}{h}$$
  - underline sur f_ret
- « Pourquoi cela marche : quand les deux points se rapprochent, la droite qui les relie devient la tangente, donc son taux de variation devient la pente. »
  - texte : Quand les deux points se rapprochent, le taux de variation devient la pente de la tangente.
  - underline sur t_pourquoi « se rapprochent »
- « Donc, pour une voiture, la dérivée donne la vitesse à chaque instant. Retiens cette idée, elle servira partout ensuite. »
  - box sur f_ret

## Contrôles et coût

Refus et réparations :

- départ · debut · invalide : schema: header.plan[1]{s2}.kind: Input should be 'explain' or 'question'
- s4 · suite · invalide : column beats[2]: 'f_notation' is 292 px too wide for the text column (624 px)

- Appels : 8, réparations : 1, escalades : 0
- Durée prévue : 3.1 min (plan), ≈ 4.1 min à la voix
- Coût : 0.0119 $
- Rythme et étiquettes : lesson ≈ 3.8 min of voice (target 1.5 to 3 min for court) ; plan of 3.1 min (target 1.5 to 3 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
