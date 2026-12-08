# Session S13ze — Réponses et démarrage (essai du 08/12)

Branche : `s13ze-reponses` (partir de `main` à jour, après S13zd). **4 points, ne pas grossir.** Aucune dépense dans les tests. Lire `docs/ETAT.md` (« Essai du 08/12 »).

## À faire
1. **Réponse ratée après une bonne reformulation** : Pythagore, « est-ce que c'est obligatoire qu'il y ait un angle à 90 degrés… » → « Tu demandes si l'angle droit est obligatoire… » puis `HAND_FAILED` (« Je n'ai pas bien saisi… », `api/app/routes/generation.py`). Trouver pourquoi la réponse échoue après la reformulation (erreur, délai, format) et le journaliser avec sa cause ; une réponse qui échoue après la reformulation est retentée une fois avant `HAND_FAILED`. **Ordre** : dérivée, « Je t'écris ça au tableau… » puis la **phrase coupée redite**, puis seulement la page annexe ; la phrase coupée vient toujours **après** la réponse (orale ou au tableau). **Répétitions** (Redouane, 08/12) : le tuteur répète parfois sa réponse ou sa 1re phrase (piste : la 1re phrase dite dès qu'elle est écrite, puis rejouée avec la réponse entière) ; chaque phrase d'une réponse n'est dite qu'une fois. Tests.
2. **Mots mal reconnus** : « taux » reconnu « thé » → le tuteur a répondu sur « ce τ ». Dans le prompt d'intervention, la transcription est une donnée **possiblement mal reconnue** : un mot qui ressemble au son d'un mot que le tuteur vient de dire ou qui est au tableau se lit comme ce mot (« thé » ≈ « taux » juste après « taux d'accroissement »). Test simulé.
3. **Démarrage** : la page est **figée ≈ 4,5 s** pendant l'accueil (`[griboard] page figée 4499 ms (étape accueil · temps 0)`), d'où un écran blanc ; trouver la cause (calcul synchrone au départ ? attente du contrôle S13k ?) et la corriger. Le refus d'une demande (S13k) s'affiche aujourd'hui sur une page blanche sans bouton : l'afficher sur la carte habituelle avec « Revenir ».
4. **Tests e2e instables** (`web/e2e/lecon-nouvelle.spec.ts`) : « Explique-moi autrement » (le clic arrive après le temps 0 à `vitesse=10` : attendre le bon temps ou ralentir) et « the board at once » (compilation à froid du serveur de dev : ouvrir la page une fois avant de mesurer). Corrections proposées dans `docs/revue/R1.md`.

## Hors périmètre
Délai de la 1re réaction (2,5–2,8 s, objectif 1–2 s) : seulement le mesurer et le noter dans ETAT.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « S13ze faite », prochaine : S13k2 (points 3 et 4 de S13k) puis S14 ; JOURNAL ; ACTIONS « Après S13ze »). Playwright : seulement les fichiers touchés, un à la fois. CI verte.
