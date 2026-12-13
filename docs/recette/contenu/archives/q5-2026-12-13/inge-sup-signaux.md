# inge-sup-signaux : La transformée de Fourier, intuitivement — et le carré n'a que des harmoniques impaires

- **Énoncé** : la transformée de Fourier intuitivement, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (notion)
- **Niveau trouvé par le modèle** : master · longueur moyen
- **Statut** : valide

**Objectifs** : L'idée : décomposer un signal en sinusoïdes pures ; Le calcul de la transformée et sa lecture (spectre, amplitude, phase) ; Les symétries utiles (parité, périodicité) ; Pourquoi un signal carré n'a que des harmoniques impaires

## Plan

1. Une recette sonore (explain, 40 s)
2. Le carré, harmonique par harmonique (explain, 50 s)
3. À toi : Le carré, harmonique par harmonique (question, 45 s)
4. Quelles harmoniques restent ? (question, 40 s)
5. Pourquoi seulement les impaires (question, 50 s)
6. Lire un spectre (question, 40 s)
7. À retenir (explain, 25 s)

## Étape 1 : Une recette sonore

- « Imagine un accord de piano : on entend une seule note, mais elle est faite de plusieurs sinusoïdes superposées. La transformée de Fourier fait l'opération inverse : elle retrouve les ingrédients purs. »
  - titre d'étape : 1. Une recette sonore
  - texte : **Idée :** un signal = une somme de sinusoïdes pures.
  - figure fond (560×368) : vide, remplie ensuite
  - dessin axes ax dans fond ; étiquettes : t · s(t)
  - dessin curve sig dans fond ; courbes : y = sin(2*pi*x) + 0.5*sin(4*pi*x) sur [0.0, 4.0]
- « Ici la courbe, la somme d'une note fondamentale et de son octave, à demi-amplitude. Le spectre est la liste de ces ingrédients : une fréquence, une amplitude. »
  - texte : **Autrement dit :** on lit le signal en fréquences, pas en temps.
  - circle sur t_spec « fréquences »

## Étape 2 : Le carré, harmonique par harmonique

- « Prenons un signal carré, qui saute entre plus un et moins un. Une seule sinusoïde n'arrive pas à faire un saut aussi net. »
  - titre d'étape : 2. Le carré, harmonique par harmonique
  - texte : **Signal carré :** valeur $+1$ puis $-1$, sans transition.
  - dessin curve h1 dans fond ; courbes : y = 4/pi*sin(2*pi*x) sur [0.0, 4.0]
- « Ajoutons l'harmonique de rang trois : fréquence trois fois plus haute, amplitude un tiers. La courbe commence à se redresser. »
  - dessin curve s2c dans fond ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3) sur [0.0, 4.0]
  - texte : Fondamentale + harmonique 3.
- « Avec les harmoniques un, trois et cinq, le sommet devient presque plat, et les flancs deviennent presque verticaux. »
  - dessin curve carre dans fond ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3+sin(10*pi*x)/5) sur [0.0, 4.0]
  - underline sur t_h3 « harmonique 3 »
- « Le carré parfait demande une infinité d'harmoniques impaires : c'est le sujet de la suite. »
  - texte : **Carré parfait :** une infinité d'harmoniques impaires.
  - mark sur t_fin « une infinité d'harmoniques impaires »

Mot nouveau : **harmonique** : Sinusoïde dont la fréquence est un multiple entier de la fréquence de base.

## Étape 3 : À toi : Le carré, harmonique par harmonique

- « Reprenons le carré avec les harmoniques un, trois et cinq. Je trace en pointillés une autre version, où j'ajoute aussi l'harmonique de rang deux. »
  - dessin curve h2_test dans fond ; courbes : y = 4/pi*(sin(2*pi*x)+sin(4*pi*x)/2+sin(6*pi*x)/3+sin(10*pi*x)/5) sur [0.0, 4.0]
  - texte : Pointillés : ajout de l'harmonique 2.
- « Rappel utile : le carré a une propriété de symétrie. Décalé d'une demi-période, il devient exactement son opposé. »
  - underline sur t_h2 « harmonique 2 »

**Question** (predire) : Ajouter l'harmonique de rang 2 rapproche-t-il la courbe du carré ?
  - 1. elle se rapproche du carré
  - 2. elle s'en écarte
  - 3. elle ne change pas
- Réponse attendue : choix 2 : elle s'en écarte
- Indice 1 : Pense à la symétrie : le carré devient son opposé après une demi-période.
- Solution :
  - « On pourrait penser que l'harmonique 2 aide, puisqu'elle ajoute encore des ingrédients. Ce n'est pas le cas. »
    - strike : t_h2
    - texte : Non : elle s'en écarte, la symétrie du carré disparaît.
    - box sur t_non

## Étape 4 : Quelles harmoniques restent ?

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** elle s'en écarte
- « Le carré est construit avec les harmoniques de rang un, trois et cinq, et l'harmonique deux l'éloigne du carré. »
  - texte : Rangs testés : 1, 2, 3, 5.
  - circle sur t_rangs
- « Regarde les rangs qui ont fait le carré, et ceux qui l'ont abîmé. »
  - underline sur t_rangs « Rangs testés »

**Question** (qcm) : Quels rangs d'harmoniques gardent-ils le carré ?
  - 1. tous les rangs
  - 2. seulement les rangs impairs
  - 3. seulement les rangs pairs
- Réponse attendue : choix 2 : seulement les rangs impairs
- Indice 1 : Compare les rangs qui ont rapproché la courbe du carré avec celui qui l'a éloignée.
- Solution :
  - « On pourrait penser à tous les rangs, puisque chaque ajout semble enrichir la somme. Ce n'est pas vrai : le rang deux a éloigné la courbe. »
    - texte : Erreur : tous les rangs.
    - strike : t_err
    - texte : Bon choix : seulement les rangs impairs, 1, 3, 5…
    - box sur t_ok

## Étape 5 : Pourquoi seulement les impaires

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** seulement les rangs impairs
- « Reprenons le carré : il change de signe après une demi-période. Je marque ce décalage sur la figure. »
  - dessin dimension dem dans fond
  - texte dans fond : 0,5
  - texte : Une demi-période vaut ici 0,5.
- « Une sinusoïde de rang deux fait deux oscillations par période du carré. Sa forme se répète donc plus vite. »
  - underline sur t_demi « demi-période »
- « Un décalage de 0,5 ajoute π à l'angle de la sinusoïde de rang deux, car deux fois π vaut une période complète. »
  - formule : $$\sin\big(4\pi(x+0{,}5)\big) = \sin(4\pi x + 2\pi) = \sin(4\pi x)$$
  - underline sur f_dec

Mot nouveau : **demi-période** : Moitié de la durée d'un motif qui se répète.

**Question** (predire) : Décalée d'une demi-période, l'harmonique de rang 2 devient…
  - 1. son opposé
  - 2. elle-même, inchangée
  - 3. nulle
- Réponse attendue : choix 2 : elle-même, inchangée
- Indice 1 : Calcule l'angle : ajouter 2π à un sinus ne change rien.
- Solution :
  - « On pourrait penser à son opposé, comme pour le carré. Mais le calcul montre que le signe ne change pas. »
    - texte : Erreur : son opposé.
    - strike : t_err2
    - texte : Bon choix : elle-même, inchangée.
    - box sur t_ok2

## Étape 6 : Lire un spectre

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** elle-même, inchangée
- « Rappelle-toi la règle des amplitudes : l'harmonique de rang n a pour amplitude quatre sur n fois pi. »
  - formule : $$A_n = \frac{4}{n\pi}$$
  - underline sur f_regle
- « Ce sont les amplitudes du spectre : une barre par rang impair, de hauteur décroissante. »
  - texte : **Spectre :** une barre par rang impair, hauteur $A_n$.
  - mark sur t_spectre « hauteur $A_n$ »

**Question** (calcul) : Quelle est l'amplitude de l'harmonique de rang 3 du carré ?
- Réponse attendue : 0.42 (± 0.01), calcul : `4/(3*pi)`
- Indice 1 : Remplace n par 3 dans la formule affichée.
- Solution :
  - « On pourrait penser à quatre sur pi, l'amplitude de la fondamentale. Ce n'est pas le rang 3, il faut diviser par trois pi. »
    - texte : Erreur : 4/π, soit environ 1,27.
    - strike : t_err3
    - formule : $$A_3 = \frac{4}{3\pi} \approx 0{,}42$$
    - box sur f_ok3

## Étape 7 : À retenir

- « Du premier coup ! J'écris le résultat. »
  - formule : $$A_3 = \frac{4}{3\pi} \approx 0{,}42$$
- « Pour retenir la méthode, voici les étapes à refaire sur un autre signal périodique. Elles reprennent tout ce qu'on vient de voir. »
  - titre d'étape : 6. À retenir
  - liste : Repérer la période, donc la fréquence de base. ; Garder les multiples entiers de cette fréquence : 1, 2, 3… ; Pour un carré, ne garder que les rangs impairs. ; Calculer l'amplitude de chaque rang : 4 sur n·π.
- « D'abord, repère la période : elle fixe la fréquence de base, et les autres fréquences en sont des multiples entiers. »
  - underline sur l_ret « la fréquence de base »
- « Ensuite, vérifie la forme : plus tu ajoutes de rangs impairs, plus la courbe se rapproche du carré. »
  - texte : Erreur : garder tous les rangs.
  - mark sur l_ret « Pour un carré, ne garder que les rangs impairs. »
- « Le rang pair décale la symétrie et éloigne la courbe : c'est pour cela qu'on l'écarte. »
  - strike : t_err_fin

## Contrôles et coût

Refus et réparations :

- s3 · suite · invalide : schema: steps[3]{s3}.beats[0].do[1].text: '1, 3, 5' is not in the text (bold marks ** left out, spaces as written) ('t_rangs')

- Appels : 8, réparations : 1, escalades : 0
- Durée prévue : 4.8 min (plan), ≈ 3.9 min à la voix
- Coût : 0.0135 $
- Rythme et étiquettes : plan of 4.8 min (target 3 to 4 min) ; steps with fewer than 3 (2 for the first) or more than 6 beats: ['s2_a']
- Usage du tableau (signalé) : geste: 10 of 16 gestures aim at what the same beat just wrote
