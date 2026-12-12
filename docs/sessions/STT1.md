# STT1 — Reconnaissance de la voix en flux (branche `stt1-flux`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres), `docs/recherche/stt-flux.md` (par sections), `docs/DECISIONS.md` section « 12/12, 6 h 30 », et `docs/retours/essai-1212/RETOURS-6h.md` (mesure : 1,4 à 2,8 s entre la fin de parole et le texte final de Chrome).

But : le texte final arrive moins de 0,5 s après la fin de parole, sur Chrome comme sur Safari, Firefox et mobile.

1. Deux fournisseurs en flux derrière le **module d'adaptation unique** des fournisseurs (règle permanente : délai, appels simultanés, retentes ; choisi par `.env`) : **Soniox** (WebSocket temps réel, jeton temporaire donné par notre API au navigateur, jamais la clé) et **Voxtral Realtime** (Mistral, clé déjà là). `STT_PROVIDER` garde les valeurs actuelles et en gagne deux (ex. `soniox`, `mistral-flux`) ; Chrome natif reste possible.
2. **Parole seulement** : le navigateur détecte la voix (VAD déjà là) et n'ouvre le flux que pendant la parole ; rien n'est envoyé dans le silence.
3. Fin de parole décidée par le fournisseur (endpoint) quand il la donne, sinon par notre VAD ; le texte provisoire s'affiche comme aujourd'hui.
4. Banc : rejouer les 40 enregistrements `docs/recette/audio/redouane-pc/` (jamais commités) sur chaque fournisseur, en réel seulement par Redouane (`--reel`, budget < 0,10 $) : texte, erreurs de mots, délai fin de parole → texte final. En simulé dans les tests.
5. Coût suivi dans `/cout` et `/admin` (minutes envoyées).
6. ACTIONS : création du compte Soniox et de la clé (`SONIOX_API_KEY`) par Redouane ; `.env.example` à jour.

Aucun appel réel dans les tests. CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`, avec la commande du banc réel.
