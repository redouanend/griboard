# Q10 — Tournures variées, erreurs typiques crédibles

Branche `s-q10-tournures`. Lis `docs/ETAT.md` (en-tête, entrée Q5) et `docs/DECISIONS.md` (dernières lignes du 14/12). Exemples : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-m2/*.scenario.json`.

**Session parallèle.** M3, Q8 et Q9 tournent en même temps et touchent aussi `fil.py` et `prompts.py`. Mets ta logique dans un module à toi et tes consignes dans un bloc de prompt séparé ; dans `fil.py`, ne fais que de petits branchements. Un refus passe par le mécanisme existant : une seule réécriture par étape.

## Constat (cône Haiku, 7 étapes)
- « On pourrait penser… Mais… » ouvre les 5 solutions.
- « Du premier coup, c'est ça » revient 3 fois.
- Les transitions suivent toutes le même moule : « Maintenant qu'on a X, voyons Y ».
- Une erreur typique est inventée et pas crédible : « dh/dt = 1/h² = 0,25 ».

## À faire
1. **Tournures variées sur toute la leçon.**
   - Le code connaît les phrases déjà dites (étapes précédentes, et réactions en cache comme « Du premier coup ! »).
   - Donne au modèle, à chaque étape, les ouvertures déjà employées, et demande-lui d'en changer.
   - Ajoute un **contrôle par le code** : une même ouverture (les 3 à 4 premiers mots, normalisés) répétée plus de 2 fois dans la leçon donne un refus, avec la liste des ouvertures déjà prises.
   - Les phrases fixes du code (réactions en cache, transitions `transition` et `prepare_reponse`) doivent elles aussi tourner : plusieurs variantes, sans répéter la même deux fois de suite.
2. **Erreurs typiques crédibles.** Une erreur montrée et barrée doit être une erreur que fait vraiment un élève de ce niveau : signe, oubli d'un facteur, mauvaise formule, confusion de grandeur. Pas un calcul inventé.
   - Ajoute la consigne au prompt, avec 2 ou 3 exemples par domaine.
   - Un contrôle par le code n'est pas exigé : c'est difficile à vérifier sans faux refus. Note ce que tu choisis.
   - Varie aussi la façon d'amener l'erreur. Les erreurs ne s'annoncent pas toujours par « On pourrait penser ».

## Tests
Tous simulés. Répétitions → refus avec la liste ; variantes des phrases fixes sans répétition consécutive ; prompt. Exemples faits main : aucun refus.

Puis `pytest -q -x -n 4`, `ruff`, `tsc`, et un e2e de leçon (`lecon-cone`). CI verte. Fin de session selon CLAUDE.md.
