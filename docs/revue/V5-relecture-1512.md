# V5 — Relecture indépendante des fusions des 14 et 15/12

Relecture du code fusionné dans `main` (`978908ac`), sans lire les rapports de session avant le code.
Aucun code modifié, aucun appel payant, aucun `.env` lu.

## Périmètre réellement relu

- **Lu en entier (diff de fusion, hors tests)** : R38, R39, R40, R41, R42, R43, M4, M5 (branchements, contrôles et réparations de `propres.py` ; la géométrie `_Scene` survolée), Q11, Q12, SV3, SV5.
- **Lu en partie** : SV4 (seulement ce que SV5 reprend : émotions, empreinte du cache).
- **Non relu** : R37 (seule la borne « une relance par étape » a été vérifiée : `fil.py:700-740`), M2, M3, Q8, Q9, Q10, SV2. Ces fusions datent du 14/12 avant 5 h ; le temps a été mis sur les interactions demandées (R41/R42/R43, Q11/Q12/R43, M5/R42).
- **Règles de `CLAUDE.md`** : pas d'`eval` / `exec` / `new Function` dans le code relu (parseurs restreints partout) ; les nouveaux appels de voix en flux passent par `LimitedTTS.stream` (limiteur, délai, relances avant le 1er morceau) ; aucun secret vu.

## Tests de preuve (dans `/tmp/v5`, non committés)

| Fichier | Ce qu'il prouve | Résultat |
|---|---|---|
| `test_v5_race.py` | point 1 : l'étape écrite d'avance est validée contre un tableau coupé | **échoue vraiment** (`s2` validée 4 fois contre `s1` à 1 temps sur 3) |
| `test_v5_plan_notion.py` | point 2 : un refus doux de l'en-tête jette le plan de la notion | **échoue vraiment** (`utilise: False`, raison « pas d'en-tête du départ ») |
| `test_v5_flux.py` (2 tests) | points 3 et 7 : phrase payée deux fois, URL morte après une coupure | **échouent vraiment** (2 flux pour une phrase ; ni tampon ni cache) |
| `t_titres.py` | point 4 : titres mutilés | **confirmé** (sorties ci-dessous) |
| `t_ordre.py` | point 10 : faux refus de l'ordre du plan | **confirmé** sur 1 plan sur 5 |
| `t_propres.py` | M5 ne bloque pas la boucle d'événements | **pas de problème** : ≤ 15 ms par étape ; `validate_step` jusqu'à 2,9 s (déjà dans un fil depuis R42) |

Pour les rejouer : copier le fichier dans `api/tests/`, puis `.venv/bin/python -m pytest -q --tb=short tests/<fichier>`.

## Les points, du plus grave au moins grave

### 1. Important — R42 × S13 : l'étape écrite d'avance est validée contre un tableau coupé
- **Où** : `api/app/generation/fil.py:2596` (`session.steps[-1] = split[0]`) et `fil.py:817`, `1151`, `2344` (`asyncio.to_thread(validate_step, raw, header, session.steps)` : la liste vivante est passée au fil), aussi `fil.py:908` (`propres.error(header, session.steps, …)`).
- **Scénario** : l'étape N joue, N+1 s'écrit depuis le début de N (R42). L'élève dit « je comprends pas » au temps 1 de N : `ask(keep=True, cut=…)` met la tête de N à la place de N pendant toute l'écriture de la mini-étape (plusieurs secondes), puis `[tête, mini, reste]`. La tâche de N+1, gardée, se valide pendant ce temps contre N sans ses derniers temps : tout ce que N+1 reprend de la fin de N est « inconnu » → gestes retirés (`without_ghosts`) ou reprise payée avec un message faux, et le modèle redessine ce qui est déjà au tableau.
- **Preuve** : `test_v5_race.py` échoue : `s2 validated against a cut s1: [[('s1', 1)], [('s1', 1)], [('s1', 1)], [('s1', 1)], [('s1', 3)], [('s1', 1), ('q1', 1), ('q1t', 2)]] (s1 has 3 beats)`.
- **Avant R42** la fenêtre était les 15 dernières secondes de l'étape ; elle couvre maintenant toute l'étape.
- **Piste** : donner à `_write_step` une copie figée de `session.steps` prise à la création de la tâche (`tuple(session.steps)`) et s'en servir pour toutes ses validations ; ou, dans `ask`, ne pas écrire la tête dans `session.steps` mais la passer en argument à la validation de la mini-étape.

### 2. Important — Q11/Q12/R43 × Q7 : un refus doux de l'en-tête jette le plan de la notion (appel payé)
- **Où** : `fil.py:1568-1583` (en-tête refusé → `continue` avant `_with_notion_plan`), `fil.py:1617-1620` (la tâche du plan annulée), `fil.py:1935-1980` (`_fix_header` pose `session.header` sans fusion).
- **Scénario** : une notion en « Je participe ». Le modèle du départ oublie `niveau`, ou son plan n'a pas de question à l'étape 2 (Q12). L'en-tête est refusé une fois : l'appel `plan_notion` (Sonnet), déjà parti, est annulé ou ignoré, et la leçon garde le plan du modèle du départ. De plus Q12 juge ce plan-là, alors qu'il allait être remplacé à partir de l'étape 2.
- **Preuve** : `test_v5_plan_notion.py` échoue : `{'modele': 'sonnet-bas', 'utilise': False, 'raison': "pas d'en-tête du départ"}` alors que l'en-tête est bien arrivé.
- **Piste** : fusionner le plan de la notion aussi après `_fix_header` (garder `plan_task` jusqu'à l'en-tête corrigé) ; faire le contrôle des arrêts Q12 sur le plan fusionné, pas sur celui du départ.

### 3. Important (bloquant pour la bascule `VOIX_FLUX`, éteinte par défaut) — SV5 : une phrase en flux est payée deux fois
- **Où** : `api/app/voice/lesson.py:560` (`inflight` retiré dès le 1er morceau), `lesson.py:638` (`open_flux` remplace le tampon), `lesson.py:691`.
- **Scénario** : `VOIX_FLUX=gemini` et étapes en flux (F1, défaut). À chaque `temps`, le site redemande `/voix/<étape>` ; `prepare` relance `_step`, qui redit tous les temps reçus. Le temps précédent, rendu à son 1er morceau, n'est ni dans le cache ni dans `inflight` tant que son flux n'est pas fini : un 2e flux payant part pour la même phrase. Presque chaque temps d'une leçon est concerné.
- **Preuve** : `test_v5_flux.py::test_same_sentence_asked_again…` échoue (2 flux).
- **Piste** : garder dans `cache.inflight` (ou un dictionnaire `streaming[digest]`) le `Said` estimé tant que la tâche du flux tourne, et le rendre tel quel à tout `say` de la même empreinte.

### 4. Important — R43 : `unprefixed` mange le début de vrais titres
- **Où** : `api/app/scenario/titres.py:19-25` et son jumeau `web/src/lib/lesson/titres.ts:5-13` (motifs « lettre ou nombre + tiret » et « nombre + ° »).
- **Scénario** : un titre de plan ou de section qui commence par une lettre ou un nombre suivi d'un tiret ou de « ° ». Sorties réelles de `t_titres.py` :
  - « 30° et 60° : valeurs remarquables » → « et 60° : valeurs remarquables »
  - « x - 3 = 0 : on résout » → « 3 = 0 : on résout » (écrit « 4. 3 = 0 : on résout » au tableau par `numbered`)
  - « 10 - 3x = 1 » → « 3x = 1 » ; « a - b au carré » → « b au carré » ; « (a) + (b) : somme » → « + (b) : somme »
- Touché : le programme, les titres de section écrits, « Étape suivante : … » dit à voix haute.
- **Piste** : n'accepter le tiret et « ° » que si la suite commence par une majuscule ou un mot (jamais un chiffre, un signe ou « = » plus loin dans les 12 caractères) ; ne rien retirer si le titre contient « = » ; retirer « ° » du motif (un « 1° » d'énoncé est rare, un angle ne l'est pas).

### 5. Important — Q11/Q12/R43 : le refus doux retarde le départ et peut relancer tout le départ
- **Où** : `fil.py:1575` (`bad_header = problems`), `fil.py:1594-1600` (aucun `temps` publié tant que `bad_header`), `fil.py:1658-1662` (en-tête toujours absent → tout le départ redemandé).
- **Scénario A (à chaque refus doux)** : niveau absent, arrêts absents ou plan en désordre : le 1er temps de l'étape 1 n'est plus publié en flux (C4) et l'étape 1 n'est plus prise tôt (`_early`) ; le départ attend l'appel de correction.
- **Scénario B** : l'appel de correction échoue (erreur du fournisseur, JSON illisible). L'en-tête d'origine, **valide**, est perdu : `_start_again` refait le départ entier (l'appel le plus cher, avec la réflexion). Or le code a déjà un dernier recours sans appel pour les trois cas (`rappels.leveled`, `with_stops`, ordre seulement signalé).
- **Piste** : garder l'en-tête valide de côté ; si la correction échoue, l'utiliser avec les derniers recours. Mieux : accepter tout de suite l'en-tête (départ non retardé) et n'appliquer la correction que si elle arrive avant la fin de l'étape 1.
- Le cumul des trois refus dans un seul appel (`fil.py:1909`) est correct ; mais le message dit « même plan, rien d'autre de changé » alors que Q12 demande de changer des `kind` : `prompts.py:1328-1336`.

### 6. Important (coût) — R42 : chaque étape jetée est maintenant une étape entière, voix comprise
- **Où** : `web/src/app/lecon/nouvelle/LiveLoader.tsx:683-691` (`askAhead` au début de l'étape), `LiveLoader.tsx:645` (voix demandée à chaque `temps` de N+1), `fil.py:2415-2421` (signature changée → étape jetée), `fil.py:183-194` (`matters`).
- **Scénario** : l'élève répond « je ne sais pas » à la question de N, ou pose une question qui réécrit la suite (`suite` ≠ `garder`), ou change le plan, ou quitte la leçon. Avant R42, N+1 n'était en cours que dans les 15 dernières secondes ; maintenant elle est presque toujours écrite en entier **et dite** (TTS payé temps par temps) avant d'être jetée et réécrite. Pour « je ne sais pas », l'attente « Je prépare la suite » revient en plus (une étape entière à réécrire).
- **Piste** : pour `ne_sais_pas`, faire comme Q5 pour une réponse fausse (garder l'étape, ajouter une reprise) ; ne demander la voix de N+1 qu'à l'étape entière ou quand N est à moins de 15 s de sa fin ; compter `discarded` par cause dans `/cout` pour mesurer.

### 7. Important (avec `VOIX_FLUX`) — SV5 : un flux coupé après le 1er morceau laisse une URL morte ; `switch` ne remet pas `flux` à jour
- **Où** : `lesson.py:660-669` et `691` ; `api/app/voice/flux.py:92-96` ; `api/app/routes/generation.py:706` et `1973`.
- **Scénario A** : le flux casse après le 1er morceau. Le site a déjà reçu `url` + durée estimée ; rien n'est mis en cache et le tampon est retiré : l'URL répond 404 (rejouer l'étape, « Revoir le tableau » : temps muet avec sa durée). Aucune voix de secours n'est tentée. Preuve : `test_v5_flux.py::test_a_stream_cut…` échoue.
- **Scénario B** : leçon commencée avec un tuteur Gemini (`flux = True`), puis changement pour un tuteur Inworld : `voice.flux` reste vrai et l'adaptateur Inworld sait streamer → ses phrases passent en flux **sans minutage des mots**, alors que `VOIX_FLUX` ne nomme que `gemini`. Sens inverse : Gemini sans flux.
- **Piste** : A : à la coupure, relancer la phrase entière (voix de secours comprise) et la mettre en cache sous la même empreinte. B : recalculer `voice.flux` dans `fil_tutor` après `switch`.

### 8. Mineur à important — R41 : une horloge lente fige la leçon 15,6 s en silence
- **Où** : `web/src/lib/board/vars.ts:179` (`Math.min(end, ANIM_WAIT_MAX)`).
- **Scénario** : un temps lance `clock` sur `t` de 0 à 20 à 0,5/s (40 s). Le commentaire dit qu'une animation plus lente que 15 s « continue sous les temps suivants, comme avant » ; le code, lui, attend quand même 15 s + 0,6 s, puis l'horloge continue : le silence **et** l'animation non vue en entier. Le test `r41-animation.test.ts:141` fige ce comportement.
- Vérifié sans problème : R41 × R42 (la durée allongée ne change que le moment de fin, N+1 est déjà demandée au début) et R41 × R43 (pas d'interaction).
- **Piste** : si la fin dépasse `ANIM_WAIT_MAX`, ne rien retenir (`hold = 0`) ; à décider avec Redouane, puis corriger le test.

### 9. Mineur — R43 × R42 : la reprise d'une réponse fausse n'est demandée qu'après le verdict
- **Où** : `web/src/lib/lesson/answer-flow.ts:179`, puis `LiveLoader.tsx:1834-1839` (`onDecide` → `call`).
- **Scénario** : réponse fausse à la question de N. Relance dite, puis au moins 2,5 s de verdict, puis seulement `call(stepId, true)` qui déclenche l'appel de reprise Q5 (3 à 5 s) et sa voix. Les 2,5 s (et la relance) ne servent pas à préparer la reprise : « Je prépare la suite » réapparaît après une réponse fausse.
- **Piste** : envoyer les événements dès le verdict final (un appel `suite` « sans affichage ») pour que la reprise s'écrive pendant la relance et le verdict.

### 10. Mineur — R43 : faux refus de l'ordre du plan (un appel d'en-tête en plus)
- **Où** : `api/app/generation/ordre.py:148` (toute question sans genre est un « résultat ») et `ordre.py:165-169`.
- **Scénario** : plan « Le triangle », « Aire du triangle : la formule » (question de méthode, sans `genre`), « Calcul de l'aire ». Refusé : « asks or announces its result before « Calcul de l'aire » », alors que l'ordre est bon. Coût : un appel d'en-tête, plus les effets des points 2 et 5.
- **Piste** : ajouter « la formule », « la loi », « l'équation » à `_METHOD` ; ne classer « résultat » une question sans genre que si son titre nomme une grandeur seule.

## Autres points (mineurs, non classés dans les 10)

- **M5, `fil.py:908`** : `propres.error` n'est pas protégé (seul `held` l'est, `propres.py:571-580`). Une exception dans la géométrie ferait échouer l'étape (500, relance payée). Aucune exception sur les 8 exemples faits main. Piste : même `try` que `held`, avec un log.
- **M5, `propres.py:757-798`** : `_hide_doubles` efface un dessin immobile dès qu'un dessin mobile de même famille a le même `role`. Une figure « position de départ + objet qui bouge » perd son repère. À vérifier sur le banc.
- **M5, `web/src/lib/board/cadrage.ts:79`** : `uncut` compte tous les blocs de texte du cahier, y compris ceux d'étapes pas encore jouées (N+1 arrive pendant N avec R42) : la vue zoomée d'un temps en cours peut se décaler à l'arrivée de N+1. Douteux, non prouvé.
- **R42, `LiveLoader.tsx:683-691`** : si l'appel d'avance échoue au début de N, rien ne le retente avant la carte « Réessayer la suite » à la fin de N, alors qu'il reste toute l'étape pour réessayer.
- **R42, `HomeForm.tsx:238`** : le « Bonjour {prénom}, » est synthétisé au premier focus du formulaire, même si aucune leçon n'est lancée (route limitée, une fois par prénom et voix : coût très faible).
- **SV5** : `flux.py` garde un tampon par processus (un seul worker aujourd'hui, `api/Dockerfile:43`) ; le son en flux n'est pas ramené à `VOIX_SONIE_LUFS`, le fichier mis en cache oui (volume différent entre la 1re écoute et une réécoute).
- **R40, `api/app/scenario/number_words.py`** : « 5 cents » (monnaie) se lit « 5 100 ». Rare.
- **M4 / R42** : `validate_step` prend jusqu'à 2,9 s de calcul (exemple `cone-cahier`). Le fil libère la boucle mais pas le GIL : à surveiller avec plusieurs leçons en même temps.

## Ce qui a été vérifié et qui tient

- **Q12 + R43 + Q11 ensemble** : un seul appel de correction pour les trois refus ; les trois drapeaux (`level_asked`, `stops_asked`, `order_asked`) ne servent qu'une fois par leçon, pas de boucle de refus.
- **`with_stops`** : termine toujours (chaque tour change une étape en question).
- **R42 × R43** : une bonne réponse garde l'étape préparée ; une fausse n'ajoute que la reprise (Q5).
- **R42 × R41** : pas de conflit.
- **M5 pendant le flux** : `held` ne retient qu'un temps, l'étape entière suit ; coût de calcul négligeable.
- **R37** : une seule relance par étape, seulement si rien n'a été montré.
- **Contextes de mise en page** (`on_pages`) : des `ContextVar`, donc corrects dans `asyncio.to_thread`.
