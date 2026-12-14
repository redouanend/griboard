# SV4 — Gemini Flash-Lite TTS, avec consignes de ton, dans l'écoute « tuteurs-inworld »

Branche `s-sv4-gemini-lite`. Lis `docs/ETAT.md` (en-tête, entrées SV2 et SV3), `api/config/voix.toml` (voix `gemini-flash-*`) et `api/app/providers/gemini_tts.py`.

## Contexte (14/12 20 h)
Redouane a essayé Koro AI (« Il était une fois »). Leurs voix sont très naturelles, et leurs réactions drôles (« oh mon Dieu », « dis-moi que tu blagues »). Leurs épisodes sont des fichiers `…_flash-lite_….wav`, donc probablement **Gemini Flash-Lite TTS** (Gemini 3.8 Flash-Lite TTS en préversion : 6 $ par million de jetons audio jusqu'au 31/12/2026, puis 12 $). Ils sont générés à l'avance : le délai ne compte pas pour eux. Pour nous, si. Le 02/12, Gemini Flash (Charon) avait eu 5/5, mais avec environ 5 s par phrase et sans mots horodatés.

## À faire
1. **Ajoute Gemini Flash-Lite TTS** dans `voix.toml` : vérifie le nom exact du modèle dans la doc Google, puis prends 2 voix d'homme et 2 voix de femme (par exemple Charon, Puck, Zephyr, Kore ; choisis d'après la doc), au prix de la doc, en notant le changement de prix du 1er janvier.
2. **Consigne de ton** : Gemini TTS accepte une consigne en langage naturel. Ajoute dans la configuration de la voix un style par défaut, du genre « tuteur chaleureux et vivant, qui explique clairement ». Ajoute aussi la possibilité, pour une phrase donnée, d'une consigne d'émotion (étonné, amusé, encourageant). Cette consigne passe par le module d'adaptation (adapter) sans changer son interface pour les autres fournisseurs.
3. **Série d'écoute** : ajoute ces voix à la série « tuteurs-inworld » (mêmes 6 phrases), ou crée une série « tuteurs-2 » qui contient aussi deux réactions d'erreur jouées avec émotion. Écris des réactions **originales** (ne copie pas celles de Koro), par exemple « Oh là là… attends, tu es sûr de toi ? » et « Presque ! Mais regarde bien ce signe ». Le coût total reste sous 0,30 $.
4. **Mesure** pour chaque voix : le premier son (sans flux), l'attente médiane d'une phrase, le coût par minute. Regarde si l'API Gemini Flash-Lite TTS donne les temps des mots ; sinon, note le repli déjà utilisé (temps des mots estimés).
5. Mets `ACTIONS_REDOUANE.md` à jour avec la commande d'écoute (clé Google déjà en place pour Gribou ; vérifie le nom de la variable).

## Tests (simulés, aucun appel réel)
Sélection des voix, consigne de ton passée à la requête, série listée sur `/dev/voix`, coût au bon prix.

Puis `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc`, et l'e2e `voix`. La CI doit être verte. Fin de session selon CLAUDE.md.
