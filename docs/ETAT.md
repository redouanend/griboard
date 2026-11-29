# État du dépôt

_Dernière mise à jour : 29/11/2026, fin de S03 (branche `s03-validateur-geometrie` poussée, à vérifier et fusionner)._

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

## Reste de S01
- **`docker compose up` pas vérifié** : Docker Desktop répondait « 500 Internal Server Error » à toute requête sur la machine de dev pendant la session. À vérifier par Redouane après redémarrage de Docker Desktop (http://localhost:3000 doit afficher « API : ok »). Le lancement sans Docker, lui, a été vérifié (page rendue dans Edge : « API : ok », titre « Griboard », favicon).

## Prochaine session
- **S03b — Validateur, partie 2** : contraste clair et sombre, LaTeX valide et mesuré exactement (remplacer `metrics.tex_box`), recalcul des valeurs affichées par SymPy, réponses attendues vérifiées, endpoint `POST /scenario/valider` (qui renverra `Report.to_dict()`). **Le prompt `docs/sessions/S03b.md` reste à écrire** (Claude, dans le chat).
- Points d'accroche : `validate.py` (`_Pass`, `Problem`, `Report`, types d'erreur `TYPES`), `metrics.tex_box`, `expr.evaluate` pour les valeurs affichées.

## Reste (voir `docs/PLAN.md`)
- Sessions S03b puis S04 à S31 (blocs B à L), tous dans le premier prototype.
- Prévu dans le module fournisseurs, pas encore fait : limiteur par jetons par minute (S08), file à priorités et limiteur partagé Redis (bloc L) ; point d'accroche : `CallLimiter._slot()`.
- Le lecteur (S04) doit reproduire exactement les règles de rangement de `layout.py` et le dessin des repères de `shapes.axes_ink` (graduations, étiquettes), puis revérifier les boîtes réelles.

## À décider
- Fiche collée : champ `open` (booléen, vrai par défaut) au lieu d'un temps `open_at` ; elle s'ouvre pendant le temps où elle est dessinée. À confirmer.
- Conventions du rejeu, choisies en S03 (documentées dans `docs/SCENARIO.md`) : l'encadré « À toi » disparaît à la fin de l'étape ; la place des éléments d'une solution est gardée même si elle n'est pas montrée ; après une horloge (`clock`), une variable peut valoir toute valeur de sa plage jusqu'au prochain `set` / `animate` ; une zone se remplit sous son élément visible le plus bas (pas de remontée après un effacement au milieu). À confirmer.
- Nom de domaine (le nom est choisi : Griboard).

## Maquettes
- Interface : canevas « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8), parcours retenu en 2e rangée.
