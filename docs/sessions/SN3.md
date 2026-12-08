# Session SN3 — Rythme et écoute

Branche : `sn3-rythme` (partir de `main` à jour, après SN2). **4 points, ne pas grossir.** Aucune dépense.

## À lire
`docs/DECISIONS.md` : « Tri des idées naturel » (08/12), « Micro coupé quand l'onglet est caché » (08/12), « Stratégie, après l'avis de ChatGPT » (méthode par tuteur). Code : `api/config/tuteurs.toml`, l'horloge des temps du lecteur, `web/src/lib/lesson/away.ts`.

## À faire
1. **Voix et écriture décalées** : selon le temps, le tuteur parle puis écrit en silence, écrit puis commente, ou les deux ensemble (choix par le lecteur selon la longueur du texte et de la phrase ; écriture muette toujours plafonnée à 1,5 s). Tests.
2. **Rythme par tuteur** dans `tuteurs.toml` : pauses, vitesse d'écriture et longueur des silences propres à chacun (Léa posée, Hugo dynamique, Inès variable, Samuel mesuré), dans les bornes de SN1. Tests.
3. **Annotations sur un élément déjà écrit** : une action qui vise un élément par son identifiant pour ajouter une flèche, une légende ou une précision à côté, plus tard dans la leçon ; règle courte dans le prompt. Validateur et tests.
4. **Écoute** : dès que la voix de l'élève est détectée, l'écriture se fige et un petit état « je t'écoute » s'affiche, avant toute transcription ; et **micro coupé quand l'onglet est caché** (la leçon continue), rouvert au retour. Tests.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « SN3 faite », prochaine : SN4 ; JOURNAL ; ACTIONS « Après SN3 »). Playwright : un fichier à la fois, API fermée ou simulée. CI verte.
