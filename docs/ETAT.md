# État du dépôt

_Dernière mise à jour : 29/11/2026, fin de S02 (branche `s02-schema-scenario` poussée, à vérifier et fusionner)._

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

## Reste de S01
- **`docker compose up` pas vérifié** : Docker Desktop répondait « 500 Internal Server Error » à toute requête sur la machine de dev pendant la session. À vérifier par Redouane après redémarrage de Docker Desktop (http://localhost:3000 doit afficher « API : ok »). Le lancement sans Docker, lui, a été vérifié (page rendue dans Edge : « API : ok », titre « Griboard », favicon).

## Prochaine session
- **S03 — Validateur, partie 1 (géométrie)** : `docs/sessions/S03.md`. Puis **S03b** (contraste, LaTeX, SymPy, réponses, endpoint). Points d'accroche laissés par S02 : `check.py` (`_Ctx`, `_plain_points`, `_reserved`) pour la géométrie, `expr.py` pour le parseur sûr (grammaire dans `docs/SCENARIO.md`), `layout.py` pour les rectangles réservés et les zones.
- Tranché : fiche collée repliable dans un coin réservé en haut à droite (voir `docs/DECISIONS.md`, Bloc B).

## Reste (voir `docs/PLAN.md`)
- Sessions S03, S03b puis S04 à S31 (blocs B à L), tous dans le premier prototype.
- Prévu dans le module fournisseurs, pas encore fait : limiteur par jetons par minute (S08), file à priorités et limiteur partagé Redis (bloc L) ; point d'accroche : `CallLimiter._slot()`.

## À décider
- Valeurs `kind` en anglais (`explain` / `question`) et `mode` (`exercise`, `notion`, `exam`) au lieu de `explique` : à confirmer.
- Éléments dessinés dans la solution d'une question : ils restent au tableau si la solution est montrée ; faut-il les effacer à la fin de la solution ?
- Nom de domaine (le nom est choisi : Griboard).

## Maquettes
- Interface : canevas « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8), parcours retenu en 2e rangée.
