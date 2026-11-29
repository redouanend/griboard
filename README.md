# Griboard

Un tuteur IA qui explique au tableau, à voix haute, avec des scènes animées, et qui s'arrête pour faire chercher l'élève. Mascotte : **Gribou**.

Trois modes : **Mon exercice** (par défaut), **Une notion**, **Mon examen**. Pour le supérieur et les lycéens de 15 ans et plus, en français et en anglais.

> **État : S01 faite (squelette).** API, web, Docker Compose et CI en place ; aucune fonctionnalité produit encore. Premier prototype : le produit complet (S01 à S35, plus S03b, S05b, S05c), sessions enchaînées.

## Les docs

| Fichier | Contenu |
|---|---|
| `CLAUDE.md` | Consignes lues par Claude Code à chaque session |
| `docs/ETAT.md` | Où on en est, prochaine session — **toujours à jour** |
| `docs/PLAN.md` | Blocs et sessions (S01 à S31) |
| `docs/SPEC.md` | Spec produit : écrans, scénario, modèles, coûts, crédits, règles |
| `docs/DECISIONS.md` | Décisions prises, bloc par bloc |
| `docs/ACTIONS_REDOUANE.md` | Ce qui se fait à la main (comptes, clés, domaine, juridique), avec l'échéance |
| `docs/sessions/` | Un prompt par session (`S01.md`…) et le mode d'emploi |
| `docs/recette/ENONCES.md` | Les 16 énoncés de test et la grille de qualité |
| `docs/recherche/` | Rapports sur les modèles, les voix et les coûts |
| `docs/SCENARIO.md` | Le format du scénario et le validateur |
| `docs/LECTEUR.md` | Le lecteur du tableau (rythme, tracé, contrôle navigateur) |
| `docs/JOURNAL.md` | Historique des sessions |
| `docs/design/gribou.svg` | La mascotte |

Maquettes de l'interface : canevas Claude Design « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8). Logo : « Griboard — logo » (https://claude.ai/artifact/Xr1b2kfkwWBqN1TtaAJmVX).

## Lancer une session

Mode d'emploi complet : [`docs/sessions/README.md`](docs/sessions/README.md).

## Pile technique (à partir de S01)

- `api/` : FastAPI (Python 3.12, `uv`), SQLAlchemy + Postgres, Pydantic, SymPy ; fournisseurs (Claude, voix, reconnaissance vocale) derrière un module d'adaptation unique.
- `web/` : Next.js + TypeScript, tableau en SVG animé, MathJax.
- Docker Compose pour le développement ; Caddy sur un VPS en production ; CI GitHub Actions.

## Lancer en local

Une fois : `Copy-Item .env.example .env` (puis remplir les clés si besoin ; les fournisseurs `fake` n'en demandent pas).

### Avec Docker

```powershell
docker compose up
```

Puis http://localhost:3000 : la page affiche « API : ok ». L'API répond aussi directement sur http://localhost:8000/health, Postgres sur `localhost:5432`.

### Sans Docker (Windows PowerShell)

Prérequis : `uv` et Node.js 24. Deux terminaux :

```powershell
# Terminal 1 : API sur http://localhost:8000
cd api; uv sync; uv run uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2 : web sur http://localhost:3000 (/api/* est redirigé vers l'API)
cd web; npm install; npm run dev
```

Postgres n'est pas nécessaire pour `/health`. Pour les migrations (à partir des premières tables) : `docker compose up -d postgres`, puis `cd api; uv run alembic upgrade head`.

### Tests

```powershell
cd api; uv run ruff check .; uv run pytest -q
cd web; npm run lint; npm test; npm run build
# en local seulement (lecteur dans Edge, API et web démarrés si besoin) :
cd web; npm run e2e
```

Lecteur de test : http://localhost:3000/dev/lecteur (coller un scénario ou charger un exemple).

## Licence

Code privé, tous droits réservés.
