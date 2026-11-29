# Diviser par dix le coût du tuteur

*Date de référence : 29/11/2026. Prix en dollars US, relevés entre le 19/04 et le 29/11/2026 selon les sources (date indiquée quand elle diffère). Les coûts « par minute de leçon » sont nos calculs à partir de ces prix, pas des chiffres publiés.*

L'objectif de **0,005 à 0,01 $ par minute de leçon sans voix** est atteignable dès maintenant pour le texte. Il passe par un petit modèle qui écrit le scénario, un validateur (linter) qui rejette les scènes fautives, et un modèle plus fort appelé seulement sur les échecs. Le meilleur candidat est **Claude Haiku 5.5** : il coûte environ **0,0025 $/min** au prix catalogue, soit 20 fois moins que Sonnet 5.5, et il obtient **9 scènes réussies sur 11** dans le seul banc d'essai public de tuteur au tableau, contre 7 sur 11 pour Sonnet 5.5. Avec 5 à 20 % d'escalade vers Sonnet, la partie texte coûte entre **0,005 et 0,012 $/min**. Ce calcul exclut les jetons de réflexion (thinking tokens), qui peuvent le doubler, car Haiku réfléchit même en effort bas. La cible de **0,01 $/min avec voix** est plus dure. La hausse des prix Gemini TTS au 1/1/2027 porte la voix Gemini la moins chère en temps réel à environ **0,018 $/min à elle seule**. La cible ne tient donc que de trois façons : une voix bon marché (Google WaveNet à environ 0,0036 $/min, Kokoro, ou Kyutai auto-hébergé), une bibliothèque de leçons pré-générées en batch dont la voix est rejouée à de nombreux élèves, ou les deux. Pour un public de mineurs de 15 ans et plus, il faut exclure les API propriétaires des labos chinois (DeepSeek stocke les données en Chine et peut entraîner dessus) et tous les paliers gratuits qui entraînent sur les données. Tout cela reste à confirmer par nos propres tests en S08 (modèles) et S11 (voix). Les classements publics ne mesurent ni notre schéma JSON, ni le français, ni la géométrie de nos scènes.

## Un tableau de bord à 0,05 $/min et ce qui le compose

La référence se reproduit avec une formule simple. Par minute de leçon, on compte 3 500 jetons de sortie, 2 000 jetons d'entrée hors cache et 6 000 jetons lus depuis le cache (cache read), le tout × 1,25 pour une reprise (retry) sur quatre. Avec Sonnet 5.5 à 2 $ en entrée, 10 $ en sortie et 0,10 $ en lecture de cache par million de jetons, on obtient **0,0495 $/min** ([Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing?m=1)).

Trois points structurent toute la suite. D'abord, **la sortie représente 75 à 95 % du coût** pour tous les modèles : c'est le prix de sortie qui décide, et le cache d'invite (prompt caching) compte peu pour les petits modèles. Ensuite, les jetons de réflexion sont facturés comme de la sortie chez Anthropic, Google et OpenAI. Gemini 3.5 Flash a produit **14 403 jetons de sortie pour un prompt de 11 jetons** dans le test SVG de Simon Willison ([Simon Willison](https://simonwillison.net/2026/May/19/gemini-35-flash/)). Enfin, les modèles Claude 4.7 et suivants utilisent un tokenizer qui produit **environ 30 % de jetons en plus** pour le même texte ([Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing?m=1)). Si les 3 500 jetons ont été mesurés sur Sonnet 5.5, ils intègrent déjà cet effet. S'ils viennent d'un autre tokenizer, l'estimation est optimiste.

## Le scénario JSON : Haiku 5.5 en tête, Gemini et OpenAI en appoint

### Options, prix et coût par minute

Le tableau classe les candidats raisonnables pour le scénario. Les prix sont en $ par million de jetons (entrée / lecture de cache / sortie). Le coût par minute suit la formule ci-dessus, sans réflexion. Les fournisseurs exclus pour raison de données sont traités plus bas.

| Modèle | Prix (date, source) | $/min | $/min batch | Qualité attendue | Latence | Données / RGPD | Risques |
|---|---|---|---|---|---|---|---|
| **Claude Haiku 5.5** (≤ 100K jetons de prompt) | 0,10 / 0,01 / 0,50 (29/11, [officiel](https://platform.claude.com/docs/en/about-claude/pricing?m=1)) | **0,0025** | 0,0013 | 9/11 au banc tableau ; indice AA v5 : 36 | 12,9 s avant le premier trait au banc ; 7,2 s avant le premier jeton en effort bas sur AA | Rétention 30 jours, ZDR (zero data retention) possible ; pas d'option UE sur l'API directe, UE via Vertex ou Bedrock à +10 % | Réflexion même en effort bas ; tarif ×5 au-delà de 100K jetons ; refus des classifieurs de sécurité sans repli |
| Gemini 3.1 Flash-Lite | 0,25 / 0,025 / 1,50 (29/11, [officiel](https://ai.google.dev/gemini-api/docs/pricing)) | 0,0074 | 0,0037 | Non testé au banc | Non mesurée ici | Palier payant : pas d'usage pour améliorer les produits ; Vertex UE | Qualité inconnue sur notre tâche |
| Gemini 3.8 Flash | **Prix texte non vérifié** | 0,008 $ **par leçon** au banc | – | 8/11 au banc | **3,4 s** avant le premier trait | Idem Gemini | Points hors des courbes ; prix doublé au 1/1/2027 selon une source secondaire |
| Gemini 3.7 Flash | 0,75 / 0,08 / 3,75, prix de lancement (agrégateur, [Vercel](https://vercel.com/ai-gateway/models/gemini-3.7-flash)) | 0,019, puis **≈ 0,038** si doublé | – | Non testé | 2,1 s avant le premier jeton sur Vertex | Vertex US et UE | Doublement annoncé pour fin 2026 |
| GPT-6 Luna | **Conflit** : 0,10 / 0,01 / 0,50 ou 0,05 / 0,005 / 0,25 ([OpenAI](https://developers.openai.com/api/docs/pricing.md)) | 0,0025 ou 0,0013 | 0,0013 | Indice AA 28 ; hallucinations 77 % contre 40 % pour Haiku | **63 à 65 s** avant le premier jeton en effort max | Résidence des données +10 % ; politique non vérifiée | Latence, faits inexacts |
| GPT-6.1 Terra | 1 / 0,05 / 5 ([OpenAI](https://developers.openai.com/api/docs/pricing.md)) | 0,025 | 0,012 | Indice AA 51 | Non mesurée | Idem OpenAI | Deux fois la cible haute |
| Mistral Large 4 (UE) | 0,70 / 0,07 / 2,10 officiel, contre 1,36 / 4,18 « promo » chez un agrégateur ([Mistral](https://docs.mistral.ai/inference/pricing)) | 0,0115, ou 0,0126 avec le point de terminaison UE | – | 40e au classement SVG ; à peu près au niveau de Luna selon AA | Non mesurée | Entreprise française ; inférence UE à +10 % | Qualité moyenne |
| Mistral Small 4 (UE) | 0,15 / – / 0,60 officiel, contre 0,10 / 0,30 chez un agrégateur | 0,003 à 0,004 | – | **Dernier (82e sur 82)** au classement SVG | 10,3 s en mode raisonnement | Idem Mistral | Trop faible pour le SVG |
| Claude Sonnet 5.5 (référence et escalade) | 2 / 0,10 / 10 ([officiel](https://platform.claude.com/docs/en/about-claude/pricing?m=1)) | 0,0495 | 0,025 | 7/11 au banc ; 9e au classement SVG | **2,8 s**, le départ le plus rapide du banc | Idem Anthropic | Figures qui contredisent le texte selon le banc |

Les scores de qualité ne se valent pas d'une source à l'autre. Haiku 5.5 obtient **36 sur l'indice Artificial Analysis v5** du 27/10/2026 ([Artificial Analysis](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5)), 37 sur le classement en ligne et 43 sur une version plus ancienne relayée par Implicator ([Implicator](https://www.implicator.ai/claude-haiku-5-5-matches-gpt-6-luna-pricing/)). Luna passe de 38 à 28 selon la version. Il faut toujours citer la version de l'indice. Sa date de sortie diffère aussi : 7/10 ou 15/10/2026 selon les sources. Au classement SVG de Rapidata (préférences humaines en aveugle, mis à jour le 29/11/2026), Claude, GPT et Gemini dominent. Le meilleur modèle de famille ouverte est Qwen4 Max (11e, **1 324 Elo contre 1 344 pour Sonnet 5.5**). Les modèles DeepSeek sont classés entre la 43e et la 71e place ([benchmark.ai/svg](https://www.benchmark.ai/svg)). Haiku 5.5 n'apparaît pas dans les rangs relevés par nos notes.

### Le RGPD élimine les modèles ouverts les moins chers

Sur le prix seul, plusieurs modèles ouverts passent sous la cible : DeepSeek V4.1 Flash à environ 0,001–0,006 $/min, GLM 5.3 à environ 0,007 $/min, MiniMax M3 à environ 0,0065 $/min. La plupart tombent pour un public de mineurs. La politique de confidentialité de DeepSeek indique : « we directly collect, process and store your Personal Data in People's Republic of China ». Elle permet d'utiliser les échanges pour « train and improve our technology » ([DeepSeek Privacy Policy](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html)). Les API propriétaires de DeepSeek, Moonshot (Kimi), Z.ai, MiniMax et Alibaba sont donc exclues. Leurs politiques n'ont pas été vérifiées, et la règle du projet exclut le stockage en Chine.

Les poids ouverts peuvent en théorie tourner chez un hébergeur UE avec ZDR, via le routage UE d'OpenRouter (`eu.openrouter.ai`, offre Business) ([OpenRouter Sovereign AI](https://openrouter.ai/docs/guides/features/sovereign-ai)). Mais **DeepSeek V4 et Kimi K3.1 Pro ne sont pas disponibles en routage UE**. GLM 5.3 l'est, via Inceptron (1 / 3,50) ou Mistral (1,54 / 4,84), soit environ 0,025 $/min, ce qui annule l'avantage de prix ([OpenRouter GLM 5.3](https://openrouter.ai/z-ai/glm-5.3)). Les résultats du banc confirment ce choix sur le plan de la qualité. DeepSeek V4.1 Flash, sans réflexion, réussit **4 scènes sur 10**, et **7 appels sur 24 ont produit un tableau vide**.

L'auto-hébergement ne se justifie pas au volume actuel. Un nœud de 8 H100 coûte environ **21 à 36 $/h**, soit l'équivalent de 2 à 3,7 millions de minutes de leçon par mois au prix de l'API ([Spheron](https://www.spheron.network/blog/h100-price-per-hour-2026/)).

## Échanges rapides et lecture de photos : le coût compte peu, la latence beaucoup

Pour les échanges en cours de leçon, on compte environ 3 000 jetons d'entrée, dont 2 700 en cache, et 150 jetons de sortie. Un échange coûte alors environ **0,00013 $ avec Haiku 5.5**, 0,00012 $ avec Gemini 2.5 Flash-Lite (0,10 / 0,40), 0,0003 à 0,0005 $ avec Ministral 3 en 3B ou 8B, et 0,0004 $ avec Gemini 3.1 Flash-Lite ([Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [Mistral pricing](https://docs.mistral.ai/inference/pricing)). À raison d'environ un échange par minute, cela fait **moins de 0,0005 $ par minute de leçon** : le prix ne départage pas les modèles.

La latence, elle, les départage. Sur Artificial Analysis, Haiku 5.5 met **7,19 s en effort bas** avant son premier jeton de réponse ([AA – Haiku 5.5](https://artificialanalysis.ai/models/claude-haiku-5-5)). Les modèles sans réflexion répondent bien plus vite : Llama 4 Scout en 1,12 s, gpt-oss-20b en effort bas en 1,25 s, Ministral 3 en 8B en 2,18 s ([AA leaderboard](https://artificialanalysis.ai/leaderboards/models)). Ces mesures portent sur des tâches de benchmark difficiles. Haiku réfléchit peut-être très peu sur une question courte, mais c'est à mesurer. La qualité en français de ces modèles rapides n'a été mesurée nulle part. Haiku garde l'avantage sur les faits : **40 % d'hallucinations sur AA-Omniscience, contre 77 % pour Luna** ([Implicator](https://www.implicator.ai/claude-haiku-5-5-matches-gpt-6-luna-pricing/)).

Pour les photos et les PDF, deux voies s'offrent à nous. La première est l'OCR spécialisé. Mathpix coûte **0,002 $ par image** et 0,005 $ par page de PDF, ou 0,0015 $ en batch. Ses images sont conservées 30 jours par défaut, 24 h avec l'option de refus ([Mathpix](https://mathpix.com/pricing/api)). Mistral OCR 3 coûte 2 $ pour 1 000 pages ([Mistral](https://docs.mistral.ai/inference/pricing)). Sur les formules imprimées, les modèles ouverts dominent OmniDocBench v1.6 : PaddleOCR-VL-1.6 obtient un CDM formule de **97,5**, contre 95,2 pour Gemini 3 Flash et 89,9 pour la première version de Mistral OCR ([OmniDocBench](https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md)).

La seconde voie est un modèle multimodal, qui lit et structure l'exercice en même temps. Pour une photo, on estime **environ 0,0007 $ avec Haiku 5.5**, en supposant environ 4 000 jetons d'image (hypothèse non vérifiée), et environ 0,013 $ avec Sonnet 5.5. Claude n'est pas classé sur OmniDocBench, et l'écriture manuscrite photographiée au téléphone n'y est pas évaluée à part. À une photo par leçon de dix minutes, ce poste reste inférieur à 0,0002 $/min quelle que soit l'option.

## La voix : la hausse Gemini du 1/1/2027 change le calcul

Les conversions supposent qu'une minute de parole française fait environ 900 caractères, et qu'une minute de leçon contient une minute de parole (hypothèse prudente).

| Option TTS | Prix (source) | $/min 2026 → 2027 | Qualité (Elo AA, sans filtre français) | Latence jusqu'au premier son | Horodatage des mots | Données / risques |
|---|---|---|---|---|---|---|
| Gemini 3.8 Flash TTS | 0,50 $ (texte) / 9 $ (audio) par M de jetons, puis 1 / 18 au 1/1/2027 ([Google](https://cloud.google.com/text-to-speech/pricing)) | 0,0135 → **0,027** | 1 286 (7e) | Non mesurée | **Aucun** | En préversion ; palier gratuit d'AI Studio utilisé par Google, donc exclu |
| Gemini 3.8 Flash TTS en batch | 4,50 $ par M de jetons audio, puis 9 $ ([eesel.ai, source secondaire](https://www.eesel.ai/blog/gemini-3-8-flash-tts-pricing)) | 0,0068 → 0,0135 | 1 286 | Hors ligne | Aucun | Convient à la bibliothèque seulement |
| Gemini 3.8 Flash-Lite TTS | 0,50 / 6, puis 1 / 12 ([Google](https://cloud.google.com/text-to-speech/pricing)) | 0,009 → **0,018** | 1 266 (11e) | Non mesurée | Aucun | Idem |
| Google Cloud WaveNet | 4 $ par M de caractères, 4 M de caractères gratuits par mois ([Google](https://cloud.google.com/text-to-speech/pricing)) | **0,0036** | Non classée, voix plus « synthétique » | Non mesurée | Balises SSML `<mark>` ; retour des timepoints non vérifié | Français non évalué |
| Speechify Simba 3.5 | 10 à 15 $ par M de caractères (prix catalogue depuis le 22/11) ([Digital Applied](https://www.digitalapplied.com/blog/best-text-to-speech-models-september-2026-ranked-priced)) | 0,009 à 0,0135 | 1 298 (5e) | 123 ms (version 3.2) | Non vérifié | Licence et politique de données non vérifiées |
| Inworld TTS-2 Flash | 10,42 $ par M de caractères (prix normalisé AA) | ≈ 0,0094 | 1 217 | 169 ms (TTS-2) | **Oui**, d'après le titre de la documentation | Français non vérifié |
| Murf Falcon 2 | 10 $ par M de caractères | 0,009 | Non relevée | 528 ms | Non vérifié | Non vérifié |
| Kokoro 82M hébergé | 0,62 à 0,65 $ par M de caractères (Apache 2.0) | **≈ 0,0006** | 1 063 (49e) | Non mesurée | Non | Qualité nettement inférieure ; français non vérifié |
| Kyutai TTS 1.6B en_fr, auto-hébergé | Poids sous CC-BY 4.0 ([HF](https://huggingface.co/kyutai/tts-1.6b-en_fr)) | Coût GPU inconnu | Non classé | Streaming, décalage de 1,28 s | Non | Français et anglais ; hébergeable dans l'UE |
| ElevenLabs Flash / v4 Turbo | 0,04 $ par millier de caractères ([ElevenLabs](https://elevenlabs.io/pricing/api)) | ≈ 0,036 | 1 344 (2e, v4 Turbo) | ≈ 75 ms annoncés | Oui, côté STT (Scribe) | 4 à 8 fois la cible |

Le classement TTS d'Artificial Analysis **n'a pas de filtre français** ([AA TTS](https://artificialanalysis.ai/text-to-speech/leaderboard)). Aucune source ne teste la prononciation de termes anglais dans une phrase française. **Gemini TTS ne renvoie aucun horodatage** : un utilisateur parle d'une « known limitation of 3.8 TTS » le 13/11/2026 ([Google AI forum](https://discuss.ai.google.dev/t/feature-request-word-character-timestamps-for-gemini-tts-output-caption-sync/186189)). Comme le texte prononcé est connu d'avance, un alignement forcé (forced alignment) local sur CPU suffit pour le karaoké. C'est notre propre raisonnement, à valider. L'alternative en API est Voxtral Mini Transcribe V2, qui donne l'horodatage de chaque mot pour **0,003 $/min** ([Mistral](https://mistral.ai/news/voxtral-transcribe-2)).

Pour la reconnaissance vocale (STT) des réponses de l'élève, le Web Speech API est gratuit. Mais par défaut, « your audio might be sent to a server-based recognition service » ([MDN](https://developer.mozilla.org/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API)). Pour des mineurs, il faut donc imposer `processLocally = true` (pack de langue d'environ 60 Mo, avec consentement) ou passer par un serveur couvert par un accord de traitement des données (DPA). Firefox 161 livrera une reconnaissance strictement locale sur desktop ([Mozilla](https://groups.google.com/a/mozilla.org/g/dev-platform/c/6f4l8P9hO6o)). En repli serveur, Voxtral (acteur européen) et gpt-4o-mini-transcribe coûtent environ 0,003 $/min. Ce dernier prix date d'avril 2026 ([Awesome Agents](https://awesomeagents.ai/pricing/transcription-api-pricing/)). Pour des réponses de 5 à 15 s, le coût par minute de leçon reste **inférieur à 0,001 $**.

## Cinq leviers, dont un seul vraiment décisif

**Le routage en cascade avec validateur (cascade routing)** est le levier décisif. Les gains publiés sont réels, mais ils dépendent beaucoup de la tâche. RouteLLM réduit le coût de **plus de 85 % sur MT-Bench, mais de 35 à 45 % sur GSM8K et MMLU**, en gardant 95 % de la qualité de GPT-4 ([LMSYS](https://lmsys.org/blog/2024-07-01-routellm)). Une cascade mesurée en 2026 (GPT-6 Luna, puis GPT-6.1 Sol) divise le coût par **2,19** à précision égale ([arXiv 2611.15911](https://arxiv.org/pdf/2611.15911)). Notre cas est favorable : un linter (schéma, chevauchements, points hors des courbes) est un juge déterministe et quasi gratuit. Le calcul tient en une ligne. Avec Haiku à 0,0025 $ et p la part de scènes escaladées vers Sonnet, le coût vaut 0,0025 + p × 0,0495. Il fait **0,005 $ pour p = 5 %** et **0,012 $ pour p = 20 %**. Le taux d'escalade est donc le chiffre clé de S08.

**Le cache** est déjà intégré à la formule de base. Les lectures de cache coûtent 0,05 à 0,1 fois le prix d'entrée chez Anthropic ([Developers Digest](https://www.developersdigest.tech/blog/prompt-caching-across-ai-providers-2026)). Il faut placer le protocole figé et les exemples en tête de prompt, pour que ce préfixe reste identique d'un appel à l'autre. Côté voix, mettre l'audio en cache rend gratuit chaque replay d'une même explication.

**Le batch** coûte 50 % moins cher chez OpenAI, Anthropic et Google, avec un délai maximal de 24 h. La plupart des lots Anthropic se terminent en moins d'une heure ([Digital Applied](https://www.digitalapplied.com/blog/llm-batch-api-pricing-landscape-2026)). Il ne permet pas de streamer, donc il sert la bibliothèque de leçons et non le direct. Dans la bibliothèque, le coût de génération est amorti sur le nombre de vues : une minute écrite par Sonnet en batch (0,025 $) puis lue 20 fois revient à **0,00125 $ par minute vue**.

**La distillation** consiste à entraîner un petit modèle sur les scènes de Sonnet validées par le linter. C'est la piste logique à moyen terme, mais aucune source ne chiffre la qualité conservée ni le nombre d'exemples nécessaires ([OpenAI](https://openai.com/index/api-model-distillation/)). Il faut aussi vérifier que les conditions d'Anthropic autorisent l'entraînement d'un autre modèle sur les sorties de Claude.

**Le JSON compact** déçoit. Dans la seule étude rigoureuse trouvée, les formats compressés que le modèle doit produire lui-même n'économisent que **1 à 10 % de jetons**. Chaque configuration TOON y perd **au moins 4 points de précision** ([arXiv 2605.29676](https://arxiv.org/html/2605.29676)). Raccourcir les clés et omettre les valeurs par défaut, en restant en JSON, est plus sûr, mais le gain sera modeste.

## Ce que montrent ahaboard et le banc whiteboard-ai-tutor

Le banc open source whiteboard-ai-tutor (licence MIT) teste un protocole proche du nôtre : des étapes JSON en streaming avec `say` et `ops`, six opérations, un tableau de 1600 × 900, et des interruptions qui renvoient au modèle l'état du tableau ([GitHub](https://github.com/molly554/whiteboard-ai-tutor)). Avec un réglage de réflexion bas, il donne les résultats suivants :

| Modèle | Scènes réussies | Délai avant le premier trait | Coût par leçon |
|---|---|---|---|
| Gemini 4 Argon | 11/11 | 8,0 s | 0,0277 $ |
| Claude Haiku 5.5 | 9/11 | 12,9 s | 0,0019 $ |
| Gemini 3.8 Flash | 8/11 | 3,4 s | 0,0080 $ |
| Claude Sonnet 5.5 | 7/11 | 2,8 s | 0,0158 $ |
| DeepSeek V4 Pro | 5/10 | 3,8 s | 0,0064 $ |
| DeepSeek V4.1 Flash | 4/10 | 2,5 s | 0,0017 $ |

Ces chiffres ont trois limites. Le juge est un LLM (Fable 5.2), et seuls 18 tableaux sont proposés pour vérification humaine. L'échantillon est petit (10 à 11 tableaux par modèle) : le README lui-même dit que le milieu du classement n'est pas fiable. Enfin, la durée d'une « leçon » n'est pas donnée, donc on ne peut pas convertir ces coûts en coût par minute. Un annuaire décrit par ailleurs « 288 leçons », ce qui contredit le README ([AI Indigo](https://aiindigo.com/tool/whiteboard-ai-tutor)). Le prix d'Argon double le 1/12/2026, ce qui porte son coût à environ 0,055 $ par leçon.

Un rapport mérite l'attention. Le prix catalogue de Haiku est 20 fois inférieur à celui de Sonnet, mais l'écart mesuré n'est que de 8,3. Haiku consomme donc environ **2,4 fois plus de jetons**, très probablement en réflexion. C'est notre déduction, mais elle confirme que le coût réel dépassera le calcul fondé sur les prix catalogue.

ahaboard (Thetawave Ai, Inc.) est sorti fin octobre 2026. C'est un tuteur dans le navigateur, pensé d'abord pour le téléphone, qui combine voix et tableau. Il propose trois modes (Topic, Exam Prep, Homework) et dix langues, dont le français. L'élève peut l'interrompre à tout moment ([ahaboard.ai](https://ahaboard.ai/)). Deux affirmations publiques comptent pour nous. Avant de parler, il rédige des « private teacher's notes » : la solution, les erreurs probables et l'ordre d'enseignement. Et ses « graphs are computed, not eyeballed ». Cela suggère une étape de planification séparée, qui permettrait de streamer avec un modèle moins cher, et des coordonnées calculées par du code. C'est exactement le remède au défaut le plus fréquent du banc (points hors des courbes). ahaboard ne divulgue ni ses modèles, ni sa voix, ni ses fondateurs, ni son nombre d'utilisateurs. L'offre gratuite donne 30 minutes d'essai, puis deux leçons de 10 minutes par jour ([ahaboard.ai/pricing](https://ahaboard.ai/pricing)). Les prix payants varient selon la source : **14,99 $ par semaine** ([needanai](https://needanai.com/tool/ahaboard)) ou **15,99 A$** ([PowerfulAI.tools](https://www.powerfulai.tools/tool/details/ahaboard)). Ce tarif est très au-dessus de nos 4,99 à 19,99 € par mois. Aucun avis d'utilisateur n'a été trouvé.

## Ce qu'il faut tester en S08 et S11, et les combinaisons à viser

### S08 (modèles), par priorité

1. **Haiku 5.5 en effort bas** sur notre schéma et les énoncés de recette : taux de réussite au linter, **jetons de réflexion réellement facturés**, délai avant le premier trait.
2. **Cascade Haiku → Sonnet 5.5 avec linter** : mesurer le taux d'escalade p. C'est le chiffre qui décide de tout le modèle économique. Tester aussi une seconde tentative avec Haiku avant l'escalade.
3. **Gemini 3.8 Flash** (vérifier son prix texte et sa hausse au 1/1/2027) et **Gemini 3.1 Flash-Lite**, avec un budget de réflexion minimal, via Vertex UE. Ce sont les candidats « départ rapide ».
4. **Coordonnées calculées par le lecteur** (fonctions et paramètres émis par le modèle plutôt que des points) : à comparer sur le taux de points hors des courbes, quel que soit le modèle.
5. **Échanges rapides** : Haiku en effort bas contre Gemini 2.5 Flash-Lite et Ministral 3 8B. Objectif : moins de 2 s, un français correct, un JSON valide.
6. **Photos** : Haiku contre Gemini 3 Flash contre Mathpix, sur des photos de téléphone avec écriture manuscrite.
7. En dernier : **GPT-6 Luna** (une fois son prix tranché) et **Mistral Large 4 en UE**, comme référence souveraine. Ne pas tester DeepSeek, Kimi ni Mistral Small 4.

### S11 (voix), par priorité

1. **Écoute en aveugle en français** (avec des termes anglais) : Gemini 3.8 Flash et Flash-Lite, WaveNet et Neural2, Simba 3.5, Kyutai TTS 1.6B, Kokoro.
2. **Alignement forcé local** sur l'audio Gemini, comparé à Voxtral Transcribe V2 pour l'horodatage des mots.
3. **Coût GPU par minute de Kyutai** sur une instance UE (par exemple Scaleway).
4. **STT** : Web Speech avec `processLocally` (le français est-il disponible en local ?) contre Voxtral en repli serveur.

### Combinaisons les plus prometteuses (prix 2027, par minute de leçon, réflexion exclue)

| Combinaison | Sans voix | Avec voix | Commentaire |
|---|---|---|---|
| **Bibliothèque** : Sonnet 5.5 en batch + Gemini 3.8 Flash TTS en batch, 20 vues par leçon, plus interruptions avec Haiku | ≈ 0,0015 | **≈ 0,003** | Le meilleur coût, si les sujets se répètent ; ≈ 0,008 avec voix à 5 vues |
| **Haiku + cascade + WaveNet**, STT local, alignement local | 0,005 à 0,012 | **0,009 à 0,016** | La seule combinaison en direct proche de 0,01 ; qualité de voix à valider |
| Haiku + cascade + Simba 3.5 ou Inworld TTS-2 Flash | 0,005 à 0,012 | 0,014 à 0,026 | Meilleure voix ; politique de données à vérifier |
| Haiku + cascade + Gemini 3.8 Flash-Lite TTS en direct | 0,005 à 0,012 | 0,023 à 0,030 | Pratique, mais 2 à 3 fois la cible en 2027 |
| Haiku + cascade + Kyutai auto-hébergé | 0,005 à 0,012 | inconnu | Option souveraine si le coût GPU est bas |
| Souverain UE : Mistral Large 4 + Voxtral TTS | ≈ 0,0126 | ≈ 0,027 | Le plus simple pour le RGPD, mais trop cher et de qualité moyenne |

Les chiffres d'interruptions (≈ 0,0003 $/min), de photos (≤ 0,0002 $/min) et de STT serveur (≤ 0,001 $/min) sont inclus ou négligeables.

## Ce qui reste incertain

Plusieurs prix se contredisent. Pour GPT-6 Luna, deux lectures de la page officielle le même jour donnent un prix qui varie du simple au double. Mistral Large 4 et Small 4 diffèrent entre la page officielle et un agrégateur. Kimi et DeepSeek ont changé de prix depuis août 2026. Plusieurs points restent non vérifiés : le prix texte de Gemini 3.8 Flash et sa hausse au 1/1/2027 (une seule source secondaire), le doublement de Gemini 3.7 Flash (une passerelle), les prix Gemini TTS en batch (eesel.ai), les prix STT (avril 2026), et l'existence d'un « Gemini 3.8 Flash » pour le texte sur la page de Google.

Aucun benchmark ne mesure la qualité en français, le JSON strict long ou les animations SVG pour ces modèles. Le nombre de jetons de réflexion de Haiku en effort bas sur notre tâche est inconnu. Il est peut-être de l'ordre de 2,4 fois la sortie utile, ce qui ferait monter Haiku seul vers 0,005 $/min. Restent aussi à vérifier : les politiques d'entraînement et de rétention d'Anthropic, d'OpenAI, de Mistral, de Speechify, d'Inworld et de Murf ; les conditions d'âge minimal de chaque API ; la disponibilité de Haiku 5.5 sur Vertex ou Bedrock en région UE ; et les tarifs de fine-tuning pour la distillation.

## Conclusion

Le coût du tuteur ne se joue plus sur le choix du modèle phare, mais sur deux chiffres que seuls nos tests donneront : **le taux d'escalade de la cascade** et **le nombre de vues par leçon pré-générée**. Un petit modèle bon marché, un linter strict et des coordonnées calculées par le code ramènent le texte sous 0,01 $/min. La voix devient alors le poste dominant, surtout après le doublement Gemini de janvier 2027.

Le modèle économique le plus robuste est hybride. Une bibliothèque de leçons écrites et vocalisées en batch, puis rejouées, sert la majorité des minutes. Le direct, plus cher, est réservé aux interruptions et aux exercices personnels. C'est probablement aussi la logique d'ahaboard, avec ses « notes du professeur » préparées à l'avance.
