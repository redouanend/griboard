# inge-sup-elec : Filtre RC passe-bas : fonction de transfert, coupure et Bode

- **Énoncé** : Filtre RC passe-bas avec R = 1,0 kΩ et C = 100 nF, sortie aux bornes du condensateur. 1) Établir la fonction de transfert H(jω). 2) Calculer la fréquence de coupure. 3) Calculer le gain en dB à 10 kHz. 4) Tracer le diagramme de Bode asymptotique du gain. (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : licence · longueur moyen
- **Statut** : valide

## Plan

1. Le circuit et la question (explain, 40 s)
2. 1) Fonction de transfert H(jω) (question, 60 s)
3. 2) Fréquence de coupure (question, 50 s)
4. 3) Gain en dB à 10 kHz (question, 50 s)
5. 4) Bode asymptotique du gain (question, 60 s)
6. À retenir (explain, 30 s)

## Étape 1 : Le circuit et la question

- « Données : R vaut 1 kilo-ohm et C vaut 100 nanofarads. Ce qu'on cherche : la fonction de transfert, la fréquence de coupure, le gain à 10 kilohertz, puis le diagramme de Bode. »
  - liste : $R = 1{,}0\ \mathrm{k\Omega}$, $C = 100\ \mathrm{nF}$ ; Sortie : tension aux bornes de $C$
  - box sur donnees
- « Données : R vaut 1 kilo-ohm et C vaut 100 nanofarads. Ce qu'on cherche : la fonction de transfert, la fréquence de coupure, le gain à 10 kilohertz, puis le diagramme de Bode. »
  - figure fcirc (560×300) : vide, remplie ensuite
  - dessin group r1 dans fcirc
  - dessin line fil_e dans fcirc
  - dessin group c1 dans fcirc
  - dessin line fil_m dans fcirc
  - dessin line fil_b dans fcirc
  - dessin line fil_v dans fcirc
  - dessin group gnd dans fcirc
  - box sur donnees

## Étape 2 : 1) Fonction de transfert H(jω)

- « Le signal entre à gauche, et la sortie est prise aux bornes du condensateur. Ce montage est un pont diviseur : deux impédances en série se partagent la tension. »
  - highlight fil_v
  - texte : Sortie prise aux bornes de $C$ : pont diviseur.
- « Pour un signal sinusoïdal, le condensateur présente une impédance qui dépend de la fréquence. La résistance, elle, garde la valeur R. »
  - formule : $$Z_C = \frac{1}{jC\omega}$$
  - formule : $$Z_R = R$$
- « La tension de sortie, rapportée à la tension d'entrée, s'écrit avec ces deux impédances : celle du condensateur en haut, la somme des deux en bas. »
  - formule : $$H(j\omega) = \frac{V_s}{V_e} = \frac{Z_C}{Z_R + Z_C}$$
  - underline sur diviseur

Mot nouveau : **impédance** : Rapport complexe entre tension et courant, qui généralise la résistance.

**Question** (qcm) : Quelle est la forme simplifiée de $H(j\omega)$ ?
  - 1. $\frac{1}{1 + jRC\omega}$
  - 2. $\frac{jRC\omega}{1 + jRC\omega}$
  - 3. $\frac{1}{1 - jRC\omega}$
- Réponse attendue : choix 1 : $\frac{1}{1 + jRC\omega}$
- Indice 1 : Remplace $Z_C$ et $Z_R$ dans la formule, puis multiplie le haut et le bas par $jC\omega$.
- Solution :
  - « On pourrait penser à la deuxième forme, mais elle tend vers zéro quand la fréquence tombe à zéro. Or un condensateur bloque le continu : la sortie est nulle, pas l'entrée. »
    - texte : On pourrait penser à $\frac{jRC\omega}{1 + jRC\omega}$.
    - strike : err
  - « Quand la fréquence tend vers zéro, la sortie doit valoir l'entrée, donc H vaut un. Seule la première forme donne un. »
    - formule : $$H(j\omega) = \frac{1}{1 + jRC\omega}$$
    - box sur hgood

## Étape 3 : 2) Fréquence de coupure

- « C'est bien ça : j'écris la réponse. »
  - formule : $$H(j\omega) = \frac{1}{1 + jRC\omega}$$
- « La fréquence de coupure est celle où le gain commence à chuter. Pour la trouver, on repart de la condition qui la définit dans H. »
  - formule : $$R\,C\,\omega_c = 1$$
  - underline sur cond_c
- « Attention, la formule donne une pulsation, en radians par seconde, et non une fréquence en hertz. Les deux sont liées par un facteur deux pi. »
  - formule : $$\omega = 2\pi f$$
- « Les données restent celles du tableau, en unités SI : une résistance en ohms et un condensateur en farads. »
  - formule : $$R = 1{,}0 \times 10^{3}\ \Omega, \qquad C = 1{,}0 \times 10^{-7}\ \mathrm{F}$$
  - highlight units
- « Rappelle-toi la relation entre la pulsation et la fréquence, puis applique-la à la pulsation trouvée. »
  - tick sur rel

**Question** (calcul) : Quelle est la fréquence de coupure $f_c$, en hertz ?
- Réponse attendue : 1591.5 Hz (± 40), calcul : `1 / (R * C * 2 * pi)`
- Indice 1 : Une fois $\omega_c$ trouvée, divise-la par $2\pi$ pour passer en fréquence.
- Solution :
  - « On pourrait penser à dix mille hertz, en prenant directement l'inverse de R C. Mais ce nombre est une pulsation : il faut encore diviser par deux pi. »
    - texte : On pourrait penser à $10\,000$ Hz.
    - strike : err2
  - « Donc la fréquence vaut un sur deux pi R C, soit environ mille cinq cent quatre-vingt-douze hertz, c'est-à-dire un virgule six kilohertz. »
    - formule : $$f_c = \frac{1}{2\pi R C} = \frac{1}{2\pi \cdot 10^{3} \cdot 10^{-7}} \approx 1{,}6\times 10^{3}\ \mathrm{Hz}$$
    - box sur fc_sol

## Étape 4 : 3) Gain en dB à 10 kHz

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** $f_c = 1\,592$ Hz
- « Il faut maintenant le gain à dix kilohertz, exprimé en décibels. Le gain en décibels se calcule avec un logarithme : vingt fois le logarithme décimal du module de H. »
  - formule : $$G_{\mathrm{dB}} = 20\log_{10}\left|H(j\omega)\right|$$
  - underline sur gdb
- « Le module de H s'écrit un sur racine de un plus le rapport de la fréquence à la coupure, au carré. C'est une formule à retenir pour tout filtre du premier ordre. »
  - formule : $$\left|H\right| = \frac{1}{\sqrt{1 + \left(f/f_c\right)^2}}$$
- « Au-delà de la coupure, la pente asymptotique du gain vaut moins vingt décibels par décade. Le gain chute donc d'autant plus que la fréquence monte. »
  - texte : Pente asymptotique : **−20 dB/décade** au-delà de $f_c$.
  - mark sur pente « −20 dB/décade »

**Question** (predire) : À 10 kHz, le gain est-il supérieur, inférieur ou égal à −3 dB ?
  - 1. supérieur à −3 dB
  - 2. inférieur à −3 dB
  - 3. égal à −3 dB
- Réponse attendue : choix 2 : inférieur à −3 dB
- Indice 1 : Le gain vaut −3 dB seulement à la fréquence de coupure, pas à une autre fréquence.
- Solution :
  - « On pourrait penser à moins trois décibels, la valeur connue à la coupure. Mais dix kilohertz est bien au-dessus de la coupure, le gain doit donc être plus négatif. »
    - texte : On pourrait penser à −3 dB.
    - strike : err4
  - « Le calcul donne environ moins seize décibels : c'est cohérent avec une chute de vingt décibels par décade, à dix kilohertz. »
    - formule : $$G_{\mathrm{dB}} \approx 20\log_{10}\frac{1}{\sqrt{1+(10^4/1591{,}5)^2}} \approx −16\ \mathrm{dB}$$
    - box sur gsol

## Étape 5 : 4) Bode asymptotique du gain

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** inférieur à −3 dB
- « Le diagramme de Bode trace le gain en décibels en fonction de la fréquence, sur une échelle logarithmique. Le gain asymptotique se compose de deux droites. »
  - figure fbode (585×388) : vide, remplie ensuite
  - dessin axes axb dans fbode ; étiquettes : f (Hz) · G (dB)
  - texte : Gain asymptotique : deux droites.
- « Sous la fréquence de coupure, la droite est horizontale. Au-delà, elle descend de vingt décibels par décade. »
  - dessin line bas dans fbode
  - dessin line haut dans fbode
  - texte : $f_c$
- « On a vu que H vaut un quand la fréquence tend vers zéro. Le condensateur laisse alors passer le signal sans l'atténuer. »
  - circle sur bas
- « Le point de rencontre des deux droites est la fréquence de coupure, la cassure du tracé. »
  - mark sur lbl_fc « $f_c$ »

**Question** (calcul) : Pour $f$ très inférieure à $f_c$, quel est le gain asymptotique en dB ?
- Réponse attendue : 0 dB (± 0)
- Indice 1 : Quand H vaut 1, quel est le logarithme de son module, multiplié par 20 ?
- Solution :
  - « On pourrait penser à moins trois décibels, la valeur de la coupure. Mais ce point n'est que la cassure : loin en dessous, la droite reste à zéro. »
    - texte : On pourrait penser à −3 dB.
    - strike : err5
  - « Le gain vaut donc zéro décibel en dessous de la coupure, car vingt log de un vaut zéro. »
    - formule : $$G_{\mathrm{dB}} = 20\log_{10}(1) = 0\ \mathrm{dB}$$
    - box sur g0

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - formule : $$G_{\mathrm{dB}} = 20\log_{10}(1) = 0\ \mathrm{dB}$$
- « Retenons la méthode, pour un filtre RC passe-bas que tu rencontreras ailleurs. Elle tient en quatre gestes, dans cet ordre. »
  - titre d'étape : À retenir
  - liste : Écrire H comme pont diviseur : $Z_C$ sur $Z_R + Z_C$. ; Trouver $f_c$ en posant $RC\omega_c = 1$, puis diviser par $2\pi$. ; Calculer le gain : $G_{\mathrm{dB}} = 20\log_{10}|H|$. ; Tracer deux droites : 0 dB sous $f_c$, puis −20 dB par décade.
- « Chaque geste répond à une question précise : quelle tension, quelle fréquence, quelle valeur, quel tracé. »
  - underline sur ret « Tracer deux droites »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : circuit beats[1]: dipole 'r1' (resistance) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0].beats[1].do[0].el.from: unknown anchor 'r1.a'
- s1 · s1:reprise_2_partielle · invalide : schema: steps[0].beats[1].do[0].el.to: unknown anchor 'r1.a'
- s1 · s1:reprise_3_partielle · invalide : schema: steps[0].beats[1].do[0].el.to: unknown anchor 'r1.a'
- s4 · suite · invalide : question: question_rule: step `s4` (qcm): every choice is a number: a calculation is never an MCQ, ask it as a `calcul` with a `number` answer (its `expr` checked)
- s4 · s4:reprise_1 · invalide : question: question_rule: step `s4` (calcul): the previous question was `calcul` too: never the same genre twice in a row, take `predire`, `qcm`, `completer`

- Appels : 12, réparations : 5, escalades : 1
- Durée prévue : 4.8 min (plan), ≈ 4.8 min à la voix
- Coût : 0.1027 $
- Rythme et étiquettes : lesson ≈ 4.5 min of voice (target 3 to 4 min for moyen) ; plan of 4.8 min (target 3 to 4 min)
- Usage du tableau (signalé) : fil_rouge: no figure comes back in 2 later steps (2 figure(s), back in 0 at most) ; geste: 9 of 13 gestures aim at what the same beat just wrote ; box: more than one box in s1
