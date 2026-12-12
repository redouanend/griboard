# Essai réel du 12/12, 5 h 55 (après R27 à R31, voix Google, FFmpeg)

## Retours de Redouane
1. « Je sais pas » → « pas tout à fait » (traité comme une réponse fausse, sans indice nouveau).
2. 2e « je sais pas » : le texte de Gribou « pas grave » s'affiche mais n'est pas dit ; la voix du tuteur corrige directement.
3. Plus de voix pendant le cours à un moment.
4. Pause toute seule, sans ordre ni clic.
5. « Retourne à l'étape une » pas compris ; « retourne à la première étape » compris.
6. En plein milieu : « c'est bon, explique-moi plutôt la double dérivée » → « problème technique ».
7. Fluidité mauvaise entre la question de Gribou, la correction du tuteur et la réponse de l'élève.
8. Question : pourquoi Haiku n'est pas vraiment adaptatif, alors qu'un chatbot l'est ?

## Mesures (`/cout`, 10 interventions)
- Réaction : n = 9, **p50 2,3 s, p95 13,3 s**, 0 gel.
- Détail : fin de parole → **texte final 1,4 à 2,8 s** (reconnaissance de Chrome) ; décision côté API 1,2 à 2,2 s ; premier mot dit en général juste après le texte final.
- **4 décisions sur 10 redemandées** : « retour annoncé à l'étape 1, exécuté à l'étape 3 » ; « retour à une étape ou plan réécrit alors que la demande porte sur ta dernière réponse » ; « autre notion demandée » ; « tableau sans les mots de la dernière réponse » (celle-ci : premier mot à 13,3 s).
- Voix : les mp3 de la leçon sont bons (vérifiés : son présent) ; mais les phrases de Gribou demandées « cache seul » (`/voix/gribou/dire/faux.2?cache=seul`, `entree.5`) reviennent **sans url** → texte sans voix (retour 2).
- `/api/admin/tableau` répond 500 (migration 0021 sans doute pas appliquée sur le PC).
