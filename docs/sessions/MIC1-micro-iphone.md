# MIC1 — Le micro ne marche pas sur iPhone

Lis `docs/ETAT.md`, puis seulement ce qui est cité ici.

## Constat (Redouane, 19/12, 19 h 23, iPhone, Chrome iOS ou Safari, en production)
- En leçon, il appuie sur le micro et parle. L'interface affiche « J'écoute », puis **plus rien** : pas de texte reconnu, pas de réaction du tuteur.
- Côté serveur, le tableau admin du jour indique `stt_minutes_envoyees: 0` : **aucun son n'est arrivé** à la reconnaissance vocale (`STT_PROVIDER=mistral` en production).

Le blocage est donc dans le navigateur, ou entre le navigateur et l'API.

## À faire
1. Retrace le chemin du micro :
   - `getUserMedia` ;
   - la capture (MediaRecorder, AudioWorklet ou ScriptProcessor) ;
   - l'encodage (format, échantillonnage) ;
   - l'envoi au serveur (fetch ou WebSocket, route, en-têtes, CSP de `web/src/proxy.ts` / `web/src/lib/sec/csp.ts`) ;
   - la détection de fin de parole ;
   - l'adaptateur STT côté API.
2. Liste ce qui casse sur **iOS (WebKit, donc aussi Chrome iOS)**. Pistes connues, à vérifier une par une :
   - `MediaRecorder` en `audio/mp4` seulement, pas de webm/opus ;
   - `AudioContext` suspendu tant qu'il n'est pas repris dans un geste de l'utilisateur ;
   - échantillonnage à 48 kHz imposé ;
   - AudioWorklet bloqué par la CSP (`worker-src`, `blob:`) ;
   - `connect-src` pour une WebSocket (`wss:`) ;
   - micro coupé quand la voix du tuteur joue (session audio iOS) ;
   - détection de silence jamais déclenchée ;
   - permission refusée sans message.
3. Corrige pour que le micro marche sur iPhone, tout en restant identique sur ordinateur et Android. Si un cas ne peut pas marcher, montre un message clair à l'élève (« Le micro ne marche pas ici : écris ta question »), jamais un « J'écoute » sans suite.
4. Ajoute des traces côté navigateur, renvoyées au serveur avec les traces existantes (sans audio ni texte de l'élève) : étape atteinte, format choisi, erreur. Au prochain essai sur un vrai téléphone, on saura où ça bloque.
5. Tests :
   - Vitest sur le choix du format, la reprise de l'`AudioContext` et le message d'échec ;
   - e2e `micro` et `stt1-flux` verts, avec le faux micro de Chrome ;
   - un e2e qui simule un navigateur sans webm (`MediaRecorder.isTypeSupported` → false sauf mp4).
6. Note dans `docs/ETAT.md` ce qui est fait, et ce que Redouane doit tester sur son iPhone.

Aucun appel réel aux API payantes.
