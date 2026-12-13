# X1c — Entraînement : deux détails (branche `x1c-entrainement`)

Lis `CLAUDE.md`, `docs/ETAT.md` (« Reste de X1b »), `fin.practiceReply` / `practiceWish` (site) et `demandes.practice_reply` / `practice_wish` (API).

Décisions de Redouane (13/12 0 h 45) :
1. **Précision assouplie** : seul un **« non » (ou « pas », « plus tard »…) juste après le oui** en fait un refus (« oui mais pas maintenant », « oui non en fait ») ; un « non » plus loin dans une précision reste une précision (« oui avec une fonction non linéaire », « oui sur les nombres non entiers »). Une question (« oui mais c'est quoi… ? ») reste une intervention. Même règle site et API, mêmes cas de test des deux côtés.
2. **Annonce du passage en « Je participe »** : quand un oui en « J'écoute » change le mode, le tuteur dit une phrase courte en cache `passe_participe` (3 variantes par tuteur dans `tuteurs.toml`, type `Situation` du site ; ex. « On passe en mode où tu participes. »), avant l'énoncé de l'exercice.

Tests : pytest, Vitest, e2e `x1-entrainement` (build de production, ports 3721/8721). Aucun appel réel. Donne la commande `voix relances`. CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
