# Q9 — Niveau toujours donné, rappels des notions au niveau de l'élève, intuition, « À retenir »

Branche `s-q9-niveau`. Lis `docs/ETAT.md` (en-tête, entrées Q5 et Q7) et `docs/DECISIONS.md` (dernières lignes du 14/12). Exemple : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-m2/visuel-cone.scenario.json`.

**Session parallèle.** M3, Q8 et Q10 tournent en même temps et touchent aussi `fil.py` et `prompts.py`. Mets ta logique dans un module à toi et tes consignes dans un bloc de prompt séparé ; dans `fil.py`, ne fais que de petits branchements. Un refus passe par le mécanisme existant : une seule réécriture par étape.

## À faire
1. **Niveau toujours donné.** Dans le banc Haiku d'après M2, la synthèse dit « niveau trouvé : – (non donné) » pour 5 leçons sur 5. Trouve pourquoi (en-tête au fil ? champ `niveau` perdu ?) et corrige : l'en-tête doit toujours porter le niveau, celui de l'élève s'il est connu, sinon celui que le modèle déduit.
2. **Rappels des notions dans un exercice** (décision de Redouane : courts).
   - Avant d'utiliser un outil qui risque de ne pas être acquis à ce niveau (volume du cône, dérivée de h³, dérivée composée…), le tuteur le rappelle **en une phrase dite et une ligne écrite**, au niveau de l'élève, au moment où il sert.
   - Le choix de ce qui mérite un rappel est laissé au modèle, d'après le niveau : pas de liste en dur. Donne des exemples dans le prompt.
   - Pas de rappel pour ce qui est évident au niveau donné.
3. **Intuition.** Avant la conclusion d'un exercice, une phrase dit **pourquoi** le résultat a ce sens. Exemple du cône : l'eau monte de moins en moins vite parce que la surface s'élargit en haut.
4. **« À retenir ».** La dernière étape d'un exercice écrit en 1 à 3 lignes la **méthode générale**, réutilisable sur un autre énoncé. Exemple pour les vitesses liées : relier les grandeurs, dériver par rapport au temps, remplacer à l'instant voulu.
   - Regarde ce qui existe déjà pour les notions (Q7) pour ne pas faire doublon.
   - Un contrôle léger peut refuser une dernière étape d'exercice sans « À retenir ».

## Tests
Tous simulés. Niveau dans l'en-tête ; prompt avec les consignes de rappel, d'intuition et d'« À retenir » ; refus d'une fin d'exercice sans « À retenir » si tu l'ajoutes. Exemples faits main inchangés, ou adaptés si un contrôle les vise : justifie-le.

Puis `pytest -q -x -n 4`, `ruff`, `tsc`, et un e2e de leçon (`lecon-cone`). CI verte. Fin de session selon CLAUDE.md.
