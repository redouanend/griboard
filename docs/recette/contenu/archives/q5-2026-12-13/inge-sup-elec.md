# inge-sup-elec : Filtre RC passe-bas : fonction de transfert, coupure, Bode

- **Énoncé** : Filtre RC passe-bas avec R = 1,0 kΩ et C = 100 nF, sortie aux bornes du condensateur. 1) Établir la fonction de transfert H(jω). 2) Calculer la fréquence de coupure. 3) Calculer le gain en dB à 10 kHz. 4) Tracer le diagramme de Bode asymptotique du gain. (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : prepa_bts_but · longueur moyen
- **Statut** : valide

**Objectifs** : Établir la fonction de transfert d'un diviseur de tension complexe ; Calculer une fréquence de coupure à −3 dB ; Calculer un gain en dB à une fréquence donnée ; Tracer le diagramme de Bode asymptotique du gain

## Plan

1. La situation et le schéma (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) Fonction de transfert H(jω) (question, 45 s)
4. 1) Forme canonique : le piège de la méthode (question, 35 s)
5. 2) Fréquence de coupure (question, 40 s)
6. 3) Gain en dB à 10 kHz (question, 40 s)
7. 4) Bode asymptotique (question, 50 s)
8. À retenir (explain, 30 s)

## Étape 1 : La situation et le schéma

- « On cherche le rapport de la sortie sur l'entrée, en régime sinusoïdal, pour toute pulsation ω. »
  - texte : **Cherché** : $H(j\omega) = \dfrac{\underline{V_s}}{\underline{V_e}}$, puis $f_c$, le gain à 10 kHz, puis Bode.
  - box sur t_goal
- « On appelle ve la tension d'entrée et vs la tension de sortie. Le signal entre à gauche et sort à droite. »
  - figure fig_rc (560×380) : vide, remplie ensuite
  - dessin group gen dans fig_rc
  - dessin group res dans fig_rc
  - dessin group cap dans fig_rc
  - dessin line w1 dans fig_rc
  - dessin line w2 dans fig_rc
  - dessin line w3 dans fig_rc
  - dessin line w4 dans fig_rc
  - dessin line w5 dans fig_rc
  - dessin line w6 dans fig_rc
  - texte dans fig_rc : $v_e$
  - texte dans fig_rc : $v_s$
  - box sur t_goal

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Ici, la tension de sortie vs se mesure aux bornes du condensateur, et la tension d'entrée ve arrive à gauche. »
  - titre d'étape : 1) Fonction de transfert H(jω)
  - texte : **Données** : $v_e$ à l'entrée, $v_s$ aux bornes de $C$, $R = 1{,}0$ kΩ, $C = 100$ nF.
- « En régime sinusoïdal, chaque composant s'exprime par une impédance complexe, qui dépend de la pulsation ω. »
  - texte : Impédances : $\underline{Z_R} = R$ et $\underline{Z_C} = \dfrac{1}{jC\omega}$.
- « Le même courant i traverse la résistance puis le condensateur, branchés l'un après l'autre en série. »
  - dessin arrow arr_i dans fig_rc
  - texte dans fig_rc : $i$
- « Trois démarches sont possibles pour relier vs à ve. »
  - circle sur lbl_vs

**Question** (methode) : Quelle démarche relie vs à ve ?
  - 1. loi d'Ohm sur R seule
  - 2. diviseur de tension complexe
  - 3. R court-circuitée, C ouverte
- Réponse attendue : choix 2 : diviseur de tension complexe
- Indice 1 : Regarde ce qui est aux bornes du condensateur : c'est vs.
- Solution :
  - « On pourrait penser à la loi d'Ohm sur la seule résistance, mais vs est aux bornes de C, pas de R. »
    - texte : On pourrait penser : $v_s = R\,i$ (loi d'Ohm sur R seule).
    - strike : err_ohm
  - « La bonne démarche : un diviseur de tension complexe, car le même courant parcourt ZR puis ZC. »
    - formule : $$\underline{V_s} = \dfrac{\underline{Z_C}}{\underline{Z_R} + \underline{Z_C}}\,\underline{V_e}$$
    - box sur m_div

## Étape 3 : 1) Fonction de transfert H(jω)

- « Du premier coup, c'est ça. »
- « Reprenons le diviseur trouvé, en remplaçant chaque impédance par son expression. »
  - titre d'étape : 1) Fonction de transfert H(jω)
  - formule : $$H(j\omega)=\dfrac{\dfrac{1}{jC\omega}}{R+\dfrac{1}{jC\omega}}$$
  - texte dans fig_rc : $\underline{Z_C}=\dfrac{1}{jC\omega}$
- « Le numérateur et le dénominateur ont une fraction en 1 sur jCω : on les multiplie tous deux par jCω, pour s'en débarrasser. »
  - underline sur m_sub

**Question** (calcul) : Après cette multiplication, quelle est l'expression de H(jω) ?
- Réponse attendue : `1/(1 + j*R*C*w)`
- Indice 1 : Au dénominateur, R multiplié par jCω donne RCjω, à ajouter à 1.
- Solution :
  - « On pourrait penser que le j disparaît, mais il reste au dénominateur : jRCω ne s'annule pas avec 1. »
    - texte : On pourrait penser : $H = \dfrac{1}{1 + RC\omega}$ (sans j).
    - strike : err_j
  - « La bonne forme garde le j : on obtient bien le terme jRCω au dénominateur. »
    - formule : $$H(j\omega)=\dfrac{1}{1+jRC\omega}$$
    - box sur m_h

## Étape 4 : 1) Forme canonique : le piège de la méthode

- « Le dénominateur contient le terme jRCω. Pour lire la vitesse de coupure du filtre, il faut le faire apparaître sous une forme plus parlante. »
  - formule : $$H(j\omega)=\dfrac{1}{1+jRC\omega}$$
  - underline sur m_h2
- « Le piège, c'est de garder RC tel quel : on ne voit alors pas à quelle pulsation le filtre commence à couper. »
  - strike : m_h2
  - texte : Piège : on garde $RC\omega$ brut, la pulsation de référence reste cachée.
- « On pose une pulsation de référence ωc, de sorte que RCω soit égal à ω divisé par ωc. »
  - texte dans fig_rc : $\omega_c$ : pulsation de référence

**Question** (calcul) : Avec R = 1,0 kΩ et C = 100 nF, combien vaut ωc = 1/(RC) ?
- Réponse attendue : 10000 rad/s (± 0), calcul : `1/(R*C)`
- Indice 1 : Convertis d'abord R en ohms et C en farads, puis fais le produit RC.
- Solution :
  - « On pourrait penser que ωc vaut simplement RC, soit une valeur très petite : ce serait oublier l'inverse. »
    - texte : On pourrait penser : $\omega_c = RC = 0{,}0001$ rad/s.
    - strike : err_wc
  - « Or ωc est une pulsation en rad/s, qui doit être grande quand RC est petit : il faut donc l'inverse de RC. »
    - formule : $$\omega_c=\dfrac{1}{RC}=\dfrac{1}{10^3\times 10^{-7}}=10\,000\ \text{rad/s}$$
    - box sur m_wc

## Étape 5 : 2) Fréquence de coupure

- « Du premier coup ! J'écris le résultat. »
  - formule : $$\omega_c=\dfrac{1}{RC}=\dfrac{1}{10^3\times 10^{-7}}=10\,000\ \text{rad/s}$$
  - box sur res_s3
- « Une pulsation se compte en radians par seconde, alors qu'une fréquence compte des tours par seconde. Le passage entre les deux se fait avec 2π. »
  - titre d'étape : 2) Fréquence de coupure
  - formule : $$f_c=\dfrac{\omega_c}{2\pi}$$
  - underline sur m_fc_rel
- « Un tour complet vaut 2π radians : pour passer de radians à tours, on divise donc par 2π. »
  - texte dans fig_rc : 1 tour = 2π rad
- « La pulsation de coupure trouvée à l'étape précédente est donc à diviser par 2π pour obtenir la fréquence de coupure. »
  - texte dans fig_rc : $f_c$ : fréquence de coupure

**Question** (calcul) : Quelle est la fréquence de coupure fc, en Hz ?
- Réponse attendue : 1592 Hz (± 35), calcul : `wc/(2*pi)`
- Indice 1 : Divise la pulsation ωc = 10 000 rad/s par 2π.
- Solution :
  - « On pourrait penser que fc vaut simplement ωc, soit 10 000 Hz : on aurait oublié le 2π. »
    - texte : On pourrait penser : $f_c = \omega_c = 10\,000$ Hz.
    - strike : err_fc
  - « Or ωc est en rad/s, et il faut diviser par 2π pour obtenir des hertz : la fréquence est plus basse que la pulsation. »
    - formule : $$f_c=\dfrac{10\,000}{2\pi}\approx 1{,}59\times 10^{3}\ \text{Hz}\approx 1{,}6\ \text{kHz}$$
    - box sur m_fc

## Étape 6 : 3) Gain en dB à 10 kHz

- « Du premier coup ! J'écris le résultat. »
  - texte : **Résultat :** 1 592 Hz
  - box sur res_s4
- « Un gain se donne en décibels, à partir du module de H. C'est la règle qu'on applique à la fonction trouvée, à la fréquence de la question. »
  - titre d'étape : 3) Gain en dB à 10 kHz
  - formule : $$G_{dB}=20\log_{10}\lvert H(j\omega)\rvert$$
  - underline sur m_gdb
- « Le module de H vaut un sur la racine de un plus le carré du rapport f sur fc. »
  - formule : $$\lvert H\rvert=\dfrac{1}{\sqrt{1+\left(\dfrac{f}{f_c}\right)^2}}$$
- « Le rapport f sur fc vaut donc environ six virgule trois. Il reste à appliquer la formule en décibels à ce module. »
  - texte : Il reste à calculer le module, puis le convertir en décibels.

**Question** (calcul) : Quel est le gain en dB à 10 kHz, arrondi à 0,1 dB ?
- Réponse attendue : -16.1 dB (± 0.3), calcul : `20*log10(1/sqrt(1+(10000*2*pi/wc)^2))`
- Indice 1 : Calcule d'abord |H| avec f/fc ≈ 6,3, puis prends 20 fois son logarithme décimal.
- Solution :
  - « On pourrait penser que le gain vaut simplement le module, soit 0,157, sans passer aux décibels. »
    - texte : On pourrait penser : $G = 0{,}157$ dB (module pris pour des décibels).
    - strike : err_g
  - « Or un gain en décibels se calcule avec le logarithme : 20 fois log de 0,157 donne une valeur négative, de l'ordre de moins seize. »
    - formule : $$G_{dB}=20\log_{10}(0{,}157)\approx −16{,}1\ \text{dB}$$
    - box sur m_g

## Étape 7 : 4) Bode asymptotique

- « Du premier coup ! J'écris le résultat. »
  - formule : $$G_{dB}=20\log_{10}(0{,}157)\approx −16{,}1\ \text{dB}$$
  - box sur res_s5
- « Pour tracer le gain sans calculatrice, on remplace la courbe par deux droites, les asymptotes. C'est le diagramme de Bode asymptotique. »
  - titre d'étape : 4) Bode asymptotique
  - figure fig_bode (560×448) : vide, remplie ensuite
  - dessin axes ax_bode dans fig_bode ; étiquettes : log f · G (dB)
- « Pour les basses fréquences, le gain reste à zéro décibel : c'est une première droite horizontale, à gauche de la coupure. »
  - dessin line asym_bas dans fig_bode
  - texte dans fig_bode : 0 dB
- « Au-delà de la coupure, on a f grand devant fc, donc le module de H est environ fc sur f : le gain descend avec la fréquence. »
  - formule : $$|H| \approx \dfrac{f_c}{f} \quad \text{pour } f \gg f_c$$
  - underline sur m_approx
- « Le point de cassure est à la fréquence de coupure fc : là, les deux droites se rejoignent. Je trace la seconde droite à partir de ce point. »
  - dessin line asym_haut dans fig_bode
  - texte dans fig_bode : fc
  - mark sur m_approx

**Question** (predire) : Quelle est la pente de l'asymptote haute fréquence, en dB par décade ?
  - 1. +20 dB/décade
  - 2. 0 dB/décade
  - 3. −20 dB/décade
- Réponse attendue : choix 3 : −20 dB/décade
- Indice 1 : Regarde comment |H| ≈ fc/f varie quand f est multiplié par 10.
- Solution :
  - « On pourrait penser à +20 dB/décade, puisque le gain monte, mais ici il descend : fc sur f diminue quand f augmente. »
  - « Quand f est multiplié par dix, fc sur f est divisé par dix, soit moins vingt décibels : la pente vaut moins vingt dB par décade. »
    - formule : $$\text{pente} = −20\ \text{dB/décade}$$
    - box sur m_pente

## Étape 8 : À retenir

- « Du premier coup, c'est ça. »
- « Retenons la méthode, qui marche pour tout filtre de ce type. On commence par écrire le diviseur de tension complexe, car il relie la sortie à l'entrée. »
  - titre d'étape : À retenir
  - liste : Diviseur de tension complexe pour H(jω). ; Mettre H sous forme 1 / (1 + jω/ωc) pour lire ωc. ; Gain en dB : 20 log₁₀ |H|, puis fc = ωc / 2π.
  - underline sur l_methode « Diviseur de tension complexe »
- « Ensuite, on repère la pulsation de coupure : c'est elle qui sépare la zone plate de la zone qui descend. »
  - texte : **Idée clé :** au-delà de la coupure, le gain descend de −20 dB par décade.
  - mark sur t_coupure « −20 dB par décade »
- « Pour le Bode asymptotique, on trace deux droites qui se rejoignent à fc : l'horizontale à zéro décibel, puis la pente. »
  - tick sur l_methode

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : circuit beats[1]: dipole 'gen' (source_tension) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit | circuit beats[1]: dipole 'gen' (source_tension) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit | circuit beats[1]: dipole 'cap' (condensateur) is not joined the wire: a dipole cuts the wire, both its terminals joined t…
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0]{s1}.beats[1].do[0].ids[0]: unknown element 'fig_rc' (not drawn before this point)
- s6 · suite · invalide : schema: steps[6]{s6}.question.solution[0].do[0].el{err_pente}.at: a text in a figure needs `at`: near an element of the figure

Retiré par le code :

- s1 : sentence cut (repeat): "On cherche le rapport de la sortie sur l'entrée, en régime sinusoïdal, pour toute pulsation ω."
- s5 : 'lbl_f10' left out
- s5 : sentence cut: 'Ici f vaut 10 kHz, et fc vaut environ 1592 Hz.'
- s6 : 'err_pente' left out

- Appels : 11, réparations : 3, escalades : 0
- Durée prévue : 5.4 min (plan), ≈ 6.0 min à la voix
- Coût : 0.0263 $
- Rythme et étiquettes : lesson ≈ 5.5 min of voice (target 3 to 4 min for moyen) ; plan of 5.4 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 16 of 20 gestures aim at what the same beat just wrote ; box: more than one box in s1, s4, s5, s6
