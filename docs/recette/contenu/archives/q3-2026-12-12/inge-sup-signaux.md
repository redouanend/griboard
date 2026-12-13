# inge-sup-signaux : La transformée de Fourier, intuitivement

- **Énoncé** : la transformée de Fourier intuitivement, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (notion)
- **Niveau trouvé par le modèle** : – · longueur long
- **Statut** : valide

**Objectifs** : Décomposer un signal en sinusoïdes ; Comprendre le spectre d'un signal périodique ; Expliquer les harmoniques impaires du carré ; Définir la transformée de Fourier ; Connaître quelques propriétés utiles

## Plan

1. Un signal comme somme de sinusoïdes (explain, 40 s)
2. Le signal carré et ses harmoniques (explain, 50 s)
3. Pourquoi seulement les impairs ? (question, 45 s)
4. Le spectre : ce qu'on lit (question, 40 s)
5. La transformée, idée générale (question, 45 s)
6. Propriétés utiles (question, 40 s)
7. À retenir (explain, 30 s)

## Étape 1 : Un signal comme somme de sinusoïdes

- « Un son n'est pas une seule note : c'est souvent un mélange de sinusoïdes. Fourier a eu l'idée de dire que presque tout signal se décompose ainsi. »
  - titre d'étape : 1. Un signal comme somme de sinusoïdes
  - texte : Idée : **un signal = une somme de sinusoïdes**.
  - figure fig1 (571×388) : vide, remplie ensuite
  - dessin axes ax1 dans fig1 ; étiquettes : t · s(t)
  - dessin curve c1 dans fig1 ; courbes : y = sin(2*pi*x) sur [0.0, 4.0]
- « Prenons une sinusoïde simple, de fréquence un hertz. Elle oscille régulièrement, sans rien de plus. »
  - texte : f = 1 Hz
- « Ajoutons-lui une seconde sinusoïde, trois fois plus rapide et plus petite. Le signal résultant n'est plus une simple oscillation. »
  - dessin curve c2 dans fig1 ; courbes : y = 0.4*sin(6*pi*x) sur [0.0, 4.0]
  - dessin curve c3 dans fig1 ; courbes : y = sin(2*pi*x)+0.4*sin(6*pi*x) sur [0.0, 4.0]
- « Fourier affirme qu'à l'inverse, on peut retrouver les sinusoïdes qui composent un signal donné. C'est le sens de « analyser » un signal. »
  - mark sur t_idee « somme de sinusoïdes »

## Étape 2 : Le signal carré et ses harmoniques

- « Passons à un signal bien différent : le signal carré, qui saute brusquement entre deux valeurs. Peut-on le fabriquer avec des sinusoïdes ? »
  - titre d'étape : 2. Le signal carré et ses harmoniques
  - texte : Signal carré : il passe **brusquement** de +1 à −1.
  - dessin curve sq dans fig1 ; courbes : y = sign(sin(2*pi*x)) sur [0.0, 4.0]
- « Commençons par la sinusoïde de base, à un hertz, affectée du coefficient quatre sur pi. Elle donne déjà la grande forme du carré. »
  - erase : c1, c2, c3
  - dessin curve h1 dans fig1 ; courbes : y = 4/pi*sin(2*pi*x) sur [0.0, 4.0]
  - mark sur t_carre « brusquement »
- « Ajoutons l'harmonique trois : une sinusoïde trois fois plus rapide, avec une amplitude trois fois plus petite. Les sommets se redressent. »
  - dessin curve h3 dans fig1 ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3) sur [0.0, 4.0]
- « Ajoutons ensuite l'harmonique cinq. Le sommet devient plus plat, et les bords plus raides : on se rapproche nettement du carré. »
  - dessin curve h5 dans fig1 ; courbes : y = 4/pi*(sin(2*pi*x)+sin(6*pi*x)/3+sin(10*pi*x)/5) sur [0.0, 4.0]
- « En continuant ainsi, on s'approche du carré, avec de petits dépassements près des sauts. Les harmoniques ajoutées sont les multiples impairs de la fréquence de base. »
  - circle sur t_carre « carré »
  - underline sur h5

Mot nouveau : **harmonique** : Sinusoïde dont la fréquence est un multiple entier de la fréquence de base.

## Étape 3 : Pourquoi seulement les impairs ?

- « Reprenons la forme du carré. Sur chaque demi-période, il reste à une valeur, puis change de signe. »
  - titre d'étape : 3. Pourquoi seulement les impairs ?
  - texte : Sur la deuxième moitié, le carré vaut l'**opposé** de la première.
  - mark sur t_sym « l'opposé de la première »
- « Une harmonique paire, comme la deuxième, fait deux bosses sur une période entière. Elle ne change pas de signe au bon endroit pour imiter ce carré. »
  - dessin curve h2_ghost dans fig1 ; courbes : y = sin(4*pi*x) sur [0.0, 4.0]
- « Donc tu vois quelles harmoniques le carré peut garder. Observe bien la courbe déjà tracée avant de répondre. »
  - circle sur h5

**Question** (predire) : Quelles harmoniques le signal carré contient-il ?
  - 1. 2, 4, 6… (paires)
  - 2. 3, 5, 7… (impaires)
  - 3. toutes : 2, 3, 4…
- Réponse attendue : choix 2 : 3, 5, 7… (impaires)
- Indice 1 : Regarde la moitié de la période : que devient le signal après le saut ?
- Solution :
  - « On pourrait penser que toutes les harmoniques servent, car on en a ajouté plusieurs. Ce n'est pas le cas : une harmonique paire n'a pas la bonne symétrie. »
    - strike : t_sym
    - texte : Réponse : les harmoniques **impaires** 3, 5, 7…
    - mark sur t_ok « impaires »

## Étape 4 : Le spectre : ce qu'on lit

- « C'est bien ça : j'écris la réponse. »
  - texte : Réponse : les harmoniques **impaires** 3, 5, 7…
- « Le spectre se lit comme un diagramme en barres : à chaque harmonique, on note son amplitude. Plus le trait est haut, plus l'harmonique pèse dans le signal. »
  - titre d'étape : 4. Le spectre : ce qu'on lit
  - texte : Spectre : **amplitude** de chaque harmonique impaire.
  - figure fig2 (577×408) : vide, remplie ensuite
  - dessin axes ax2 dans fig2 ; étiquettes : fréquence (Hz) · amplitude
  - dessin line b1 dans fig2
  - dessin line b3 dans fig2
- « La fondamentale, à un hertz, a pour amplitude quatre sur pi, soit environ un virgule vingt-sept. L'harmonique trois, elle, a une amplitude trois fois plus petite. »
  - texte : 4/π ≈ 1,27
  - texte : 4/(3π) ≈ 0,42
- « Donc pour l'harmonique de rang n, l'amplitude vaut quatre sur n pi. Le trait se raccourcit à mesure que le rang augmente. »
  - mark sur t_spec « amplitude »

**Question** (calcul) : Amplitude de l'harmonique 5 du carré, arrondie à 0,01 ?
- Réponse attendue : 0.25 (± 0.01), calcul : `4/(5*pi)`
- Indice 1 : Utilise la règle : amplitude = 4 / (n π), avec n = 5.
- Solution :
  - « On pourrait penser que l'amplitude reste de 1,27 pour toutes les harmoniques. Ce n'est pas le cas : elle se divise par le rang. »
    - texte : Faux : amplitude 1,27 pour toutes.
    - strike : t_faux
    - formule : $$A_5 = \frac{4}{5\pi} \approx 0{,}25$$
    - box sur f_h5

## Étape 5 : La transformée, idée générale

- « C'est bien ça : j'écris le résultat. »
  - formule : $$A_5 = \frac{4}{5\pi} \approx 0{,}25$$
- « Jusqu'ici, le signal carré se répète à intervalles réguliers. Ses harmoniques tombent sur des fréquences précises, espacées d'un pas régulier. »
  - titre d'étape : 5. La transformée, idée générale
  - texte : Signal **périodique** : il se répète à intervalles réguliers.
  - mark sur t_per « se répète »
- « Que se passe-t-il pour un signal qui n'est joué qu'une seule fois, sans jamais revenir ? Il n'a plus de fréquence de base. »
  - texte : Signal **non périodique** : un seul coup, jamais répété.
- « La transformée de Fourier généralise la décomposition : au lieu de raies espacées, elle donne une fonction continue de la fréquence. »
  - circle sur t_impulse « non périodique »

**Question** (predire) : Un signal joué une seule fois, sans répétition, a-t-il un spectre en raies comme le carré ?
  - 1. oui, des raies
  - 2. non, spectre continu
  - 3. aucun spectre
- Réponse attendue : choix 2 : non, spectre continu
- Indice 1 : Repense à la fréquence de base : un signal qui ne se répète jamais en a-t-il une ?
- Solution :
  - « On pourrait penser qu'il garde des raies, puisqu'on décompose toujours en sinusoïdes. Ce n'est pas le cas : sans fréquence de base, les raies se resserrent jusqu'à former une courbe continue. »
    - strike : t_per
    - texte : Réponse : un spectre **continu**, sans raies.
    - box sur t_ok5

## Étape 6 : Propriétés utiles

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** non, spectre continu
- « Une propriété utile : décaler un signal dans le temps, c'est retarder chacune de ses sinusoïdes d'un même délai. »
  - titre d'étape : 6. Propriétés utiles
  - texte : Décalage : signal retardé de $\tau$, noté $s(t-\tau)$.
  - mark sur t_decal « retardé »
- « Une sinusoïde retardée garde sa forme et sa fréquence. Seul son point de départ dans le temps change. »
  - texte : Retard : forme et fréquence inchangées.
  - underline sur t_rappel « forme et fréquence »
- « Compare donc le spectre du signal décalé avec celui du signal de départ. »
  - circle sur t_decal « Décalage »

**Question** (qcm) : Si on décale le signal carré dans le temps, que devient son spectre ?
  - 1. les amplitudes changent
  - 2. seule la phase change
  - 3. il disparaît
- Réponse attendue : choix 2 : seule la phase change
- Indice 1 : Une sinusoïde retardée a-t-elle une fréquence et une forme différentes ?
- Solution :
  - « On pourrait penser que les amplitudes changent, puisque le signal a bougé. Ce n'est pas le cas : le retard ne modifie ni la forme ni la fréquence de chaque sinusoïde. »
    - texte : Faux : les amplitudes changent.
    - strike : t_faux6
    - texte : Réponse : seule la **phase** change, les amplitudes restent les mêmes.
    - box sur t_ok6

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** seule la phase change
- « Voici la méthode à retenir pour analyser un signal. Elle tient en quelques gestes simples, à reprendre dans cet ordre. »
  - titre d'étape : 7. À retenir
  - liste : Le signal se répète-t-il ? Si oui, il a une fréquence de base. ; Décompose-le en harmoniques, des fréquences multiples de cette base. ; Repère les symétries : elles décident quelles harmoniques restent. ; Lis le spectre : une barre par harmonique, sa hauteur donne l'amplitude.
- « Pour le carré, la symétrie se lit sur une demi-période : le signal change de signe, donc seules les harmoniques impaires restent. »
  - texte : Carré : seules les harmoniques **impaires** survivent.
  - mark sur t_sym_ret « impaires »
- « Si le signal ne se répète jamais, il n'a plus de fréquence de base. Son spectre devient continu, et c'est la transformée de Fourier qui le décrit. »
  - texte : Non périodique : spectre **continu**, par la transformée.
  - underline sur t_ret_fin « spectre continu »

## Contrôles et coût

Refus et réparations :

- s2 · suite · invalide : schema: steps[1]{s2}.beats[4].do[0].text: 'harmoniques' is not in the text (bold marks ** left out, spaces as written) ('t_carre')
- s3 · suite · invalide : schema: steps[2]{s3}.beats[2].do[0].text: `text` picks a piece of a text or a list, not of a curve
- s4 · suite · invalide : schema: steps[3]{s4}.question.solution[0].do[0].ids[0]: strike crosses out texts, not a line
- s4 · s4:reprise_1_partielle · invalide : question: question_rule: step `s4` (calcul): `ask` is one short sentence (200 characters at most)

Retiré par le code :

- s5 : 'spec_cont' left out

- Appels : 11, réparations : 4, escalades : 0
- Durée prévue : 4.8 min (plan), ≈ 5.1 min à la voix
- Coût : 0.0162 $
- Usage du tableau (signalé) : geste: 10 of 18 gestures aim at what the same beat just wrote
