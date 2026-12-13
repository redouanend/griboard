# physique-sup : Oscillateur amorti : pulsation, facteur de qualité, régime et pseudo-période

- **Énoncé** : Prépa / L1. Un oscillateur amorti obéit à m ẍ + h ẋ + k x = 0 avec m = 0,50 kg, k = 200 N/m et h = 2,0 kg/s. 1) Calculer la pulsation propre ω₀ et le facteur de qualité Q. 2) Quel est le régime ? 3) Calculer la pseudo-période.
- **Domaine / niveau demandé** : Physique, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier la pulsation propre à partir de l'équation différentielle ; Calculer le facteur de qualité ; Reconnaître le régime d'après Q ; Calculer la pseudo-période

## Plan

1. Le problème et les données (explain, 35 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Pulsation propre ω₀ (question, 40 s)
4. 1) Facteur de qualité Q (question, 40 s)
5. 2) Quel régime ? (question, 40 s)
6. 3) La pseudo-période (question, 40 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le problème et les données

- « Un ressort, une masse et un frein : la masse oscille, mais le frein fait perdre son énergie. On cherche comment elle oscille. »
  - titre d'étape : Le problème et les données
  - texte : Équation : $m\ddot{x} + h\dot{x} + kx = 0$, avec $m = 0{,}50$ kg, $k = 200$ N/m, $h = 2{,}0$ kg/s.
  - figure scene (560×300) : vide, remplie ensuite
  - dessin group ress dans scene
  - dessin rect masse dans scene
  - dessin group amort dans scene
- « Ici m vaut cinq dixièmes de kilogramme, k deux cents newtons par mètre, et h deux kilogrammes par seconde. »
  - liste : $m = 0{,}50$ kg ; $k = 200$ N/m ; $h = 2{,}0$ kg/s
  - texte : **Cherché** : $\omega_0$, $Q$, le régime et $T_a$.
  - box sur t_cherch

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Tu as maintenant l'équation complète, avec ses trois coefficients m, h et k. Le but est de trouver la pulsation propre et le facteur de qualité. »
- « Je place les données sur la scène : la masse porte m, et le ressort raide donne k. »
  - texte dans scene : m = 0,5 kg
- « Chaque coefficient a un rôle : m est devant l'accélération, h devant la vitesse, k devant la position. »
  - underline sur t_enonce « $m\ddot{x} + h\dot{x} + kx = 0$ »
- « Une équation de ce type se range toujours sous une forme de référence, où le coefficient de l'accélération vaut un. »

**Question** (methode) : Pour trouver ω₀ et Q, quelle démarche te semble la bonne ?
  - 1. Ranger l'équation sous forme de référence, puis lire ω₀ et Q dans ses coefficients
  - 2. Calculer √(mk) et le prendre directement pour ω₀
  - 3. Additionner m, h et k, puis diviser par trois
- Réponse attendue : choix 1 : Ranger l'équation sous forme de référence, puis lire ω₀ et Q dans ses coefficients
- Indice 1 : Pense à l'unité que doit avoir une pulsation : un temps inverse, en s⁻¹.
- Solution :
  - « On pourrait penser à prendre la racine de m fois k. Mais ça donne des kilogrammes par seconde, pas des s⁻¹ : ce n'est pas la bonne démarche. »
    - texte : $\sqrt{m \cdot k}$ donne des kg/s : faux pour une pulsation.
    - strike : t_err
  - « La bonne démarche : diviser toute l'équation par m pour obtenir la forme de référence, puis comparer ses coefficients à ceux de la forme standard. »
    - texte : Bonne démarche : mettre l'équation sous forme de référence, puis identifier.
    - box sur t_bon

## Étape 3 : 1) Pulsation propre ω₀

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Ranger l'équation sous forme de référence, puis lire ω₀ et Q dans ses coefficients
- « On a ranges l'équation sous forme de référence. Le coefficient de l'accélération vaut un, et ω₀ se lit dans le terme en x. »
  - formule : $$\ddot{x} + \frac{h}{m}\dot{x} + \frac{k}{m}\,x = 0$$
  - box sur f_ref
- « Le terme en x porte le coefficient k sur m, et il vaut ω₀ au carré. C'est la règle de la forme de référence. »
  - formule : $$\omega_0^2 = \frac{k}{m}$$
  - underline sur f_rule
- « Je place la valeur de k sur le ressort de la scène, pour la retrouver au moment du calcul. »
  - texte dans scene : k = 200 N/m
- « Il reste à remplacer k et m par leurs valeurs, puis à prendre la racine, pour obtenir ω₀ lui-même. »

**Question** (calcul) : Quelle est la pulsation propre $\omega_0$, en rad/s ?
- Réponse attendue : 20 rad/s (± 0.4), calcul : `sqrt(k / m)`
- Indice 1 : Calcule d'abord k sur m, puis prends la racine carrée du résultat.
- Solution :
  - « On pourrait penser à diviser k par m sans racine : ça donne 400 rad/s. Mais une pulsation se compare à une racine, donc on ne garde pas ce résultat. »
    - formule : $$\omega_0 = \frac{200}{0{,}5} = 400 \text{ rad/s}$$
    - strike : f_err
  - « Il faut prendre la racine : 200 sur 0,5 vaut 400, et la racine de 400 vaut 20. »
    - formule : $$\omega_0 = \sqrt{\frac{200}{0{,}5}} = \sqrt{400} = 20 \text{ rad/s}$$
    - box sur f_sol

## Étape 4 : 1) Facteur de qualité Q

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\omega_0 = \sqrt{\frac{200}{0{,}5}} = \sqrt{400} = 20 \text{ rad/s}$$
- « Le facteur de qualité mesure la force de l'amortissement : plus le frein est faible, plus l'oscillateur garde longtemps son mouvement. »
  - texte : **Définition :** $Q$ compare la masse et le frein.
  - texte dans scene : ω₀ = 20 rad/s
- « Pour une masse oscillante, la formule usuelle est Q égale m fois ω₀, divisé par h. »
  - formule : $$Q = \frac{m\,\omega_0}{h}$$
  - underline sur f_q
- « Le frein h est au dénominateur : plus il est grand, plus Q est petit. C'est logique, car le frein fait perdre de l'énergie. »
  - texte : **Idée clé :** $h$ grand, $Q$ petit ; $h$ petit, $Q$ grand.
- « Je reporte les données déjà au tableau : la masse, la pulsation trouvée à l'étape précédente, et le frein. »
  - texte : $m = 0{,}5$ kg, $\omega_0 = 20$ rad/s, $h = 2{,}0$ kg/s.

**Question** (calcul) : Quelle est la valeur de $Q$ ? (sans unité)
- Réponse attendue : 5 (± 0.1), calcul : `m * sqrt(k / m) / h`
- Indice 1 : Multiplie m par ω₀, puis divise le résultat par h.
- Solution :
  - « On pourrait penser à inverser la formule et mettre h au numérateur. Mais alors Q serait très petit, ce qui voudrait dire un frein énorme, et ce n'est pas le cas ici. »
    - formule : $$Q = \frac{h}{m\,\omega_0} = \frac{2}{0{,}5 \times 20} = 0{,}2$$
    - strike : f_err_2
  - « Avec la bonne formule, on multiplie m par ω₀ : 0,5 fois 20 donne 10, puis on divise par h, soit 2. »
    - formule : $$Q = \frac{0{,}5 \times 20}{2} = \frac{10}{2} = 5$$
    - box sur f_q_calc

## Étape 5 : 2) Quel régime ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$Q = \frac{0{,}5 \times 20}{2} = \frac{10}{2} = 5$$
  - box sur res_s3
- « Le régime de l'oscillateur dépend de la valeur de Q, qui compare l'amortissement à la pulsation. Le seuil à connaître est un demi. »
  - texte : **Seuil :** $Q = \frac{1}{2}$ sépare les régimes.
  - texte dans scene : Q = 5
- « Trois cas existent : Q supérieur à un demi, Q égal à un demi, et Q inférieur à un demi. Chacun correspond à un comportement différent de la masse. »
  - liste : $Q > \frac{1}{2}$ ; $Q = \frac{1}{2}$ ; $Q < \frac{1}{2}$
- « La masse oscille donc en gardant une partie de son mouvement, avec une amplitude qui décroît peu à peu. »

**Question** (qcm) : Pour Q = 5, quel est le régime de l'oscillateur ?
  - 1. apériodique
  - 2. pseudo-périodique
  - 3. critique
- Réponse attendue : choix 2 : pseudo-périodique
- Indice 1 : Compare Q à un demi : est-il plus grand ou plus petit ?
- Solution :
  - « On pourrait penser qu'un frein fort donne un régime apériodique. Mais ici Q vaut 5, bien plus grand que un demi : le frein est faible, donc l'oscillation subsiste. »
    - texte : Apériodique ? Non : Q = 5 est supérieur à un demi.
    - strike : t_err_r
  - « Comme Q est supérieur à un demi, le régime est pseudo-périodique. »
    - formule : $$Q = 5 > \frac{1}{2} \quad\Rightarrow\quad \text{régime pseudo-périodique}$$
    - box sur f_regime

## Étape 6 : 3) La pseudo-période

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** pseudo-périodique
  - box sur res_s4
- « Quand le frein est faible, la masse oscille encore, mais à une pulsation un peu plus petite que ω₀. On la note ω_a. »
  - texte : **Idée clé :** l'amortissement ralentit légèrement l'oscillation.
  - texte dans scene : oscille encore
- « La pseudo-pulsation se calcule à partir de ω₀ et de Q, par la formule que voici. »
  - formule : $$\omega_a = \omega_0\sqrt{1 - \frac{1}{4Q^2}}$$
  - underline sur f_wa
- « La pseudo-période est alors T_a égale deux pi divisé par ω_a. C'est le même lien qu'entre période et pulsation, appliqué à ω_a. »
  - formule : $$T_a = \frac{2\pi}{\omega_a}$$
  - box sur f_ta

Mot nouveau : **pseudo-pulsation** : Pulsation des oscillations amorties, un peu plus petite que ω₀.

**Question** (calcul) : Calcule la pseudo-période $T_a$, en seconde (2 chiffres significatifs).
- Réponse attendue : 0.32 s (± 0.01), calcul : `2*pi/(sqrt(k/m)*sqrt(1 - h^2/(4*m*k)))`
- Indice 1 : Calcule d'abord 1/(4Q²) avec Q = 5, puis la racine pour trouver ω_a.
- Solution :
  - « On pourrait penser à prendre T égal à deux pi sur ω₀ directement. C'est presque juste, mais ω_a est plus petit que ω₀, donc la période réelle est un peu plus longue. »
    - formule : $$T = \frac{2\pi}{\omega_0} = \frac{2\pi}{20} \approx 0{,}31 \text{ s}$$
    - strike : f_err_t
  - « Avec ω_a, on trouve environ 19,9 rad/s, puis T_a vaut environ 0,32 seconde. »
    - formule : $$T_a = \frac{2\pi}{19{,}9} \approx 0{,}32 \text{ s}$$
    - box sur f_ta_res

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$T_a = \frac{2\pi}{19{,}9} \approx 0{,}32 \text{ s}$$
  - box sur res_s5
- « Pour ce type d'exercice, la méthode tient en quelques gestes. Gardons-les pour le prochain oscillateur amorti. »
  - titre d'étape : À retenir
  - liste : Ranger l'équation sous la forme de référence, en divisant par m. ; Lire ω₀ = √(k/m) et Q = m·ω₀/h dans les coefficients. ; Comparer Q à un demi pour trouver le régime. ; Si Q > ½, calculer $\omega_a$ puis $T_a$ = 2π/$\omega_a$.
- « Ces quatre étapes suffisent pour répondre à chaque question de ce genre, dans cet ordre. »
  - tick sur l_retenir « Comparer Q à un demi »

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : schema: steps[1]{s2_m}.question.solution[0].do: product_letters: the voice says « m fois k » and the board writes mk (read as a unit): write m·k (LaTeX m \cdot k)
- s4 · suite · invalide : given beats[1]: answer_given: the answer of the « À toi » question (« pseudo-périodique ») is already written (`l_cas`) before it: « $Q > \frac{1}{2}$ : régime pseudo-périodique ». Make the student search first: this beat prepares the question without its answer; the answer comes in the solution, af

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 5.6 min à la voix
- Coût : 0.0151 $
- Rythme et étiquettes : lesson ≈ 5.2 min of voice (target 3 to 4 min for moyen) ; plan of 4.4 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 14 of 15 gestures aim at what the same beat just wrote ; box: more than one box in s2, s4, s5
