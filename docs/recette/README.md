# Recette du prompt (bloc D, S07)

Pas d'API pendant la recette : **Claude, dans le chat du Projet**, joue le modèle. Il lit `docs/PROMPT_SCENARIO.md`, écrit un scénario par énoncé de `docs/recette/ENONCES.md` et le pousse dans `docs/recette/scenarios/`. **Redouane** lance la recette sur son PC et renvoie le rapport et les captures dans le chat. Claude note, corrige le prompt, régénère ce qui échoue.

**Seuil pour passer à S08** : note moyenne ≥ 4/5, au moins 14 énoncés sur 16 valides après 2 reprises au plus, aucun faux calcul.

## Fichiers

- `scenarios/NN-nom-court.json` : un scénario par énoncé, `NN` = numéro de l'énoncé sur deux chiffres (`01-equation.json`, `02-cone.json`…). Un énoncé sans fichier est marqué « absent ».
- `RAPPORT.md` : écrit par la recette (ne pas modifier à la main, sauf les colonnes de notes que Claude remplit dans le chat).
- Captures : `web/e2e/captures/recette/recette-NN-{debut,milieu,fin}.png` (ignorées par git), tableau en thème clair : fin de la première étape, fin de l'étape du milieu, fin de la leçon avec toutes les solutions montrées.
- Pour revoir une leçon en grand : `http://localhost:3000/lecon/recette-NN` (API et site lancés, voir le README principal).

## Déroulé pour Redouane

1. Récupérer les scénarios poussés par Claude :
   ```powershell
   git checkout main; git pull
   ```
2. Lancer la recette (depuis la racine du dépôt ; l'API et le site sont démarrés par Playwright s'ils ne tournent pas déjà) :
   ```powershell
   .\scripts\recette.ps1
   ```
   Variantes : `.\scripts\recette.ps1 -Numeros 2,5` (seulement ces énoncés) ; `.\scripts\recette.ps1 -SansCaptures` (validation et rapport seulement, en quelques secondes). **Leçons au fil** (S08m) : avec `-Dossier` sur un dossier de `comparer --fil` (un `fil.json` à côté des leçons), l'API sert chaque leçon avec `fil.sans_solution` (les questions dont l'élève simulé n'a pas demandé la solution) : mise en page du lecteur, sans trous, et « Continuer » à ces questions dans les captures. Si PowerShell refuse le script : `powershell -ExecutionPolicy Bypass -File .\scripts\recette.ps1`.
   Durée : environ 40 s par scénario (une leçon jouée à la vitesse 25, un scénario à la fois pour ménager la mémoire).
3. Renvoyer dans le chat :
   - le fichier `docs\recette\RAPPORT.md` (ou son contenu collé) ;
   - les captures : le dossier zippé
     ```powershell
     Compress-Archive -Force web\e2e\captures\recette\*.png recette-captures.zip
     ```
     ou 3 à 5 captures choisies (celles où quelque chose cloche).
4. Claude note chaque scénario (exactitude, richesse visuelle, lisibilité, pédagogie, note globale), corrige le prompt et réécrit les scénarios fautifs (2 reprises au plus, gabarit `docs/PROMPT_REPRISE.md`) ; on recommence à l'étape 1.

## Ce que fait la commande

`uv run python -m app.scenario.cli recette` (dans `api/`) lit chaque `scenarios/NN-*.json`, le valide comme `/scenario/preparer` (corrections automatiques comprises), compte ce qu'il utilise et écrit `RAPPORT.md` : une ligne par énoncé (état, corrections, erreurs, jetons estimés, étapes, temps, questions, variables animées, symboles, moteurs, liens des captures, colonnes de notes vides), puis le détail des erreurs avec leur chemin (`étape.temps [éléments] : message → suggestion`). Options : `--dir`, `--captures`, `--out`.

`scripts/recette.ps1` enchaîne : validation, puis Playwright (`web/e2e/recette.spec.ts`, variable `RECETTE=NN`) **un scénario à la fois**, puis le rapport avec les captures trouvées.
