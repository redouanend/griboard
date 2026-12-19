# AG1 — Socle de l'agent : une leçon utilisable en admin

Lis `docs/ETAT.md` (entrée AG0), puis `docs/recherche/AG0-agent.md` §§ 1, 2, 3, 8 et `docs/revue/AG0-audit.md` §§ 1, 4. Branche `s-ag1-socle`.

## But
Derrière `TUTEUR_AGENT=admin`, un compte admin a une leçon où **chaque message tapé ou dit va à l'agent**, qui parle et exécute des outils. Les autres comptes : rien ne change.

## À faire
1. **Adaptateur** (`api/app/providers/llm.py`, `anthropic_llm.py`, `simulated.py`) : `LLMRequest.tools` (liste de schémas), `LLMRequest.tool_results` / messages à blocs ; le flux rend des morceaux de texte **et** des `ToolCall(nom, args)` complets (`input_json_delta` assemblé) ; même limites, délais, retentes. Le faux modèle des tests rend une suite écrite de textes et d'outils. Gemini / OpenRouter : 422 clair « outils non pris en charge ».
2. **Module `api/app/agent/`** : `state.py` (message de l'agent construit depuis `FilSession` et `PresentationState`, données balisées), `prompt.py` (système court, `FORBIDDEN`), `tools.py` (schémas, bornes), `execute.py` (exécution dans l'ordre), `turn.py` (un tour en flux : phrases → voix, outils → effets).
3. **Outils de AG1** : `ecrire` (mini-étape `FilGenerator.ask`, coupure au temps joué, jamais « après l'étape »), `effacer` (id ou tout), `surligner`, `programme_aller`, `programme_refaire` (`replan`, **coupure toujours immédiate**), `attendre_eleve`, `reprendre`, `pause`, `vitesse`, `refuser`.
4. **Route** `POST /generation/fil/{id}/agent` (NDJSON `phrase`, `outil`, `fin`, § 1.4) ; 409 hors mode agent ; tours C3 ; coût au journal (`etape="agent"`).
5. **Interrupteur** : `TUTEUR_AGENT` (`0` | `admin` | `1`) dans `config.py` et `.env.example` ; décidé au départ (`/fil`), gardé dans `FilSession.agent`, dit au site (`intervention: "agent"`).
6. **Site, minimal** : en mode agent, `LiveLoader.handUp` appelle `/agent` et lit les lignes comme `parole.ts` ; les effets réutilisent ce que `LessonScreen` sait déjà faire (`applyReplan`, `goBack`, `applyActs`, mini-étape). Dans cette session, **seuls** les ordres regex et « À toi » restent comme aujourd'hui (AG2 les retire).

## Tests
- pytest `api/tests/agent/` : adaptateur (flux texte + outils, simulé), schémas bornés (argument hors schéma ignoré), chaque outil, « passe à la division » → `programme_refaire` avec coupure, interrupteur (admin oui, élève non, 409).
- Vitest : lecture du flux agent ; e2e `agent-socle.spec.ts` (API simulée) : un message → phrase dite, programme refait, étape coupée. Plus `lecon-nouvelle` et `reponses` verts (ancien chemin intact).

Aucun appel réel. Si la session déborde : l'outil `programme_aller` peut passer en AG4 (le noter dans `ETAT.md`).
