# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

**Objectifs** : Principe diviser pour régner ; Coût d'un niveau de découpe ; Nombre de niveaux : log n ; Coût total n log n

## Plan

1. Le problème : trier en découpant (explain, 40 s)
2. Découper jusqu'à un seul élément (explain, 50 s)
3. À toi : Découper jusqu'à un seul élément (question, 45 s)
4. Combien coûte un niveau ? (question, 40 s)
5. Combien de niveaux ? (question, 45 s)
6. Coût total : n log n (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le problème : trier en découpant

- « Prenons huit nombres. Je note n la taille de la liste, ici n vaut huit. »
  - texte : Taille de la liste : $n$ (ici $n = 8$).
- « Prenons huit nombres. Je note n la taille de la liste, ici n vaut huit. »
  - texte : Taille de la liste : $n$ (ici $n = 8$).
  - figure fig_tri (560×300) : vide, remplie ensuite
  - dessin rect c0 dans fig_tri
  - dessin rect c1 dans fig_tri
  - dessin rect c2 dans fig_tri
  - dessin rect c3 dans fig_tri
  - dessin rect c4 dans fig_tri
  - dessin rect c5 dans fig_tri
  - dessin rect c6 dans fig_tri
  - dessin rect c7 dans fig_tri
  - texte dans fig_tri : 5
  - texte dans fig_tri : 2
  - texte dans fig_tri : 7
  - texte dans fig_tri : 1
  - texte dans fig_tri : 8
  - texte dans fig_tri : 3
  - texte dans fig_tri : 6
  - texte dans fig_tri : 4

Mot nouveau : **fusion** : réunir deux listes déjà triées en une seule, triée.

## Étape 2 : Découper jusqu'à un seul élément

- « On coupe la liste en deux, au milieu. Chaque moitié est une liste plus petite, qu'on traite de la même façon. »
  - titre d'étape : 2. Découper jusqu'à un seul élément
  - dessin line cut1 dans fig_tri
  - texte dans fig_tri : 4 | 4
- « Pourquoi couper ainsi ? Une liste d'un seul élément est déjà triée, il n'y a plus rien à faire. »
  - texte : Un seul élément : déjà trié.
- « On recommence sur chaque moitié : les quatre nombres de gauche se coupent en deux listes de deux. »
  - dessin line cut2 dans fig_tri
  - dessin line cut3 dans fig_tri
- « Puis chaque liste de deux se coupe en deux éléments isolés, chacun déjà trié. »
  - dessin line cut4 dans fig_tri
  - dessin line cut5 dans fig_tri
  - dessin line cut6 dans fig_tri
  - dessin line cut7 dans fig_tri
- « La découpe s'arrête donc quand chaque morceau ne contient plus qu'un élément. »
  - texte : On s'arrête quand chaque morceau a **1 élément**.
  - mark sur t_arret « 1 élément »

## Étape 3 : À toi : Découper jusqu'à un seul élément

- « Reprenons la règle : tant qu'un morceau contient plus d'un élément, on le coupe en deux. »
  - texte : Règle : un morceau de **plus d'un élément** se coupe en deux.
- « La figure le montre : chaque coupe double le nombre de morceaux, et chaque morceau devient plus petit. »
  - mark sur t_regle « plus d'un élément »
- « Une liste de seize nombres suit exactement la même règle, du début jusqu'à la fin. »
  - texte : Liste de **16 nombres**, même règle.

**Question** (calcul) : En découpant une liste de 16 nombres jusqu'à un élément par morceau, combien de morceaux obtient-on ?
- Réponse attendue : 16 (± 0)
- Indice 1 : Compte les morceaux du dernier niveau de découpe, pas le nombre de coupes.
- Solution :
  - « On pourrait penser à huit, la moitié. Mais les morceaux de deux éléments se coupent encore. »
    - texte : On pourrait penser à 8 : c'est faux.
    - strike : err8
  - « Il reste seize morceaux d'un élément : huit de deux, quatre de quatre, deux de huit, puis seize. »
    - texte : Il y a **16** morceaux d'un élément.
    - box sur ans16

**Élève simulé (erreur)** : réponse « 8 » (fausse, erreur prévue : « 8 » (on s'arrête aux morceaux de deux éléments)) → indice 1 vu : « Tu as trouvé « 8 » : on s'arrête aux morceaux de deux éléments. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 8. Cette erreur vient d'un arrêt trop tôt : on s'arrête aux morceaux de deux éléments, alors qu'ils se coupent encore en deux. »
  - « Prends une liste de quatre nombres : deux morceaux de deux, puis quatre morceaux d'un. Là, on compte bien les morceaux d'un élément. »

## Étape 4 : Combien coûte un niveau ?

- « C'est bien ça : j'écris le résultat. »
  - texte : Il y a **16** morceaux d'un élément.
- « Tout à l'heure, tu as répondu 8. Cette erreur vient d'un arrêt trop tôt : on s'arrête aux morceaux de deux éléments, alors qu'ils se coupent encore en deux. »
  - texte : Morceaux de 2 : ils se coupent encore.
- « Prends une liste de quatre nombres : deux morceaux de deux, puis quatre morceaux d'un. Là, on compte bien les morceaux d'un élément. »
  - formule : $$4 \to 2+2 \to 1+1+1+1$$
  - box sur rp_ex
- « Regardons maintenant le coût d'une fusion : fusionner deux listes demande au plus autant d'opérations que d'éléments dans les deux listes réunies. »
  - texte : Fusion de deux listes : au plus $a + b$ opérations.
- « Sur la figure, les deux listes de deux éléments qui se fusionnent sont celles de la deuxième ligne. »
- « Au niveau des listes de deux éléments, il y a donc plusieurs fusions, chacune de deux éléments à la fois. »
  - mark sur t_cout « $a + b$ »

**Question** (calcul) : Pour fusionner les quatre paires de listes à un élément, combien d'opérations faut-il au total ?
- Réponse attendue : 8 (± 0)
- Indice 1 : Une fusion de deux listes d'un élément coûte 1 + 1 opérations. Combien de fusions y a-t-il à ce niveau ?
- Solution :
  - « On pourrait penser à quatre, en comptant seulement les fusions. Mais chaque fusion touche deux éléments, donc deux opérations. »
    - texte : On pourrait penser à 4 : on compte les fusions seules.
    - strike : err4
  - « Quatre fusions à deux opérations chacune : 4 fois 2 fait 8, et c'est le total du niveau. »
    - formule : $$4 \times 2 = 8$$
    - box sur ans8

## Étape 5 : Combien de niveaux ?

- « Du premier coup ! J'écris le résultat. »
  - formule : $$4 \times 2 = 8$$
- « Reprenons la liste de huit nombres. Chaque niveau de découpe coupe chaque morceau en deux, donc sa taille est divisée par deux. »
  - formule : $$8 \to 4 \to 2 \to 1$$
  - texte dans fig_tri : niveau 1
- « Le premier niveau fait passer de huit à quatre, le suivant de quatre à deux. »
  - texte dans fig_tri : niveau 2
- « Un morceau d'un seul élément ne se coupe plus : la découpe s'arrête à la taille un. »
  - mark sur niv_chain

**Question** (calcul) : Combien de niveaux de découpe faut-il pour réduire une liste de 8 nombres à des morceaux d'un élément ?
- Réponse attendue : 3 (± 0)
- Indice 1 : Compte combien de fois tu divises la taille par deux pour passer de 8 à 1.
- Solution :
  - « On pourrait penser à huit, le nombre d'éléments. Mais ce sont les niveaux qui comptent, pas les nombres. »
    - texte : On pourrait penser à 8 : c'est le nombre d'éléments.
    - strike : err_niv8
  - « De huit à quatre, de quatre à deux, de deux à un : trois divisions par deux, donc trois niveaux. »
    - formule : $$8 \to 4 \to 2 \to 1 : 3 \text{ niveaux}$$
    - box sur ans_niv3

**Élève simulé (erreur)** : réponse « 8 » (fausse, erreur prévue : « 8 » (on confond le nombre d'éléments et le nombre de niveaux)) → indice 1 vu : « Tu as trouvé « 8 » : on confond le nombre d'éléments et le nombre de niveaux. » → réponse juste. Étape suivante **reprise ajoutée en tête** après l'erreur.

Ajouté en tête de l'étape suivante (préparée, gardée entière) :
  - « C'est bien ça : j'écris le résultat. »
  - « Tout à l'heure, tu as répondu 8. Cette réponse vient de la confusion entre le nombre d'éléments et le nombre de niveaux : on compte les nombres de la liste, alors qu'il faut compter les divisions par deux. »
  - « Prenons une liste de quatre nombres : on la coupe en deux, puis en un. Deux niveaux, et pourtant il y a quatre éléments. »

## Étape 6 : Coût total : n log n

- « C'est bien ça : j'écris le résultat. »
  - formule : $$8 \to 4 \to 2 \to 1 : 3 \text{ niveaux}$$
- « Tout à l'heure, tu as répondu 8. Cette réponse vient de la confusion entre le nombre d'éléments et le nombre de niveaux : on compte les nombres de la liste, alors qu'il faut compter les divisions par deux. »
  - texte : Ce n'est pas le nombre d'éléments qui compte : ce sont les divisions par deux.
- « Prenons une liste de quatre nombres : on la coupe en deux, puis en un. Deux niveaux, et pourtant il y a quatre éléments. »
  - formule : $$4 \to 2 \to 1 : 2 \text{ niveaux}$$
  - box sur rp_s5_b
- « Reprenons les niveaux de découpe : il y en a trois pour huit nombres, et on sait combien de fois chaque nombre est touché. »
  - texte : Niveaux : le nombre trouvé plus haut, pour $n = 8$.
- « À chaque niveau, les fusions touchent chaque élément une seule fois. Donc un niveau coûte n opérations. »
  - formule : $$\text{coût d'un niveau} = n$$
- « Le coût total est donc le nombre de niveaux multiplié par le coût d'un niveau, soit n fois le nombre de niveaux. »
  - formule : $$\text{coût total} = n \times \text{nombre de niveaux}$$
  - mark sur t_total
- « Comme chaque niveau divise la taille par deux, le nombre de niveaux vaut log en base deux de n. Le coût total est donc n log n. »
  - formule : $$\text{coût total} = n \log_2 n$$

**Question** (calcul) : Pour une liste de 8 nombres, combien d'opérations de fusion faut-il au total ?
- Réponse attendue : 24 (± 0)
- Indice 1 : Un niveau coûte n opérations. Combien de niveaux as-tu trouvés à l'étape précédente ?
- Solution :
  - « On pourrait penser à huit, en ne comptant qu'un seul niveau. Mais chacun des trois niveaux refait les opérations sur tous les nombres. »
    - texte : On pourrait penser à 8 : un seul niveau seulement.
    - strike : err_tot8
  - « Trois niveaux à huit opérations chacun : 3 fois 8 fait 24, c'est le coût total. »
    - formule : $$3 \times 8 = 24$$
    - box sur ans_tot24

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$3 \times 8 = 24$$
- « Retenons la méthode, en quatre gestes réutilisables pour le tri fusion. »
  - titre d'étape : 6. À retenir
  - liste : Couper la liste en deux tant qu'un morceau contient plus d'un élément. ; Compter les niveaux de découpe : log₂ n niveaux pour n éléments. ; Chaque niveau fusionne tous les éléments : n opérations par niveau. ; Multiplier : coût total = n × log₂ n, soit n log n.
- « Quand tu verras un algorithme de découpe, pose-toi ces questions dans cet ordre : combien de niveaux, et combien coûte chaque niveau. »
  - tick sur l_retenir « Multiplier : coût total = n × log₂ n, soit n log n. »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[1].el{fig_tri}: empty_figure: figure 'fig_tri' shows only an empty rectangle: draw its content in this step (the cells of the grid and a few values, labels, arrows, an engine), or remove the figure
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0]{s1}.beats[1].do[1].el{v0}.in: unknown element 'fig_tri' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[2].el{v1}.in: unknown element 'fig_tri' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{v2}.in: unknown element 'fig_tri' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[4].el{v3}.in: unknown element 'fig_tri' (not drawn …
- s1 · s1:reprise_2_partielle · invalide : schema: steps[0]{s1}.beats[1].do[10].el{v0}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[0]{s1}.beats[1].do[11].el{v1}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[0]{s1}.beats[1].do[12].el{v2}.at: a text in a figure needs `at`: near an element of the figure | schema: steps[0]{s1}.beats[1].do[13].el{v3}.at: a text in a figure…
- s3 · s3:remediation · invalide : reprise beats[0]: reprise_cite: the first beat quotes the student's answer ('8') and says where it comes from
- s5 · suite · invalide : one_op: answer_given: the value of the « À toi » question (24) is one operation away from numbers already written in the step (3 × 8): the student must do the step that resists (choose the relation, put the data in it), not only the last operation; write the data and the rule, never the relation app

Retiré par le code :

- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « Prenons huit nombres. ». Each beat says something new
- s1 : signalé (repeated_beat) : repeated_beat: this beat says again what an earlier beat said: « Je note n la taille de la liste, ici n vaut huit. ». Each beat says something new
- s2_a : 'lbl_double' left out
- s3 : 'niv2' left out

- Appels : 14, réparations : 4, escalades : 0
- Durée prévue : 4.8 min (plan), ≈ 5.3 min à la voix
- Coût : 0.0275 $
- Rythme et étiquettes : lesson ≈ 4.9 min of voice (target 3 to 4 min for moyen) ; plan of 4.8 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s5']
- Usage du tableau (signalé) : geste: 8 of 11 gestures aim at what the same beat just wrote ; box: more than one box in s3, s5 ; objet: step `s2_a` takes `fig_tri` up by no new drawing (`in`)
