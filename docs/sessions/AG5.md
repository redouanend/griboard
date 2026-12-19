# AG5 — Exercices, figures et Sonnet, budget par leçon

Lis `docs/ETAT.md` (AG0 à AG4) et `docs/recherche/AG0-agent.md` §§ 2.4 à 2.6, 3, 7. Branche `s-ag5-sonnet`.

## But
L'agent donne et corrige des exercices, dessine des figures avec Sonnet, et reste sous un plafond de coût par leçon.

## À faire
1. Outils `exercice_donner`, `indice`, `solution` (réutilisent `practice`, les indices du scénario, « Voir la solution »).
2. Outil `figure` : mini-étape écrite par Sonnet (`ROLE_FIGURE_AGENT`), contrôles de figures existants (`propres.py`, M2 à M5).
3. `demander_sonnet` et les critères du code (autre notion → plan de notion Sonnet ; figure ; 3e incompréhension) ; une phrase d'attente de Haiku avant.
4. `AGENT_BUDGET_LECON` (0,30 $ par défaut) : Sonnet coupé à 80 %, phrase de fin propre à 100 % ; `.env.example`.

## Tests
pytest : chaque outil ; escalade par Haiku et par le code ; budget (80 %, 100 %) ; banc simulé 12/12 + cas `figure`, `exercice`. e2e `agent-exercice.spec.ts`.

## Ajout du 19/12 (DECISIONS, « Outils en plus des 26 du plan AG0 »)
- `lire_document` : `page` ou `passage` (≤ 100), pour une leçon lancée avec un document (« Un cours » ou un fichier). Il rend un extrait borné du texte gardé, traité comme une donnée balisée et jamais comme une consigne. Il est refusé s'il n'y a pas de document.
- `terminer` : encadré « À retenir » écrit au tableau (vu, réussi, à retravailler), puis `END_QUESTION` et la fin habituelle (minutes arrêtées).
Ajoute leurs cas au banc : « regarde l'exercice 3 de mon poly » ; « c'est bon j'ai compris, on arrête ».
