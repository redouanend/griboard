# Banc « visuel » M1 : 6 énoncés très visuels

_Écrits pour M1 (13/12/2026, décision de Redouane 19 h 20 : les leçons doivent être aussi visuelles
que l'exemple du cône, l'eau monte **pendant** que la courbe h(t) se trace, une même variable anime
les deux ; le modèle doit savoir le faire seul). Contenu original. Le cône est la situation de
l'exemple du prompt (autres nombres) : il mesure la recopie ; les cinq autres mesurent ce que le
modèle sait faire seul._

Lu par le banc : `cd api; uv run python -m app.scenario.cli contenu --enonces docs/recette/contenu/ENONCES-VISUEL.md --modele haiku`
(sortie `docs/recette/contenu/visuel-<modele>-<date>/`, une leçon rejouée sur `/dev/banc`).

| id | domaine | niveau | mode | énoncé |
|---|---|---|---|---|
| visuel-cone | Maths | lycée | exercice | Un réservoir en forme de cône, pointe en bas, fait 6 m de haut et 3 m de rayon en haut. On le remplit à 1 m³/min. À quelle vitesse le niveau de l'eau monte-t-il quand l'eau atteint 2 m de haut ? |
| visuel-cuve | Maths | supérieur | exercice | Une cuve cylindrique couchée (rayon 1 m, longueur 5 m) se remplit à 0,2 m³/min. À quelle vitesse monte l'eau quand sa hauteur vaut h = 0,5 m ? Et quand la cuve est à moitié pleine ? |
| visuel-voiture | Physique | lycée | exercice | Une voiture part à l'arrêt et accélère régulièrement : elle atteint 100 km/h en 8 s. Trace sa vitesse v(t) et sa position x(t), et explique pourquoi l'aire sous v(t) donne la distance parcourue. Quelle distance a-t-elle faite au bout des 8 s ? |
| visuel-derivee | Maths | lycée | notion | Je comprends pas d'où vient la dérivée : pourquoi la sécante devient la tangente quand h tend vers 0 ? Montre-le moi sur f(x) = x² en x = 1. |
| visuel-ressort | Physique | supérieur | notion | L'oscillateur amorti : une masse accrochée à un ressort, avec un frottement. Comment bouge-t-elle, et à quoi ressemble la courbe x(t) ? |
| visuel-rag | IA / info | supérieur | notion | Comment fonctionne un RAG (retrieval-augmented generation) ? Je veux voir le trajet d'une question, des documents découpés jusqu'à la réponse du modèle. |

## Ce qu'on attend de voir (relecture sur `/dev/banc`)

- **visuel-cone** : l'eau monte dans le cône **pendant** que h(t) se trace (même variable `t`), le point de la courbe suit le niveau ; plus lent en haut.
- **visuel-cuve** : la section circulaire qui se remplit, la largeur de la surface qui grandit puis rétrécit, la courbe h(t) liée (lente au milieu).
- **visuel-voiture** : la voiture qui avance sur la route pendant que v(t) et x(t) se tracent ; l'aire sous v(t) qui se colorie au même rythme (= la distance).
- **visuel-derivee** : la courbe de x², le point mobile x = 1 + h, la sécante qui pivote vers la tangente quand h diminue, la pente affichée en valeur vivante.
- **visuel-ressort** : la masse qui oscille au bout du ressort pendant que x(t) se trace (oscillations qui s'amortissent), l'enveloppe en exponentielle.
- **visuel-rag** : un pipeline (`flow`) : documents découpés, embeddings, base vectorielle, question, recherche, contexte, modèle, réponse ; des paquets qui le traversent (un élément lié à une variable qui avance de boîte en boîte).
