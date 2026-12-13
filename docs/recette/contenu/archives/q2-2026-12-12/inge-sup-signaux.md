# inge-sup-signaux : La transformée de Fourier, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires

- **Énoncé** : la transformée de Fourier intuitivement, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (notion)
- **Niveau trouvé par le modèle** : master · longueur long
- **Statut** : valide

**Objectifs** : Idée intuitive : décomposer un signal en sinusoïdes ; Définition de la transformée de Fourier et de son spectre ; Propriétés utiles : linéarité, dérivation, décalage ; Signal carré : série de Fourier et harmoniques ; Pourquoi seules les harmoniques impaires subsistent ; À retenir pour un signal périodique

## Plan

1. Un signal, plusieurs sinusoïdes (explain, 40 s)
2. Prédire : quelles fréquences ? (question, 30 s)
3. La transformée et son spectre (question, 50 s)
4. Le signal carré (question, 50 s)
5. Pourquoi les harmoniques impaires (question, 40 s)
6. Le lien avec la symétrie (question, 45 s)
7. À retenir (explain, 25 s)

## Étape 1 : Un signal, plusieurs sinusoïdes

- « Un signal, c'est une grandeur qui varie dans le temps : une tension, un son, une vibration. La transformée de Fourier répond à une question simple : de quelles sinusoïdes pures ce signal est-il fait ? »
  - titre d'étape : 1. Un signal, plusieurs sinusoïdes
  - texte : Idée : tout signal périodique est une **somme de sinusoïdes** pures.
  - figure f_sin (560×368) : vide, remplie ensuite
  - dessin axes ax1 dans f_sin ; étiquettes : t · s(t)
  - dessin curve c1 dans f_sin ; courbes : y = sin(2 * pi * x) sur [0.0, 4.0]
- « Une sinusoïde pure a une seule fréquence. En additionner plusieurs, de fréquences et d'amplitudes différentes, donne des formes compliquées. Fourier affirme qu'on peut faire l'inverse : décomposer. »
  - texte : Somme de sinusoïdes : fréquence $f$, amplitude $A$ pour chaque composante.
  - mark sur t_somme « Somme de sinusoïdes »
- « Le spectre est la liste de ces composantes : pour chaque fréquence, son amplitude. Il répond donc à la question « quelles fréquences, et avec quelle force ? ». »
  - texte : **Spectre** : pour chaque fréquence, l'amplitude de la composante.

Mot nouveau : **fréquence** : nombre de cycles du signal par seconde, en hertz.

## Étape 2 : Prédire : quelles fréquences ?

- « Reprenons la sinusoïde pure de tout à l'heure. Ajoutons maintenant deux sinusoïdes : l'une fait un cycle par seconde, l'autre en fait deux. »
  - titre d'étape : 2. Prédire : quelles fréquences ?
  - texte : Signal : une sinusoïde à **1 Hz** plus une sinusoïde à **2 Hz**.
- « On additionne les deux signaux point par point, à chaque instant. Le résultat a une forme plus compliquée que chacune des deux. »
  - texte : Somme point par point : $s(t) = s_1(t) + s_2(t)$.
  - mark sur t_rule « Somme point par point »
- « Tu as toutes les données sous les yeux : les deux fréquences et la somme. À toi de jouer. »

**Question** (predire) : Quelles fréquences le spectre de ce signal contient-il ?
  - 1. 1 Hz et 2 Hz
  - 2. 1,5 Hz seulement
  - 3. 3 Hz seulement
- Réponse attendue : choix 1 : 1 Hz et 2 Hz
- Indice 1 : Le spectre garde chaque sinusoïde ajoutée avec sa propre fréquence.
- Solution :
  - « On pourrait penser à une fréquence moyenne, 1,5 Hz, mais le spectre ne mélange pas les fréquences. Il garde chaque sinusoïde à sa place. »
    - texte : Erreur : une fréquence moyenne de 1,5 Hz
    - circle sur t_err
  - « Les deux fréquences sont bien là, 1 Hz et 2 Hz, chacune avec sa propre amplitude. »
    - formule : $$f = 1\ \text{Hz}\ \text{et}\ f = 2\ \text{Hz}$$
    - box sur f_freq

## Étape 3 : La transformée et son spectre

- « C'est bien ça : j'écris la réponse. »
  - formule : $$f = 1\ \text{Hz}\ \text{et}\ f = 2\ \text{Hz}$$
- « La transformée de Fourier fait ce tri pour nous : elle range le signal par fréquences et donne le spectre. »
  - titre d'étape : 3. La transformée et son spectre
  - texte : Transformée : signal → **spectre** (fréquence et amplitude).
- « Chaque raie se place à la fréquence de sa sinusoïde, et sa hauteur donne son amplitude. Ici, les deux raies ont la même hauteur. »
  - figure f_spec (577×348) : vide, remplie ensuite
  - dessin axes ax2 dans f_spec ; étiquettes : f (Hz) · A
  - dessin line raie1 dans f_spec
  - dessin line raie2 dans f_spec
- « Une raie porte donc deux nombres : sa place, la fréquence, et sa hauteur, l'amplitude. »
  - mark sur t_tf « amplitude »
- « Prenons maintenant une sinusoïde d'amplitude trois, dont la période vaut zéro virgule deux seconde. »
  - texte : Sinusoïde : amplitude **3**, période **0,2 s**.
- « Tu connais la période et l'amplitude. À toi de jouer. »

Mot nouveau : **période** : durée d'un cycle complet, en secondes.

**Question** (calcul) : Quelle est la fréquence de cette sinusoïde, en hertz ?
- Réponse attendue : 5 Hz (± 0), calcul : `1 / 0.2`
- Indice 1 : La fréquence est l'inverse de la période.
- Solution :
  - « On pourrait penser à zéro virgule deux hertz, parce que zéro virgule deux est le nombre donné. Mais zéro virgule deux seconde est la période, pas la fréquence. »
    - texte : Erreur : 0,2 Hz (c'est la période)
    - circle sur t_err2
  - « La fréquence est l'inverse de la période : le signal fait cinq cycles par seconde. »
    - formule : $$f = \frac{1}{T} = \frac{1}{0{,}2} = 5\ \text{Hz}$$
    - box sur f_res

## Étape 4 : Le signal carré

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 5 Hz
- « Passons au signal carré : il vaut plus un, puis moins un, en alternance. Il est périodique, donc on peut lui aussi le décomposer en sinusoïdes. »
  - titre d'étape : 4. Le signal carré
  - texte : Signal carré : valeurs **+1** et **−1** en alternance.
- « Sa fréquence de base, la fondamentale, vaut un hertz. Les autres composantes sont des multiples entiers de cette fondamentale : on les appelle des harmoniques. »
  - texte : Fondamentale : **1 Hz**. Harmoniques : multiples entiers de 1 Hz.
- « Toutes les harmoniques ne sont pas forcément présentes. Regarde bien quels multiples apparaissent dans la décomposition. »
  - mark sur t_fond « Harmoniques »
- « Tu as la fondamentale et la règle des multiples sous les yeux. À toi de jouer. »

**Question** (predire) : Quelles harmoniques le spectre du signal carré contient-il ?
  - 1. toutes les harmoniques
  - 2. 3, 5, 7 Hz seulement
  - 3. 2, 4, 6 Hz seulement
- Réponse attendue : choix 2 : 3, 5, 7 Hz seulement
- Indice 1 : Pense aux multiples de 1 Hz : lesquels gardent-ils un nombre impair ?
- Solution :
  - « On pourrait penser à toutes les harmoniques, parce que la décomposition ajoute beaucoup de sinusoïdes. Mais certaines amplitudes sont nulles, donc ces fréquences disparaissent. »
    - texte : Erreur : toutes les harmoniques présentes
    - circle sur t_err3
  - « Ce sont les harmoniques impaires : trois, cinq et sept hertz, les multiples impairs de la fondamentale. »
    - formule : $$f = 3,\ 5,\ 7\ \text{Hz}$$
    - box sur f_imp

## Étape 5 : Pourquoi les harmoniques impaires

- « C'est bien ça : j'écris la réponse. »
  - formule : $$f = 3,\ 5,\ 7\ \text{Hz}$$
- « Pourquoi seules les harmoniques impaires restent-elles ? La réponse tient à une symétrie du signal carré, qu'on peut lire directement sur la courbe. »
  - titre d'étape : 5. Pourquoi les harmoniques impaires
  - texte : Symétrie à étudier : le signal **décalé d'une demi-période**.
- « Un décalage d'une demi-période, c'est avancer la courbe de la moitié de son cycle. On garde la même forme, mais on la regarde à un autre moment. »
  - texte : Demi-période : $\frac{T}{2}$, la moitié d'un cycle.
  - mark sur t_demi « Demi-période »
- « Compare le signal décalé à celui de départ, valeur par valeur. Tu connais déjà ses deux niveaux, plus un et moins un. »
  - texte : Compare $s(t + \frac{T}{2})$ avec $s(t)$, instant par instant.
- « Tu as sous les yeux le décalage et les deux niveaux du carré. À toi de jouer. »

**Question** (qcm) : Après un décalage d'une demi-période, le signal carré est…
  - 1. identique à lui-même
  - 2. opposé à lui-même
  - 3. nul
- Réponse attendue : choix 2 : opposé à lui-même
- Indice 1 : Regarde ce qui se passe quand le +1 tombe sur le moment où le signal vaut −1.
- Solution :
  - « On pourrait penser qu'il est identique, parce que le signal se répète. Mais la première moitié vaut plus un et la seconde moins un : le décalage inverse les valeurs. »
    - texte : Erreur : signal identique
    - circle sur t_err4
  - « Le signal est opposé à lui-même : il change de signe au décalage d'une demi-période, ce qui donne la relation ci-dessous. »
    - formule : $$s\left(t+\tfrac{T}{2}\right) = -\,s(t)$$
    - box sur f_sym

## Étape 6 : Le lien avec la symétrie

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** opposé à lui-même
- « Reprenons la symétrie : le signal est opposé à lui-même après une demi-période. Chaque composante sinusoïdale doit suivre cette règle. »
  - titre d'étape : 6. Le lien avec la symétrie
  - texte : Règle : $s(t+\frac{T}{2}) = -s(t)$ pour tout signal carré.
- « Une sinusoïde de fréquence 1 Hz change de signe après une demi-période. Une sinusoïde de 3 Hz change aussi de signe, car elle fait trois demi-cycles. »
  - texte : Composantes à 1 Hz et 3 Hz : elles changent de signe.
  - mark sur t_impair « changent de signe »
- « Le signal total doit donc être égal à l'opposé de lui-même. Une composante qui reste identique à elle-même ne peut pas satisfaire cette règle, sauf si elle est nulle. »
  - texte : Composante identique après T/2 : elle doit être **nulle**.
- « Tu as la règle et les composantes impaires sous les yeux. À toi de jouer. »

**Question** (calcul) : Pour que la règle soit vraie, quelle amplitude doit avoir la composante à 2 Hz ?
- Réponse attendue : 0 (± 0), calcul : `0`
- Indice 1 : Une composante à 2 Hz fait deux cycles par seconde : compare-la à sa valeur opposée.
- Solution :
  - « On pourrait penser qu'elle peut garder son amplitude, parce que le 2 Hz existe dans le spectre. Mais si elle restait identique, le signal ne changerait pas de signe. »
    - texte : Erreur : amplitude non nulle à 2 Hz
    - circle sur t_err5
  - « Seule une amplitude nulle vérifie la règle : les harmoniques de rang pair disparaissent. »
    - formule : $$A_{2} = 0$$
    - box sur f_pair

## Étape 7 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0
- « Retiens l'essentiel : la transformée de Fourier décompose un signal en sinusoïdes, et le spectre donne, pour chaque fréquence, son amplitude. »
  - titre d'étape : 7. À retenir
  - texte : **Fourier** : signal = somme de sinusoïdes. **Spectre** : fréquence et amplitude de chacune.
  - mark sur t_ret1 « Spectre »
- « Pour un signal carré, la symétrie de demi-période supprime les harmoniques paires : seules restent les fréquences impaires, 1, 3, 5 Hz. »
  - formule : $$f = (2k+1)\,f_1 \quad (k \geq 0)$$
  - box sur f_ret2

## Contrôles et coût

Aucun refus.

- Appels : 7, réparations : 0, escalades : 0
- Durée prévue : 4.7 min (plan), ≈ 5.9 min à la voix
- Coût : 0.0123 $
