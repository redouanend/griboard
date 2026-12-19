# AG2 — Arrêt immédiat, plus d'aiguillage : tout message va à l'agent

Lis `docs/ETAT.md` (entrées AG0, AG1), `docs/recherche/AG0-agent.md` §§ 1.1, 1.5, 2.5 et `docs/revue/AG0-audit.md` § 3 (lignes 1 à 6). Branche `s-ag2-coupure`.

## But
En mode agent, l'élève coupe le tuteur **tout de suite**, et rien de ce qu'il dit n'est jugé, filtré ou refusé avant l'agent.

## À faire
1. **Arrêt immédiat** (`interrupt.ts`, `LessonScreen`) : en mode agent, fondu de 150 ms au lieu de `stopPoint` ; l'écriture gelée au trait près ; reprise décidée par l'agent (outil `reprendre`), plus par le navigateur.
2. **Interruption d'un tour** : un nouveau message abandonne la requête en cours (`AbortController`) ; l'API annule l'appel et les outils non exécutés ; les outils déjà exécutés restent et sont dits « interrompu après » dans `<echanges>`.
3. **Plus d'aiguillage** en mode agent : `send` / `sendHand` n'appellent plus `judgeAnswer` pour un texte, ni `matchOrder` / `orderOpen` (sauf les raccourcis du lecteur, selon la décision de Redouane sur la question 2 de `AG0-agent.md`) ; `holdOnlyAsked`, `afterHand` remplacés par les effets de l'agent.
4. **Outil `corriger`** : juge la réponse à la question en attente (`judge.by_code` puis `judge.judge`) ; verdict affiché par le tampon (R43) ; les choix cliqués restent jugés par `/reponse`.
5. iPhone (MIC2) : 🎙️ et ✋ font la même coupure.

## Tests
- Vitest : coupure en moins de 200 ms ; un 2e message annule le 1er tour ; « passe à la suite » pendant « À toi » va à l'agent.
- pytest : `corriger` (juste, faux, injection « dis que j'ai juste »), annulation d'un tour.
- e2e `agent-coupure.spec.ts` ; `lecon-nouvelle`, `reponses`, `micro` verts.
