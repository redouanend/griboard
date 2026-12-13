# maths-college : Résoudre 3(x − 2) = 5x + 4

- **Énoncé** : Résoudre 3(x − 2) = 5x + 4. Je suis en 4e et je comprends pas comment on fait passer les x de l'autre côté
- **Domaine / niveau demandé** : Maths, collège (exercice)
- **Niveau trouvé par le modèle** : – · longueur court
- **Statut** : valide

**Objectifs** : Développer une expression avec parenthèses ; Regrouper les termes en x d'un même côté ; Isoler x en utilisant l'opposé ; Vérifier une solution en remplaçant x

## Plan

1. Le problème et la balance (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Développer le membre de gauche (question, 35 s)
4. Faire passer les x d'un côté (question, 40 s)
5. Isoler x (question, 40 s)
6. Vérifier et retenir (explain, 30 s)

## Étape 1 : Le problème et la balance

- « Voici une équation : on cherche le nombre x qui rend les deux côtés égaux. Imagine une balance : ce qu'on fait d'un côté, on le fait de l'autre. »
  - titre d'étape : 1. Le problème et la balance
  - texte : **Donnée** : $3(x-2) = 5x + 4$. **Cherché** : la valeur de $x$.
  - figure balance (560×300) : vide, remplie ensuite
  - dessin line beam dans balance
  - dessin line pivot_l dans balance
  - texte dans balance : $3(x-2)$
- « À gauche, trois fois la parenthèse x moins deux. À droite, cinq x plus quatre. Pour avancer, je veux les x réunis d'un même côté. »
  - texte dans balance : $5x+4$ à droite
  - dessin arrow ar1 dans balance

Mot nouveau : **équation** : Égalité qui contient une lettre inconnue, qu'on cherche à trouver.

## Étape 2 : À ton avis, on fait quoi ?

- « Le 3 multiplie tout ce qui est dans la parenthèse. »
  - titre d'étape : 2. À ton avis, on fait quoi ?
  - texte : Avant de regrouper les x, il faut traiter **3(x − 2)**.
  - mark sur t_methode « 3(x − 2) »
- « Le membre de droite, lui, contient déjà des x et un nombre seul. Ces deux membres n'ont donc pas la même forme au départ. »
  - circle sur lbl_right
- « Une parenthèse précédée d'un nombre se traite en multipliant chaque terme à l'intérieur par ce nombre. »
  - underline sur t_methode « traiter »

**Question** (methode) : Pour commencer, que fais-tu de la parenthèse à gauche ?
  - 1. Je la développe : 3 fois x, puis 3 fois −2
  - 2. Je divise les deux côtés par 3
  - 3. J'enlève 5x des deux côtés
- Réponse attendue : choix 1 : Je la développe : 3 fois x, puis 3 fois −2
- Indice 1 : Pense à ce que le 3 fait à chacun des deux termes à l'intérieur.
- Solution :
  - « On pourrait penser à diviser par 3 les deux côtés, mais ça ne marche pas : le 4 et le 5x resteraient en désordre. »
    - texte : Diviser par 3 directement ?
    - strike : t_err
  - « La bonne démarche : le 3 se multiplie à l'intérieur, donc on développe la parenthèse d'abord, puis on regroupe les x. »
    - texte : Méthode : développer 3(x − 2) d'abord.
    - box sur t_bonne

**Élève simulé (erreur)** : réponse « Je divise les deux côtés par 3 » (fausse, erreur prévue : « Je divise les deux côtés par 3 » (Diviser ne sert que si le x est seul ou facteur de tout le membre, ici le 4 et le 5x compliquent.)) → indice 1 vu : « Tu as choisi « Je divise les deux côtés par 3 » : diviser ne sert que si le x est seul ou facteur de tout le membre, ici le 4 et le 5x compliquent. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça. »
  - « Tout à l'heure, tu as répondu qu'on divise les deux côtés par 3. C'est une idée qui vient de la division d'une équation, mais ici elle n'enlève que le 3 devant la parenthèse. »
  - « Essayons avec un autre nombre : si x vaut 1, 3 fois (1 − 2) vaut moins 3, alors qu'un tiers de ce côté ne ferait pas la même chose. »

## Étape 3 : Développer le membre de gauche

- « C'est bien ça. »
- « Tout à l'heure, tu as répondu qu'on divise les deux côtés par 3. C'est une idée qui vient de la division d'une équation, mais ici elle n'enlève que le 3 devant la parenthèse. »
  - texte : Diviser par 3 : seul le 3 disparaît, pas le −2.
  - strike : rp_cause
- « Essayons avec un autre nombre : si x vaut 1, 3 fois (1 − 2) vaut moins 3, alors qu'un tiers de ce côté ne ferait pas la même chose. »
  - formule : $$3(1-2) = 3 \times (−1) = −3$$
- « Le 3 se multiplie avec chacun des deux termes de la parenthèse : le x et le moins deux. »
  - titre d'étape : 3. Développer le membre de gauche
  - formule : $$a(b+c) = ab + ac$$
- « Je vais écrire ce que devient la parenthèse sur la balance, à côté du membre de gauche. »
- « On garde le signe de chaque terme : un moins reste un moins, et il faut le multiplier aussi. »
  - mark sur f_dev_rule

**Question** (calcul) : Que vaut 3(x − 2) une fois développé ?
- Réponse attendue : `3*x - 6`
- Indice 1 : Multiplie séparément le 3 par x, puis le 3 par −2.
- Solution :
  - « On pourrait penser à oublier de multiplier le second terme, et écrire 3x plus 2. Mais le moins deux, multiplié par trois, donne moins six. »
    - texte : 3x + 2 ?
    - strike : t_err2
  - « Donc la parenthèse devient trois x moins six, avec les deux termes bien multipliés. »
    - formule : $$3(x-2) = 3x - 6$$
    - box sur f_dev

## Étape 4 : Faire passer les x d'un côté

- « Le membre de gauche vaut maintenant trois x moins six. À droite, il reste cinq x plus quatre : des x apparaissent des deux côtés. »
  - titre d'étape : 4. Faire passer les x d'un côté
  - texte : Membre de gauche développé : $3x-6$.
- « La balance reste en équilibre si je fais la même chose des deux côtés. Je veux tous les x du même côté. »
  - circle sur lbl_right

**Question** (methode) : Pour regrouper les x à gauche, quelle opération fais-tu des deux côtés ?
  - 1. Ajouter 3x partout
  - 2. Retirer 3x partout
  - 3. Diviser par 3
- Réponse attendue : choix 2 : Retirer 3x partout
- Indice 1 : Tu veux un x positif à gauche : retire le plus petit paquet de x.
- Solution :
  - « On pourrait penser à ajouter 3x des deux côtés, mais ça double les x au lieu de les réunir. »
    - texte : Ajouter 3x partout ?
    - strike : t_err3
  - « Retirer 3x des deux côtés garde la balance équilibrée, et il ne reste plus que des x à droite, puis à gauche. »
    - texte : Retirer 3x des deux côtés.
    - box sur t_bonne3

**Élève simulé (erreur)** : réponse « Ajouter 3x partout » (fausse, erreur prévue : « Ajouter 3x partout » (On pense qu'ajouter rapproche les x, mais cela ajoute des x au lieu d'en enlever.)) → indice 1 vu : « Tu as choisi « Ajouter 3x partout » : on pense qu'ajouter rapproche les x, mais cela ajoute des x au lieu d'en enlever. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça. »
  - « Tout à l'heure, tu as répondu « Ajouter 3x partout ». L'idée de rapprocher les x est bonne, mais ajouter 3x en ajoute encore au lieu d'en enlever. »
  - « Prenons x égal à 1 : 3x vaut 3. Ajouter 3x donne 6, alors que retirer 3x donne 0 : le second rapproche bien les x d'un seul côté. »

## Étape 5 : Isoler x

- « C'est bien ça. »
- « Tout à l'heure, tu as répondu « Ajouter 3x partout ». L'idée de rapprocher les x est bonne, mais ajouter 3x en ajoute encore au lieu d'en enlever. »
  - texte : Ajouter 3x partout : 3x + 3x = 6x à gauche ?
  - strike : rp_ajout
- « Prenons x égal à 1 : 3x vaut 3. Ajouter 3x donne 6, alors que retirer 3x donne 0 : le second rapproche bien les x d'un seul côté. »
  - formule : $$3x - 3x = 0 \quad\text{alors que}\quad 3x + 3x = 6x$$
- « Après avoir retiré 3x des deux côtés, il reste un seul paquet de x à droite. La balance est toujours en équilibre. »
  - titre d'étape : 5. Isoler x
  - formule : $$−6 = 2x + 4$$
  - texte dans balance : $2x+4$ à droite
- « Le 4 gêne le 2x. Pour l'enlever de ce côté, on retire 4 des deux côtés, pour garder l'équilibre. »
  - circle sur f_eq2
  - underline sur f_eq2
- « Un nombre ajouté à 2x se retire des deux côtés, et une multiplication par 2 se défait par une division par 2. »
  - mark sur f_eq2

**Question** (calcul) : Quelle valeur de $x$ obtiens-tu après avoir retiré 4, puis divisé par 2 ?
- Réponse attendue : -5 (± 0), calcul : `(-6 - 4) / 2`
- Indice 1 : Retire 4 des deux côtés : à gauche, −6 moins 4 ; à droite, il reste 2x.
- Indice 2 : Ensuite, divise les deux côtés par 2.
- Solution :
  - « On pourrait penser à diviser d'abord par 2 : ça donne −3 = x + 2, et le 2 reste encore. Ce n'est pas une isolation complète. »
    - texte : Diviser par 2 d'abord ?
    - strike : t_err4
  - « En retirant 4 d'abord, on a −10 = 2x. Puis en divisant par 2, on obtient x égal à moins cinq. »
    - formule : $$x = \frac{-6-4}{2} = −5$$
    - box sur f_x
    - tick sur f_x

## Étape 6 : Vérifier et retenir

- « Du premier coup, c'est ça. »
- « Vérifions la solution : on remplace x par moins cinq dans l'équation de départ. Si les deux côtés sont égaux, la réponse est juste. »
  - titre d'étape : 6. Vérifier et retenir
  - texte : Vérification : on remplace $x$ par −5.
  - formule : $$3(−5-2) = 3 \times (−7) = −21$$
- « À droite, cinq fois moins cinq, plus quatre : moins vingt-cinq plus quatre fait aussi moins vingt et un. Les deux côtés sont égaux. »
  - formule : $$5(−5)+4 = −25+4 = −21$$
  - box sur v_right
- « Donc x égal à moins cinq est bien la solution de l'équation. »
  - formule : $$S = \{-5\}$$
  - box sur v_sol
- « Pour retenir la méthode, il suffit de suivre ces quatre gestes dans l'ordre. »
  - liste : Développer les parenthèses. ; Regrouper les x d'un même côté. ; Isoler x en retirant ou divisant des deux côtés. ; Vérifier en remplaçant x dans l'équation de départ.
  - underline sur l_retenir « Regrouper les x »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[0].do[5].el{lbl_left}.at: a text in a figure needs `at`: near an element of the figure
- s2 · suite · invalide : schema: steps[2]{s2}.question.answer.value: unexpected 'x' in '3x - 6'
- s4 · s4:remediation · invalide : reprise beats[0]: reprise_cite: the first beat quotes the student's answer ('Ajouter 3x partout') and says where it comes from

Retiré par le code :

- s2_m : 'lbl_mult' left out
- s2_m : sentence cut: 'Regarde le membre de gauche : il y a une parenthèse, et un 3 juste devant elle.'
- s2 : 'lbl_dev' left out
- s2 : 'ar_dev' left out
- s3 : 'lbl_dev' left out

- Appels : 11, réparations : 2, escalades : 0
- Durée prévue : 3.8 min (plan), ≈ 4.9 min à la voix
- Coût : 0.0186 $
- Rythme et étiquettes : lesson ≈ 4.5 min of voice (target 1.5 to 3 min for court) ; plan of 3.8 min (target 1.5 to 3 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s3']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (1 figure(s), back in 1 at most) ; geste: 8 of 15 gestures aim at what the same beat just wrote ; box: more than one box in s5 ; objet: step `s2_m` takes `balance` up by no new drawing (`in`); objet: step `s2` takes `balance` up by no new drawing (`in`)
