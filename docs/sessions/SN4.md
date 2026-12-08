# Session SN4 — L'élève au centre

Branche : `sn4-eleve` (partir de `main` à jour, après SN3). **4 points, ne pas grossir.** Aucune dépense.

## À lire
`docs/DECISIONS.md` : « Tri des idées naturel » (08/12), « Couper le tuteur sans casque » et « Boucle de réponse et objectifs de délais » (07/12). Code : le jugement des réponses (`api/app/generation/judge.py`), la fin de parole du micro, Mes tableaux (S14e).

## À faire
1. **Échelle de confiance** : après une notion clé (fin de section importante, choisie par le plan), trois boutons « Je suis perdu » / « Je crois avoir compris » / « Je saurais le refaire » (aussi à l'oral) ; « perdu » → explication « Autrement », « refaire » → une petite question de vérification ; jamais plus d'une fois par section. Tests.
2. **Encouragements précis et indices progressifs** : la relance après une réponse nomme ce qui est réussi (« tu as bien changé le signe ») ; une réponse fausse reçoit une piste, puis un rappel, puis une partie de la solution, avant la solution entière. Prompt du jugement et des relances, sans appel de plus. Tests.
3. **Fin de parole adaptative** : attendre plus longtemps quand la phrase n'est pas finie (mot de liaison, hésitation, intonation montante dans les résultats provisoires), moins quand elle est clairement finie ; seuils réglables et rejouables avec `npm run micro:rejeu`. Tests sur les enregistrements simulés.
4. **Reprise à la visite suivante** : rouvrir un tableau de « Mes tableaux » le montre dans son dernier état avec un rappel d'une phrase et le prochain objectif, sans refaire l'accueil ; si la leçon n'existe plus côté API, la relire seulement (pas de nouvelle génération). Tests.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « SN4 faite », prochaine : **B0**, préparation de la bêta ; JOURNAL ; ACTIONS « Après SN4 » : essai complet du lot « naturel », coût par minute avant / après). Playwright : un fichier à la fois, API fermée ou simulée. CI verte.
