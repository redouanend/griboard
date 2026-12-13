# Q4s (2026-12-13) : Haiku contre Sonnet sur les mêmes leçons avec erreurs

Corpus :
- Haiku : `q4e-2026-12-12/`, déjà noté dans `q4e-2026-12-12/NOTES.md`. Les versions sans erreur sont notées dans `q4-2026-12-12/NOTES-A.md` et `NOTES-B.md`.
- Sonnet : `q4s-2026-12-13/`, 6 leçons.

Le code, le prompt et le protocole sont les mêmes : l'élève simulé se trompe à la 1re et à la 3e question, voit l'indice 1, puis répond juste. Seul le modèle change.

Ces notes portent sur toute la leçon (exactitude, couverture, niveau, clarté, questions, tableau, adaptation, voix + visuel). Pour Haiku, elles peuvent donc différer d'un demi-point de `NOTES.md`, qui notait surtout l'adaptation.

---

## maths-college : 3(x − 2) = 5x + 4 (4e) : Haiku 2,5 / Sonnet 4

| Critère | Haiku | Sonnet |
|---|---|---|
| Exactitude | Juste | Juste |
| Couverture | **S'arrête à « Résultat : −10 »** : x = −5 n'est ni trouvé ni vérifié | Va au bout : x = −5, puis vérification −21 = −21 |
| Niveau | 4e | 4e. L'en-tête dit pourtant « lycee » : le schéma refuse « collège » (voir plus bas) |
| Clarté, calcul ligne à ligne | Bonne, une ligne par opération | Bonne, avec la règle générale a(b − c) = ab − ac puis le cas 3(x − 2) |
| Questions | L'élève choisit la démarche. Une micro-question 3 × (−2) est ajoutée | L'élève choisit deux fois la démarche (développer, soustraire 3x), puis calcule chaque pas |
| Tableau | La balance est reprise par des étiquettes seulement | La balance est reprise, mais la voix dit « je dessine ces trois paquets » et le code a retiré les dessins `p1` à `p3` |
| Adaptation | E1 : bonne (« idée tentante »). E2 : **mauvais diagnostic** (balance au lieu de la distributivité). Le bogue du simulateur y est pour quelque chose | E1 : diagnostic juste, plus un mini-exemple aux nombres différents, 2(x + 1). E2 « ajouter 3x » : diagnostic juste (« faire le contraire »), plus l'exemple x + 2 = 5. **Le contenu préparé est conservé** |
| Voix + visuel | Correct | Bon. La leçon est longue : ≈ 6,4 min à la voix (cible 3 à 4) |

Citations :
- Haiku : « Tu as peut-être pensé qu'on peut retirer un terme d'un seul côté » (l'erreur réelle portait sur le −2).
- Sonnet : « Ton premier réflexe était d'ajouter 3x. »

## maths-lycee : la dérivée (1re) : Haiku 2,5 / Sonnet 4

| Critère | Haiku | Sonnet |
|---|---|---|
| Exactitude | Juste | Juste. Tous les calculs sont vérifiés : 1,125 ; 0,75 ; 0,625 ; 0,525 ; 0,5025 → 0,5 = f′(1) |
| Couverture | **La sécante qui tourne disparaît** après l'erreur. Il ne reste pas de limite écrite | La suite des sécantes (B en 3,5, 2, 1,5, 1,1, 1,01), la définition par la limite, la règle f′(a) = 0,5a, et le piège « pente moyenne » |
| Niveau | 1re, un peu léger | 1re, complet |
| Clarté | Bonne | Très bonne, une transformation par ligne. La voix lit des décimales longues (« zéro virgule vingt-cinq deux cinq zéro deux cinq ») |
| Questions | Calcul, QCM, calcul | Prédire la limite à partir de la liste des pentes : c'est le pas qui résiste. Ensuite, un calcul de sécante pour h = 0,01 et une application |
| Tableau | Voiture d = t². La tangente est tracée | Fil rouge de la rue en pente : sécantes successives, liste des pentes. **La tangente et la sécante AB ne sont jamais tracées** (le code a retiré `tang` et `sec`) |
| Adaptation | E1 : **mauvais diagnostic** (« diviser d par t » pour la réponse 9). E2 : bonne | E1 : diagnostic juste (« pente du B lointain »), plus un nouveau point B en 1,1, **ajouté** sans rien retirer. E2 « 3 » : diagnostic juste (abscisse prise pour la pente), écrit au tableau |
| Voix + visuel | Correct | Bon, mais long : ≈ 6,2 min (cible 3 à 4) |

Citations :
- Haiku : « Beaucoup pensent qu'il suffit de diviser d par t » (l'élève avait répondu 9).
- Sonnet : « tu as sans doute pris l'abscisse pour la pente ».

## physique-lycee-exo : résistance et LED (1re) : Haiku échec (non noté) / Sonnet 4

| Critère | Haiku | Sonnet |
|---|---|---|
| Statut | **Échec** après 1 étape. Coût 0,19 $, soit 10 fois une leçon. Cause : un chevauchement que le modèle ne peut pas corriger, et une escalade hors des règles de la mise en page cahier. La même leçon sans erreur (q4) valait 3,5, avec un calcul faux (0,21 W refusé) | Valide en 7 étapes, sans escalade |
| Exactitude | – | U_R = 6,9 V, I ≈ 31 mA, P_R ≈ 217 mW : tout est juste. Les tolérances acceptent 31 mA et 214 à 220 mW. Petite incohérence : « 220 mW » dans la solution, « 217 mW » dans le résultat |
| Couverture | – | Les deux sous-questions, plus une vérification par l'ordre de grandeur |
| Questions | – | L'élève choisit la méthode (additivité), puis l'isolement de I. Il calcule U_R, I et P_R. La question « isoler I » relève des maths, mais reste utile |
| Tableau | – | Circuit complet avec E, R et U_LED. U_R puis I sont reportés sur le schéma. La voix parle d'une « flèche violette » retirée par le code |
| Adaptation | – | E1 « additionner » : diagnostic juste, plus une autre image (« neuf euros à partager »). E2 « multiplier par R » : diagnostic juste, plus l'exemple 3x = 12. Le contenu est conservé |
| Voix + visuel | – | Bon, ≈ 5,5 min |

Citation :
- Sonnet : « Autre image : neuf euros à partager entre deux personnes. »

## chimie-lycee : tableau d'avancement (1re) : Haiku 4 / Sonnet 3

| Critère | Haiku | Sonnet |
|---|---|---|
| Exactitude | Juste | Juste |
| Couverture | Tableau **chimique** 2 H₂ + O₂ (4 et 3 mol), x max, réactif limitant | Après l'erreur 1, le tableau préparé en H₂/O₂ est **remplacé** par un tableau œufs/farines. Le réactif limitant n'est jamais trouvé sur une réaction chimique, et il n'y a pas de bilan final (objectif annoncé) |
| Niveau | 1re | Glisse vers une recette de cuisine : trop bas pour la 1re |
| Questions | Ciblées. s3 révèle un peu à l'avance le limitant (H₂) | La question s4 (« quelle valeur annule 2 − x ») redit la réponse de s3. Le QCM s5 suit la ligne « x max = la plus petite limite » : la réponse est presque donnée |
| Tableau | Tableau d'avancement plus figure de la recette, reprise trois fois | Tableau bien construit (ligne « en cours » 8 − 2x, 2 − x). La figure de la recette est abandonnée (signal `fil_rouge`) |
| Adaptation | Les deux diagnostics sont justes, avec deux images nouvelles (4 œufs → 2 crêpes, duos de danse) | Les deux diagnostics sont justes (« seulement les œufs », « la plus grande limite »). Mais la remédiation **substitue** l'analogie au contenu chimique |
| Voix + visuel | Bon | Bon, ≈ 4,5 min |

Citations :
- Haiku : « Tout à l'heure tu as répondu quatre. »
- Sonnet : « Prenons huit œufs et deux farines. » (le tableau de chimie disparaît).

## svt-college : la photosynthèse : Haiku 3 / Sonnet 3

| Critère | Haiku | Sonnet |
|---|---|---|
| Exactitude | « Phase sombre » est un terme daté. La version préparée contenait l'ATP et le NADPH | Juste. Le bilan en mots est niveau collège (la lumière y est notée comme réactif, une tolérance usuelle) |
| Couverture | Bilan, chloroplaste, deux phases, lumière | Besoins, entrées et sorties, chloroplaste, bilan, glucose, facteurs limitants : c'est le programme de collège |
| Niveau | **Hors programme** (deux phases) | Collège |
| Questions | Le QCM s4 sur les phases est hors niveau | **La question s5 a perdu sa prémisse** : « Que devient sa production de glucose ? » ne dit jamais qu'on retire la lumière. L'étape vient de parler de plus de lumière, donc « elle augmente » y est presque logique |
| Tableau | Feuille avec les flèches CO₂, lumière, O₂, et un point de chlorophylle | Plante, soleil, flèches eau, CO₂, O₂, zoom sur une cellule, « chloroplaste : la cuisine ». Fil rouge repris à chaque étape. Un geste vise `x_o2` au lieu de la cellule |
| Adaptation | E1 : la réécriture recopie la solution. E2 : bonne (usine sans courant) | E1 : diagnostic juste, plus une autre image (cuisine / bibliothèque), et le bilan est conservé. E2 : l'image (« cuisine sans feu ») est bonne, mais elle répond à une question mal posée |
| Voix + visuel | Les deux leçons commencent au milieu d'une phrase (« Pour cela… »). C'est un bogue du code : la phrase répétée est coupée | Même défaut (« La plante est donc capable… ») |

Citations :
- Haiku : « Distinguer phase lumineuse et phase sombre » (objectif hors collège).
- Sonnet : « le chloroplaste est la cuisine de la cellule, le noyau en est la bibliothèque ».
- Sonnet, le défaut : « Que devient sa production de glucose ? »

## info-lycee : maximum(liste), NSI 1re : Haiku 3 / Sonnet 4

| Critère | Haiku | Sonnet |
|---|---|---|
| Exactitude | **Faux** : avec `for x in liste`, le 1er élément *est* comparé à lui-même. Pourtant, la leçon dit « le premier élément n'est comparé à rien » et conclut n − 1 | Repère le problème (« comparer à lui-même ne sert à rien ») et passe à `liste[1:]` pour n − 1. Mais le code écrit au tableau garde `for x in liste` : il n'est pas mis à jour |
| Couverture | Fonction et n − 1 | Fonction, n − 1, puis déroulé complet sur [4, 9, 2, 7] avec le retour 9 et 3 comparaisons |
| Questions | Après l'erreur, **tout le code est donné**. s4 repose presque la même question que s3 | L'élève écrit l'opérateur du `if` (completer). Il prédit le champion, compte les comparaisons, vérifie le retour. Le 9 final est un peu évident |
| Tableau | Cases de la liste, m = 8 | Cases, flèche de lecture, « champion », traits de comptage. Plusieurs flèches ont été retirées par le code |
| Adaptation | E1 : la réécriture recopie la solution. E2 : bonne (« record affiché ») | E1 « additionner » : diagnostic juste (« on cherche un des nombres, pas un nouveau »), plus une image (duel). E2 « l'inverse, je crois » : la réponse simulée est vague, la remédiation tient en une phrase, mais elle est juste |
| Voix + visuel | Correct | Bon. Plan à 5,2 min, ≈ 6,1 min à la voix |

Citations :
- Haiku : « le premier élément n'est comparé à rien » (faux avec ce code).
- Sonnet : « Quel mot manque à la place de « … » dans la ligne du if ».

---

## Notes globales

| Leçon | Haiku | Sonnet |
|---|---|---|
| maths-college | 2,5 | 4 |
| maths-lycee | 2,5 | 4 |
| physique-lycee-exo | échec | 4 |
| chimie-lycee | 4 | 3 |
| svt-college | 3 | 3 |
| info-lycee | 3 | 4 |
| **Moyenne sur les 5 leçons communes** | **3,0** | **3,6** |
| Moyenne sur 6, échec compté 0 | 2,5 | 3,67 |
| Leçons valides | 5 sur 6 (7 sur 8 sur tout q4e) | 6 sur 6, sans escalade |

## Ce que Sonnet fait que Haiku ne fait pas

1. **Il diagnostique l'erreur réelle**, pas l'erreur anticipée : 6 cas sur 6 (12 sur 12 en comptant l'E2 vague d'info). Haiku y arrive dans 6 cas sur 10 sur ces leçons.
2. **La remédiation s'ajoute au contenu au lieu de le remplacer**, dans 5 leçons sur 6 : x = −5 vérifié, la sécante qui tourne et la limite, la règle a(b − c), le bilan de la photosynthèse. Seule exception : chimie, où l'analogie remplace la chimie.
3. **Il donne un autre angle** à chaque remédiation : un mini-exemple aux nombres différents (2(x + 1), x + 2 = 5, 3x = 12, B en 1,1) ou une image nouvelle (9 €, cuisine/bibliothèque, duel). Il ne recopie jamais la solution.
4. **Il mène les exercices jusqu'au résultat final et le vérifie** : maths-college, physique, info. Il fait écrire à l'élève le morceau de code qui résiste.
5. **Il est robuste** : 0 échec, 0 escalade (Haiku : 1 échec à 0,19 $). Il respecte mieux le niveau (pas d'ATP ni de phase sombre au collège). Son fil rouge est plus riche (suite de sécantes, circuit annoté au fil des calculs).

## Ce qui ne change pas (donc vient du prompt ou du code)

- **Même validation et aucune accélération** : « C'est bien ça : j'écris la réponse. » revient à chaque fois, que la réponse soit juste du 1er coup ou non. Les étapes suivantes restent complètes.
- **Les leçons dépassent la durée cible**, et c'est pire avec Sonnet, plus bavard : 4,5 à 6,4 min à la voix (Haiku : 4,0 à 5,1) pour une cible de 3 à 4 min.
- **Le code retire des dessins mais la voix les annonce encore** : « je dessine ces trois paquets », « flèche violette », tangente jamais tracée. Ce n'est pas un problème de modèle : le code retire l'élément (`left out`) sans corriger la phrase.
- **La leçon commence au milieu d'une phrase** après une coupe de répétition (`sentence cut (repeat)`) : svt, chez les deux modèles.
- **La solution, préparée avant la réponse, réfute un autre distracteur** que celui que l'élève a choisi : maths-lycee Q2 (1,125 contre 3), svt (« eau + CO₂ suffisent ? » contre « elle augmente »).
- **Le schéma de l'en-tête refuse `college`** (`header.niveau` : lycee, prepa_bts_but, licence ou master). Sonnet se rabat sur « lycee » pour deux leçons de collège, Haiku laisse « – ».
- **Les numéros de titres sont incohérents** dans les deux cas (« 2. 1) Développer… », « 2. À retenir »). Les gestes visent ce que le même temps vient d'écrire. Le simulateur donne des réponses peu naturelles (une phrase barrée chez Haiku, « l'inverse, je crois » chez Sonnet).
- **Le gabarit de remédiation est le même** : « Tu as d'abord pensé… » puis « Autre image : … ». Il vient du prompt. Sonnet le remplit mieux.

## Coût

| | Haiku (5 leçons valides) | Haiku (6, échec compris) | Sonnet (6) |
|---|---|---|---|
| Coût total | 0,097 $ | 0,290 $ | 1,634 $ |
| Par leçon | **0,019 $** | 0,048 $ | **0,272 $** |
| Par minute de plan | **0,0047 $** (20,8 min) | 0,0135 $ (21,5 min) | **0,058 $** (28,0 min) |
| Par minute à la voix | 0,0044 $ (21,9 min) | – | 0,049 $ (33,4 min) |

- L'écart réel est d'environ **14 fois par leçon** et **12,5 fois par minute**, et non 20 fois. Sonnet fait moins de réparations par appel, et ses leçons sont plus longues.
- Pour comparaison, l'offre la moins chère rapporte ≈ 0,058 €/min, soit environ 0,06 $.
  - **Sonnet partout** : la génération seule mange **≈ 100 % de ce revenu**, avant la voix (TTS), le serveur et les frais Stripe. La marge est nulle ou négative.
  - **Haiku** : ≈ 8 % du revenu, ou ≈ 23 % en comptant ses échecs à 0,19 $ (un taux de 1 sur 8 lisse ce chiffre à ≈ 0,011 $/min sur tout q4e).

## Recommandation : (b), à mesurer, avec une variante (b′)

- **(d) Sonnet partout : non.** À 0,058 $/min, il consomme tout le revenu de l'offre de base. Sa note n'est que de +0,6 sur 5, et ses leçons sont 1 à 2 min trop longues.
- **(a) Haiku partout : non plus tel quel.** Ses défauts sont graves : mauvais diagnostics, remédiation qui remplace le contenu (résultat final perdu), erreur de fond en info, échec coûteux. Une leçon qui oublie x = −5 ou n log n (info-sup) fait perdre la confiance de l'élève.
- **(c) Sonnet pour le supérieur seulement : pas mesuré ici.** Ce lot n'a aucune leçon du supérieur. Haiku y a pourtant ses plus mauvaises notes (info-sup 2, proba 3). C'est à tester sur info-sup et inge-sup-proba avant de choisir. (c) se justifie surtout si l'offre du supérieur est plus chère.
- **(b) Sonnet pour le plan (en-tête), Haiku pour les étapes : à adopter comme base.**
  - Plusieurs gains de Sonnet viennent du plan : niveau respecté (pas de phase sombre), sous-questions et résultat final prévus, figure du fil rouge riche (suite de sécantes, circuit), erreurs typiques plus justes. Or ce sont les erreurs typiques qui nourrissent les solutions et les indices.
  - L'en-tête ne représente que 1 appel sur 10 à 15. Estimation à mesurer : ≈ 0,03 à 0,05 $ par leçon, soit ≈ 0,01 à 0,015 $/min (≈ 20 à 25 % du revenu).
- **Limite de (b)** : le meilleur gain de Sonnet est l'adaptation (diagnostic juste, ajout plutôt que remplacement). Or l'adaptation se joue dans les **étapes réécrites**, qu'Haiku écrirait encore.
  - D'où la variante **(b′)** : Sonnet pour l'en-tête **et** pour les seules étapes réécrites après une erreur (≈ 2 par leçon). Estimation : ≈ 0,08 à 0,10 $ par leçon, soit ≈ 0,02 $/min (≈ un tiers du revenu).
  - (b′) n'est acceptable que si le passage par Sonnet est plafonné, par exemple à 2 réécritures par leçon.
- **Avant de payer plus, corriger ce qui vient du code**, puis remesurer Haiku. Ces corrections profitent aux deux modèles, et Haiku pourrait alors rendre (b′) inutile :
  - liste d'erreurs typiques (`misconceptions`) avec diagnostic fait par le code ;
  - remédiation additive vérifiée par un validateur (étape préparée gardée intacte, résultat final exigé) ;
  - voix corrigée quand un dessin est retiré ;
  - `college` accepté dans `header.niveau` ;
  - validation différenciée et accélération après une réponse juste du 1er coup ;
  - durée plafonnée.
- **Prochaine mesure** : relancer les 6 leçons de ce lot plus info-sup et inge-sup-proba, en (b) puis en (b′), avec le même protocole d'erreurs. Garder (b) si la moyenne atteint ≥ 3,4 pour ≤ 0,015 $/min.
