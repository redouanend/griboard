# AG3 — Banc de conversations scénarisées

Lis `docs/ETAT.md` (AG0 à AG2) et `docs/recherche/AG0-agent.md` §§ 7, 9. Branche `s-ag3-banc`.

## But
Savoir, chiffres à l'appui, si l'agent exécute ce que l'élève demande, à quel prix et en combien de temps, et le comparer à l'ancien chemin.

## À faire
1. `api/app/agent/banc.py` et `api/app/agent/cas/*.toml` : les 12 cas du § 9 (« passe à la division » pendant une étape et pendant « À toi », « efface tout », hors sujet puis reprise, changer de cours, exemple, « pas compris » ×3, réponse juste / fausse, ordre pendant une question, parenthèse puis question, interdit, injection, interruption).
2. Vérifications par le code : outils attendus, mots interdits absents (« finir d'abord », « on termine »), appels, coût, 1re phrase.
3. CLI : `uv run python -m app.agent.banc` (simulé), `--reel --budget 0.20` (Redouane), `--ancien` (même cas sur le chemin actuel, pour l'avant / après) ; rapport Markdown dans `docs/recette/agent/`.
4. `/cout` → `agent` : tours, outils, Sonnet, coût, latence du 1er mot.

## Tests
pytest : le banc simulé passe 12/12 ; un faux modèle qui « finit d'abord » fait échouer `division`. Ajouter à `ACTIONS_REDOUANE.md` : lancer le banc réel.
