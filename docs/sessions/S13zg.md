# Session S13zg — QCM à la voix, écran de lecture, lenteurs (essai du 08/12, soir)

Branche : `s13zg-qcm` (partir de `main` à jour, après S13zf). **4 points, ne pas grossir.** Aucune dépense dans les tests. Lire `docs/ETAT.md` (« Essai du 08/12, soir »).

## À faire
1. **QCM par lettre** : à une question avec des choix A, B, C, D, « B » (ou « la B », « réponse B », « c'est la deuxième ») a été jugé « pas une réponse à la question ». Une lettre, un numéro ou un ordinal qui désigne un choix est la réponse de ce choix (par le code, avant le modèle) ; « bé » reconnu par la voix compte comme « B ». Tests.
2. **Écran pendant la lecture d'une photo, et `?dev=1`** : ≈ 10 s sur l'ancien écran « Le tuteur prépare ta leçon… » (page vide) avant le tableau. Comme pour une leçon tapée : le tableau et « Bonjour » tout de suite, la lecture en arrière-plan (signe « je lis ton document »). Et `?dev=1` disparaît de l'adresse après la carte « J'ai trouvé N exercices » et après la carte de figure : le garder à chaque relance. Tests.
3. **Page annexe sans fond noir** : après une question qui ouvre un tableau, ou « explique-moi dans un tableau », un **premier tableau noir** s'ouvre, puis le bon (S13zc l'avait traité, le défaut revient). La fenêtre de la page annexe s'ouvre **directement** sur le papier de la bonne page (titre « Ta question », points qui réfléchissent), jamais un fond noir ni une page intermédiaire ; e2e qui vérifie qu'aucune image n'affiche de fenêtre sans papier.
4. **Lenteurs mesurées** (console de l'essai) : `image longue 1119 ms : performWorkUntilDeadline 922 ms` à l'accueil, `image longue 1617 ms : dispatchDiscreteEvent 1572 ms` en pleine étape (un rendu React sur un clic ou une touche), `contexte audio du micro 660–760 ms`. Mesurer d'abord **en build de production** (`npm run build; npm run start`) pour séparer le mode dev ; puis réduire le plus gros (piste de R1 : l'horloge `requestAnimationFrame` dans l'état de `LessonScreen.tsx` qui fait tout redessiner) et créer le contexte audio du micro hors du chemin du départ. Résultats chiffrés avant / après dans ETAT.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « S13zg faite », prochaine : S14 ; JOURNAL ; ACTIONS « Après S13zg »). Playwright : seulement les fichiers touchés, un à la fois, API fermée ou simulée. CI verte.
