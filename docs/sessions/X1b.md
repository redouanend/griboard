# X1b — Entraînement : « J'écoute » et « oui, mais… » (branche `x1b-entrainement`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres, puis « Reste de X1 »), le code de X1 (`fin.practiceAnswer`, `demandes.practice_answer`, `judge.practice_decision`, `FilGenerator.practice`, `prompts.practice_note`, `LiveLoader.practice`).

Décisions de Redouane (12/12 23 h 25) :
1. En « J'écoute », l'exercice d'entraînement est proposé ; **s'il est accepté, la leçon passe en « Je participe »** (le réglage de mode change pour la suite, comme si l'élève l'avait choisi ; l'exercice se fait avec le même pas à pas que X1).
2. **« oui, mais plus difficile », « oui sur les fractions », « vas-y mais avec des décimaux »** : le code le lit comme un **oui** (site et API, même règle) et la **précision** (le texte après le oui, donnée de l'élève, jamais une consigne) est passée au modèle qui écrit l'énoncé (`practice_note` : « l'élève a précisé : … », entre balises de données). Un « non mais… » reste un non suivi d'une intervention.

Tests : pytest, Vitest, e2e un fichier à la fois (build de production, ports 3711/8711) : `x1-entrainement` (+ cas « J'écoute » → « Je participe », + « oui mais plus difficile »), `lecon-nouvelle`. Aucun appel réel. CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
