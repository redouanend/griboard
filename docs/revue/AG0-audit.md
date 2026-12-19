# AG0 — Audit : pourquoi le tuteur n'exécute pas ce que l'élève demande

_19/12/2026, session AG0 (audit et conception, aucun code de production). Lu dans le code de `main` (`6b745ec4`), pas dans les docs. Décision de départ : `docs/DECISIONS.md`, « 19/12 21 h 10 — Le tuteur devient un agent »._

## 0. En bref

Aujourd'hui, **le programme commande et l'élève intervient**. La leçon est un script : un plan écrit au départ, puis des étapes (`Step` : des temps `beats`, chacun une phrase `say` et des actes `do`) écrites à l'avance par Haiku et jouées par le navigateur. Ce que dit l'élève est une **intervention** : elle passe par **cinq aiguillages** avant d'atteindre un modèle, et le modèle qui l'atteint ne peut agir que dans une liste fermée. Ensuite, le résultat est rejoué **par-dessus le script**, qui reprend la main dès que possible.

Le cas « passe à la division » → « je dois finir quelque chose » a **trois chemins possibles** selon le moment où l'élève parle (§ 2). Tous viennent de la même cause : chaque couche tient au programme. Le plus probable : une question « À toi » était en attente, la phrase a été **jugée comme une réponse** (`/reponse`, verdict `hors_sujet`) et le tuteur a dit de revenir à la question.

## 1. Le chemin d'un message de l'élève aujourd'hui

### 1.1 Navigateur : capter la phrase
| Couche | Fichier, fonction | Ce qu'elle fait |
|---|---|---|
| Micro | `web/src/lib/lesson/interrupt.ts` (`VoiceDetector`, `startVoiceWatch`), `speech.ts`, `micro/*` (MIC1) | Écoute continue. Une voix entendue lance la reconnaissance (navigateur, ou enregistrement envoyé à `/transcrire` sur iPhone et Firefox, ou flux Soniox / Voxtral). Fin de parole : `SPEECH_END_MS` 1,3 s (2 s si la phrase « continue »). |
| Coupure du tuteur | `interrupt.ts` `stopPoint` | **Le tuteur finit sa phrase** si elle se termine en moins de `FINISH_MAX_S` = 2 s, sinon il va à la prochaine virgule, sinon fondu de 150 ms. La leçon reprend ensuite au début de la phrase coupée. |
| Écho | `LessonScreen.send` / `sendHand` (`isEcho`, `spokenLog`) | Une phrase qui répète le tuteur est jetée. |
| Réponse provisoire | `LiveLoader.heard` → `EarlyAnswer` (`early.ts`, S13y) | Dès que les mots provisoires sont stables, l'intervention est déjà demandée à l'API (jetée si la phrase change). |

### 1.2 Navigateur : aiguiller (dans `LessonScreen.send`, puis `sendHand`)
Dans cet ordre (`web/src/lib/lesson/LessonScreen.tsx`, `send` l. 3119, `sendHand` l. 2277) :
1. **Une question « À toi » est en attente** (`question && live.onJudge`) et la barre de réponse n'est pas ouverte comme « main levée » : le texte part à **`POST /fil/{id}/reponse`** (`judgeAnswer`). C'est une **réponse**, sauf si `judge.typed_question` y voit une question (« ? » ou mot interrogatif, et pas de réponse attendue dedans).
2. **Ordre incomplet** (`orders.orderOpen`, R33) : « retourne à », « passe à » suivis de petits mots seulement → le tuteur demande « Quelle étape ? ».
3. **Ordre direct** (`orders.matchOrder`, R19) : la phrase **entière**, nettoyée, en 6 mots au plus, doit être l'un de 14 ordres écrits en expressions régulières (`effacer_tableau`, `suivante`, `etape`, `pause`…). Exécuté par le code (`runOrder`, et `POST /fil/{id}/ordre` pour `etape`, `precedente`, `suivante`). **Pas d'ordre** pendant une question « À toi » ou une vérification, sauf revenir à une étape.
4. Sinon : **intervention** (`hooks.onHand` = `LiveLoader.handUp`) : `POST /fil/{id}/intervention/flux` (chemin « décision ») ou `…/intervention/parole` (chemin « parole »), selon `INTERVENTION_MODE` dit par l'API au départ (`LiveLoader` l. 402). En attendant : accusé de réception en cache après `ackDelay` (F1), puis « Je prépare la réponse… » (Q7).

### 1.3 API : décider (deux chemins, choisis par `INTERVENTION_MODE`, défaut `decision`)
Garde commune (`routes/generation.py` `_intervention_gate`) : **`ECHANGES_MAX` = 30 échanges par leçon**, au-delà : « On a beaucoup échangé : je continue la leçon. » (`PLAFOND_TEXT`) ; 60 appels par leçon ; 3 réponses préparées jetées de suite.

**Chemin « décision »** (`fil_intervene_stream` → `judge.decide_stream`) : un appel Haiku (`ROLE_ECHANGES`) qui rend **un JSON de 29 champs** (`judge._Decided` : `forme`, `reponse`, `reprise`, `pedagogie`, `intentions`, `actions`, `tableau`, `inutile`, `plan`, `geste`, `effacer`…), guidé par `INTERVENE_SYSTEM` (≈ 250 lignes de règles). Puis le code : `settle` (étape lue dans les mots, effacer tout, autre notion), `voice_speed`, `mended` (réparations), `contradiction` (≈ 45 causes de refus) → **refusé : redemandé une fois** (`_again`), refusé encore : « Je n'ai pas pu te répondre, un souci technique » (`HAND_FAILED`).

**Chemin « parole »** (V2, `fil_intervene_speech` → `tour_parole.run`) : deux appels Haiku **en parallèle** qui ne se voient pas :
- (a) `parole.speak` : 1 à 3 phrases, **interdit d'annoncer une action, un retour, un changement de programme ou un numéro d'étape** (`PAROLE_SYSTEM`) ; chaque phrase filtrée par le code (`parole.filtered` : 8 motifs de retrait).
- (b) `actes.decide_actes` : petit JSON (`tableau`, `naviguer`, `replanifier`, `attendre_reponse`, `refus`), aidé par des **indices du code** (`actes.hints_of` : étape lue, autre notion par mots-clés, exemple, effacer tout…), réparé (`actes.repair`, 8 règles), mis d'accord avec la parole (`actes.agree`). **Sonnet** (`ROLE_ACTIONS_ESCALADE`) refait (b) seulement si `replanifier` (ou si le code lit une autre notion).
- `tour_parole.to_decision` traduit le tout en `Decision` de l'ancien contrat.

### 1.4 API : exécuter (`routes/generation.py` `_answered`, commun aux deux chemins)
Dans cet ordre : examen blanc (autre notion de la page → autre tableau) ; « je connais déjà » (`without_known`) ; aller **en avant** à une étape (`_step_ahead` → `generator.replan(skip=True)`) ; **nouveau programme** (`generator.replan(cut=beat, skip=…)`) ; « passe » (`skip_rest`) ; puis la forme : `autrement` (mini-étape), `tableau` (**mini-étape** `generator.ask`, écrite par Haiku en tâche de fond), sinon oral (voix). Rend au navigateur : `dit`, `voice`, `plan`, `revenir`, `actions_tableau`, `effacer`, `reprise`…

### 1.5 Navigateur : appliquer (`LessonScreen.sendHand`, suite)
Dit la réponse, puis `doActs` (actions du tableau à la fin de la phrase), puis selon `afterHand` : attendre une réponse, rester en pause, **ou reprendre la leçon là où elle était** (`closeHand(true)`, avec la phrase de transition `reprise`). Un nouveau programme (`LiveLoader.applyReplan`) : l'étape jouée est coupée **seulement si l'API a renvoyé `coupe`**, puis l'étape suivante du nouveau plan est demandée (`call(at, true)`) et écrite par Haiku (plusieurs secondes : « Je prépare la suite… »).

### 1.6 Modèles et coûts sur ce chemin
Une intervention coûte 1 appel Haiku (décision) ou 2 (parole + actions), + 1 Sonnet si nouveau programme, + 1 Haiku pour la mini-étape si « au tableau », + la voix. Le jugement d'une réponse : code d'abord (`judge.by_code` : choix, nombre, expression), sinon 1 Haiku.

## 2. Le cas « passe à la division » → « je dois finir quelque chose »

Aucune trace de cet essai n'est dans le dépôt : il faut la lire dans l'export de la leçon (`cli exporter --lecon <id>` : la ligne du journal est `jugement` ou `intervention`, et `/cout` → `chemin`). Le code donne trois chemins, du plus probable au moins probable.

**Chemin A — une question « À toi » était en attente (le plus probable).**
`LessonScreen.send` envoie tout texte à `/reponse` quand une question attend (étape 1 du § 1.2). « passe à la division » n'a ni « ? » ni mot interrogatif : `judge.typed_question` rend faux → **jugé comme une réponse** par Haiku (`JUDGE_SYSTEM`) → verdict **`hors_sujet`** (« autre sujet, consigne ») avec une **relance** qui ramène à la question → navigateur : `answer-flow.ts` `hors_sujet` → `next: "retry"`, phrase « Revenons à la question ! » ou la relance du modèle (« Il faut d'abord finir ce calcul… »). La leçon reste sur la question. L'ordre « passe à la suite » est lui aussi refusé ici (`sendHand` : pas d'ordre pendant « À toi », sauf revenir en arrière).

**Chemin B — pas de question en attente, chemin « parole ».**
`matchOrder` ne reconnaît pas la phrase (« division » n'est pas un ordre) et `orderOpen` non plus (« division » n'est pas un petit mot) : intervention. (a) reçoit le plan, « Étape commencée : 2 sur 5 », « Étapes restantes : 3 », et **n'a pas le droit d'annoncer un changement de programme** : la seule réponse honnête qu'il peut écrire est du type « On termine d'abord cette étape, ensuite on verra la division ». (b) ne voit pas d'« autre notion » dans les indices (`settle.other_notion_asked` exige « plutôt », « à la place », « laisse tomber »…), donc soit rien, soit `naviguer: suivante` (l'étape **suivante du vieux plan**, pas la division), soit `replanifier` (→ Sonnet). Et même avec `replanifier` :

**Chemin C — nouveau programme sans coupure.**
`FilGenerator.replan` (`fil.py` l. 3018) ne coupe l'étape jouée **que si** c'est une autre notion (`titre` changé) **ou** `skip`. Un nouveau programme « dans la même leçon » (la division après l'addition, même tableau) **laisse l'étape en cours jouer jusqu'à sa fin**, puis seulement le nouveau plan. Côté navigateur, la mini-étape d'un `ask` hors étape « explain » est jouée **après l'étape** (`ask`, docstring : « else the mini-step comes after the step »).

Dans les trois cas, le tuteur « finit quelque chose » parce que **la structure le lui impose**, pas parce que le modèle l'a jugé utile.

## 3. Pourquoi ça résiste : où le programme ou une règle passe avant l'élève

| # | Où (fichier, fonction) | Ce qui se passe | Effet pour l'élève |
|---|---|---|---|
| 1 | `web/.../LessonScreen.tsx` `send` (question en attente → `judgeAnswer`) | Tout ce qui est dit pendant « À toi » est d'abord une réponse | « passe à la division », « efface tout », « explique-moi X » jugés `hors_sujet` |
| 2 | `api/app/generation/judge.py` `typed_question` | Seuls « ? » et les mots interrogatifs font d'un texte une question | Les ordres et demandes à l'impératif ne sont jamais vus comme tels |
| 3 | `web/.../answer-flow.ts` (`hors_sujet` → `retry`), `reaction.ts` « Revenons à la question ! » | Le hors sujet ramène à la question | Le tuteur refuse de suivre |
| 4 | `web/.../LessonScreen.tsx` `sendHand` (`order` seulement si `!(p.waiting && question)`) | Pas d'ordre direct pendant une question, sauf revenir en arrière | « passe à la suite », « efface tout » ignorés pendant « À toi » |
| 5 | `web/.../orders.ts` `matchOrder` (6 mots, phrase entière), `orderOpen` | Liste fermée de 14 ordres en regex ; « passe à … » non fini → « Quelle étape ? » | Une phrase un peu longue ou nouvelle n'est pas un ordre ; une demande nommée par son contenu non plus |
| 6 | `web/.../interrupt.ts` `stopPoint` (`FINISH_MAX_S` 2 s) | Le tuteur finit sa phrase avant de se taire | Pas d'arrêt immédiat |
| 7 | `api/.../parole.py` `PAROLE_SYSTEM` (« N'annonce jamais … un changement de programme ») + `filtered` (`ANNOUNCED`, `STEP_NUMBER`) | La parole ignore ce que les actions font | Il ne peut pas dire « d'accord, on passe à la division » ; il parle du programme en cours |
| 8 | `api/.../actes.py` (`MOVES` fermé, `replanifier` « seulement si autre notion »), `settle.other_notion_asked` (mots-clés « plutôt »…) | Changer de cap demande un mot-clé ou un jugement de (b) sans voir la parole | « passe à X » sans « plutôt » ne change rien |
| 9 | `api/.../actions.py` `Spec("suivante", "finir l'étape en cours à la fin de ta phrase…")`, `available` | Les seuls déplacements sont dans le plan | Aller vers une notion hors plan est impossible sans `replanifier` |
| 10 | `api/.../fil.py` `replan` (coupure seulement si autre notion ou `skip`) | Le nouveau programme attend la fin de l'étape | « Je dois finir » |
| 11 | `api/.../fil.py` `ask` (mini-étape après l'étape si elle n'est pas `explain` ; `keep` : l'étape préparée jouée ensuite) | La réponse au tableau passe après le script, et le script reprend | Le programme revient toujours |
| 12 | `web/.../LessonScreen.tsx` `closeHand(true)`, `afterHand`, `reprise` (`judge`: `reprise` « auto » par défaut) | Après chaque réponse, la leçon reprend où elle était | Une parenthèse et un changement de cap sont traités pareil |
| 13 | `api/.../judge.py` `contradiction` (≈ 45 causes), `_again`, `HAND_FAILED` | Une décision « incohérente » est refusée, redemandée, puis abandonnée | Coût et latence doublés ; « un souci technique » |
| 14 | `api/.../routes/generation.py` `_intervention_gate` (`ECHANGES_MAX` 30) | Au-delà de 30 échanges : « je continue la leçon » | Le programme gagne par plafond |
| 15 | `web/.../LessonScreen.tsx` `holdOnlyAsked` (R33), `afterHand` | Jamais de pause non demandée | Le tuteur relance la leçon dès qu'il peut |
| 16 | `api/.../actes.py` `repair` (règles 2, 4, 4a : exemple, schéma ajoutés, retours retirés) et `agree` | Le code réécrit la demande | L'élève obtient parfois autre chose que ce qu'il a demandé |
| 17 | `api/.../routes/generation.py` `_answered` (14 branches en cascade) | L'ordre des branches fixe le résultat, pas la demande | Comportements difficiles à prévoir |

**Racine commune** : il n'y a pas d'« acteur » unique qui voit toute la demande et choisit quoi faire. Il y a un script, et des couches qui décident chacune un morceau (regex, juge, parole, actions, réparations, exécuteur), chacune avec ses règles pour protéger le script.

## 4. Ce qu'on garde, ce qu'on remplace, ce qu'on retire

### 4.1 On garde (l'agent s'en sert comme d'outils ou de socle)
| Élément | Où | Pourquoi |
|---|---|---|
| Moteur du tableau, rendu SVG, MathJax, caméra, cadrage, zones | `web/src/lib/board/*`, `cadrage`, `api/app/scenario/*` (`layout.py`, `validate`) | Il marche et il est testé ; l'agent produit des `Step` comme aujourd'hui |
| Rédacteur d'étapes (Haiku) et ses contrôles de **contenu** | `fil.py` `_write_step`, `next_step`, `_controls`, `propres.py`, `ecrit_oral.py`, `calculs.py`, `questions.py` | Qualité du tableau (figures propres, écrit = dit, calculs vérifiés) : c'est l'outil « écrire une étape » |
| Mini-étape | `fil.py` `ask` (sans la règle « après l'étape », § 3 ligne 11) | C'est l'outil « écrire au tableau maintenant » |
| Nouveau programme | `fil.py` `replan` (avec coupure **toujours** immédiate) | Barre les lignes, écrit le nouveau « Au programme », numérotation |
| Actions du tableau et historique annuler / rétablir | `api/.../actions.py` (registre), `web/.../actions.ts` | Outils « effacer », « surligner », « couleur », « annuler » |
| Plan de notion (Sonnet) | `fil.py` `_notion_plan` | Outil « refaire le programme » pour une autre notion |
| Jugement par le code | `judge.by_code`, `answers.py`, `number_words.py` | Outil « corriger » : sûr, gratuit, sans `eval` |
| Entraînement, correction | `fil.py` `practice`, `correction` | Outils d'exercice |
| Voix, voix en flux, cache, voix de secours | `app/voice/*`, `routes/generation.py` `_spoken` | Inchangé |
| Micro, reconnaissance, MIC1 / MIC2 | `web/src/lib/micro/*`, `speech.ts` | Inchangé (sauf l'arrêt immédiat) |
| Tours (C3), état présenté (I1) | `turnEpoch`, `presented.py` `PresentationState` | Base de l'état envoyé à l'agent ; une réponse à un tour dépassé ne change rien |
| Minutes, plafonds, garde de coût | `accounts/temps.py`, `garde.py`, `budget.py`, journal `llm_calls`, `/cout` | Inchangé ; on ajoute un budget par leçon pour l'agent |
| Sécurité | `safety/content.py` (`FORBIDDEN`, catégories), balises de données, pas d'`eval` | Reprise telle quelle dans le prompt de l'agent et ses outils |
| Module d'adaptation | `app/providers/llm.py`, `limits.py`, `anthropic_llm.py` | Seule porte vers les modèles ; on y ajoute les outils (`tools`) |
| Export O1, traces Q1 | `scenario/cli exporter`, `traces.py` | Pour juger les essais |

### 4.2 On remplace (derrière l'interrupteur, l'ancien reste pour les autres comptes)
| Ancien | Nouveau | Pourquoi |
|---|---|---|
| `judge.decide` / `decide_stream` + `INTERVENE_SYSTEM` (chemin décision) | Un tour d'agent (`app/agent/`) | Une seule décision, qui agit |
| `parole.speak` + `actes.decide_actes` + `tour_parole` (chemin parole) | Le même tour d'agent : texte dit en flux **et** appels d'outils dans la même réponse | La parole sait ce qui est fait ; elle peut l'annoncer |
| `_answered` (cascade de 14 branches) | Un exécuteur d'outils, dans l'ordre (`app/agent/execute.py`) | Le résultat suit la demande |
| Aiguillage « question en attente → `/reponse` » (§ 3 lignes 1 à 4) | Tout message va à l'agent ; s'il y a une question en attente, l'agent appelle l'outil `corriger` (qui juge par le code d'abord) | Une demande n'est plus prise pour une réponse |
| Coupure « fin de phrase » (`stopPoint`) | Arrêt immédiat (fondu court) | Décision « Arrêt immédiat » |
| `ECHANGES_MAX` (30 échanges) | Budget en dollars par leçon (§ AG0-agent) | Le plafond protège le coût, pas le programme |

### 4.3 On retire (en mode agent ; supprimé du code à la bascule pour tous)
| Élément | Pourquoi |
|---|---|
| Les règles « protéger le script » : `settle.settle_resume`, `back_decision`, `other_notion_asked` (comme décideur), `demandes.silence_error`, `asks_back`, `quick_ask_error`, `judge.contradiction`, `_again`, `mended`, `skips`, `voice_speed`, `actes.repair` / `agree`, `parole.filtered` (motifs `ANNOUNCED`, `STEP_NUMBER`, `WAIT`), `aparte.said_without_question` | L'agent décide ; le code ne vérifie que ce qui est dangereux (§ sécurité de AG0-agent) |
| Ordres regex R19 / R33 (`orders.ts`, `orders.py`, `/ordre`, « Quelle étape ? ») sauf quelques **raccourcis du lecteur** (pause, reprendre, vitesse, plein écran, sous-titres : question 2 pour Redouane) | Le modèle comprend mieux qu'une liste de 14 phrases |
| `typed_question`, `holds_answer` (aiguillage) | Remplacés par l'outil `corriger` choisi par l'agent |
| `holdOnlyAsked`, `afterHand` (règles de reprise du navigateur) | L'agent dit s'il attend, s'il reprend, ou s'il change de cap |
| Réponse préparée sur les mots provisoires (`EarlyAnswer`, `…/intervention/jetee`) | D'abord sans ; à remettre seulement si la mesure le demande (coût : appels jetés) |
| Accusé de réception et « Je prépare la réponse… » en cache (F1, Q7) | Gardés au début (l'agent est plus lent qu'un regex) ; à revoir après mesure |

## 5. Tests et bancs qui dépendent de ce qu'on retire

Comptés par import (`grep`) le 19/12 :
- **pytest** (234 fichiers) : `judge` 48 fichiers, `presented` 16, `banc_interventions` 8, `parole` 7, `demandes` 5, `actes` 4, `orders` 4, `settle` 4, `traces` 4, `referent` 3, `tour_parole` 2, `sais_pas` 2, `forced` 2, `aparte` 1, `actions` 1 ; 56 fichiers parlent d'« intervention ».
- **Vitest** (106 fichiers dans `lib/lesson`) : 19 touchent `matchOrder`, `sendHand`, `handUp` ou une route d'intervention.
- **e2e** (112 fichiers) : 30 touchent `/intervention`, `/ordre` ou `onHand`.
- **Bancs** : `banc_interventions.py` (cas `r2`, `--mode parole|decision`), `banc_fluidite.py`, recette simulée T1 (`api/tests/recette/`).

**Pendant la construction rien n'est supprimé** : l'ancien chemin reste pour les comptes hors interrupteur, avec tous ses tests. Les tests de l'agent sont nouveaux (`api/tests/agent/`, `web/src/lib/agent/*.test.ts`, e2e `agent-*.spec.ts`). À la bascule pour tous (dernière session), on supprime l'ancien chemin et ses tests en une fois, liste ci-dessus, et `banc_interventions` est remplacé par le banc de l'agent.

## 6. Autres constats en passant
- L'adaptateur de modèles (`providers/llm.py`, `anthropic_llm.py`) **ne gère pas les outils** (`tools`, blocs `tool_use`) : seulement du texte en flux. C'est le premier travail (AG1).
- Le mode en production (`INTERVENTION_MODE`) n'est pas visible dans le dépôt (`.env` non lu) : `ACTIONS_REDOUANE.md` l. 320 (« `INTERVENTION_MODE=parole` ») n'est pas cochée, donc probablement `decision`. À confirmer, sans importance pour l'agent (il remplace les deux).
- `routes/generation.py` fait 3 670 lignes et `fil.py` 3 601 : l'agent vit dans un module à part (`app/agent/`), avec une route à part, pour ne pas les grossir.
