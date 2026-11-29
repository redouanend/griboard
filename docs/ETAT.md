# État du dépôt

_Dernière mise à jour : 29/11/2026, fin de S01 (branche `s01-fondations` vérifiée et fusionnée dans `main`)._

## Fait
- Docs de départ (S00) : `CLAUDE.md`, `docs/*`, réglages du dépôt.
- **S01 — Fondations** :
  - `api/` : FastAPI (Python 3.12, `uv`), `GET /health`, config `pydantic-settings` (`app/config.py`), SQLAlchemy 2 asynchrone + psycopg 3 (`app/db.py`), Alembic initialisé (`api/migrations/`, aucune table), dossier `app/scenario/` vide.
  - `api/app/providers/` : seul point d'accès aux fournisseurs. Interfaces `llm.py` (réponse complète + streaming), `tts.py` (audio + horodatage des mots), `stt.py` ; implémentation `fake` pour chacune ; `get_llm()` / `get_tts()` / `get_stt()` choisis par `LLM_PROVIDER` / `TTS_PROVIDER` / `STT_PROVIDER` (instance partagée par processus). Chaque appel passe par `limits.CallLimiter` : appels simultanés plafonnés, délai maximal par essai (par morceau en streaming), nouvelles tentatives sur 429/5xx avec attente exponentielle et aléa, `retry-after` respecté ; erreurs dans `errors.py` (les vrais adaptateurs y traduiront les erreurs de leur SDK).
  - `web/` : Next.js 16 (App Router, TypeScript), page `/` avec Gribou, « Griboard » et la ligne « API : ok » (appel à `/api/health`, redirigé vers FastAPI par les rewrites de `next.config.ts`, variable `API_INTERNAL_URL`), favicon provisoire `src/app/icon.svg`, `src/lib/scenario/` réservé aux types générés, ESLint, Vitest.
  - `docker-compose.yml` (postgres 16, api, web, code monté), `.env.example`, README avec lancement avec et sans Docker.
  - CI `.github/workflows/ci.yml` : jobs `api` (ruff check + format, pytest) et `web` (lint, test, build), ignorée si seuls `docs/**` ou `*.md` changent.

## Reste de S01
- **`docker compose up` pas vérifié** : Docker Desktop répondait « 500 Internal Server Error » à toute requête sur la machine de dev pendant la session. À vérifier par Redouane après redémarrage de Docker Desktop (http://localhost:3000 doit afficher « API : ok »). Le lancement sans Docker, lui, a été vérifié (page rendue dans Edge : « API : ok », titre « Griboard », favicon).

## Prochaine session
- **S02 — Schéma du scénario** (prompt `docs/sessions/S02.md` à écrire dans le chat). Le schéma Pydantic va dans `api/app/scenario/`, les types TypeScript générés dans `web/src/lib/scenario/`.

## Reste (voir `docs/PLAN.md`)
- Blocs B à L (S02 à S31), tous dans le premier prototype.
- Prévu dans le module fournisseurs, pas encore fait : limiteur par jetons par minute (S08), file à priorités et limiteur partagé Redis (bloc L) ; point d'accroche : `CallLimiter._slot()`.

## À décider
- Nom de domaine (le nom est choisi : Griboard).
- Faut-il retenter aussi les dépassements de délai (*timeouts*) ? Pour l'instant seuls 429 et 5xx sont retentés, comme demandé.

## Maquettes
- Interface : canevas « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8), parcours retenu en 2e rangée.
