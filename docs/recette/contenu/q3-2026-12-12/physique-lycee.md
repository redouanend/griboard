# physique-lycee : La deuxième loi de Newton

- **Énoncé** : La deuxième loi de Newton, terminale spé physique
- **Domaine / niveau demandé** : Physique, lycée (notion)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Relier force et variation du vecteur vitesse ; Définir le vecteur accélération ; Énoncer la deuxième loi de Newton ; Appliquer la loi à un cas simple ; Identifier le référentiel et les hypothèses

## Plan

1. Pourquoi une force change le mouvement (explain, 35 s)
2. Le vecteur accélération (explain, 45 s)
3. Énoncer la loi (question, 40 s)
4. Un exemple : le palet (question, 50 s)
5. Le référentiel et les hypothèses (question, 35 s)
6. Erreurs à éviter (question, 35 s)
7. À retenir (explain, 30 s)

## Étape 1 : Pourquoi une force change le mouvement

- « Un palet posé sur la glace reste immobile, ou glisse à vitesse constante, tant que rien ne le pousse. Dès qu'on exerce une force, son mouvement change. »
  - titre d'étape : 1. Pourquoi une force change le mouvement
  - texte : Une force **modifie** le vecteur vitesse : le palet accélère, ralentit ou tourne.
  - figure fig_palet (560×300) : vide, remplie ensuite
  - dessin line glace dans fig_palet
  - dessin group palet dans fig_palet
  - texte dans fig_palet : palet
- « Pour une même force, un palet lourd change moins vite de vitesse qu'un palet léger. C'est l'inertie : la masse résiste au changement. »
  - texte : Plus la masse $m$ est grande, plus il faut de force pour la même variation.
  - underline sur t_masse « plus il faut de force »
- « Le fait que la vitesse change est au cœur de tout. Pour le décrire précisément, il faut un outil : le vecteur accélération. »
  - texte : **Idée clé :** une force crée une variation de vitesse.

## Étape 2 : Le vecteur accélération

- « Le vecteur vitesse peut changer de valeur, de direction, ou les deux. Pour mesurer ce changement, on regarde la variation de vitesse pendant un petit intervalle de temps. »
  - titre d'étape : 2. Le vecteur accélération
  - texte : Variation de vitesse : $\Delta\vec{v} = \vec{v}_2 - \vec{v}_1$
  - figure fig_acc (560×300) : vide, remplie ensuite
  - dessin arrow v1 dans fig_acc
  - dessin arrow v2 dans fig_acc
- « Sur la figure, la flèche grise est la vitesse au début, la flèche bleue la vitesse un peu plus tard. La flèche qui relie leurs pointes représente la variation. »
  - dessin arrow dv dans fig_acc
  - texte : Δv
- « Plus la variation est faite vite, plus la variation de vitesse est grande pour le même intervalle. On divise donc par la durée. »
  - formule : $$\vec{a} = \frac{\Delta\vec{v}}{\Delta t}$$
  - underline sur f_acc
- « Le vecteur accélération a la même direction et le même sens que la variation de vitesse. Son unité est le mètre par seconde carrée. »
  - texte : **Définition :** $\vec{a}$ est le vecteur accélération, en m/s².
  - mark sur t_unit « le vecteur accélération »

Mot nouveau : **vecteur accélération** : Vecteur qui mesure à quelle vitesse le vecteur vitesse change.

## Étape 3 : Énoncer la loi

- « Tu connais maintenant le vecteur accélération. Il reste à relier trois grandeurs : la somme des forces qui agissent sur le corps, sa masse et son accélération. »
  - titre d'étape : 3. Énoncer la loi
  - texte : Données : masse $m$, accélération $\vec{a}$, somme des forces $\sum\vec{F}$.
- « La masse est la grandeur qui résiste au changement de vitesse. L'accélération, elle, est la conséquence du mouvement. »
  - texte : Relier : $\sum\vec{F}$, $m$ et $\vec{a}$, dans le référentiel galiléen.
  - underline sur t_rel « référentiel galiléen »

**Question** (qcm) : Laquelle de ces relations est la deuxième loi de Newton ?
  - 1. ΣF = a / m
  - 2. ΣF = m × a
  - 3. ΣF = m + a
- Réponse attendue : choix 2 : ΣF = m × a
- Indice 1 : Regarde comment la masse et l'accélération se combinent : multiplier ou additionner ?
- Solution :
  - « On pourrait penser à diviser l'accélération par la masse, mais une force plus grande donne une accélération plus grande, pas plus petite. »
    - texte : $\sum\vec{F} = \frac{\vec{a}}{m}$ : faux, la force augmente avec $a$.
    - strike : t_faux
    - formule : $$\sum\vec{F} = m\,\vec{a}$$
    - box sur f_loi

## Étape 4 : Un exemple : le palet

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** ΣF = m × a
- « Reprenons le palet posé sur la glace. On le pousse avec une seule force, horizontale, dans le sens de son mouvement. »
  - titre d'étape : 4. Un exemple : le palet
  - texte : Données : masse $m = 2$ kg, somme des forces $\sum\vec{F} = 6$ N.
- « La règle qu'on vient d'écrire relie la force, la masse et l'accélération. La masse et la force sont connues. »
  - formule : $$\sum\vec{F} = m\,\vec{a}$$
  - underline sur f_rule
- « Pour obtenir l'accélération seule, on divise les deux côtés par la masse. La masse passe alors de l'autre côté. »
  - formule : $$\vec{a} = \frac{\sum\vec{F}}{m}$$

**Question** (calcul) : Quelle est l'accélération du palet, en m/s² ?
- Réponse attendue : 3 m/s² (± 0), calcul : `F / m`
- Indice 1 : Tu as la force et la masse : une seule division suffit.
- Solution :
  - « On pourrait penser à diviser la masse par la force, mais ce résultat serait en kilogramme par newton, pas en mètre par seconde carrée. »
    - texte : $a = \frac{m}{\sum F}$ : faux, l'unité serait kg/N.
    - strike : t_err
    - formule : $$a = \frac{6}{2} = 3\ \text{m/s}^2$$
    - box sur f_res

## Étape 5 : Le référentiel et les hypothèses

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 3 m/s²
- « Jusqu'ici, on a observé le palet depuis le sol. Ce point de vue s'appelle un référentiel, et il compte beaucoup pour appliquer la loi. »
  - titre d'étape : 5. Le référentiel et les hypothèses
  - texte : **Référentiel :** le point de vue depuis lequel on observe le mouvement.
  - mark sur t_ref « le point de vue depuis lequel on observe le mouvement »
- « Imagine une voiture qui freine brutalement. Depuis l'intérieur, un objet posé sur le plancher semble partir tout seul vers l'avant. »
  - texte : Dans une voiture qui freine, le palet semble partir sans force.
  - circle sur t_voiture « semble partir sans force »

**Question** (qcm) : Dans quel type de référentiel la deuxième loi de Newton s'applique-t-elle telle quelle ?
  - 1. Un référentiel en accélération
  - 2. Un référentiel galiléen
  - 3. Un référentiel qui tourne
- Réponse attendue : choix 2 : Un référentiel galiléen
- Indice 1 : Pense au palet de la voiture : le mouvement paraît-il changer sans force ?
- Solution :
  - « On pourrait penser que n'importe quel point de vue convient, mais la voiture qui freine montre le contraire : le palet accélère sans force visible. »
    - texte : Tout référentiel convient : faux, le palet accélère sans force.
    - strike : t_faux_2
    - texte : La loi s'applique dans un référentiel galiléen.
    - box sur t_vrai

## Étape 6 : Erreurs à éviter

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Un référentiel galiléen
- « Attention aux erreurs qui reviennent souvent. La première concerne la force : elle n'est pas un effet de la vitesse, elle agit directement sur l'accélération. »
  - titre d'étape : 6. Erreurs à éviter
  - texte : **Erreur fréquente :** croire que la force dépend de la vitesse.
  - underline sur t_err6 « croire que la force dépend de la vitesse »
- « Dans la relation, la somme des forces est au même niveau que la masse fois l'accélération. Ce sont les seules grandeurs à regarder. »
  - formule : $$\sum\vec{F} = m\,\vec{a}$$
  - underline sur f_rel6

**Question** (predire) : Si on double la somme des forces sans changer la masse, l'accélération…
  - 1. double
  - 2. reste la même
  - 3. est divisée par deux
- Réponse attendue : choix 1 : double
- Indice 1 : Dans la relation, la force et l'accélération sont-elles du même côté ?
- Solution :
  - « On pourrait penser que l'accélération reste la même, mais la masse ne change pas et la force, elle, augmente : l'accélération doit suivre. »
    - texte : L'accélération reste la même : faux, la force a doublé.
    - strike : t_faux6
    - texte : L'accélération double, car a = ΣF / m.
    - box sur t_vrai6

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** double
- « Retenons la méthode. Pour appliquer la deuxième loi de Newton à un corps, il faut suivre quelques étapes, toujours dans le même ordre. »
  - titre d'étape : 7. À retenir
  - texte : **Méthode :**
- « D'abord, choisir un référentiel galiléen et le système étudié. Ensuite, faire le bilan des forces qui s'exercent sur lui. »
  - liste : Choisir le référentiel galiléen et le système étudié. ; Faire le bilan des forces extérieures. ; Écrire la somme vectorielle des forces. ; Appliquer ΣF = m × a et en tirer a = ΣF / m.
- « Ensuite, on écrit la somme vectorielle des forces, puis on applique la relation avec la masse. Enfin, on tire l'accélération. »
  - underline sur l_ret « ΣF = m × a »

Mot nouveau : **référentiel galiléen** : Point de vue dans lequel un corps isolé garde une vitesse constante.

## Contrôles et coût

Aucun refus.

- Appels : 7, réparations : 0, escalades : 0
- Durée prévue : 4.5 min (plan), ≈ 4.4 min à la voix
- Coût : 0.0133 $
- Rythme et étiquettes : lesson ≈ 4.0 min of voice (target 3 to 4 min for moyen) ; plan of 4.5 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 0 at most) ; geste: 13 of 14 gestures aim at what the same beat just wrote
