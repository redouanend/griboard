# inge-sup-elec : Filtre RC passe-bas : fonction de transfert, coupure, Bode

- **Énoncé** : Filtre RC passe-bas avec R = 1,0 kΩ et C = 100 nF, sortie aux bornes du condensateur. 1) Établir la fonction de transfert H(jω). 2) Calculer la fréquence de coupure. 3) Calculer le gain en dB à 10 kHz. 4) Tracer le diagramme de Bode asymptotique du gain. (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Établir H(jω) par diviseur de tension ; Relier τ = RC et fréquence de coupure ; Calculer un gain en dB ; Tracer les asymptotes de Bode

## Plan

1. Le circuit et les données (explain, 35 s)
2. Fonction de transfert H(jω) (question, 50 s)
3. Fréquence de coupure (question, 45 s)
4. Gain à 10 kHz (question, 45 s)
5. Diagramme de Bode asymptotique (question, 60 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le circuit et les données

- « Voici un filtre RC passe-bas : la résistance R puis le condensateur C en série. On prend la sortie aux bornes du condensateur. »
  - titre d'étape : 1. Le circuit et les données
  - texte : Filtre RC passe-bas : $R = 1{,}0\ \text{k}\Omega$, $C = 100\ \text{nF}$, sortie aux bornes de $C$.
  - figure scene (560×300) : vide, remplie ensuite
  - dessin group src dans scene
  - dessin group res dans scene
  - dessin group cap dans scene
  - dessin line w1 dans scene
  - dessin line w2 dans scene
  - dessin line w3 dans scene
  - dessin line w4 dans scene
  - dessin line w5 dans scene
  - dessin line w6 dans scene
- « Le générateur fournit la tension d'entrée, et la sortie se prend aux bornes du condensateur, en bas de la figure. »
  - texte dans scene : $v_s$ (sortie)

Mot nouveau : **diviseur de tension** : Deux impédances en série se partagent la tension d'entrée.

## Étape 2 : Fonction de transfert H(jω)

- « Pour trouver H, on part du diviseur de tension : la sortie est une part de la tension d'entrée, et cette part dépend des impédances en série. »
  - titre d'étape : 2. Fonction de transfert H(jω)
  - formule : $$\underline{v_s} = \frac{Z_{\text{sortie}}}{Z_{\text{totale}}}\;\underline{v_e}$$
- « Idée clé : la tension se répartit au prorata des impédances. Le numérateur est l'impédance aux bornes de la sortie, le dénominateur est l'impédance totale en série. »
  - texte : **Idée clé :** la sortie se prend aux bornes de $C$, donc $Z_{\text{sortie}} = Z_C$.
  - underline sur t_idee « la sortie se prend aux bornes de »
- « Regarde la figure : R et C sont branchés l'un après l'autre, donc le générateur voit les deux à la fois. »
  - point cap
  - point res
- « Le dénominateur, c'est donc ce que voit le générateur, en tenant compte de tous les éléments en série. À toi de jouer. »

**Question** (qcm) : Dans le dénominateur, quelle est l'impédance totale que voit le générateur ?
  - 1. R seule
  - 2. $Z_C$ seule
  - 3. R + $Z_C$
- Réponse attendue : choix 3 : R + $Z_C$
- Indice 1 : Le courant de la source traverse R, puis C : qu'est-ce qui s'ajoute ?
- Solution :
  - « On pourrait penser à Z_C seule, parce que la sortie est prise sur C. Mais le courant passe aussi par R, donc les deux impédances s'ajoutent. »
    - texte : Piège : $Z_C$ seule, on oublie R.
    - circle sur t_piege « $Z_C$ seule »
  - « Le dénominateur vaut donc R plus Z_C, et on obtient la fonction de transfert, qu'on encadre. »
    - formule : $$\underline{H}(j\omega) = \frac{Z_C}{R + Z_C}$$
    - box sur f_h

## Étape 3 : Fréquence de coupure

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** R + $Z_C$
- « Le dénominateur de H donne une constante de temps : tau égale R fois C. C'est le temps caractéristique du filtre, qui règle la vitesse de réponse. »
  - titre d'étape : 3. Fréquence de coupure
  - formule : $$\tau = R \cdot C$$
- « La coupure se trouve à la pulsation oméga c, égale à l'inverse de tau. Une pulsation n'est pas encore une fréquence : elle s'exprime en radians par seconde. »
  - formule : $$\omega_c = \frac{1}{\tau} = \frac{1}{R \cdot C}$$
  - texte : **Autrement dit :** la fréquence $f_c$ vient de $\omega_c$ par $f_c = \frac{\omega_c}{2\pi}$.
  - underline sur t_conv « la fréquence $f_c$ »
- « Rappelle-toi les données : R vaut mille ohms, et C vaut cent nanofarads, soit dix puissance moins sept farads. »
  - texte : **Données :** $R = 1{,}0\ \text{k}\Omega$, $C = 100\ \text{nF}$.
- « À toi de jouer. »

**Question** (calcul) : Calcule la fréquence de coupure $f_c$ en hertz, arrondie à l'unité.
- Réponse attendue : 1591.5 Hz (± 0.5), calcul : `1/(2*pi*R*C)`
- Indice 1 : Commence par calculer R fois C, en unités SI.
- Indice 2 : Ne t'arrête pas à ω_c : il reste à diviser par 2π.
- Solution :
  - « On pourrait penser à dix mille hertz, c'est-à-dire un sur RC. Mais un sur RC est une pulsation, en radians par seconde : il faut encore diviser par deux pi. »
    - texte : Piège : 1/RC = 10 000 est une pulsation, pas une fréquence.
    - circle sur t_piege2 « 10 000 »
  - « Avec RC égal à dix puissance moins quatre secondes, on obtient f_c égal à un sur deux pi fois RC. »
    - formule : $$f_c = \frac{1}{2\pi\,RC} = \frac{1}{2\pi \cdot 10^{3} \cdot 10^{-7}} \approx 1{,}59\cdot 10^{3}\ \text{Hz}$$
    - box sur f_calc

## Étape 4 : Gain à 10 kHz

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 1 591,5 Hz
- « Pour le gain en décibels, on prend vingt fois le logarithme décimal du module de H. Le décibel est une échelle qui compare deux amplitudes. »
  - titre d'étape : 4. Gain à 10 kHz
  - formule : $$G_{\text{dB}} = 20\log_{10}\left|\underline{H}(j\omega)\right|$$
- « Rappelle-toi : à la coupure, le gain vaut moins trois décibels. À dix kilohertz, on est déjà bien au-dessus de cette fréquence. »
  - texte : **Rappel :** à $f_c$, le gain vaut $-3$ dB.
  - underline sur t_rappel « $-3$ dB »
- « Le module de H vaut un sur racine de un plus le rapport f sur f_c, au carré. Avec f égale dix mille hertz, ce rapport se calcule directement. »
  - formule : $$\left|\underline{H}\right| = \frac{1}{\sqrt{1+\left(\dfrac{f}{f_c}\right)^2}}$$
- « À toi de jouer. »

**Question** (predire) : À 10 kHz, quel est le gain du filtre en décibels ?
  - 1. −3 dB
  - 2. −16 dB
  - 3. 0 dB
- Réponse attendue : choix 2 : −16 dB
- Indice 1 : Compare 10 kHz à la fréquence de coupure de 1,59 kHz : combien de fois est-elle plus grande ?
- Solution :
  - « On pourrait penser à moins trois décibels, parce que c'est le gain à la coupure. Mais dix kilohertz est six fois plus haut que f_c, donc le gain baisse beaucoup plus. »
    - texte : Piège : $-3$ dB n'est valable qu'à $f_c$.
    - circle sur t_piege3 « $-3$ dB »
  - « On calcule : f sur f_c vaut environ six virgule vingt-huit, donc le module vaut environ zéro virgule quinze sept. Le gain vaut donc vingt fois le logarithme de ce module, soit moins seize décibels environ. »
    - formule : $$\frac{f}{f_c} = \frac{10\,000}{1\,591{,}5} \approx 6{,}28$$
    - formule : $$\left|\underline{H}\right| = \frac{1}{\sqrt{1+6{,}28^2}} \approx 0{,}157$$
    - formule : $$G_{\text{dB}} = 20\log_{10}(0{,}157) \approx −16\ \text{dB}$$
    - box sur f_gres

## Étape 5 : Diagramme de Bode asymptotique

- « C'est bien ça : j'écris la réponse. »
  - formule : $$G_{\text{dB}} = 20\log_{10}(0{,}157) \approx −16\ \text{dB}$$
- « Pour tracer le diagramme de Bode asymptotique, on remplace la courbe réelle par deux demi-droites. On travaille en décibels, avec la fréquence en échelle logarithmique. »
  - titre d'étape : 5. Diagramme de Bode asymptotique
  - texte : **Idée clé :** deux asymptotes se coupent à la fréquence de coupure $f_c$.
  - underline sur t_bode « deux asymptotes »
- « Pour les basses fréquences, le gain reste proche de zéro décibel. Pour les hautes fréquences, il décroît, et la pente de cette seconde asymptote se mesure par décade. »
  - formule : $$f \ll f_c : \quad G_{\text{dB}} \approx 0 \text{ dB}$$
  - formule : $$f \gg f_c : \quad G_{\text{dB}} \approx 20\log_{10}\left(\dfrac{f_c}{f}\right)$$
- « Une décade, c'est un facteur dix sur la fréquence. Regarde la formule du haut : quand f est multipliée par dix, que devient le gain ? »
  - texte : **Rappel :** une décade = un facteur 10 sur $f$.
- « À toi de jouer. »

**Question** (qcm) : Quelle est la pente de l'asymptote haute fréquence, en décibels par décade ?
  - 1. −3 dB par décade
  - 2. −20 dB par décade
  - 3. 0 dB par décade
- Réponse attendue : choix 2 : −20 dB par décade
- Indice 1 : Dans la formule 20 log(f_c / f), multiplier f par 10 retire combien de décibels ?
- Solution :
  - « On pourrait penser à moins trois décibels par décade, parce que c'est le gain à la coupure. Mais ce −3 dB ne donne que le point de croisement, pas la pente de l'asymptote. »
    - texte : Piège : $-3$ dB n'est valable qu'à $f_c$.
    - circle sur t_piege5 « $-3$ dB »
  - « Multiplier f par dix fait baisser le gain de vingt décibels. La pente vaut donc moins vingt décibels par décade. »
    - formule : $$20\log_{10}(10^{-1}) = −20\ \text{dB/décade}$$
    - box sur f_pente

## Étape 6 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$20\log_{10}(10^{-1}) = −20\ \text{dB/décade}$$
- « Voici le bilan du filtre RC passe-bas. Retiens les trois idées clés, car elles servent à tous les filtres de ce type. »
  - titre d'étape : 6. À retenir
  - texte : **Passe-bas RC :** la sortie est prise aux bornes de $C$, donc $\underline{H}(j\omega) = \dfrac{1}{1 + jRC\omega}$.
- « La fréquence de coupure vient de la constante de temps RC. Avec nos données, elle vaut environ un virgule cinquante-neuf kilohertz. »
  - formule : $$f_c = \frac{1}{2\pi RC} \approx 1{,}59\ \text{kHz}$$
  - box sur f_retenir
- « Sur la figure, le gain reste à zéro décibel en basse fréquence. Au-delà de la coupure, il chute de vingt décibels par décade. »
  - figure fig_bf (560×368) : vide, remplie ensuite
  - dessin axes ax_bf dans fig_bf ; étiquettes : f (log) · G (dB)
  - dessin line asy_bf dans fig_bf
  - dessin line asy_hf dans fig_bf
  - mark sur f_retenir
- « Les deux asymptotes se coupent à la fréquence de coupure. Le diagramme réel passe par moins trois décibels en ce point. »
  - texte : Au point de coupure, le gain vaut **−3 dB** : c'est la règle à retenir.
  - underline sur t_regle « −3 dB »
- « Conclusion : une fois la fonction de transfert écrite, tout le reste en découle. Tu sais maintenant traiter ce type de filtre. »
  - tick sur t_regle

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : circuit beats[0]: dipole 'src' (source_alternative) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit | circuit beats[0]: dipole 'res' (resistance) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit
- s2 · suite · invalide : schema: steps[1]{s2}.beats[1].do[1].text: '$Z_C$' is not in the text (bold marks ** left out, spaces as written) ('t_idee')
- s3 · suite · invalide : schema: steps[2]{s3}.beats[0].do: product_letters: the voice says « R fois C » and the board writes RC (read as a unit): write R·C (LaTeX R \cdot C) | schema: steps[2]{s3}.beats[1].do[2].text: '$f_c$ = \\frac{\\omega_c}{2\\pi}' is not in the text (bold marks ** left out, spaces as written) ('t_conv')
- s4 · suite · invalide : question: question_rule: step `s4` (predire): the solution is short: 2 beats at most
- s5 · suite · invalide : schema: steps[4]{s5}.question.solution[0].do[1].text: '−3 dB' is not in the text (bold marks ** left out, spaces as written) ('t_piege5')

- Appels : 11, réparations : 5, escalades : 0
- Durée prévue : 4.4 min (plan), ≈ 5.5 min à la voix
- Coût : 0.0213 $
- Rythme et étiquettes : lesson ≈ 5.1 min of voice (target 3 to 4 min for moyen) ; plan of 4.4 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s1']
