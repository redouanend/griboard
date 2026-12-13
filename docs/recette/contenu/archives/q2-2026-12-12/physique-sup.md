# physique-sup : Oscillateur amorti : pulsation, facteur de qualité, régime et pseudo-période

- **Énoncé** : Prépa / L1. Un oscillateur amorti obéit à m ẍ + h ẋ + k x = 0 avec m = 0,50 kg, k = 200 N/m et h = 2,0 kg/s. 1) Calculer la pulsation propre ω₀ et le facteur de qualité Q. 2) Quel est le régime ? 3) Calculer la pseudo-période.
- **Domaine / niveau demandé** : Physique, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier les coefficients de l'équation différentielle ; Calculer la pulsation propre ω₀ ; Calculer le facteur de qualité Q ; Déterminer le régime d'amortissement ; Calculer la pseudo-période

## Plan

1. Le problème (explain, 35 s)
2. Identifier ω₀ et Q (question, 45 s)
3. Le régime (question, 40 s)
4. La pseudo-période (question, 40 s)
5. À retenir (explain, 25 s)

## Étape 1 : Le problème

- « On a une masse attachée à un ressort, qui freine un peu à cause d'un frottement. C'est un oscillateur amorti. On cherche sa pulsation propre, son facteur de qualité, son régime et sa pseudo-période. »
  - titre d'étape : 1. Le problème
  - texte : Oscillateur : $m\ddot{x} + h\dot{x} + kx = 0$, avec $m = 0{,}50$ kg, $k = 200$ N/m, $h = 2{,}0$ kg/s.
  - texte : **Cherché** : $\omega_0$, $Q$, le régime et la pseudo-période $T_a$.
- « Pour commencer, on identifie les trois coefficients de l'équation : m devant l'accélération, h devant la vitesse, k devant la position. »
  - liste : $m = 0{,}50$ kg : masse ; $h = 2{,}0$ kg/s : frottement ; $k = 200$ N/m : raideur du ressort
  - tick sur l_coef

Mot nouveau : **pulsation propre** : La fréquence angulaire des oscillations si rien ne freine le système.

## Étape 2 : Identifier ω₀ et Q

- « Deuxième partie : on identifie ω₀ et Q à partir des trois coefficients. On part de ce qu'on a déjà au tableau, m, h et k. »
  - titre d'étape : 2. Identifier ω₀ et Q
  - texte : **Données** : $m = 0{,}50$ kg, $h = 2{,}0$ kg/s, $k = 200$ N/m.
  - mark sur t_donnees « $m = 0{,}50$ kg »
- « Commençons par ω₀, la pulsation propre, celle qu'on aurait sans frottement. Sans le terme en h ẋ, l'équation devient m ẍ + k x = 0 : seuls la masse et le ressort restent. »
  - formule : $$m\ddot{x} + k\,x = 0$$
  - circle sur f_sans_h
- « Pour un oscillateur, la pulsation propre se calcule avec m et k seulement. Trois formules se ressemblent : repère celle qui contient une racine carrée, car ω₀ est en radians par seconde. »
- « À toi de jouer. »

**Question** (qcm) : Quelle formule donne la pulsation propre ω₀ ?
  - 1. ω₀ = √(k/m)
  - 2. ω₀ = k/m
  - 3. ω₀ = √(m/k)
- Réponse attendue : choix 1 : ω₀ = √(k/m)
- Indice 1 : Une pulsation est en rad/s : elle se calcule avec une racine carrée du rapport de la raideur à la masse.
- Solution :
  - « On pourrait penser à k sur m, sans racine, parce que c'est le rapport des deux données. Mais k sur m n'a pas la bonne unité : c'est la racine qui ramène à des radians par seconde. »
    - texte : Piège : $k/m$ sans racine, ce n'est pas ω₀.
    - circle sur t_piege « $k/m$ »
  - « La bonne formule donne ω₀ égal à racine de 200 sur 0,5, soit 20 rad/s. »
    - formule : $$\omega_0 = \sqrt{\frac{k}{m}} = \sqrt{\frac{200}{0{,}5}} = \sqrt{400} = 20 \text{ rad/s}$$
    - box sur f_w0

## Étape 3 : Le régime

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** ω₀ = √(k/m)
- « Passons au facteur de qualité Q. Il nous dira quel régime suit l'oscillateur : oscille-t-il encore, ou revient-il au repos sans osciller ? »
  - titre d'étape : 3. Le régime
  - texte : On veut $Q$, qui indique le régime.
  - mark sur t_q_but « $Q$ »
- « Pour Q, la formule fait intervenir les trois coefficients à la fois : on multiplie k par m, on prend la racine, puis on divise par h. »
  - formule : $$Q = \frac{\sqrt{k\,m}}{h}$$
  - underline sur f_q_form
- « On remplace k par 200, m par 0,50 et h par 2,0. Le produit k fois m se calcule en premier, sous la racine. »
  - formule : $$Q = \frac{\sqrt{200 \times 0{,}50}}{2{,}0}$$
  - circle sur f_q_rem
- « Attention au piège : si l'on oublie m dans le produit et qu'on garde k sur m, on n'obtient pas le bon nombre. Calcule Q avec la formule écrite au tableau. »
  - texte : Piège : $\sqrt{k/m}/h$ n'est pas $Q$.
- « À toi de jouer. »

Mot nouveau : **facteur de qualité** : Un nombre qui dit si l'oscillateur oscille beaucoup ou s'arrête vite.

**Question** (calcul) : Combien vaut le facteur de qualité Q ?
- Réponse attendue : 5 (± 0), calcul : `sqrt(k*m)/h`
- Indice 1 : Calcule d'abord le produit de 200 par 0,50, puis prends la racine carrée.
- Solution :
  - « On pourrait penser à racine de k sur m, divisée par h, parce que ω₀ a cette forme. Mais Q utilise k fois m : racine de 100 vaut 10, divisé par 2, cela donne 5. »
    - texte : Erreur : $\sqrt{k/m}/h = 10$, faux.
    - circle sur t_q_err « $\sqrt{k/m}/h = 10$ »
  - « Le facteur de qualité vaut donc cinq, sans unité. Comme Q est supérieur à un demi, l'oscillateur oscille : on le vérifiera à l'étape suivante. »
    - formule : $$Q = \frac{\sqrt{100}}{2} = \frac{10}{2} = 5$$
    - box sur f_q_res

## Étape 4 : La pseudo-période

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 5
- « Quatrième partie : la pseudo-période. Comme Q vaut 5, l'oscillateur oscille encore en s'amortissant. On cherche la durée d'un aller-retour. »
  - titre d'étape : 4. La pseudo-période
  - texte : Régime pseudo-périodique, car $Q = 5 > \frac{1}{2}$. **Cherché** : $T_a$.
  - mark sur t_pseudo_but « $T_a$ »
- « Avant le calcul, regardons la courbe. Elle oscille, mais chaque oscillation est un peu plus petite que la précédente. »
  - figure f_pseudo (592×378) : vide, remplie ensuite
  - dessin axes ax dans f_pseudo ; étiquettes : t (s) · x
  - dessin curve osc dans f_pseudo ; courbes : y = exp(-x/0.5)*cos(19.9*x) sur [0.0, 1.0]
- « La pseudo-période est la durée entre deux passages identiques de la courbe. Elle se calcule avec la pulsation amortie, un peu plus petite que ω₀. »
  - formule : $$\omega_a = \omega_0\sqrt{1-\frac{1}{4Q^2}}$$
  - underline sur f_wa
- « Puis on passe de la pulsation à la durée : T_a égale deux pi sur ω_a. Chaque ligne se calcule avant de passer à la suivante. »
  - formule : $$T_a = \frac{2\pi}{\omega_a}$$
  - formule : $$\omega_a = 20\sqrt{1-0{,}01} \approx 19{,}9 \text{ rad/s}$$
- « À toi de jouer. »

Mot nouveau : **pseudo-période** : La durée d'un aller-retour quand l'oscillateur oscille en s'amortissant.

**Question** (predire) : La pseudo-période est-elle plus grande ou plus petite que la période 2π/ω₀ sans frottement ?
  - 1. plus grande
  - 2. plus petite
- Réponse attendue : choix 1 : plus grande
- Indice 1 : Compare ω_a à ω₀ : la pulsation amortie est-elle plus petite ou plus grande ?
- Solution :
  - « On pourrait penser à plus petite, parce que le frottement freine et qu'on attend des oscillations plus rapides. Mais ω_a est inférieur à ω₀, donc la durée T_a est plus grande. »
    - texte : Piège : le frottement ralentit les oscillations, il ne les accélère pas.
    - circle sur t_pseudo_piege « ralentit les oscillations »
  - « Le calcul donne T_a environ égal à 0,32 seconde. C'est bien plus grand que deux pi sur ω₀, soit environ 0,31 seconde. »
    - formule : $$T_a = \frac{2\pi}{19{,}9} \approx 0{,}32 \text{ s}$$
    - box sur f_ta_res

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** plus grande
- « Retenons la méthode : on calcule ω₀ avec la racine de k sur m, puis Q, puis le régime, puis la pseudo-période. »
  - titre d'étape : 5. À retenir
  - liste : ω₀ = √(k/m) : pulsation propre, en rad/s ; Q = √(k·m)/h : facteur de qualité, sans unité ; Q > 1/2 : régime pseudo-périodique
  - tick sur l_ret
- « Le facteur de qualité décide du régime. Ici Q vaut cinq, donc l'oscillateur oscille en s'amortissant. »
  - figure fret (560×420) : vide, remplie ensuite
  - dessin group flret_b1_b dans fret
  - texte dans fret : Q = 5
  - dessin group flret_b2_b dans fret
  - texte dans fret : Q > 1/2
  - dessin group flret_b3_b dans fret
  - texte dans fret : pseudo-périodique
  - dessin arrow flret_a0 dans fret
  - dessin arrow flret_a1 dans fret
- « Enfin la durée d'un aller-retour : T_a égale deux pi sur ω_a, soit environ 0,32 seconde ici. »
  - formule : $$T_a = \frac{2\pi}{\omega_a} \approx 0{,}32 \text{ s}$$
  - box sur f_ret_ta

## Contrôles et coût

Refus et réparations :

- s4 · suite · invalide : schema: steps[3]{s4}.question.solution[0].do[1].text: 'plus petite' is not in the text (bold marks ** left out, spaces as written) ('t_pseudo_piege')
- s5 · suite · invalide : schema: steps[4].beats[1].do[1].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.1 min (plan), ≈ 4.5 min à la voix
- Coût : 0.0123 $
- Rythme et étiquettes : lesson ≈ 4.2 min of voice (target 3 to 4 min for moyen) ; steps with fewer than 3 or more than 6 beats: ['s1']
