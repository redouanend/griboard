# Session SV1 — Voix open source : Pocket TTS (Kyutai) et Qwen3-TTS à l'écoute, face à Speechify

**Bloc E (voix).** Branche : `sv1-voix-libres` (partir de `main` à jour, après la fusion de S13z2). Budget : moins de 140k tokens. **Aucune dépense** dans les tests. Points **dans l'ordre** ; s'arrêter proprement si le budget manque, et noter le reste dans `docs/ETAT.md`. **Ne pas grossir** : ce prompt est la liste complète.

## Contexte
Aujourd'hui, la voix des tuteurs, c'est Speechify Simba 3.5 (≈ 0,022 $ par minute de parole). Deux modèles open source parlent français et n'ont jamais été écoutés (décision du 07/12/2026) :
- **Pocket TTS** (Kyutai) : tourne sur le processeur, sans GPU ; ≈ 300 millions de paramètres pour le français ; premier son en ≈ 200 ms ; clonage de voix. Poids sous CC-BY 4.0. **La licence de chaque voix est à vérifier** : une voix française serait réservée à un usage non commercial.
- **Qwen3-TTS** (Alibaba) : Apache-2.0, 0,6 et 1,7 milliard de paramètres, 10 langues dont le français ; demande un GPU.

But : savoir à l'oreille si l'un des deux peut remplacer Speechify, pour un coût de voix proche de 0 et sans fournisseur qui reçoit des données d'élèves.

## À faire
1. **Vérifier les faits**, avec les sources officielles et la date de lecture, dans `docs/recherche/voix-libres.md` :
   - licences (code, poids, **chaque voix fournie**) et usage commercial ;
   - voix françaises disponibles ;
   - temps de chaque mot (pour le karaoké) : fourni ou non ; sinon, comment l'obtenir (alignement local) ;
   - vitesse sur CPU, mémoire, latence du premier son ;
   - pour Qwen3-TTS, coût d'un GPU dans l'UE par minute de parole (ordre de grandeur).
2. **Adaptateur `pocket`** dans le module unique de la voix (`api/app/providers/`), choisi par configuration comme les autres. Il est désactivé par défaut, en dépendance **optionnelle** (`uv sync --extra voix-libres`), pour ne pas alourdir l'API ni la CI. Il donne le son et des temps de mots (natifs, sinon estimés, en le disant). Tests avec le modèle simulé.
3. **Échantillons** dans `/dev/voix`, nouvelle série « libres », écoutée à l'aveugle :
   - les mêmes phrases que la série actuelle des tuteurs, plus 3 phrases difficiles : une formule (« U indice p moins 3x au carré »), des termes anglais (« le gradient descent et le learning rate »), une phrase longue de cours ;
   - les voix : 2 voix Pocket TTS françaises (dont la licence permet l'usage commercial), et Speechify Léa et Romain comme référence ;
   - **Qwen3-TTS** : la commande pour produire les échantillons sur une machine avec GPU, sans l'exécuter ici. Si la session n'a pas de GPU, une section « Après SV1 » explique à Redouane comment générer les mêmes phrases sur la démo en ligne de Qwen et déposer les fichiers dans `docs/recette/voix/libres/` ; la série les prend alors automatiquement.
4. **Commande** `cli voix libres` : génère la série Pocket TTS sur le PC (gratuit), avec le temps de calcul par seconde de son. Le coût affiché est 0 $ (calcul local).

## À lire
- `CLAUDE.md` (déjà chargé), `docs/ETAT.md`.
- Par grep : l'adaptateur Speechify (`speechify_tts.py`), `voices.py`, `api/config/voix.toml`, la page `/dev/voix` et la commande `cli voix gribou` (pour la même forme).

## Fin
- Ajouter à `ACTIONS_REDOUANE.md` une section « Après SV1 » :
  - `uv sync --extra voix-libres`, puis `uv run python -m app.scenario.cli voix libres` (gratuit, quelques minutes de CPU) ;
  - l'écoute à l'aveugle sur `/dev/voix`, série « libres », puis « Révéler » ;
  - Qwen3-TTS par la démo en ligne si pas de GPU.
- Tests unitaires, Vitest, Playwright de `/dev/voix` seulement. CI verte, sans le modèle téléchargé.

**Hors périmètre** : changer la voix des leçons (décision après l'écoute), Gribou, S13k, R1, S14.

## Fin de session
Comme dans `CLAUDE.md` : `docs/ETAT.md` (prochaine session : réglages après l'essai de Redouane, puis S13k), entrée dans `docs/JOURNAL.md`, résumé final au format fixe.
