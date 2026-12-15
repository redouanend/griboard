# V5 — Relecture indépendante du code fusionné le 15/12

Pas de branche de code : tu relis, tu ne corriges pas. Écris seulement `docs/revue/V5-relecture-1512.md` sur la branche `s-v5-relecture`.

Tu n'as rien écrit de ce code. Relis les fusions du 15/12 dans `main` : R37 à R43, M2 à M5, Q8 à Q12, SV2 à SV5. Pour les retrouver : `git log --merges --since=2026-12-14 --oneline`, puis `git diff <parent1>..<merge>` pour chaque fusion. Lis les rapports de session seulement **après** ta lecture du code, pour ne pas être influencé.

## Ce que tu cherches
- **Bugs.** Cas limites, ordre des événements (flux, temps, réponse, passage d'étape), état partagé entre leçons, compteurs « refusé une fois » qui ne se remettent pas à zéro, exceptions avalées.
- **Interactions entre sessions.** Exemples à vérifier :
  - R42 écrit l'étape N+1 d'avance : est-ce compatible avec R43 (verdict de 2,5 s) et avec R41 (attente de l'animation) ?
  - Q12, R43 et Q11 refusent l'en-tête ensemble : est-ce que plusieurs refus dans une même demande sont bien gérés ?
  - M5 retient un temps en flux pendant que R42 l'écrit d'avance.
- **Coût.** Un appel payant en plus qui serait caché : refus en boucle, étape écrite d'avance puis jetée.
- **Sécurité.** Les règles de `CLAUDE.md` : pas d'`eval`, tous les fournisseurs passent par le module d'adaptation, aucun secret.
- **Performance.** Un calcul lourd dans la boucle d'événements (event loop), une fuite de mémoire dans le lecteur.

## Format du rapport
Pour chaque point :
- la gravité (bloquant, important ou mineur) ;
- le fichier et la ligne ;
- un scénario concret qui casse ;
- une piste de correction.

Classe les points du plus grave au moins grave. Si un point est douteux, écris un test qui le prouve dans `/tmp`, sans le committer, et dis s'il échoue vraiment.

Tu n'as pas le droit aux appels payants réels. Commite seulement le rapport et pousse la branche. Pas de fin de session « code » : ton résumé final, c'est le classement des 10 points les plus graves.
