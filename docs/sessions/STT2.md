# STT2 — Gain gratuit sur la reconnaissance de Chrome (branche `stt2-chrome`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres, puis « Reste de STT1 »), `docs/DECISIONS.md` section « 12/12, 7 h 20 », `docs/retours/essai-1212/RETOURS-6h.md` (mesure : texte final de Chrome 1,4 à 2,8 s après la fin de parole).

1. Avec la reconnaissance **native de Chrome** (pas de fournisseur payant) : quand notre détecteur de voix (VAD déjà là, `web/src/lib/micro/`, `speech.ts`) entend environ **0,6 s de silence** après de la parole et qu'un texte provisoire existe, on le prend comme texte final **sans attendre** le résultat définitif de Chrome. Si le définitif arrive dans les ~0,4 s suivantes et diffère (mot ajouté, correction), il remplace le provisoire avant l'envoi s'il est encore temps, sinon il est ignoré. Garder la règle `endMs` (une phrase qui continue visiblement, « … et », n'est pas coupée).
2. Les ordres directs (R19) partent toujours sur le texte stable, jamais sur un mot coupé.
3. Mesure dans `/cout` (`ms.texte_final`) : cible p50 < 0,8 s.
4. Corriger le défaut de `MISTRAL_FLUX_MODEL` : `voxtral-mini-transcribe-realtime-3` (config et `.env.example`).
5. Tests Vitest (provisoire + silence → final ; définitif tardif ; « … et ») ; e2e `micro`, `s13y`, `r19-ordres`.

Aucun appel réel. CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
