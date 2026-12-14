# SV5 — Gemini Flash-Lite TTS en flux : mesurer le vrai premier son, puis préparer la bascule des tuteurs

Branche `s-sv5-gemini-flux`. Lis `docs/ETAT.md` (en-tête, entrées SV3 et SV4), `api/app/providers/gemini_tts.py`, `api/config/voix.toml` (voix `gemini-lite-tuteur-*`) et `api/config/tuteurs.toml`.

## Contexte (écoute « tuteurs-2 » du 14/12 20 h 55)
- Toutes les voix **Gemini** ont 5/5 (naturel, clarté, réactions vivantes), femmes comprises : Flash Charon, et Flash-Lite Charon, Puck, Sulafat et Zephyr. Les voix **Inworld** ont 4/5 au mieux, et Mercedes en TTS-2 Flash a 1,7.
- Mais le premier son de Gemini, **mesuré sans flux**, prend 3,6 à 6 s (réaction courte : 3,6 à 3,9 s).
- **Décision de Redouane :**
  - **Gemini si le flux fait passer le premier son sous ≈ 1,5 s.**
  - Sinon : **Inworld ou Speechify, selon les coûts.**
  - Répartition si c'est Gemini : **Léa → Zephyr, Hugo → Puck, Inès → Sulafat, Samuel → Charon** (toutes en Flash-Lite, avec le ton de tuteur de SV4).

## À faire
1. **Flux.** Vérifie dans la doc Google si Gemini 3.8 Flash-Lite TTS sait envoyer le son en flux (`streamGenerateContent`, ou API Live). Si oui, branche-le dans `gemini_tts.py`, toujours par le module d'adaptation, avec les limites et les reprises qui existent. Le lecteur doit pouvoir jouer les premiers morceaux pendant que la suite arrive : regarde comment c'est déjà fait pour un autre fournisseur, s'il y en a un.
2. **Mesure.** Ajoute à `cli voix ecoute` (ou à une commande `voix latence`) une mesure du **premier morceau reçu**, en plus de l'appel entier, pour les 5 voix Gemini et, pour comparer, Inworld 1.5 Mini et Speechify (s'il a du crédit ; sinon, on le saute). Elle porte sur 4 phrases d'étape et 4 réactions courtes, pour un coût de moins de 0,10 $. Les résultats vont dans `couts.md`, dans un tableau « Premier son en flux ».
3. **Bascule prête, sans la faire :**
   - Ajoute dans `tuteurs.toml` une ligne `voix_gemini` par tuteur, avec la répartition ci-dessus, et `VOIX_TUTEURS=gemini` pour les activer, comme `inworld` (SV3).
   - L'émotion de SV4 (`TTSRequest.emotion`) doit passer aussi pour les tuteurs Gemini.
   - Les mots horodatés sont estimés, comme pour Gribou.
   - Le cache des relances et du Bonjour fonctionne avec ces voix : `cli voix relances --jeu gemini --estimer` donne le coût.
4. **Règle de décision écrite dans ETAT, avec les chiffres mesurés.** Gemini si le premier son médian **en flux** est ≤ 1,5 s, avec un maximum raisonnable. Sinon, on compare le coût par minute d'Inworld 1.5 Mini et de Speechify, en notant qu'Inworld n'a pas de voix de femme française. Ne bascule pas toi-même : c'est Redouane qui lance la mesure réelle.
5. **`ACTIONS_REDOUANE.md`** : la commande de mesure, puis, selon le résultat, les variables `.env` à changer et la commande des relances.

## Tests (simulés, aucun appel réel)
- Flux simulé : premiers morceaux joués avant la fin.
- Mesure du premier morceau.
- Sélection `VOIX_TUTEURS=gemini`.
- Émotion passée.
- Coût au bon prix, avec le changement du 01/01/2027.

Ensuite : `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc`, et les e2e `voix` et `lecon-cone`. CI verte. Fin de session selon CLAUDE.md.
