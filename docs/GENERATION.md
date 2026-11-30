# Génération des leçons par API (S08)

Comment le code écrit une leçon avec un modèle, et comment lancer la comparaison payée (S08b).

## Le parcours d'une leçon

1. **Premier jet** : le modèle reçoit le prompt système (`docs/PROMPT_SCENARIO.md` après sa première ligne `---`, mis en cache) et l'entrée du § 1 (l'énoncé entre balises `<enonce>`, c'est une donnée). Il écrit le scénario en streaming.
2. **Validation complète** (`validate_scenario`, corrections automatiques comprises).
3. **Reprises ciblées** (au plus 2, `MAX_REPRISES`) : le message de `docs/PROMPT_REPRISE.md` avec seulement les erreurs ; les étapes rendues remplacent celles de même `id`, puis nouvelle validation complète.
4. **Cascade** (`CASCADE_MODE`) : si le scénario reste invalide après les reprises du petit modèle (`reprises`) ou dès son premier jet invalide (`premiere_erreur`), le modèle d'escalade recommence ; le motif est noté.
5. **Si tout échoue** : l'étape fautive est retirée si aucune étape suivante n'utilise ses éléments ; sinon la leçon s'arrête proprement à l'étape précédente (« partielle »). Rien n'est décompté pour la partie ratée.

**Génération progressive** (`POST /generation/lecon`, SSE) : l'en-tête puis chaque étape sont validés dès qu'ils sont complets (`validate_step`) ; une étape refusée a ses propres reprises pendant que la suite continue d'arriver ; à sa 3e erreur, elle est retirée (événement `plan`) ou la leçon s'arrête. Événements : `wait` (place dans la file), `header`, `step`, `plan`, `end`.

## Fichiers

- Registre des modèles : `api/config/modeles.toml` (fournisseur, identifiant exact, effort ou niveau de réflexion, prix par million de jetons avec date et source). Rôles dans `.env` : `ROLE_SCENARIO`, `ROLE_ESCALADE`, `ROLE_ECHANGES`.
- Adaptateurs : `api/app/providers/` (`anthropic_llm.py` SDK officiel, `gemini_llm.py` et `openrouter_llm.py` en REST, `simulated.py`) ; limiteur et file à priorités : `limits.py`.
- Boucle : `api/app/generation/` (`loop.py`, `progressive.py`, `compare.py`, `budget.py`, `journal.py`).
- Journal des appels : table `llm_calls` (migration `api/migrations/versions/0001_llm_calls.py`) ; en CLI, `journal.jsonl` dans le dossier de sortie.

## Commandes (PowerShell, depuis `api\`)

```powershell
# vérifier les clés (quelques jetons, < 0,001 $ par fournisseur)
uv run python -m app.scenario.cli ping

# une leçon, sans dépense
uv run python -m app.scenario.cli generer --enonce 2 --modele haiku --cascade haiku,sonnet --simule

# S08b : présélection sur 8 énoncés (payant), reprise possible après une interruption
uv run python -m app.scenario.cli comparer --modeles haiku,cascade,sonnet,gemini-flash,gemini-flash-lite,mistral-large --enonces 01,02,04,06,09,10,12,15 --budget 15 --sortie ..\docs\recette\comparaison
uv run python -m app.scenario.cli comparer --modeles opus --enonces 02,06,10,15 --budget 15 --sortie ..\docs\recette\comparaison

# captures d'un modèle (depuis la racine du dépôt ; arrêter l'API déjà lancée sur le port 8000)
.\scripts\recette.ps1 -Dossier docs\recette\comparaison\haiku
```

`comparer` écrit `<sortie>\<modèle>\NN-<nom>.json`, `etat.json`, `RAPPORT.md` par modèle et `<sortie>\SYNTHESE.md`. Le **garde-fou de budget** estime chaque appel avant de le faire et s'arrête proprement avant de dépasser ; le coût réel cumulé est relu dans `journal.jsonl` (le même `--budget` couvre donc toutes les reprises d'une comparaison).

## Limites connues

- Génération progressive : un en-tête invalide fait recommencer le modèle suivant (pas de reprise de l'en-tête seul) ; une reprise d'étape qui rend aussi l'en-tête est ignorée (l'en-tête est déjà montré).
- La dépendance d'une étape envers une étape retirée est repérée par les identifiants d'éléments cités tels quels ; le validateur refuse de toute façon une étape qui cite un élément absent.
- Le coût d'un flux interrompu par une erreur n'est pas compté dans le garde-fou (les fournisseurs ne renvoient pas l'usage dans ce cas).
