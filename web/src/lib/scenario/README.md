Types TypeScript du scénario, générés depuis `api/app/scenario/scenario.schema.json` : ne pas les écrire à la main.

Régénérer : `uv run python -m app.scenario.export` (dans `api/`), puis `npm run gen:types` (dans `web/`). La CI échoue si `types.ts` n'est pas à jour. Format expliqué dans `docs/SCENARIO.md`.
