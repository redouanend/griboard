# Génération des leçons par API (S08, S08c)

Comment le code écrit une leçon avec un modèle, et comment lancer la comparaison payée (S08b).

## Le parcours d'une leçon

1. **Premier jet** : le modèle reçoit le prompt système (`docs/PROMPT_SCENARIO.md` après sa première ligne `---`, mis en cache) et l'entrée du § 1 (l'énoncé entre balises `<enonce>`, c'est une donnée). Il écrit le scénario en streaming.
2. **Validation complète** (`validate_scenario`, corrections automatiques comprises).
3. **Reprises ciblées** (au plus 2, `MAX_REPRISES`) : le message de `docs/PROMPT_REPRISE.md` avec seulement les erreurs ; les étapes rendues remplacent celles de même `id`, puis nouvelle validation complète.
4. **Cascade** (`CASCADE_MODE`) : si le scénario reste invalide après les reprises du petit modèle (`reprises`) ou dès son premier jet invalide (`premiere_erreur`), le modèle d'escalade recommence ; le motif est noté.
5. **Si tout échoue** : l'étape fautive est retirée si aucune étape suivante n'utilise ses éléments ; sinon la leçon s'arrête proprement à l'étape précédente (« partielle »). Rien n'est décompté pour la partie ratée.

**Génération progressive** (`POST /generation/lecon`, SSE) : l'en-tête puis chaque étape sont validés dès qu'ils sont complets (`validate_step`) ; une étape refusée a ses propres reprises pendant que la suite continue d'arriver ; à sa 3e erreur, elle est retirée (événement `plan`) ou la leçon s'arrête. Événements : `wait` (place dans la file), `header`, `step`, `plan`, `end`.

## Mode duo : architecte et exécutant (S08c)

`GENERATION_MODE=duo` (dans `.env`), ou le nom `duo` / `duo-opus` dans `comparer` et `generer`. Un modèle qui réfléchit écrit le **plan de scène** ; un modèle pas cher écrit le JSON.

1. **Architecte** (`ROLE_ARCHITECTE`, par défaut `sonnet` effort moyen ; `duo-opus` : `opus-bas`) : prompt système = `PROMPT_SCENARIO.md` + `PROMPT_PLAN.md` (chacun après sa ligne `---`, mis en cache), message = l'entrée du § 1. Il écrit le plan en streaming ; le code le découpe au fil de l'eau en sections `# EN-TÊTE`, `# ÉTAPE n`, `# ÉTAT FINAL` (`api/app/generation/plan.py`) : une section est prise quand le titre suivant commence ; les étapes sont numérotées dans leur ordre d'arrivée.
2. **Exécutant** (`ROLE_EXECUTANT`, par défaut `haiku` effort bas) : prompt système = `PROMPT_SCENARIO.md` + `PROMPT_EXECUTANT.md` (en cache). Stratégie `DUO_STRATEGIE` :
   - **`etapes`** (gardée) : dès que la section « ÉTAPE 1 » est complète, un appel pour l'en-tête + l'étape 1 ; puis un appel par étape, dans **la même conversation** (l'en-tête et les étapes déjà écrites restent dans le cache : 2e point de cache sur le dernier tour du modèle). La dernière étape attend la section « ÉTAT FINAL » (quelques lignes) quand son titre est arrivé.
   - `bloc` : l'exécutant attend le plan entier puis écrit tout le scénario en un appel (étapes validées à mesure qu'elles se ferment).
3. **Le code tient `header.plan`** : une entrée par section d'étape (`s1`, `s2`… ; titre, `kind`, durée lus dans le titre de la section), complétée à mesure que le plan arrive (événements `plan`). Les `id` d'étape sont imposés (`s<n>`).
4. **Validation et reprises côté exécutant** comme en S08 (`validate_header`, `validate_step`) : 2 reprises ciblées (`MAX_REPRISES`), avec le **plan de l'étape** dans le message de reprise. En-tête refusé : 2 reprises de l'en-tête seul.
5. **Escalade** : si l'exécutant échoue encore, l'**architecte** écrit lui-même le JSON de l'étape (sa conversation : l'entrée, son plan, puis la demande avec le scénario déjà validé, l'essai refusé et les erreurs) ; motif noté (`escalations`, rôle `escalade` du journal). Si l'architecte échoue aussi : étape retirée (événement `plan` avec `removed`), la leçon s'arrête si une étape suivante en dépend.

**Journal** : rôles `architecte` (le plan), `executant` (`s1:premier_jet`, `s2:reprise_1`…), `escalade`. `comparer` garde le plan à côté du scénario (`NN-<nom>.plan.md`), sépare le coût architecte / exécutant dans `etat.json` et `RAPPORT.md` et note les délais : plan prêt pour l'étape 1, plan entier, 1re étape à l'écran.

**Choix de la stratégie (mesure simulée, S08c)** : architecte « Sonnet moyen » simulé à 40 s de réflexion puis 22 s de plan ; exécutant à 400 jetons/s ; énoncés 01, 04, 09, 12 ; vraies validations. Délai de la 1re étape à l'écran :

| Exécutant : 1er jeton par appel | `etapes` | `bloc` |
|---|---|---|
| 5 s (les deux) | 56 à 62 s | 69 à 77 s |
| 20 s (les deux) | 69 à 75 s | 83 à 88 s |
| 5 s par étape / 20 s pour le scénario entier (cas probable) | 56 à 62 s | 83 à 88 s |

`etapes` montre la 1re étape **13 à 25 s plus tôt** ; l'écriture totale est plus longue (120 à 265 s contre 81 à 102 s, un délai de 1er jeton par étape), mais chaque étape suivante arrive en 8 à 25 s, plus vite qu'elle ne se regarde (30 à 60 s). L'essentiel de l'attente reste la réflexion de l'architecte avant son 1er mot. À confirmer sur la mesure payée (le journal donne le délai de chaque appel).

## Fichiers

- Registre des modèles : `api/config/modeles.toml` (fournisseur, identifiant exact, effort ou niveau de réflexion, prix par million de jetons avec date et source). Rôles dans `.env` : `ROLE_SCENARIO`, `ROLE_ESCALADE`, `ROLE_ECHANGES`, `ROLE_ARCHITECTE`, `ROLE_EXECUTANT` ; mode : `GENERATION_MODE` (`simple`, `cascade`, `duo`), `DUO_STRATEGIE`. Duos du registre : section `[duos.*]` (`duo` = sonnet + haiku, `duo-opus` = opus-bas + haiku).
- Adaptateurs : `api/app/providers/` (`anthropic_llm.py` SDK officiel, `gemini_llm.py` et `openrouter_llm.py` en REST, `simulated.py`) ; limiteur et file à priorités : `limits.py`.
- Boucle : `api/app/generation/` (`loop.py`, `progressive.py`, `duo.py`, `plan.py`, `compare.py`, `budget.py`, `journal.py`).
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

# S08c : le duo, sans dépense
uv run python -m app.scenario.cli generer --enonce 1 --modele duo --simule
uv run python -m app.scenario.cli comparer --modeles duo,duo-opus --enonces 01,02 --simule --sortie $env:TEMP\duo

# S08c, mesure payée par Redouane : le duo sur les 8 énoncés de S08b (≈ 0,8 $), puis duo-opus (≈ 1,1 $)
uv run python -m app.scenario.cli comparer --modeles duo --enonces 01,02,04,06,09,10,12,15 --budget 3 --sortie ..\docs\recette\comparaison
uv run python -m app.scenario.cli comparer --modeles duo-opus --enonces 01,02,04,06,09,10,12,15 --budget 3 --sortie ..\docs\recette\comparaison
.\scripts\recette.ps1 -Dossier docs\recette\comparaison\duo   # depuis la racine du dépôt

# captures d'un modèle (depuis la racine du dépôt ; arrêter l'API déjà lancée sur le port 8000)
.\scripts\recette.ps1 -Dossier docs\recette\comparaison\haiku
```

`comparer` écrit `<sortie>\<modèle>\NN-<nom>.json`, `etat.json`, `RAPPORT.md` par modèle et `<sortie>\SYNTHESE.md`. Le **garde-fou de budget** estime chaque appel avant de le faire et s'arrête proprement avant de dépasser ; le coût réel cumulé est relu dans `journal.jsonl` (le même `--budget` couvre donc toutes les reprises d'une comparaison).

## Limites connues

- Génération progressive : un en-tête invalide fait recommencer le modèle suivant (pas de reprise de l'en-tête seul) ; une reprise d'étape qui rend aussi l'en-tête est ignorée (l'en-tête est déjà montré).
- La dépendance d'une étape envers une étape retirée est repérée par les identifiants d'éléments cités tels quels ; le validateur refuse de toute façon une étape qui cite un élément absent.
- Duo : la qualité dépend du plan ; le coût de l'architecte est surtout sa **réflexion** (comptée en sortie) : avec Sonnet moyen, le plan coûte presque autant que le scénario entier écrit par Sonnet (≈ 0,09 $ contre 0,107 $ en S08b) ; l'économie vient surtout de la sortie JSON, faite par Haiku.
- Duo : le délai de la 1re étape est dominé par la réflexion de l'architecte avant son premier mot (≈ 40 s pour Sonnet moyen en S08b).
- Duo, stratégie `etapes` : chaque appel de l'exécutant a son propre délai de 1er jeton (réflexion d'Haiku, même en effort bas), ce qui allonge l'écriture totale.
- Le coût d'un flux interrompu par une erreur n'est pas compté dans le garde-fou (les fournisseurs ne renvoient pas l'usage dans ce cas).
