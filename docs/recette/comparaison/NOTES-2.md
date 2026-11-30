# Notation à l'aveugle, 2e passage de S08b (01/12/2026)

Lettres : P = Sonnet 5.5 effort bas, Q = Opus 5.5 effort bas, R = Sonnet 5.5 effort moyen (leçons du 1er passage, servent d'ancre).

# Notation à l'aveugle — comparaison 2, lot 1 (énoncés 01, 02, 04, 06)

Barème commun (chaque critère sur 5) : **Ex.** exactitude, **Ri.** richesse visuelle (scène vivante, variables liées, couleurs), **Li.** lisibilité (chevauchements, tailles, rendu des formules), **Pé.** pédagogie (questions au bon moment, indices). Note globale sur 5, demi-points permis.

Remarques générales :
- Aucun scénario « partiel » détecté sur ces 4 énoncés : pour les 12 fichiers, la liste `plan` du header et les `steps` coïncident.
- Aucune lettre en échec : les 3 lettres ont leurs 3 captures pour 01, 02, 04 et 06.
- Le post-it « Données » est replié (titre seul) sur toutes les captures, alors que ses lignes sont bien remplies dans le JSON de chaque lettre : c'est un effet du rendu, pas un défaut du modèle. Je ne l'ai pas compté.

## 01 — Résoudre 3x + 5 = 20 (simple)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Défaut ou qualité saillante |
|---|---|---|---|---|---|---|
| P | 5 | 2 | 4 | 3 | **3** | La « balance » se réduit à deux barres grises sans pivot ni objets. La vérification (3×5+5 = 20) est seulement dite, pas posée en question comme le demande l'énoncé. |
| Q | 5 | 5 | 5 | 4 | **4,5** | Vraie balance avec pivot, trois boîtes x et un poids 5. Le 5 disparaît des deux plateaux, puis les boîtes deviennent « 5 ». Une question à choix et une question numérique. La vérification est faite en explication, pas en question. |
| R | 5 | 2 | 3 | 5 | **3,5** | Seule lettre à poser une vraie question de vérification (3×5+5 ?). Mais la balance est faite de deux barres plates, et au milieu le plateau gauche a perdu son 5 alors que le droit affiche encore 20 : incohérence visuelle. |

## 02 — Réservoir conique, dh/dt quand h = 5 ft (complexe)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Défaut ou qualité saillante |
|---|---|---|---|---|---|---|
| P | 5 | 2 | 4 | 3 | **3** | Calcul juste (1/2π ≈ 0,16 ft/min), mais aucune courbe h(t) et le ralentissement n'est jamais montré. Le cône ne se remplit pas de façon animée, et il n'y a qu'une seule question, en fin de leçon. |
| Q | 5 | 5 | 4 | 5 | **5** | Robinet, eau qui monte liée à la courbe h(t). Les valeurs vivantes sont justes (h = 8,4 ft → dh/dt ≈ 0,06). Trois questions bien placées : ralentit-elle ? r(h) ? dh/dt ? L'étiquette « h » est un peu loin à gauche. |
| R | 5 | 4 | 4 | 4 | **4** | Scène presque aussi vivante que Q (robinet, courbe h(t), dimension 5 ft au bilan). L'étiquette « …puis lent » flotte loin de la courbe, sans son pendant « vite d'abord » visible. Deux questions. |

## 04 — Camion de 100 kN sur un pont de 20 m, moment max (complexe)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Défaut ou qualité saillante |
|---|---|---|---|---|---|---|
| P | 5 | 1 | 3 | 3 | **2,5** | Pas de camion (une simple flèche), pas de flèches de réaction et aucun diagramme M(x) : l'essentiel attendu au tableau manque. « R_A » s'affiche en texte brut, et l'étiquette « a = 5 m » est décalée de sa cote. Les résultats sont justes (75 kN, 500 kN·m). |
| Q | 5 | 5 | 4 | 5 | **5** | Le camion avance, les flèches R_A et R_B changent de longueur (90 et 10 kN à a = 2 m) et M(a) se trace pendant le passage, jusqu'au sommet PL/4. Trois questions progressives. Les flèches de réaction sont un peu détachées des appuis. |
| R | 5 | 4 | 4 | 4 | **4** | La parabole M(x) complète est juste et bien lisible, mais elle est tracée sur une autre page que le camion : on ne voit plus le lien entre la position du camion et la courbe. « RA » et « RB » sont en texte brut. |

## 06 — Charge d'un condensateur RC (complexe)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Défaut ou qualité saillante |
|---|---|---|---|---|---|---|
| P | 4 | 2 | 3 | 3 | **2,5** | Symboles faux : le générateur est un rectangle vide et le condensateur un rectangle bleu plein. u_C = E(1 − e^(−t/τ)) est écrit en texte brut, sans asymptote E, et le circuit disparaît dès la page 2. Le point (τ ; 3,16 V) est juste. |
| Q | 5 | 5 | 4 | 4 | **4,5** | Symboles corrects, u_C vivant sous le circuit (0,00 puis 4,97 V) et lié à la courbe tracée en direct. Asymptote en pointillés, τ marqué avec sa projection, bilan 63 % / 5τ. « u_C » reste en texte brut dans les étiquettes. |
| R | 5 | 4 | 4 | 5 | **4,5** | Seule lettre à établir l'équation différentielle (E = Ri + u_C, puis RC·du/dt + u_C = E). Tangente à l'origine, asymptote et flèche vers u_C(τ) ≈ 3,16 V. En revanche, pas de valeur vivante sur le circuit, et l'étiquette « E = 5 V » flotte sous l'asymptote. |

## Moyenne par lettre (4 énoncés)

| Lettre | 01 | 02 | 04 | 06 | Moyenne /5 |
|---|---|---|---|---|---|
| P | 3 | 3 | 2,5 | 2,5 | **2,75** |
| Q | 4,5 | 5 | 5 | 4,5 | **4,75** |
| R | 3,5 | 4 | 4 | 4,5 | **4,0** |

# Notation à l'aveugle — énoncés 09, 10, 12, 15 (lettres P, Q, R)

Barème : Ex. = exactitude, Ri. = richesse visuelle, Li. = lisibilité, Pé. = pédagogie (chacun sur 5), puis note globale sur 5. Même barème pour les trois lettres. Un scénario partiel (étape retirée) perd des points en pédagogie et dans la note globale. Une lettre sans capture compte comme « échec » (0).

## 09 — Gradient descent (L3)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Point saillant |
|---|---|---|---|---|---|---|
| P | 5 | 3 | 4 | 3 | **3** | Itérations justes (x1 = 1,8 ; x2 = 2,52 ; x3 = 2,808), points posés sur la parabole, mais **aucun learning rate trop grand / trop petit** (attendu de l'énoncé) ; une seule question ; flèche « pas » horizontale, détachée de la courbe. |
| Q | 5 | 5 | 4 | 5 | **4,5** | Très complet : tangente et valeur de la pente liées à θ, exemple J = θ² (θ1 = 3,2), puis η = 1,1 avec un zigzag qui diverge (θ1 = −4,8, θ2 = 5,76, calculs justes) ; 3 questions bien placées. Étiquettes θ0/θ1 un peu éloignées de leurs points. |
| R | — | — | — | — | **échec** | Pas de capture ni de scénario. |

## 10 — Rétropropagation, une couche cachée (M1)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Point saillant |
|---|---|---|---|---|---|---|
| P | 5 | 2 | 4 | 3 | **3** | Formules justes (δ2 = ŷ − y, δ1 = (W2ᵀδ2) ⊙ σ′(z1), ∂L/∂W1 = δ1xᵀ) et bonne question sur σ′ = 0, mais le réseau disparaît pendant le calcul : **aucun gradient ne remonte sur le graphe** (seulement « arrière : δ2 → δ1 » en texte). Tableau très vide. |
| Q | 3 | 1 | 3 | 0 | **1** | Leçon réduite à une seule étape : le réseau dessiné et un post-it « Notations » vide. **Pas de rétropropagation, pas de question.** Quasi-échec. |
| R | 5 | 3 | 3 | 4 | **3,5** | Règle de la chaîne écrite en entier, 2 questions (sens du calcul, puis un calcul ∂L/∂W2 = −0,1 juste). Mais les flèches δ1/δ2 sont **dessinées loin sous le réseau** (y ≈ 740), sans lien visuel avec les couches. |

## 12 — « Le Corbeau et le Renard » : la stratégie du renard (scénario partiel : P)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Point saillant |
|---|---|---|---|---|---|---|
| P | 4 | 3 | 3 | 2 | **2,5** | **Partiel (s3 retiré).** Schéma en chaîne clair (compliment → vanité → chant → fromage), mais dans la synthèse le corbeau flotte sans arbre et **garde le fromage au bec** alors que le texte dit « le fromage tombe ». Une seule question, de récitation (compléter la morale). Pas de plan de commentaire. |
| Q | 5 | 4,5 | 4,5 | 4 | **4** | La plus belle scène : arbre, branche, corbeau et renard dessinés avec soin, citations encadrées et annotées (titre noble, exclamations), fromage qui tombe aux pieds du renard. Bonne question sur l'hyperbole du « phénix ». Mais **ni morale ni plan possible** : la leçon s'arrête à la chute du fromage. |
| R | 4,5 | 3 | 4 | 3,5 | **3,5** | Le parcours le plus complet (4 temps, analyse du « si », morale, « honteux et confus »), mais les personnages sont réduits à des ellipses. Les 3 QCM ont tous la bonne réponse en A, avec des leurres trop faciles. Petite incohérence : « quatre temps » au tableau, puis « trois gestes » dans le bilan. Citation « Et bonjour » au lieu de « Hé ! bonjour ». |

## 15 — Causes de la Première Guerre mondiale (lycée) (scénario partiel : R)

| Lettre | Ex. | Ri. | Li. | Pé. | Note /5 | Point saillant |
|---|---|---|---|---|---|---|
| P | 4,5 | 2,5 | 3,5 | 2,5 | **3** | Frise 1871–1914 et chaîne de l'engrenage, mais un tableau remplace la carte, et **la question « quel pays appartient à la Triple Entente ? » est posée alors que la réponse est affichée dans le tableau**. Dates de la frise sans légende sur l'axe. |
| Q | 4,5 | 4,5 | 4,5 | 4,5 | **4,5** | Ouverture narrative (Sarajevo, personnages), carte schématique des blocs, frise de l'été 1914 juste (28/07, 1/08, 3/08, 4/08), métaphore de la poudrière, 4 questions dont le piège cause immédiate / causes profondes ; neutralité italienne et belge bien expliquées. La carte reste faite de rectangles. |
| R | 4,5 | 3 | 4 | 3,5 | **3** | **Partiel (s5 retiré).** Bonne idée pédagogique : la Russie est retirée de l'arbre des alliances pour la faire chercher. Synthèse causes → guerre lisible. Mais la frise n'a que 2 points, il n'y a pas de carte et les traits de l'arbre sont mal raccordés. |

## Moyennes par lettre

| Lettre | 09 | 10 | 12 | 15 | Moyenne (échec = 0) | Moyenne sur les leçons rendues |
|---|---|---|---|---|---|---|
| P | 3 | 3 | 2,5 | 3 | **2,9** | 2,9 (4/4) |
| Q | 4,5 | 1 | 4 | 4,5 | **3,5** | 3,5 (4/4) |
| R | échec | 3,5 | 3,5 | 3 | **2,5** | 3,3 (3/4) |
