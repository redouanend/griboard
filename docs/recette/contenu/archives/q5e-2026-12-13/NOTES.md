# Q5e (2026-12-13) : adaptation aux erreurs après Q5 — notes de recette

Corpus : 8 leçons de `docs/recette/contenu/q5e-2026-12-13/` (Haiku, après Q5). Comparaison :
- Haiku-Q4 : `archives/q4e-2026-12-12/NOTES.md` (notes d'adaptation) et `archives/q4s-2026-12-13/NOTES.md` (notes de leçon) ;
- Sonnet-Q4 : `archives/q4s-2026-12-13/NOTES.md` (6 leçons, pas de leçon du supérieur).

Protocole : l'élève simulé se trompe aux 1re et 3e questions, voit l'indice 1, puis répond juste ; ailleurs, juste du 1er coup.
Ce que Q5 change : erreurs typiques (`misconceptions`) prévues avec chaque question et reconnues par le code ; indice construit sur la réponse fausse ; reprise **ajoutée en tête** de l'étape suivante, l'étape préparée gardée telle quelle ; validation distincte après une réussite du 1er coup.

Deux notes par leçon : **adaptation /5** (erreur, indice, reprise, conservation, 1er coup) et **leçon /5** (toute la leçon, comme dans `q4s/NOTES.md`).

---

## Constats communs (valables pour les 8 leçons)

- **Le mécanisme marche** : 16 erreurs sur 16 reconnues, 15 comme « prévue » (physique E1 « non prévue »). Chaque reprise cite la réponse (« Tout à l'heure, tu as répondu… »). Le validateur `reprise_cite` a refusé 4 premières versions, puis la reprise est passée.
- **L'étape préparée est gardée entière** dans 16 cas sur 16 : aucune perte due à la remédiation (alors que Haiku-Q4 perdait x = −5, la sécante qui tourne, V(X), n log n).
- **La validation est différenciée** : « C'est bien ça » après l'indice, « Du premier coup ! » sinon. Les phrases sont justes à chaque fois.
- **La suite n'est pas allégée** après une réussite du 1er coup : seule la phrase change, l'étape reste complète, et deux leçons posent une question redondante (info-lycee s6, physique s4). Les leçons restent longues : 4,2 à 6,2 min à la voix (cible 3 à 4).
- **L'indice est un diagnostic, pas un indice** : « Tu as choisi X : <origine> ». Il nomme la cause sans orienter vers l'action. Puis la reprise **redit la même phrase** : l'élève entend la même explication deux fois (info-lycee, physique E2, chimie E1, proba E1).
- **L'« autre angle » est le point faible** : 5 mini-exemples sur 16 sont confus ou faux (détails par leçon).

---

## maths-college : 3(x − 2) = 5x + 4 — adaptation 3 / leçon 3,5

- **E1 « Je divise les deux côtés par 3 »** : prévue, très crédible. Indice construit dessus.
  Reprise : cite la réponse, mais **la cause est confuse** et le mini-exemple n'a pas de sens.
  - « Diviser par 3 : seul le 3 disparaît, pas le −2. »
  - « un tiers de ce côté ne ferait pas la même chose »
  De plus, la solution affirme que diviser par 3 « ne marche pas » : c'est faux, c'est seulement peu commode.
- **E2 « Ajouter 3x partout »** : prévue, crédible. Reprise correcte, avec un contre-exemple chiffré (3x − 3x = 0 contre 6x).
  Bémol : la question dit « regrouper les x à gauche », mais le résultat les met à droite (−6 = 2x + 4).
- **Conservé** : oui. x = −5 est trouvé puis vérifié (−21 = −21), alors que Haiku-Q4 s'arrêtait à −10.
- **1er coup** : « Du premier coup, c'est ça. » en s6. Rien n'est allégé, mais c'est la dernière étape.
- **Comparaison** : Haiku-Q4 2,5 / 2,5. Sonnet-Q4 leçon 4 (diagnostic juste et exemple 2(x + 1) clair). Q5 rattrape la couverture, pas la qualité de l'angle.

## maths-lycee : la dérivée — adaptation 3,5 / leçon 3

- **E1 « 2,4 »** (6 ÷ t_D) : prévue, crédible. Indice construit dessus.
  Reprise : cause juste, mais le mini-exemple prend des points **qui ne sont pas sur la courbe** h = t² (h(4) = 7 au lieu de 16).
  - « avec F à une seconde et G à quatre secondes »
- **E2 « 1,1 »** (1,21 ÷ 1,1) : prévue, crédible. Reprise **bonne** : nouveaux points A(2 ; 4) et E(2,5 ; 6,25), sur la courbe, calcul juste (4,5).
  - « Diviser 6,25 par 2,5 ne donne pas la pente »
- **Conservé** : oui. La sécante AE qui tourne vers la tangente est gardée (Haiku-Q4 la perdait).
- **Défauts de leçon (hors adaptation)** :
  - les coordonnées de D ne sont jamais données (« Le point D est plus loin ») : la question s3 se lit seulement sur le graphe ;
  - la tangente est retirée par le code (`tan` left out) ;
  - la limite n'est jamais conclue : 2,1 n'aboutit pas à f′(1) = 2 ;
  - les numéros de titres sont faux (« 3. » pour l'étape 4).
- **1er coup** : « Du premier coup ! J'écris la réponse. » Rien n'est allégé.
- **Comparaison** : Haiku-Q4 2,5 / 2,5. Sonnet-Q4 4 (suite des sécantes et limite 0,5). L'écart se réduit, mais il reste sur la notion de limite.

## physique-lycee-exo : R et LED — adaptation 3 / leçon 3,5

- **Statut** : valide, sans escalade (Haiku-Q4 : échec à 0,19 $). Résultats justes : I ≈ 0,031 A, P_R ≈ 0,22 W.
- **E1 « I = E / R »** : très crédible, mais classée **« non prévue »**, alors que la solution réfute exactement ce choix. L'indice reste donc générique (« Quelle tension reste-t-il vraiment… »).
  Reprise : **citation en double**, puis une bonne image (pile de 5 V, la LED en prend 2).
  - « Tout à l'heure, tu as répondu « E / R ». Tout à l'heure… »
- **E2 « 9,0 V »** : prévue, mais peu crédible, puisque 6,9 V vient d'être écrit à l'étape précédente.
  Reprise : **la même image de pile de 5 V** que pour E1. Il n'y a pas de nouvel angle (c'est la même idée fausse).
- **Conservé** : oui, avec les deux sous-questions.
  Défaut de plan : s4 recalcule U_R après I (ordre inversé, question redondante). Le geste vise `U_LED` alors que la voix parle de U_R.
- **1er coup** : correct (« Du premier coup ! » en s4 et s6). Rien n'est allégé.
- **Comparaison** : Haiku-Q4 échec. Sonnet-Q4 4 (image des « neuf euros », sans doublon).

## chimie-lycee : tableau d'avancement — adaptation 4,5 / leçon 4 (meilleure leçon)

- **E1 « l'oxygène O₂ »** : prévue, l'erreur typique. Reprise **bonne** : nouveaux nombres (1 mol H₂, 3 mol O₂), le calcul 0,5 contre 3, sans recopier la solution.
  - « l'hydrogène ne permet qu'une demi-fois la réaction »
- **E2 « 2 »** (x max pris pour l'eau formée) : prévue, très crédible. Reprise bonne (2 mol H₂, 5 mol O₂ → x max = 1, eau = 2).
  - **Bogue** : le texte de l'erreur a perdu son LaTeX, et l'indice montré à l'élève est tronqué : « puisque c'est la valeur de. »
  - Bémol : le résultat du mini-exemple (2 mol) est égal à la réponse fausse de l'élève. Ça peut prêter à confusion.
- **Conservé** : oui. Le tableau **chimique** reste (Sonnet-Q4 le remplaçait par des œufs).
  Défaut : en s4, la voix définit le « réactif limitant » alors que le tableau définit x max. Signal `reponse_avant` en s4.
- **1er coup** : correct, mais rien n'est allégé.
- **Comparaison** : Haiku-Q4 4,5 / 4. Sonnet-Q4 3. Haiku reste devant.

## svt-college : la photosynthèse — adaptation 3 / leçon 2,5

- **E1 « Oui, sans lumière »** : prévue, mais un peu grossière.
  Reprise : la cause est circulaire (« l'envie de penser que la plante vit sur ses réserves »). L'image est acceptable, mais bancale.
  - « Imagine une lampe qui s'éteint : la cuisine reste en place »
- **E2 « Elle fabrique du dioxygène »** : prévue, très crédible. Cause juste (« vient de la photosynthèse, vue juste avant »).
  Mais **l'image est fausse** : souffler dans un ballon n'illustre pas une consommation d'O₂.
  - « on le vide en respirant dedans »
- **Conservé** : oui pour l'adaptation. Mais la leçon a des trous dus au code :
  - **l'équation bilan n'est jamais écrite** (`lbl_bilan` left out), alors que la question demande « Quelle molécule manque à droite de la flèche ? » ;
  - la solution de s3 n'a plus rien au tableau ;
  - la chlorophylle (un objectif) n'est jamais nommée, le chloroplaste non plus ;
  - le niveau trouvé est « lycée », et le comptage d'atomes dépasse le collège.
- **1er coup** : sans objet (erreurs en s3 et s5, s4 juste mais suivie d'une étape d'explication).
- **Comparaison** : Haiku-Q4 3,5 / 3. Sonnet-Q4 3. Q5 ne gagne rien ici : les défauts viennent du code, qui retire des éléments.

## info-lycee : maximum(liste) — adaptation 3 / leçon 3

- **E1 « Trier, lire le dernier »** : prévue, crédible. La reprise **redit la solution** pour la cause, puis donne un mini-exemple honnête (9, 4, 7).
  - « trier demande déjà beaucoup de comparaisons » (déjà dans l'indice et la solution)
- **E2 « 12 »** (le premier élément est gardé) : prévue, crédible. Le mini-exemple **se contredit** : le maximum change une fois, pas deux.
  - « Le maximum change deux fois : 3 devient 8, puis 8 reste »
- **Conservé** : oui, et c'est un progrès : l'élève complète le `if x … m` (Haiku-Q4 donnait tout le code). Le piège personnalisé revient dans « À retenir » : très bien.
  - « l'erreur à éviter est celle de tout à l'heure »
- **Erreur de fond inchangée** : avec `for x in liste`, le 1er élément **est** comparé à lui-même (n comparaisons). Pourtant, la leçon dit « elle n'est comparée à rien » et conclut n − 1. Sonnet-Q4 l'avait repéré.
- **1er coup** : s6 (n − 1) reprend s5 (5 − 1) presque mot pour mot. Rien n'est allégé, la question est redondante.
- **Comparaison** : Haiku-Q4 3 / 3. Sonnet-Q4 4.

## info-sup : tri fusion en n log n — adaptation 4 / leçon 3,5

- **E1 « 8 »** (arrêt aux paires) : prévue, crédible. Reprise **bonne** : autre taille (4 → 2 + 2 → 1 + 1 + 1 + 1), sans recopier la solution.
- **E2 « 8 »** (éléments pris pour des niveaux) : prévue, crédible. Reprise bonne : 4 éléments mais 2 niveaux.
  - « Deux niveaux, et pourtant il y a quatre éléments. »
- **Conservé** : oui, et **n log n est enfin dit** (s6 : « Le coût total est donc n log n »). Haiku-Q4 ne le disait jamais.
- **Défauts de leçon** :
  - la 1re phrase est dite deux fois (`repeated_beat`, signalé mais pas corrigé) ;
  - s4 mélange 16 et 8 nombres, et « listes de deux » avec « listes à un élément » ;
  - en s6, 24 = 3 × 8 est presque donné par la formule écrite juste avant.
- **1er coup** : correct en s5 et s7. Rien n'est allégé.
- **Comparaison** : Haiku-Q4 2 (adaptation, pas de note de leçon). Pas de Sonnet. C'est le plus gros progrès du lot.

## inge-sup-proba : binomiale puis Poisson — adaptation 3,5 / leçon 3

- **E1 « Additionner 200 et 0,03 »** : prévue, mais **pas crédible** en école d'ingé (distracteur de paille). La reprise **recopie l'indice** pour la cause, puis propose un mini-exemple correct (3 pièces, deux issues).
- **E2 « 0,03 »** pour E(X) : prévue, crédible. Reprise bonne.
  - « on attend cinq défectueuses, et non zéro virgule cinq »
- **Conservé** : oui pour l'adaptation. Mais le plan est incomplet :
  - **V(X) n'est jamais calculée** (np(1 − p) apparaît seulement dans « À retenir », sans la valeur 5,82) ;
  - « pourquoi Poisson » se réduit à « n grand et p petit », sans les seuils ;
  - **une fausse 4e sous-question** est inventée, et le modèle l'avoue lui-même : « L'énoncé ne pose pas de quatrième question ». Haiku-Q4 avait le même défaut.
- **Exactitude** : P(X ≤ 4) = 115 e⁻⁶ ≈ 0,285. Juste.
- **1er coup** : correct en s6, s7 et s8, mais s7 **ajoute** une question au lieu d'alléger.
- **Comparaison** : Haiku-Q4 3 / 3. Pas de Sonnet.

---

## Synthèse

### Notes

| Leçon | Haiku-Q4 adapt. | Haiku-Q4 leçon | Haiku-Q5 adapt. | Haiku-Q5 leçon | Sonnet-Q4 leçon |
|---|---|---|---|---|---|
| maths-college | 2,5 | 2,5 | 3 | 3,5 | 4 |
| maths-lycee | 2,5 | 2,5 | 3,5 | 3 | 4 |
| physique-lycee-exo | échec | échec | 3 | 3,5 | 4 |
| chimie-lycee | 4,5 | 4 | 4,5 | 4 | 3 |
| svt-college | 3,5 | 3 | 3 | 2,5 | 3 |
| info-lycee | 3 | 3 | 3 | 3 | 4 |
| info-sup | 2 | – | 4 | 3,5 | – |
| inge-sup-proba | 3 | (3) | 3,5 | 3 | – |

Moyennes :
- **5 leçons communes** (mc, ml, chimie, svt, info-lycee), note de leçon : Haiku-Q4 **3,0** / Haiku-Q5 **3,2** / Sonnet-Q4 **3,6**.
- **6 leçons** (avec physique, échec compté 0) : Haiku-Q4 2,5 / Haiku-Q5 **3,25** / Sonnet-Q4 3,67.
- **Adaptation**, 7 leçons notées en Q4 : Haiku-Q4 **3,0** → Haiku-Q5 **3,5**. Sur les 8 leçons de Q5 : 3,44.
- **Leçon**, 8 leçons de Q5 : **3,25**. Coût moyen 0,021 $ par leçon (0,017 à 0,030 $), 0 échec, 0 escalade.

### L'écart avec Sonnet est-il comblé ?

**À moitié.** Sur les 5 leçons communes, l'écart passe de 0,6 à 0,4 point. Avec physique, il passe de 1,2 à 0,4.
- Le **mécanisme** d'adaptation est maintenant au niveau de Sonnet : erreur reconnue, citée, contenu préparé conservé, résultat final atteint. C'est ce qui manquait le plus à Haiku-Q4.
- Ce qui reste vient de deux sources :
  - la **qualité de l'autre angle** : mini-exemples faux ou confus (maths-college, maths-lycee E1, svt E2, info-lycee E2) ;
  - le **plan et le contenu préparé** : V(X) absente, fausse sous-question, n − 1 faux, données de D absentes, limite non conclue. La reprise n'y est pour rien.

### Ce qui marche
- Les erreurs prévues sont reconnues (15 sur 16), et l'erreur simulée vient de la liste, plus du texte barré (le bogue de Q4 a disparu).
- Toutes les reprises citent la réponse et donnent une cause en une phrase. Le validateur `reprise_cite` fait son travail (4 refus réparés).
- La remédiation est additive : 0 perte de contenu (Haiku-Q4 en avait 5).
- La validation est différenciée et toujours cohérente : plus de « C'est bien ça » suivi d'un « ce n'est pas… ».
- Le piège de l'élève est réutilisé dans « À retenir » (info-lycee) : c'est à généraliser.
- Robustesse : physique passe sans escalade, pour 0,018 $ (au lieu de 0,19 $ et d'un échec).

### Ce qui manque
1. L'**autre angle n'est pas vérifié** : chiffres hors de la courbe, « change deux fois », ballon, « un tiers de ce côté ».
2. **Cause = recopie** du texte de l'indice ou de la solution : l'élève entend 2 ou 3 fois la même phrase.
3. **Aucun allègement** après une réussite du 1er coup : questions redondantes, leçons 1 à 2 min trop longues.
4. **Le code retire des éléments sans lesquels la question ne se pose plus** : équation bilan absente en svt, tangente absente en maths-lycee.
5. **Couverture de l'énoncé** non contrôlée : V(X), sous-question inventée.
6. Petits bogues : citation en double (physique), LaTeX perdu dans le texte de l'erreur (chimie), physique E1 classée « non prévue ».

### Règles concrètes

1. **Mini-exemple calculé par le code** (code + validateur). Chaque mini-exemple de reprise porte un champ `calc` évalué par le parseur restreint, comme une question.
   - Si la leçon a une courbe ou une fonction, les points doivent la vérifier (h(4) = 16).
   - Le résultat doit différer de la réponse fausse de l'élève.
   - Refus sinon.
2. **Cause ≠ indice** (validateur). La 1re phrase de la reprise ne doit pas reprendre plus de 50 % des mots de l'indice ou de la solution.
   - Gabarit imposé : « tu as pris A au lieu de B ».
   - L'indice 1 devient une question d'orientation (« Que reste-t-il aux bornes de R ? »), et le diagnostic est réservé à la reprise.
3. **Allègement réel après le 1er coup** (code). Si les deux dernières questions sont justes du 1er coup, l'étape suivante perd son temps de rappel.
   - Une question jugée redondante (même relation, autres nombres) est remplacée par une question de transfert, ou sautée.
   - La durée à la voix est plafonnée à la cible + 20 %.
4. **Ne jamais retirer ce dont la question a besoin** (code). Si un élément cité par la question ou sa solution est retiré (`left out`), c'est un refus à réparer, pas une coupe silencieuse. De même, une donnée nécessaire au calcul doit être écrite (coordonnées de D).
5. **Couverture de l'énoncé dans le plan** (code + validateur d'en-tête).
   - Chaque sous-question de l'énoncé (« Donner E(X) et V(X) ») est associée à une étape, et sa valeur doit apparaître.
   - Interdit : un titre « N) » sans sous-question N dans l'énoncé.
   - Plus deux corrections de code : dédoublonner la phrase de citation, et garder le LaTeX (ou le texte) dans `misconceptions`.

### Recommandation : rester Haiku

- Q5 a fait passer Haiku de 3,0 à 3,25 (leçon) et de 3,0 à 3,5 (adaptation), pour **≈ 0,02 $ par leçon**, sans échec.
- **Les reprises ne justifient plus Sonnet.** Le mécanisme est au niveau, et les défauts restants de l'angle relèvent de règles vérifiables par le code (règles 1 et 2). Payer Sonnet pour les reprises (b′, ≈ 0,08 à 0,10 $) n'achèterait que des mini-exemples plus propres.
- **Le reste de l'écart vient du plan** : couverture, sous-questions, exactitude du contenu préparé (n − 1). Si l'on paie un jour, c'est pour **Sonnet sur l'en-tête seulement** (b, ≈ 0,03 à 0,05 $ par leçon), pas pour les reprises.
- **Ordre proposé** :
  1. appliquer les règles 1 à 5 ;
  2. relancer les 8 leçons avec erreurs en Haiku ;
  3. si la moyenne de leçon reste < 3,4, tester (b) sur info-lycee, maths-lycee et inge-sup-proba.

  Sonnet partout (≈ 0,27 $) reste exclu.
