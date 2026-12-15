# O1 — Exporter les leçons jouées en scripts lisibles, pour les analyser dans le chat

Branche `s-o1-export`. Lis `docs/ETAT.md` (en-tête). Cherche avec grep où une leçon jouée en direct est gardée : la session `fil`, `journal.jsonl`, `traces.py`, la base, `docs/recette/contenu/` (le banc `contenu` écrit déjà des leçons à lire).

## But
Redouane joue des leçons en vrai. Il doit pouvoir **exporter chacune en un fichier lisible**, me l'envoyer dans le chat, et je la compare à ce que j'aurais fait. On en tire ensuite des corrections de prompts et de contrôles.

## À faire
1. **Une commande, sans aucun appel payant** :
   ```
   uv run python -m app.scenario.cli exporter [--lecon <id>] [--dernieres N] [--dossier X]
   ```
   Sans option, elle exporte les 5 dernières leçons. Elle écrit un fichier Markdown par leçon dans `docs/recette/scripts/<date>-<id>-<titre>.md`. Ce dossier est ignoré par git : ajoute-le au `.gitignore`. Aucune donnée personnelle (prénom remplacé par « l'élève »).
2. **Contenu du fichier** (court, lisible, sans JSON brut sauf en annexe repliée) :
   - **en-tête** : énoncé, mode, niveau (et sa source), tuteur, modèle, durée, coût estimé, nombre d'appels ;
   - **plan** : le programme tel qu'affiché ;
   - **pour chaque étape et chaque temps (beat)** : ce qui est **écrit au tableau** (texte, formules en LaTeX, figures décrites en une ligne : objets, étiquettes, animations), ce qui est **dit**, les **gestes**, les **questions posées** (choix, réponse attendue, indice) ;
   - **ce que l'élève a fait** : réponses, verdicts, demandes, « Explique-moi », passer, à l'endroit où ça s'est produit ;
   - **ce que le code a corrigé ou refusé** (refus, réparations, signalements), à l'endroit concerné ;
   - **délais** : 1er mot, attentes « Je prépare la suite ».
3. **Une option `--zip`** qui regroupe les fichiers et les captures du tableau, si elles existent, pour me les envoyer d'un coup.
4. Documenter dans `docs/ACTIONS_REDOUANE.md` (une courte section « Envoyer des leçons à analyser ») : la commande PowerShell, et où trouver le fichier.

## Tests
- Une leçon simulée (recette T1) exportée : le fichier contient les sections attendues, ne contient ni prénom ni clé, et est stable.
- pytest (`-n 2`).
- CI verte.
- Fin de session selon CLAUDE.md.
