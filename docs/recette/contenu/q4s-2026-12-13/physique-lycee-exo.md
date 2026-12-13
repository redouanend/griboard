# physique-lycee-exo : LED en série avec une résistance : courant et puissance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Appliquer la loi d'additivité des tensions ; Appliquer la loi d'Ohm ; Calculer l'intensité dans un circuit série ; Calculer une puissance dissipée par effet Joule ; Vérifier un résultat avec les unités

## Plan

1. Le circuit et les données (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Tension aux bornes de R (question, 40 s)
4. 1) Intensité : on fait quoi ? (question, 40 s)
5. 1) Calcul de l'intensité (question, 40 s)
6. 2) Puissance dissipée par R (question, 45 s)
7. À retenir (explain, 30 s)

## Étape 1 : Le circuit et les données

- « On a un circuit simple : un générateur de neuf volts alimente une résistance de deux cent vingt ohms, placée en série avec une LED. Les trois éléments forment une seule boucle. »
  - titre d'étape : 1. Le circuit et les données
  - figure circ (560×400) : vide, remplie ensuite
  - dessin group gen dans circ
  - dessin group res dans circ
  - dessin group led dans circ
  - dessin line w1 dans circ
  - dessin line w2 dans circ
  - dessin line w3 dans circ
  - dessin line w4 dans circ
  - dessin line w5 dans circ
  - dessin line w6 dans circ
  - dessin line w7 dans circ
  - texte dans circ : E = 9,0 V
  - texte dans circ : R = 220 Ω
  - texte dans circ : U_LED = 2,1 V
- « Je note ce que l'énoncé donne et ce qu'on cherche. Comme les éléments sont en série, un même courant les traverse tous : on cherche donc l'intensité I. »
  - texte : **Données** : E = 9,0 V ; R = 220 Ω ; $U_{\text{LED}}$ = 2,1 V.
  - texte : **Cherché** : l'intensité $I$, puis la puissance $P_R$ de la résistance.
  - circle sur t_c « l'intensité »
- « Notre plan : d'abord la tension aux bornes de R, grâce à l'additivité des tensions ; puis la loi d'Ohm pour l'intensité ; enfin la puissance dissipée. »
  - liste : Trouver $U_R$ ; Trouver $I$ avec la loi d'Ohm ; Calculer $P_R$

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Pour trouver l'intensité avec la loi d'Ohm, il faut la tension aux bornes de la résistance. Or l'énoncé ne la donne pas directement : on connaît seulement E et la tension de la LED. »
  - titre d'étape : 2. Tension aux bornes de R
- « Je repère sur le schéma la tension inconnue, flèche violette, aux bornes de R. Les trois éléments sont dans la même boucle, en série. »
  - circle sur l_r
- « Côté données, on a le générateur à neuf volts et la LED à deux virgule un volts. Il faut relier ces tensions à celle de la résistance. »
  - underline sur t_d « E = 9,0 V »

**Question** (methode) : Pour trouver la tension aux bornes de R, que fais-tu ?
  - 1. J'additionne $E$ et $U_{\text{LED}}$
  - 2. Je soustrais : $U_R = E - U_{\text{LED}}$
  - 3. Je divise $E$ par $U_{\text{LED}}$
- Réponse attendue : choix 2 : Je soustrais : $U_R = E - U_{\text{LED}}$
- Indice 1 : Dans une boucle en série, la tension du générateur se répartit entre les éléments.
- Solution :
  - « On pourrait penser à additionner les tensions, mais ce serait onze volts, plus que le générateur : impossible, la tension de E se partage entre R et la LED. »
    - texte : $U_R$ = E + $U_{\text{LED}}$ = 11,1 V
    - strike : t_faux
  - « La bonne méthode : d'après l'additivité des tensions en série, E égale U_R plus U_LED, donc on soustrait. »
    - formule : $$E = U_R + U_{\text{LED}} \quad\text{donc}\quad U_R = E - U_{\text{LED}}$$
    - box sur f_add

**Élève simulé (erreur)** : réponse « J'additionne $E$ et $U_{\text{LED}}$ » (fausse) → indice 1 vu : « Dans une boucle en série, la tension du générateur se répartit entre les éléments. » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « Dans la boucle, la tension du générateur se répartit entre la résistance et la LED. C'est la loi d'additivité des tensions, valable pour des dipôles en série. »
  - « Je place sur le schéma une flèche de tension aux bornes de R, en violet : c'est notre inconnue, que l'on va déterminer. »
  - « Les deux données utiles sont déjà notées : la tension du générateur et celle de la LED. Les deux sont en volts, on peut donc les combiner directement. »

## Étape 3 : 1) Tension aux bornes de R

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Je soustrais : $U_R = E - U_{\text{LED}}$
- « Tu as d'abord pensé à additionner : c'est comme si la tension de la LED s'ajoutait à celle du générateur, alors qu'elle en prend une part. »
  - texte : **Idée clé :** E se partage entre R et la LED.
- « Autre image : neuf euros à partager entre deux personnes. Si l'une en reçoit deux, l'autre reçoit le reste, donc on ne peut pas dépasser le total. »
- « La tension de la LED, elle, est déjà donnée. »
  - circle sur l_u « 2,1 V »
- « La relation posée est l'additivité des tensions en série : E vaut U_R plus U_LED. Ici, U_R reste à trouver. »
  - formule : $$E = U_R + U_{\text{LED}}$$
  - mark sur t_d « E = 9,0 V »

**Question** (calcul) : Quelle est la tension $U_R$ aux bornes de la résistance, en volts ?
- Réponse attendue : 6.9 V (± 0.1), calcul : `E - UL`
- Indice 1 : Isole $U_R$ dans la relation, puis remplace E et la tension de la LED par leurs valeurs.
- Solution :
  - « On soustrait : neuf moins deux virgule un donne six virgule neuf volts, bien inférieur à neuf, comme il se doit. »
    - formule : $$U_R = 9{,}0 - 2{,}1 = 6{,}9\ \text{V}$$
    - box sur f_ur

## Étape 4 : 1) Intensité : on fait quoi ?

- « C'est bien ça : j'écris le résultat. »
  - formule : $$U_R = 9{,}0 - 2{,}1 = 6{,}9\ \text{V}$$
- « Tu as trouvé six virgule neuf volts aux bornes de R. Je le place sur le schéma, car c'est la tension dont la loi d'Ohm a besoin. »
  - titre d'étape : 3. L'intensité avec la loi d'Ohm
  - texte dans circ : $U_R$ = 6,9 V
- « La loi d'Ohm relie, pour un conducteur ohmique, la tension à ses bornes, sa résistance et l'intensité qui le traverse : U égale R fois I. »
  - formule : $$U_R = R \cdot I$$
- « Dans un circuit en série, le même courant traverse R et la LED. L'intensité cherchée est donc celle qui passe dans R. »
  - underline sur t_c « l'intensité »

**Question** (methode) : Pour isoler $I$ dans $U_R = R \cdot I$, que fais-tu ?
  - 1. Je divise par $R$ des deux côtés
  - 2. Je multiplie par $R$ des deux côtés
  - 3. Je soustrais $R$ des deux côtés
- Réponse attendue : choix 1 : Je divise par $R$ des deux côtés
- Indice 1 : $I$ est multiplié par $R$ : quelle opération défait une multiplication ?
- Solution :
  - « On pourrait penser à multiplier par R, mais cela donnerait R au carré fois I : I resterait multiplié. Il faut défaire la multiplication, donc diviser. »
    - formule : $$I = U_R \cdot R$$
    - strike : f_faux
    - formule : $$I = \frac{U_R}{R}$$
    - box sur f_i

**Élève simulé (erreur)** : réponse « Je multiplie par $R$ des deux côtés » (fausse) → indice 1 vu : « $I$ est multiplié par $R$ : quelle opération défait une multiplication ? » → réponse juste. Étape suivante **réécrite** après l'erreur.

Étape suivante préparée avant la réponse (remplacée) :
  - « On a la relation I égale U_R sur R, d'après la loi d'Ohm. On connaît U_R, on connaît R : tout ce qu'il faut est écrit sur le schéma. »
  - « Attention aux unités : la tension est en volts et la résistance en ohms. Avec ces unités, l'intensité sort directement en ampères. »
  - « Prends ta calculatrice et donne l'intensité avec deux chiffres significatifs, comme la donnée la moins précise. »

## Étape 5 : 1) Calcul de l'intensité

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Je divise par $R$ des deux côtés
- « Tu as pensé à multiplier : on croit souvent qu'il faut faire l'opération présente dans la formule, alors qu'il faut la défaire pour dégager I. »
  - texte : **Exemple :** $3 \cdot x = 12$ donc on divise par 3.
- « Ici, I est multiplié par R. Pour l'isoler, on divise donc les deux membres par R, ce qui donne I égale U_R sur R. »
  - formule : $$I = \frac{U_R}{R}$$
  - circle sur f_ohm
- « Sur le schéma, la tension de R vaut six virgule neuf volts, et sa résistance deux cent vingt ohms. Ce sont les deux valeurs à utiliser. »
  - circle sur l_ur
  - circle sur l_r

**Question** (calcul) : Quelle est l'intensité $I$ dans le circuit, en milliampères ?
- Réponse attendue : 31.4 mA (± 0.7), calcul : `(E - UL) / R * 1000`
- Indice 1 : Remplace $U_R$ et $R$ par leurs valeurs, puis convertis les ampères en milliampères.
- Solution :
  - « Six virgule neuf divisé par deux cent vingt donne environ zéro virgule zéro trois un quatre ampère, soit trente et un milliampères. »
    - formule : $$I = \frac{6{,}9}{220} \approx 0{,}031\ \text{A} = 31\ \text{mA}$$
    - box sur f_icalc

## Étape 6 : 2) Puissance dissipée par R

- « C'est bien ça : j'écris le résultat. »
  - formule : $$I = \frac{6{,}9}{220} \approx 0{,}031\ \text{A} = 31\ \text{mA}$$
- « Passons à la deuxième question : la puissance dissipée par la résistance. Pour un conducteur ohmique, elle se dégage sous forme de chaleur, c'est l'effet Joule. »
  - titre d'étape : 4. Puissance dissipée par R
  - texte : **Effet Joule :** R transforme l'énergie électrique en chaleur.
- « La puissance reçue par un dipôle est le produit de la tension à ses bornes par l'intensité qui le traverse. On l'exprime en watts. »
  - formule : $$P_R = U_R \cdot I$$
- « On a déjà ces deux grandeurs sur le schéma : la tension de R, puis l'intensité trouvée. Je place ce courant dans la boucle. »
  - dessin arrow a_i dans circ
  - texte dans circ : I ≈ 31 mA
  - circle sur l_ur

**Question** (calcul) : Quelle est la puissance $P_R$ dissipée par la résistance, en milliwatts ?
- Réponse attendue : 216.7 mW (± 4), calcul : `(E - UL) * (E - UL) / R * 1000`
- Indice 1 : Multiplie la tension aux bornes de R par l'intensité, en ampères, puis convertis les watts en milliwatts.
- Solution :
  - « On pourrait prendre la tension du générateur, mais c'est la tension aux bornes de R qui compte : six virgule neuf volts fois zéro virgule zéro trente et un ampère. »
    - formule : $$P_R = 6{,}9 \times 0{,}0314 \approx 0{,}22\ \text{W} = 220\ \text{mW}$$
    - box sur f_pcalc

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** $P_R = 217$ mW
- « Retenons la méthode, car elle sert pour tout circuit série. On commence par la tension inconnue, puisque la loi d'Ohm ne s'applique qu'avec la tension de la bonne résistance. »
  - titre d'étape : 5. À retenir
  - liste : Additivité en série : $U_R = E - U_{\text{LED}}$ ; Loi d'Ohm : $I = \frac{U_R}{R}$ ; Puissance : $P_R = U_R \cdot I$ ; Vérifier : unités et ordre de grandeur
- « Vérifie ton résultat : la tension de R reste inférieure à celle du générateur, et la puissance en watts est bien tension fois intensité. »
  - underline sur l_ret « Vérifier »
- « Et le piège classique : ne jamais prendre la tension du générateur pour R, car elle se partage entre R et la LED. »
  - circle sur l_ur

## Contrôles et coût

Refus et réparations :

- s2_m · suite · invalide : tex question: 'ask:s2_m'.choices[0]: a word as a subscript is written in italics | tex question: 'ask:s2_m'.choices[1]: a word as a subscript is written in italics | tex question: 'ask:s2_m'.choices[2]: a word as a subscript is written in italics | overlap beats[0]: 'l_r' and 'a_ur' overlap
- s4 · suite · invalide : given beats[0]: answer_given: the value of the « À toi » question (0,031) is already written (`f_rem`) before it, one operation away (a calculation with numbers only): « I = \frac{U_R}{R} = \frac{6{,}9}{220} ». Give the premises (data, rule), never their application to the case asked: the student do
- s5 · suite · invalide : schema: steps[5]{s5}.beats[2].do[2].id: element 'f_ur' only exists in the solution of step 's2'

Retiré par le code :

- s2_m : 'a_ur' left out
- s2_m : 'l_ur' left out
- s2 : 'a_ur' left out
- s2 : 'l_ur' left out
- s2 : 'a_ur' left out
- s2 : 'l_ur' left out
- s2 : sentence cut: 'Sur le schéma, la flèche violette marque la tension inconnue aux bornes de R.'

- Appels : 12, réparations : 3, escalades : 0
- Durée prévue : 4.7 min (plan), ≈ 5.5 min à la voix
- Coût : 0.2643 $
- Rythme et étiquettes : lesson ≈ 5.1 min of voice (target 3 to 4 min for moyen) ; plan of 4.7 min (target 3 to 4 min)
- Usage du tableau (signalé) : objet: step `s2_m` takes `circ` up by no new drawing (`in`); objet: step `s2` takes `circ` up by no new drawing (`in`)
