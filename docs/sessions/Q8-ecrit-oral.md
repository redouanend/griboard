# Q8 — Ce qui est écrit suit ce qui est dit, numérotation des titres

Branche `s-q8-ecrit-oral`. Lis `docs/ETAT.md` (en-tête) et `docs/DECISIONS.md` (dernières lignes du 14/12). Exemple : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-m2/visuel-cone.scenario.json`.

**Session parallèle.** M3, Q9 et Q10 tournent en même temps et touchent aussi `fil.py` et `prompts.py`. Mets ta logique dans un module à toi et tes consignes dans un bloc de prompt séparé ; dans `fil.py`, ne fais que de petits branchements. Un refus passe par le mécanisme existant (comme `vars_unused`) : une seule réécriture par étape, même si plusieurs contrôles refusent.

## À faire
1. **Concordance entre l'écrit et l'oral** (décision de Redouane : refus, une réécriture). Un contrôle existe déjà comme simple avertissement : `ecrit_oral`, avec le message « step writes off its speech in beat(s) ». Trouve-le.
   - **Règle** : dans un même temps (beat), ce qui est écrit au tableau (texte, formule, étiquette) doit être annoncé par la phrase dite. Le sens doit être le même, pas forcément les mots : par exemple « r égale h sur deux » pour $r = \frac{h}{2}$.
   - **À l'inverse**, une phrase qui annonce un résultat (« le volume vaut pi sur douze h cube ») le montre au tableau dans le même temps, ou dans le suivant au plus tard.
   - Passe le contrôle en **refus avec un message précis** (quel temps, quelle écriture, quoi dire), puis une reprise ; si elle échoue aussi, seulement un signal.
   - Avant de serrer, mesure le taux de faux refus sur les scénarios archivés (`archives/`, haiku-m2, q5) et sur les exemples faits main. Les exemples ne doivent jamais être refusés. Donne les chiffres dans ETAT.
2. **Numérotation des titres.** Le cône écrit « 5. Conclusion et vérification » alors que c'est l'étape 7 du plan. Le numéro écrit doit correspondre à celui du plan, ou bien on n'écrit plus de numéro : choisis la solution la plus simple et justifie-la.

## Tests
Tous simulés. Écrit non annoncé → refus ; même sens avec d'autres mots → passe ; exemples faits main → aucun refus ; numérotation.

Puis `pytest -q -x -n 4`, `ruff`, `tsc`, et un e2e de leçon (`lecon-cone`). CI verte. Fin de session selon CLAUDE.md.
