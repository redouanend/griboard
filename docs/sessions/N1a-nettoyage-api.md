# N1a — Nettoyage du code de l'API (1re partie), sans changer le comportement

Branche `s-n1a-nettoyage`. Lis `docs/ETAT.md` (en-tête) et la section N1 de `docs/PLAN.md` si elle existe (repère-la avec grep sur les titres).

## Règle d'or
**Aucun changement de comportement.** Tous les tests existants passent sans être modifiés, sauf pour suivre un import ou un nom déplacé. Pas de nouvelle fonction pour l'élève.

## À faire, dans `api/` seulement (le web viendra en N1b)
1. **Inventaire.** Écrire `docs/revue/N1-inventaire.md` avec :
   - les plus gros fichiers et les plus grosses fonctions (nombre de lignes) ;
   - le code mort (`vulture` ou grep des fonctions jamais appelées) ;
   - les doublons ;
   - les constantes en double entre Python et TypeScript, en notant celles qui ont un jumeau voulu.
2. **Supprimer le code mort sûr** : rien d'appelé, rien de testé, rien de cité dans la doc.
3. **`api/app/generation/fil.py`** (plus de 2 000 lignes) : en sortir des blocs cohérents dans des modules à part. Par exemple : l'en-tête et le plan, le flux des temps, les réponses et reprises, le départ. Garder des imports de compatibilité si des tests importent l'ancien chemin.
4. **Même travail sur `prompts.py`** s'il dépasse 1 500 lignes : un module par famille de consignes. **Ne pas changer un seul caractère du texte des prompts** : le cache des prompts en dépend. Ajouter un test qui compare l'empreinte (hash) des prompts avant et après.
5. Garder ruff propre. Ne pas changer le style général du dépôt.

## Limites
- Rester sous 150 000 tokens de contexte. Si la session déborde, s'arrêter proprement et noter le reste dans `docs/ETAT.md`, à la section « Reste de N1a ».
- D'autres sessions tournent en parallèle (R44, R45). Éviter les fichiers qu'elles touchent :
  - `slips.py` ;
  - `rappels.py` ;
  - le code de réparation du JSON ;
  - la gestion de « Je ne sais pas » dans `fil.py`.

  Si la découpe de `fil.py` doit déplacer ces fonctions, la faire **en dernier**, dans un commit à part.

## Tests
- pytest complet (`-n 2`) : identique avant et après, sauf les nouveaux tests.
- Le test de l'empreinte des prompts.
- CI verte.

Fin de session selon CLAUDE.md.
