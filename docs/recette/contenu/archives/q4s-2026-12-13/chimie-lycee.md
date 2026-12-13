# chimie-lycee : Tableau d'avancement : x max et réactif limitant

- **Énoncé** : le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re)
- **Domaine / niveau demandé** : Chimie, lycée (notion)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Équation de réaction et proportions ; Avancement x d'une réaction ; Construire le tableau d'avancement ; Déterminer x max ; Identifier le réactif limitant ; Bilan final de matière

## Plan

1. La recette et ses ingrédients (explain, 45 s)
2. Exemple : la recette chiffrée (explain, 50 s)
3. À toi : Exemple : la recette chiffrée (question, 45 s)
4. Le tableau d'avancement (question, 50 s)
5. Trouver x max (question, 50 s)
6. À retenir (explain, 30 s)

## Étape 1 : La recette et ses ingrédients

- « Imaginons une recette : une crêpe demande toujours deux œufs pour une louche de farine. L'idée du tableau d'avancement vient de là : on respecte des proportions fixes. »
  - titre d'étape : 1. La recette et ses ingrédients
  - texte : **Idée clé :** une réaction suit une recette, avec des proportions fixes.
  - figure recette (560×300) : vide, remplie ensuite
  - texte dans recette : 2 œufs + 1 farine → 1 crêpe
  - dessin circle oeuf1 dans recette
  - dessin circle oeuf2 dans recette
  - dessin rect farine dans recette
  - texte dans recette : 2 œufs
  - texte dans recette : 1 farine
- « Dans une réaction chimique, c'est pareil : les coefficients de l'équation sont la recette. Par exemple, dans la formation de l'eau, deux molécules de dihydrogène réagissent avec une de dioxygène. »
  - formule : $$2\,\mathrm{H_2} + \mathrm{O_2} \rightarrow 2\,\mathrm{H_2O}$$
  - underline sur f_eq
- « On compte les « recettes » faites avec une lettre, x, l'avancement, en moles. Si la recette est faite x fois, on consomme deux x de dihydrogène, car son coefficient est deux. »
  - texte : **Définition :** $x$ = nombre de « recettes » réalisées (en mol).
  - texte : Consommé : coefficient × $x$.

## Étape 2 : Exemple : la recette chiffrée

- « Passons à un exemple chiffré avec la même recette. Tu as six œufs et trois louches de farine, et tu veux savoir combien de crêpes tu peux faire. »
  - titre d'étape : 2. Exemple : la recette chiffrée
  - texte : **Données :** 6 œufs, 3 farines. **Cherché :** le nombre de recettes.
  - texte dans recette : Stock : 6 œufs et 3 farines
- « Chaque recette consomme deux œufs. Avec x recettes, on utilise deux x œufs, et il ne peut pas en utiliser plus que les six qu'on possède. »
  - formule : $$2x \leq 6 \quad\text{donc}\quad x \leq 3$$
  - underline sur f_oeuf
- « Chaque recette consomme aussi une farine. Avec x recettes, on utilise x farines, et on n'en a que trois : donc x est aussi inférieur ou égal à trois. »
  - formule : $$x \leq 3$$
- « Les deux ingrédients permettent trois recettes. »
  - mark sur f_oeuf

## Étape 3 : À toi : Exemple : la recette chiffrée

- « Reprenons la même recette, avec un autre stock : cette fois, on a huit œufs et seulement deux louches de farine. Chaque ingrédient impose sa propre limite. »
  - texte : **Données :** 8 œufs, 2 farines. Recette : 2 œufs + 1 farine.
- « Rappelle-toi la règle de l'exemple : avec x recettes, on consomme deux x œufs et x farines, sans dépasser le stock de chacun. »
  - formule : $$2x \leq \text{œufs} \qquad x \leq \text{farines}$$

**Question** (calcul) : Combien de recettes au maximum peut-on faire avec ce stock ?
- Réponse attendue : 2 (± 0), calcul : `min(8 / 2, 2 / 1)`
- Indice 1 : Calcule la limite imposée par les œufs, puis celle imposée par la farine.
- Indice 2 : Le nombre de recettes est le plus petit de ces deux nombres.
- Solution :
  - « On pourrait penser aux œufs : huit divisé par deux donne quatre. Mais il n'y a que deux farines, donc on ne peut pas dépasser deux recettes. »
    - texte : Faux : x = 4 (on regarde seulement les œufs)
    - strike : t_faux
    - formule : $$x \leq 4 \ \text{et}\ x \leq 2 \ \text{donc}\ x = 2$$
    - box sur f_sol

**Élève simulé (erreur)** : réponse « 4 » (fausse) → indice 1 vu : « Calcule la limite imposée par les œufs, puis celle imposée par la farine. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Ce que tu viens de faire avec les œufs et la farine, les chimistes l'écrivent dans un tableau d'avancement. Chaque ligne dit où en est la réaction, car la recette ne change pas. »
  - « Première ligne, l'état initial : x vaut zéro, rien n'a réagi. On écrit les quantités de départ, ici quatre moles de dihydrogène et trois moles de dioxygène. »
  - « Ensuite, ligne en cours de réaction : on retire le coefficient fois x pour les réactifs, puisque la recette a été faite x fois, et on ajoute pour le produit. »
  - « Pour le dihydrogène, le coefficient est deux : il reste donc quatre moins deux x. Pour le dioxygène, le coefficient est un : il reste trois moins x. »

## Étape 4 : Le tableau d'avancement

- « C'est bien ça : j'écris le résultat. »
  - formule : $$x \leq 4 \ \text{et}\ x \leq 2 \ \text{donc}\ x = 2$$
- « Tu as d'abord regardé seulement les œufs, et c'est naturel : on oublie qu'un seul ingrédient épuisé arrête tout. Reprenons autrement, avec un tableau qui suit les deux ingrédients. »
  - titre d'étape : 3. Le tableau d'avancement
  - texte : **Méthode :** on suit les quantités à chaque instant, avec $x$.
- « Prenons huit œufs et deux farines. Au départ, x vaut zéro : rien n'a encore été consommé. Je place les stocks dans la première ligne. »
  - figure f_tab (616×245) : vide, remplie ensuite
  - dessin group avanc_r0 dans f_tab
  - texte dans f_tab : œufs
  - texte dans f_tab : farines
  - texte dans f_tab : crêpes
  - dessin group avanc_r1 dans f_tab
  - texte dans f_tab : x = 0
  - texte dans f_tab : 8
  - texte dans f_tab : 2
  - texte dans f_tab : 0
- « Dans la ligne en cours, chaque quantité part du stock et perd son coefficient fois x. Les œufs perdent deux x, la farine perd x. »
  - dessin group avanc_r2 dans f_tab
  - texte dans f_tab : en cours
  - texte dans f_tab : 8 − 2x
  - texte dans f_tab : 2 − x
  - texte dans f_tab : x
  - circle sur avanc.r2c1
  - circle sur avanc.r2c2
- « Une quantité ne peut pas devenir négative. Il faudra donc trouver jusqu'où x peut monter avant qu'une ligne tombe à zéro. »
  - texte : Condition : chaque quantité reste $\geq 0$.

**Question** (calcul) : Pour les farines, quelle valeur de x annule la quantité 2 − x ?
- Réponse attendue : 2 (± 0), calcul : `2 / 1`
- Indice 1 : Résous 2 − x = 0.
- Solution :
  - « On pourrait penser à prendre quatre, comme pour les œufs. Mais alors la farine vaudrait moins deux, ce qui est impossible. Il faut deux moins x égale zéro, donc x égale deux. »
    - texte : Faux : x = 4 (farine négative)
    - strike : t_err
    - formule : $$2 - x = 0 \ \text{donc}\ x = 2$$
    - box sur f_x2

## Étape 5 : Trouver x max

- « C'est bien ça : j'écris le résultat. »
  - formule : $$2 - x = 0 \ \text{donc}\ x = 2$$
- « Chaque ligne du tableau impose une limite à x. On résout chaque condition, puis on garde la plus petite valeur : c'est elle qui arrête la réaction en premier. »
  - titre d'étape : 4. Trouver x max
  - texte : **Définition :** $x_{\text{max}}$ = plus grande valeur de $x$ qui garde toutes les quantités $\geq 0$.
- « Pour les œufs, huit moins deux x doit rester positif ou nul. Donc x est inférieur ou égal à huit divisé par deux, soit quatre. »
  - formule : $$8 - 2x \geq 0 \ \text{donc}\ x \leq 4$$
  - circle sur avanc_r2c1
- « Pour les farines, deux moins x reste positif ou nul, donc x est inférieur ou égal à deux. On compare maintenant les deux limites. »
  - formule : $$2 - x \geq 0 \ \text{donc}\ x \leq 2$$
  - circle sur avanc_r2c2
- « Les deux conditions doivent être vraies en même temps. Le réactif qui impose la plus petite limite s'épuise le premier : c'est le réactif limitant. »
  - texte : **Méthode :** $x_{\text{max}}$ = la plus petite limite ; ce réactif est **limitant**.

**Question** (qcm) : Quelle est la valeur de x max ici, et quel réactif est limitant ?
  - 1. x max = 2, farine
  - 2. x max = 4, œufs
  - 3. x max = 6, aucun
- Réponse attendue : choix 1 : x max = 2, farine
- Indice 1 : Garde la plus petite des deux limites.
- Solution :
  - « On pourrait garder quatre, la limite des œufs. Mais à quatre, la farine serait négative, ce qui est impossible. La plus petite limite gagne : deux, imposée par la farine. »
    - texte : Faux : x max = 4 (farine négative)
    - strike : t_err4
    - formule : $$x_{\text{max}} = \min(4\,;\,2) = 2$$
    - box sur f_xmax

**Élève simulé (erreur)** : réponse « x max = 4, œufs » (fausse) → indice 1 vu : « Garde la plus petite des deux limites. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Retenons la méthode, qui marche pour toute réaction, car elle repose sur la recette : les coefficients fixent ce qui est consommé pour chaque x. »
  - « Le réactif limitant est celui qui impose la plus petite limite : il s'épuise le premier, donc il arrête la réaction, comme la farine pour nos crêpes. »

## Étape 6 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$x_{\text{max}} = \min(4\,;\,2) = 2$$
- « Tu as retenu la plus grande limite, comme si le réactif le plus abondant décidait. C'est l'inverse : la réaction s'arrête dès que le premier ingrédient manque, donc la plus petite limite gagne. »
  - titre d'étape : 5. À retenir
  - liste : Écrire l'équation et lire les coefficients. ; Remplir le tableau : stock moins coefficient fois $x$. ; Pour chaque réactif, résoudre : quantité $\geq 0$. ; Garder la plus petite limite : c'est $x_{\text{max}}$. ; Le réactif qui l'impose est le réactif limitant.
- « Dans la recette, la farine a imposé deux recettes alors que les œufs en permettaient quatre : la farine est limitante, et il reste des œufs. »
  - circle sur l_far
  - mark sur l_ret « la plus petite limite »

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[3].beats[2].do[0].parts[0]: unknown part 'r2' of 'av' (parts: r0, r0c0, r0c1, r0c2, r0c3, r1, r1c0, r1c1, r1c2, r1c3)
- s3 · suite · invalide : schema: steps[3]{s3}.beats[2].do[0].pieces[0]: unknown element 'avanc_r2c1' (not drawn before this point) | schema: steps[3]{s3}.beats[2].do[1].pieces[0]: unknown element 'avanc_r2c2' (not drawn before this point)

Retiré par le code :

- s2 : 'r_res' left out
- s2 : sentence cut: "Ici, les deux s'épuisent en même temps : on dit que les proportions sont parfaites, sans reste."
- s2_a : 'r_stock2' left out

- Appels : 10, réparations : 2, escalades : 0
- Durée prévue : 4.5 min (plan), ≈ 4.5 min à la voix
- Coût : 0.2001 $
- Rythme et étiquettes : lesson ≈ 4.1 min of voice (target 3 to 4 min for moyen) ; plan of 4.5 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 1 at most) ; objet: step `s2_a` takes `recette` up by no new drawing (`in`)
