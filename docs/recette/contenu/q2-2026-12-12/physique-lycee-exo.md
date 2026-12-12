# physique-lycee-exo : Résistance et LED en série : intensité et puissance

- **Énoncé** : 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance.
- **Domaine / niveau demandé** : Physique, lycée (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

## Plan

1. Le problème (explain, 40 s)
2. Trouver la tension aux bornes de R (question, 45 s)
3. Trouver l'intensité (question, 45 s)
4. Puissance dissipée par R (question, 45 s)
5. Vérification et À retenir (explain, 35 s)

## Étape 1 : Le problème

- « Tu as un générateur de neuf volts, une résistance de deux cent vingt ohms et une LED en série. Le courant passe les uns après les autres, donc le même courant traverse les trois. »
  - titre d'étape : 1. Le problème
  - texte : Générateur $E = 9{,}0$ V, $R = 220\ \Omega$ en série avec une LED, $U_{\text{LED}} = 2{,}1$ V.
  - texte : **Données** : $E$, $R$, $U_{\text{LED}}$. **Cherché** : $I$ puis $P_R$.
  - figure f_circ (560×300) : vide, remplie ensuite
  - dessin group gen dans f_circ
  - dessin group res dans f_circ
  - dessin group led dans f_circ
- « On cherche d'abord la tension aux bornes de la résistance, puis l'intensité, enfin la puissance. Chaque résultat sert au suivant. »
  - texte : Méthode : tension sur $R$ → intensité → puissance.
  - underline sur t_plan « Méthode »

Mot nouveau : **loi des mailles** : Dans un circuit en série, les tensions s'additionnent pour retrouver celle du générateur.

## Étape 2 : Trouver la tension aux bornes de R

- « On commence par la tension aux bornes de la résistance, car on ne la connaît pas encore. Elle n'est pas donnée directement dans l'énoncé. »
  - titre d'étape : 2. Trouver la tension aux bornes de R
  - texte : Inconnue : la tension $U_R$ aux bornes de $R$.
  - mark sur t_u « Inconnue »
- « Le générateur fournit neuf volts. La LED en garde deux virgule un pour elle, il reste donc à savoir ce qui revient à la résistance. »
  - texte : Données : $E = 9{,}0$ V et $U_{\text{LED}} = 2{,}1$ V.
  - underline sur t_donnees
- « Dans un circuit en série, les tensions se partagent. Regarde bien le tableau des données et le schéma avant de répondre. »
  - circle sur t_donnees « $U_{\text{LED}} = 2{,}1$ »
- « À toi de jouer. »

**Question** (qcm) : Quelle relation donne la tension $U_R$ aux bornes de $R$ ?
  - 1. $E + U_{\text{LED}}$
  - 2. $E - U_{\text{LED}}$
  - 3. $U_{\text{LED}} \div E$
- Réponse attendue : choix 2 : $E - U_{\text{LED}}$
- Indice 1 : Le générateur doit fournir la tension de la LED et celle de la résistance.
- Solution :
  - « On pourrait penser à additionner les deux tensions, parce que le générateur et la LED sont deux dipôles. Mais la tension du générateur se partage : il faut donc retirer celle de la LED. »
    - texte : Erreur tentante : additionner $E + U_{\text{LED}}$.
    - circle sur t_err
  - « Il reste donc neuf moins deux virgule un, soit six virgule neuf volts aux bornes de la résistance. »
    - formule : $$U_R = E - U_{\text{LED}} = 9{,}0 - 2{,}1 = 6{,}9\ \text{V}$$
    - box sur f_ur
    - tick sur f_ur

## Étape 3 : Trouver l'intensité

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** $E - U_{\text{LED}}$
- « Maintenant qu'on connaît la tension aux bornes de la résistance, il faut trouver le courant qui la traverse. Une loi du cours relie ces deux grandeurs à la résistance. »
  - titre d'étape : 3. Trouver l'intensité
  - texte : Relation à utiliser : tension, résistance et intensité d'un même dipôle.
  - underline sur t_loi « tension, résistance et intensité »
- « Ce qu'on sait : la tension aux bornes de R vaut six virgule neuf volts, et R vaut deux cent vingt ohms. Il manque l'intensité. »
  - texte : Données : $U_R = 6{,}9$ V et $R = 220\ \Omega$. **Cherché** : $I$.
  - circle sur t_donnees3 « $I$ »
- « Le courant traverse la résistance et la LED, donc il est le même partout dans le circuit en série. »
  - texte : Dans un circuit en série, le même courant $I$ traverse chaque dipôle.
  - mark sur t_meme « le même courant »
- « À toi de jouer. »

**Question** (calcul) : Calcule l'intensité $I$ du courant, en ampères.
- Réponse attendue : 0.0314 A (± 0.0001), calcul : `U_R / R`
- Indice 1 : Relie la tension $U_R$ et la résistance $R$ à l'intensité par la loi d'Ohm.
- Indice 2 : Divise la tension aux bornes de R par la valeur de R.
- Solution :
  - « On pourrait penser à diviser la tension du générateur, neuf volts, par R, parce que c'est lui qui alimente le circuit. Mais la LED prend deux virgule un volts : seule la tension de R compte ici. »
    - texte : Erreur tentante : $9{,}0 / 220$, avec la tension du générateur.
    - circle sur t_err3
  - « Avec la tension de la résistance, on obtient six virgule neuf divisé par deux cent vingt, soit environ zéro virgule zéro trois un ampère, c'est-à-dire trente et un milliampères. »
    - formule : $$I = \frac{U_R}{R} = \frac{6{,}9}{220} \approx 0{,}0314\ \text{A}$$
    - box sur f_i
    - tick sur f_i

## Étape 4 : Puissance dissipée par R

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,0314 A
- « Le courant traverse la résistance, et on connaît maintenant sa tension et son intensité. Il reste à trouver l'énergie qu'elle transforme chaque seconde en chaleur. »
  - titre d'étape : 4. Puissance dissipée par R
  - texte : Cherché : la puissance $P_R$ dissipée par la résistance $R$.
  - circle sur t_pow « $P_R$ »
- « Ce qu'on a au tableau : la tension aux bornes de R vaut six virgule neuf volts, et l'intensité vaut zéro virgule zéro trois un ampère. »
  - texte : Au tableau : $U_R = 6{,}9$ V et $I \approx 0{,}0314$ A.
  - underline sur t_ui « $U_R = 6{,}9$ V »
- « Une puissance se calcule avec la tension aux bornes du dipôle et le courant qui le traverse. Le produit des deux donne des watts. »
  - texte : Méthode : puissance = tension aux bornes × intensité du courant.
  - mark sur t_form « tension aux bornes × intensité du courant »
- « À toi de jouer. »

**Question** (qcm) : Quelle formule donne la puissance $P_R$ dissipée par la résistance ?
  - 1. $P = U_R \times I$
  - 2. $P = U_R \div I$
  - 3. $P = E \times I$
- Réponse attendue : choix 1 : $P = U_R \times I$
- Indice 1 : La puissance d'un dipôle utilise sa propre tension, celle qui est à ses bornes.
- Solution :
  - « On pourrait penser à prendre la tension du générateur, parce que c'est elle qui alimente le circuit. Mais la puissance de R dépend seulement de la tension aux bornes de R. »
    - texte : Erreur tentante : $P = E \times I$.
    - circle sur t_err4
  - « On remplace donc : six virgule neuf fois zéro virgule zéro trois un donne environ zéro virgule deux un six watt, soit deux cent seize milliwatts. »
    - formule : $$P_R = U_R \times I = 6{,}9 \times 0{,}0314 \approx 0{,}216\ \text{W}$$
    - box sur f_p
    - tick sur f_p

## Étape 5 : Vérification et À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** $P = U_R \times I$
- « Vérifions d'abord nos résultats. La tension de la résistance et celle de la LED doivent additionner la tension du générateur, comme une somme de parts. »
  - titre d'étape : 5. Vérification et à retenir
  - texte : Vérification : $U_R + U_{\text{LED}}$ doit redonner $E$.
  - underline sur t_verif « $U_R + U_{\text{LED}}$ »
- « Six virgule neuf plus deux virgule un font neuf : on retrouve bien les neuf volts du générateur. Le résultat tient. »
  - formule : $$6{,}9 + 2{,}1 = 9{,}0\ \text{V}$$
  - tick sur f_check
  - figure f_bar (560×150) : vide, remplie ensuite
  - dessin rect bar_r dans f_bar
  - dessin rect bar_led dans f_bar
  - texte dans f_bar : $U_R = 6{,}9$ V
  - texte dans f_bar : LED : 2,1 V
- « Ce schéma montre la même chose : la barre du générateur se coupe en deux parts, et leur somme fait toute la barre. »
  - mark sur f_check
- « À retenir : dans un circuit en série, les tensions se partagent. On calcule la tension inconnue en retirant les autres à celle du générateur. »
  - titre d'étape : À retenir
  - texte : Série : même courant partout ; $E = U_R + U_{\text{LED}}$ ; $I = \frac{U_R}{R}$ ; $P = U_R \times I$.
  - box sur t_ret5

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : tex question: 'ask:s2'.choices[0]: a word as a subscript is written in italics | tex question: 'ask:s2'.choices[1]: a word as a subscript is written in italics | tex question: 'ask:s2'.choices[2]: a word as a subscript is written in italics

- Appels : 6, réparations : 1, escalades : 0
- Durée prévue : 3.5 min (plan), ≈ 4.3 min à la voix
- Coût : 0.0121 $
- Rythme et étiquettes : lesson ≈ 4.0 min of voice (target 3 to 4 min for moyen) ; steps with fewer than 3 or more than 6 beats: ['s1']
