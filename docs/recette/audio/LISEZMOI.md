# Enregistrements du test « entendre » (Q1)

Ce dossier sert à vérifier que **ce que tu dis au micro arrive juste** jusqu'à la décision : la transcription, puis l'ordre direct ou la phrase envoyée au tuteur.

## Ce qu'il faut enregistrer

- Les phrases sont dans `PHRASES.md` (40 phrases, numérotées `01` à `40`) ; chacune est aussi dans le corpus `api/app/generation/corpus_oral.json` (champ `audio`), avec le résultat attendu.
- Enregistre **30 à 50 phrases** : les 40 de `PHRASES.md` suffisent. Pour en ajouter, prends une phrase du corpus, donne-lui le numéro suivant dans `PHRASES.md` et le même numéro dans le champ `audio` du corpus (demande-le à une session si besoin).
- Un fichier **`.wav` par phrase**, nommé par son numéro : `01.wav`, `02.wav`… ; **mono, 16 bits**, 16 kHz ou 48 kHz ; environ **1 s de silence avant et après**.
- Dis la phrase **naturellement**, comme pendant une leçon (avec les « euh » écrits, sans lire mot à mot).
- Un sous-dossier par série : `redouane-pc/` (micro du PC), `redouane-casque/`, `redouane-tel/`, `redouane-bruit/` (musique douce ou rue derrière). Varie le matériel d'une série à l'autre.

Avec Audacity : Projet → Fréquence 16000 Hz, piste mono ; enregistrer ; Fichier → Exporter → WAV, « PCM signé 16 bits ».

## Voix de tiers

- **Ta voix seulement**, sauf accord écrit de la personne ; dans ce cas, ajoute son prénom au nom du fichier (`01-sami.wav`) et range-la dans son propre sous-dossier.
- **Aucune voix n'est commitée** : `docs/recette/audio/**/*.wav` est ignoré par git (`.gitignore`). Ne force jamais l'ajout (`git add -f`) ; ne mets pas ces fichiers dans un drive partagé ni dans un ticket.
- `transcriptions.json` (écrit par `--reel`) contient le texte reconnu, pas la voix : il peut rester local lui aussi.

## Vérifier les fichiers (gratuit, sans réseau)

Dans PowerShell, depuis `api` :

```powershell
uv run python -m app.generation.audio_oral ..\docs\recette\audio\redouane-pc
```

Pour chaque fichier : durée, durée de parole, silence avant et après, nombre de syllabes de la phrase. À la fin, la **corrélation durée / syllabes** avec un décalage de −2 à +2 : si le meilleur accord n'est pas à 0, un fichier a été sauté ou mal numéroté (« Alignement … DOUTEUX »).

Série `redouane-pc` (11/12) : 40 fichiers, alignement **cohérent** (0,66 sans décalage, 0,32 au mieux ailleurs), aucun fichier en erreur.

## Transcrire pour de vrai (payant : ≈ 0,01 $ pour 40 fichiers)

```powershell
uv run python -m app.generation.audio_oral ..\docs\recette\audio\redouane-pc --reel
```

Avec `STT_PROVIDER=mistral` et `MISTRAL_API_KEY` dans le `.env` : chaque fichier passe par Voxtral (module d'adaptation de la reconnaissance vocale). Le script écrit `transcriptions.json` dans le dossier et affiche, par fichier, le **taux d'erreur de mots** (TEM) et si l'**ordre direct survit** (le même ordre lu dans la transcription que dans la phrase), puis le TEM moyen, les ordres qui survivent et les ordres à tort.

## Rejouer dans Chrome (e2e, hors du jeu court)

Le test `web/e2e/oral-audio.spec.ts` lance un Chrome visible par fichier, avec un **faux micro** qui joue le `.wav` (`--use-fake-device-for-media-stream --use-file-for-fake-audio-capture`) :

1. Il vérifie d'abord la **reconnaissance du navigateur** avec ce faux micro : **elle ne marche pas** (Chrome répond `audio-capture` : sa reconnaissance ne lit pas le faux périphérique ; noté dans `web/e2e/.results/oral-audio/navigateur.txt`).
2. La page `/dev/micro` passe donc par l'**enregistrement** (comme Firefox ou Brave) : la voix est détectée sur le vrai niveau du son, la fin de parole sur le vrai silence, l'enregistrement est envoyé à un **Voxtral simulé** qui rend `transcriptions.json` s'il existe (sinon la phrase elle-même : TEM 0, seule la chaîne est mesurée).
3. Rapport : `web/e2e/.results/oral-audio/rapport.md` (TEM, durée enregistrée, ordre attendu / lu).

```powershell
cd web
npm run build
$env:PW_CHANNEL="chrome"; $env:PW_PROD="1"; npx playwright test e2e/oral-audio.spec.ts
```

`AUDIO_DIR` change de dossier (`$env:AUDIO_DIR="docs/recette/audio/redouane-casque"`), `AUDIO_MAX` limite le nombre de fichiers. Sans enregistrement, le test est sauté (c'est le cas dans la CI).
