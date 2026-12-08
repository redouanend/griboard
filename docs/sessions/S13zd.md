# Session S13zd — Micro et réactions (essai du 08/12)

Branche : `s13zd-micro` (partir de `main` à jour). **4 points, ne pas grossir.** Aucune dépense dans les tests. Lire `docs/ETAT.md` (« Essai du 08/12 ») ; le code du micro : `web/src/lib/lesson/interrupt.ts`, `cutflow.ts`, `micReplay.ts`, `LessonScreen.tsx` (par zones).

## Contexte (essai réel de Redouane, sans casque, Chrome, 08/12)
Enregistrements de 60 s (locaux, `docs/recette/micro-locales/`, non versionnés) : bruit 0,0004, voix de Redouane ≈ 0,05, **écho du tuteur jusqu'à 0,40** ; aucune coupure par l'écho en 20 s de silence (à garder). Coupure aujourd'hui après 2–3 mots reconnus (0,6–1 s). Journaux : `[barge] cut j'ai pas`, `cut en fait ça`.

## À faire
1. **Couper dès qu'il parle** : la voix du tuteur **baisse tout de suite** quand le micro entend une voix (comme aujourd'hui) et **se coupe au premier mot reconnu** qui n'est pas un mot de la phrase en cours du tuteur (au lieu de 2–3 mots), garde-fou anti-écho gardé (similarité au son des mots du tuteur). Rejouer les enregistrements avec `micReplay` si présents ; sinon tests sur des traces simulées reprenant les chiffres ci-dessus (écho 0,40 sans coupure ; voix 0,05 coupée au 1er mot).
2. **Réponse courte pendant « À toi »** : quand le tuteur et Gribou se taisent (attente d'une réponse), un seul mot ou un nombre (« vingt », « 20 », « oui », « non », « je sais pas ») est accepté et envoyé tel quel. Aujourd'hui « 20 » est ignoré alors qu'une phrase passe.
3. **Réaction immédiate sur la phrase entière** : la phrase en cache (« D'accord, je te l'explique autrement… », « Bonne question… ») est choisie quand la phrase de l'élève est finie, pas sur ses premiers mots : « j'ai pas… l'exercice porte sur quoi » a donné « autrement ». En cas de doute : une réaction neutre (« Oui ? », « Je t'écoute »). « Autrement » seulement si la phrase dit vraiment ne pas comprendre.
4. **Question dite deux fois** : le tuteur a posé la question « À toi », puis Gribou l'a reposée. Une question n'est dite qu'**une fois** : si le tuteur l'a dite en repli (question de Gribou pas prête), Gribou ne la redit pas (il réagira seulement à la réponse) ; test.

## Hors périmètre
Délais de la réponse orale, page annexe, démarrage (session S13ze).

## Fin de session
Comme dans `CLAUDE.md` (ETAT « S13zd faite », prochaine : S13ze ; JOURNAL ; ACTIONS « Après S13zd » : essai sans casque, couper au 1er mot, répondre « 20 » à Gribou, « j'ai pas… l'exercice porte sur quoi »). Playwright : seulement les fichiers touchés, un à la fois. CI verte.
