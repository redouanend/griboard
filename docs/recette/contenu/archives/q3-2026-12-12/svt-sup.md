# svt-sup : Le potentiel d'action : comment il naît et se propage

- **Énoncé** : Le potentiel d'action : comment il naît et comment il se propage le long d'un axone (L2 bio)
- **Domaine / niveau demandé** : SVT, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Décrire les phases d'un potentiel d'action (dépolarisation, repolarisation ; Expliquer le rôle des canaux Na+ et K+ voltage-dépendants ; Comprendre la notion de seuil et la loi du tout ou rien ; Expliquer la propagation le long de l'axone et le rôle de la gaine de myéline

## Plan

1. Une cellule qui envoie un signal (explain, 35 s)
2. Les phases du potentiel d'action (explain, 50 s)
3. Le seuil et le tout ou rien (question, 40 s)
4. La propagation le long de l'axone (question, 45 s)
5. La myéline accélère la propagation (question, 40 s)
6. À retenir (explain, 25 s)

## Étape 1 : Une cellule qui envoie un signal

- « Un neurone doit transmettre une information sur de longues distances, par un signal électrique. Ce signal s'appelle le potentiel d'action. »
  - titre d'étape : 1. Une cellule qui envoie un signal
  - texte : Le **potentiel d'action** : une brève inversion du potentiel de membrane.
  - figure fneu (560×368) : vide, remplie ensuite
  - dessin group neu dans fneu
- « Au repos, l'intérieur de la cellule est chargé négativement, environ moins soixante-dix millivolts par rapport à l'extérieur. »
  - dessin axes axv dans fneu ; étiquettes : t (ms) · V (mV)
  - dessin line rep dans fneu
  - texte dans fneu : repos : −70 mV

Mot nouveau : **Dépolarisation** : Diminution de la différence de potentiel de part et d'autre de la membrane.

## Étape 2 : Les phases du potentiel d'action

- « Le potentiel part de moins soixante-dix millivolts, puis il bouge selon trois mouvements qui se suivent. »
  - titre d'étape : 2. Les phases du potentiel d'action
  - texte : Trois phases, dans cet ordre :
- « D'abord la dépolarisation : le potentiel monte très vite, jusqu'à zéro, puis jusqu'à quarante millivolts. Le signe s'inverse à l'intérieur. »
  - animate t → 2.0
  - texte : 1. **Dépolarisation** : montée rapide, jusqu'à +40 mV.
- « Puis la repolarisation : le potentiel redescend et retrouve sa valeur de repos. Cette descente se fait en deux millisecondes environ. »
  - animate t → 4.0
  - texte dans fneu : 2. Repolarisation
  - texte : 2. **Repolarisation** : retour vers −70 mV.
- « Le seuil est franchi à une milliseconde, et le pic est atteint à deux. Tout le signal tient donc en quelques millisecondes. »
  - underline sur ph1b « Dépolarisation »
  - mark sur ph2b « Repolarisation »

Mot nouveau : **Repolarisation** : Retour du potentiel vers sa valeur de repos, après le pic.

## Étape 3 : Le seuil et le tout ou rien

- « Le seuil de déclenchement est à moins cinquante-cinq millivolts. Pour que le signal parte, le potentiel doit atteindre cette valeur. »
  - titre d'étape : 3. Le seuil et le tout ou rien
- « Un stimulus fait monter le potentiel depuis le repos. Je l'arrête à moins soixante millivolts, sur la courbe. »
  - set t → 0.67
  - dessin curve vcurve dans fneu ; courbes : y = if(x<1, -70+15*x, if(x<2, -55+95*(x-1), 40-55*(x-2))) sur [0.0, 't']
  - dessin point vdot dans fneu
- « Je garde ce point en place, et je rappelle la règle du seuil : elle décide de tout. »
  - texte : Règle : un potentiel d'action ne part qu'au-delà du seuil.
  - mark sur t_regle « au-delà du seuil »

Mot nouveau : **Seuil de déclenchement** : Valeur du potentiel qu'il faut atteindre pour déclencher un potentiel d'action.

**Question** (qcm) : Le potentiel atteint −60 mV, sous le seuil : que se passe-t-il ?
  - 1. un petit potentiel d'action
  - 2. un potentiel complet
  - 3. aucun potentiel d'action
- Réponse attendue : choix 3 : aucun potentiel d'action
- Indice 1 : Compare le point atteint à la valeur du seuil tracée en rouge.
- Solution :
  - « On pourrait penser à un petit potentiel d'action, plus faible qu'un vrai. Ce n'est pas le cas : la règle est tout ou rien. »
    - texte : Erreur : « un petit potentiel »
    - strike : t_err
  - « Sous le seuil, le signal ne se déclenche pas du tout : la membrane revient simplement au repos, sans potentiel d'action. »
    - texte : Sous le seuil : aucun potentiel d'action.
    - box sur t_bonne

## Étape 4 : La propagation le long de l'axone

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** aucun potentiel d'action
- « Le signal ne reste pas au même endroit : il voyage le long de l'axone, jusqu'à la terminaison. »
  - titre d'étape : 4. La propagation le long de l'axone
  - texte : La dépolarisation se transmet de proche en proche, de membrane en membrane.
- « Chaque zone dépolarisée fait monter le potentiel de la zone voisine, qui atteint à son tour le seuil et déclenche son propre potentiel d'action. »
  - texte : Zone 1 → zone 2 → zone 3 : le seuil est franchi de proche en proche.
  - mark sur t_chaine « franchi de proche en proche »
- « Une zone qui vient de se dépolariser reste réfractaire un instant : elle ne peut pas se redéclencher tout de suite. »
  - texte : Zone réfractaire : elle ne se redéclenche pas aussitôt.
  - underline sur t_refr « réfractaire »

Mot nouveau : **Réfractaire** : Zone qui ne peut pas se redéclencher juste après être passée au pic.

**Question** (predire) : Dans quel sens le signal avance-t-il sur l'axone ?
  - 1. vers le corps cellulaire
  - 2. vers la terminaison
  - 3. dans les deux sens
- Réponse attendue : choix 2 : vers la terminaison
- Indice 1 : Pense à la zone qui vient de se dépolariser : peut-elle se redéclencher ?
- Solution :
  - « On pourrait penser que le signal repart dans les deux sens. Ce n'est pas le cas : la zone derrière est réfractaire, donc le signal ne peut pas revenir. »
    - texte : Erreur : « dans les deux sens »
    - strike : t_err2
  - « Le signal avance donc vers la terminaison, là où la zone suivante n'a pas encore été dépolarisée. »
    - texte : Sens de propagation : vers la terminaison.
    - box sur t_bonne2

## Étape 5 : La myéline accélère la propagation

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** vers la terminaison
- « Le neurone de grande taille est souvent entouré d'une gaine de myéline, une enveloppe isolante qui n'est pas continue. »
  - titre d'étape : 5. La myéline accélère la propagation
  - texte : Gaine de myéline : isolant, interrompu par des nœuds.
- « Les parties couvertes de myéline ne laissent pas sortir le courant. Seules les zones nues, les nœuds de Ranvier, sont excitables. »
  - texte : Nœuds de Ranvier : les seules zones où le potentiel se régénère.
  - underline sur t_noeud « Nœuds de Ranvier »
- « Le potentiel ne se régénère donc qu'aux nœuds. Entre deux nœuds, le signal voyage seulement par le courant électrique. »
  - texte : Entre deux nœuds : pas de régénération, juste le courant.

Mot nouveau : **Gaine de myéline** : Enveloppe isolante qui entoure l'axone, interrompue par des nœuds.

**Question** (completer) : Dans la gaine, le signal avance de nœud en nœud : il … d'un nœud au suivant.
- Réponse attendue : critères : saute
- Indice 1 : Pense à ce qui se passe entre deux nœuds, là où la myéline isole.
- Solution :
  - « On pourrait penser que le signal avance pas à pas, comme sur une membrane nue. Ce n'est pas le cas : sous la myéline, il n'y a pas de canaux, donc rien ne se redéclenche. »
    - texte : Erreur : « avance pas à pas »
    - strike : t_err5
  - « Le signal franchit la zone isolée d'un bond, jusqu'au nœud suivant : c'est ce qui accélère la propagation. »
    - texte : Le signal saute d'un nœud au suivant.
    - box sur t_bonne5

## Étape 6 : À retenir

- « Pour finir, la méthode à retenir. Quatre questions à te poser dans l'ordre, pour raisonner sur un potentiel d'action. »
  - titre d'étape : 6. À retenir
  - texte : Méthode, en quatre étapes :
- « D'abord, le seuil est-il atteint ? Si non, rien ne part : c'est le tout ou rien, car la règle ne laisse aucun entre-deux. »
  - texte : 1. Le seuil est-il atteint ? Sinon, aucun potentiel d'action.
- « Si oui, je suis les phases dans l'ordre : dépolarisation, puis repolarisation, car le retour au repos vient après le pic. »
  - texte : 2. Dépolarisation, puis repolarisation, dans cet ordre.
- « Ensuite, je regarde le sens : la zone qui vient de se dépolariser est réfractaire, donc le signal ne revient pas en arrière. »
  - texte : 3. Le signal ne repart pas en arrière : zone réfractaire.
- « Enfin, la myéline : le signal saute de nœud en nœud, donc il va plus vite. C'est la clé de la propagation rapide. »
  - texte : 4. Avec la myéline, le signal saute de nœud en nœud.
  - mark sur t_ret4 « saute de nœud en nœud »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : question: question_rule: step `s3` (qcm): `ask` is one short sentence (200 characters at most)

Retiré par le code :

- s2 : 'c_v' left out
- s2 : 't_dot' left out
- s2 : 'ph1' left out
- s2 : sentence cut: 'Regardons maintenant la courbe dans le temps.'
- s3 : 'seuil' left out
- s3 : 'l_seuil' left out

- Appels : 7, réparations : 1, escalades : 0
- Durée prévue : 3.9 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0132 $
- Usage du tableau (signalé) : geste: 8 of 10 gestures aim at what the same beat just wrote
