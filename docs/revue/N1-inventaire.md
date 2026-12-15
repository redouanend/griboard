# N1 — Inventaire du code de l'API (15/12/2026)

Fait en N1a, sur `origin/main` du 15/12 (après R43). Mesures par scripts (`ast`, `vulture` 60 %, grep) ; rien n'est exécuté. Le site (`web/`) sera inventorié en N1b.

## 1. Plus gros fichiers (`api/app`, 75 913 lignes en tout)

| Lignes | Fichier | Remarque |
|---:|---|---|
| 4 041 | `generation/fil.py` | découpé en N1a (voir §6) |
| 3 574 | `routes/generation.py` | à découper (N1 suite) : `fil_start` 253 lignes, `_answered` 218 |
| 2 489 | `scenario/validate.py` | |
| 2 401 | `generation/judge.py` | banc : hors chemin de l'élève |
| 1 745 | `scenario/engines.py` | quatre moteurs de 130 à 230 lignes chacun |
| 1 631 | `generation/banc_interventions.py` | banc |
| 1 455 | `generation/prompts.py` | sous le seuil de 1 500 : **pas découpé** |
| 1 355 | `scenario/models.py` | le schéma (source unique) |
| 1 226 | `generation/controls.py` | |
| 951 | `generation/banc_contenu.py` | banc |
| 940 | `entree/reading.py` | |
| 882 | `scenario/check.py` | |
| 866 | `scenario/drop.py` | |
| 850 | `generation/duo.py` | |
| 835 | `generation/propres.py` | |

## 2. Plus grosses fonctions

| Lignes | Fonction | Fichier |
|---:|---|---|
| 398 | `FilGenerator._write_step` | `generation/fil.py` |
| 253 | `fil_start` | `routes/generation.py` |
| 235 | `FilGenerator._start` | `generation/fil.py` (→ `fil_depart.py`) |
| 231 | `play_lesson` | `generation/fil_compare.py` |
| 230 | `build_timeline` | `scenario/engines.py` |
| 218 | `_answered` | `routes/generation.py` |
| 197 | `FilGenerator.ask` | `generation/fil.py` |
| 172 | `simulated_decision` | `generation/judge.py` |
| 161 | `_compare_reading` | `scenario/cli.py` |
| 161 | `events` | `generation/progressive.py` |
| 161 | `_decision` | `generation/judge.py` |
| 160 | `_camera_views` | `scenario/resolve.py` |
| 153 | `write_lesson` | `generation/banc_contenu.py` |
| 147 | `_from_reading` | `routes/generation.py` |
| 138 | `build_tree`, `build_table` | `scenario/engines.py` |
| 132 | `build_flow` | `scenario/engines.py` |
| 130 | `FilGenerator.replan` | `generation/fil.py` |
| 126 | `FilGenerator.next_step` | `generation/fil.py` |

`_write_step` (398 lignes : validation, réparations, modèle de secours) est le premier candidat à une découpe **interne** ; non fait en N1a (R45 y travaille : réparation du JSON).

## 3. Code mort

`vulture app --min-confidence 60` : 245 lignes, dont beaucoup de faux positifs (routes FastAPI, validateurs Pydantic, champs de `dataclass` lus par `asdict`, méthodes de `HTMLParser`).

**Supprimé en N1a** (jamais appelé dans `api/app`, `api/tests`, `api/evaluations`, jamais cité dans `docs/`) :

| Fonction | Fichier |
|---|---|
| `exercise_titles` | `entree/reading.py` |
| `declared_genre` | `generation/structure.py` |
| `duration_of` | `providers/audio.py` |
| `_seconds` | `providers/stt_flux.py` |
| `_match` | `scenario/colors.py` |
| `_signs_err` | `scenario/engines.py` |
| `current_font` | `scenario/metrics.py` |
| `annex_pages` | `scenario/layout.py` |

**Gardé : appelé seulement par des tests** (à décider : supprimer avec leurs tests, ou garder comme outils) : `accounts/garde.reset_spent`, `accounts/temps.counted_ms`, `entree/espace.forget_memory`, `entree/web.read_page`, `banc_interventions.all_cases`, `departs.MemoryStarts`, `fil.result_line`, `forced.schema_cost`, `judge.read_judged`, `judge.read_decided`, `pedagogie.skeleton_problems` / `skeleton_warning`, `plan.split_plan`, `providers/llm.image_tokens`, `providers/tts.reset_credit`, `providers/voices.backup_voice`, `voice/tutors.statement_texts`, `warm.warm_sync`, `durable.forget`, `entree/kept.forget`.

**Gardé : cité dans la doc ou dépendance FastAPI** : `db.get_session`.

**Constantes jamais lues dans `app`** (non supprimées : la plupart sont lues par des tests, ou documentent un seuil) : `entree/office.ZIP_TOTAL_MAX`, `banc_contenu.STUDENTS`, `banc_interventions.BESIDE` / `ANNOUNCE`, `demandes.END_SILENCE_S`, `orders.NAMES`, `pedagogie.ROLES`, `presented.BOARD_MAX`, `prompts.REPAIR_FILE`, `propres.CHECKS`, `questions.GENRE_NAMES`, `reprise.PREFIX`, `traces.PATHS`, `payments.LOOKUP_PREFIX`, `layout.ZONE_NAMES` / `ZONE_COLS`, `safety/content.Category` ; dans `fil.py` : `RESULT_SAY`, `CHOICE_SAY`, `FIRST_SAY`, `HELPED_SAY`, `FIRST_RESULT_SAY`, `FIRST_CHOICE_SAY` (alias de `tournures.*[0]`, lus par les tests seulement). Variable locale jamais lue (100 %) : `before_question` dans `controls.py:722`.

## 4. Doublons

**Corps identiques** (même arbre syntaxique, 6 lignes ou plus) :
- `anime._dump` et `propres._dump` ; `fil._dump` fait presque la même chose (`model_dump(mode="json", exclude_none=True)`) : une seule fonction dans un module commun suffirait.
- `montrer._all_beats` et `propres._beats`.
- `GeminiLLM.__init__` et `GeminiTTS.__init__` (`providers/`) : même lecture de la clé et du client ; une base commune est possible.

**Constantes en double dans Python** (même nom, même valeur, deux modules) :
- `QUICK_LEN = 30` : `actes.py` et `judge.py`.
- `UNDO_WINDOW_MS = 10000` : `orders.py` et `traces.py`.
- `TITLE_MAX = 80` : `plan.py`, `plan_fit.py`, `structure.py`.
- `STREAM_RATE = 24000` : `gemini_tts.py`, `inworld_tts.py`, `speechify_tts.py`.
- `READING_MARK`, `VIDEO_MARK` : `entree/reading.py` / `entree/video.py` et `providers/simulated.py` (le faux fournisseur reconnaît la consigne : jumeau voulu, mais un import suffirait).
- `REPAIR_REPLAN_ASK` : `actes.py` et `judge.py`.

**Même nom, valeurs différentes** (pas des doublons, mais des noms qui prêtent à confusion) : `FIRST_WAIT_S` (`fil.py` 90 s, `tour_parole.py` 4 s), `DUPLICATE_MIN`, `CHARS_PER_TOKEN` (4 et 3,2), `SAMPLES`, `TOUCH`, `MARGIN`, `TEXT_MAX`, `TITLE_CHARS`, `WAIT_MAX_S`, `TIMEOUT_S`, `TOO_MANY`, `UNKNOWN`, `REPAIR_WAITS`, `SAME_HINT`, et les expressions régulières privées `_NUM`, `_NUMBER`, `_ID`, `_NAME`, `_TOKEN`.

## 5. Constantes en double entre Python et TypeScript

Repérées par nom (`NOM = valeur` au niveau du module en Python, `export const NOM` dans `web/src`, hors tests et fichiers générés). Le schéma du scénario, lui, est exporté (JSON Schema → types) : il n'est pas ici.

**Jumeaux voulus** (le moteur du tableau existe des deux côtés ; des fixtures croisées les comparent : `vars.json`, `clock`, `expr`) :

| Constante | Python | TypeScript | Valeur |
|---|---|---|---|
| `ACTIVE`, `ASK_DUR`, `MIN_BEAT`, `READING_CPS`, `WRITE_CPS` | `scenario/clock.py` | `board/timing.ts` | 0,85 ; 0,8 ; 1,5 ; 15 ; 14 |
| `EXPR_MAX_LEN`, `PLACEHOLDER` | `scenario/expr.py` | `scenario/expr.ts` | 200 ; `{{…}}` |
| `ANNEX_Y0` | `scenario/layout.py` | `board/camera.ts` | 100 000 |
| `ANNOTATE_GAP` | `scenario/models.py` | `board/marks.ts` | 44 |
| `LOOP_SIDE_MAX`, `MARK_WIDTH`, `TICK_GAP`, `TICK_MAX` | `scenario/marks.py` | `board/marks.ts` | 24 ; 3,2 ; 6 ; 40 |
| `BOLD_FAKE`, `DEFAULT_FONT` | `scenario/metrics.py` | `board/fonts.ts` | 1,04 ; Caveat |
| `TEXT_PAD` | `scenario/layout.py` | `board/Board.tsx` | 4 |
| `IN_RATE`, `OUT_RATE` | `providers/gemini_live.py` | `lesson/gemini-live.ts` | 16 000 ; 24 000 |
| `RATE` (micro) | `providers/stt_flux.py` | `micro/pcm.ts` | 16 000 |

**Doublons à réduire** (la valeur pourrait venir de l'API, par les réglages ou la réponse) :

| Constante | Python | TypeScript | Valeur |
|---|---|---|---|
| `QUICK_LEN` | `actes.py`, `judge.py` | `lesson/quick.ts` | 30 |
| `MAX_WORDS`, `UNDO_WINDOW_MS` | `orders.py` (+ `traces.py`) | `lesson/orders.ts` | 6 ; 10 000 |
| `SAID_MAX`, `RESUME_QUESTION` | `presented.py` | `lesson/presented.ts`, `resume-ask.ts` | 4 ; « On reprend ? » |
| `END_QUESTION`, `PRACTICE_QUESTION`, `WISH_MAX` | `demandes.py` | `lesson/fin.ts` | textes ; 200 |
| `MAX_BOARDS` | `accounts/service.py` | `tableaux/store.ts` | 60 |
| `NAME_MAX` | `safety/names.py` | `lesson/settings.ts` | 30 |
| `NOTION_CHARS`, `MOCK`, `MOCK_TITLE` | `entree/exam.py`, `entree/espace.py`, `routes/generation.py` | `examen/exam.ts` | 80 ; « blanc » ; « Examen blanc » |
| `LESSON_COST_USD`, `LECON2_SERIES`, `TUTEURS2_SERIES`, `TUTEURS_INWORLD_SERIES` | `providers/voices.py`, `voice/samples.py` | `voix.ts` | 0,06 ; noms de séries |
| `EMPTY`, `RESTING`, `TOO_MANY`, `DATABASE_DOWN` | `accounts/garde.py`, `routes/temps.py` | `temps/temps.ts` | messages à l'élève (le site a une copie de secours quand l'API ne répond pas) |
| `READ_FAILED` | `routes/entree.py` | `lesson/live.ts` | message à l'élève |
| `AHEAD_S` | `fil_compare.py` (banc) | `lesson/ahead.ts` | 15 (le site lit une variable d'environnement) |

**Même nom, sens différents** (aucun lien) : `CURVE_SAMPLES` (64 côté API pour les boîtes, 128 côté site pour le tracé), `MAX_SHIFT`, `RECENT`, `TICK`, `DONT_KNOW`, `OFF_TOPIC`.

Non couvert par cette recherche : les jumeaux qui n'ont pas le même nom des deux côtés (`ANIM_MIN` / `slips._short_animations`, `titres.py` / `titres.ts`, `ponctuation.py` / `ponctuation.ts`), à lister en N1b avec l'inventaire du site.

## 6. Découpe de `generation/fil.py` (N1a)

Avant : 4 041 lignes. Après : 3 276. Le code est déplacé **tel quel** (arbre syntaxique de chaque définition comparé avant et après : identique) ; `fil.py` réimporte tous les noms déplacés (`# moved in N1a`), donc `from app.generation.fil import …` marche comme avant, dans le code et dans les tests. Le journal Python garde le nom `app.generation.fil`.

| Module | Lignes | Contenu |
|---|---:|---|
| `fil_base.py` | 98 | `Event`, `EventKind`, `FilMode`, `FilError`, `StreamCut`, `cut_usage`, `FilRequestError`, `Written`, `_dump` |
| `fil_compte.py` | 165 | ce que dit le journal des appels : `faulty_parts`, `start_refused`, `start_refusals`, `refusals`, `generation_counts`, `sent_kept`, `short_beat` |
| `fil_coupe.py` | 324 | la forme d'une étape : mini-étapes (`_split`, `chained`, `cut_step`), numéros (`board_number`, `renumbered`), `board_error`, `other_error`, `_without_praise`, `json_context` |
| `fil_resultat.py` | 329 | Q10 : nombres en français, arrondi, `result_element`, `correct_answer`, `correction_beat`, `_result_written`, `_boxed_on_board` |
| `fil_entrainement.py` | 57 | X1 : `practice_of`, `practice_finals`, `practice_zone` |

**Resté dans `fil.py`, et pourquoi :**
- `FilSession` et les fonctions `_fits`, `_refused` : elles appellent `with_questions`, `validate_step`, `preparation_problems`, que trois tests remplacent **dans le module `fil`** (`monkeypatch.setattr(fil_module, …)` dans `test_r7_questions`, `test_r42_delais`, `test_s13o`). Déplacées, elles ne verraient plus le remplacement et ces tests passeraient sans rien vérifier.
- `wrong`, `matters`, `wrong_answered`, `_with_result`, `event_of`, `describe` et les méthodes `next_step`, `_take_up`, `ask` : « Je ne sais pas » et les reprises, que R45 modifie.
- `_json_fixes`, `_parse`, `_parse_part`, `_write_step` : réparation du JSON (R45).
- La classe `FilGenerator` entière (2 600 lignes) : voir « Reste de N1a » dans `docs/ETAT.md`.
