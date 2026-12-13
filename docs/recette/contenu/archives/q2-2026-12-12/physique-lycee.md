# physique-lycee : La deuxième loi de Newton

- **Énoncé** : La deuxième loi de Newton, terminale spé physique
- **Domaine / niveau demandé** : Physique, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : La force et l'accélération liées ; La relation F = m·a et ses unités ; Ce que signifie la masse ; Appliquer la relation à un exemple

## Plan

1. Pousser un objet (explain, 35 s)
2. Prédire l'effet d'une force (question, 35 s)
3. La relation F = m·a (question, 45 s)
4. Un exemple chiffré (question, 40 s)
5. À retenir (explain, 25 s)

## Étape 1 : Pousser un objet

- « Tu pousses une caisse vide, puis la même caisse pleine. Avec la même poussée, la caisse vide part plus vite. »
  - titre d'étape : 1. Pousser un objet
  - texte : Une même **force** appliquée à deux objets de masses différentes ne donne pas la même **accélération**.
- « C'est ce que la deuxième loi de Newton explique : la force, la masse et l'accélération. »
  - figure scene (560×200) : vide, remplie ensuite
  - dessin group caisse_vide dans scene
  - dessin group caisse_pleine dans scene
  - texte dans scene : vide
  - texte dans scene : pleine

## Étape 2 : Prédire l'effet d'une force

- « Reprenons nos deux caisses. Elles reçoivent exactement la même poussée, la même force, mais elles n'ont pas la même masse. »
  - point caisse_pleine
  - highlight caisse_pleine
- « La caisse pleine est plus lourde : elle a plus de matière, donc plus d'inertie, c'est-à-dire plus de mal à changer de vitesse. »
  - texte : Même force F, masse m plus grande dans la caisse pleine.
- « Tu n'as pas encore la formule, mais tu peux prédire le sens du changement, sans aucun calcul. »
  - circle sur lbl_p
- « On compare donc la caisse pleine à la caisse vide, sous la même poussée. »
- « À toi de jouer. »

Mot nouveau : **inertie** : Tendance d'un objet à garder sa vitesse tant qu'on ne le pousse pas.

**Question** (predire) : Pour une même poussée, la caisse pleine a une accélération…
  - 1. plus grande
  - 2. plus petite
  - 3. la même
- Réponse attendue : choix 2 : plus petite
- Indice 1 : Pense à la masse : une caisse plus lourde résiste-t-elle plus ou moins au changement de vitesse ?
- Solution :
  - « On pourrait penser que la force étant la même, l'effet est le même, parce qu'on oublie la masse. »
    - texte : Erreur tentante : même force, donc même effet.
    - circle sur t_erreur
  - « En fait, la caisse pleine part moins vite : pour une même force, plus de masse donne une accélération plus petite. »
    - texte : Caisse pleine : accélération plus petite.
    - box sur t_reponse

## Étape 3 : La relation F = m·a

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** plus petite
- « Maintenant on met des nombres sur cette idée. La relation de Newton relie trois grandeurs : la force F, la masse m et l'accélération a. »
  - titre d'étape : 2. La relation F = m·a
  - formule : $$F = m \cdot a$$
  - texte : F en newtons (N), m en kilogrammes (kg), a en mètres par seconde carrée (m/s²).
- « Plus la force est grande, plus l'accélération est grande. Plus la masse est grande, plus l'accélération est petite, comme on vient de le voir. »
  - texte : Force plus grande : accélération plus grande. Masse plus grande : accélération plus petite.
  - mark sur t_sens « Masse plus grande : accélération plus petite »
- « Prenons la caisse pleine, de deux kilogrammes, poussée par une force de dix newtons. On cherche son accélération. »
  - texte : **Données** : m = 2 kg, F = 10 N. **Cherché** : a.
  - circle sur t_donnees « a »
- « Les deux données sont au tableau, et la relation aussi. Il ne reste qu'à faire le calcul. À toi de jouer. »

Mot nouveau : **accélération** : Variation de la vitesse d'un objet à chaque seconde.

**Question** (calcul) : Avec F = 10 N et m = 2 kg, quelle est l'accélération de la caisse pleine ?
- Réponse attendue : 5 m/s^2 (± 0), calcul : `F / m`
- Indice 1 : Dans la relation F = m·a, a est seul d'un côté : regarde ce qu'il faut faire de F et de m.
- Solution :
  - « On pourrait penser à multiplier la force par la masse, parce que la relation a un produit. Mais ici, c'est la masse qui est multipliée à a. »
    - texte : Erreur tentante : 10 × 2 = 20 m/s².
    - circle sur t_piege
  - « Il faut diviser la force par la masse : dix divisé par deux donne cinq, soit une accélération de cinq mètres par seconde carrée. »
    - formule : $$a = \frac{F}{m} = \frac{10}{2} = 5 \text{ m/s}^2$$
    - box sur f_calc

## Étape 4 : Un exemple chiffré

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 5 m/s^2
- « Une dernière situation pour fixer la relation. On garde la caisse pleine, de deux kilogrammes, mais on la pousse cette fois avec une force deux fois plus grande. »
  - point t_donnees
  - texte : Même caisse : m = 2 kg. Force doublée : F = 20 N.
- « La masse n'a pas changé, seule la force a changé. La relation dit que a est égal à F divisé par m, quelles que soient les valeurs. »
  - formule : $$a = \frac{F}{m}$$
- « Compare avec le résultat précédent, cinq mètres par seconde carrée, et regarde ce qui a changé dans le calcul. »
  - mark sur t_double « Force doublée »
- « À toi de jouer. »

**Question** (qcm) : Avec F = 20 N et m = 2 kg, quelle est l'accélération de la caisse pleine ?
  - 1. 2,5 m/s²
  - 2. 5 m/s²
  - 3. 10 m/s²
- Réponse attendue : choix 3 : 10 m/s²
- Indice 1 : La masse reste 2 kg. Qu'est-ce qui a doublé par rapport au calcul précédent ?
- Solution :
  - « On pourrait penser à 5 m/s² comme avant, parce qu'on oublie que la force a changé. »
    - texte : Erreur tentante : 5 m/s², comme avant.
    - circle sur t_piege4
  - « La force est passée à vingt newtons, donc a = 20 / 2 = 10 m/s². L'accélération double avec la force, la masse restant fixe. »
    - formule : $$a = \frac{20}{2} = 10 \text{ m/s}^2$$
    - box sur f_s4

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** 10 m/s²
- « Voici ce qu'il faut retenir de cette notion. Trois grandeurs, une seule relation, qui relie la force, la masse et l'accélération. »
  - titre d'étape : 5. À retenir
  - formule : $$F = m \cdot a$$
- « La force et l'accélération vont dans le même sens : plus l'une grandit, plus l'autre grandit. La masse, elle, freine le mouvement. »
  - texte : Force plus grande : accélération plus grande. Masse plus grande : accélération plus petite.
  - figure fig_retenir (560×200) : vide, remplie ensuite
  - dessin arrow ar_f dans fig_retenir
  - dessin arrow ar_m dans fig_retenir
  - texte dans fig_retenir : F grande : a grande
  - texte dans fig_retenir : m grande : a petite
  - texte dans fig_retenir : a = F / m
- « Les unités comptent : la force en newtons, la masse en kilogrammes, et l'accélération en mètres par seconde carrée. »
  - texte : F en N, m en kg, a en m/s².
  - underline sur t_u_ret « m/s² »
- « Pour calculer une accélération, on isole a : a égale F divisé par m. Attention à ne pas multiplier la force par la masse. »
  - formule : $$a = \frac{F}{m}$$
  - box sur f_a_ret

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[0].do[5].el{lbl_v}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[0]{s1}.beats[0].do[6].el{lbl_p}.at: a text in a figure needs `at`: near an element of the figure
- s1 · s1:reprise_1 · invalide : length: step `s1` has 1 beat(s), solution included: a step of the plan has at least 2, 3 to 6 expected (one idea said in 3 to 6 sentences of 15 to 25 words, each beat showing something)
- s5 · suite · invalide : schema: steps[4]{s5}.beats[1].do[3].el{lbl_f}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[4]{s5}.beats[1].do[5].el{lbl_m}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[4]{s5}.beats[1].do[6].el{lbl_a}.at: a text in a figure needs `at`: near an element of the figure

- Appels : 8, réparations : 3, escalades : 0
- Durée prévue : 3.0 min (plan), ≈ 4.0 min à la voix
- Coût : 0.0150 $
- Rythme et étiquettes : steps with fewer than 3 or more than 6 beats: ['s1']
