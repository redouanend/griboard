# SV2 — Écoute à l'aveugle : Inworld 1.5 (Max, Mini) et Voxtral TTS contre Speechify

Branche `s-sv2-ecoute`. Lis `docs/ETAT.md` (en-tête seulement). Dans `docs/DECISIONS.md`, lis seulement les lignes « Écoute des leçons entières » (02/12) et « Écoute à l'aveugle après M2 » (14/12) : `grep -n` pour les trouver. Ensuite, regarde comment `/dev/voix` et la commande `cli voix` ont servi aux séries précédentes (S11, SV1 « libres »).

## But
Préparer une **écoute à l'aveugle d'une leçon entière** (`reservoir`, comme le 02/12) entre :
- **Speechify Romain** (référence actuelle) ;
- **Inworld TTS-1.5 Max** et **Inworld TTS-1.5 Mini**, avec la meilleure voix française de chacun ;
- **Voxtral TTS** (Mistral, `voxtral-mini-tts`, 0,016 $ pour 1 000 caractères), avec une voix française prédéfinie, sans clonage.

C'est Redouane qui note, à l'oreille. Ne choisis rien à sa place.

## À faire
1. **Inworld.** L'adaptateur `providers/inworld_tts.py` existe déjà. Ajoute les modèles 1.5 Max et Mini, en vérifiant leurs noms dans la doc d'Inworld, puis les voix françaises dans `api/config/voix.toml`. Les prix (10 $ et 5 $ le million de caractères) sont à vérifier dans la doc et à noter.
2. **Voxtral TTS.** Ajoute un fournisseur `mistral` à la voix (`providers/mistral_tts.py`), qui passe par le module d'adaptation comme les autres : limites, délai, relances 429/5xx. Il prend la clé `MISTRAL_API_KEY`, qui existe déjà pour le micro. Les mots horodatés existent-ils ? Sinon, prends le même repli que pour Gemini (temps des mots estimés) et note-le.
3. **Série d'écoute « lecon-2 ».** Mêmes règles que les séries précédentes : échantillons codés, coût affiché après « Révéler », note « naturel » sur 5, plus « clarté » et « maths bien lues ».
   - Le texte est le même pour toutes les voix : les phrases dites de `reservoir`.
   - Une commande CLI fabrique les fichiers, avec un `--budget` à 1 $.
   - Mesure pour chaque voix le temps avant le premier son et le coût par minute de parole.
4. **Documentation.**
   - `ACTIONS_REDOUANE.md` : la commande à lancer, avec les clés `INWORLD_API_KEY` et `MISTRAL_API_KEY` (le crédit Mistral est à ajouter : la clé répondait 402 le 12/12), puis l'adresse de la page d'écoute.
   - `.env.example` : à jour.

## Tests (simulés, aucun appel réel)
- L'adaptateur Voxtral (requête, erreurs, relances), avec un transport simulé.
- La sélection des voix Inworld 1.5.
- La série « lecon-2 » est listée sur `/dev/voix`.

Puis lance `pytest -q -x -n 4`, `ruff` et `tsc`, et les e2e `voix` (un fichier). CI verte. Fin de session selon CLAUDE.md.
