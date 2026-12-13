# Relecture Q4 (2026-12-12), lot A : maths, physique, chimie (12 leçons)

AVANT = Q3 (notes reprises de `q3-2026-12-12/NOTES-A.md`, non renotées). APRÈS = Q4 (`q4-2026-12-12/`).
Notes sur 5. Ex = exactitude, Cou = couverture, Niv = niveau, Cla = clarté, Q = questions, Tab = tableau, Péda = pédagogie de fond, Méth = méthode et calculs, Sch = schématisation (exercice : situation ; notion : figure de la notion), Anim = animations et gestes, Val = valeur ajoutée visuel + voix face à un chat texte.

| Leçon | Ex | Cou | Niv | Cla | Q | Tab | Péda | Méth | Sch | Anim | Val | Global | AVANT | Évolution |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| maths-college | 5 | 5 | 4 | 4 | 3 | 3 | 4 | 4 | 3 | 3 | 3 | 3,5 | 2,5 | mieux |
| maths-lycee | 4 | 3 | 4 | 4 | 3 | 4 | 4 | 3 | 4 | 4 | 4 | 3,5 | 3,5 | pareil |
| maths-lycee-exo | 4 | 3 | 4 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2,5 | mieux (léger) |
| maths-sup | 4 | 2 | 3 | 2 | 2 | 2 | 2 | 3 | 1 | 1 | 1,5 | 2,5 | 2,5 | pareil |
| physique-college | 2 | 3 | 4 | 3 | 2 | 3 | 3 | 3 | 2 | 2 | 2 | 2,5 | 3 | moins bien |
| physique-lycee | 3 | 2 | 2 | 3 | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 3 | moins bien |
| physique-lycee-exo | 3 | 5 | 4 | 4 | 3 | 4 | 4 | 4 | 4 | 3 | 3,5 | 3,5 | 3 | mieux |
| physique-sup | 4 | 5 | 3 | 4 | 3 | 3 | 3 | 4 | 3 | 2 | 3 | 3,5 | 3 | mieux |
| chimie-college | 3 | 3 | 4 | 4 | 2 | 4 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | pareil |
| chimie-lycee | 4 | 3 | 4 | 3 | 2 | 4 | 4 | 3 | 4 | 3 | 3 | 3 | 3,5 | moins bien (léger) |
| chimie-lycee-exo | 4 | 5 | 4 | 4 | 3 | 3 | 3 | 4 | 3 | 3 | 3 | 3,5 | 3 | mieux |
| chimie-sup | 4 | 4 | 4 | 4 | 2 | 3 | 4 | 4 | 3 | 2 | 3 | 3,5 | 2 | mieux |

---

## Leçon par leçon

### maths-college : 3(x − 2) = 5x + 4 (4e) : 3,5/5 (AVANT 2,5) : mieux
L'exercice est enfin mené au bout : x = −5, puis la vérification des deux membres (−21 = −21). L'élève choisit deux fois la démarche (développer, soustraire 5x des deux côtés) et chaque erreur barrée a une vraie raison.
- Défauts :
  1. La division par −2, le pas qui résiste en 4e, n'est jamais posée en méthode. La voix donne déjà le premier geste : « j'ajoute six des deux côtés ».
  2. La balance ne reçoit que des étiquettes et ne penche jamais. La phrase « la balance penche » n'est jamais dessinée.
  3. Du remplissage : la « Méthode » est écrite deux fois (fin de l'étape 2 et début de l'étape 3). « 3 × x et 3 × (−2) » est posé juste avant la question de développement. Les titres sautent de « 1. » à « 2. Vérifier ». Le niveau trouvé est encore « lycee ».
- Fil rouge : partiel (étiquettes ajoutées dans la balance). Gestes sur ce qu'on vient d'écrire : 11 sur 15. Méthode proposée par l'élève : oui, deux fois.

### maths-lycee : la dérivée (1re) : 3,5/5 (AVANT 3,5) : pareil
Les deux défauts d'AVANT sont corrigés : la sécante tourne vraiment (`animate h → 0.05`) et la pente limite 2 est trouvée par l'élève. Le graphique reste le fil rouge jusqu'au bout. Mais la leçon s'appelle « la dérivée » et ne nomme jamais le résultat.
- Défauts :
  1. La notation f′(a) et le mot « nombre dérivé » n'apparaissent jamais. L'objectif « Lire le signe de la dérivée » est absent, alors que l'étape 5 s'intitule « Lire la dérivée sur la courbe ».
  2. L'erreur de l'étape 3 ne réfute rien : avec une durée de 1, « ne pas diviser » donne aussi 3 (« Erreur fréquente : diviser par rien, ou ne pas diviser »).
  3. Trois questions de calcul à une opération à la suite. La voiture de l'étape 1 n'est plus reprise.
- Fil rouge : oui (le graphique, avec de nouveaux points et sécantes). Gestes : 6 sur 10.

### maths-lycee-exo : suite arithmético-géométrique (Tle) : 3/5 (AVANT 2,5) : mieux (léger)
La figure est revenue : droite u = 6, u₀ puis u₁ placés, flèche d'écart v₀. Les questions 1, 2 et la limite sont traitées, avec v_n = −4 × 0,5ⁿ. Mais la formule explicite de u_n manque encore et la limite est donnée dès l'étape 1.
- Défauts :
  1. u_n = 6 − 4 × 0,5ⁿ n'est jamais écrit. Le code a refusé la formule (`answer_given`), puis personne ne l'a remise : le tableau garde seulement « u_n = v_n + 6 ».
  2. La réponse arrive avant la question. L'étape 1 dit « Ici il vaut 6 […] la valeur que visent les termes », et la dernière question demande la limite (6). Le point fixe n'est plus justifié (L = 0,5L + 3 a disparu).
  3. La question de méthode porte sur le pas le plus facile (« De proche en proche »). La factorisation 0,5(u_n − 6), le vrai pas qui résiste, est faite par le tuteur, et la question de raison se lit dans la règle. u₂ est calculé par le tuteur. Les titres ne suivent pas le contenu (« 3) Expression de uₙ » demande la raison).
- Schéma à l'étape 1 : oui (droite à 6). Fil rouge : partiel (u₂ jamais placé, flèche annotée mais pas redessinée). Méthode proposée par l'élève : oui, sur Q1 seulement.

### maths-sup : diagonaliser A puis Aⁿ (L2) : 2,5/5 (AVANT 2,5) : pareil
Il n'y a plus de calcul en QCM, et une question de méthode bien choisie (det(A − λI) = 0) a été ajoutée. Mais **P⁻¹ et Aⁿ ne sont toujours pas calculés** : la leçon finit sur det P = 3. L'ordre des étapes est devenu illogique.
- Défauts :
  1. Aⁿ manque toujours, alors que c'est la demande finale de l'énoncé. Le résultat encadré de la sous-question est « det P = 3 ».
  2. L'étape 4 demande le terme constant du polynôme, qui est déjà au tableau : « (λ − 2)(λ − 5) » et λ² − 7λ + 10 ont été écrits à l'étape 3. Les résultats encadrés sont nus : « **Résultat :** 2 », « **Résultat :** 1 ».
  3. Il n'y a aucune figure, alors que le code signale « the exercise draws nothing at step 1 » : le refus « exercice sans schéma » n'a pas joué ici. Questions à une opération : y = −2·1, y = 1, det P. Gestes : 17 sur 19 sur ce qu'on vient d'écrire.
- Méthode proposée par l'élève : oui (une fois, sur le bon pas).

### physique-college : masse et poids (3e) : 2,5/5 (AVANT 3) : moins bien
Le sac de 1 kg est dessiné et la flèche P y est posée. Mais une nouvelle erreur de fond contredit la leçon, et le poids sur la Lune n'est toujours pas calculé.
- Défauts :
  1. Erreur de fond nouvelle : « un sac de sucre de 1 kg pèse 1 kg sur Terre comme sur la Lune ». C'est justement la confusion masse/poids que la leçon doit défaire. Plus loin, la solution parle de « la masse reste 60 kg » pour ce même objet.
  2. La réponse est donnée avant la question, deux fois : « la Lune attire moins fortement » est écrit avant la question « plus petit ? », et « g dépend de l'astre » avant le QCM sur ce qui change.
  3. g Lune = 1,6 N/kg est donné, mais 96 N n'est jamais calculé et la flèche P ne raccourcit jamais. 588 N est accepté avec une tolérance de 0. Le titre de l'étape 3 recopie celui de l'étape 2 (« À toi : Le poids est une force »).
- Fil rouge : non (la figure revient une fois, sans nouveau dessin). Gestes : 12 sur 12 sur ce qu'on vient d'écrire.

### physique-lycee : deuxième loi de Newton (Tle) : 2/5 (AVANT 3) : moins bien
C'est une régression de niveau : retour à « F = m·a » scalaire avec une seule force. Δv⃗, la somme des forces et le référentiel galiléen ont disparu. L'étape 1 est cassée.
- Défauts :
  1. L'étape 1 n'a ni titre ni figure, et le même texte est écrit deux fois (« Accélération a : variation de la vitesse… »). L'étape 2 dit « Reprenons le chariot », qui n'a jamais été présenté. Le contrôle `repeated_beat` n'a vu que la voix, pas le texte au tableau.
  2. La loi est énoncée « $\vec{F} = m\vec{a}$ », sans ΣF⃗ ni référentiel : ce n'est pas l'attendu de Terminale. Il n'y a ni bilan des forces ni poids et réaction sur le chariot.
  3. Les questions sont de niveau collège et la réponse est déjà donnée : a = 6/2 (signalé `one_op`, gardé), puis a = 10/4 (un doublon qui remplit l'étape 6), puis « divisée » juste après « la masse est au dénominateur ».
- Fil rouge : partiel (étiquettes ajoutées sur le chariot). Gestes : 12 sur 12 sur ce qu'on vient d'écrire.

### physique-lycee-exo : résistance et LED (1re) : 3,5/5 (AVANT 3) : mieux
Toutes les sous-questions sont traitées, le schéma porte E, R, U_LED, U_R = ?, le sens de I et P_R = ?. L'élève choisit la démarche (U_R puis loi d'Ohm), puis calcule I et P_R lui-même. Il reste un bogue de calcul.
- Défauts :
  1. Erreur de calcul : « 220 × (0,031)² ≈ 0,22 W » est faux, cela fait 0,21 W. L'indice dit d'utiliser I = 0,031 A, mais la tolérance (0,22 ± 0,005) refuse 0,21 : l'élève qui suit l'indice est compté faux.
  2. L'étiquette du schéma est « U = 2,1 V » et non U_L. La réfutation de R × I (« bien trop grande pour ce petit circuit ») est faible : l'unité aurait été la vraie raison.
  3. Il y a eu une escalade (0,10 $) : trois JSON illisibles sur le circuit de l'étape 1.
- Schéma : oui, données placées. Méthode proposée par l'élève : oui.

### physique-sup : oscillateur amorti (prépa/L1) : 3,5/5 (AVANT 3) : mieux
Les trois sous-questions sont traitées : ω₀ = 20 rad/s, Q = 5 (calculé par l'élève), régime pseudo-périodique, T_a ≈ 0,32 s avec 2 chiffres significatifs demandés. Les valeurs trouvées sont reportées sur la scène.
- Défauts :
  1. Q n'est plus obtenu par identification : « la formule usuelle est Q égale m fois ω₀, divisé par h ». La forme de référence est écrite en h/m et k/m, jamais en ω₀/Q. La définition « Q compare la masse et le frein » est inexacte. Le seuil 1/2 n'est toujours pas justifié.
  2. La réponse est dite avant la question : « où le coefficient de l'accélération vaut un » précède la question de méthode, et « amplitude qui décroît peu à peu » précède le QCM du régime.
  3. La tolérance de T_a (0,32 ± 0,01) accepte 0,31 s, c'est-à-dire l'erreur barrée (2π/ω₀). La réfutation de ω₀ = k/m (« une pulsation se compare à une racine ») est creuse, alors que l'unité s⁻² était la vraie raison. Il n'y a pas de courbe x(t). Faute de frappe : « On a ranges ».
- Fil rouge : partiel (étiquettes m, k, ω₀, Q sur la scène). Méthode proposée par l'élève : oui.

### chimie-college : atome et molécule (4e) : 3/5 (AVANT 3) : pareil
Mieux : l'accroche fausse du sucre a disparu, les ratures portent sur les erreurs, et la figure des briques sert de vrai fil rouge (atome, puis H₂, puis H₂O dans la même figure). Mais les questions restent du classement trivial, et l'une donne sa réponse dans son propre choix.
- Défauts :
  1. La réponse est donnée avant la question : à « Lequel est un atome ? », la bonne réponse est « un atome de carbone (C) ».
  2. La voix dit « comme on le voit ici » pour O₂, mais le dessin d'O₂ a été retiré par le code (`o2a`, `o2b`, `liaison_o2` left out). Les trois briques de l'étape 1 ne sont jamais expliquées.
  3. Il reste le modèle planétaire (« Autour tournent les électrons, sur une orbite »). La règle « Plusieurs lettres […] donc une molécule » est trop large. La transformation chimique est toujours absente.
- Fil rouge : oui. Gestes : 5 sur 9.

### chimie-lycee : tableau d'avancement (1re) : 3/5 (AVANT 3,5) : moins bien (léger)
La recette (crêpes), puis le tableau dessiné dans la même figure avec « 4 − 2x », « 3 − x », « 2x » : l'intuition est bonne, et le piège « O₂ en plus petite quantité » est bien réfuté. Mais la solution de l'étape 3 est vide au tableau, et la ligne finale n'est toujours pas remplie.
- Défauts :
  1. La solution de l'étape 3 est vide : le code a retiré l'erreur et le résultat (`t_err`, `f_h2_1` left out), il ne reste que la voix. La réponse était déjà au tableau (signal `reponse_avant` : « x = 1 » posé sur la case).
  2. La ligne finale (H₂ : 0, O₂ : 1 mol, H₂O : 4 mol) n'est jamais écrite dans le tableau. Les quantités de départ n'ont pas d'unité (« 4 », « 3 »).
  3. Les questions sont faciles : 4 − 2 × 1, puis 2 × 2 juste après « x max vaut deux ». Les œufs et la farine ne sont pas repris. « une d'oxygène » au lieu de dioxygène.
- Fil rouge : oui (le tableau dans la figure). Méthode proposée par l'élève : non (notion).

### chimie-lycee-exo : CuSO₄, concentration, dilution (2nde) : 3,5/5 (AVANT 3) : mieux
Les trois sous-questions sont traitées et justes (0,013 mol, 0,050 mol/L, 20 mL), avec des réfutations par l'unité et « la mère est cinq fois plus concentrée ». Le bécher porte m, V et n = ?. Mais le schéma de dilution a encore disparu, et il y a un bogue de tolérance.
- Défauts :
  1. Bogue de tolérance : la question demande « deux chiffres significatifs », mais 0,0125 ± 0,0003 refuse 0,013. Le code a lui-même imposé 0,0125 (« answer says 0.013, computed 0.0125313 »). Le résultat 2 encadré « 0,05 mol/L » perd un chiffre significatif.
  2. La mère et la fille ont été retirées par le code (`s4_mere`, `s4_fille` left out) : il n'y a ni pipette ni fiole. La voix parle de « la balance, dans une coupelle », qui ne sont pas dessinées.
  3. La question de méthode porte sur m/M, le pas facile. Pour la dilution, la relation C₁V₁ = C₂V₂ est donnée avant la question. Coût élevé : escalade à 0,19 $ (schéma de l'étape 1, puis `repeated_beat`). « Convertir : mL en L, g en g ».
- Schéma : oui (bécher avec données). Méthode proposée par l'élève : oui, sur Q1.

### chimie-sup : pH de l'acide éthanoïque (L1) : 3,5/5 (AVANT 2) : mieux
C'est le plus gros progrès. Le pH (2,9) est calculé, et l'approximation est vérifiée (x/C ≈ 1,3 % < 5 %), avec une réfutation juste (« une valeur petite en valeur absolue ne prouve rien »). L'élève choisit deux fois la démarche.
- Défauts :
  1. Le symbole ⇌ est encore remplacé par ↔ : `\rightleftharpoons` est refusé deux fois, et la règle proposée en Q3 n'a pas été appliquée. L'équation est coupée en deux lignes.
  2. L'autoprotolyse de l'eau n'est ni justifiée ni vérifiée (« Par définition, la concentration en ions oxonium vaut x »), alors que l'énoncé dit « les approximations ».
  3. La réponse est déjà au tableau : « Ka = 10^{−4,8} » est écrit avant la question « Calcule Ka » (signalé `reponse_avant`, non refusé). « Ka ≪ C » est posé avant la question de méthode sur l'approximation. Le résultat affiché « 0,000016 mol/L » n'est pas en écriture scientifique. Coût élevé : escalade à 0,19 $.
- Schéma : oui (bécher étiqueté, flèche de l'eau). Méthode proposée par l'élève : oui, deux fois.

---

## Récapitulatif

| id | Note AVANT (Q3) | Note APRÈS (Q4) | Durée Q3 → Q4 (min, plan) |
|---|---|---|---|
| maths-college | 2,5 | 3,5 | 3,1 → 4,0 |
| maths-lycee | 3,5 | 3,5 | 3,1 → 4,1 |
| maths-lycee-exo | 2,5 | 3 | 3,5 → 5,1 |
| maths-sup | 2,5 | 2,5 | 5,1 → 5,7 |
| physique-college | 3 | 2,5 | 3,3 → 3,8 |
| physique-lycee | 3 | 2 | 4,5 → 4,4 |
| physique-lycee-exo | 3 | 3,5 | 3,8 → 3,3 |
| physique-sup | 3 | 3,5 | 4,0 → 4,4 |
| chimie-college | 3 | 3 | 3,2 → 3,9 |
| chimie-lycee | 3,5 | 3 | 4,2 → 3,9 |
| chimie-lycee-exo | 3 | 3,5 | 3,8 → 4,7 |
| chimie-sup | 2 | 3,5 | 4,2 → 5,0 |
| **Moyenne** | **2,88** | **3,08** | 3,8 → 4,4 |

- Bilan : 6 leçons mieux, 3 pareil, 3 moins bien.
- **Exercices (7)** : 2,64 → **3,29**. Les 6 changements faits par le code pour Q4 ont porté.
- **Notions (5)** : 3,20 → **2,80**. Les 3 baisses sont toutes des notions (physique-college, physique-lycee, chimie-lycee), sans question de méthode pour les tenir.

## Les changements faits par le code pour Q4 ont-ils pris ?
- **Question `methode` (« À ton avis, on fait quoi ? »), puis calcul fait par l'élève** : oui, dans les 7 exercices sur 7 (deux fois dans maths-college et chimie-sup). Mais dans 3 cas sur 7, elle porte sur le pas le plus facile (« De proche en proche », « Diviser m par M ») et non sur celui qui résiste : factorisation, dilution, P⁻¹. Dans 2 cas, la voix suggère la réponse juste avant (physique-sup, chimie-sup).
- **Résultat final encadré par sous-question** : 5 exercices sur 7 complets (AVANT : 8 leçons sur 12 inachevées). Il manque encore Aⁿ et P⁻¹ (maths-sup) et u_n explicite (maths-lycee-exo). Plusieurs encadrés sont nus ou sans intérêt : « Résultat : 2 », « Réponse : De proche en proche ».
- **Refus si la réponse est déjà au tableau** : il joue (4 refus `answer_given`/`one_op`). Il ne regarde ni la voix, ni le texte des choix, ni les signaux `reponse_avant`/`one_op`, qui restent de simples signaux. Effet pervers : le refus a fait disparaître la formule de u_n au lieu de la déplacer dans la solution.
- **Refus d'un exercice sans schéma à l'étape 1** : il a pris dans 6 exercices sur 7. maths-sup est passé avec un simple signal. Là où le refus a joué en réparation (chimie-lycee-exo, chimie-sup), il a déclenché une boucle avec `repeated_beat` qui a fini en escalade.
- **`strike` seulement sur l'erreur** : oui, 12 sur 12, plus aucune rature de texte juste.
- **Notion à 3 questions ou plus** : oui, 5 notions sur 5 (3 ou 4 questions). Mais les questions ajoutées sont souvent des doublons ou des lectures (a = 10/4, « divisée », classements).
- **Image fil rouge déclarée et redessinée** : 9 leçons sur 12 reprennent leur figure, contre 2 sur 12 avant. Souvent, la reprise n'ajoute qu'une étiquette : l'état ne change pas (la balance ne penche pas, la flèche P ne raccourcit pas, il n'y a pas de courbe x(t)). Seuls maths-lycee (sécante animée), chimie-college (atome, puis molécules) et chimie-lycee (le tableau) transforment vraiment leur image.

## Durées (de 3,8 à 4,4 min en moyenne sur le lot)
À peu près la moitié de la hausse vient du fond, la moitié du remplissage.
- **Fond** : les sous-questions sont menées au bout (5 exercices), l'élève choisit la démarche (+45 s par exercice) et les notions ont une troisième question.
- **Remplissage** :
  - le temps « C'est bien ça : j'écris la réponse » recopie la solution dans les 12 leçons, et recopie même une méthode choisie en QCM ;
  - des données sont redites (« Je rappelle que u₀ vaut 2 » vient après deux temps qui le disent déjà) ;
  - des calculs sont refaits : le polynôme de maths-sup (étape 4), a = 10/4 en physique-lycee (étape 6), la « Méthode » de maths-college écrite deux fois.

Le contrôle de rythme signale un dépassement de la cible dans 7 leçons sur 12.

## Ce qui s'est amélioré
1. **Exercices menés au bout** : 5 sur 7 avec toutes les sous-questions (maths-college x = −5 et vérification, chimie-sup pH et vérification, physique-sup Q = 5, chimie-lycee-exo, physique-lycee-exo). AVANT : 8 leçons sur 12 inachevées.
2. **L'élève propose la méthode** : 7 exercices sur 7 (AVANT : 0 sur 12).
3. **Calcul jamais en QCM** : 12 sur 12 (maths-sup n'a plus de polynôme en QCM).
4. **Schéma de la situation avec les données placées** : 6 exercices sur 7 (circuit, bécher, scène du ressort, figure de la suite).
5. **Erreurs de fond d'AVANT corrigées** : 4 leçons (accroche du sucre en chimie-college, sécante statique et f′ non calculé en maths-lycee, pH absent en chimie-sup, Q absent en physique-sup). **Ratures sur du texte juste** : 0 (AVANT : 1).
6. **Fil rouge repris** : 9 leçons sur 12 (AVANT : 2 sur 12).

## Ce qui reste ou a empiré
1. **Réponse donnée avant la question**, par la voix, le texte d'un choix ou le tableau : 9 leçons sur 12 (maths-lycee-exo, maths-sup, physique-college ×2, physique-lycee, physique-sup ×2, chimie-college, chimie-lycee, chimie-sup ×2). Le contrôle ne lit que le tableau, et seulement en refus partiel.
2. **Bogues de tolérance ou de calcul** : 3 leçons, **nouveau et grave**.
   - physique-lycee-exo : 0,21 W, obtenu avec l'indice, est refusé, et le tableau écrit un calcul faux.
   - chimie-lycee-exo : 0,013 mol, demandé avec 2 chiffres significatifs, est refusé.
   - physique-sup : 0,31 s, l'erreur barrée, est accepté.
   - En plus, 588 N est accepté avec une tolérance de 0.
3. **Notions affaiblies** : 3 notions sur 5 en baisse.
   - Niveau : physique-lycee est retombé au niveau collège (F = m·a, une seule force, plus de ΣF⃗ ni de référentiel).
   - Nouvelle erreur de fond : en physique-college, « pèse 1 kg […] sur la Lune ».
   - Calcul annoncé jamais fait : le poids sur la Lune (physique-college, 2e fois de suite), la ligne finale du tableau (chimie-lycee, 2e fois de suite).
   - Notation absente : f′(a) n'est jamais écrite (maths-lycee).
4. **Question de méthode sur le mauvais pas** : 3 exercices sur 7. Les autres questions restent à une seule opération après la formule donnée, dans 9 leçons sur 12.
5. **Visuels retirés par le code** (« left out ») sans que la voix suive : 4 leçons (dilution mère/fille, O₂, solution de l'étape 3 de chimie-lycee, étiquettes du chariot). La voix dit « comme on le voit ici » sur une figure qui manque.
6. **Gestes sur ce qu'on vient d'écrire** : signalés dans 11 leçons sur 12 (de 4/7 à 12/12). Aucune flèche ne relie une donnée du schéma à une formule.
7. **Étape 1 cassée** (texte en double, sans titre ni figure) : 1 leçon (physique-lycee). `repeated_beat` vérifie la voix, mais pas deux textes identiques au tableau.
8. **TeX ⇌ toujours refusé** (chimie-sup, 2 refus) : la règle de Q3 n'est pas appliquée.
9. **Recopie « C'est bien ça : j'écris… »** : 12 sur 12, avec en plus des encadrés vides de sens (« Réponse : Diviser m par M », « Résultat : 2 »).

## Refus et escalades (lot A)
- **37 refus** (Q3 : 43) et **3 escalades** (Q3 : 2) : physique-lycee-exo (0,103 $), chimie-lycee-exo (0,188 $) et chimie-sup (0,192 $).
- **Coût du lot : 0,618 $** (Q3 : 0,353 $). Les 3 escalades en font 0,48 $, soit 78 %. Une escalade coûte maintenant environ 0,19 $, contre 0,10 $ avant.
- Répartition :
  - **chaîne de réparation de l'étape 1 : 17 refus dans 4 leçons**, d'où les 3 escalades. Le texte placé dans une figure n'a pas d'`at`, puis la figure est inconnue en reprise partielle, puis `situation_missing`/`schema_situation`, puis `repeated_beat` contre la version refusée. physique-lycee-exo ajoute 3 JSON illisibles sur le circuit.
  - `answer_given`/`one_op` : 4 ;
  - règles de question (calcul en QCM, solution trop courte, « a question step needs a question ») : 4 ;
  - tolérance ou valeur attendue (tolérance 0, 0,013 contre 0,0125) : 3 ;
  - élément qui n'existe que dans une solution : 3 ;
  - citation de `mark` absente : 2 ;
  - TeX ou largeur de colonne : 2 ;
  - un refus chacun : plage de `h`, `product_letters`.
- La hausse des escalades vient du **refus « schéma à l'étape 1 » combiné à `repeated_beat`** : la réparation régénère l'étape, puis bute sur sa propre version refusée.

## Nouvelles règles de prompt ou de contrôle
1. **Tolérance cohérente (code)** :
   - accepter la valeur arrondie au nombre de chiffres significatifs demandé ;
   - accepter la valeur obtenue avec les résultats intermédiaires arrondis que l'indice donne ;
   - **refuser une tolérance qui accepte la valeur de l'erreur barrée** (calculer `expr` sur l'erreur, si elle est numérique) ;
   - refuser une formule de solution dont le calcul affiché ne tombe pas sur le résultat écrit (220 × 0,031² ≠ 0,22).
2. **« Réponse avant la question » étendu (code)** :
   - lire aussi la voix des temps qui précèdent la question et le texte des choix (un choix qui reprend le mot cherché, comme « un atome de… ») ;
   - transformer les signaux `reponse_avant` et `one_op` en refus ;
   - quand le refus retire un résultat demandé par l'énoncé (u_n), exiger qu'il soit réécrit dans la solution.
3. **Question de méthode sur le pas qui résiste (prompt et code)** : le plan marque, pour chaque sous-question, son « pas qui résiste ». La question `methode` porte sur la sous-question dont l'`expr` a le plus d'opérations, ou sur celle que le plan marque. Elle ne porte jamais sur un pas à une seule formule du cours (m/M, de proche en proche).
4. **Couverture des demandes de l'énoncé (code)** : extraire les verbes de l'énoncé (« en déduire u_n », « puis Aⁿ », « justifier les approximations ») et exiger, pour chacun, un encadré final étiqueté par la sous-question (« 3) u_n = … »). Refuser un encadré nu (« Résultat : 2 ») et la recopie d'un choix de méthode.
5. **Notions : attendus de niveau et calcul mené au bout (prompt)** :
   - donner au plan une liste d'attendus par niveau (Terminale : ΣF⃗, référentiel galiléen, vecteurs ; 1re : notation f′(a) ; 3e : P sur la Lune) ;
   - la notion doit appliquer sa formule au fil rouge jusqu'au nombre (96 N, f′(1) = 2, ligne finale du tableau) ;
   - refuser « pèse » associé à une masse en kg.
6. **Réparer l'étape 1 sans boucle (code)** :
   - en réparation de `situation_missing`, ne demander qu'un ajout (figure et données), pas de régénérer l'étape ;
   - ne pas comparer `repeated_beat` à la version refusée ;
   - refuser deux textes identiques au tableau dans la même étape ;
   - ajouter `\rightleftharpoons` à la liste blanche TeX ;
   - quand le code retire un dessin (« left out »), retirer aussi la phrase de la voix qui le montre (« comme on le voit ici »).
