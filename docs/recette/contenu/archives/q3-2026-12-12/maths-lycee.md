# maths-lycee : La dérivée : la vitesse instantanée

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Vitesse moyenne et vitesse instantanée ; Taux d'accroissement entre deux instants ; Tangente et nombre dérivé ; Lire la dérivée sur une courbe

## Plan

1. L'idée : une vitesse qui change (explain, 35 s)
2. La pente d'une courbe en un point (explain, 45 s)
3. Le taux d'accroissement (question, 40 s)
4. La dérivée, c'est la limite (question, 40 s)
5. À retenir (explain, 25 s)

## Étape 1 : L'idée : une vitesse qui change

- « Imagine une voiture : son compteur affiche sa vitesse à chaque instant. Elle n'a pas toujours la même vitesse, elle accélère, ralentit. La dérivée sert à décrire cette vitesse qui change. »
  - titre d'étape : 1. L'idée : une vitesse qui change
  - texte : Une voiture : sa **vitesse change** à chaque instant.
  - figure scene (560×300) : vide, remplie ensuite
  - dessin group car dans scene
  - dessin line road dans scene
- « Sur une route, la position de la voiture à l'instant t est une fonction, notée f. Une courbe montre comment cette position évolue au fil du temps. »
  - texte : Position à l'instant $t$ : $f(t)$.
  - figure graph (569×388) : vide, remplie ensuite
  - dessin axes ax dans graph ; étiquettes : t · f(t)
  - dessin curve fc dans graph ; courbes : y = 0.25*x*x sur [0.0, 6.0]
- « Sur cette courbe, la pente en chaque point indique à quelle vitesse la position change à cet instant. Plus la courbe monte vite, plus la voiture va vite. »
  - texte : **Idée clé :** la dérivée mesure la pente de la courbe, donc la vitesse.
  - mark sur t_idea « la dérivée mesure la pente de la courbe »

## Étape 2 : La pente d'une courbe en un point

- « Prenons un point de la courbe, à l'instant t égal à 2. Il est là, marqué A, et la courbe passe par lui. »
  - titre d'étape : 2. La pente d'une courbe en un point
  - dessin point pt_a dans graph
  - texte dans graph : A
- « Une droite qui coupe la courbe en deux points s'appelle une sécante. Prenons le point B, à l'instant 3, juste à côté. »
  - dessin line sec dans graph
  - dessin point pt_b dans graph
  - texte dans graph : B
- « La pente de cette sécante, c'est la variation de f divisée par la variation de t. Ici, elle vaut 1,25. »
  - formule : $$\frac{f(3)-f(2)}{3-2} = \frac{2{,}25-1}{1} = 1{,}25$$
  - box sur f_secante
- « Si on rapproche B de A, la sécante tourne peu à peu. »
  - dessin line tan dans graph
- « La pente de cette tangente au point A s'appelle le nombre dérivé en 2. Elle mesure la vitesse exacte à cet instant précis. »
  - mark sur t_idea « la dérivée mesure la pente de la courbe »
  - texte : **Nombre dérivé en 2** : pente de la tangente en A.
  - mark sur t_nd « Nombre dérivé en 2 »

Mot nouveau : **sécante** : Droite qui coupe la courbe en deux points.

## Étape 3 : Le taux d'accroissement

- « Une sécante relie deux points de la courbe. Sa pente a un nom : le taux d'accroissement entre les deux instants. »
  - titre d'étape : 3. Le taux d'accroissement
  - texte : **Taux d'accroissement** entre $a$ et $b$ :
  - formule : $$\frac{f(b)-f(a)}{b-a}$$
- « On prend la variation de la hauteur, puis on la divise par la variation du temps, exactement comme pour la sécante AB. »
  - dessin point pt_c dans graph
  - texte dans graph : C
  - underline sur f_taux
- « Le point C est à l'instant 4, et la courbe y passe à la hauteur 4. La sécante AC relie donc A et C. »
  - dessin line sec_ac dans graph
  - mark sur lbl_c « C »
- « Pour la sécante AC, on remplace a par 2 et b par 4 dans la formule : c'est la même opération, avec d'autres points. »
  - formule : $$\text{pente de } AC = \frac{f(4)-f(2)}{4-2}$$

**Question** (calcul) : Quelle est la pente de la sécante AC ?
- Réponse attendue : 1.5 (± 0.02), calcul : `(0.25*4*4-0.25*2*2)/(4-2)`
- Indice 1 : Calcule f(4) et f(2) d'abord, puis divise la différence par 4 − 2.
- Solution :
  - « On pourrait penser à diviser par 4, la valeur de t en C. C'est faux : il faut la variation de t, c'est-à-dire 4 moins 2. »
    - texte : Diviser par 4 : faux, c'est 4 − 2.
    - strike : t_err
  - « Avec f de 4 égal à 4 et f de 2 égal à 1, on trouve un et demi. »
    - formule : $$\frac{4-1}{4-2} = 1{,}5$$
    - box sur f_ok

## Étape 4 : La dérivée, c'est la limite

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{4-1}{4-2} = 1{,}5$$
- « Et si on rapproche B de A, en prenant un instant de plus en plus proche de 2 ? L'écart entre les deux instants devient de plus en plus petit. »
  - titre d'étape : 4. La dérivée, c'est la limite
  - dessin line sec_near dans graph
  - dessin point pt_near dans graph
- « Le taux d'accroissement se calcule toujours avec la même formule, mais l'écart b moins a devient très petit. »
  - formule : $$\frac{f(2+h)-f(2)}{h}\quad\text{avec } h \to 0$$
  - underline sur f_lim
- « Quand h tend vers zéro, la pente de la sécante se rapproche d'une valeur précise. Cherche ce que devient la droite AB quand B colle à A. »
  - underline sur f_lim

Mot nouveau : **limite** : Valeur vers laquelle une quantité se rapproche de plus en plus près.

**Question** (predire) : Quand B se rapproche de A, la sécante AB devient…
  - 1. la tangente en A
  - 2. verticale
  - 3. la même qu'avant
- Réponse attendue : choix 1 : la tangente en A
- Indice 1 : Pense à ce qui se passe quand les deux points se confondent presque.
- Solution :
  - « On pourrait penser qu'elle reste la même. C'est faux : B se rapproche de A, donc la droite change de pente. »
    - texte : Elle reste la même : faux, la pente change.
    - strike : t_err2
  - « Elle devient la tangente en A : la pente de cette droite est le nombre dérivé en 2. »
    - formule : $$\lim_{h\to 0}\frac{f(2+h)-f(2)}{h} = f'(2)$$
    - box sur f_ok2

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** la tangente en A
- « Voilà la méthode à retenir pour trouver la pente d'une courbe en un point. Trois gestes suffisent. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** pour la pente en un point :
- « D'abord, on écrit le taux d'accroissement entre le point de départ et un point tout proche, distant de h. »
  - liste : Écrire le taux d'accroissement entre a et a + h. ; Simplifier la fraction pour faire disparaître h au dénominateur. ; Faire tendre h vers zéro : le résultat est le nombre dérivé.
- « Ensuite, on simplifie, car c'est la seule façon de voir h disparaître. Enfin, on fait tendre h vers zéro. »
  - underline sur l_method « h vers zéro »
- « Cette méthode est celle de la tangente en A : la sécante tourne jusqu'à la toucher, et sa pente devient le nombre dérivé. »
  - mark sur t_nd « Nombre dérivé en 2 »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[2]: a question step needs a question
- s4 · suite · invalide : given beats[2]: answer_given: the answer of the « À toi » question (« la tangente en A ») is already said before it: « Quand h tend vers zéro, la sécante se rapproche de la tangente en A, et la pente de la séc… ». Make the student search first: this beat prepares the question without its answer; the | given beats[2]: answer_given: the answer of the « À toi » question (« la tangente en A ») is alr…

Retiré par le code :

- s2 : 'lbl_tan' left out
- s2 : sentence cut: "Elle finit par ne toucher la courbe qu'en A : c'est la tangente en A."

- Appels : 7, réparations : 2, escalades : 0
- Durée prévue : 3.1 min (plan), ≈ 3.9 min à la voix
- Coût : 0.0116 $
- Rythme et étiquettes : lesson ≈ 3.6 min of voice (target 1.5 to 3 min for court) ; plan of 3.1 min (target 1.5 to 3 min)
