# Reconnaissance vocale en flux : étude (F1, 11/12/2026)

**Étude seulement, aucun branchement.** Aujourd'hui, Griboard écoute l'élève avec la reconnaissance du navigateur (Chrome, Edge) et, à défaut, enregistre puis transcrit par Voxtral (en lot, après la fin de la phrase). Ahaboard ouvre une connexion de reconnaissance en flux (Soniox) directement depuis le navigateur, micro ouvert pendant toute la leçon (`docs/recherche/ahaboard-1112.md`, « Comment ils obtiennent leur fluidité »).

Ce qu'on attend d'un service en flux :
- la **même qualité sur tous les navigateurs** (Firefox, Brave et Safari n'ont pas de reconnaissance utilisable) ;
- un **texte provisoire tout de suite** (les réponses préparées pendant que l'élève parle, S13v, et la fin de parole détectée plus tôt) ;
- un **français juste** sur des phrases courtes et des termes de maths (« dérivée », « x au carré ») ;
- des **données en Europe** (RGPD), sans entraînement sur la voix des élèves.

## Comparatif

Prix publics relevés le 10 et 11/12/2026 sur les pages officielles (en dollars sauf Gladia). « Minute » = minute d'audio envoyée, sauf mention contraire.

| Service | Prix en flux | ≈ par minute | Délai annoncé | Français | Données en UE, RGPD |
|---|---|---|---|---|---|
| **Soniox** (STT v5/v6 temps réel) | 0,12 $ / heure | **0,002 $** | « faible latence » (pas de chiffre sur la page des prix) | oui (60+ langues ; utilisé par ahaboard) | page « Data residency » dans leur doc et offre « sovereign cloud » (nov. 2025) : **région UE à confirmer** sur notre compte |
| **Deepgram** Nova-3 multilingue | 0,0058 $ / min (prix promo ; 0,0092 $ hors promo), 0,0050 $ en Growth | 0,006 $ | Nova-3 et Flux faits pour les agents vocaux | oui (multilingue) | point d'accès UE dédié `api.eu.deepgram.com` |
| **Gladia** Solaria-3 | 0,35 € / heure (0 à 100 h par mois), jusqu'à 0,24 € au-delà de 10 000 h ; 50 € offerts | 0,006 € | pas de chiffre sur la page des prix | oui (entreprise française) | RGPD inclus ; données « globales ou régionalisées » en self-serve ; **entraînement activé par défaut** en gratuit et self-serve (à désactiver), zéro rétention en Pro seulement |
| **Voxtral Realtime** (Mistral) | 0,006 $ / min | 0,006 $ | réglable **sous 200 ms** ; à 480 ms, 1 à 2 % de TEM en plus seulement | oui (13 langues) | entreprise française ; poids ouverts **Apache 2.0** (≈ 4 B paramètres) : hébergeable chez nous, en UE |
| **AssemblyAI** STT-3.7 Realtime | 0,30 $ / heure **de session** (Universal-Streaming 0,15 $/h, remplacé) | 0,005 $ | fait pour les agents vocaux | français confirmé seulement pour le mode médical sur la page des prix | point d'accès UE `streaming.eu.assemblyai.com`, même prix |

**Attention au mode de facturation.** AssemblyAI compte la **durée de la session**, silences compris : un micro ouvert pendant toute la leçon paie aussi les silences. Les autres comptent l'audio envoyé : si le navigateur n'envoie que quand l'élève parle (détection de voix locale), le coût baisse d'autant.

## Coût par leçon

Une leçon de 20 minutes :

| Micro | Soniox | Deepgram | Gladia | Voxtral RT | AssemblyAI |
|---|---|---|---|---|---|
| Ouvert toute la leçon (comme ahaboard) | 0,04 $ | 0,12 $ | 0,12 € | 0,12 $ | 0,10 $ |
| Seulement quand l'élève parle (≈ 2 min) | 0,004 $ | 0,012 $ | 0,012 € | 0,012 $ | 0,10 $ si la session reste ouverte |

À comparer au coût d'une leçon (texte et voix, plusieurs dizaines de centimes) : même micro ouvert, Soniox reste négligeable ; les autres restent faibles si on n'envoie que la parole.

## Qualité en français et délai

Aucune page de prix ne donne de mesure indépendante en français. Les chiffres publiés sont ceux des fournisseurs (Soniox compare Soniox à chacun sur le français, Mistral publie ses TEM). **Il faut mesurer nous-mêmes** : le corpus de Q1 a 40 enregistrements réels (`docs/recette/audio/`, phrases de leçon, ordres, pièges) avec leur texte attendu ; `app.generation.audio_oral --reel` calcule déjà le TEM et les ordres qui survivent pour Voxtral en lot. Le même script, branché sur chaque service en flux, donnerait le TEM, le délai du texte provisoire et du texte définitif, et les ordres directs reconnus.

## Branchement (pour plus tard)

Comme ahaboard, le navigateur ouvre la connexion lui-même (WebSocket) avec un **jeton temporaire** donné par notre API (jamais la clé du service dans la page). L'adaptateur unique de reconnaissance (`app/providers/stt.py`) donnerait ce jeton et compterait les secondes (le plafond `TRANSCRIPTIONS_MAX` et le coût de `/cout` existent déjà). La reconnaissance du navigateur resterait le secours gratuit.

## Recommandation

1. **Soniox d'abord**, pour un essai : le moins cher de loin (0,12 $ par heure, micro ouvert compris), le texte provisoire en continu, et c'est le choix d'ahaboard, dont la fluidité orale est la cible. Avant tout branchement : **confirmer la région UE** et l'absence d'entraînement sur nos données (contrat ou DPA).
2. **Voxtral Realtime en second**, et en solution de repli européenne : français, données en UE, poids ouverts (on pourra l'héberger nous-mêmes si le volume monte), délai réglable. Il est 3 fois plus cher que Soniox au prix public.
3. **Pas Gladia** sans désactiver l'entraînement (activé par défaut hors offre Pro) ; **pas AssemblyAI** avec un micro ouvert toute la leçon (session facturée, français à vérifier).
4. **Session d'essai à créer** (par exemple « STT1 ») : jeton temporaire, WebSocket depuis le navigateur pour Soniox et Voxtral Realtime, les 40 enregistrements de Q1 rejoués, puis TEM, délais et coût dans un rapport ; Redouane choisit ensuite.

## Sources

- Soniox, prix : https://soniox.com/pricing ; résidence des données : https://soniox.com/docs/stt/data-residency ; « sovereign cloud » : https://soniox.com/blog/2025-11-19-sovereign-cloud
- Deepgram, prix : https://deepgram.com/pricing
- Gladia, prix : https://www.gladia.io/pricing
- Mistral, Voxtral Transcribe 2 et Voxtral Realtime : https://mistral.ai/news/voxtral-transcribe-2
- AssemblyAI, prix : https://www.assemblyai.com/pricing
