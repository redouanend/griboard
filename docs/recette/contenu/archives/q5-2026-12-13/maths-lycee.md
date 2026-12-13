# maths-lycee : La dérivée : la vitesse instantanée

- **Énoncé** : la dérivée c'est quoi concrètement ? on vient de commencer en 1re
- **Domaine / niveau demandé** : Maths, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Vitesse moyenne et vitesse instantanée ; Taux d'accroissement ; Nombre dérivé comme pente de la tangente ; Fonction dérivée

## Plan

1. Une vitesse qui change (explain, 35 s)
2. La pente d'une courbe (explain, 45 s)
3. À toi : La pente d'une courbe (question, 45 s)
4. Sécante et tangente (question, 45 s)
5. Définition de la dérivée (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Une vitesse qui change

- « Imagine une voiture qui accélère : son compteur n'affiche pas toujours la même vitesse. Pour parler de sa vitesse à un instant précis, il faut un nouvel outil. »
  - titre d'étape : 1. Une vitesse qui change
  - texte : La vitesse change : comment la mesurer **à un instant précis** ?
  - figure fil (560×200) : vide, remplie ensuite
  - dessin group car dans fil
  - dessin line road dans fil
- « Sur un trajet, on calcule une vitesse moyenne : distance divisée par durée. Mais elle ne dit rien de l'instant t précis. »
  - formule : $$v_{\text{moy}} = \dfrac{\Delta d}{\Delta t}$$
  - box sur f_moy

## Étape 2 : La pente d'une courbe

- « Pour un instant précis, on regarde la voiture sur un très petit intervalle de temps. »
  - titre d'étape : 2. La pente d'une courbe
  - dessin line m1 dans fil
  - texte dans fil : t₁
- « Entre deux positions, la vitesse moyenne est la pente de la droite qui les relie. »
  - dessin line m2 dans fil
  - texte dans fil : t₂
  - dessin arrow gap dans fil
- « On rapproche ensuite la seconde position de la première : le rapport se stabilise. »
  - texte dans fil : intervalle de plus en plus petit
- « Cette valeur limite est le nombre dérivé, la pente de la courbe à cet instant. »
  - texte : Nombre dérivé : pente de la courbe en un point, noté $f'(a)$.
  - mark sur t_nd « pente de la courbe en un point »

Mot nouveau : **nombre dérivé** : La pente de la courbe en un point, c'est-à-dire la vitesse de changement à cet instant.

## Étape 3 : À toi : La pente d'une courbe

- « Une pente se lit comme une inclinaison : plus la droite est raide, plus la montée est rapide. »
  - dessin line x3 dans fil
  - texte dans fil : t₃
- « Regarde la courbe de la voiture à droite de la figure, quand elle accélère de plus en plus. »

**Question** (predire) : Quand la voiture accélère, la pente de la courbe en un point…
  - 1. augmente
  - 2. diminue
  - 3. reste constante
- Réponse attendue : choix 1 : augmente
- Indice 1 : Pense à ce qui se passe quand la courbe se redresse.
- Solution :
  - « On pourrait penser que la pente reste la même, puisque la voiture avance toujours. »
  - « Non : la courbe se redresse, donc la pente augmente. La bonne réponse est augmente. »

## Étape 4 : Sécante et tangente

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** augmente
- « Sa pente se calcule comme une vitesse moyenne entre ces deux points. »
  - titre d'étape : 3. Sécante et tangente
  - dessin line sec dans fil
- « Imagine maintenant que le second point glisse vers le premier, de plus en plus près, et observe ce que devient la sécante. »
  - dessin line tan dans fil
- « Cette droite limite est la tangente : sa pente est celle de la courbe en ce point. »
  - texte : Tangente : pente exacte de la courbe au point d'abscisse $a$.
  - mark sur t_tan « pente exacte de la courbe »

Mot nouveau : **sécante** : Droite qui coupe une courbe en deux points.

**Question** (qcm) : Pour trouver la pente exacte de la courbe à un instant, on fait quoi ?
  - 1. Rapprocher les points
  - 2. Moyenner les pentes
  - 3. Prendre une distance fixe
- Réponse attendue : choix 1 : Rapprocher les points
- Indice 1 : Pense à ce qui arrive à la sécante quand le second point se rapproche du premier.
- Solution :
  - « On pourrait penser à moyenner les pentes, mais une moyenne garde l'écart entre les deux points. »
    - texte : Moyenner les pentes : faux, l'écart reste.
    - strike : t_err
  - « Il faut rapprocher les deux points : la sécante devient la tangente, et sa pente est la bonne. »
    - texte : Bonne réponse : rapprocher les points.
    - box sur t_ok

## Étape 5 : Définition de la dérivée

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** Rapprocher les points
- « Appelons h l'écart entre les deux abscisses : le taux d'accroissement est la variation de f divisée par h. »
  - titre d'étape : 4. Définition de la dérivée
  - formule : $$\frac{f(a+h)-f(a)}{h}$$
  - dessin arrow hgap dans fil
  - texte dans fil : h
- « Si l'écart h devient de plus en plus petit, ce taux se rapproche de la pente de la tangente. »
  - texte : Quand $h$ se rapproche de $\dots$
  - mark sur t_lim « se rapproche »
- « Le nombre dérivé est la limite de ce taux, c'est-à-dire la valeur vers laquelle il se rapproche. »
  - formule : $$f'(a) = \lim_{h \to \dots} \frac{f(a+h)-f(a)}{h}$$

**Question** (completer) : Complète : la limite se prend quand h tend vers …
- Réponse attendue : critères : 0
- Indice 1 : Pense à ce que devient h quand la sécante devient la tangente.
- Solution :
  - « On pourrait penser à h égal à 1, mais avec un écart de 1 on garde une sécante. »
    - texte : h = 1 : faux, la sécante reste une sécante.
    - strike : t_err_2
  - « Il faut que h tende vers zéro : les deux points se confondent et la sécante devient la tangente. »
    - formule : $$h \to 0$$
    - box sur f_ok

## Étape 6 : À retenir

- « Retenons la méthode en trois gestes, à refaire chaque fois qu'on cherche une dérivée en un point. »
  - titre d'étape : 5. À retenir
  - texte : **Méthode** pour le nombre dérivé en $a$ :
- « D'abord, on calcule l'image de a plus h, puis on soustrait l'image de a. »
  - liste : Calculer $f(a+h) - f(a)$. ; Diviser par $h$. ; Faire tendre $h$ vers $0$.
- « Ensuite, on divise par h, l'écart entre les deux points, pour obtenir le taux d'accroissement. »
  - circle sur f_taux
- « Enfin, on fait tendre h vers zéro : la sécante devient la tangente, et sa pente donne le nombre dérivé. »
  - underline sur f_def
  - tick sur l_meth

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : given beats[1]: answer_given: the answer of the « À toi » question (« Rapprocher les points ») is already said before it: « Quand le second point se rapproche du premier, la sécante tourne et finit par ne toucher l… ». Make the student search first: this beat prepares the question without its answer

Retiré par le code :

- s2_a : 't_obs' left out
- s2_a : 't_fausse' left out
- s2_a : 't_bonne' left out
- s3 : 'lbl_sec' left out
- s3 : 'lbl_tan' left out
- s3 : sentence cut: "Une droite qui coupe la courbe en deux points s'appelle une sécante."

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 3.5 min à la voix
- Coût : 0.0116 $
- Rythme et étiquettes : lesson ≈ 3.1 min of voice (target 1.5 to 3 min for court) ; plan of 3.9 min (target 1.5 to 3 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 6 of 8 gestures aim at what the same beat just wrote
