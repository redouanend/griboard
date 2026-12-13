# Relecture Q5 (lot B) : SVT, informatique, sup ingé (12 leçons), comparée à Q4

Sources : APRÈS = `q5-2026-12-13/<id>.md` ; AVANT = notes de `archives/q4-2026-12-12/NOTES-B.md` (pas renoté).
Notes sur 5. Ex = exactitude, Cou = couverture, Niv = niveau, Cla = clarté, Q = questions, Tab = tableau, Péda = pédagogie de fond, Méth = méthode et calculs, Sch = schématisation des exercices (pour une notion : objet central dessiné), Anim = animations et gestes, Val = valeur ajoutée voix + tableau face à un chat texte.

| id | Ex | Cou | Niv | Cla | Q | Tab | Péda | Méth | Sch | Anim | Val | Global |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| svt-college | 4 | 4 | 3 | 4 | 2 | 3 | 3 | 3 | 3 | 2 | 3 | 3 |
| svt-lycee | 3 | 4 | 3 | 4 | 2 | 3 | 3 | 3 | 3 | 2 | 3 | 3 |
| svt-lycee-exo | 1 | 3 | 3 | 3 | 2 | 1 | 2 | 2 | 1 | 1 | 1 | 2 |
| svt-sup | 3 | 4 | 2 | 3 | 1 | 3 | 3 | 2 | 3 | 2 | 3 | 2,5 |
| info-college | 3 | 3 | 4 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2,5 |
| info-lycee | 4 | 4 | 3 | 2 | 1 | 2 | 3 | 3 | 1 | 2 | 2 | 2,5 |
| info-sup | 4 | 3 | 1 | 3 | 1 | 3 | 3 | 2 | 3 | 3 | 3 | 2,5 |
| info-sup-sql | 3 | 4 | 3 | 3 | 2 | 4 | 3 | 3 | 4 | 3 | 3 | 3 |
| inge-sup-proba | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 2,5 |
| inge-sup-signaux | 3 | 3 | 3 | 3 | 2 | 4 | 3 | 3 | 4 | 4 | 4 | 3,5 |
| inge-sup-elec | 4 | 5 | 4 | 3 | 3 | 4 | 3 | 4 | 4 | 3 | 3 | 3,5 |
| inge-sup-auto | 4 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 2,5 |

Moyennes APRÈS (Q4 entre parenthèses) : Ex 3,2 (3,4) · Q 1,9 (2,25) · Méth 2,75 (3,1) · Sch 2,8 (2,6) · Anim 2,3 (2,3) · Val 2,7 (2,5) · **Global 2,8 (2,8)**.

Constat d'ensemble : Q5 a apporté de **vrais objets visuels** là où il y en avait peu (courbes qui construisent le carré en signaux, tables SQL remplies, Bode tracé, blocs Scratch, arbre du tri) et a corrigé plusieurs erreurs de Q4 (n comparaisons en info-lycee, WHERE en SQL, myéline, `{{Vrep}}`). Mais **les deux grands défauts restent entiers** : la réponse est donnée avant la question dans 12 leçons sur 12, et l'écho « Du premier coup ! J'écris… » suivi de la recopie d'un résultat déjà encadré est partout (46 fois). Deux exercices passent **sans schéma à l'étape 1** (le contrôle Q4 n'a pas bloqué) et une **erreur de fond grave** apparaît en svt-lycee-exo (comparaison à 25 % au lieu de 50 %). Note moyenne inchangée.

---

## Fiches par leçon

### svt-college : photosynthèse (3/5) · avant 3 · **pareil**
Mieux : feuille dessinée dès l'étape 1 (plante, soleil, flèches lumière, CO₂, eau, O₂) et reprise aux étapes 2, 3, 5 ; équation équilibrée posée comme vraie question (6 O₂) avec une erreur plausible (12 O₂) bien réfutée ; chlorophylle définie. Moins bien : escalade revenue (0,116 $, couleurs de feuille trop pâles refusées 4 fois), réponses dites avant les questions.
- Réponse avant question : Q1 « Sans lumière, pas de photosynthèse. » écrit avant « rejette-t-elle encore du dioxygène ? » ; Q3 « cette énergie est utilisée pour fabriquer le glucose » avant « à quoi sert la lumière ? ».
- Fil rouge : l'étape « dans le noir » n'ajoute qu'une étiquette (le dessin `nuit` a été retiré par le code).
- Défauts : 1) toujours aucune preuve expérimentale (amidon, eau iodée) ; 2) équation avec formules chimiques pour un collège (niveau détecté « lycee ») ; 3) titres décalés (« 3. L'équation bilan » à l'étape 4).

### svt-lycee : méiose et brassage (3/5) · avant 3 · **pareil**
Mieux : fécondation enfin traitée (n + n = 2n), erreur classique « 46 gamètes » bien réfutée, figure `f_cell` reprise sur 4 étapes (homologues, séparation, 2e paire, crossing-over). Moins bien : nouvelle imprécision dès la première phrase, questions sans enjeu pour une Terminale.
- Erreur de fond : « une paire vient du père, l'autre de la mère » (c'est un chromosome de chaque paire). `strike : t_steps` barre un élément qui n'est pas une erreur (division II).
- Réponse avant question : « On pourrait penser : deux gamètes d'un même père sont identiques. » écrit avant la question ; « Chacun des deux gamètes apporte 23 chromosomes » avant « combien dans la cellule-œuf ? » (23 + 23). 2²³ = calcul à une touche de calculatrice, tolérance ± 0 sur une valeur stockée `8.38861e+06`.
- Défauts : 1) crossing-over toujours une simple flèche, jamais chiffré ni dessiné entre chromatides ; 2) « Du premier coup ! J'écris le résultat. » 3 fois avec recopie ; 3) dessins de fécondation retirés (`fus1`, `fus2`), étape 5 sans image.

### svt-lycee-exo : gènes liés (2/5) · avant 3 · **moins bien**
Mieux : la notation fausse +/+ de la F1 a disparu ; question `methode` et calcul 18,5 % faits par l'élève. Moins bien : **erreur de fond sur la conclusion** et plus aucune figure.
- Erreur grave : « Indépendants : 4 classes de gamètes, 25 % chacune », puis la fréquence des **deux** classes recombinées (18,5 %) est comparée à 25 %. Avec des gènes indépendants, les recombinés font 50 % ; la réfutation « l'écart est net » repose donc sur un faux repère, et la méthode « Comparer à 25 % » est encadrée dans À retenir.
- Aucun schéma à l'étape 1 (signal « draws nothing at step 1 » et `fil_rouge` 0 figure, non refusés) : pas de chromosomes L r // l R, pas d'échiquier. Réponse avant question : la voix dit « ce sont ces deux combinaisons qu'on cherche » et entoure les deux bonnes lignes juste avant le QCM des parentaux ; la méthode est dite à l'étape 1 avant « À ton avis, on fait quoi ? ».
- Défauts : 1) « Comparer à 25 % » (faux) ; 2) « Expliquer les résultats » toujours sans crossing-over chez la femelle F1 ; 3) « Du premier coup, c'est ça. » puis recopie à chaque étape.

### svt-sup : potentiel d'action, L2 (2,5/5) · avant 2,5 · **pareil**
Mieux : figure cassée corrigée (plus de `{{Vrep}}`), seuil tracé à −55 mV avec points de stimulation, courbe du PA, myéline et période réfractaire traitées (objectifs Q4 manquants). Moins bien : **les quatre questions sont données juste avant**, et aucune n'est de niveau L2.
- Réponse avant question : « la descente de la sortie de potassium » puis « Quel ion est responsable de la repolarisation ? » ; « Le sens du signal est donc fixé » avant « dans quel sens ? » ; « La myéline… accélère la propagation » avant « quelle structure accélère ? ». Les solutions n'ont ni texte ni `box` (rien d'écrit au tableau).
- Inexact : sans myéline le signal irait « sur moins de distance » et pourrait « s'éteindre » : le PA se régénère (tout ou rien), seule la vitesse change. 9 éléments retirés par le code (`axone_l`, `courant`…) : l'axone n'est jamais dessiné.
- Défauts : 1) aucun calcul (Nernst, vitesse) pour une L2 ; 2) pompe Na⁺/K⁺ disparue ; 3) courbe, membrane et seuil mélangés dans une même figure.

### info-college : algorithme et Scratch, 5e (2,5/5) · avant 2 · **mieux (léger)**
Mieux : une figure existe enfin (pile de blocs avec flèches de lecture, 4e bloc ajouté), la recette juste n'est plus barrée, le refus `answer_given` a pris sur la question de l'ordre. Moins bien : figure peu lisible et une question discutable.
- Deux blocs sur trois sans étiquette (`x1`, `x2` retirés) : la voix parle de « dire Bonjour, puis trois pas » sur une pile dont seul « dire Bonjour » est écrit, et la réponse dit « après « dire Bonjour » » alors que la voix met ce bloc en premier.
- Q3 « le résultat change-t-il ? » : la position finale du lutin (case 3) ne change pas ; seul le moment du « Bonjour » change. Q2 (case 3) est triviale, erreur de paille « 6, en comptant deux fois ».
- Défauts : 1) blocs non étiquetés ; 2) 7 gestes sur 7 visent ce qu'on vient d'écrire ; 3) plan 3,9 min pour une cible de 1,5 à 3.

### info-lycee : maximum d'une liste (2,5/5) · avant 2,5 · **pareil**
Mieux : **l'erreur Q4 est corrigée** : avec `for x in liste`, la leçon dit n comparaisons et réfute n − 1 avec la vraie raison (« le premier est aussi comparé à lui-même ») ; piège `candidat = 0` sur −5, −2 très bien choisi. Moins bien : étape 1 doublée et tout donné avant les questions.
- Étape 1 : la même phrase et la même liste écrites deux fois (signal `repeated_beat`, non retiré) ; aucune figure (signal « draws nothing at step 1 », non refusé), pas de titre.
- Réponse avant question : la trace complète (« candidat = 3 ; 8 > 3 : candidat = 8 ») précède la question `methode` ; « Trace : … puis 2 < 9 » précède « Que renvoie maximum([4, 9, 2]) ? » ; « exécuté une fois pour chaque élément, le premier compris » précède « combien de comparaisons ? ».
- Défauts : 1) distracteurs sans enjeu (« Additionner », « Garder le plus petit ») ; 2) code donné par le tuteur, sans indentation visible ; 3) aucune ligne de code écrite par l'élève.

### info-sup : tri fusion n log n (2,5/5) · avant 3 · **moins bien**
Mieux : arbre 8 → 4 → 2 → 1 dessiné à l'étape 1 et rempli avec les valeurs, coût de fusion « n − 1 au plus » justifié. Moins bien : **quatre questions de niveau collège, toutes données avant**.
- « on compte les flèches » sous 8 → 4 → 2 → 1 avant « combien de coupes ? » ; « valeurs à placer, moins une » avant « combien pour 4 valeurs ? » ; « environ n… soit huit » et « trois niveaux » avant 3 × 8. Q1 (8 morceaux de 1 valeur) sans enjeu.
- Solution qui commence par « Mais huit est une taille » : la phrase d'erreur a été coupée par le code, il reste un « Mais » orphelin.
- Défauts : 1) toujours ni récurrence T(n) = 2T(n/2) + n ni cas général ; 2) fusion jamais montrée pas à pas sur l'arbre ; 3) 5 recopies « Du premier coup ! ».

### info-sup-sql : moyenne par étudiant (3/5) · avant 2,5 · **mieux**
Mieux : **le WHERE promo revient** (avec la vraie raison WHERE / HAVING), HAVING COUNT ≥ 3 et ORDER BY DESC traités, tables Etudiant et Inscription remplies (Ana, Luc, notes 14 et 9) et reprises à chaque étape : meilleur schéma du lot. Moins bien : requête complète jamais écrite, questions à un mot.
- `GROUP BY nom` toujours (deux homonymes fusionnés) ; `ORDER BY moyenne` sans alias `AS moyenne` défini ; À retenir liste les clauses mais n'assemble pas la requête.
- Réponse avant question : « HAVING COUNT(note) >= 3 » écrit puis « Ana : 2 notes » avant « Est-elle gardée ? » (question sans antécédent pour « elle ») ; la démarche « rattacher chaque note… regroupées » dite avant la question `methode`.
- Défauts : 1) pas de requête finale encadrée ; 2) questions à un mot (AVG, DESC, « 2 ») ; 3) 5,7 min à la voix.

### inge-sup-proba : binomiale et Poisson (2,5/5) · avant 3 · **moins bien**
Mieux : P(X ≤ 4) reste calculé par l'élève (5 termes, 0,285) ; erreurs plausibles réfutées (E = n(1 − p), P(X ≤ 4) = P(X = 4)). Moins bien : **erreur dans la figure** et V(X) oubliée une 4e fois.
- La figure du lot affiche « défectueuses : 6 sur 100 (6 %) » alors que p = 0,03 (3 sur 100) : elle confond E(X) pour 200 pièces et la proportion.
- V(X) = np(1 − p) écrite, jamais calculée (5,82). Étape « Vérifier par le contraire » hors énoncé (le plan a encore tenté une sous-question `s4_q4`). « X suit une loi binomiale » est dit à l'étape 1, avant la question `methode` sur la loi ; la question `methode` sur Poisson est une condition à cocher, annoncée par « p = 0,03 : rare » et « le lot est grand ».
- Défauts : 1) 6 % au lieu de 3 % ; 2) V(X) non calculée ; 3) critère chiffré (n ≥ 30, p ≤ 0,1, np ≤ 10) toujours absent.

### inge-sup-signaux : Fourier et carré (3,5/5) · avant 3 · **mieux**
Mieux : **vraie valeur ajoutée visuelle** : la courbe se construit sous les yeux (fondamentale, + rang 3, + rang 5), puis une version avec le rang 2 en pointillés qui s'écarte ; la demi-période est cotée sur la figure et le décalage calculé (sin(4π(x + 0,5)) = sin 4πx). Plus de QCM à deux bonnes réponses. Moins bien : le raisonnement s'arrête avant la conclusion.
- Le pas décisif n'est jamais écrit : le carré devient −f, le rang 2 reste +, donc son coefficient vaut 0. La voix dit « ajoute π à l'angle » quand la formule ajoute 2π.
- Réponse avant question : « l'harmonique deux l'éloigne du carré » avant « quels rangs gardent le carré ? » ; la formule qui montre « inchangée » est écrite avant la question ; A₃ = 4/(3π) à une opération, formule affichée.
- Défauts : 1) spectre toujours en texte, pas de barres ; 2) définition de X(f) absente (c'est une série de Fourier) ; 3) recopie « Du premier coup ! » 4 fois.

### inge-sup-elec : filtre RC (3,5/5) · avant 3,5 · **mieux (léger), note égale**
Mieux : **plus d'escalade** (circuit réparé en 1 reprise), **Bode tracé** (axes log f / G, deux asymptotes, cassure en fc) : toutes les sous-questions sont couvertes ; l'élève fait H(jω), ωc, fc et le gain (−16,1 dB) ; erreurs plausibles (oubli du j, ωc = RC, fc = ωc, module pris pour des dB). Moins bien : longueur et un `strike` faux.
- `strike : m_h2` barre la forme juste H = 1/(1 + jRCω) pour illustrer un « piège » qui n'en est pas un. Phrase coupée par le code : « Le rapport f sur fc vaut donc environ six virgule trois » (le « donc » ne suit plus rien).
- Chiffres significatifs : « 1,6 kHz » encadré puis « **Résultat :** 1 592 Hz » recopié et encadré une 2e fois ; tolérance ± 0 sur ωc. Pente annoncée par |H| ≈ fc/f juste avant la question.
- Défauts : 1) Bode sans graduations ni point à 10 kHz (−16 dB) ; 2) 6,0 min à la voix ; 3) 16 gestes sur 20 sur ce qu'on vient d'écrire.

### inge-sup-auto : premier ordre (2,5/5) · avant 3 · **moins bien**
Mieux : τ = 0,2 s enfin encadré ; t₅ % calculé par l'élève (τ ln 20, deux opérations), réfutation « τ seul ne laisse qu'environ 63 % » excellente ; le refus `one_op` a pris une fois. Moins bien : **la courbe s(t) a disparu** (sous-question « tracer » non faite).
- `s_curve`, `t_finale`, `bande_bas` retirés par le code : il reste des axes, une ligne d'entrée et une seule borne de bande ; la voix dit pourtant « je trace la bande de plus ou moins cinq pour cent » et « regarde la figure… la valeur finale de dix volts ».
- τ est écrit à l'étape 1 (« K = 5, τ = 0,2 s ») avant la question `methode` sur τ ; étape « 2) Quelle méthode pour la valeur finale ? » sur les pôles : hors énoncé (même motif que H(∞) en Q4).
- Défauts : 1) allure non tracée ; 2) s(∞) = 5 × 2 reste à une opération après « s(∞) = H(0)·E » ; 3) 6,2 min à la voix, la plus longue du lot.

---

## Récapitulatif

| id | avant (Q4) | après (Q5) | tendance |
|---|---|---|---|
| svt-college | 3 | 3 | = |
| svt-lycee | 3 | 3 | = |
| svt-lycee-exo | 3 | 2 | − |
| svt-sup | 2,5 | 2,5 | = |
| info-college | 2 | 2,5 | + |
| info-lycee | 2,5 | 2,5 | = |
| info-sup | 3 | 2,5 | − |
| info-sup-sql | 2,5 | 3 | + |
| inge-sup-proba | 3 | 2,5 | − |
| inge-sup-signaux | 3 | 3,5 | + |
| inge-sup-elec | 3,5 | 3,5 | = (mieux léger) |
| inge-sup-auto | 3 | 2,5 | − |
| **Moyenne** | **2,83** | **2,79** | 3 mieux, 5 pareil, 4 moins bien |

## Contrôles Q4 : tiennent-ils ?
| contrôle | a pris ? | détail |
|---|---|---|
| question `methode` dans les exercices | oui, 6/6 | mais la démarche est dite avant dans 5/6 (svt-lycee-exo, info-lycee, sql, proba, auto) ; détournée pour une condition (Poisson) ou une lecture (τ) |
| calcul par l'élève après la méthode | 5/6 | 18,5 %, P(X ≤ 4), H(jω) + ωc + fc + dB, t₅ %, AVG ; non en info-lycee (code donné) |
| résultat encadré par sous-question | partiel | manquent V(X), allure de s(t), requête SQL complète, explication par crossing-over |
| refus si la réponse est déjà au tableau | partiel | a pris 3 fois (info-college, info-lycee, auto) ; la réponse passe encore 12/12 (voix, texte d'erreur écrit avant, trace déroulée) |
| exercice sans schéma à l'étape 1 refusé | **non, régression** | svt-lycee-exo et info-lycee passent avec un simple signal (Q4 : 6/6) |
| `strike` seulement sur l'erreur | 10/12 | barrent du juste : elec (`m_h2`, H correcte), svt-lycee (`t_steps`) |
| notion ≥ 3 questions (4 au sup) | oui | au prix de questions données (svt-sup, info-sup) |
| fil rouge déclaré et redessiné | 8/12 | vraie reprise : signaux, sql, info-sup, svt-college, svt-lycee, svt-sup, info-college, elec ; étiquettes seules : proba ; figure vidée : auto ; aucune : svt-lycee-exo, info-lycee |

## Contrôles Q5 : ont-ils pris ?
| ajout Q5 | a pris ? | détail |
|---|---|---|
| erreurs typiques prévues avec chaque question | **oui, 12/12** | toutes les solutions ouvrent par « On pourrait penser… » ; bonnes dans la moitié (WHERE/HAVING, SUM = 23, ωc = RC, τ = 63 %, n − 1, 46 gamètes), de paille ailleurs (« 6 en comptant deux fois », « 4, la moitié de 8 », « une seule ligne ») |
| reprise ajoutée en tête | oui | « Reprenons… » en tête de 7 leçons, sans remplacer le contenu |
| indice construit sur la réponse fausse | **non vérifiable / non visible** | les fichiers ne montrent que des indices génériques (« Compte les… », « Pense à… ») |
| réponse avant la question vérifiée dans la voix | **faible** | 12/12 leçons ont au moins une question annoncée par la voix ; pire cas svt-sup (4/4) et info-sup (4/4) |
| juste du 1er coup = suite allégée, pas de recopie | **non** | la formule a changé (« C'est bien ça » → « Du premier coup ! ») mais la recopie reste : **46 fois** (2 à 6 par leçon), souvent avec une 2e `box` (proba, elec) |
| tolérances corrigées | partiel | ± 0 sur 2²³ stocké `8.38861e+06` (risque de refuser 8 388 608 exact), ± 0 sur ωc ; ± 0,006 pour un arrondi demandé à 0,001 (proba) |
| moins d'escalades à l'étape 1 | oui pour elec, non pour svt-college | elec n'escalade plus ; svt-college escalade sur le contraste des verts (4 refus, 0,116 $ = 36 % du coût du lot) |

## Ce qui s'est amélioré
- **Objets visuels construits pendant la voix : 5 leçons nettement mieux** : carré construit harmonique par harmonique (signaux), tables SQL remplies et reprises, Bode tracé (elec), pile de blocs Scratch (info-college, 0 figure en Q4), seuil et courbe du PA (svt-sup).
- **Erreurs de fond Q4 corrigées : 5** : n comparaisons (info-lycee), F1 +/+ (svt-lycee-exo), `{{Vrep}}` (svt-sup), recette juste barrée (info-college), QCM à deux bonnes réponses (signaux).
- **Sous-questions rattrapées : 4** : WHERE promo (sql), Bode (elec), myéline et période réfractaire (svt-sup), fécondation (svt-lycee) ; τ encadré (auto).
- **Erreurs classiques plus nombreuses et souvent bien réfutées** (12/12), avec de vraies raisons dans la moitié des cas.
- **Refus et escalades en baisse** : lot B 31 refus (Q4 : 39), 1 escalade ; tout le banc 59 refus et 1 escalade (Q4 : 76 et 4). Le nombre n'a donc pas monté sur ces fichiers. Coût du lot : 0,320 $ (Q4 : 0,318 $).

## Ce qui reste ou a empiré (motifs transverses)
1. **Réponse donnée avant la question : 12/12** (Q4 : 11/12). Trois formes : la voix l'énonce (« la descente de la sortie de potassium »), l'erreur classique est écrite au tableau **avant** la question (« On pourrait penser : deux gamètes… identiques », « On pourrait penser que le signal part dans les deux sens »), ou la règle déjà appliquée (8 → 4 → 2 → 1, trace de maximum). Le nouveau « erreur prévue » a créé la 2e forme.
2. **Écho « Du premier coup ! J'écris… » + recopie : 12/12, 46 fois.** C'est l'essentiel du **remplissage** : environ 5 à 8 s par écho, soit 15 à 45 s par leçon. Durées stables (plan moyen 4,5 min contre 4,6) ; 6 leçons au-dessus de 5 min à la voix (sql, proba, elec, auto, info-sup, svt-sup). Le reste du temps en plus est du fond (étapes `methode`, erreurs réfutées) mais aussi des **étapes hors énoncé : 2** (« Vérifier par le contraire » en proba, pôles en auto).
3. **Erreurs de fond nouvelles : 5** : comparaison à 25 % (svt-lycee-exo, grave), 6 % au lieu de 3 % dans la figure (proba), « une paire vient du père » (svt-lycee), PA qui « s'éteint » sans myéline (svt-sup), « ajoute π » contre 2π (signaux). Plus une question ambiguë (info-college : position finale inchangée).
4. **Sous-questions ou demandes oubliées : 4** : V(X) (proba, 4e version de suite), allure de s(t) (auto, régression), « Expliquer » par crossing-over (svt-lycee-exo), requête SQL complète.
5. **Le code retire un élément, la voix le cite encore : 5 leçons** (auto bande et courbe, svt-sup axone, svt-college nuit, info-college étiquettes de blocs, svt-lycee fécondation) ; **phrases coupées qui laissent un connecteur orphelin : 2** (« Mais huit est une taille », « vaut donc environ six virgule trois »).
6. **Exercice sans schéma à l'étape 1 : 2/6** (svt-lycee-exo, info-lycee), seulement signalés. Le contrôle Q4 ne bloque plus.
7. **Gestes sur ce qu'on vient d'écrire : majoritaires dans 11/12** (de 5/7 à 16/20) ; seul signaux relie vraiment (pointillés comparés à la courbe, cote de demi-période).
8. **Questions de sup à une opération ou un mot : 6/6** leçons de sup (8 morceaux, 4 − 1, 3 × 8, AVG, DESC, 4/(3π), 5 × 2, « la myéline »).

## Nouvelles règles de prompt ou de contrôle
1. **Supprimer l'écho dans le code, pas dans le prompt** : quand la réponse est juste du premier coup, n'insérer aucun temps « Du premier coup ! J'écris… » ni recopie ; la `box` de la solution reste à l'écran. Refuser toute 2e `box` d'une valeur déjà encadrée. Le prompt Q5 n'a changé que la formule (46 occurrences).
2. **« Erreur prévue » écrite seulement dans la solution** : refuser un texte « On pourrait penser… » ou un `strike` placé dans les temps qui précèdent la question (svt-lycee, svt-sup) ; étendre `answer_given` à toutes les questions (pas seulement « À toi ») avec les mots-clés du bon choix (« potassium », « avant », « myéline ») dans la voix et le tableau de la même étape, et à l'étape 1 pour les questions `methode` (« loi binomiale », τ = 0,2 s, trace complète).
3. **Rendre bloquants les signaux de structure** : « draws nothing at step 1 » pour un exercice, `repeated_beat`, `fil_rouge` à 0 figure, et un retrait par le code d'un élément qui porte une sous-question « tracer » (`s_curve`) : refuser et réparer au lieu de signaler. Quand une phrase est coupée, couper aussi la phrase suivante si elle commence par « Mais », « donc », « Or ».
4. **Couverture d'énoncé et étapes hors énoncé (code)** : chaque verbe de l'énoncé (« donner E(X) et V(X) », « tracer », « expliquer », « écrire une requête ») doit avoir sa `box` (valeur, figure ou requête complète) ; refuser une étape d'exercice qui ne correspond à aucune sous-question (« Vérifier par le contraire », pôles).
5. **Cohérence des nombres (code + prompt)** : vérifier les nombres écrits dans une figure contre les données (6 sur 100 contre p = 0,03) ; au prompt : « toute valeur de référence avec laquelle tu compares (25 %, 50 %, seuil) se calcule au tableau avant d'être utilisée » (svt-lycee-exo). `strike` refusé sur un élément qui n'a pas été écrit comme erreur dans la même étape (`m_h2`, `t_steps`).
6. **Tolérances et niveau du sup** : tolérance par défaut = demi-unité du dernier chiffre demandé (jamais ± 0 sur un résultat stocké en flottant arrondi, cf. `8.38861e+06`) ; au sup, refuser une question `calcul` dont `expr` est un nombre seul ou une opération (`8`, `3`, `4 - 1`, `3 * 8`, `K * E`) et un QCM à un mot quand une valeur peut être calculée.

## Refus et escalades (lot B)
- Refus : **31** (Q4 : 39) ; escalades : **1** (Q4 : 1). Banc complet : 59 refus et 1 escalade (Q4 : 76 et 4) : baisse, et non hausse, sur ces fichiers.
- L'escalade d'elec (câblage) a disparu ; la seule escalade est **svt-college** : quatre refus `contrast` sur les verts de la feuille (#EFE3CF, #008343, #006B36, #1E5631), le modèle fonce la couleur par petits pas sans atteindre 3:1. Le message de réparation devrait proposer une couleur conforme (ou le code la corriger lui-même).
- Toujours présents : texte dans une figure sans `at` (svt-sup, info-college, info-sup ×3, elec), sous-chaîne absente (sql ×2, signaux), largeur de colonne (proba, auto), « ainsi de suite » interdit (svt-lycee, info-college), macro LaTeX inconnue `\xrightarrow` (svt-lycee), symbole inconnu `lib:rectangle` (info-lycee), chevauchements (auto). Nouveaux : `answer_given` / `one_op` qui ont bien pris (info-college, info-lycee, auto) ; « deux `qcm` de suite » (svt-sup) ; plan qui invente `s4_q4` (proba, 2e fois).
- Leçons coûteuses : svt-college (0,116 $, escalade) ; hors escalade, auto (0,027 $, 12 appels), elec (0,026 $), sql (0,026 $), proba (0,025 $).
