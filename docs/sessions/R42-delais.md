# R42 — Délais : la première phrase en moins de 8 s, pas de « Je prépare la suite » de 15 s entre deux étapes

Branche `s-r42-delais`. Lis `docs/ETAT.md` (en-tête, entrées R37 et SV5), puis `docs/retours/essai-1512/RETOURS-CLAUDE.md` (points 1 et 2) et `docs/retours/essai-1512/api-extrait.txt` (le journal de l'API pendant l'essai, déjà filtré).

## Ce que dit le journal (leçons `eb757c894243` chute libre, `7886f5becbad` circulation du sang)
- **Le serveur est rapide au démarrage** : plan à 2,7 s, première étape prête à 5,1 s, voix de l'étape 1 prête à 7,4 s. Pourtant, **premier mot joué à 13,8 s**, et **premier mot de l'étape 1 à 20,6 s** (15,5 s et 23,1 s pour la notion).
- **Le navigateur fige** : 212 gels pour la leçon A et 41 pour la B. On voit une tâche longue de **5 632 ms** dans `performWorkUntilDeadline` (rendu React) au démarrage de la notion, des tâches de 2,2 à 2,5 s, et le chargement des polices MathJax au démarrage.
  - **À ne pas confondre** : la plupart des gels de ~1 015 ms viennent de l'essai lui-même. Il y avait deux leçons ouvertes en même temps et un onglet en arrière-plan, que Chrome ralentit à un tick par seconde.
  - Le web tournait en `next dev` (react-dom *development*).
- **Entre deux étapes** : l'étape suivante n'est écrite qu'après la fin de la précédente, ou après la réponse. Par exemple, la réponse arrive à 12:39:12 et l'étape s3 est écrite à 12:39:27 ; en s2_m, l'attente dure de 12:37:51 à 12:38:03. Chaque étape prend **12 à 15 s** au modèle, et ce temps n'est pas masqué.
- **`app.loop: event loop held 2.0 s`** au placement des étiquettes (M4, 12:43:49) : toutes les requêtes attendent pendant ce temps.
- Les refus et réécritures (Q8, Q10, Q11) **ne sont pas** la cause principale : peu apparaissent dans le journal.

## À faire
1. **Mesurer d'abord, dans de bonnes conditions** : build de production (`PW_PROD=1`), un seul onglet au premier plan. Utiliser des scénarios simulés (mock) avec les délais réels du modèle rejoués : 12 à 15 s par étape, 2,7 s pour le plan. Chiffrer :
   - clic → premier mot ;
   - clic → premier mot de l'étape 1 ;
   - fin d'étape ou réponse → premier mot de l'étape suivante.
2. **Écrire l'étape suivante en avance.** Pendant que l'étape N est jouée (ou que l'élève réfléchit à une question), l'étape N+1 doit déjà être en cours d'écriture.
   - Après une réponse, garder ce qui ne dépend pas de la réponse. Seule la réaction est écrite après la réponse : elle est courte, et on vise moins de 3 s.
   - Respecter la règle des appels simultanés du module d'adaptation.
3. **Ne plus bloquer la boucle d'événements** (event loop). Le placement des étiquettes (M4), et tout calcul de plus de 100 ms dans un appel async, passe dans un fil à part (`asyncio.to_thread` ou équivalent). Ajouter un test qui le vérifie.
4. **Démarrage côté web** :
   - précharger les polices MathJax et la voix d'accueil dès la page de lancement ;
   - découper le gros rendu du démarrage (5,6 s) ;
   - ne pas monter tout le tableau d'un coup.

   Mesurer avant et après, en build de production.
5. Noter dans `docs/ETAT.md` les chiffres avant et après, et ce qui reste.

## Tests
- Un test de la chronologie montre que l'écriture de N+1 commence avant la fin de N.
- Le test de la boucle d'événements.
- Le e2e de démarrage, un fichier à la fois.

Ne fais aucun appel payant. Lancer pytest (`-n 2`), tsc et Vitest. CI verte. Fin de session selon CLAUDE.md.
