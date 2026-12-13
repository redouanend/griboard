# Relecture Q4 (lot B) : SVT, informatique, sup ingé (12 leçons), comparée à Q3

Sources : APRÈS = `q4-2026-12-12/<id>.md` ; AVANT = notes de `q3-2026-12-12/NOTES-B.md` (pas renoté).
Notes sur 5. Ex = exactitude, Cou = couverture, Niv = niveau, Cla = clarté, Q = questions, Tab = tableau, Péda = pédagogie de fond, Méth = méthode et calculs, Sch = schématisation des exercices (pour une notion : objet central dessiné), Anim = animations et gestes, Val = valeur ajoutée voix + tableau face à un chat texte.

| id | Ex | Cou | Niv | Cla | Q | Tab | Péda | Méth | Sch | Anim | Val | Global |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| svt-college | 4 | 3 | 4 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| svt-lycee | 3 | 4 | 4 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| svt-lycee-exo | 3 | 3 | 4 | 3 | 3 | 2 | 3 | 4 | 2 | 2 | 2 | 3 |
| svt-sup | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 2,5 |
| info-college | 3 | 2 | 4 | 3 | 1 | 1 | 2 | 2 | 1 | 1 | 1 | 2 |
| info-lycee | 2 | 4 | 4 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 2,5 |
| info-sup | 4 | 3 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| info-sup-sql | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 2 | 2 | 2,5 |
| inge-sup-proba | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 3 | 2 | 3 | 3 |
| inge-sup-signaux | 4 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 4 | 3 | 3 |
| inge-sup-elec | 4 | 3 | 4 | 3 | 3 | 3 | 3 | 4 | 3 | 2 | 3 | 3,5 |
| inge-sup-auto | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 |

Moyennes APRÈS (Q3 entre parenthèses) : Ex 3,4 (3,3) · Q 2,25 (2,2) · Méth 3,1 (3,25) · Sch 2,6 (2,1) · Anim 2,3 (2,3) · **Val 2,5 (2,3)** · Global **2,8 (2,8)** (la moyenne Q3 recalculée sur les notes globales de NOTES-B vaut 2,79, et non 2,9).

Constat d'ensemble : les contraintes du code ont pris **sur la forme** : les 6 exercices ont un schéma à l'étape 1 et au moins une question `methode`, presque plus aucune affirmation juste n'est barrée (1 cas contre 5), les notions ont 3 ou 4 questions, et l'élève refait de vrais calculs dans 3 exercices (Poisson, −16 dB, taux de recombinaison). Mais **le fond pédagogique n'a pas bougé** : la réponse est encore donnée avant la question dans 11 leçons sur 12 (surtout par la voix), les sous-questions oubliées restent les mêmes (V(X), Bode, crossing-over, requête complète), le fil rouge est « repris » surtout par des étiquettes ajoutées, et une nouvelle erreur de fond importante apparaît en info-lycee. Note moyenne inchangée.

---

## Fiches par leçon

### svt-college : photosynthèse (3/5) · avant 3 · **pareil**
Mieux : la feuille sert de vrai fil rouge (étapes 2 à 5 : flèches CO₂, eau, lumière, O₂ sortant, chloroplaste dessiné dedans) ; équation-bilan écrite ; plus d'escalade (0,018 $ contre 0,116 $). Moins bien : les trois questions sont données juste avant, par la voix.
- Réponse avant question : Q1 « Sans elle, la feuille n'a pas de quoi fabriquer » ; Q2 « convertie en énergie chimique » ; Q3 indice « commence par « chloro » ». Le refus `answer_given` a pris sur le texte (s3) mais pas sur la voix.
- Étape 1 sans figure alors que la voix dit « Garde cette image de la feuille au soleil » ; plan : étape 3 titrée comme l'étape 2 alors qu'elle porte sur le noir.
- Défauts : 1) piège incohérent : « le dioxygène n'est pas l'énergie » ; 2) toujours aucune preuve expérimentale (amidon, eau iodée) ; 3) coquille de question « Que apporte la lumière ».

### svt-lycee : méiose et brassage (3/5) · avant 2,5 · **mieux**
Mieux : division I / division II enfin traitées et dessinées dans la même cellule (fil rouge réel sur 4 étapes), 2²³ (« plus de 8 millions », juste) présent, l'erreur Q3 sur le crossing-over a disparu, erreur classique « la division II sépare les paires » bien réfutée. Moins bien : les questions restent à une opération et en escalier.
- Q2 (2³ = 8) refusée une fois par `one_op`, puis acceptée avec « Chaque paire ajoutée double le nombre » au tableau : il ne reste qu'une puissance à faire. Q3 (2²³) est la même question en QCM ; les phrases sur les 23 paires coupées par le code laissent une redite (« chaque paire double le nombre » dit deux fois).
- Crossing-over toujours schématique (deux lignes et un point) ; chromosomes dessinés comme des cercles, et « circle sur p1a » quand la voix parle des chromatides.
- Défauts : 1) inexact : « Les gènes changent donc de chromosome » (ce sont des allèles, entre chromatides) ; 2) brassage par crossing-over jamais chiffré dans le bilan ; 3) fécondation absente.

### svt-lycee-exo : gènes liés (3/5) · avant 2 · **mieux**
Mieux : vraie question `methode` (« Comparer chaque classe à 250 »), taux de recombinaison calculé par l'élève (18,5 %, juste, deux opérations), conclusion « gènes liés » enfin écrite et encadrée, À retenir en 4 étapes réutilisables. Moins bien : le schéma de l'étape 1 n'est que deux groupes étiquetés, jamais repris (signal `fil_rouge` du code ignoré).
- Erreur de fond nouvelle : F1 notée « $\frac{+}{+}\,\frac{+}{+}$ », soit homozygote, alors qu'elle est hétérozygote.
- Incohérence de démarche : la méthode choisie (comparer à 250) n'est jamais appliquée ; la conclusion compare 18,5 % à 50 %. Réponse donnée avant le QCM final : « il ne peut pas venir du hasard seul ».
- Défauts : 1) « Expliquer les résultats » toujours sans crossing-over chez la femelle F1 ; 2) pas de chromosomes L R // l r ni d'échiquier des gamètes ; 3) titre décalé (« 6. À retenir » à l'étape 7).

### svt-sup : potentiel d'action, L2 (2,5/5) · avant 2,5 · **pareil**
Mieux : canaux Na⁺ / K⁺ et pompe Na⁺/K⁺ traités (objectif Q3 manquant), membrane dessinée avec ions, question « pompe arrêtée » qui fait raisonner. Moins bien : la période réfractaire de Q3 a disparu, et il n'y a toujours ni courbe du potentiel d'action ni seuil tracé.
- **Figure cassée** : le tableau affiche « $V_{\text{rep}} = {{Vrep}}$ mV » (variable de gabarit non remplacée). Étape 1 sans titre ni figure (le neurone a été retiré après deux refus). La ligne de seuil est retirée (`seuil_l`) mais la voix dit « Je trace un niveau de référence ».
- Réponse avant question : « Au seuil, des canaux sodium s'ouvrent… Le sodium entre » puis « quel ion entre en premier ? » ; « repart plus loin » avant « que se passe-t-il ? ». L'indice renvoie à une flèche retirée (`fl_na2`).
- Défauts : 1) objectif myéline non traité ; 2) aucune question de niveau L2 (pas de calcul, une seule notion par question) ; 3) erreur classique de l'étape 3 non écrite (`t_err` retiré).

### info-college : algorithme et Scratch, 5e (2/5) · avant 3 · **moins bien**
Mieux : rien de net. Moins bien : toujours zéro figure (signal `fil_rouge` : 0 figure, non refusé), la recette juste est barrée, et les trois questions sont données mot pour mot avant.
- `strike : l_recette` à l'étape 1 barre la recette correcte (« l'ordre compte »), puis l'étape 2 la surligne : seul cas restant du lot, la règle `strike` n'a pas pris ici.
- Réponse avant question : Q1 « ce qui n'est pas possible » juste avant « que se passe-t-il ? » ; Q2 recopie « assez simple pour qu'on sache la faire sans réfléchir » ; Q3 « le lutin les exécute dans l'ordre ». Une question `methode` sert ici à une notion, sans méthode à choisir.
- Défauts : 1) aucun bloc Scratch ni trajet du lutin dessiné ; 2) l'erreur Q2 revient : « Chaque bloc fait une seule action précise » ; 3) « Samuel te propose un petit test » (prénom sorti de nulle part), 3,7 min pour une cible de 1,5 à 3.

### info-lycee : maximum d'une liste (2,5/5) · avant 2,5 · **pareil**
Mieux : la fonction est enfin écrite en entier avec `return m`, question `methode` présente, déroulé à la main sur 12, 5, 19, 8. Moins bien : **erreur de fond nouvelle sur la question centrale de l'énoncé**.
- Le code écrit est `for x in liste:` (n tours, le premier compare `liste[0]` à lui-même), mais la leçon affirme « la boucle ne le reprend pas » et barre la bonne réponse n comme erreur classique. Il fallait `for x in liste[1:]` ou garder n.
- La méthode est dite à l'étape 1 (« on garde en mémoire un candidat ») avant la question « À ton avis, on fait quoi ? ». La figure « fil » ne contient au départ que « 12 » (quasi vide), puis des nombres posés en texte.
- Défauts : 1) n − 1 faux pour le code écrit ; 2) questions sans enjeu (« m », « 19 ») ; 3) étape 1 : titre « Le problème » après la méthode, ordre des temps inversé.

### info-sup : tri fusion n log n (3/5) · avant 2,5 · **mieux (léger)**
Mieux : le découpage 8 → 4 → 2 → 1 est dessiné sur le tableau (coupes successives), « trois niveaux » est visuel, la fusion est définie avec la règle « le plus petit des deux premiers ». Moins bien : la fusion pas à pas de Q3 a disparu, et les questions se répètent.
- Q1 (32 cases) et Q3 (16 cases) posent la même question ; Q4 (8 × 3 = 24) est à une opération, signalée `one_op` par le code mais pas refusée. Quatre questions de niveau collège pour une L2.
- Récurrence T(n) = 2T(n/2) + n toujours absente ; cas n non puissance de 2 jamais évoqué.
- Défauts : 1) « Faux : 16 niveaux » : erreur de paille, sans vraie confusion d'élève ; 2) la figure n'est plus reprise après l'étape 3 (fusion et coût sans image) ; 3) résultat de la question réécrit en tête de l'étape suivante (doublon).

### info-sup-sql : moyenne par étudiant (2,5/5) · avant 3 · **moins bien**
Mieux : schéma des deux tables avec la clé à l'étape 1, question `methode` (grouper par étudiant), refus `answer_given` qui a pris (s6). Moins bien : **une sous-question disparaît** et la requête finale n'est jamais écrite.
- Filtre « promo 2026 » (WHERE) totalement absent de la leçon et du bilan ; `GROUP BY e.nom` au lieu de la clé (deux homonymes fusionnés).
- Ana et ses notes : voix « Je mets ses notes à côté de la table », mais le code a retiré `box_ana` et `tx_ana` : rien n'est dessiné. Étape 7 : phrase dite deux fois (« Il reste à les assembler »).
- Défauts : 1) pas de WHERE promo ; 2) pas de requête complète encadrée ; 3) titre « 2. À retenir » à l'étape 8.

### inge-sup-proba : binomiale et Poisson (3/5) · avant 3 · **pareil**
Mieux : l'élève calcule lui-même P(X ≤ 4) (5 termes, 0,285 juste, vraie question de sup) ; figure du lot de pièces (3 sur 100) à l'étape 1 avec n et p posés dessus. Moins bien : V(X) toujours oubliée, pour la troisième fois.
- V(X) = np(1 − p) écrite deux fois, jamais calculée (5,82) ni encadrée. Le plan invente une sous-question « 4) avec cette approximation » qui n'existe pas dans l'énoncé.
- Réponse avant question : `X ∼ B(200 ; 0,03)` est écrit à l'étape 1, avant la question « Reconnaître une loi binomiale ». E(X) = np : une opération, indice « c'est n fois p ».
- Défauts : 1) V(X) non calculée ; 2) « n grand, p petit » sans critère chiffré (n ≥ 30, p ≤ 0,1) ; 3) pas de diagramme en barres de Poisson.

### inge-sup-signaux : Fourier et carré (3/5) · avant 3,5 · **moins bien**
Mieux : l'erreur « harmoniques 3, 5, 7 » est corrigée (« 1, 3, 5 ») ; la symétrie de demi-période est enfin écrite (f(t + T/2) = −f(t), sin(4πt/T) périodique de T/2). Moins bien : le spectre en raies a disparu (« raies : 1, 3, 5, … » est un texte), et le QCM 2 a deux bonnes réponses.
- QCM : « il est seulement inversé » et « il change de signe » disent la même chose. Q1 (7e harmonique) donnée par « la première, la troisième et la cinquième » ; le code l'a signalé (`reponse_avant`), sans refus.
- Le passage « paire inchangée → coefficient nul » est affirmé, jamais montré (b_n = (1 − (−1)ⁿ)·… absent).
- Défauts : 1) définition X(f) toujours absente ; 2) « la sixième ne sert à rien ici » : réfutation sans raison ; 3) `methode` dans une notion, réponse annoncée juste avant (« pour les comparer »).

### inge-sup-elec : filtre RC (3,5/5) · avant 3 · **mieux**
Mieux : l'erreur Q3 sur le continu a disparu ; le gain à 10 kHz redevient un calcul fait par l'élève (−16,1 dB, juste) ; f_c écrit 1,6 × 10³ Hz, pente −20 dB/décade justifiée par « un seul condensateur ». Moins bien : le Bode n'est plus tracé du tout (sous-question 4 « Tracer »).
- Sous-question 1 faite entièrement par le tuteur à l'étape 1 (H(jω) écrit avant la question `methode`) ; la question `methode` porte sur le module, pas sur le pas qui résiste.
- « On le lit directement sur la courbe de réponse » : aucune courbe n'existe. Étape 3 titrée « Pourquoi un pont diviseur » alors qu'elle calcule τ. « 1 592 Hz » réécrit après « 1,6 × 10³ » (chiffres significatifs incohérents).
- Défauts : 1) Bode non tracé ; 2) toujours une escalade (câblage du circuit) : 0,119 $, 37 % du coût du lot ; 3) 15 gestes sur 15 visent ce qu'on vient d'écrire.

### inge-sup-auto : premier ordre (3/5) · avant 3 · **pareil**
Mieux : schéma-bloc E(p) → H(p) → S(p) à l'étape 1, trois questions `methode` ; courbe s(t) enfin tracée ; réfutation de 5τ juste (« environ 0,7 % »). Moins bien : les méthodes ne sont pas suivies d'un calcul de l'élève, et τ n'est jamais donné comme résultat.
- τ = 0,2 s n'est ni calculé ni encadré : il apparaît dans l'énoncé de la question suivante (« avec $\tau = 0{,}2$ s »). t₅% = 3τ choisi en QCM, puis 0,6 s calculé par le tuteur dans la solution.
- Étape 4 « Méthode : le gain statique » pose H(p → ∞), hors énoncé : du remplissage. Courbe sur l'intervalle « [0.0, 't'] » (borne non numérique) ; ni tangente, ni bande ±5 %, ni repère τ.
- Défauts : 1) τ non encadré ; 2) calculs à une opération (5 × 2, 10 / 0,2) ; 3) 5,8 min à la voix, le plus long du lot.

---

## Récapitulatif

| id | avant (Q3) | après (Q4) | tendance |
|---|---|---|---|
| svt-college | 3 | 3 | = |
| svt-lycee | 2,5 | 3 | + |
| svt-lycee-exo | 2 | 3 | + |
| svt-sup | 2,5 | 2,5 | = |
| info-college | 3 | 2 | − |
| info-lycee | 2,5 | 2,5 | = |
| info-sup | 2,5 | 3 | + |
| info-sup-sql | 3 | 2,5 | − |
| inge-sup-proba | 3 | 3 | = |
| inge-sup-signaux | 3,5 | 3 | − |
| inge-sup-elec | 3 | 3,5 | + |
| inge-sup-auto | 3 | 3 | = |
| **Moyenne** | **2,8** | **2,8** | 4 mieux, 5 pareil, 3 moins bien |

Coût du lot : 0,318 $ (Q3 : 0,355 $). Une seule escalade (inge-sup-elec, 0,119 $, toujours le câblage du circuit) ; svt-college n'escalade plus (0,018 $ contre 0,116 $). Leçon la plus chère hors escalade : inge-sup-proba (0,027 $, 14 appels, 7 réparations).

## Contrôles ajoutés par le code Q4 : ont-ils pris ?
| contrôle | a pris ? | détail |
|---|---|---|
| question `methode` dans les exercices | **oui, 6/6** | mais une seule fois par exercice en général (svt-lycee-exo, sql, elec, info-lycee), pas sur chaque sous-question qui résiste ; et employée à tort dans 2 notions (info-college, signaux) |
| calcul fait par l'élève après la méthode | **partiel, 3/6** | oui en svt-lycee-exo (18,5 %), proba (0,285), elec (−16,1 dB) ; non en auto (3τ puis 0,6 s calculé par le tuteur, τ jamais calculé) |
| résultat final encadré par sous-question | **partiel** | manquent V(X) (proba), τ (auto), requête complète et WHERE (sql), Bode (elec), explication par crossing-over (svt-lycee-exo) |
| refus si la réponse est déjà au tableau | **sur le texte seulement** | refus vus dans 4 leçons (svt-college, svt-lycee, info-sup ×2, sql) ; la réponse passe encore par la voix (11/12) ; `one_op` et `reponse_avant` restent « signalés » sans refus (info-sup, signaux) |
| exercice sans schéma à l'étape 1 refusé | **oui, 6/6** | qualité inégale : info-lycee (« 12 » seul), svt-lycee-exo (deux étiquettes) ; bons : sql, proba, elec, auto |
| `strike` seulement sur l'erreur | **oui, 11/12** | un seul cas restant (info-college barre la recette juste), contre 5 en Q3 |
| notion ≥ 3 questions (4 au sup) | **oui, 6/6** | au prix de questions en escalier (info-sup : deux fois « combien de niveaux ») |
| image fil rouge déclarée et redessinée | **partiel** | vraie transformation : svt-college, svt-lycee, signaux ; ailleurs, reprise par des étiquettes `texte dans fig` ; non reprise : svt-lycee-exo (signalé), info-college (0 figure, signalé, non refusé) |

## Ce qui s'est amélioré
- **Schéma de la situation à l'étape 1 : 6/6 exercices** (Q3 : 2/7), dont 4 vraiment utiles (tables SQL avec clé, lot de pièces, circuit RC, schéma-bloc).
- **L'élève choisit la méthode : 6/6 exercices** (Q3 : 0/7), avec des distracteurs plausibles (« diviser l'entrée par le gain », « moyenne globale unique »).
- **Vrais calculs de sup rendus à l'élève : 3** (P(X ≤ 4) en 5 termes, −16,1 dB, taux 18,5 %).
- **Affirmations justes barrées : 1 leçon** (Q3 : 4 leçons, 5 cas).
- **Erreurs de fond Q3 corrigées : 4** : crossing-over (svt-lycee), continu (elec), rang 1 oublié (signaux), τ encadré trop tôt (auto). Conclusions enfin encadrées : « gènes liés », code avec `return`.
- **Couverture d'objectifs Q3 rattrapée** : division I / II et 2²³ (svt-lycee), canaux et pompe (svt-sup), arbre de découpe (info-sup), courbe s(t) (auto).

## Ce qui reste ou a empiré (motifs transverses)
1. **Réponse donnée avant la question : 11/12** (toutes sauf elec) ; c'est surtout **la voix** qui la donne (« Sans elle, la feuille n'a pas de quoi fabriquer », « le sodium entre »), ou la règle déjà appliquée au cas (`X ∼ B(200 ; 0,03)` avant « reconnaître la loi »).
2. **Sous-questions ou objectifs encore oubliés : 7/12** : V(X) (proba, 3e fois), Bode non tracé (elec), WHERE promo et requête complète (sql), crossing-over pour « expliquer » (svt-lycee-exo), τ non encadré (auto), myéline (svt-sup), X(f) (signaux). Plan qui invente une sous-question : 1 (proba).
3. **Erreurs de fond nouvelles : 3** : n − 1 faux pour `for x in liste` (info-lycee, sur la question centrale), F1 notée +/+ (svt-lycee-exo), « les gènes changent de chromosome » (svt-lycee). Plus un QCM à deux bonnes réponses (signaux) et `GROUP BY e.nom` (sql).
4. **Questions sans enjeu au sup : 6/6** ont au moins une question à une opération ou à un mot (5 × 2, 8 × 3, n·p, DESC, « seuil », « Na⁺ ») ; questions en escalier (2³ puis 2²³, niveaux de 32 puis de 16).
5. **Fil rouge « repris » par des étiquettes, pas transformé : 6/12** ; figures vides ou cassées : 4 (`{{Vrep}}` non remplacé en svt-sup, « 12 » seul en info-lycee, courbe sur `[0.0, 't']` en auto, aucune figure en info-college).
6. **Gestes sur ce qu'on vient d'écrire : toujours majoritaires dans 11/12** (de 8/9 à 15/15 selon le signal du code ; seul proba descend à 10/18).
7. **Voix qui cite un élément retiré par le code : 4** (svt-sup seuil et flèche, sql notes d'Ana, elec « courbe de réponse », svt-college image de l'étape 1).
8. **Durées en hausse** : plan au-dessus de la cible dans 10/12 (moyenne lot ≈ 4,6 min contre 4,1 en Q3). En partie **du fond** (une étape `methode` par exercice, une question de plus par notion, élève qui calcule), mais en bonne part **du remplissage** : l'écho « C'est bien ça : j'écris la réponse » suivi de la réécriture d'un résultat déjà encadré (12/12 leçons, 3 à 7 fois par leçon, soit environ 20 à 40 s), les questions en escalier (info-sup, svt-lycee), l'étape hors énoncé H(∞) (auto), les redites (sql). Cet écho affirme aussi « C'est bien ça » avant de savoir si l'élève a juste.

## Refus et escalades (lot B)
- Refus : **39** (Q3 : 30) ; escalades : **1** (Q3 : 2). La hausse vient surtout de proba (7) et d'elec (6).
- Nouveaux refus, dus au code Q4 : `answer_given` / `one_op` (svt-college, svt-lycee, info-sup ×2, sql) : ils ont bien fait leur travail ; « élément qui n'existe que dans la solution d'une étape » (svt-lycee-exo, proba) : le modèle reprend un résultat encadré dans la solution d'avant ; « une étape explain ne peut pas avoir de question » (svt-lycee, proba) ; « le plan doit continuer avec l'étape s4_q4 » (proba, sous-question inventée).
- Toujours présents : texte dans une figure sans `at` (svt-sup ×2, sql, info-lycee, elec), sous-chaîne absente (signaux ×2, auto ×2, svt-lycee-exo, info-college, proba), JSON illisible (svt-lycee ×2, auto), largeur de colonne (svt-college, signaux ×2, proba), tolérance 0 (elec).
- L'escalade d'elec est **la même qu'en Q3** : dipôle non relié, puis ancre `src.a` inconnue, puis deux reprises partielles qui dessinent dans `fig_rc` sans la déclarer. Le message de réparation ne donne toujours ni la syntaxe d'ancre ni l'ordre « déclarer la figure, puis dessiner ».

## Nouvelles règles de prompt ou de contrôle
1. **Supprimer l'écho de réponse (code)** : ne plus générer « C'est bien ça : j'écris la réponse » ni réécrire en tête d'étape un résultat déjà encadré dans la solution ; le lecteur garde la `box` de la solution à l'écran. Gain estimé : 20 à 40 s par leçon, et plus d'approbation donnée avant de connaître la réponse de l'élève.
2. **`answer_given` étendu à la voix et rendu bloquant** : appliquer le même contrôle aux phrases de voix des temps qui précèdent la question (lemmes de la réponse attendue, nom de l'ion, « s'arrête ») ; passer `one_op` et `reponse_avant` de « signalé » à « refus » ; refuser une question `methode` si une phrase de l'étape 1 ou de l'étape en cours contient déjà la démarche (`X ∼ B(…)`, « on garde un candidat »).
3. **Couverture par sous-question vérifiée (code)** : extraire de l'énoncé les sous-questions et les verbes (« donner E et V », « tracer », « pour chaque étudiant de la promo ») ; exiger pour chacune une `box` avec une valeur ou un objet (V(X) = 5,82 ; τ = 0,2 s ; requête complète avec WHERE ; « tracer » ⇒ axes + courbe dans une figure) ; refuser un plan qui numérote une sous-question absente de l'énoncé.
4. **Méthode puis calcul, dans cet ordre, par l'élève** : après chaque `methode` d'un exercice, la question suivante de la même sous-question est un `calcul` dont `expr` a au moins 2 opérations au sup ; `methode` interdit dans une notion ; QCM refusé si deux options ont le même sens (vérification par le modèle léger, ou liste de synonymes simples : inversé / change de signe / opposé).
5. **Fil rouge et figures réellement dessinés (code)** : ne compter comme reprise qu'un nouveau dessin de forme (pas `texte dans fig`) ; refuser une figure de moins de 2 formes, une leçon sans figure (info-college est passée malgré le signal), une variable `{{…}}` non remplacée, une borne de courbe non numérique ; quand le code retire un élément, couper aussi les phrases et indices qui le citent.
6. **Cohérence du fond avec ce qui est écrit (prompt)** : « Toute affirmation sur un code, une requête ou un génotype doit être vraie de ce qui est au tableau : déroule-le sur l'exemple avant de l'affirmer » (n − 1 contre `for x in liste`, F1 notée +/+, `GROUP BY` sur la clé) ; et, pour les circuits, ajouter au message de réparation un exemple complet de dipôle relié avec la syntaxe d'ancre attendue (l'escalade d'elec est la même depuis deux versions).
