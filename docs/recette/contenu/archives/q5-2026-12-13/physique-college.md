# physique-college : Masse et poids : c'est pareil ?

- **Énoncé** : masse et poids c'est pareil ? (3e)
- **Domaine / niveau demandé** : Physique, collège (notion)
- **Niveau trouvé par le modèle** : lycee · longueur court
- **Statut** : valide

**Objectifs** : Distinguer la masse et le poids ; Connaître l'unité de chacune ; Savoir calculer le poids d'un objet

## Plan

1. Une même balance, deux réponses ? (explain, 35 s)
2. La masse : la matière (explain, 45 s)
3. À toi : La masse : la matière (question, 45 s)
4. Le poids : la force de la Terre (question, 45 s)
5. Calculer un poids (question, 40 s)
6. À retenir (explain, 30 s)

## Étape 1 : Une même balance, deux réponses ?

- « Tu as sans doute déjà entendu : « je pèse 50 kilos ». Pourtant, ce mot désigne deux choses différentes en physique. »
  - titre d'étape : 1. Une même balance, deux réponses ?
  - texte : En physique, **masse** et **poids** ne sont pas la même chose.
  - figure fig_balance (560×300) : vide, remplie ensuite
  - dessin group sol dans fig_balance
- « Prenons une balance : une pomme posée dessus donne une masse en kilogrammes, et la même pomme sur la Lune donnerait une valeur de poids différente. »
  - dessin group pomme dans fig_balance
  - texte dans fig_balance : la pomme

Mot nouveau : **masse** : Quantité de matière d'un objet, qui ne change pas d'un endroit à l'autre.

## Étape 2 : La masse : la matière

- « La masse, c'est la quantité de matière de l'objet, tout ce qui le constitue. Elle se mesure en kilogrammes. »
  - titre d'étape : 2. La masse : la matière
  - texte : Masse : quantité de matière d'un objet, mesurée en kilogrammes (kg).
  - mark sur t_masse « en kilogrammes (kg) »
- « Je l'écris directement sur la pomme : sa masse vaut zéro virgule deux kilogramme, et ce nombre reste le même où qu'elle soit. »
  - texte dans fig_balance : m = 0,2 kg
- « Si je pose cette pomme sur la Lune, sa matière ne change pas : la masse reste zéro virgule deux kilogramme. »
  - mark sur lbl_masse
  - point pomme
- « Autrement dit, la masse ne dépend pas du lieu où l'on se trouve, seulement de la matière de l'objet. »
  - texte : Autrement dit : la masse ne dépend pas du lieu.
  - underline sur t_auto « ne dépend pas du lieu »

## Étape 3 : À toi : La masse : la matière

- « Reprenons avec un sac de sucre qui affiche deux kilogrammes sur Terre. Je le note à côté de la pomme. »
  - texte : Sac de sucre sur Terre : masse de 2 kg (donnée).
  - texte dans fig_balance : sac de sucre
- « La balance sur la Lune ne mesure pas la même chose que sur Terre, mais la matière du sac, elle, n'a pas changé. »
  - underline sur t_sac « masse de 2 kg »
  - point lbl_sac
- « Je pose donc la question sur la Lune, en gardant la règle de tout à l'heure : la masse dépend-elle du lieu ? »
  - circle sur lbl_sac

**Question** (qcm) : Sur la Lune, quelle est la masse de ce sac de sucre ?
  - 1. environ 0,33 kg
  - 2. 2 kg
  - 3. 2 N
- Réponse attendue : choix 2 : 2 kg
- Indice 1 : Pense à ce que la masse mesure : la matière de l'objet.
- Solution :
  - « On pourrait penser que le sac devient plus léger, mais la matière du sucre ne change pas en changeant de planète. »
    - texte : On pourrait penser à 0,33 kg : faux, la matière ne change pas.
    - strike : t_err
  - « La masse reste donc deux kilogrammes sur la Lune. Seul le poids change. »
    - texte : Sur la Lune, masse = 2 kg.
    - box sur t_ok

## Étape 4 : Le poids : la force de la Terre

- « Du premier coup ! J'écris la réponse. »
  - texte : Sur la Lune, masse = 2 kg.
- « Le poids est une force : c'est l'attraction de la Terre sur l'objet. On la dessine par une flèche qui tire vers le bas. »
  - dessin arrow f_poids dans fig_balance
  - texte dans fig_balance : P
- « Cette force se note P et se mesure en newtons, symbole N, et non en kilogrammes. »
  - texte : Poids P : une force, mesurée en newtons (N).
  - mark sur t_unite « en newtons (N) »
- « Le poids se calcule avec la masse m et l'intensité de la pesanteur g. Sur Terre, g vaut 9,8 newtons par kilogramme. »
  - formule : $$P = m \times g$$
  - underline sur f_poids_formule

Mot nouveau : **newton** : Unité de force du Système international, notée N.

**Question** (calcul) : Quel est le poids du sac de 2 kg sur Terre ?
- Réponse attendue : 19.6 N (± 0.1), calcul : `2 * g`
- Indice 1 : Utilise P = m × g, avec m = 2 kg et g = 9,8 N/kg.
- Solution :
  - « On pourrait penser à 2 N, mais ce nombre est la masse en kilogrammes, pas une force : c'est faux. »
    - texte : On pourrait penser à 2 N : faux, c'est une masse.
    - strike : t_err_2
  - « On multiplie la masse par g : P vaut 2 fois 9,8, soit 19,6 newtons. »
    - formule : $$P = 2 \times 9{,}8 = 19{,}6\ \text{N}$$
    - box sur f_calc

## Étape 5 : Calculer un poids

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P = 2 \times 9{,}8 = 19{,}6\ \text{N}$$
- « Gardons la même règle avec un nouveau sac, de cinq kilogrammes cette fois, toujours sur Terre. »
  - texte : Sac de 5 kg sur Terre : masse m = 5 kg (donnée).
  - texte dans fig_balance : m = 5 kg
- « Le poids se calcule toujours avec la masse et g, qui vaut 9,8 newtons par kilogramme sur Terre. »
  - mark sur t_m5 « m = 5 kg »
  - circle sur f_poids_formule
- « Le résultat sera une force, donc il s'écrira en newtons. »
  - underline sur t_unite

**Question** (calcul) : Quel est le poids de ce sac de 5 kg sur Terre ?
- Réponse attendue : 49 N (± 0.5), calcul : `5 * g`
- Indice 1 : Repars de la relation P = m × g : quelle masse et quelle valeur de g faut-il y mettre ?
- Solution :
  - « On pourrait penser à 5 N, en gardant la masse comme résultat, mais ce nombre n'est pas une force : c'est faux. »
    - texte : On pourrait penser à 5 N : faux, c'est la masse.
    - strike : t_err_5
  - « On multiplie la masse par g : P vaut 5 fois 9,8, soit 49 newtons. »
    - formule : $$P = 5 \times 9{,}8 = 49\ \text{N}$$
    - box sur f_calc5

## Étape 6 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$P = 5 \times 9{,}8 = 49\ \text{N}$$
- « Pour finir, retiens la méthode. Elle marche pour n'importe quel objet, sur n'importe quelle planète. »
  - titre d'étape : 5. À retenir
  - liste : Repérer la masse m, en kilogrammes (kg). ; Retenir que la masse ne change pas avec le lieu. ; Pour un poids, écrire P = m × g. ; Prendre g = 9,8 N/kg sur Terre. ; Donner le poids en newtons (N), jamais en kilogrammes.
- « La formule à garder en tête, c'est P égale m fois g. Elle relie les deux notions que tu viens de voir. »
  - mark sur l_ret « P = m × g »
- « Quand une question demande un poids, cherche d'abord la masse, puis applique la formule. »

## Contrôles et coût

Refus et réparations :

- s2_a · suite · invalide : schema: steps[2]{s2_a}.beats[0].do[1].el{lbl_sac}.at: a text in a figure needs `at`: near an element of the figure
- s4 · suite · invalide : one_op: answer_given: the value of the « À toi » question (49) is one operation away from numbers already written in the step (5 × 9,8): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation a

Retiré par le code :

- s4 : signalé (one_op) : answer_given: the value of the « À toi » question (49) is one operation away from numbers already written in the step (5 × 9,8): the student must do the step th

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 4.0 min (plan), ≈ 3.8 min à la voix
- Coût : 0.0138 $
- Rythme et étiquettes : lesson ≈ 3.4 min of voice (target 1.5 to 3 min for court) ; plan of 4.0 min (target 1.5 to 3 min)
