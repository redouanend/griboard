# svt-sup : Le potentiel d'action : naissance et propagation le long de l'axone

- **Énoncé** : Le potentiel d'action : comment il naît et comment il se propage le long d'un axone (L2 bio)
- **Domaine / niveau demandé** : SVT, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Le potentiel de membrane au repos et l'origine des gradients ioniques ; Le seuil et le tout-ou-rien ; Les phases du potentiel d'action : dépolarisation, repolarisation ; La propagation le long de l'axone et le rôle de la myéline ; La période réfractaire et la fréquence de décharge

## Plan

1. Le neurone au repos (explain, 35 s)
2. Le seuil : tout ou rien (explain, 40 s)
3. À toi : Le seuil : tout ou rien (question, 45 s)
4. Les phases du potentiel d'action (question, 50 s)
5. La propagation le long de l'axone (question, 45 s)
6. Les deux limites de la propagation (question, 35 s)
7. À retenir (explain, 25 s)

## Étape 1 : Le neurone au repos

- « Un neurone au repos a une différence de potentiel entre son intérieur et son extérieur. Le dedans est négatif, environ moins soixante-dix millivolts. »
  - titre d'étape : 1. Le neurone au repos
  - texte : Au repos, l'intérieur de la cellule est à environ **−70 mV** par rapport à l'extérieur.
  - figure fil (560×300) : vide, remplie ensuite
  - dessin rect membrane dans fil
  - texte dans fil : intérieur
- « Cette différence vient d'ions inégalement répartis de part et d'autre de la membrane : beaucoup de potassium à l'intérieur, beaucoup de sodium à l'extérieur. »
  - dessin group k_in dans fil
  - texte dans fil : K⁺ dedans
  - texte dans fil : Na⁺ dehors
- « Le potentiel de membrane au repos, environ moins soixante-dix millivolts, résulte de ces gradients et de la perméabilité de la membrane au potassium. »
  - formule : $$V_m^{\text{rep}} \approx −70\ \text{mV}$$
  - box sur f_rep

## Étape 2 : Le seuil : tout ou rien

- « Si on dépolarise le neurone, sa tension monte vers zéro. Tant qu'elle reste sous un certain niveau, rien ne se passe. »
  - titre d'étape : 2. Le seuil : tout ou rien
  - dessin line seuil_l dans fil
  - texte dans fil : seuil : −55 mV
- « Une stimulation faible fait monter la tension, mais elle reste en dessous du seuil. Il n'y a donc aucun signal. »
  - dessin point p_faible dans fil
  - texte : Stimulus faible : −65 mV, sous le seuil, pas de réponse.
- « Une stimulation plus forte franchit le seuil. La réponse part alors, et elle est toujours la même, quelle que soit la force du stimulus. »
- « Autrement dit, c'est tout ou rien : le seuil franchi, la réponse est complète, sinon elle n'existe pas. »
  - texte : **Tout ou rien** : seuil franchi, l'amplitude est toujours la même.
  - mark sur t_tor « toujours la même »
- « L'erreur classique serait de croire qu'un stimulus plus fort donne un signal plus grand. Ce n'est pas le cas. »
  - texte : Erreur classique : plus le stimulus est fort, plus le signal est grand.
  - strike : t_err

Mot nouveau : **seuil** : Tension minimale à partir de laquelle le neurone déclenche un potentiel d'action.

## Étape 3 : À toi : Le seuil : tout ou rien

- « Le seuil est à −55 mV : pour déclencher la réponse, la tension doit atteindre ce niveau ou le dépasser. »
  - dessin point p_test dans fil
  - texte dans fil : −60 mV

**Question** (predire) : Une stimulation qui porte la tension à −60 mV déclenche-t-elle un potentiel d'action ?
  - 1. oui, elle dépasse le seuil
  - 2. non, elle reste sous le seuil
  - 3. oui, mais avec un signal plus petit
- Réponse attendue : choix 2 : non, elle reste sous le seuil
- Indice 1 : Compare −60 mV et −55 mV : lequel est le plus proche de zéro ?
- Solution :
  - « On pourrait penser que −60 mV dépasse le seuil, mais c'est faux : −60 est plus négatif que −55, il reste en dessous. »
  - « Donc aucun potentiel d'action : la tension n'a pas atteint le seuil, la réponse ne part pas. »

## Étape 4 : Les phases du potentiel d'action

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** non, elle reste sous le seuil
- « Une fois le seuil franchi, la tension ne reste pas là : elle monte très vite vers des valeurs positives, puis redescend. »
  - titre d'étape : 3. Les phases du potentiel d'action
  - dessin line courbe_pa dans fil
- « Puis la membrane se repolarise : la tension redescend vers le repos, parfois même en dessous, avant de revenir à −70 mV. »
- « La montée vient de l'entrée rapide de sodium, la descente de la sortie de potassium. Ces deux flux se succèdent, sans se mélanger. »
- « Quel ion est responsable de la repolarisation ? »

**Question** (qcm) : Quel ion est responsable de la repolarisation ?
  - 1. le sodium, qui entre
  - 2. le potassium, qui sort
  - 3. le calcium, qui entre
- Réponse attendue : choix 2 : le potassium, qui sort
- Indice 1 : Pense au flux qui fait redescendre la tension, pas à celui qui la fait monter.
- Solution :
  - « On pourrait penser au sodium, puisque c'est lui qui fait monter la tension, mais c'est faux : il ne fait que dépolariser. »
  - « C'est donc le potassium, qui sort de la cellule et rétablit la tension négative. »

## Étape 5 : La propagation le long de l'axone

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** le potassium, qui sort
- « Le potentiel d'action naît en un point, mais il doit voyager jusqu'au bout du neurone, le long de l'axone. »
  - titre d'étape : 4. La propagation le long de l'axone
  - dessin line zone_active dans fil
- « La zone qui vient de se dépolariser fait circuler du courant vers le segment voisin, qui est encore au repos. »
- « Ce segment voisin atteint alors le seuil, et il déclenche à son tour un potentiel d'action. Le proche suit ainsi le proche. »
- « Pendant ce temps, la zone derrière est encore réfractaire, elle ne peut pas se réactiver. Le sens du signal est donc fixé. »
  - texte : On pourrait penser que le signal part dans les deux sens.
  - strike : t_sens

Mot nouveau : **axone** : Long prolongement du neurone qui transmet le signal vers d'autres cellules.

**Question** (predire) : Dans quel sens le potentiel d'action se propage-t-il le long de l'axone ?
  - 1. vers l'avant seulement
  - 2. dans les deux sens
  - 3. il reste sur place
- Réponse attendue : choix 1 : vers l'avant seulement
- Indice 1 : Regarde ce qui se passe derrière la zone qui vient de se dépolariser.
- Solution :
  - « On pourrait penser qu'il part dans les deux sens, mais la zone derrière est réfractaire : elle ne se réactive pas. »
  - « Le signal ne va donc que vers l'avant, là où le segment est encore au repos. »

## Étape 6 : Les deux limites de la propagation

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** vers l'avant seulement
- « Le signal ne voyage pas à vitesse infinie, et il ne peut pas non plus se propager indéfiniment sans s'éteindre. »
  - titre d'étape : 5. Les deux limites de la propagation
  - dessin line trajet_libre dans fil
- « Une fibre sans myéline, c'est-à-dire sans gaine isolante, conduit le courant moins vite et sur moins de distance. »
- « La myéline isole l'axone : le courant saute d'un nœud de Ranvier à l'autre, ce qui accélère la propagation. »

**Question** (qcm) : Quelle structure accélère la propagation le long de l'axone ?
  - 1. le seuil du neurone
  - 2. la myéline
  - 3. le potassium extérieur
- Réponse attendue : choix 2 : la myéline
- Indice 1 : Repense à la gaine isolante qui entoure certains axones.
- Solution :
  - « On pourrait penser au seuil, puisqu'il déclenche le signal, mais il ne fait que lancer la réponse, il ne la rend pas plus rapide. »
  - « C'est donc la myéline, qui isole l'axone et fait sauter le courant de nœud en nœud. »

## Étape 7 : À retenir

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** la myéline
- « Pour retenir le potentiel d'action, suis ces étapes dans l'ordre. D'abord, repère le repos, puis vérifie le seuil. »
  - titre d'étape : 6. À retenir
  - texte : 1. Repos : la membrane est à environ −70 mV.
- « Ensuite, si la tension atteint le seuil, le potentiel d'action part en entier. Sinon, il ne part pas du tout. »
  - texte : 2. Seuil atteint : réponse complète (tout ou rien).
- « Puis suis les flux d'ions : le sodium entre pour monter la tension, le potassium sort pour la redescendre. »
  - texte : 3. Montée par le sodium, descente par le potassium.
- « Enfin, le signal avance vers l'avant, et la myéline accélère ce trajet en faisant sauter le courant de nœud en nœud. »
  - texte : 4. Propagation vers l'avant, accélérée par la myéline.
  - mark sur ret_4 « accélérée par la myéline »

## Contrôles et coût

Refus et réparations :

- s2_a · suite · invalide : schema: steps[2]{s2_a}.question.solution[0].do[0].el{t_piege}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[2]{s2_a}.question.solution[1].do[0].el{t_bonne}.at: a text in a figure needs `at`: near an element of the figure
- s4 · suite · invalide : question: question_rule: step `s4` (qcm): the previous question was `qcm` too: never two `qcm` in a row, take `predire`, `calcul`, `completer`, `methode`

Retiré par le code :

- s2 : 'a_mont' left out
- s2 : 'p_fort' left out
- s2_a : 't_piege' left out
- s2_a : 't_bonne' left out
- s3 : 't_pa' left out
- s3 : 't_repol' left out
- s4 : 'axone_l' left out
- s4 : 'courant' left out
- s4 : 't_avance' left out

- Appels : 9, réparations : 2, escalades : 0
- Durée prévue : 4.6 min (plan), ≈ 5.1 min à la voix
- Coût : 0.0148 $
- Rythme et étiquettes : lesson ≈ 4.7 min of voice (target 3 to 4 min for moyen) ; plan of 4.6 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
