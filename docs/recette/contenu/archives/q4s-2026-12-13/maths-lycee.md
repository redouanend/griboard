# maths-lycee : La dérivée : une vitesse de variation, concrètement

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Pente d'une droite ; Taux de variation entre deux points ; Sécante et tangente ; Nombre dérivé comme limite ; Lire une dérivée sur un graphique

## Plan

1. Une rue en pente (explain, 40 s)
2. Exemple : la pente entre deux points (explain, 50 s)
3. La sécante devient tangente (question, 50 s)
4. Définition du nombre dérivé (question, 50 s)
5. Un piège fréquent (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Une rue en pente

- « Imagine une rue en pente à vélo. Sur un tronçon, tu sens que ça monte plus ou moins fort : c'est cette idée de pente que la dérivée mesure. »
  - titre d'étape : 1. Une rue en pente
  - texte : **Idée clé :** la dérivée mesure à quel point une grandeur monte ou descend, à un endroit précis.
  - figure rue (560×395) : vide, remplie ensuite
  - dessin axes ax dans rue ; étiquettes : distance parcourue · altitude
  - dessin curve prof dans rue ; courbes : y = 0.25*x*x sur [0.0, 4.0]
- « Ici la courbe donne l'altitude de la rue selon la distance. Au début c'est presque plat, puis la route se redresse. La pente change d'un endroit à l'autre. »
  - dessin point pa dans rue
  - dessin point pb dans rue
  - texte dans rue : presque plat
  - texte dans rue : raide
- « Question de fond : comment donner un nombre à cette pente, en un seul point ? C'est exactement ce que la dérivée fournit, et on va le justifier pas à pas. »
  - texte : **Cherché :** un nombre qui mesure la pente de la courbe en un point.
  - circle sur t_cherche « la pente de la courbe en un point »

## Étape 2 : Exemple : la pente entre deux points

- « Prenons deux points de la courbe, A et B. Je les relie par un segment : c'est la droite qui passe par les deux, qu'on appelle sécante. »
  - titre d'étape : 2. Exemple : la pente entre deux points
  - texte : Altitude : $f(x) = 0{,}25\,x^2$. Points d'abscisses 1 et 3,5.
- « Pour mesurer cette pente, je regarde de combien on avance, puis de combien on monte. J'avance d'abord de deux unités et demie. »
  - dessin line jh dans rue
  - texte dans rue : +2,5
- « Ensuite je monte : l'altitude passe de zéro virgule vingt-cinq à trois virgule zéro six deux cinq, donc un gain d'environ deux virgule huit. »
  - dessin line jv dans rue
  - texte dans rue : +2,8125
- « La pente, c'est la hauteur gagnée divisée par la distance avancée. J'écris le calcul en entier, une transformation par ligne. »
  - formule : $$m = \frac{f(3{,}5) - f(1)}{3{,}5 - 1}$$
  - formule : $$m = \frac{3{,}0625 - 0{,}25}{2{,}5}$$
- « Deux virgule huit un deux cinq divisé par deux virgule cinq donne un virgule cent vingt-cinq : en moyenne, la route monte de un virgule un peu plus d'un mètre par mètre. »
  - formule : $$m = \frac{2{,}8125}{2{,}5} = 1{,}125$$
  - box sur m3
- « Attention : ce nombre est une pente moyenne entre A et B. La route est plus plate au début et plus raide à la fin, donc il ne dit pas la pente en un seul point. »
  - texte : **Autrement dit :** c'est une pente **moyenne** entre A et B, pas en un point.
  - underline sur t_moy « moyenne »

## Étape 3 : La sécante devient tangente

- « Gardons le point A fixe et rapprochons B de lui. Je trace une nouvelle sécante, avec B à l'abscisse deux : la droite pivote autour de A. »
  - titre d'étape : 3. La sécante devient tangente
  - dessin point pc dans rue
  - dessin line sec2 dans rue
- « Les deux points sont plus proches, donc la droite colle mieux à la courbe autour de A. Rapprochons encore : B à l'abscisse un virgule cinq. »
  - dessin point pd dans rue
  - dessin line sec3 dans rue
- « Pour comprendre le mécanisme, je note la pente de chaque sécante : elle vient du même calcul que tout à l'heure, hauteur gagnée sur distance avancée. »
  - liste : B en 3,5 : pente 1,125 ; B en 2 : pente 0,75 ; B en 1,5 : pente 0,625
  - underline sur l_pentes « pente 1,125 »
- « Plus B s'approche de A, plus la pente de la sécante change peu. Elle semble se rapprocher d'une valeur limite : la pente de la courbe en A. »

**Question** (predire) : Quand B se rapproche encore de A, la pente de la sécante va…
  - 1. augmenter vers 1,125
  - 2. se rapprocher de 0,5
  - 3. devenir négative
- Réponse attendue : choix 2 : se rapprocher de 0,5
- Indice 1 : Regarde la liste : les pentes décroissent à chaque fois que B se rapproche.
- Solution :
  - « On pourrait penser que la pente revient vers un virgule cent vingt-cinq, mais la liste décroît quand B approche : ce nombre était celui du B lointain. »
    - texte : Erreur : la pente remonte vers 1,125.
    - strike : t_err
  - « Les pentes passent de un virgule un deux cinq à zéro virgule sept cinq, puis zéro virgule six deux cinq : elles tendent vers zéro virgule cinq, la pente en A. »
    - texte : Pente en A : elle tend vers 0,5.
    - box sur t_lim

**Élève simulé (erreur)** : réponse « augmenter vers 1,125 » (fausse) → indice 1 vu : « Regarde la liste : les pentes décroissent à chaque fois que B se rapproche. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Donnons un nom à ce qu'on a vu. »
  - « Pour passer de la sécante à la tangente, on fait tendre h vers zéro, où h est l'écart entre les deux abscisses. La pente de la sécante s'écrit alors avec h. »
  - « Sur notre exemple, a vaut un. Le nombre dérivé est la pente de la tangente en A : c'est la valeur limite observée juste avant. »
  - « Pour la fonction f de x égale zéro virgule vingt-cinq x carré, on calcule la pente de la sécante entre un et un plus h, avant de faire tendre h vers zéro. »

## Étape 4 : Définition du nombre dérivé

- « C'est bien ça : j'écris la réponse. »
  - texte : Pente en A : elle tend vers 0,5.
- « Tu as d'abord pensé que la pente remonterait vers un virgule cent vingt-cinq : c'est la pente du B lointain, pas celle du B qui s'approche. Regardons autrement. »
  - titre d'étape : 4. Définition du nombre dérivé
  - dessin point pe dans rue
  - dessin line sec4 dans rue
- « Avec B à l'abscisse un virgule un, on avance de zéro virgule un et on monte de zéro virgule zéro cinq deux cinq. Le quotient donne zéro virgule cinq vingt-cinq : on tend bien vers un nombre fixe. »
  - formule : $$\frac{f(1{,}1)-f(1)}{0{,}1} = 0{,}525$$
- « Définition : quand l'écart h entre les deux abscisses tend vers zéro, la pente de la sécante tend vers un nombre. On l'appelle nombre dérivé de f en a. »
  - formule : $$f'(a) = \lim_{h \to 0} \frac{f(a+h)-f(a)}{h}$$
  - underline sur m4
- « Autrement dit, c'est la pente de la tangente en A, la droite qui colle à la courbe en ce seul point. Ici, ce nombre vaut zéro virgule cinq en a égal un. »
  - texte : **Autrement dit :** $f'(a)$ est la pente de la tangente en A.
  - underline sur t_tan « pente de la tangente »

**Question** (calcul) : Pour h = 0,01 en a = 1, quelle est la pente de la sécante, environ ?
- Réponse attendue : 0.5025 (± 0.01), calcul : `(0.25*1.01^2-0.25)/0.01`
- Indice 1 : Calcule d'abord f(1,01) = 0,25 × 1,01², puis soustrais f(1) = 0,25.
- Solution :
  - « On calcule f de un virgule zéro un : zéro virgule vingt-cinq fois un virgule zéro deux zéro un, soit zéro virgule vingt-cinq deux cinq zéro deux cinq. »
    - formule : $$f(1{,}01) = 0{,}25 \times 1{,}0201 = 0{,}255025$$
  - « On soustrait zéro virgule vingt-cinq, puis on divise par zéro virgule zéro un : on trouve environ zéro virgule cinq zéro deux cinq, très proche de zéro virgule cinq. »
    - formule : $$\frac{0{,}005025}{0{,}01} = 0{,}5025$$
    - box sur m_s2

## Étape 5 : Un piège fréquent

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{0{,}005025}{0{,}01} = 0{,}5025$$
- « Un piège fréquent : croire que la dérivée est la pente entre deux points éloignés, comme notre premier calcul. Or elle se mesure en un seul point, quand h tend vers zéro. »
  - titre d'étape : 5. Un piège fréquent
  - texte : Piège : prendre la pente moyenne entre A et B éloigné pour $f'(a)$.
- « Regarde la courbe : en A, la route est presque plate, alors qu'en B elle est raide. La pente change d'un point à l'autre, donc elle dépend du point choisi. »
  - strike : t_piege
  - point pb
  - texte : $f'(a)$ dépend du point $a$ choisi.
- « Pour notre rue, la fonction est f de x égale zéro virgule vingt-cinq x carré. Sa pente en un point vaut zéro virgule cinq fois l'abscisse : c'est la règle qu'on démontrera ensuite. »
  - texte : Pour $f(x) = 0{,}25\,x^2$ : pente en $a$ égale $0{,}5\,a$.

**Question** (calcul) : Avec cette règle, quelle est la pente de la rue au point d'abscisse 3 ?
- Réponse attendue : 1.5 (± 0.03), calcul : `0.5*3`
- Indice 1 : Remplace a par 3 dans la règle : pente = 0,5 × a.
- Solution :
  - « On pourrait garder la pente un virgule cent vingt-cinq de tout à l'heure, mais elle valait seulement entre les abscisses un et trois virgule cinq, pas en trois. »
    - texte : Erreur : pente en 3 égale 1,125.
    - strike : t_err5
  - « Avec la règle, zéro virgule cinq fois trois donne un virgule cinq : la route est plus raide en trois qu'en un. »
    - formule : $$f'(3) = 0{,}5 \times 3 = 1{,}5$$
    - box sur m_p5

**Élève simulé (erreur)** : réponse « 3 » (fausse) → indice 1 vu : « Remplace a par 3 dans la règle : pente = 0,5 × a. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Récapitulons la méthode pour retrouver une pente en un point, étape par étape. Elle s'appuie sur tout ce qu'on a justifié avec notre rue en pente. »
  - « Cette limite, c'est le nombre dérivé : la pente de la tangente en A. Sur notre rue, il valait zéro virgule cinq en un, et un virgule cinq en trois. »
  - « Et rappelle-toi le piège : une pente entre deux points éloignés n'est qu'une moyenne, alors que la dérivée dépend du point choisi. »

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$f'(3) = 0{,}5 \times 3 = 1{,}5$$
- « Tu as répondu trois : tu as sans doute pris l'abscisse pour la pente. Or la règle donne une pente qui vaut la moitié de l'abscisse, pas l'abscisse elle-même. »
  - titre d'étape : 6. À retenir
  - texte : **Attention :** l'abscisse $a$ n'est pas la pente. En $a = 3$, la pente est $1{,}5$.
  - underline sur t_conf « l'abscisse »
- « Reprenons avec la rue : en un, la pente vaut zéro virgule cinq, en trois elle vaut un virgule cinq. Plus on avance, plus la route est raide. »
  - point pa
  - liste : en $a = 1$ : pente $0{,}5$ ; en $a = 3$ : pente $1{,}5$
- « Voici la méthode à garder pour mesurer la pente en un point, étape après étape. »
  - liste : Choisir le point A d'abscisse $a$ et un point B tout proche. ; Calculer la pente de la sécante : hauteur gagnée sur distance avancée. ; Faire tendre $h$ vers zéro : la pente se stabilise. ; Cette valeur limite est le nombre dérivé $f'(a)$, pente de la tangente.
  - mark sur l_ret « pente de la tangente »
- « Retiens enfin que le nombre dérivé dépend du point choisi : la dérivée dit à quel point une grandeur monte ou descend, ici et maintenant. »
  - texte : **Dérivée = pente de la courbe en un point.**
  - box sur t_fin

## Contrôles et coût

Refus et réparations :

- s4 · suite · invalide : question: question_rule: step `s4` (calcul): `ask` is one short sentence (200 characters at most)
- s5 · suite · invalide : answer question: tol 0 for 1.5: a student cannot type it exactly

Retiré par le code :

- s2 : 'sec' left out
- s4 : 'tang' left out
- s4 : sentence cut: "Quand B tend vers A, la sécante devient la tangente : c'est la droite qui épouse la courbe en A."

- Appels : 10, réparations : 2, escalades : 0
- Durée prévue : 4.3 min (plan), ≈ 6.2 min à la voix
- Coût : 0.2522 $
- Rythme et étiquettes : lesson ≈ 5.8 min of voice (target 3 to 4 min for moyen) ; plan of 4.3 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 11 of 12 gestures aim at what the same beat just wrote
