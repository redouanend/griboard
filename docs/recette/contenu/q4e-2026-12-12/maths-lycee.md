# maths-lycee : La dérivée : la vitesse d'un changement

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Interpréter la dérivée comme une vitesse de variation ; Lire le nombre dérivé comme pente de la tangente ; Relier taux d'accroissement et limite

## Plan

1. Une voiture qui accélère (explain, 40 s)
2. La pente d'une courbe (explain, 50 s)
3. À toi : La pente d'une courbe (question, 45 s)
4. La tangente, pente instantanée (question, 50 s)
5. Le nombre dérivé (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Une voiture qui accélère

- « Imagine une voiture : sa distance parcourue augmente avec le temps. Ce qui nous intéresse, c'est à quelle vitesse elle avance à un instant précis. »
  - titre d'étape : 1. Une voiture qui accélère
  - texte : Une voiture : distance $d$ en fonction du temps $t$.
  - figure scene (560×448) : vide, remplie ensuite
  - dessin axes ax dans scene ; étiquettes : t (s) · d (m)
  - dessin curve dcurve dans scene ; courbes : y = x^2 sur [0.0, 6.0]
- « Sur ce graphe, la courbe monte de plus en plus raide : la voiture accélère. La vitesse à un instant est la pente de la courbe à cet instant. »
  - texte : **Idée clé :** la vitesse instantanée = la pente de la courbe en un point.
  - underline sur t_idee « la pente de la courbe »

## Étape 2 : La pente d'une courbe

- « Prenons deux instants : à deux secondes, la voiture a parcouru quatre mètres, et à quatre secondes, seize mètres. »
  - dessin point pa dans scene
  - texte dans scene : A (2 ; 4)
  - dessin point pb dans scene
  - texte dans scene : B (4 ; 16)
- « Je relie A et B par une droite : c'est une sécante. Sa pente donne la vitesse moyenne entre ces deux instants. »
  - dessin line sec dans scene
- « La pente, c'est la variation de d divisée par la variation de t. Ici, seize moins quatre, sur quatre moins deux. »
  - texte : Pente de la sécante AB :
  - formule : $$\frac{16 - 4}{4 - 2} = 6\ \text{m/s}$$
- « Plus le point B se rapproche de A, plus cette pente se rapproche de la vitesse exacte à deux secondes. »
  - mark sur t_vmoy « Pente de la sécante AB »

Mot nouveau : **sécante** : Droite qui coupe une courbe en deux points.

## Étape 3 : À toi : La pente d'une courbe

- « Reprenons la voiture, mais à deux autres instants : une seconde, puis trois secondes. »
  - dessin point pc dans scene
  - texte dans scene : C (1 ; 1)
- « À une seconde, la voiture a parcouru un mètre. À trois secondes, elle en a parcouru neuf. »
  - dessin point pd dans scene
  - texte dans scene : D (3 ; 9)
- « Je trace la sécante CD. La pente vaut la variation de d divisée par la variation de t, comme pour AB. »
  - dessin line sec2 dans scene
- « Les coordonnées de C et D sont sur le graphe, et la règle est la même que pour la sécante AB. »
  - mark sur lbld « D (3 ; 9) »

**Question** (calcul) : Quelle est la pente de la sécante CD ?
- Réponse attendue : 4 m/s (± 0), calcul : `(9 - 1) / (3 - 1)`
- Indice 1 : Pour chaque point, lis d en ordonnée et t en abscisse, puis fais la différence.
- Solution :
  - « On pourrait penser à diviser 9 par 3, soit 3 m/s. Mais ce n'est pas la variation : il faut retrancher les deux valeurs de d et de t. »
    - texte : On pourrait penser à diviser 9 par 3 : 3 m/s.
    - strike : t_err
  - « Donc la pente est neuf moins un, sur trois moins un, soit quatre mètres par seconde. »
    - formule : $$\frac{9 - 1}{3 - 1} = 4\ \text{m/s}$$
    - box sur f_good

**Élève simulé (erreur)** : réponse « 9 » (fausse) → indice 1 vu : « Pour chaque point, lis d en ordonnée et t en abscisse, puis fais la différence. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Rapprochons maintenant un point E de A, à deux virgule cinq secondes. La sécante AE se redresse déjà vers la courbe. »
  - « Quand E se rapproche encore de A, la sécante tourne et finit par toucher la courbe en un seul point : c'est la tangente. »

## Étape 4 : La tangente, pente instantanée

- « C'est bien ça : j'écris le résultat. »
  - formule : $$\frac{9 - 1}{3 - 1} = 4\ \text{m/s}$$
- « Beaucoup pensent qu'il suffit de diviser d par t. Mais ce quotient ne mesure pas une variation, donc il ne donne pas la vitesse à l'instant A. »
- « Je trace maintenant une droite qui touche la courbe au point A, sans couper la courbe en un second point. »
  - dessin line tan dans scene
- « C'est elle qui donne la vitesse exacte à deux secondes. »

**Question** (predire) : Quand le point B se rapproche de A, la sécante AB tend vers…
  - 1. la tangente en A
  - 2. la droite à 6 m/s
  - 3. une pente négative
- Réponse attendue : choix 1 : la tangente en A
- Indice 1 : Une sécante coupe la courbe en deux points ; que devient-elle quand ces deux points se confondent ?
- Solution :
  - « On pourrait penser que la sécante garde la pente 6 de AB. Mais la pente 6 vient d'un écart de deux secondes, qui disparaît quand B rejoint A. »
    - texte : On pourrait penser que la pente reste 6.
    - strike : t_err3
  - « La sécante devient la tangente en A : sa pente est la vitesse instantanée à deux secondes. »
    - mark sur tan

## Étape 5 : Le nombre dérivé

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** la tangente en A
- « Pour la voiture, la distance suit d égale t au carré. Sa vitesse à un instant t vaut deux fois t. »
  - formule : $$d = t^2 \quad\Rightarrow\quad v(t) = 2t$$
- « Ce nombre v de t s'appelle le nombre dérivé de la fonction en t. On le note d prime de t. »
  - texte : Ce nombre est le **nombre dérivé** en $t$, noté $d'(t)$.
  - mark sur t_nd « nombre dérivé »

Mot nouveau : **nombre dérivé** : Vitesse de variation de la fonction à un instant donné.

**Question** (calcul) : Quelle est la vitesse de la voiture à 3 secondes ?
- Réponse attendue : 6 m/s (± 0), calcul : `2 * 3`
- Indice 1 : Dans la règle v(t) = 2t, remplace t par 3.
- Solution :
  - « On pourrait penser à prendre la distance, 9 mètres. Mais 9 mètres est une distance, pas une vitesse : il faut l'unité mètre par seconde. »
    - texte : On pourrait penser : 9 m.
    - strike : t_err4
  - « Avec t égal à trois, deux fois trois fait six : la vitesse à trois secondes vaut six mètres par seconde. »
    - formule : $$v(3) = 2 \times 3 = 6\ \text{m/s}$$
    - box sur f_v3

**Élève simulé (erreur)** : réponse « 9 » (fausse) → indice 1 vu : « Dans la règle v(t) = 2t, remplace t par 3. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Pour retenir cette notion, garde la méthode en quatre temps. Chaque étape se justifie par ce qu'on a vu sur la voiture. »
  - « D'abord, je calcule la pente de la sécante entre deux instants : c'est une vitesse moyenne, sur un intervalle. »
  - « Ensuite, je rapproche le second point du premier, car c'est la seule façon d'obtenir la vitesse exacte à un instant précis. »
  - « Enfin, la pente de la tangente se lit directement, et la règle donne la valeur à n'importe quel instant. »

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$v(3) = 2 \times 3 = 6\ \text{m/s}$$
- « Beaucoup confondent la distance parcourue avec la vitesse. Neuf mètres, c'est une distance ; la vitesse, elle, se mesure en mètres par seconde. »
  - titre d'étape : 2. À retenir
  - texte : Distance en mètres, vitesse en m/s : ne pas confondre.
  - underline sur t_lacune « ne pas confondre »
- « Pour retrouver la méthode, je reprends les trois gestes que nous venons de faire, dans l'ordre. »
  - liste : Prendre deux instants proches et tracer la sécante. ; Rapprocher le second instant du premier : la sécante devient la tangente. ; Lire la pente de la tangente : c'est le nombre dérivé, donc la vitesse à cet instant.
- « Le nombre dérivé se lit donc sur la tangente, et il s'exprime dans l'unité de d divisée par celle de t. »
  - mark sur t_nd « nombre dérivé »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : question: question_rule: step `s3` (predire): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)

Retiré par le code :

- s3 : 'lbl_gap' left out
- s3 : 'lbl_tan' left out
- s3 : sentence cut: 'Une tangente touche la courbe en un seul point, ici le point A.'

- Appels : 9, réparations : 1, escalades : 0
- Durée prévue : 4.2 min (plan), ≈ 4.0 min à la voix
- Coût : 0.0149 $
- Rythme et étiquettes : lesson ≈ 3.7 min of voice (target 1.5 to 3 min for court) ; plan of 4.2 min (target 1.5 to 3 min)
- Usage du tableau (signalé) : geste: 5 of 9 gestures aim at what the same beat just wrote ; reponse_avant: answer already on the board before s4 (f_vmoy)
