# État du dépôt

_Dernière mise à jour : 29/11/2026, fin de S04 (branche `s04-lecteur-rendu` vérifiée et fusionnée dans `main`)._

## Fait
- Docs de départ (S00) : `CLAUDE.md`, `docs/*`, réglages du dépôt.
- **S01 — Fondations** :
  - `api/` : FastAPI (Python 3.12, `uv`), `GET /health`, config `pydantic-settings` (`app/config.py`), SQLAlchemy 2 asynchrone + psycopg 3 (`app/db.py`), Alembic initialisé (`api/migrations/`, aucune table), dossier `app/scenario/` vide.
  - `api/app/providers/` : seul point d'accès aux fournisseurs. Interfaces `llm.py` (réponse complète + streaming), `tts.py` (audio + horodatage des mots), `stt.py` ; implémentation `fake` pour chacune ; `get_llm()` / `get_tts()` / `get_stt()` choisis par `LLM_PROVIDER` / `TTS_PROVIDER` / `STT_PROVIDER` (instance partagée par processus). Chaque appel passe par `limits.CallLimiter` : appels simultanés plafonnés, délai maximal par essai (par morceau en streaming), nouvelles tentatives sur 429/5xx avec attente exponentielle et aléa, `retry-after` respecté ; erreurs dans `errors.py` (les vrais adaptateurs y traduiront les erreurs de leur SDK).
  - `web/` : Next.js 16 (App Router, TypeScript), page `/` avec Gribou, « Griboard » et la ligne « API : ok » (appel à `/api/health`, redirigé vers FastAPI par les rewrites de `next.config.ts`, variable `API_INTERNAL_URL`), favicon provisoire `src/app/icon.svg`, `src/lib/scenario/` réservé aux types générés, ESLint, Vitest.
  - `docker-compose.yml` (postgres 16, api, web, code monté), `.env.example`, README avec lancement avec et sans Docker.
  - CI `.github/workflows/ci.yml` : jobs `api` (ruff check + format, pytest) et `web` (lint, test, build), ignorée si seuls `docs/**` ou `*.md` changent.
- **S02 — Schéma du scénario v1** (format expliqué dans `docs/SCENARIO.md`) :
  - `api/app/scenario/` : `layout.py` (tableau 1600 × 900, zones réservées, zones par défaut du 1er tableau et des suivants), `expr.py` (caractères permis, fonctions, contrôle lexical des expressions et des `{{expr}}`), `models.py` (modèles Pydantic v2, unions discriminées par `type` / `do`, `extra="forbid"`), `check.py` (contrôles de contexte et chemins d'erreur lisibles ; `validate_header`, `validate_step`, `validate_scenario`), `export.py` (JSON Schema).
  - Fichiers générés committés : `api/app/scenario/scenario.schema.json` et `web/src/lib/scenario/types.ts` (`npm run gen:types`, script `web/scripts/gen-types.mjs`) ; la CI échoue s'ils ne sont pas à jour.
  - Exemples de référence `api/app/scenario/exemples/` : `cone.json` (7 étapes), `pont.json` (8 étapes, 2 tableaux), `gradient.json` (8 étapes).
  - Tests : 46 nouveaux tests pytest (exemples, étapes une par une, 30 cas cassés avec leur chemin, export stable) ; Vitest vérifie les exemples contre les types générés (compilateur TypeScript en mémoire).
- **S03 — Validateur, partie 1 (géométrie)** (règles dans `docs/SCENARIO.md`, sections « Tailles et placement des textes » et « Contrôle géométrique ») :
  - Fiche collée repliable : `note` sans `side`, avec `open` (vrai par défaut) ; coin réservé `NOTE_CORNER` (1376, 0, 224, 112) sur tous les tableaux ; zone `title` raccourcie (1328 puis 1008 de large).
  - `expr.py` : parseur et évaluateur restreints écrits à la main (jetons → arbre → table fixe de fonctions), caches par expression, erreurs claires (nom, syntaxe, arguments, division par zéro, domaine). Aucun `eval` / `exec` / `compile` dans `api/app` (vérifié par un test).
  - `timeline.py` : rejeu temps par temps (apparitions, effacements, tableaux, `set` / `animate` / `clock`, encadré « À toi », solutions), 13 échantillons par mouvement.
  - `metrics.py` + `api/app/assets/fonts/` : 4 polices OFL avec licences, largeur = la plus large des quatre (`fontTools`), tailles s/m/l/xl = 24/32/44/60 px, retour à la ligne, estimation prudente du LaTeX.
  - `layout.py` (rangement des textes en zone et ancrés, encadré « À toi » avec choix en pastilles), `shapes.py` (encre de chaque dessin : traits, surfaces, repères avec graduations et étiquettes, courbes, chemins SVG avec arcs, groupes transformés ; collisions sur l'encre).
  - `validate.py` : contrôles à chaque instant (hors tableau, zones réservées, chevauchements non déclarés y compris sur trajectoire, zone qui déborde, expression qui échoue), corrections automatiques des petits cas (côté / écart d'un texte ancré, autre zone), rapport compact `ok` / `fixes` / `errors` avec suggestion chiffrée ; `validate_scenario(raw, fix=True)` et `validate_step(raw, header, previous)`.
  - Exemples corrigés pour passer sans erreur ni correction (zones `calc` / `q`, repères remontés, superpositions voulues déclarées, QCM raccourcis).
  - Tests : 70 nouveaux tests pytest (132 au total), Vitest inchangé (8).
- **S03b — Validateur, partie 2 (contenu)** (règles dans `docs/SCENARIO.md`, section « Contrôle du contenu (S03b) ») :
  - `colors.py` : fonds `LIGHT_BOARD` #FAFAF7 et `DARK_BOARD` #1E232A, contraste WCAG (texte et repères 4,5:1, traits 3:1, remplissage mélangé selon `fill_opacity`, exigé seulement pour une forme pleine), assombrissement OKLCH à teinte constante (correction automatique si petit changement, sinon erreur `contrast` avec la couleur suggérée), version sombre calculée (table `dark` du rapport, par `id`).
  - `tex.py` : liste blanche LaTeX (commandes, environnements, accolades, `\left`/`\right`, arguments, `$`), erreurs `tex` ; nouvelle estimation des boîtes (modèle de boîtes de TeX, métriques des polices MathJax) qui remplace l'ancienne de `metrics.py`. Calibrage : `web/scripts/measure-math.mjs` (MathJax 3 en Node, `mathjax-full` en devDependency) → `api/tests/fixtures/math_boxes.json` (48 formules) ; estimation entre 1,00 et 1,17 × la vraie boîte ; CI : `--check`.
  - `checks.py` : SymPy construit depuis l'arbre de `expr.py` (fractions exactes), champ `checks` sur `text` / `math` / `list` / `note`, `header.consts`, variables prises à leur valeur au moment du dessin (`Drawn.values` dans `timeline.py`), erreurs `calc`.
  - `answers.py` : unités connues, `tol` cohérente, `answer.expr` (nouveau champ des réponses `number`) recalculé, réponses `expr` convertibles, choix différents (erreurs `answer`) ; `check_answer` (nombre, expression, choix ; texte → `None`) prêt pour S12.
  - `content.py` (orchestration), `report.py` (`Problem`, `Fix`, `TYPES` sortis de `validate.py`), `Report.full()` (rapport + scénario corrigé + `dark`).
  - Endpoints `POST /scenario/valider` et `POST /scenario/valider-etape` (`app/routes/scenario.py`, 512 Ko max, 413 / 422), CLI `python -m app.scenario.cli valider <fichier>` (code 0 / 1). Vérifié en réel : `Invoke-RestMethod` sur `cone.json` → `ok: True`.
  - Exemples : couleurs assombries (22), `checks` et `answer.expr` ajoutés ; passent sans erreur ni correction.
  - Tests : 50 nouveaux tests pytest (182 au total), Vitest inchangé (8).

- **S04 — Lecteur du tableau : rendu et tracé au feutre** (détails dans `docs/LECTEUR.md`) :
  - API : `app/scenario/resolve.py` (mise en page résolue : boîtes, lignes coupées, puces, encadré « À toi » et pastilles, fiches repliée / dépliée, graduations des repères, calculée avec les règles du validateur, variables à leur valeur de départ + `set`) ; `POST /scenario/preparer` (rapport + scénario corrigé + `dark` + `layout` + `metrics`) et `GET /scenario/exemples/{nom}` ; `app/scenario/fixtures.py` (fixtures croisées des expressions). Bug corrigé : `min(x)` / `max(x)` à un seul argument plantaient.
  - Web : `web/src/lib/scenario/expr.ts` (port TS du parseur, sans `eval`), `web/src/lib/board/` : `timing.ts` (rythme), `state.ts` (état à un instant), `shapes.ts` (géométrie des dessins), `math.ts` (MathJax SVG dans le navigateur), `fonts.ts` / `text.ts`, `Board.tsx` (rendu, révélation, pointe turquoise), `Player.tsx` (lecture, pause, temps ±, recommencer, vitesse, QCM, solution), `check.ts` (boîtes réelles, décalage ≤ 8 px, signalement), `qcm.ts`. Page `/dev/lecteur`. Polices copiées dans `web/public/fonts/`. `mathjax-full` passé en dépendance.
  - Tests : 13 nouveaux pytest (195 au total) ; Vitest 126 (118 nouveaux, dont 100 cas croisés d'expressions) ; Playwright local `npm run e2e` : 25 tests (cône avec capture par étape, 3 exemples × 4 polices × 2 thèmes), aucun écart signalé ; un seul décalage automatique (`f_result` du cône, 1 px vers le haut, toutes polices).

## Reste de S01
- **`docker compose up` pas vérifié** : Docker Desktop répondait « 500 Internal Server Error » à toute requête sur la machine de dev pendant la session. À vérifier par Redouane après redémarrage de Docker Desktop (http://localhost:3000 doit afficher « API : ok »). Le lancement sans Docker, lui, a été vérifié (page rendue dans Edge : « API : ok », titre « Griboard », favicon).

## Prochaine session
- **S05 — Variables animées** (prompt `docs/sessions/S05.md` à écrire par Claude, dans le chat).
- Points d'accroche : `state.ts` ignore `animate` / `clock` (variables à leur valeur de départ + `set`) ; `stateAt` est une fonction pure de la position, à étendre avec les valeurs animées ; textes ancrés : `layout.els[id].near` + `size` à recalculer autour de l'encre de l'ancre quand elle bouge (la boîte donnée est celle des valeurs statiques) ; courbes à domaine lié (`[0, "t"]`) vides tant que `t` vaut 0 ; les valeurs vivantes `{{…}}` sont déjà évaluées à chaque image (`fillLive`).

## Reste (voir `docs/PLAN.md`)
- Sessions S05b, S05c, puis S06 à S35 (blocs C à L), tous dans le premier prototype.
- Prévu dans le module fournisseurs, pas encore fait : limiteur par jetons par minute (S08), file à priorités et limiteur partagé Redis (bloc L) ; point d'accroche : `CallLimiter._slot()`.
- Recalage de la mesure : la formule `f_result` du cône (`\frac{dh}{dt}\Big|_{h=5} = …`) dépasse de 1 px sa boîte prévue dans le navigateur, quelle que soit la police (corrigé par décalage) ; à regarder dans `tex.py` (`\Big|` avec indice) si d'autres formules font pareil.
ight|_{h=5} = …`) dépasse de 1 px sa boîte prévue dans le navigateur (corrigé par décalage) ; à regarder dans `tex.py` si d'autres formules avec `\left. … 
ight|` font pareil.
- Lecteur : pas de contrôle navigateur des dessins (même géométrie des deux côtés) ; Gribou (`point`) ignoré jusqu'en S14.

## À décider
- Rythme sans voix : 15 caractères par seconde, 1,5 s au moins par temps, 85 % du temps pour les actions (poids dans `docs/LECTEUR.md`). À confirmer en regardant les exemples dans `/dev/lecteur`.
- Fiche dépliée : 560 px de large en haut à droite, par-dessus le tableau, légèrement penchée ; titre en `m`, lignes en `s`. À confirmer.
- Contraste : un remplissage n'est exigé à 3:1 que pour une forme pleine (même couleur que son trait) ; les autres sont décoratifs (pas de minimum, version sombre au même contraste). À confirmer.
- Seuil de la correction automatique d'une couleur : luminosité OKLCH −0,25 au plus et moitié de la saturation gardée ; au-delà (jaune pâle en texte, par ex.), erreur renvoyée au modèle. À confirmer.
- Nouveaux champs : `header.consts` (constantes de l'énoncé) et `answer.expr` (calcul d'une réponse numérique). Tolérance par défaut d'un `check` : une demi-unité du dernier chiffre écrit. À confirmer.
- Liste des unités connues (`answers.py`) : une réponse en « pommes » doit omettre `unit`. À confirmer.
- Nom de domaine (le nom est choisi : Griboard).

## Maquettes
- Interface : canevas « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8), parcours retenu en 2e rangée.
