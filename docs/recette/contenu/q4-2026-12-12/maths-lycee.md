# maths-lycee : La dérivée : la vitesse instantanée d'une courbe

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Taux de variation entre deux instants ; Idée de limite et de tangente ; Dérivée comme pente instantanée ; Lire le signe de la dérivée

## Plan

1. Une vitesse qui change (explain, 35 s)
2. La sécante qui tourne (explain, 50 s)
3. Le taux de variation (question, 40 s)
4. La tangente : la limite (question, 50 s)
5. Lire la dérivée sur la courbe (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Une vitesse qui change

- « Une voiture roule, et son compteur affiche sa vitesse à chaque instant. Mais que veut dire « la vitesse à cet instant précis » ? »
  - titre d'étape : 1. Une vitesse qui change
  - texte : La dérivée mesure **une pente instantanée** : la vitesse de variation à un instant précis.
  - figure scene (560×388) : vide, remplie ensuite
  - dessin axes ax dans scene ; étiquettes : t · f(t)
  - dessin curve fc dans scene ; courbes : y = x*x sur [0.0, 2.4]
- « Regarde la courbe : elle monte de plus en plus vite. Une pente unique ne suffit pas, elle change à chaque point. »
  - texte : La pente change à chaque point.
  - point fc

## Étape 2 : La sécante qui tourne

- « Je prends deux points de la courbe : le premier à t égal 1, le second un peu plus loin, à t égal 1 plus h. »
  - titre d'étape : 2. La sécante qui tourne
  - dessin point pa dans scene
  - dessin point pb dans scene
  - texte dans scene : h = {{h:2}} s
- « La droite qui relie ces deux points s'appelle une sécante. Elle traverse la courbe, elle ne la touche pas seulement. »
  - dessin line sec dans scene
- « Je fais glisser le second point vers le premier : h diminue, et la sécante tourne autour du point fixe. »
  - animate h → 0.05
- « Sa pente se calcule : la hausse divisée par la longueur, soit f de un plus h moins f de un, le tout divisé par h. »
  - texte : Pente de la sécante : {{((1 + h)^2 - 1) / h:2}}
  - mark sur t_sec « Pente de la sécante »
- « Plus h devient petit, plus cette pente se stabilise, et la sécante se confond avec la droite qui touche la courbe en un seul point. »
  - texte : Quand h tend vers 0, la sécante devient la tangente.
  - underline sur t_limite « la tangente »

Mot nouveau : **sécante** : Droite qui coupe la courbe en deux points.

## Étape 3 : Le taux de variation

- « Je prends maintenant deux instants fixes, t égal 1 et t égal 2, et je regarde comment la courbe monte entre eux. »
  - dessin point pc dans scene
  - dessin line sec2 dans scene
- « Ce qui compte, c'est la hausse de la courbe divisée par la durée écoulée. On appelle ça le taux de variation. »
  - texte : Taux de variation entre deux instants :
  - formule : $$\frac{f(\text{fin}) - f(\text{début})}{\text{fin} - \text{début}}$$
  - box sur f_taux
- « Le départ est en t égal 1, où la courbe vaut 1. L'arrivée est en t égal 2, où elle vaut 4. »
  - texte dans scene : f(2) = 4
  - mark sur t_taux « Taux de variation »

**Question** (calcul) : Quel est le taux de variation de f entre t = 1 et t = 2 ?
- Réponse attendue : 3 (± 0), calcul : `(2^2 - 1^2) / (2 - 1)`
- Indice 1 : Calcule d'abord la hausse : f(2) moins f(1).
- Solution :
  - « On pourrait penser à oublier la durée et à ne garder que la hausse. Ce serait faux : la durée sert à comparer des vitesses. »
    - texte : Erreur fréquente : diviser par rien, ou ne pas diviser.
    - strike : t_err
  - « La hausse vaut 4 moins 1, soit 3, et la durée vaut 2 moins 1, soit 1. Le taux vaut donc 3. »
    - formule : $$\frac{f(2)-f(1)}{2-1} = \frac{4-1}{1} = 3$$
    - box sur f_sol

## Étape 4 : La tangente : la limite

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{f(2)-f(1)}{2-1} = \frac{4-1}{1} = 3$$
- « Reprenons la sécante avec h qui diminue. Je fixe h à zéro virgule un, pour voir ce qui se passe de plus près. »
  - dessin point pd dans scene
  - dessin line sec3 dans scene
- « Le calcul reste le même : la hausse de la courbe divisée par h, avec f de t égal t au carré. »
  - texte : Pente = (f(1 + h) − f(1)) / h, avec f(t) = t²

Mot nouveau : **limite** : Valeur vers laquelle se rapproche un nombre quand une autre valeur tend vers un point.

**Question** (calcul) : Pour h = 0,1, quelle est la pente de la sécante entre t = 1 et t = 1,1 ?
- Réponse attendue : 2.1 (± 0.01), calcul : `((1 + 0.1)^2 - 1) / 0.1`
- Indice 1 : Calcule d'abord 1,1 au carré, puis retranche 1.
- Solution :
  - « On pourrait penser à prendre 1,1 directement comme pente. Ce serait faux : 1,1 au carré vaut 1,21, et la hausse est 0,21. »
    - texte : Erreur : pente = 1,1 (oubli du carré).
    - strike : t_err2
  - « La hausse vaut 1,21 moins 1, soit 0,21, divisée par 0,1 : la pente vaut 2,1. »
    - formule : $$\frac{1{,}21-1}{0{,}1} = 2{,}1$$
    - box sur f_sol2

## Étape 5 : Lire la dérivée sur la courbe

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{1{,}21-1}{0{,}1} = 2{,}1$$
- « Reprenons la sécante, et laissons le second point se rapprocher du premier, très près. »
  - animate h → 0.05
  - dessin point pe dans scene
- « Les deux points sont presque confondus, et la sécante ressemble de plus en plus à une droite qui touche la courbe. »
  - dessin line sec4 dans scene
  - mark sur t_limite « la tangente »
- « Retiens que la pente de la sécante se stabilise vers une valeur unique, celle de la tangente au point d'abscisse 1. »
  - texte : Pente de la tangente en t = 1 : la limite de la pente de la sécante.

**Question** (calcul) : Quand h tend vers 0, vers quelle valeur tend la pente de la sécante en t = 1 ?
- Réponse attendue : 2 (± 0), calcul : `2`
- Indice 1 : Regarde les pentes calculées : 2,1 pour h = 0,1, et elles diminuent avec h.
- Solution :
  - « On pourrait penser à 1, la valeur de f en 1. Ce serait faux : f(1) est une hauteur, pas une pente. »
    - texte : Erreur : confondre la hauteur f(1) avec la pente.
    - strike : t_err3
  - « La pente tend vers 2 : la tangente en t égal 1 a pour pente 2. »
    - formule : $$\lim_{h\to 0}\frac{(1+h)^2-1}{h} = 2$$
    - box sur f_sol3

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\lim_{h\to 0}\frac{(1+h)^2-1}{h} = 2$$
- « Pour retenir la méthode, il suffit de trois gestes, à refaire chaque fois qu'on cherche la vitesse en un instant. »
  - titre d'étape : 3. À retenir
  - liste : Calculer la hausse : f(a + h) − f(a). ; Diviser cette hausse par h, pour obtenir la pente de la sécante. ; Faire tendre h vers 0 : la pente devient celle de la tangente au point d'abscisse a.
- « Le premier geste donne la hausse entre deux instants. Le deuxième la rapporte à une durée, le troisième la rend instantanée. »
  - underline sur t_limite « la tangente »
- « La dérivée en a, c'est donc cette limite : la pente de la tangente à la courbe au point d'abscisse a. »
  - mark sur t_pente_lim « la limite de la pente de la sécante »

## Contrôles et coût

Refus et réparations :

- s5 · suite · invalide : schema: steps[4]{s5}.beats[0].do[0]: value 0.02 is outside [0.05, 2] of 'h'
- s5 · s5:reprise_1_partielle · invalide : question: question_rule: step `s5` (predire): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 4.1 min (plan), ≈ 4.1 min à la voix
- Coût : 0.0122 $
- Rythme et étiquettes : plan of 4.1 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 6 of 10 gestures aim at what the same beat just wrote ; box: more than one box in s3
