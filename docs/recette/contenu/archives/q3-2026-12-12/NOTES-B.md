# Relecture Q3 (lot B) : SVT, informatique, sup ingé (12 leçons), comparée à Q2

Sources : APRÈS = `q3-2026-12-12/<id>.md`, AVANT = notes de `q2-2026-12-12/NOTES-B.md` (pas renoté).
Notes sur 5. Ex = exactitude, Cou = couverture, Niv = niveau, Cla = clarté, Q = questions, Tab = tableau, Péda = pédagogie de fond, Méth = méthode et calculs, Sch = schématisation des exercices (pour une notion : objet central dessiné), Anim = animations et gestes, Val = valeur ajoutée voix + tableau face à un chat texte.

| id | Ex | Cou | Niv | Cla | Q | Tab | Péda | Méth | Sch | Anim | Val | Global |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| svt-college | 4 | 3 | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 |
| svt-lycee | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 2,5 |
| svt-lycee-exo | 3 | 2 | 3 | 3 | 2 | 2 | 2 | 3 | 1 | 1 | 1 | 2 |
| svt-sup | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 2,5 |
| info-college | 4 | 3 | 4 | 4 | 3 | 2 | 3 | 3 | 1 | 2 | 2 | 3 |
| info-lycee | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 1 | 2 | 2 | 2,5 |
| info-sup | 4 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 2 | 3 | 2 | 2,5 |
| info-sup-sql | 3 | 4 | 2 | 4 | 2 | 2 | 3 | 4 | 1 | 2 | 2 | 3 |
| inge-sup-proba | 4 | 3 | 3 | 3 | 2 | 3 | 3 | 4 | 1 | 2 | 2 | 3 |
| inge-sup-signaux | 3 | 3 | 3 | 4 | 2 | 4 | 4 | 3 | 4 | 4 | 4 | 3,5 |
| inge-sup-elec | 3 | 3 | 4 | 3 | 2 | 3 | 3 | 3 | 4 | 3 | 3 | 3 |
| inge-sup-auto | 4 | 3 | 3 | 3 | 2 | 2 | 3 | 4 | 2 | 2 | 2 | 3 |

Moyennes APRÈS (avant entre parenthèses) : Ex 3,3 (3,25) · Q 2,2 (2,6) · Méth 3,25 (2,9) · Sch 2,1 (2,5) · Anim 2,3 (2,6) · **Val 2,3 (2,3)** · Global **2,9 (3,0)**.

Constat d'ensemble : le nouveau prompt a amélioré la forme du raisonnement écrit (erreur classique écrite puis barrée dans 12/12, « À retenir » en étapes à l'infinitif dans 11/12, calcul ligne à ligne plus fréquent, plusieurs erreurs de fond de Q2 corrigées). Mais il n'a **pas** produit le « montrer au lieu de dire » visé : 5 leçons sur 12 n'ont aucune figure, 5 exercices sur 7 ne dessinent rien à l'étape 1, l'élève ne propose la méthode dans **aucun** exercice, et la réponse est encore donnée avant la question dans 10 leçons sur 12.

---

## Fiches par leçon

### svt-college : photosynthèse (3/5) · avant 3 · **pareil**
Mieux : feuille dessinée avec soleil et flèches CO₂, eau, lumière ; stomates et équation en mots (bon niveau collège). Moins bien : figure jamais reprise après l'étape 2, chloroplaste en texte seulement, coût ×5 (0,116 $, 1 escalade sur un contraste de couleur).
- Fil rouge : f_feuille n'est pas reprise (signal du code) ; pas de flèche O₂ sortante, alors que c'est la réponse de la question 1.
- Q2 : l'indice donne presque la réponse : « le nom de l'organite qui contient le mot « chloro » ».
- Défauts : 1) étape 1, phrase dite deux fois : « On appelle ce processus la photosynthèse… » ; 2) preuve expérimentale (amidon, eau iodée) toujours absente ; 3) organites listés en texte (« Noyau · … · Mitochondrie ») au lieu d'une cellule dessinée.

### svt-lycee : méiose et brassage (2,5/5) · avant 2,5 · **pareil**
Mieux : les termes « interchromosomique » et « intrachromosomique » sont dans les objectifs ; vraie image fil rouge (f_paires reprise aux étapes 3 et 4). Moins bien : nouvelle erreur de fond au bilan, une affirmation vraie barrée.
- Erreur de fond nouvelle : le crossing-over augmente bien le nombre de gamètes génétiquement différents ; le bilan dit le contraire : « le nombre de gamètes vient du seul tirage ».
- Étape 2 : `strike t_meme` barre l'énoncé juste « Même taille, mêmes gènes… versions différentes ».
- Réponse avant question : Q1 « des deux parents » écrit juste avant (« Chromosome recombiné : morceaux du père et de la mère ») ; Q2 = 2 × 2, une seule opération.
- Défauts : 1) « croire que le crossing-over double le nombre de gamètes » réfuté à tort ; 2) méiose I / II et 2²³ toujours absents, crossing-over dessiné comme une ellipse ; 3) annonce fausse : « Dans la notion suivante, on verra que ce choix se fait au hasard » (la suite est le crossing-over). Coquilles : « Le fécondation », « le gamène ».

### svt-lycee-exo : gènes liés (2/5) · avant 3 · **moins bien**
Moins bien : plus aucune figure (le diagramme en barres et les cercles sur les effectifs de Q2 ont disparu), le crossing-over n'est jamais expliqué alors que l'énoncé dit « Expliquer les résultats ». Mieux : l'erreur « recombinés du même chromosome » a disparu (avec l'explication).
- Pas de schéma de la situation (P × P → F1 → croisement-test), pas de chromosomes L R // l r ; l'élève ne propose jamais la méthode.
- Q4 donnée avant : « Ils sont donc deux gamètes sur quatre possibles » puis question « quelle part ? ».
- Défauts : 1) conclusion « gènes liés » jamais écrite ni encadrée ; 2) piège confus : « un résultat proche de 50 % ne prouve pas l'indépendance » ; 3) dominance posée dans les données, pas déduite de la F1. Titres décalés (étape 6 titrée « 5. À retenir »), « Une gamète ».

### svt-sup : potentiel d'action, L2 (2,5/5) · avant 2,5 · **pareil**
Mieux : les deux erreurs de Q2 corrigées (« aucun potentiel d'action », retour au repos sous le seuil), période réfractaire ajoutée et utilisée pour le sens de propagation. Moins bien : les canaux Na⁺/K⁺ sont annoncés dans les objectifs et jamais traités.
- Figure : le code a retiré la courbe et la ligne de seuil (`c_v`, `seuil`, `l_seuil`) ; l'étape 2 anime donc `t → 4` sur rien, et l'indice renvoie à une ligne absente : « la valeur du seuil tracée en rouge ».
- Q1 donnée par la règle écrite juste avant (« ne part qu'au-delà du seuil »). Aucun calcul au niveau L2 ; « conduction saltatoire » jamais nommée.
- Défauts : 1) objectif « rôle des canaux Na⁺ et K⁺ » non traité ; 2) indice renvoyant à une figure retirée ; 3) neurone dessiné à l'étape 1 puis jamais repris (pas d'axone avec nœuds de Ranvier).

### info-college : algorithme et Scratch, 5e (3/5) · avant 3,5 · **moins bien**
Mieux : l'erreur « chaque bloc fait une seule action » a disparu, durée dans la cible (2,8 min), aucun refus. Moins bien : plus aucune figure ; le carré du lutin et la boucle ont disparu, les scripts Scratch sont décrits en texte.
- Étape 4 : `strike t_rule` barre la règle juste « Avancer se fait dans la direction actuelle ».
- Q1 attend « jambon » : réponse trop précise pour « la garniture ».
- Défauts : 1) aucun bloc Scratch dessiné ni trajet du chat pour les scripts A et B ; 2) règle juste barrée ; 3) critère « Chaque instruction s'exécute-t-elle après la précédente ? » redondant avec l'ordre.

### info-lycee : maximum d'une liste (2,5/5) · avant 3 · **moins bien**
Mieux : l'erreur n − 1 / n est corrigée (4 tests pour 4 éléments, cohérent avec `for x in liste`) ; contre-exemple des négatifs pour refuser 0, très bon. Moins bien : la fonction n'est toujours jamais écrite en entier, et le `return` n'apparaît nulle part ; plus de figure (les flèches numérotées de Q2 ont disparu).
- Contradiction : « le premier élément comparé est 7 » (étape 3) puis « la boucle teste aussi 3 contre lui-même » (étape 4).
- Q2 et Q3 données avant : « x = 7 : 7 > 3 est vrai » puis la liste « tour 1 … tour 4 » entourée sur « tour 4 ».
- Défauts : 1) pas de code complet indenté avec `return candidat` ; 2) contradiction sur le premier élément comparé ; 3) la question de l'énoncé « pour n éléments » n'est jamais posée à l'élève (seulement 4).

### info-sup : tri fusion n log n (2,5/5) · avant 2,5 · **pareil**
Mieux : la fusion est montrée pas à pas (2, puis 2 3 4) et la formule n/2ᵏ = 1 ⇔ k = log₂ n est posée ; plus de « 16 ≠ 16 ». Moins bien : l'arbre de découpe n'est toujours pas dessiné alors que la voix dit « un niveau entier de l'arbre ».
- Étape 1 sans titre, le même temps (phrase et texte) est répété deux fois, et la division elle-même n'est jamais montrée.
- Q1 (`n`) et Q3 (`n log n`) : réponse au tableau juste avant (« Coût par niveau : au plus n. Nombre de niveaux : log₂ n »). `strike t_niv` barre l'énoncé juste « n éléments au total ».
- Défauts : 1) récurrence T(n) = 2T(n/2) + n absente (niveau L2) ; 2) « Le découpage se répète… » dit deux fois ; 3) arbre absent.

### info-sup-sql : moyenne par étudiant (3/5) · avant 3 · **pareil**
Mieux : erreur « l'ordre d'écriture suit le chemin des données » disparue, HAVING présent dans le bilan, coût divisé par 15 (0,018 $). Moins bien : toujours aucune donnée montrée (pas de mini-table, pas de paquets GROUP BY), questions toutes à un mot.
- Écho tronqué : « **Réponse :** id = i.id_etudiant » (le `e.` manque).
- Questions de niveau lycée (AVG, ASC/DESC) ; la définition de HAVING est un « Mot nouveau » de l'étape même de la question HAVING.
- Défauts : 1) aucune table de données ni regroupement dessiné ; 2) requête finale sur une seule ligne ; 3) geste hors sujet : `circle « JOIN »` pendant qu'on parle du filtre de promo.

### inge-sup-proba : binomiale et Poisson (3/5) · avant 3 · **pareil**
Mieux : numérotation des sous-questions juste, termes de la somme écrits (« 1+6+18+36+54 = 115 »), plus de figure vide ni de phrase orpheline, aucun refus. Moins bien : V(X) n'est toujours pas calculée (seulement la formule dans « À retenir »), et la loi P(X = k) de la binomiale manque toujours.
- Q2, Q3 et Q4 données avant : « on impose λ = E(X) » avec E(X) = 6 au tableau ; les trois seuils écrits avant « est-elle justifiée ? » ; « 115 » puis « multiplier par e⁻⁶ ».
- Pas de diagramme en barres de Poisson avec la zone k ≤ 4.
- Défauts : 1) V(X) = 5,82 oubliée ; 2) étape 4, phrase hors sujet : « la Poisson doit reproduire la moyenne de X » ; 3) aucune figure.

### inge-sup-signaux : Fourier et carré (3,5/5) · avant 2 · **mieux**
Mieux, nettement : le carré se construit sous les yeux (fondamentale, + h3, + h5), la figure est reprise sur 3 étapes, un spectre en raies apparaît, amplitudes 4/(nπ) données. C'est la seule leçon du lot où l'image fait comprendre.
- Erreur reconduite : « les harmoniques impaires 3, 5, 7… » oublie le rang 1 (la fondamentale est impaire).
- Q1 donnée avant : « Les harmoniques ajoutées sont les multiples impairs » (étape 2) ; la raison de symétrie reste vague, sans le calcul sin(nω(t + T/2)) = (−1)ⁿ sin(nωt). `strike t_sym` puis `strike t_per` barrent deux affirmations justes.
- Défauts : 1) objectif « Définir la transformée » sans formule X(f) ; 2) spectre limité à 2 raies, h5 jamais ajoutée après la question ; 3) 5,1 min.

### inge-sup-elec : filtre RC (3/5) · avant 3,5 · **pareil** (gains et pertes s'équilibrent)
Mieux : Z_C et le pont diviseur sont écrits (sous-question 1 enfin abordée), f_c en 2 chiffres significatifs (1,6 × 10³ Hz), Bode construit en deux droites. Moins bien : nouvelle erreur de fond, et le calcul du gain à 10 kHz n'est plus fait par l'élève.
- Erreur nouvelle : « un condensateur bloque le continu : la sortie est nulle » (faux : en continu, V_s = V_e, H = 1, ce que dit la phrase suivante).
- La simplification algébrique de H est un QCM ; le calcul −16 dB est devenu « supérieur ou inférieur à −3 dB ? » (contournement de la règle « calcul jamais en QCM »). Q4 (0 dB) donnée juste avant : « H vaut un… sans l'atténuer ».
- Défauts : 1) l'erreur sur le continu ; 2) Bode sans graduations ni point à 10 kHz ; 3) étape 1 : phrase dite deux fois, pas de titre, figure du circuit jamais reprise.

### inge-sup-auto : premier ordre (3/5) · avant 3,5 · **moins bien**
Mieux : l'indice faux « nombre entier de τ » a disparu (e⁻³ ≈ 0,05), pente à l'origine calculée (50 V/s). Moins bien : la courbe arrive d'un bloc à la fin, sans aucun des repères annoncés ; 5,7 min au lieu de 3 à 4.
- τ encadré dès l'étape 1, alors que c'est la sous-question 2 ; s(t) n'est jamais écrite en entier (« Dans la formule de s(t) »).
- Q1 donnée avant (« s(∞) = KE », « E = 2 V, gain K = 5 ») ; Q2 et Q5 qualitatives et triviales ; t₅% posé en `completer` pour échapper à la règle sur les genres.
- Défauts : 1) « tu dois retrouver ces trois repères » sur la courbe, mais aucun n'y est tracé ; 2) étape 3 titrée « Pourquoi la valeur finale vaut 10 V » mais parle de τ ; 3) tangente et bande ±5 % absentes.

---

## Récapitulatif

| id | avant (Q2) | après (Q3) | tendance |
|---|---|---|---|
| svt-college | 3 | 3 | = |
| svt-lycee | 2,5 | 2,5 | = |
| svt-lycee-exo | 3 | 2 | − |
| svt-sup | 2,5 | 2,5 | = |
| info-college | 3,5 | 3 | − |
| info-lycee | 3 | 2,5 | − |
| info-sup | 2,5 | 2,5 | = |
| info-sup-sql | 3 | 3 | = |
| inge-sup-proba | 3 | 3 | = |
| inge-sup-signaux | 2 | 3,5 | + |
| inge-sup-elec | 3,5 | 3 | = / − |
| inge-sup-auto | 3,5 | 3 | − |
| **Moyenne** | **3,0** | **2,9** | 1 mieux, 6 pareil, 5 moins bien |

Coût du lot : 0,355 $ (avant 0,451 $). Plus de cas très chers : svt-college 0,116 $ et inge-sup-elec 0,103 $ (une escalade chacun) ; info-sup-sql passe de 0,277 $ à 0,018 $.

## Ce qui s'est amélioré
- **Erreurs de fond de Q2 corrigées dans 7 leçons** : n comparaisons (info-lycee), « rien ne se passe » et « quelle que soit la force » (svt-sup), « nombre entier de τ » (auto), ordre des clauses (sql), « 16 ≠ 16 » (info-sup), « tous différents » (svt-lycee), « chaque bloc une seule action » (info-college).
- **Erreur classique écrite, barrée, réfutée** : 12/12, avec en général une vraie raison (contre-exemple des négatifs en info-lycee, 1/RC pris pour une fréquence en elec, 3,7 V au lieu de 6,3 V en auto).
- **« À retenir » = méthode à l'infinitif** dans 11/12 (svt-college reste un résumé).
- **Calcul ligne à ligne plus visible** : somme 1+6+18+36+54 (proba), f_c avec unités SI (elec), 1 − 0,37 puis × 10 (auto).
- **Une vraie construction visuelle** : inge-sup-signaux (carré par harmoniques, spectre) ; fil rouge réel dans svt-lycee (f_paires sur 3 étapes).
- **Sous-questions mieux numérotées** dans les exercices (proba, elec, auto).

## Ce qui reste ou a empiré (motifs transverses)
1. **Réponse donnée avant la question : 10/12** (toutes sauf svt-college et info-college). Le détecteur `answer_given` n'a refusé qu'une fois (sql) : il cherche la chaîne exacte, or la réponse passe par la règle appliquée (« λ = E(X) » + « E(X) = 6 »), une liste qui l'énumère (« tour 1 … tour 4 ») ou la voix (« deux gamètes sur quatre »).
2. **L'élève ne propose jamais la méthode : 0/7 exercices** n'ont de « À ton avis, on fait quoi ? ». Le tuteur annonce la méthode puis demande le résultat d'une seule opération.
3. **Aucune figure : 5/12** (svt-lycee-exo, info-college, info-lycee, info-sup-sql, inge-sup-proba) ; **exercice sans schéma à l'étape 1 : 5/7** (signal `situation` du code, ignoré). Fil rouge réellement repris : 2/12 seulement (svt-lycee, signaux). Trois leçons ont perdu en Q3 la figure utile qu'elles avaient en Q2 (svt-lycee-exo, info-college, info-lycee).
4. **Gestes sur ce qu'on vient d'écrire** : encore majoritaires (de 7/11 à 17/18 selon le signal du code) ; nouveau défaut : **une affirmation juste barrée** dans 4 leçons (svt-lycee, info-college, info-sup, signaux ×2), parce que `strike` vise un texte déjà au tableau au lieu du texte de l'erreur.
5. **Questions sans enjeu au supérieur : 7/7** leçons de sup ont au moins une question à une opération ou à un mot (AVG, DESC, Oui/Non, 0 dB, « monte puis se stabilise »).
6. **Contournement de « calcul jamais en QCM »** : 4 leçons (svt-lycee-exo, info-lycee, elec, auto). Le refus « calcul en QCM » suivi du refus « jamais deux fois le même genre » pousse le modèle à étiqueter un calcul en `predire`/`completer` ou à remplacer le calcul par une comparaison qualitative (elec : −16 dB → « inférieur à −3 dB ? »).
7. **Sous-questions ou objectifs non traités : 6/12** (V(X) en proba, conclusion et explication en svt-lycee-exo, canaux Na⁺/K⁺ en svt-sup, définition de la transformée en signaux, code complet en info-lycee, calcul du gain fait par le tuteur en elec).
8. **Erreurs de fond nouvelles : 3** (svt-lycee sur le crossing-over, elec sur le continu, info-lycee contradiction 7/3) ; reconduite : 1 (signaux « 3, 5, 7 »).
9. **Forme** : phrase ou temps dit deux fois en étape 1 (svt-college, info-sup, elec), étape 1 sans titre (info-sup, elec), titres décalés (svt-lycee-exo, auto), figure retirée par le code mais citée par l'oral (svt-sup). Durée au-dessus de la cible : 7/12 (auto 5,7 min, signaux 5,1 min).

## Refus et escalades (lot B)
- Refus : 30 (Q2 : 39) ; escalades : 2 (Q2 : 1) — svt-college (contraste #EFE3CF puis figure inconnue, en boucle 4 fois) et inge-sup-elec (dipôle non relié puis ancre `r1.a` inconnue, 4 fois).
- Nouveaux refus dus aux règles Q3 : « calcul jamais en QCM » (4 leçons) puis « jamais deux fois le même genre » (5 leçons, dont svt-college deux fois de suite). Ces deux règles se combinent mal et causent les contournements du motif 6.
- Toujours présents : sous-chaîne absente du texte (info-sup, signaux, auto), id hors motif (svt-lycee, info-sup), `ask` trop long (svt-sup, signaux), `strike` sur une courbe (signaux), largeur de colonne (sql).
- Les escalades viennent de **reprises partielles qui répètent la même erreur** (le message de réparation n'apprend pas au modèle à déclarer la figure avant de dessiner dedans, ni la bonne syntaxe d'ancre du dipôle).

## Nouvelles règles de prompt ou de contrôle
1. **Contrôle « réponse avant question » élargi (code)** : refuser si la réponse attendue, sa valeur numérique, ou *toutes* les prémisses littérales du calcul (ex. `expr` évaluable avec les seules valeurs déjà au tableau en une opération) figurent dans les textes ou la voix des temps précédents de l'étape ; ajouter au prompt : « le dernier temps avant la question pose le problème, jamais la règle déjà appliquée au cas ».
2. **Exercice = question de méthode obligatoire (contrôle de plan)** : dans un exercice, la première question de chaque sous-question qui résiste est de genre `methode` (« À ton avis, on fait quoi ? », 3 options de démarches, distracteurs = démarches fautives fréquentes) ; le calcul vient après. Le code refuse un exercice sans aucune question de ce genre.
3. **Figure imposée dès le plan, pas en fin de leçon** : chaque étape d'explication du plan déclare son `objet` (figure créée ou reprise) ; un exercice déclare en étape 1 le schéma de la situation (croisement, table de données, circuit, liste) ; refuser un plan sans figure ou où la figure de l'étape 1 n'est reprise dans aucune étape suivante. Préciser dans le prompt qu'une figure retirée par le code entraîne la suppression des phrases qui la citent.
4. **`strike` réservé au texte de l'erreur** : le code refuse un `strike` dont la cible n'a pas été écrite dans le même temps ou la même solution sous la forme « Erreur : … » / « On pourrait penser… » (évite de barrer une affirmation juste, vu 5 fois).
5. **Règles de genre de question non contradictoires** : quand le refus « calcul jamais en QCM » se produit, autoriser deux `calcul` de suite plutôt que d'imposer un autre genre ; refuser `predire`/`completer` dont la réponse est un nombre ; au supérieur, exiger qu'au moins une question par sous-question demande ≥ 2 opérations (vérifiable sur `expr`).
6. **Couverture vérifiée par le code** : chaque sous-question numérotée de l'énoncé doit avoir un résultat encadré (`box`) dans une étape (V(X), conclusion « gènes liés », code complet avec `return`) ; chaque objectif listé doit apparaître dans un titre d'étape, sinon le retirer des objectifs. Ajouter une vérification de cohérence physique simple dans le prompt : « avant d'écrire une limite (f → 0, t → ∞), dis la valeur de H ou de s et vérifie que la phrase la respecte ».
