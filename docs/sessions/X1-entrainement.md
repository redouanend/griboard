# X1 — Exercice d'entraînement en fin de tableau (branche `x1-entrainement`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres, puis « Reste de Q4 »), le docstring de `api/app/generation/fil.py` et `structure.py` (Q4), la fin de leçon dans `web/src/lib/lesson/LessonScreen.tsx` (`endAsked`, `autre_chose`, `liveEnded`, R28) et la carte de fin.

## Décision de Redouane (12/12 20 h 30)
À la fin de **chaque** tableau (notion ou exercice), le tuteur **propose un exercice d'entraînement** pour vérifier que c'est compris :
- notion → un exercice sur **ce qui a été vu** ; exercice (« Mon exercice ») → un exercice **du même type** (mêmes méthodes, autres données) ;
- si l'élève dit oui (voix, réponse rapide « Oui », ou clic) : le tuteur **se décale sur une partie vide du même tableau** (nouvelle zone sous la dernière étape, ou à droite si c'est la mise en page du tableau ; jamais par-dessus ce qui est écrit) et le fait **avec le même pas à pas** (Q4 : question de méthode, l'élève calcule, résultat encadré, adaptation à ses erreurs) ;
- si non : « Tu as besoin d'autre chose ? » comme aujourd'hui (R28), puis la fin ;
- à la fin de l'exercice d'entraînement : on peut en proposer **un autre** (même question), sans limite fixe ; l'ordre direct « arrête » / « c'est bon » finit.

## À faire
- Phrase en cache `propose_exo` (3 variantes par tuteur, `tuteurs.toml`, type `Situation` du site), dite avant `autre_chose` ; réponses rapides « Oui » / « Non merci ».
- API : génération de l'exercice d'entraînement **comme une suite du plan** (nouvelles étapes ajoutées au plan de la même leçon, titre « Entraînement : … »), par le même chemin au fil (prompt court : la leçon déjà faite, le niveau, ce qui a été réussi ou raté dans les réponses de l'élève → l'exercice cible ce qui a été raté) ; énoncé écrit au tableau dans la nouvelle zone ; mêmes contrôles et structure Q4.
- Site : la barre de progression et le sommaire montrent les étapes ajoutées ; le temps est compté comme le reste de la leçon ; « Mes tableaux » garde l'entraînement.
- Mode « J'écoute » : on le propose aussi, mais l'exercice se déroule sans s'arrêter (ou : ne pas le proposer — choisis le plus simple et note-le pour Redouane).
- Les deux chemins d'intervention (décision et parole) : un « oui » / « non » à la proposition est pris par le code (étape 0), sans modèle.

Tests : pytest, Vitest, e2e **un fichier à la fois** (build de production, ports 3701/8701) : nouveau `x1-entrainement` (oui → zone vide, étapes ajoutées, même pas à pas ; non → « Tu as besoin d'autre chose ? » ; un 2e exercice), plus `lecon-nouvelle`, `reponses`, `r27-retour`, `v3-parole`. Aucun appel réel. Donne la commande `voix relances` pour la nouvelle phrase. CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
