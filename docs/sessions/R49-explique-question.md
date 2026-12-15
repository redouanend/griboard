# R49 — « Explique-moi » au tableau, reprise en douceur, réponse à une question sans relance

Branche `s-r49-aparte`. Lis `docs/ETAT.md` (en-tête), puis cherche avec grep : les demandes de l'élève (`demandes.py`, `ask`, mini-étape, `explique`), les prompts des apartés et le site (`LiveLoader.tsx`, la mini-étape).

## Constats (essai de Redouane, 15/12 17 h 55, notion de la circulation du sang)
1. Il a cliqué « Explique-moi » sur un élément. Le tuteur dit « je t'explique au tableau », mais il **n'explique qu'à l'oral**. L'explication orale est bonne.
2. **Le retour au programme est trop brusque** : on revient à l'endroit où on en était sans transition.
3. Il a posé une question. Le tuteur a répondu, puis **lui a posé une question à son tour**, puis **a repris sans lui laisser le temps de répondre**. Une réponse à une question de l'élève ne doit **pas** finir par une question.

## Décision de Redouane
**« Explique-moi » se fait vraiment au tableau** :
- un petit encart (texte court, formule ou petit schéma) **à côté de l'élément** visé, sans recouvrir le reste ;
- la caméra le cadre ;
- en reprenant, l'encart est replié ou estompé, pour ne pas encombrer le tableau.

## À faire
1. **« Explique-moi »** :
   - la mini-étape d'explication contient au moins un élément écrit au tableau. Contrôle déterministe : refus une fois, puis réparation par le code (au minimum la phrase clé écrite dans l'encart) ;
   - la phrase « je t'explique au tableau » n'est dite que si quelque chose est écrit ;
   - un encart est placé à côté de l'élément visé par le placement du code (M4/R5), pas par le modèle.
2. **Reprise** : une courte phrase-pont, dite et écrite en sous-titre (« Bon, on reprend : on en était à … »), plus un mouvement de caméra doux (pas de saut) vers l'endroit où on en était, puis une pause d'environ 0,5 s avant de continuer. Utilise des tournures déjà en cache (`voix relances`), pour ne pas ajouter d'appel.
3. **Réponse à une question** :
   - interdire la question finale (consigne, plus contrôle déterministe : la dernière phrase ne se termine pas par « ? ») ;
   - aucun arrêt de type question dans une mini-étape de réponse ;
   - si le modèle en met quand même un, le code le retire.
   - Si un jour une question est posée à l'élève, la leçon attend sa réponse : vérifie qu'aucun chemin ne repart sans l'attendre.

## Prudence
R47 et R48 tournent en parallèle sur `fil.py`, `demandes.py` et la fin de leçon. Fais des changements petits et localisés. Avant de pousser, fusionne `origin/main` (pas de rebase).

## Tests
- Un test par point, plus un cas dans la recette simulée T1 (`api/tests/recette/`, voir `docs/recette/RECETTE_SIMULEE.md`).
- pytest (`-n 2`), tsc, Vitest, puis les e2e touchés, un fichier à la fois.
- CI verte.
- Fin de session selon CLAUDE.md.
