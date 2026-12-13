# physique-sup : Oscillateur amorti : pulsation, régime et pseudo-période

- **Énoncé** : Prépa / L1. Un oscillateur amorti obéit à m ẍ + h ẋ + k x = 0 avec m = 0,50 kg, k = 200 N/m et h = 2,0 kg/s. 1) Calculer la pulsation propre ω₀ et le facteur de qualité Q. 2) Quel est le régime ? 3) Calculer la pseudo-période.
- **Domaine / niveau demandé** : Physique, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Identifier les paramètres d'une équation différentielle d'oscillateur amorti ; Calculer la pulsation propre ω₀ ; Calculer le facteur de qualité Q ; Déterminer le régime à partir de Q ; Calculer la pseudo-période

## Plan

1. Le problème et la mise en équation (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Pulsation propre ω₀ et facteur de qualité Q (question, 45 s)
4. Pourquoi calculer Q ? (question, 30 s)
5. 2) Quel est le régime ? (question, 35 s)
6. 3) La pseudo-période (question, 40 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le problème et la mise en équation

- « Un solide accroché à un ressort, plongé dans un liquide visqueux : il oscille, mais les frottements freinent peu à peu ses oscillations. »
  - titre d'étape : 1. Le problème et la mise en équation
  - texte : Un oscillateur **amorti** : masse $m = 0{,}50$ kg, raideur $k = 200$ N/m, amortissement $h = 2{,}0$ kg/s.
  - figure fig_ressort (560×300) : vide, remplie ensuite
  - dessin group ress dans fig_ressort
  - dessin rect masse dans fig_ressort
  - texte dans fig_ressort : m
- « Le mouvement est décrit par une équation différentielle : on écrit la somme des forces, comme pour tout solide. »
  - formule : $$m\ddot{x} + h\dot{x} + k\,x = 0$$
- « Le premier terme vient de l'inertie, le deuxième des frottements, le troisième du ressort. Je note ces trois données pour la suite. »
  - texte : **Données** : $m = 0{,}50$ kg, $k = 200$ N/m, $h = 2{,}0$ kg/s. **Cherché** : $\omega_0$, $Q$, le régime, $T_{\text{pseudo}}$.
  - box sur t_donnees

## Étape 2 : 1) À ton avis, on fait quoi ?

- « On veut la pulsation propre et le facteur de qualité, deux nombres qui décrivent cet oscillateur. Les données sont au tableau : m, k et h. »
  - titre d'étape : 1) À ton avis, on fait quoi ?
  - dessin arrow f_rap dans fig_ressort
  - texte dans fig_ressort : k x : rappel du ressort
- « Le ressort tire la masse vers sa position d'équilibre, avec une force qui dépend de k et de x. »
  - texte : Le ressort ramène la masse vers son équilibre.
  - circle sur lbl_rap « k x »
- « Ce qu'on demande ne se lit pas directement sur l'équation : il faut choisir comment combiner m, k et h avant de calculer. »

**Question** (methode) : Pour trouver ω₀ puis Q, quelle démarche choisis-tu ?
  - 1. k × m, puis divise par h
  - 2. √(k/m) puis Q = mω₀/h
  - 3. Chercher x(t) par une formule
- Réponse attendue : choix 2 : √(k/m) puis Q = mω₀/h
- Indice 1 : Pense à la pulsation propre : elle ne dépend que de la masse et de la raideur.
- Solution :
  - « On pourrait penser à multiplier k par m. Ce n'est pas le bon choix : une pulsation se fabrique avec un rapport. »
    - texte : On pourrait penser à $k \times m$, puis diviser par $h$.
    - strike : err_mult
  - « La bonne démarche : d'abord ω₀ à partir de k et m, puis Q à partir de ω₀, m et h. »
    - formule : $$\omega_0 = \sqrt{\dfrac{k}{m}}\quad\text{puis}\quad Q = \dfrac{m\,\omega_0}{h}$$
    - box sur f_meth

## Étape 3 : 1) Pulsation propre ω₀ et facteur de qualité Q

- « Du premier coup, c'est ça. »
- « Je garde la démarche choisie : la pulsation propre vient du rapport k sur m, pris sous une racine carrée. »
  - titre d'étape : 1) Pulsation propre ω₀ et facteur de qualité Q
  - formule : $$\omega_0 = \sqrt{\dfrac{k}{m}}$$
- « Les valeurs de k et de m sont dans les données du tableau. Je les place sur le schéma du ressort, pour les garder sous les yeux. »
  - texte dans fig_ressort : k = 200 N/m
  - underline sur f_w0

**Question** (calcul) : Quelle est la pulsation propre ω₀ en rad/s ?
- Réponse attendue : 20 rad/s (± 0), calcul : `sqrt(k / m)`
- Indice 1 : Divise d'abord k par m, puis prends la racine carrée du résultat.
- Solution :
  - « On pourrait penser à garder k sur m sans racine. Ce n'est pas une pulsation : avec la racine, on obtient la pulsation propre, en radians par seconde. »
    - texte : On pourrait penser à $\omega_0 = k/m$, sans racine.
    - strike : err_nr
    - formule : $$\omega_0 = \sqrt{\dfrac{200}{0{,}50}} = 20\ \text{rad/s}$$
    - box sur f_w0_val
  - « Ensuite, Q se calcule avec m, ω₀ et h : on obtient un facteur de qualité égal à cinq, sans unité. »
    - formule : $$Q = \dfrac{m\,\omega_0}{h} = \dfrac{0{,}50 \times 20}{2{,}0} = 5$$
    - tick sur f_q

## Étape 4 : Pourquoi calculer Q ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$\omega_0 = \sqrt{\dfrac{200}{0{,}50}} = 20\ \text{rad/s}$$
  - box sur res_s2
- « Le facteur de qualité Q compare ce qui stocke l'énergie de l'oscillateur à ce qui la fait disparaître, les frottements. »
  - titre d'étape : Pourquoi calculer Q ?
  - texte : **Q** compare l'énergie stockée à l'énergie perdue par les frottements.
  - texte dans fig_ressort : Q, inertie
- « Q se lit sur une seule valeur, et il dit à lui seul comment le mouvement va se comporter. »
  - underline sur t_q_def « Q »

**Question** (qcm) : Quand Q est grand, l'oscillateur oscille-t-il longtemps avant de s'arrêter ?
  - 1. oui, longtemps
  - 2. non, il s'arrête vite
  - 3. jamais, il ne bouge pas
- Réponse attendue : choix 1 : oui, longtemps
- Indice 1 : Pense à ce que deviennent les frottements, comparés à l'énergie stockée, quand Q augmente.
- Solution :
  - « On pourrait penser qu'un Q grand veut dire un amortissement fort. C'est faux : un Q grand signifie que les frottements sont faibles devant l'énergie stockée. »
    - texte : On pourrait penser : Q grand, amortissement fort.
    - strike : err_q
  - « Donc l'oscillateur garde son énergie longtemps et oscille beaucoup avant de s'arrêter. »
    - texte : Q grand : frottements faibles, donc oscillations nombreuses.
    - box sur f_qgrand

## Étape 5 : 2) Quel est le régime ?

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** oui, longtemps
- « Il reste à savoir comment l'oscillateur se comporte : oscille-t-il, ou revient-il sans osciller ? Ce comportement se lit sur Q. »
  - titre d'étape : 2) Quel est le régime ?
  - texte : Le régime dépend de Q, comparé à la valeur seuil **un demi**.
  - texte dans fig_ressort : seuil : Q = 1/2
- « Avec Q plus grand que un demi, les frottements sont assez faibles pour que la masse oscille en gardant une partie de son énergie. »
  - formule : $$Q > \tfrac{1}{2} \;\Rightarrow\; \text{régime pseudo-périodique}$$
  - underline sur t_seuil

**Question** (predire) : Avec Q calculé à l'étape précédente, quel est le régime ?
  - 1. pseudo-périodique
  - 2. apériodique
  - 3. critique
- Réponse attendue : choix 1 : pseudo-périodique
- Indice 1 : Compare Q à la valeur seuil un demi : dans quel sens est-il ?
- Solution :
  - « On pourrait penser que Q grand donne un régime apériodique, sans oscillation. C'est faux : au-dessus de un demi, l'oscillateur oscille. »
    - texte : On pourrait penser : Q grand donne un régime apériodique.
    - strike : err_reg
  - « Ici Q vaut cinq, donc cinq est plus grand que un demi : le régime est pseudo-périodique. »
    - formule : $$Q = 5 > \tfrac{1}{2} \;\Rightarrow\; \text{régime pseudo-périodique}$$
    - box sur f_reg

## Étape 6 : 3) La pseudo-période

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** pseudo-périodique
  - box sur res_s4
- « Il reste la durée d'une oscillation, la pseudo-période. Elle n'est pas tout à fait celle d'un ressort sans frottement. »
  - titre d'étape : 3) La pseudo-période
  - formule : $$T = \dfrac{2\pi}{\omega_d}$$
- « La pulsation ω_d est un peu plus petite que ω₀, car les frottements ralentissent légèrement l'oscillation. »
  - formule : $$\omega_d = \omega_0\sqrt{1 - \dfrac{1}{4Q^2}}$$
  - underline sur f_wd
- « Les grandeurs ω₀ et Q sont déjà trouvées, donc il ne reste qu'à les remplacer dans ces deux formules. »
  - texte dans fig_ressort : T : une oscillation

Mot nouveau : **pseudo-période** : Durée d'une oscillation complète quand l'oscillateur est faiblement amorti.

**Question** (calcul) : Quelle est la pseudo-période T, en secondes ?
- Réponse attendue : 0.316 s (± 0.0018), calcul : `2 * pi / (sqrt(200 / 0.5) * sqrt(1 - 1 / (4 * 5^2)))`
- Indice 1 : Calcule d'abord ω_d avec ω₀ = 20 rad/s et Q = 5, puis T = 2π / ω_d.
- Solution :
  - « On pourrait penser que T vaut 2π divisé par ω₀. C'est faux : les frottements changent la pulsation, donc il faut utiliser ω_d. »
    - texte : On pourrait penser : T = 2π / ω₀.
    - strike : err_t
  - « Avec ω₀ égal à 20 et Q égal à 5, on obtient ω_d d'environ 19,9 rad/s, puis T d'environ 0,316 s. »
    - formule : $$T = \dfrac{2\pi}{19{,}9} \approx 0{,}316\ \text{s}$$
    - box sur f_t

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$T = \dfrac{2\pi}{19{,}9} \approx 0{,}316\ \text{s}$$
  - box sur res_s5
- « Voici la méthode à retenir pour ce type d'oscillateur. Elle se résume en cinq gestes, dans cet ordre. »
  - titre d'étape : À retenir
  - liste : Lire m, k et h dans l'équation. ; Calculer ω₀ = √(k/m), car ω₀ ne dépend que de m et de k. ; Calculer Q = mω₀/h, puis le comparer à un demi. ; Choisir le régime : pseudo-périodique si Q est plus grand que un demi. ; Si le régime est pseudo-périodique, calculer T = 2π/$\omega_d$.
- « L'ordre compte : Q dépend de ω₀, donc on calcule ω₀ avant Q, puis on compare Q au seuil. »
  - underline sur l_retenir « Calculer ω₀ = √(k/m) »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : question: question_rule: step `s2` (calcul): the solution is short: 2 beats at most
- s3 · suite · invalide : column solution[1]: 'f_qgrand' is 427 px too wide for the text column (624 px) | overlap beats[0]: 'lbl_rap' and 'lbl_q' overlap

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.3 min (plan), ≈ 4.8 min à la voix
- Coût : 0.0174 $
- Rythme et étiquettes : lesson ≈ 4.4 min of voice (target 3 to 4 min for moyen) ; plan of 4.3 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 10 of 15 gestures aim at what the same beat just wrote ; box: more than one box in s3, s5
