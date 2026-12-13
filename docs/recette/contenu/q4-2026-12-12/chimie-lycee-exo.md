# chimie-lycee-exo : Dissolution du sulfate de cuivre : quantité, concentration et dilution

- **Énoncé** : Seconde. On dissout 2,0 g de sulfate de cuivre anhydre CuSO₄ dans de l'eau pour obtenir 250 mL de solution. M(CuSO₄) = 159,6 g/mol. 1) Calculer la quantité de matière de soluté. 2) Calculer la concentration molaire de la solution. 3) Quel volume de cette solution faut-il prélever pour préparer 100 mL d'une solution à 0,010 mol/L ?
- **Domaine / niveau demandé** : Chimie, lycée (exercice)
- **Niveau trouvé par le modèle** : lycee · longueur moyen
- **Statut** : valide

**Objectifs** : Calculer une quantité de matière à partir d'une masse et d'une masse molaire ; Calculer une concentration molaire à partir d'une quantité de matière et d'un ; Utiliser la conservation de la quantité de matière lors d'une dilution

## Plan

1. Le problème et les données (explain, 40 s)
2. 1) À ton avis, on fait quoi ? (question, 45 s)
3. 1) La quantité de matière de soluté (question, 50 s)
4. 2) La concentration molaire (question, 50 s)
5. 3) Le volume à prélever pour la dilution (question, 60 s)
6. À retenir (explain, 35 s)

## Étape 1 : Le problème et les données

- « Les données : une masse de deux grammes, une masse molaire de cent cinquante-neuf virgule six grammes par mole, et un volume de deux cent cinquante millilitres, soit zéro virgule vingt-cinq litre. »
  - liste : masse : m = 2,0 g ; masse molaire : M = 159,6 g/mol ; volume : V = 250 mL = 0,250 L
  - texte : **Cherché** : la quantité de matière $n$, puis la concentration $C$.
  - circle sur t_cherche « $n$ »
- « Je note ce que l'énoncé nous donne : la masse pesée, la masse molaire du sulfate de cuivre, et le volume final, converti en litres car la concentration s'exprimera en mole par litre. »
  - texte : On dissout **2,0 g** de CuSO₄ dans de l'eau pour obtenir **250 mL** de solution.
  - figure fig_sol (560×420) : vide, remplie ensuite
  - dessin group becher dans fig_sol
  - texte dans fig_sol : 250 mL
  - circle sur t_cherche « $n$ »

## Étape 2 : 1) À ton avis, on fait quoi ?

- « Avant de calculer, on regarde la situation. Le sulfate de cuivre est pesé : deux grammes sur la balance, dans une coupelle. »
  - texte : On pèse **m = 2,0 g** de CuSO₄ anhydre.
  - texte dans fig_sol : n = ? mol
  - circle sur s2m_st « n = ? mol »
- « Ce qu'on veut trouver, c'est la quantité de matière, notée n, qui se compte en moles. Une mole de CuSO₄ pèse cent cinquante-neuf virgule six grammes. »
  - texte : Donnée : **M = 159,6 g/mol** (une mole pèse 159,6 g).
  - underline sur s2m_dat « 159,6 g/mol »
- « Tu as donc une masse en grammes, une masse molaire en grammes par mole, et tu cherches un nombre de moles. Comment passer de la masse à la quantité de matière ? »
  - texte : **Cherché** : $n$ en mol, à partir de $m$ en g et $M$ en g/mol.
  - circle sur s2m_q « $n$ »

**Question** (methode) : Pour passer de la masse m à la quantité n, quelle opération fais-tu sur m et M ?
  - 1. Multiplier m par M
  - 2. Diviser m par M
  - 3. Diviser m par le volume
- Réponse attendue : choix 2 : Diviser m par M
- Indice 1 : Combien de paquets de 159,6 g tiennent dans 2,0 g ?
- Indice 2 : Regarde l'unité : on veut obtenir des moles à la fin.
- Solution :
  - « On pourrait penser à multiplier, mais grammes fois grammes par mole ne donnent pas des moles : l'unité ne tombe pas juste. »
    - texte : On pourrait penser : n = m × M
    - strike : s2m_err
    - formule : $$n = \frac{m}{M}$$
    - box sur s2m_meth
  - « La bonne démarche : on divise la masse par la masse molaire. Grammes divisés par grammes par mole donnent bien des moles. »
    - formule : $$\frac{\text{g}}{\text{g/mol}} = \text{mol}$$
    - tick sur s2m_unit

## Étape 3 : 1) La quantité de matière de soluté

- « C'est bien ça : j'écris la réponse. »
  - texte : **Réponse :** Diviser m par M
- « La masse pesée est de deux grammes, et la masse molaire vaut cent cinquante-neuf virgule six grammes par mole. Je reporte la masse sur le schéma, à côté du bécher. »
  - texte dans fig_sol : m = 2,0 g de CuSO₄
  - underline sur s2m_dat « 159,6 g/mol »
- « La relation choisie relie les deux : n égale m sur M, avec m en grammes et M en grammes par mole. Le résultat sortira donc en moles. »
  - formule : $$n = \frac{m}{M}$$
  - circle sur s2_rel

**Question** (calcul) : Calcule la quantité de matière n de CuSO₄, en mol, avec deux chiffres significatifs.
- Réponse attendue : 0.0125313 mol (± 0.0003), calcul : `m / M`
- Indice 1 : Utilise la relation n = m / M avec m = 2,0 g et M = 159,6 g/mol.
- Indice 2 : Garde deux chiffres significatifs, comme la masse 2,0 g.
- Solution :
  - « On pourrait penser à multiplier 2,0 par 159,6, mais cela donnerait des grammes fois grammes par mole : ce n'est pas des moles. »
    - texte : Erreur : n = 2,0 × 159,6
    - strike : s2_err
    - formule : $$n = \frac{2{,}0}{159{,}6} \approx 0{,}0125 \text{ mol}$$
    - formule : $$n \approx 0{,}013 \text{ mol}$$
    - box sur s2_res

## Étape 4 : 2) La concentration molaire

- « C'est bien ça : j'écris le résultat. »
  - formule : $$n = \frac{2{,}0}{159{,}6} \approx 0{,}0125 \text{ mol}$$
  - box sur res_s2
- « Passons à la concentration : elle indique combien de moles de soluté il y a dans chaque litre de solution. Le volume de la solution est zéro virgule vingt-cinq litre. »
  - texte dans fig_sol : V = 0,250 L
  - circle sur lbl_v
- « Pour la concentration, on divise la quantité de matière par le volume, exprimé en litres. La relation est écrite ici. »
  - formule : $$C = \frac{n}{V}$$
  - circle sur s3_rel
- « La quantité n vient de l'étape précédente, et le volume est en litres. La concentration sortira donc en moles par litre. »
  - texte : **Cherché** : la concentration $C$ en mol/L.
  - circle sur s3_cherche « $C$ »

**Question** (calcul) : Calcule la concentration molaire C de la solution, en mol/L, avec deux chiffres significatifs.
- Réponse attendue : 0.05 mol/L (± 0.001), calcul : `m / M / V1`
- Indice 1 : Le volume doit être en litres : 250 mL, cela fait 0,250 L.
- Indice 2 : Divise la quantité n trouvée à l'étape 1 par ce volume.
- Solution :
  - « On pourrait penser à diviser par 250 sans convertir : le résultat serait mille fois trop petit, et l'unité serait fausse. »
    - texte : Erreur : C = 0,0125 / 250
    - strike : s3_err
    - formule : $$C = \frac{0{,}0125}{0{,}250} \approx 0{,}050 \text{ mol/L}$$
    - formule : $$C \approx 0{,}050 \text{ mol/L}$$
    - box sur s3_res

## Étape 5 : 3) Le volume à prélever pour la dilution

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,05 mol/L
  - box sur res_s3
- « La solution mère est plus concentrée, et on en prélève un volume V₁ pour fabriquer la solution fille. Le soluté prélevé passe tout entier dans la fille. »
- « La quantité de matière se conserve lors de la dilution : celle qui part de la mère est celle qui se retrouve dans la fille. On écrit donc la relation. »
  - formule : $$C_1 \cdot V_1 = C_2 \cdot V_2$$
  - circle sur s4_rel
- « Il faut donc trouver le volume V₁ à prélever de la mère. La concentration C₁ vient de l'étape précédente, et V₂ vaut zéro virgule cent litre. »
  - texte : **Cherché** : le volume $V_1$ en L.
  - circle sur s4_cherche « $V_1$ »

**Question** (calcul) : Calcule le volume V₁ de solution mère à prélever, en litre, avec deux chiffres significatifs.
- Réponse attendue : 0.02 L (± 0.0005), calcul : `C2 * V2 / C`
- Indice 1 : Sépare V₁ : divise C₂ × V₂ par C₁.
- Indice 2 : Vérifie que C₁ est bien la concentration trouvée à l'étape 3.
- Solution :
  - « On pourrait penser à prélever simplement 0,100 L de la mère, comme la fille. Mais la mère est cinq fois plus concentrée : il en faut bien moins. »
    - texte : Erreur : V₁ = V₂ = 0,100 L
    - strike : s4_err
    - formule : $$V_1 = \frac{C_2 \cdot V_2}{C_1} = \frac{0{,}010 \times 0{,}100}{0{,}050} \approx 0{,}020 \text{ L}$$
    - formule : $$V_1 \approx 0{,}020 \text{ L} = 20 \text{ mL}$$
    - box sur s4_res

## Étape 6 : À retenir

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 0,02 L
  - box sur res_s4
- « Retenons la méthode, car elle sert dans tous les exercices de ce type. Elle tient en trois ou quatre gestes simples. »
  - titre d'étape : À retenir
- « D'abord, on convertit toutes les données dans les bonnes unités : grammes, grammes par mole, litres. Une erreur d'unité fausse tout le reste. »
  - liste : Convertir : mL en L, g en g, puis calculer. ; Masse vers quantité : n = m / M, en mol. ; Quantité vers concentration : C = n / V, en mol/L. ; Dilution : C₁ × V₁ = C₂ × V₂, la quantité de matière se conserve.
- « Ensuite, chaque relation sert à passer d'une grandeur à la suivante. Quand une formule te semble obscure, demande-toi quelle quantité se conserve. »
  - mark sur l_ret « la quantité de matière se conserve »
- « Vérifie enfin l'unité du résultat et son ordre de grandeur. Un volume de vingt millilitres prélevé dans une solution plus concentrée a bien du sens. »

## Contrôles et coût

Refus et réparations :

- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[3].el{lbl_v}.at: a text in a figure needs `at`: near an element of the figure
- s1 · s1:reprise_1_partielle · invalide : schema: steps[0]{s1}.beats[1].do[3].el{lbl_v}.in: unknown element 'fig_sol' (not drawn before this point) | schema: steps[0]{s1}.beats[1].do[3].el{lbl_v}.at.near: unknown element 'becher' (not drawn before this point)
- s1 · s1:reprise_2_partielle · invalide : length: situation_schema: step `s1` is the first step and `schema_situation` is true: draw the schema of the situation (a figure) with the data of the statement written on it; the resolution goes on over it
- s1 · s1:reprise_3 · invalide : repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Les données : une masse de deux grammes, une masse molaire de cent cinquante-neuf virgule … ». Each beat says something new
- s1 · s1:escalade · invalide : repeat beats[1]: repeated_beat: this beat says again what an earlier beat said: « Les données : une masse de deux grammes, une masse molaire de cent cinquante-neuf virgule … ». Each beat says something new
- s2_m · suite · invalide : schema: steps[1]: a question step needs a question
- s2 · suite · invalide : answer question: answer says 0.013, computed 0.0125313 (m / M)

Retiré par le code :

- s4 : 's4_mere' left out
- s4 : 's4_fille' left out

- Appels : 13, réparations : 6, escalades : 1
- Durée prévue : 4.7 min (plan), ≈ 4.5 min à la voix
- Coût : 0.1877 $
- Rythme et étiquettes : lesson ≈ 4.2 min of voice (target 3 to 4 min for moyen) ; plan of 4.7 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 16 of 20 gestures aim at what the same beat just wrote ; box: more than one box in s3, s4
