# Journal des sessions

Une entrée par session, ajoutée à la fin. Ne pas relire en entier.

## S00 — 29/11/2026 — Docs de départ (Claude, depuis le chat)
- Création de `CLAUDE.md` et des docs (`SPEC`, `PLAN`, `DECISIONS`, `ETAT`, `JOURNAL`, prompt S01).
- Dépôt `redouanend/griboard` : docs poussées sur `main` avec les réglages de départ (git, éditeur, permissions Claude Code) et les rapports de recherche.

## S01 — 29/11/2026 — Fondations du monorepo (Claude Code)
- `api/` (FastAPI, uv, config, SQLAlchemy async + Alembic vide, `/health`) et module unique `app/providers/` (LLM, TTS, STT : interfaces, `fake`, sélection par config, `CallLimiter` : plafond d'appels simultanés, délai, nouvelles tentatives 429/5xx avec `retry-after`). 16 tests pytest.
- `web/` (Next.js 16, page d'accueil avec état de l'API via `/api/*`, Gribou, favicon provisoire, ESLint, Vitest : 4 tests).
- `docker-compose.yml`, `.env.example`, CI GitHub Actions (api + web), README de lancement.
- Choix : `@types/node` 24 (conflit de dépendances de Vitest avec la version 20 du gabarit Next) ; Node 24 en CI et en image Docker.
- Non vérifié : `docker compose up` (Docker Desktop en erreur 500 sur la machine). Lancement sans Docker vérifié dans Edge.

## S02 — 29/11/2026 — Schéma du scénario v1 (Claude Code)
- Format unique d'une leçon en Pydantic (`api/app/scenario/`) : en-tête (version, langue, titre, mode, plan, variables, définitions, zones) + étapes autonomes faites de temps (phrase + actions) ; textes placés par zone ou ancrage, dessins en coordonnées libres ; liaisons = valeurs géométriques écrites comme expressions, `{{expr}}` dans les textes ; questions typées (nombre, expression, QCM, texte), indices, solution.
- Contrôles structurels avec chemins `steps[i]{id}.beats[j].do[k].el{id}.champ` ; validation étape par étape pour la génération progressive.
- Export JSON Schema + types TS (`json-schema-to-typescript`, tuples 2020-12 convertis au vol), contrôle « à jour » en CI.
- Trois exemples (cône, pont, gradient) et `docs/SCENARIO.md` (dont la grammaire des expressions). 62 tests pytest, 8 tests Vitest.
