# inge-sup-elec : Filtre RC passe-bas : fonction de transfert, coupure et Bode

- **Énoncé** : Filtre RC passe-bas avec R = 1,0 kΩ et C = 100 nF, sortie aux bornes du condensateur. 1) Établir la fonction de transfert H(jω). 2) Calculer la fréquence de coupure. 3) Calculer le gain en dB à 10 kHz. 4) Tracer le diagramme de Bode asymptotique du gain. (école d'ingé)
- **Domaine / niveau demandé** : Sup ingé, supérieur (exercice)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : établir la fonction de transfert d'un pont diviseur RC ; identifier le type de filtre à partir de H(jω) ; calculer la pulsation et la fréquence de coupure ; calculer un gain en dB ; tracer le diagramme de Bode asymptotique

## Plan

1. 1) Le montage et la fonction de transfert (explain, 40 s)
2. À ton avis, on fait quoi ? (question, 45 s)
3. Pourquoi un pont diviseur de tension (question, 30 s)
4. 2) Fréquence de coupure (question, 35 s)
5. 3) Gain en dB à 10 kHz (question, 35 s)
6. 4) Diagramme de Bode asymptotique (question, 45 s)
7. À retenir (explain, 25 s)

## Étape 1 : 1) Le montage et la fonction de transfert

- « Entrée e(t) sur le montage, sortie s(t) aux bornes du condensateur. Je veux la fonction de transfert H(jω) qui relie les deux. »
  - formule : $$H(j\omega) = \frac{\underline{S}}{\underline{E}}$$
  - box sur h_def
  - figure fig_rc (560×360) : vide, remplie ensuite
  - dessin group src dans fig_rc
  - dessin line w1 dans fig_rc
  - dessin line w2 dans fig_rc
  - dessin group res dans fig_rc
  - dessin line w3 dans fig_rc
  - dessin line w4 dans fig_rc
  - dessin group cond dans fig_rc
  - dessin line w5 dans fig_rc
  - dessin line w6 dans fig_rc
  - dessin line w7 dans fig_rc
  - texte dans fig_rc : R = 1,0 kΩ
  - texte dans fig_rc : C = 100 nF
  - texte dans fig_rc : s(t)
  - box sur h_def
- « En régime sinusoïdal, l'impédance du condensateur vaut 1 sur jCω, et le diviseur donne directement la sortie. »
  - formule : $$\underline{S} = \frac{1/(jC\omega)}{R + 1/(jC\omega)}\,\underline{E}$$
  - formule : $$H(j\omega) = \frac{1}{1 + jRC\omega}$$

## Étape 2 : À ton avis, on fait quoi ?

- « Voici H(jω) à nouveau. Il contient le nombre j, donc c'est un nombre complexe, avec une partie réelle et une partie imaginaire. »
  - texte dans fig_rc : |H| = ?
- « Le gain compare la taille de la sortie à celle de l'entrée. C'est donc une grandeur positive, qu'on lit sur H comme un tout. »
  - texte dans fig_rc : gain = taille de H
- « Avant de calculer, il faut choisir la bonne démarche pour passer de H(jω) à ce gain. Regarde les trois propositions. »

Mot nouveau : **module** : Taille d'un nombre complexe, sans tenir compte de son angle.

**Question** (methode) : Pour obtenir le gain, que fait-on de H(jω) ?
  - 1. Prendre le module de H
  - 2. Prendre la partie réelle
  - 3. Remplacer j par 1
- Réponse attendue : choix 1 : Prendre le module de H
- Indice 1 : La taille d'un nombre complexe fait intervenir ses deux parties à la fois.
- Solution :
  - « On pourrait penser à la partie réelle, mais une seule partie ne donne pas la taille du nombre. Barrons cette idée. »
    - texte : On pourrait penser à prendre la partie réelle.
    - strike : err
  - « Le bon outil est le module : on prend la racine carrée de la somme des carrés des parties réelle et imaginaire. »
    - texte : Méthode : |H| = racine de (partie réelle² + partie imaginaire²)
    - box sur ok

## Étape 3 : Pourquoi un pont diviseur de tension

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Prendre le module de H
- « Le produit R fois C s'appelle la constante de temps du filtre. Elle fixe la vitesse à laquelle la sortie suit l'entrée. »
  - texte dans fig_rc : τ = R·C
  - mark sur q_tau « τ = R·C »
- « Ici R vaut 1,0 kΩ, soit 1000 Ω, et C vaut 100 nF, soit 10⁻⁷ F. Ce sont les deux données du montage, à multiplier. »
  - formule : $$R = 1{,}0\ \text{k}\Omega = 1000\ \Omega \qquad C = 100\ \text{nF} = 10^{-7}\ \text{F}$$

Mot nouveau : **constante de temps** : Durée caractéristique qui fixe la vitesse de réponse d'un circuit.

**Question** (calcul) : Calcule τ = R·C, en seconde.
- Réponse attendue : 0.0001 s (± 1e-06), calcul : `R * C`
- Indice 1 : Les unités doivent être en Ω et en F, pas en kΩ ni en nF.
- Indice 2 : Multiplie 1000 par 10⁻⁷.
- Solution :
  - « On pourrait penser que 1000 fois 100 donne 100 000, mais 100 nF n'est pas 100 F. Barrons ce résultat. »
    - texte : On pourrait penser : 1000 × 100 = 100 000 s.
    - strike : err_tau
  - « Avec les unités SI, τ = 1000 × 10⁻⁷ = 10⁻⁴ s, soit 0,1 ms : c'est une constante de temps très courte. »
    - formule : $$\tau = 1000 \times 10^{-7} = 10^{-4}\ \text{s}$$
    - box sur f_tau

## Étape 4 : 2) Fréquence de coupure

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,0001 s
- « La fréquence de coupure est la fréquence où la sortie perd 3 dB, c'est-à-dire où le gain tombe à 1 sur racine de 2 de sa valeur maximale. »
  - texte dans fig_rc : fc : gain à −3 dB
  - mark sur q_fc « gain à −3 dB »
- « Le lien avec la constante de temps est direct : la pulsation de coupure vaut l'inverse de τ, et la fréquence s'obtient en divisant par 2π. »
  - formule : $$\omega_c = \frac{1}{\tau} \qquad f_c = \frac{\omega_c}{2\pi}$$
  - box sur f_wc

**Question** (calcul) : Calcule la fréquence de coupure fc, en hertz.
- Réponse attendue : 1592 Hz (± 32), calcul : `1 / (2 * pi * R * C)`
- Indice 1 : Commence par ω_c = 1/τ, avec τ = 10⁻⁴ s.
- Indice 2 : Ensuite divise ω_c par 2π.
- Solution :
  - « On pourrait penser que fc vaut la pulsation, soit 10 000 hertz. Mais une pulsation s'exprime en radians par seconde : barrons cette erreur. »
    - texte : On pourrait penser : fc = ωc = 10 000 Hz.
    - strike : err_fc
  - « Avec ωc = 10⁴ rad/s, on obtient fc = 10⁴ divisé par 2π, soit environ 1,6 kHz. »
    - formule : $$f_c = \frac{10^4}{2\pi} \approx 1{,}6 \times 10^3\ \text{Hz}$$
    - box sur f_fc

## Étape 5 : 3) Gain en dB à 10 kHz

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 1 592 Hz
  - box sur res_s3
- « Pour un filtre passe-bas, le module de H vaut 1 sur racine de 1 plus le rapport de f sur fc, au carré. On le lit directement sur la courbe de réponse. »
  - formule : $$|H| = \frac{1}{\sqrt{1 + (f/f_c)^2}}$$
  - box sur f_mod
- « Le gain en décibel se calcule à partir de ce module, avec le logarithme décimal multiplié par 20. »
  - formule : $$G_{\text{dB}} = 20\,\log_{10}|H|$$

**Question** (calcul) : Calcule le gain en dB à f = 10 kHz.
- Réponse attendue : -16.1 dB (± 0.3), calcul : `20 * log10(1 / sqrt(1 + (10000 / (1 / (2 * pi * R * C)))^2))`
- Indice 1 : Calcule d'abord le rapport f sur fc, avec fc = 1592 Hz.
- Indice 2 : Un gain inférieur à 1 donne un logarithme négatif.
- Solution :
  - « On pourrait penser à un gain positif d'environ 16 dB. Mais la sortie est plus petite que l'entrée, donc le module est inférieur à 1 et le gain est négatif. Barrons cette erreur. »
    - texte : On pourrait penser : G = +16 dB.
    - strike : err_g
  - « Avec f sur fc égal à 2π environ 6,28, on trouve |H| environ 0,157, donc G environ −16,1 dB. »
    - formule : $$G_{\text{dB}}(10\ \text{kHz}) \approx −16{,}1\ \text{dB}$$
    - box sur f_gres

## Étape 6 : 4) Diagramme de Bode asymptotique

- « C'est bien ça : j'écris le résultat. »
  - formule : $$G_{\text{dB}}(10\ \text{kHz}) \approx −16{,}1\ \text{dB}$$
  - box sur res_s4
- « Pour tracer le Bode asymptotique, on regarde deux zones : les basses fréquences, où le gain reste proche de 0 dB, et les hautes fréquences, où la courbe tend vers une droite. »
- « Pour f très grand devant fc, le 1 sous la racine devient négligeable devant (f/fc) au carré. Le module se réduit alors à fc divisé par f. »
  - formule : $$|H| \approx \frac{f_c}{f} \quad (f \gg f_c)$$

Mot nouveau : **asymptote** : Droite vers laquelle la courbe se rapproche quand on va très loin.

**Question** (predire) : Quand f est dix fois plus grand, le gain en dB baisse de combien, par décade ?
  - 1. −40 dB par décade
  - 2. −20 dB par décade
  - 3. 0 dB par décade
- Réponse attendue : choix 2 : −20 dB par décade
- Indice 1 : Regarde comment |H| change quand f est multiplié par 10 dans fc / f.
- Indice 2 : Un seul pôle donne une seule pente de cette taille.
- Solution :
  - « On pourrait penser à −40 dB par décade, en confondant avec un filtre d'ordre 2. Mais ici il n'y a qu'un seul condensateur : barrons cette idée. »
    - texte : On pourrait penser : −40 dB par décade.
    - strike : err_pente
  - « Multiplier f par 10 divise |H| par 10, soit −20 dB. La pente asymptotique vaut donc −20 dB par décade. »
    - formule : $$\text{pente} = −20\ \text{dB/décade}$$
    - box sur f_pente

## Étape 7 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$\text{pente} = −20\ \text{dB/décade}$$
  - box sur res_s5
- « Pour un filtre du premier ordre, retiens cette méthode en quatre étapes. Tu la réutiliseras sur n'importe quel filtre RC. »
  - titre d'étape : 5. À retenir
  - liste : Écrire le diviseur de tension en complexe, puis simplifier vers 1 sur (1 + jωτ). ; Lire la constante de temps τ = RC, puis calculer fc = 1/(2πτ). ; Calculer le module |H|, puis le gain G = 20 log₁₀|H| en dB. ; Tracer les asymptotes : 0 dB avant fc, pente de −20 dB par décade après.
- « Un seul condensateur donne toujours une pente de moins vingt dB par décade. Si tu vois moins quarante, cherche un second élément qui stocke de l'énergie. »
  - texte : Un seul pôle : pente **−20 dB/décade** au-delà de fc.
  - mark sur t_fin « −20 dB/décade »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : circuit beats[1]: dipole 'src' (source_alternative) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit | circuit beats[1]: dipole 'src' (source_alternative) is not joined the wire: a dipole cuts the wire, both its terminals joined to the circuit | circuit beats[1]: dipole 'cond' (condensateur) is not joined the wire: a dipole cuts the wire, both its terminals…
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0].beats[1].do[0].el.from: unknown anchor 'src.a'
- s1 · s1:reprise_2_partielle · invalide : schema: steps[0]{s1}.beats[1].do[0].el{w_src_res}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[1].el{w_res_cond}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[2].el{w_cond_top}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{w_cond_bot}.in: unknown e…
- s1 · s1:reprise_3_partielle · invalide : schema: steps[0]{s1}.beats[1].do[0].el{w_src_res}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[1].el{w_res_cond}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[2].el{w_cond_top}.in: unknown element 'fig_rc' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{w_cond_bot}.in: unknown e…
- s2 · suite · invalide : answer question: tol 0 for 0.0001: a student cannot type it exactly
- s4 · suite · invalide : schema: steps[4]{s4}.beats[0].do[0].el{f_mod}.at: a text in a figure needs `at`: near an element of the figure

Retiré par le code :

- s1 : sentence cut (repeat): 'Entrée e(t) sur le montage, sortie s(t) aux bornes du condensateur.'
- s1 : sentence cut (repeat): 'Je veux la fonction de transfert H(jω) qui relie les deux.'
- s5 : 'q_asym' left out

- Appels : 13, réparations : 5, escalades : 1
- Durée prévue : 4.2 min (plan), ≈ 4.8 min à la voix
- Coût : 0.1185 $
- Rythme et étiquettes : lesson ≈ 4.4 min of voice (target 3 to 4 min for moyen) ; plan of 4.2 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 15 of 15 gestures aim at what the same beat just wrote ; box: more than one box in s1, s3, s4, s5
