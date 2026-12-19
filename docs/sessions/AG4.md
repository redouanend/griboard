# AG4 — Programme complet, fil et parenthèses, reprise

Lis `docs/ETAT.md` (AG0 à AG3, et le rapport du banc réel s'il existe) et `docs/recherche/AG0-agent.md` §§ 2.3, 4, 5. Branche `s-ag4-programme`.

## But
L'agent gère le programme comme une liste de tâches et sait revenir après une parenthèse, ou suivre l'élève qui change de cours.

## À faire
1. Outils `programme_cocher`, `programme_ajouter`, `programme_retirer` (+ `programme_aller` s'il n'est pas fait), avec `note` pour le rédacteur d'étapes.
2. **Fil** dans `FilSession` : sujet courant, pile de parenthèses ; bloc `<fil>` dans l'état ; `reprendre` ferme la parenthèse et dit la phrase de reprise (« On reprend où on en était : … »).
3. Le rédacteur d'étapes (`next_step`) reçoit les notes de l'agent ; l'étape écrite d'avance devenue caduque est jetée et réécrite (cause comptée).
4. Doute (« et la division ? ») : `attendre_eleve` avec deux réponses rapides, selon la décision de Redouane (question 7).

## Tests
pytest : parenthèse puis reprise nommant l'étape ; changement de cours (fil remis à zéro) ; note transmise au rédacteur ; banc simulé toujours 12/12. e2e `agent-reprise.spec.ts`.

## Ajout du 19/12 (DECISIONS, « Outils en plus des 26 du plan AG0 »)
- `calcul_verifie` : SymPy et parseur restreint, sans `eval`. Le prompt de l'agent lui demande de l'appeler avant d'écrire tout résultat chiffré ou algébrique qu'il calcule lui-même.
- `expliquer_autrement` : `angle` (`analogie` | `dessin` | `plus_simple` | `pas_a_pas`). Mini-étape avec coupure immédiate, puis `reprendre`.
Ajoute leurs cas au banc d'AG3 : « je comprends pas » → `expliquer_autrement` ; un calcul → `calcul_verifie`.
