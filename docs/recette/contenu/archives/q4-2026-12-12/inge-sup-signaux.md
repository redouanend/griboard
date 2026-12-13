# inge-sup-signaux : La transformée de Fourier, intuitivement — et le carré n'a que des harmoniques impaires

- **Énoncé** : la transformée de Fourier intuitivement, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (notion)
- **Niveau trouvé par le modèle** : master · longueur moyen
- **Statut** : valide

**Objectifs** : Idée intuitive : décomposer un signal en sinusoïdes ; Définition de la transformée de Fourier et de son spectre ; Coefficients de Fourier d'un signal périodique ; Le signal carré et son spectre ; Pourquoi seules les harmoniques impaires apparaissent (symétrie) ; Lecture du spectre et du décalage temps-fréquence

## Plan

1. L'idée : un signal est une somme de sinusoïdes (explain, 40 s)
2. Construire le carré harmonique par harmonique (explain, 50 s)
3. À toi : Construire le carré harmonique par harmonique (question, 45 s)
4. Pourquoi cette somme ne contient que des impaires (question, 45 s)
5. Le spectre : coefficient par fréquence (question, 45 s)
6. Symétrie : pourquoi les pairs s'annulent (question, 50 s)
7. À retenir (explain, 30 s)

## Étape 1 : L'idée : un signal est une somme de sinusoïdes

- « Imagine un son complexe, celui d'un instrument. Fourier affirme qu'il se décompose en sinusoïdes pures, chacune avec sa fréquence et son amplitude. »
  - titre d'étape : 1. L'idée : une somme de sinusoïdes
  - texte : **Idée clé :** tout signal périodique = somme de sinusoïdes.
  - figure fig_idee (560×388) : vide, remplie ensuite
  - dessin axes ax1 dans fig_idee ; étiquettes : t · s(t)
  - dessin curve c1 dans fig_idee ; courbes : y = sin(2*pi*x) sur [0.0, 4.0]
- « Une seule sinusoïde, c'est une note pure. Quand on en additionne plusieurs, on obtient un son plus riche. »
  - texte : Une note pure = une sinusoïde. Un son riche = plusieurs sinusoïdes additionnées.
- « Ce qui importe : chaque sinusoïde a une fréquence fixe. La transformée de Fourier range ces fréquences et leurs amplitudes. »
  - mark sur t_sum « plusieurs sinusoïdes additionnées »

## Étape 2 : Construire le carré harmonique par harmonique

- « Reprenons la figure. Je commence par la sinusoïde de base, la fondamentale, avec son amplitude propre au carré. »
  - titre d'étape : 2. Construire le carré harmonique par harmonique
  - dessin curve c_f1 dans fig_idee ; courbes : y = 4/pi*sin(2*pi*x) sur [0.0, 4.0]
- « J'ajoute la troisième harmonique, trois fois plus rapide et trois fois plus petite. La courbe commence à prendre une forme de créneau. »
  - dessin curve c_s2 dans fig_idee ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3) sur [0.0, 4.0]
- « Ensuite j'ajoute la cinquième harmonique, cinq fois plus rapide et cinq fois plus petite. Le créneau se précise. »
  - dessin curve c_s3 dans fig_idee ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3+sin(10*pi*x)/5) sur [0.0, 4.0]
- « Les marches deviennent nettes, avec un plateau en haut et un creux en bas. Plus on ajoute d'harmoniques, plus le carré ressemble au vrai carré. »
  - texte : **Idée clé :** plus on ajoute d'harmoniques, plus le créneau se précise.
  - mark sur t_harm « plus le créneau se précise »
- « Chaque sinusoïde ajoutée est une harmonique : un multiple entier de la fondamentale. Ce sont ces multiples qui comptent ici. »

Mot nouveau : **harmonique** : Sinusoïde dont la fréquence est un multiple entier de la fréquence de base.

## Étape 3 : À toi : Construire le carré harmonique par harmonique

- « Observe les trois sinusoïdes déjà ajoutées : la première, la troisième et la cinquième harmonique. »
- « Chaque nouvelle harmonique vient s'ajouter à la somme, avec une amplitude divisée par son rang. »

**Question** (predire) : Quelle harmonique faut-il ajouter ensuite pour continuer à affiner le créneau ?
  - 1. la 4e harmonique
  - 2. la 7e harmonique
  - 3. la 6e harmonique
- Réponse attendue : choix 2 : la 7e harmonique
- Indice 1 : Regarde les numéros déjà utilisés : 1, 3, 5. Quel est le suivant dans la même suite ?
- Solution :
  - « On pourrait penser à la sixième, en suivant les nombres pairs. Ce n'est pas le cas : la sixième ne sert à rien ici. »
    - texte : On pourrait penser à la 6e : on suit les nombres pairs.
    - strike : t_err
  - « Les numéros déjà pris sont impairs, donc la suite continue avec sept : sept fois la fondamentale, amplitude divisée par sept. »
    - formule : $$f_7 = 7 f_1 \quad \text{avec amplitude} \quad \dfrac{4}{7\pi}$$
    - box sur f_h7

## Étape 4 : Pourquoi cette somme ne contient que des impaires

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** la 7e harmonique
- « Regardons le carré : pendant une moitié de période il vaut plus A, pendant l'autre moitié il vaut moins A. »
  - titre d'étape : 3. Pourquoi cette somme ne contient que des impaires
  - formule : $$f(t) = A$$
  - formule : $$f(t) = -A \text{ sur la moitié suivante}$$
- « Décalons maintenant le signal d'une demi-période, et comparons la nouvelle courbe à l'ancienne, point par point. »
  - formule : $$f\left(t+\frac{T}{2}\right) = -\,f(t)$$
  - underline sur f_decal

Mot nouveau : **demi-période** : Moitié de la durée d'un cycle complet du signal.

**Question** (qcm) : Que devient le carré si on le décale d'une demi-période ?
  - 1. il se répète à l'identique
  - 2. il est seulement inversé
  - 3. il change de signe
- Réponse attendue : choix 3 : il change de signe
- Indice 1 : Compare la valeur à t et la valeur à t + T/2 : quelle est la relation entre elles ?
- Solution :
  - « On pourrait penser qu'il se répète à l'identique. Non : là où le carré valait plus A, il vaut maintenant moins A. »
    - texte : On pourrait penser : il se répète à l'identique.
    - strike : t_err3
  - « Le décalage d'une demi-période change donc le signe : le carré est opposé à lui-même, il change de signe. »
    - formule : $$f\left(t+\frac{T}{2}\right) = -f(t) \quad \text{donc il change de signe}$$
    - box sur f_ok3

## Étape 5 : Le spectre : coefficient par fréquence

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** il change de signe
- « Chaque harmonique impaire porte une amplitude, qui se calcule et se range dans une liste : c'est le spectre du carré. »
  - titre d'étape : 4. Le spectre : coefficient par fréquence
  - formule : $$b_1 = \frac{4A}{\pi},\quad b_3 = \frac{4A}{3\pi},\quad b_5 = \frac{4A}{5\pi}$$
- « On range ces amplitudes par fréquence : une raie par harmonique, et sa hauteur donne le coefficient. »
  - texte dans fig_idee : raies : 1, 3, 5, …
  - underline sur f_coef

Mot nouveau : **raie** : Trait qui marque une fréquence du signal, avec une hauteur égale à son amplitude.

**Question** (predire) : Quel est le coefficient de la 2e harmonique du carré ?
  - 1. 0
  - 2. 4A/(2π)
  - 3. 4A/π
- Réponse attendue : choix 1 : 0
- Indice 1 : Repense à la symétrie du carré vue juste avant : que devient-il après un décalage d'une demi-période ?
- Solution :
  - « On pourrait penser que la 2e harmonique a une amplitude comme les autres. Ce n'est pas le cas : le carré n'en contient aucune. »
    - texte : On pourrait penser : coefficient 4A/(2π).
    - strike : t_err4
  - « Le carré est opposé à lui-même après un demi-tour de période, donc ses harmoniques paires s'annulent : leur coefficient vaut zéro. »
    - formule : $$b_2 = 0$$
    - box sur f_ok4

## Étape 6 : Symétrie : pourquoi les pairs s'annulent

- « C'est bien ça : j'écris la réponse. »
  - formule : $$b_2 = 0$$
- « Revenons au décalage : le carré change de signe après une demi-période. Reste à voir ce qui arrive aux harmoniques paires. »
  - titre d'étape : 5. Symétrie : pourquoi les pairs s'annulent
  - texte : **Rappel :** $f(t+\frac{T}{2}) = -f(t)$ pour le carré.
- « Une harmonique paire fait deux oscillations dans une période T. Après une demi-période, elle revient donc exactement à sa valeur de départ. »
  - formule : $$\sin\left(\frac{4\pi t}{T}\right)\ \text{se répète après}\ \frac{T}{2}$$
- « Je mets côte à côte le comportement du carré et celui d'une harmonique paire, pour les comparer. »
  - formule : $$\text{carré : } f(t+\tfrac{T}{2}) = -f(t)$$
  - formule : $$\text{paire : } g(t+\tfrac{T}{2}) = g(t)$$
  - underline sur f_compare_c
  - underline sur f_compare_p

**Question** (methode) : Pour montrer que la 2e harmonique est nulle, que faut-il faire ?
  - 1. regarder seulement la fondamentale
  - 2. comparer le signal décalé d'une demi-période au signal de départ
  - 3. calculer une seule valeur de f(t)
- Réponse attendue : choix 2 : comparer le signal décalé d'une demi-période au signal de départ
- Indice 1 : Le carré change de signe, l'harmonique paire ne change pas. Quelle comparaison met ces deux faits face à face ?
- Solution :
  - « On pourrait penser qu'il suffit de regarder la fondamentale. Non : une seule sinusoïde ne dit rien sur les paires du carré. »
    - texte : On pourrait penser : regarder seulement la fondamentale.
    - strike : t_err5
  - « Il faut comparer f(t + T/2) à f(t) : si le signal est opposé à lui-même, le coefficient pair doit s'annuler. »
    - formule : $$f\left(t+\tfrac{T}{2}\right)=-f(t)\ \Rightarrow\ b_{\text{pair}}=0$$
    - box sur f_ok5

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** comparer le signal décalé d'une demi-période au signal de départ
- « Retenons la méthode en quatre temps, utile pour tout signal périodique. »
  - titre d'étape : 6. À retenir
  - liste : Décomposer le signal en sinusoïdes harmoniques de la fondamentale. ; Repérer une symétrie, comme le décalage d'une demi-période. ; Annuler les coefficients dont la symétrie impose la nullité. ; Lire le spectre : une raie par harmonique restante, de hauteur son coefficient.
- « La symétrie du signal décide quelles harmoniques restent. Pour le carré, seules les impaires survivent. »
  - mark sur l_ret « dont la symétrie impose la nullité »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[2].do[0].text: 'chaque sinusoïde a une fréquence fixe' is not in the text (bold marks ** left out, spaces as written) ('t_sum')
- s3 · suite · invalide : column beats[0]: 'f_carre' is 230 px too wide for the text column (624 px)
- s5 · suite · invalide : column beats[2]: 'f_compare' is 281 px too wide for the text column (624 px)
- s6 · suite · invalide : schema: steps[6]{s6}.beats[1].do[0].text: 'seules les impaires survivent' is not in the text (bold marks ** left out, spaces as written) ('l_ret')

Retiré par le code :

- s2_a : 't_suite' left out

- Appels : 11, réparations : 4, escalades : 0
- Durée prévue : 5.1 min (plan), ≈ 4.4 min à la voix
- Coût : 0.0167 $
- Rythme et étiquettes : plan of 5.1 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 8 of 11 gestures aim at what the same beat just wrote ; objet: step `s2_a` takes `fig_idee` up by no new drawing (`in`) ; reponse_avant: answer already on the board before s2_a (t_harm)
