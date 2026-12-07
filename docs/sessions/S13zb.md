# Session S13zb — Suite de S13z : plan qui s'adapte, tableau annexe, questions après la fin

**Bloc F.** Branche : `s13zb-lecon` (partir de `main` à jour : S13z est fusionnée). Budget : moins de 140k tokens. **Aucune dépense** dans les tests. Points **dans l'ordre** ; s'arrêter proprement si le budget manque, et noter le reste dans `docs/ETAT.md`. **Ne pas grossir** : ce prompt est la liste complète.

## Contexte
S13z a fait les points 1 à 3 : programme de nouveau dit, figures vides refusées par le validateur, nouvelle tentative invisible sur un 500. Le point 4 (« un lancement = une génération ») n'a pas été reproduit : il attend un essai de Redouane avec l'onglet Réseau. Restent ici les points 5 à 8 de `docs/sessions/S13z.md`.

## À faire
0. **Taille du prompt du scénario** (décision du 07/12) : la limite du test (`test_prompt_recette.py`) passe de 11 000 à **12 000 jetons** sans exemples. Le prompt est en cache, donc le surcoût est d'environ 0,0001 $ par appel. Ne rien ajouter d'autre au prompt dans cette session que ce que demandent les points ci-dessous.
1. **Le plan s'adapte à ce que veut l'élève** (choix de Redouane : adapter sans demander).
   - Au départ, le plan suit la demande **au mot près**. Exemple : « somme des termes d'une suite géométrique dont le premier terme est U_p » donne une somme de U_p à U_n, pas de U_0. Ajouter cette règle et cet exemple au prompt du plan, plus un énoncé de recette.
   - En cours de leçon, quand l'intervention montre que l'élève voulait autre chose (« non, je veux à partir de Up »), Haiku **réécrit la suite du plan** (champ prévu dans la réponse d'intervention). Sur le tableau :
     - les lignes inutiles du « Au programme » sont **barrées** au feutre ;
     - les nouvelles lignes sont écrites dessous ;
     - le tuteur le dit en une phrase (« D'accord, on part de U_p : je change la suite du programme. ») ;
     - puis il continue avec la nouvelle étape.
   - Les étapes déjà préparées d'avance et devenues inutiles sont jetées.
   - Vérifier d'abord ce que fait déjà le « plan qui évolue » de S08k, par grep : ne pas refaire ce qui existe.
   - Test simulé et e2e : correction de l'élève → lignes barrées, nouvelles lignes, étape suivante conforme.
2. **Tableau annexe** :
   - en l'ouvrant après une question, il y a d'abord un **grand fond noir sur tout l'écran**, puis le bon tableau : la page et l'assombrissement doivent apparaître **ensemble**, sans écran noir ;
   - **plus grand** : la fenêtre est un peu petite, viser ≈ 85 % de l'écran sur ordinateur ;
   - **une question posée à la fin d'une page annexe ne fait rien** : la faire passer par l'intervention comme ailleurs, avec un test ;
   - **« On reprend ? »** : le compte à rebours de 5 s **s'annule dès que l'élève écrit** (une touche dans la barre) ou commence à parler.
3. **Questions après la fin de la leçon** : quand le tableau est fini, on ne peut plus poser de question. Il faut pouvoir le faire, par la voix ou par écrit, avec une réponse orale ou au tableau annexe, comme pendant la leçon. Test e2e.
4. Réparer le test rouge « hover a block… Exemple » de `lecon-nouvelle.spec.ts` (déjà rouge sur `main`).

## À lire
- `CLAUDE.md` (déjà chargé), `docs/ETAT.md` (« Reste de S13z »).
- Par grep : la page annexe, `resume-ask.ts`, la fin de leçon dans `LessonScreen.tsx`, le « plan qui évolue » de S08k, le champ de plan dans la réponse d'intervention (`judge.py`).

## Fin
- Ajouter à `ACTIONS_REDOUANE.md` une section « Après S13zb » :
  - « somme d'une suite géométrique à partir de Up », puis « non, à partir de Up » en cours de leçon ;
  - une page annexe : sa taille, pas d'écran noir, une question posée à la fin, une saisie pendant « On reprend ? » ;
  - une question après la fin de la leçon.
- Tests unitaires, Vitest, Playwright des pages touchées, un fichier à la fois. CI verte.

**Hors périmètre** : le micro, S13z2, S13k, R1, S14.

## Fin de session
Comme dans `CLAUDE.md` : `docs/ETAT.md` (prochaine session : S13z2), entrée dans `docs/JOURNAL.md`, résumé final au format fixe.
