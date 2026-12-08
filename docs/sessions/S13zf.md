# Session S13zf — Voix des cartes, changement d'onglet, programme dit (essai du 08/12, soir)

Branche : `s13zf-voix` (partir de `main` à jour). **4 points, ne pas grossir.** Aucune dépense dans les tests. Lire `docs/ETAT.md` (« Essai du 08/12, soir »).

## À faire
1. **Phrases des cartes dans le lecteur de la leçon** : la phrase de la carte « Il me manque une figure » est jouée par un lecteur audio à part (S13k2) et a chevauché la phrase d'attente « Installe-toi, je prépare le tableau… » ; après « Continuer sans », « D'accord, on continue sans la figure » s'est affiché en sous-titre **sans être dit**. Toute phrase d'une carte passe par le lecteur de voix de la leçon (jamais deux voix à la fois) ; **pas de phrase d'attente** quand le départ s'arrête sur une carte (figure, choix de l'exercice) ; une phrase affichée en sous-titre est toujours dite (ou pas affichée). Tests.
2. **Changement d'onglet** (décision du 08/12, remplace S13e) : la leçon **ne se met plus en pause** quand l'onglet est caché ; elle continue (voix comprise). Bug à l'essai : au retour sur l'onglet, plus de voix jusqu'au rechargement de la page : trouver pourquoi (contexte audio suspendu, lecteur bloqué) et le réparer ; au retour, la voix reprend toujours. Le bruit du feutre peut se couper onglet caché. Tests (e2e avec `visibilitychange` simulé).
3. **« Au programme » dit en entier** : le tuteur n'a dit que le début de chaque ligne, et deux lignes qui commencent par « Question 2 » ont donné « Question 2 » deux fois. Le programme dit reprend chaque ligne en entier (ou une version courte mais distincte de chaque ligne) ; jamais deux fois la même phrase ; respecter la limite d'un temps (≈ 390 caractères, voir S13q) en découpant en plusieurs temps si besoin. Tests sur un programme à lignes de même début.
4. **« Bonne question » redit** : après la reformulation de la question de l'élève, le tuteur a redit « Bonne question ». L'accueil (« Bonne question… », « D'accord… ») n'est dit **qu'une fois par intervention** (réaction immédiate ou accueil du modèle, pas les deux). Tests.

## Hors périmètre
Réponse par lettre à un QCM, écran de lecture, `?dev=1`, lenteurs (session S13zg).

## Fin de session
Comme dans `CLAUDE.md` (ETAT « S13zf faite », prochaine : S13zg ; JOURNAL ; ACTIONS « Après S13zf »). Playwright : seulement les fichiers touchés, un à la fois, API fermée ou simulée. CI verte.
