# Session SV1b — Estelle en voix de secours

Branche : `sv1b-estelle` (partir de `main` à jour). Budget : moins de 80k tokens. **Aucune dépense** dans les tests. **Ne pas grossir** : 3 points, rien d'autre.

## Contexte
Écoute à l'aveugle de SV1 (08/12, `docs/DECISIONS.md`, « Voix libres après SV1 ») : Speechify 5/5, Pocket Estelle 4/5, voix clonée 2,8/5. Décision : **Speechify reste la voix des leçons**, **Estelle devient la voix de secours gratuite**, la voix clonée est retirée. Retour de Redouane : Estelle « pas assez forte » (volume plus bas que Speechify). Détails techniques : `docs/ETAT.md`, « Reste de SV1 ».

## À faire
1. **Retirer la voix clonée** : `[voix.pocket-cml-fr]` hors de `api/config/voix.toml`, et toute mention dans le code, la série « libres », les tests et `ACTIONS_REDOUANE.md` (garder une ligne d'histoire dans `docs/recherche/voix-libres.md` : retirée le 08/12, note basse et conditions de Kyutai sur le clonage).
2. **Volume d'Estelle** : dans `api/app/providers/pocket_tts.py`, normaliser le niveau du son avant l'encodage WAV (par exemple gain vers une valeur efficace (RMS) cible, crête bornée pour ne jamais saturer), réglable par configuration (`POCKET_TTS_NIVEAU_DB` ou équivalent, valeur par défaut proche du niveau de Speechify ; dire dans le résumé comment elle a été choisie : mesure sur les échantillons de `docs/recette/voix/audio/` s'ils sont dans le dépôt, sinon estimation). Tests unitaires sur des échantillons synthétiques (son faible remonté, son fort jamais saturé, silence laissé à zéro).
3. **Estelle en secours** : quand la voix d'une phrase échoue chez Speechify (erreur après les nouvelles tentatives du limiteur, ou délai dépassé), la phrase est refaite avec `pocket-estelle` **si** la dépendance `voix-libres` est installée et si le réglage le permet (`VOIX_SECOURS=pocket-estelle` dans `.env.example`, vide = pas de secours, comportement actuel). Le secours passe par le même adaptateur et le même limiteur, ne change jamais la voix par défaut ni le tuteur choisi, et il est noté dans le journal (sans le texte). Si Pocket n'est pas installé : pas d'erreur de plus, comportement actuel. Tests avec des fournisseurs simulés (Speechify en échec → secours appelé ; secours vide → erreur d'avant ; Pocket absent → erreur d'avant).

## Hors périmètre
Changer la voix par défaut, le plan gratuit, l'alignement des mots (faster-whisper), l'image Docker avec PyTorch.

## Fin de session
Comme dans `CLAUDE.md` : `docs/ETAT.md` (« SV1b faite » en tête ; prochaine session : S13k), entrée dans `docs/JOURNAL.md`, section « Après SV1b » dans `docs/ACTIONS_REDOUANE.md` (réécouter Estelle à `/dev/voix` après `uv sync --extra voix-libres` et `cli voix libres`, comparer le volume), résumé final au format fixe. CI verte.
