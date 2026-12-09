# Inventaire des règles qui décident du sens d'une parole sans le modèle (I1, 09/12/2026)

But (décision « Compréhension du tuteur : un seul chemin », 09/12) : tout ce que dit l'élève doit passer par le modèle, avec l'état réellement présenté. Ce fichier liste **toutes** les règles du code qui, aujourd'hui, décident du sens d'une parole par mots-clés, expressions régulières ou phrases toutes faites, et dit pour chacune : **sémantique** (à retirer en I2) ou **technique** (à garder : coupure de la voix, écho, fin de parole, annulation).

Numéros de ligne relevés sur la branche `i1-banc`. I1 ne retire **aucune** règle.

**Bilan** : 14 règles sémantiques (9 dans le navigateur, 5 côté API dont 4 dans le prompt), 2 à décider, 12 règles techniques à garder.

## 1. Règles sémantiques (à retirer en I2)

### Dans le navigateur

| N° | Règle | Où | Ce qu'elle décide sans le modèle | Risque |
|---|---|---|---|---|
| S1 | `smallTalk` + table `TALK` (5 motifs : `entendu`, `repete`, `lentement`, `attends`, `merci`) | `web/src/lib/lesson/chat.ts:20-34` ; utilisée `web/src/app/lecon/nouvelle/LiveLoader.tsx:719-722` (réponse en cache, aucun appel) et `:708` (pas de préparation anticipée) | La phrase entière vaut « tu m'entends ? », « répète », « plus lentement », « attends » ou « merci » : une phrase en cache du tuteur est dite (`api/config/tuteurs.toml`, relances `entendu`, `repete`, `lentement`, `attends`, `merci`) ; `lentement` baisse la vitesse (`LessonScreen.tsx:1561`, `slower` de `chat.ts:107`) ; `attends` suspend la reprise (`hold`). | **Élevé.** « quoi ? », « comment ? », « hein ? » seuls valent « répète » ; « c'est trop vite » vaut « ralentis » quel que soit le contexte ; « attends » répond une phrase alors que l'élève veut du silence ; aucune intention double possible (« attends, pourquoi… » y échappe seulement par la longueur). |
| S2 | `reactionTo` avec `QUESTION`, `LOST`, `DISAGREE`, `NOISE`, `UNFINISHED`, `ACK`, `ASKS`, `onlyLost` | `chat.ts:36-83` ; utilisée `LiveLoader.tsx:730` (ouverture) et `:737` (toute intervention) | Choisit la réaction en cache dite tout de suite : « Bonne question… » (question de 3 mots ou plus), « D'accord… » (remarque de 4 mots ou plus), « je te l'explique autrement » (la phrase dit seulement ne pas comprendre), « Voyons… » (désaccord), ou rien (acquiescement, bruit, phrase coupée). | **Élevé.** La réaction engage le tuteur avant que le modèle ait compris : « non » en tête de phrase vaut désaccord (`DISAGREE`), « je vois pas » vaut perdu (`LOST`), « D'accord, je te l'explique autrement » est dit avant que le modèle ait choisi sa forme. C'est le signe d'écoute verbal que la décision du 09/12 remplace par un signe non verbal. |
| S3 | `reactsAtOnce` (champ `reagi`) | `chat.ts:86` ; envoyé `LiveLoader.tsx:702` | Dit à l'API qu'une réaction a déjà été dite : l'accueil du modèle est supprimé (S12). | Moyen (dépend de S2). |
| S4 | `otherWayReaction` | `chat.ts:95` ; `LiveLoader.tsx:790` | Quand le modèle choisit `autrement` : « D'accord… » neutre ou rien, selon ce que S2 a déjà dit. | Faible (dépend de S2). |
| S5 | `repeatsReaction` | `chat.ts:101` ; `LiveLoader.tsx:756` | La reformulation du modèle n'est pas dite si elle commence comme la réaction en cache (« Bonne question » deux fois). | Faible (dépend de S2) : peut taire une reformulation utile. |
| S6 | `isNothing` | `web/src/lib/lesson/intervene.ts:25` ; `web/src/lib/lesson/LessonScreen.tsx:1529` | Après « Tu as une question ? » (main levée) : « non », « c'est bon », « ok », « ça va », « rien »… ferment la main sans appel. | Moyen : « ok » ou « ça va » suivis d'une vraie question dans une seconde phrase passent, mais « non rien » dit par gêne ferme tout. |
| S7 | `wantsMore` | `intervene.ts:31` ; `LessonScreen.tsx:1576` | Réponse à « C'est plus clair ? » : « non », « pas trop », « bof », « euh », ou un « ? » → une seconde explication ; « oui », « ok », « merci »… → la leçon reprend, sans modèle. | **Élevé.** « oui mais pourquoi le moins » (sans « ? ») reprend la leçon ; « ok… enfin pas trop » aussi ; une réponse de l'élève sur le fond est jetée. |
| S8 | `confidenceAnswer` | `web/src/lib/lesson/confidence.ts:59` ; `LessonScreen.tsx:2021` | À l'échelle « Où en es-tu ? » (SN4), la parole est rangée par mots-clés : perdu / je crois avoir compris / je saurais le refaire. | Moyen : « pas sûr de savoir le refaire » tient à l'ordre des motifs. |
| S9 | Réponse fixe pendant l'ouverture | `LiveLoader.tsx:724-733` | Toute parole avant l'étape 1 reçoit « J'y réponds dès qu'on commence. » (une seule fois), la question est gardée pour le début. | Moyen : « tu m'entends ? » mis à part, rien n'est compris avant l'étape 1. |

### Côté API

| N° | Règle | Où | Ce qu'elle décide | Risque |
|---|---|---|---|---|
| S10 | Prompt : « je comprends pas », « j'ai pas compris », « je suis perdu », « c'est flou » → **toujours** `autrement` | `api/app/generation/judge.py:146-151` (`INTERVENE_SYSTEM`) | Une liste de phrases impose la forme, « même sans dire quoi ». | **Élevé.** « J'ai pas compris, l'exercice porte sur quoi ? » ou « je comprends pas d'où vient la formule » contiennent ces mots mais posent une question précise (essai du 08/12, S13zd) ; « on est à quelle étape ? » a reçu « tu veux qu'on reprenne… » (essai du 09/12). |
| S11 | Prompt : phrases-déclencheurs de `tableau` (« montre-moi », « écris-le », « fais-le au tableau ») et des autres formes | `judge.py:131-145` | Exemples de mots qui valent une forme. | Moyen : ce sont des exemples, mais lus comme des règles par mots-clés. |
| S12 | Prompt : la réponse ne commence **jamais** par « Bonne question », « D'accord », « OK », « Je vois »… + `_welcome` qui supprime l'accueil quand `reagi` | `judge.py:174-178` et `judge.py:609` | Anti-répétition bâtie autour de la réaction en cache (S2, S3). | Moyen : devient inutile quand S2 disparaît ; le rapport externe (partie 1, point 5) y voit « une nouvelle règle rigide ». |
| S13 | Prompt : échelle de confiance, sur les phrases exactes « Je saurais le refaire » et « En réponse à ta question » | `judge.py:182-187` | Deux phrases fabriquées par le navigateur déclenchent un comportement précis. | Moyen : remplacé en I2 par la « question en attente » de l'état présenté. |
| S14 | Sorties de secours toutes faites : « Je n'ai pas bien saisi, on continue… » | `api/app/routes/generation.py:107` (`HAND_FAILED`), `LiveLoader.tsx:795`, `LessonScreen.tsx:1546` | Quand la décision échoue ou se perd, une phrase fixe est dite et la leçon reprend. | Moyen : dit à l'élève qu'il a été mal compris alors que c'est une panne (essai du 08/12, Pythagore). À garder comme secours technique, mais la **phrase** est à revoir en I2. |

## 2. À décider en I2

| N° | Règle | Où | Pourquoi ce n'est pas tranché |
|---|---|---|---|
| D1 | `by_code` : verdict par le code d'une réponse à « À toi » (nombre, unité, choix) | `judge.py:253` | Décide du sens d'une réponse sans le modèle, mais par calcul exact (pas par mots-clés) et gratuitement. Proposition : garder, le modèle ne jugeant que ce que le code ne sait pas lire (déjà le cas). |
| D2 | `_REACTION` / `without_reaction` : retire « Bravo ! », « Presque… » en tête de la relance quand Gribou a déjà réagi | `judge.py:91-110` | Porte sur le texte du tuteur, pas sur la parole de l'élève ; même famille que S12 (anti-répétition par liste de mots). |

## 3. Règles techniques (à garder)

| N° | Règle | Où | Rôle |
|---|---|---|---|
| T1 | `isEcho`, `studentWords`, `tutorWord` | `web/src/lib/lesson/interrupt.ts:297`, `:338`, `:370` ; `LessonScreen.tsx:1527` | Écho : la voix du tuteur ou de Gribou reprise par le micro n'est pas une parole d'élève. |
| T2 | `SpokenLog.isEcho`, `studentFilter`, `shortAnswer` | `web/src/lib/lesson/spoken.ts:18-74`, `:106`, `:132` ; `LessonScreen.tsx:1112`, `:1236-1240`, `:2051` | Écho sur ce qui a été dit dans les 4 dernières secondes ; réponse d'un ou deux mots acceptée pendant « À toi ». |
| T3 | `cutsTutor` | `interrupt.ts:388` ; `LessonScreen.tsx:1270` | Coupure de la voix : seulement sur 2 mots reconnus ou un mot tenu, jamais sur « euh ». |
| T4 | `speechEndMs` avec `DANGLING`, `OPENERS` | `interrupt.ts:25-37` ; `LessonScreen.tsx:1063` | Fin de parole : attendre plus longtemps après un mot qui appelle une suite (« j'ai pas compris… »). Ne choisit aucune réponse. |
| T5 | `speechEnd` avec `HESITATION`, `OPEN_QUESTION`, `CLOSED`, `NUMBER`, `CHOICE`, `QUESTION_START` | `web/src/lib/lesson/endpoint.ts:54-86` ; `LessonScreen.tsx:1345` | Fin de parole : délai court après une réponse fermée, long après une hésitation. Listes de mots, mais seulement pour un délai. |
| T6 | `stopPoint` avec `SENTENCE_END`, `PAUSE` | `interrupt.ts:50-66` | Où la voix du tuteur s'arrête (fin de phrase, virgule, fondu). |
| T7 | `EarlyAnswer`, `sameQuestion`, `NEGATIONS`, `lostAnswer` | `web/src/lib/lesson/early.ts:9-24`, `:128` | Annulation : la réponse préparée sur des mots provisoires est gardée seulement si la phrase finale est la même ; réponse perdue redemandée une fois. |
| T8 | `cutflow.ts` (une génération par coupure) | `web/src/lib/lesson/cutflow.ts` | Annulation par génération : la réponse d'un tour dépassé n'est jamais dite. |
| T9 | `_intervention_gate`, `_log_cancelled` | `api/app/routes/generation.py:1069`, `:1086` | Plafond d'échanges et d'appels, appels annulés journalisés. |
| T10 | `unsaid` | `judge.py:526` ; `generation.py:1373` | Chaque phrase d'une réponse n'est dite qu'une fois (première phrase déjà dite en flux). |
| T11 | `tutorAsked` | `web/src/lib/lesson/gribou.ts:261` ; `LiveLoader.tsx:907` | Gribou ne repose pas la question que le tuteur vient de poser (texte du tuteur, pas de l'élève). |
| T12 | Seuil « moins de 2 mots » pour la préparation anticipée | `LiveLoader.tsx:708` | Pas d'appel anticipé sur un seul mot provisoire. |

Le paragraphe « Mots mal reconnus » du prompt (`judge.py:123-130`) n'est pas une règle par mots-clés : il demande au modèle de lire un mot mal reconnu comme le mot de la leçon qui lui ressemble. À garder ; le banc le mesure (catégorie `transcription`).

## 4. Hors production

`simulated_decision`, `_shown_ids` (`judge.py:827` et suivantes) et `simulated_verdict` (`api/app/safety/content.py:187`) décident par mots-clés, mais seulement pour le modèle **simulé** des tests et des e2e (aucun élève ne les voit). Quand I2 changera le contrat de décision, le simulateur devra suivre, et les e2e qui s'appuient sur ces mots-clés avec lui.

## 5. Ce que le banc mesure et ne mesure pas

Le banc (`api/evaluations/`) passe chaque cas par la décision du modèle (`decide`) avec son état présenté : il mesure le chemin « modèle », celui qui restera seul après I2. Les règles du navigateur (S1 à S9) ne sont pas rejouées par le banc : aujourd'hui « Tu m'entends ? » ou « Plus lentement » n'atteignent jamais le modèle. La mesure de départ dit donc ce que vaut le modèle seul sur ces phrases, avec le contrat actuel (pas d'attente, pas de silence, pas d'action) : les cas qui demandent d'attendre, de se taire ou de ralentir échouent par construction avant I2.

## 6. Après I2 (09/12/2026)

- **Retirées** : S1 (`smallTalk`), S2 (`reactionTo`), S3 (`reactsAtOnce`, champ `reagi`), S4 (`otherWayReaction`), S5 (`repeatsReaction`), S6 (`isNothing`), S7 (`wantsMore`), S8 (`confidenceAnswer`, et `checkReply` : la question en attente passe par `<etat>`), S9 (phrase fixe de l'ouverture : la parole est gardée pour l'étape 1, rien n'est dit), S10 à S13 (listes de mots du prompt, accueil et reformulation).
- **S14** gardée comme secours technique, phrase revue (« Je n'ai pas pu te répondre, un souci technique. Redis-le-moi quand tu veux. »), sans reprise seule.
- **D1 `by_code`** : gardé (calcul exact d'une réponse « À toi », pas des mots-clés).
- **D2 `without_reaction`** : gardé : la réaction de Gribou à un verdict (en cache, choisie par le verdict, pas par les mots de l'élève) existe toujours ; sans lui la relance du juge redirait « Bravo » après Gribou.
- **Techniques T1 à T12** inchangées.
- Trouvée hors inventaire : `resumeAnswer` (`web/src/lib/lesson/resume-ask.ts`, réponse à « On reprend ? » par mots-clés), laissée en place, à décider.
