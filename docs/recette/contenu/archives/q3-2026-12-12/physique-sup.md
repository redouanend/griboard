# physique-sup : Oscillateur amorti : pulsation, facteur de qualité, régime et pseudo-période

- **Énoncé** : Prépa / L1. Un oscillateur amorti obéit à m ẍ + h ẋ + k x = 0 avec m = 0,50 kg, k = 200 N/m et h = 2,0 kg/s. 1) Calculer la pulsation propre ω₀ et le facteur de qualité Q. 2) Quel est le régime ? 3) Calculer la pseudo-période.
- **Domaine / niveau demandé** : Physique, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Mettre l'équation sous la forme canonique et identifier ω₀ et Q ; Calculer la pulsation propre et le facteur de qualité ; Déduire le régime à partir de Q ; Calculer la pseudo-période

## Plan

1. Le système et les données (explain, 35 s)
2. 1) Pulsation propre ω₀ (question, 45 s)
3. 1) Facteur de qualité Q (question, 45 s)
4. 2) Quel régime ? (question, 40 s)
5. 3) La pseudo-période (question, 45 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le système et les données

- « Un oscillateur amorti est une masse accrochée à un ressort, freinée par un frein visqueux. On veut savoir comment elle revient à sa position d'équilibre. »
  - titre d'étape : 1. Le système et les données
  - texte : Équation : $m\ddot{x} + h\dot{x} + kx = 0$, avec $m = 0{,}50$ kg, $k = 200$ N/m, $h = 2{,}0$ kg/s.
  - figure scene (560×300) : vide, remplie ensuite
  - dessin group ress dans scene
  - dessin group masse dans scene
  - texte dans scene : m = 0,50 kg
- « Le ressort a une raideur k, le frein un coefficient h. Ces trois nombres suffisent à décrire le système. »
  - texte : **Données** : $m = 0{,}50$ kg, $k = 200$ N/m, $h = 2{,}0$ kg/s.
  - texte : **Cherché** : $\omega_0$, $Q$, le régime, la pseudo-période $T_a$.
  - circle sur t_cherche « $T_a$ »

## Étape 2 : 1) Pulsation propre ω₀

- « Première question : la pulsation propre, notée oméga zéro, décrit la vitesse d'oscillation que le système aurait sans frein. »
  - titre d'étape : 1) Pulsation propre ω₀
- « On divise toute l'équation par m, pour isoler le terme en x seconde. »
  - formule : $$\ddot{x} + \frac{h}{m}\,\dot{x} + \frac{k}{m}\,x = 0$$
- « On la compare à la forme canonique, où le terme en x a pour coefficient oméga zéro au carré. »
  - texte : Forme canonique : $\ddot{x} + \frac{\omega_0}{Q}\dot{x} + \omega_0^2\,x = 0$
  - circle sur t_canon
- « Donc oméga zéro au carré vaut k sur m : c'est la règle à retenir, elle sort de cette comparaison. »
  - formule : $$\omega_0^2 = \frac{k}{m}$$
- « Les valeurs de k et de m sont dans l'énoncé, en haut de la feuille. Voilà la règle et les données sous les yeux. »
  - circle sur t_donnees « $k = 200$ N/m »

**Question** (calcul) : Combien vaut ω₀ en rad/s ?
- Réponse attendue : 20 rad/s (± 0.4), calcul : `sqrt(k / m)`
- Indice 1 : Utilise la règle ω₀² = k/m, puis prends la racine carrée.
- Solution :
  - « On pourrait penser à diviser m par k, soit environ zéro virgule zéro vingt-cinq. C'est faux : la règle demande k sur m, et ω₀ est une pulsation en rad/s. »
    - texte : On pourrait penser à $m / k$.
    - strike : t_err
  - « Avec k sur m : deux cents divisé par zéro virgule cinq, soit quatre cents. Sa racine carrée donne vingt rad/s. »
    - formule : $$\omega_0 = \sqrt{\frac{200}{0{,}5}} = \sqrt{400} = 20\ \text{rad/s}$$
    - box sur f_sol
    - tick sur f_sol

## Étape 3 : 1) Facteur de qualité Q

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\omega_0 = \sqrt{\frac{200}{0{,}5}} = \sqrt{400} = 20\ \text{rad/s}$$
- « Deuxième question : le facteur de qualité Q dit si l'oscillation s'éteint vite ou lentement. Pour le trouver, on reprend la comparaison de tout à l'heure. »
  - titre d'étape : 1) Facteur de qualité Q
- « Dans la forme canonique, le coefficient de x point est oméga zéro sur Q. On le compare à celui de notre équation, h sur m. »
  - circle sur f_canon
  - formule : $$\frac{h}{m} = \frac{\omega_0}{Q}$$
- « Donc Q s'obtient en isolant Q : on multiplie par Q, puis on divise par h sur m. Il faut garder le bon ordre des facteurs. »
  - formule : $$Q = \frac{\omega_0 \, m}{h}$$
  - box sur f_q_gen
- « On a déjà oméga zéro, vingt rad par seconde, et les données m et h sont en haut de la feuille. »

**Question** (predire) : Si le frein h double, le facteur de qualité Q augmente, diminue ou reste le même ?
  - 1. augmente
  - 2. diminue
  - 3. reste le même
- Réponse attendue : choix 2 : diminue
- Indice 1 : Regarde où h apparaît dans Q = ω₀·m/h : est-ce au numérateur ou au dénominateur ?
- Solution :
  - « On pourrait penser qu'un frein plus fort donne plus d'oscillations, donc un Q plus grand. C'est faux : h est au dénominateur. »
    - texte : On pourrait penser que Q augmente avec $h$.
    - strike : t_err_q
  - « Si h double, on divise Q par deux : Q diminue. Plus le frein est fort, moins l'oscillation dure. »
    - formule : $$h \to 2h \quad\text{donc}\quad Q \to \frac{Q}{2}$$
    - box sur f_sol_q
    - tick sur f_sol_q

## Étape 4 : 2) Quel régime ?

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** diminue
- « Troisième question : le régime dépend de la valeur de Q. Si Q est supérieur à un demi, le système oscille avant de s'arrêter. »
  - titre d'étape : 2) Quel régime ?
- « Pour savoir où l'on se place, on reprend la formule de Q avec les valeurs trouvées. »
  - formule : $$Q = \frac{\omega_0\, m}{h} = \frac{20 \times 0{,}5}{2}$$
  - circle sur f_q_num
- « Le seuil à retenir est un demi : au-dessus, l'oscillation est amortie mais visible ; en dessous, il n'y a plus d'oscillation. »
  - texte : Seuil : $Q > \frac{1}{2}$ → oscillations ; $Q < \frac{1}{2}$ → pas d'oscillation.
  - underline sur t_seuil « oscillations »

**Question** (qcm) : Avec ce Q, quel est le régime du système ?
  - 1. apériodique
  - 2. pseudo-périodique
  - 3. critique
- Réponse attendue : choix 2 : pseudo-périodique
- Indice 1 : Compare Q à un demi, puis regarde si le système oscille.
- Solution :
  - « On pourrait penser au régime critique, car le frein semble bien réglé. C'est faux : le critique correspond à Q égal à un demi, et Q est bien plus grand. »
    - texte : On pourrait penser au régime critique.
    - strike : t_err_r
  - « Q est nettement supérieur à un demi : le régime est pseudo-périodique, la masse oscille en s'amortissant. »
    - formule : $$Q > \tfrac{1}{2} \quad\Rightarrow\quad \text{régime pseudo-périodique}$$
    - box sur f_sol_r
    - tick sur f_sol_r

## Étape 5 : 3) La pseudo-période

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** pseudo-périodique
- « Troisième question : la pseudo-période est la durée d'un aller-retour de la masse, quand elle oscille en s'amortissant. »
  - titre d'étape : 3) La pseudo-période
  - formule : $$T_a = \frac{2\pi}{\omega_a}$$
- « La pulsation ω_a des oscillations amorties est un peu plus petite que ω₀, à cause du frein. »
  - formule : $$\omega_a = \omega_0 \sqrt{1 - \frac{1}{4Q^2}}$$
  - circle sur f_wa
- « On remplace ω₀ par 20 rad/s et Q par 5 : le terme sous la racine vaut 0,99, donc ω_a vaut environ 19,9 rad/s. »
  - formule : $$\omega_a = 20\sqrt{1 - \frac{1}{100}} = 20\sqrt{0{,}99} \approx 19{,}9\ \text{rad/s}$$
- « Les deux valeurs de ω₀ et de Q sont déjà au tableau, il reste à reporter ω_a dans la formule de T_a. »
  - underline sur f_wa_num

Mot nouveau : **pseudo-période** : Durée d'un aller-retour de l'oscillation amortie, notée T_a.

**Question** (calcul) : Quelle est la pseudo-période $T_a$ en secondes ?
- Réponse attendue : 0.3157 s (± 0.001), calcul : `2 * pi / (sqrt(k / m) * sqrt(1 - 1 / (4 * Q^2)))`
- Indice 1 : Utilise T_a = 2π / ω_a avec ω_a ≈ 19,9 rad/s.
- Solution :
  - « On pourrait penser à prendre 2π sur ω₀, soit environ 0,314 s. C'est une approximation : la formule exacte utilise ω_a, plus petit que ω₀. »
    - texte : On pourrait penser à $2\pi / \omega_0$.
    - strike : t_err_t
  - « Avec ω_a ≈ 19,9 rad/s, on obtient une pseudo-période un peu plus longue que la période sans frein. »
    - formule : $$T_a = \frac{2\pi}{19{,}9} \approx 0{,}316\ \text{s}$$
    - box sur f_sol_t
    - tick sur f_sol_t

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$T_a = \frac{2\pi}{19{,}9} \approx 0{,}316\ \text{s}$$
- « Pour un oscillateur amorti, retiens la méthode en quatre temps. Chaque étape reprend le calcul que tu viens de faire. »
  - titre d'étape : À retenir
  - liste : Diviser l'équation par m pour la mettre sous forme canonique. ; Lire ω₀² = k / m, puis prendre la racine carrée. ; Calculer Q = ω₀ m / h, puis comparer Q à un demi. ; Calculer $\omega_a$, puis $T_a$ = 2π / $\omega_a$.
- « Le régime se lit directement sur Q : si Q est supérieur à un demi, le système oscille en s'amortissant. »
  - texte : Q supérieur à 1/2 : régime **pseudo-périodique**.
  - mark sur t_regime « pseudo-périodique »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : question: question_rule: step `s3` (qcm): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s3 · s3:reprise_1 · invalide : question: question_rule: step `s3` (calcul): the previous question was `calcul` too: never the same genre twice in a row, take `predire`, `qcm`, `completer`
- s4 · suite · invalide : schema: steps[3]{s4}.beats[2].do[1].text: 'Q > 1/2' is not in the text (bold marks ** left out, spaces as written) ('t_seuil')

- Appels : 9, réparations : 3, escalades : 0
- Durée prévue : 4.0 min (plan), ≈ 4.8 min à la voix
- Coût : 0.0150 $
- Rythme et étiquettes : lesson ≈ 4.4 min of voice (target 3 to 4 min for moyen)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 0 at most) ; geste: 11 of 14 gestures aim at what the same beat just wrote ; box: more than one box in s3 ; reponse_avant: answer already on the board before s4 (t_cherche)
