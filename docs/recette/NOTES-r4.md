# Recette du prompt, notes du correcteur indépendant (passe r4)

Captures : `/home/claude/caps4/recette-NN-{debut,milieu,fin}.png` (thème clair). Barème de `docs/recette/ENONCES.md` (Ex. = exactitude, Ri. = richesse visuelle, Li. = lisibilité, Pé. = pédagogie), notes sur 5. La géométrie, le contraste, le LaTeX et les calculs ont déjà été acceptés par le validateur : ici, on juge ce que voit l'élève. Les calculs visibles ont tout de même été refaits à la main : aucune erreur de calcul trouvée.

| N° | Ex. | Ri. | Li. | Pé. | Note |
|---|---|---|---|---|---|
| 01 Équation | 5 | 4 | 4 | 4 | 4 |
| 02 Cône | 5 | 5 | 4 | 4 | 4,5 |
| 03 Poutre | 5 | 4 | 4 | 4 | 4 |
| 04 Pont | 5 | 5 | 4 | 4 | 4 |
| 05 Chute | 5 | 4 | 4 | 4 | 4 |
| 06 Condensateur | 5 | 4 | 4 | 4 | 4 |
| 07 Méthane | 5 | 4 | 5 | 4 | 4 |
| 08 Titrage | 5 | 5 | 3 | 5 | 4 |
| 09 Gradient | 5 | 4 | 3 | 4 | 3,5 |
| 10 Rétropropagation | 5 | 4 | 4 | 4 | 4 |
| 11 Métaphore | 5 | 4 | 4 | 5 | 4 |
| 12 Corbeau | 5 | 4 | 3 | 5 | 4 |
| 13 Offre / demande | 5 | 5 | 3 | 4 | 4 |
| 14 Taxe | 5 | 5 | 4 | 4 | 4,5 |
| 15 Première Guerre | 5 | 3 | 3 | 4 | 3,5 |
| 16 Glycémie | 4 | 4 | 4 | 4 | 4 |
| **Moyenne** | | | | | **4,00** |

---

## 01 — Résoudre 3x + 5 = 20 (4/5)
La balance (3 sacs + 5 billes contre 20 billes) image bien l'équation ; les 5 billes disparaissent des deux côtés, puis vient « Trois sacs pèsent 15 billes. Combien vaut x ? ». Les étapes sont nettes, avec la vérification et la méthode en 3 points.
- La division n'est toujours pas montrée sur la balance : les 15 billes ne sont pas réparties en 3 tas de 5 sous les sacs. Seule l'étiquette devient « un sac = 5 billes ».
- En fin de leçon, « 3x + 5 = 20 » et « 3x = 15 » restent surlignés tous les deux, et le résultat `x = 15/3 = 5` est la seule ligne en police mathématique (MathJax) au milieu de lignes manuscrites : on ne voit pas d'un coup d'œil quelle ligne est le résultat.
- Les « billes » sont dessinées comme des carrés.
- Lecteur : « 15 » s'affiche « l5 » dans la police manuscrite.

## 02 — Cône qui se remplit (4,5/5)
C'est la meilleure scène du lot : le robinet, le filet d'eau, le cône qui se remplit, h et t en direct, la courbe h(t) qui se trace en même temps, les annotations « vite au début » et « puis de plus en plus lent ». La dérivation de la colonne de droite est propre, avec la règle de dérivation en chaîne surlignée.
- En fin de leçon, « vitesse : 0,04 ft/min » (valeur en direct à h = 9,8) est juste sous « dh/dt|h=5 ≈ 0,16 ft/min ». Sans la mention « à h = 9,8 ft », l'élève voit deux vitesses qui se contredisent.
- Le point h = 5 n'est pas marqué sur la courbe, et la tangente n'est pas tracée. Pourtant, la voix dit « c'est la pente de la courbe en ce point ».
- La cote « 4 ft » flotte au-dessus du cône, loin du rayon en pointillés, et le filet d'eau la frôle. Le résultat est aussi écrit deux fois (en haut au centre et en bas à droite).

## 03 — Poutre sur deux appuis (4/5)
Le schéma est correct (appui fixe, appui à rouleaux, cotes 2 m, 4 m et 6 m). Les flèches R_A et R_B ont des longueurs proportionnelles (20 contre 10 kN) et passent au vert une fois calculées. Les 4 questions sont bien dosées.
- Le bras de levier n'est jamais imagé : pas d'arc de moment autour de A, et la cote de 6 m n'est pas mise en évidence au moment de « R_B × 6 ».
- L'étiquette « R_A = 20 kN » est placée sous la queue de la flèche et touche presque la cote de 2 m. Le quart supérieur droit reste vide alors que les équations sont tassées en bas à droite.

## 04 — Camion sur un pont (4/5)
Scène riche : le camion avance, la question « R1 augmente / diminue » arrive au bon moment, puis le diagramme M sous le camion (parabole en pointillés) et le maximum de 500 kN·m au milieu. Tout est exact.
- Le triangle gris (M(x) pour le camion au milieu) n'a aucune étiquette. Un élève le confond facilement avec la courbe enveloppe en pointillés, alors que ce sont deux notions différentes.
- Au milieu de la leçon, on ne voit pas les flèches R1 et R2 sur le pont : les « R1/R2 qui changent » de l'énoncé n'apparaissent qu'à la fin, figées à 50 kN. Elles sont rouges comme la charge P, alors que ce sont des forces de sens opposé.
- La ligne « R1 = 50 kN   a = 10 m » mélange deux couleurs et deux objets, et l'étiquette de l'axe « M (kN·m) » est collée à la cote a.

## 05 — Chute libre (4/5)
L'ensemble est juste et clair : la bille qui tombe, le repère z avec le poids P, puis les deux graphes z(t) et v(t) qui finissent au point d'arrivée.
- Le calcul clé (20 − 4,9 t² = 0, donc t = √(20/4,9)) n'est visible que dans la miniature : le tableau final n'a que les résultats.
- Le tableau final affiche « t = 2,02 s » (compteur) puis « Durée : t ≈ 2,0 s » juste en dessous, deux valeurs pour la même grandeur. L'instant d'arrivée n'est pas reporté en pointillés sur l'axe t des deux graphes.
- La même scène (rebord, bille, cote de 20 m) est redessinée sur les 3 tableaux, et la moitié basse du centre reste vide.

## 06 — Charge d'un condensateur (4/5)
Le circuit est correct (sens du courant juste), avec la loi des mailles et la solution surlignée. La courbe montre E en asymptote, τ, 63 %, la tangente à l'origine qui coupe E en τ, et u_C en direct à 500 ms.
- La tangente à l'origine (violette) n'a pas d'étiquette, et son tracé tremblé la fait ressembler à une mesure plutôt qu'à une droite.
- Les polices alternent ligne par ligne (MathJax / manuscrit, « uC (V) » sur l'axe sans indice, mais « u_C » en MathJax ailleurs).
- Le circuit n'a pas d'interrupteur, alors que la charge « commence à t = 0 ». Le tiers inférieur reste vide.

## 07 — Combustion du méthane (4/5)
Les modèles moléculaires sont lisibles, avec une légende des couleurs. Le tableau de comptage C/H/O gauche/droite surligne l'oxygène. Les molécules se dédoublent (2 H₂O, puis 2 O₂), et le piège de l'indice et du coefficient est posé en question.
- Le comptage n'est jamais fait sur le dessin (pas de numéro sur les atomes, pas de regroupement) : il reste dans un tableau à côté. Les mots « on compte les atomes » sont donc peu imagés.
- Le tableau final perd le tableau de comptage. Le bilan « 1 C, 4 H et 4 O » est en texte seul et s'affiche « l C » (police).
- Le dernier tableau laisse le bas vide sur un tiers de la hauteur.

## 08 — Titrage acide éthanoïque / soude (4/5)
La scène est très bonne : la burette se vide, le bécher se remplit, la courbe pH(V) se construit avec V et pH en direct, la question « saut brusque ? » arrive juste avant le saut, puis viennent la demi-équivalence et le pKa ≈ 4,8 avec les pointillés. Les valeurs sont justes (pH initial ≈ 2,9 ; pH à l'équivalence ≈ 8,7).
- L'étiquette « pH-mètre » est collée au robinet de la burette, et non à la sonde dans le bécher (placement « au-dessus de la sonde »). L'élève lit que la burette est le pH-mètre.
- La burette n'a jamais l'étiquette « burette ». « pKa ≈ 4,8 » est écrit deux fois à droite.

## 09 — Descente de gradient (3,5/5)
Plus riche que la passe précédente : la bille sur la courbe de coût, l'exemple à la main J′(0) = −6, les itérations 0 → 3, et (sur le tableau 3, en miniature) η trop petit / trop grand côte à côte.
- Sur le tableau final, l'étiquette d'itération « 3 » touche le texte « creux : J = 1, pente 0 », ce qui se lit « 3 creux ». Ce texte est en plus loin de la bille rouge qu'il décrit.
- Les numéros 0, 1, 2, 3 sur les points ne sont jamais expliqués au tableau (w₀, w₁…). Le « 0 » à côté du point w = 0 se lit comme une valeur de J ou de w.
- Au tableau 2, J′(w) est manuscrit et J′(0) est en MathJax, deux lignes consécutives dans deux polices. Le cas « η trop grand : ça diverge » n'est plus visible à la fin, sauf dans le texte.

## 10 — Rétropropagation (4/5)
Gros progrès : le réseau 2-3-1, les flèches rouges de la passe arrière, les formules passe avant / passe arrière en deux colonnes, puis un exemple chiffré sur une chaîne x → h → ŷ → L (δ₂ = 2, δ₁ = 6, ∂L/∂w₁ = 12, mise à jour avec η = 0,01) et le piège de la ReLU éteinte. Tout est exact.
- Au tableau 2, les flèches rouges se croisent et doublent les liaisons grises : on ne suit pas une flèche donnée de h_i à x_j.
- Le code couleur n'est pas tenu : ∂L/∂w₂ est en rouge, ∂L/∂w₁ en vert. Les formules disent σ(z) alors que l'exemple utilise une ReLU sans le dire au tableau (et les biais nuls ne sont pas écrits).
- Lecteur : « z = l, h = l », « cible y = l » (le chiffre 1 ressemble à la lettre l, à côté d'une variable h).

## 11 — Comparaison et métaphore (4/5)
Paul et le lion imagent bien l'idée, avec le tableau comparé/outil/comparant/point commun, le schéma « est … comme » contre « est », le tableau des pièges (« comme il pleut », miniature) et deux questions de reconnaissance. La pédagogie est solide.
- Au début, les phrases sont écrites avec de grands trous entre les mots (réservés aux annotations), ce qui les rend étranges avant l'arrivée des annotations.
- Les deux schémas « Comparaison » et « Métaphore » ne sont alignés ni en taille ni en position.
- Le tableau final a des retours à la ligne orphelins (« outil » seul sur sa ligne, « à…) »). Le lion occupe la moitié du tableau sans rien imager de « fort », et le bras levé de Paul traverse sa tête.

## 12 — Le Corbeau et le Renard (4/5)
La scène initiale est vivante (arbre, corbeau avec fromage, odeur en pointillés vers le renard). Le discours du renard est annoté (titre de noblesse, ironie de « sans mentir », rime ramage/plumage), suivi de 4 bonnes questions et d'un plan en deux parties avec une problématique. Le fromage passe bien du bec du corbeau à la gueule du renard.
- Les annotations de droite au tableau 2 sont en escalier (abscisses de 490 à 690 px), sans trait vers le mot commenté, et « visée » est orpheline sur sa ligne.
- Le plan final est maigre (2 × 2 sous-parties d'une ligne), et la moitié basse est occupée par les deux animaux, qui n'apportent plus rien.
- Le sens des surlignages jaunes du début (vers 1 et 3) n'est jamais dit.

## 13 — Équilibre offre / demande (4/5)
Le marché aux fraises (vendeur, acheteurs, puis canicule avec un acheteur de plus) image bien le choc. Les courbes sont justes (E = 50 t ; 5 €, E′ = 65 t ; 6 €), avec la flèche de déplacement D → D′ et la distinction entre « glisser le long de » et « déplacer ».
- Le tableau final calcule « 125 − 10p = 15p − 25 » sans montrer d'où vient 125 − 10p : la nouvelle demande n'est écrite nulle part, et la note de données n'est plus visible.
- Les étiquettes « D » et « D′ » flottent en haut, loin de leurs droites, et « D » est plus près de la flèche de déplacement que de la droite en pointillés.
- Lecteur : « l25 − l0p = l5p − 25, donc 25p = l50 » se lit très mal.

## 14 — Taxe unitaire (4,5/5)
Exemplaire sur le fond : l'offre se décale de 20 € (flèche), puis les aires sont colorées (SC, SP, État, perte sèche) et le bilan est chiffré (1 500 € contre 1 600 €). Tout est exact.
- Le triangle rouge de la perte sèche n'a pas d'étiquette sur le graphe : seule la couleur du texte à droite le relie.
- Q = 30, 70 € et 50 € ne sont pas reportés sur les axes (pas de pointillés de lecture). Le segment bas de « Offre + taxe » reste visible en transparence à travers le rectangle État.
- Aucun encadré « À toi » n'apparaît sur les captures du milieu (l'élève n'est pas sollicité visuellement pendant le décalage). Au milieu, la moitié droite est vide.

## 15 — Causes de la Première Guerre mondiale (3,5/5)
Les faits sont justes (Italie dans la Triple Alliance mais neutre en 1914, Belgique et Serbie à part, frise des tensions en miniature, métaphore de la poudre et de l'étincelle).
- La « carte des alliances » est un schéma de boîtes reliées, à peine géographique, et non une carte. La scène de Sarajevo se réduit à une voiture et deux bonshommes immobiles.
- Lien France–Russie : son tracé coudé traverse la liaison en pointillés Allemagne–Italie. Au tableau final, « Sarajevo » est posé sur la liaison Autriche-Hongrie–Italie (on croit qu'il la nomme). Enfin, « Triple Alliance » est écrit sous l'Italie, plus près de la Serbie que de l'Allemagne.
- Il n'y a aucun lien Russie–Serbie, alors que c'est l'enchaînement clé posé en question. Le gris de la Belgique et de la Serbie n'a pas de légende, et « neutre en 1914 » disparaît au tableau final.

## 16 — Régulation de la glycémie (4/5)
La jauge de glycémie est en direct, avec la courbe sur 8 h et la zone normale de 0,7 à 1,1 g/L, la boucle capteur → pancréas → hormone → effecteurs, puis le résumé avec les flèches insuline ↓ et glucagon ↑ et le piège glucagon ≠ glycogène.
- La courbe a une cassure (angle vif) à t ≈ 4,5 h. Au moment de l'« effort », la glycémie ne sort pas de la zone normale (minimum ≈ 0,75), alors que le texte dit « Trop bas : glucagon ».
- Le retour à la normale après le repas prend ≈ 4 h et le pic monte à 1,4 g/L : c'est plausible mais lent pour un sujet sain (souvent < 3 h).
- Au tableau 2 (« Trop de sucre »), la jauge affiche 1,00 g/L à côté de « glycémie trop haute ». Les boîtes ont des retours à la ligne maladroits (« foie, muscles : / captent le / glucose », « le / foie stocke »), et « repas » n'est jamais dessiné.

---

## Défauts récurrents

### Prompt (contenu généré)
1. **Étiquettes placées sur le mauvais objet ou collées à un autre texte** : « pH-mètre » sur la burette (08), « 3 creux » (09), « Sarajevo » sur une liaison (15), D/D′ loin de leurs droites (13), « 4 ft » loin du rayon (02), triangle gris et perte sèche sans étiquette (04, 14). Le placement « près de / au-dessus de » sans trait de rappel ne suffit pas.
2. **Le tableau final perd ce qu'il faut pour comprendre** : le calcul clé n'est plus que dans la miniature (05), la source de 125 − 10p n'est pas visible (13), le tableau de comptage disparaît (07), tout comme la légende « neutre en 1914 » (15). À l'inverse, la même scène est redessinée d'un tableau à l'autre (05, 07) et le bas de l'écran reste souvent vide.
3. **Deux polices dans une même suite de calculs** (MathJax / manuscrit, 01, 06, 09, 10) et des couleurs non tenues (10 : ∂L/∂w₂ rouge contre ∂L/∂w₁ vert ; 04 : réactions rouges comme la charge ; 01 : deux lignes surlignées). L'œil ne sait plus quelle ligne est le résultat.
4. **Mots encore peu imagés aux moments clés** : division sur la balance (01), bras de levier (03), comptage sur les molécules (07), carte (15), tangente et point h = 5 (02).
5. **Doublons et valeurs en direct sans contexte** : « vitesse 0,04 » sous « 0,16 » (02), « t = 2,02 s » puis « t ≈ 2,0 s » (05), pKa écrit deux fois (08), résultat écrit deux fois (02).

### Lecteur (rendu)
1. **Police manuscrite : le chiffre 1 ressemble à la lettre l** (« l5 », « l25 − l0p », « z = l, h = l », « l C », « l g/L ») : c'est le défaut le plus répandu (01, 07, 10, 12, 13, 16). Il est grave quand une variable l ou h est à côté (10).
2. **Retours à la ligne orphelins** dans les colonnes et les boîtes (« outil », « à…) », « visée », « le / foie stocke », « captent le / glucose ») : la largeur de coupure ne tient pas compte de la ponctuation.
3. **Tracé tremblé appliqué aux droites mathématiques** (tangente de 06) et cassure dans une courbe (16).
4. **Ordre d'affichage et transparence** : le segment d'« Offre + taxe » se voit à travers le rectangle État (14), et le bras de Paul traverse sa tête (11, symbole).
5. Les captures « milieu » de 01, 04, 08, 09 et 12 sont en 1488 × 837 au lieu de 1600 × 900. C'est un défaut du banc de capture, pas du lecteur, à surveiller.

---

## Moyenne des notes globales

**4,00 / 5** (16 scénarios ; 2 × 4,5, 12 × 4, 2 × 3,5).
