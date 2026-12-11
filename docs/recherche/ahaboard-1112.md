# ahaboard.ai — essai comparé avec Griboard (11/12/2026, 2 h 50)

Le compte de Redouane (offre gratuite, 10 min) a servi à deux leçons, en français et en mode « Interactif » :
1. « C'est quoi une dérivée ? », sans document (3 min).
2. Le cours CM3 en PDF avec « C'est quoi le bagging ? », puis « laisse tomber, passe plutôt au boosting » (environ 2 min).

Toutes les interventions ont été **tapées**, jamais dites au micro. Éditeur : Thetawave AI, Inc.

## Ce qu'ils font, mesuré

| Point testé | ahaboard | Griboard aujourd'hui |
|---|---|---|
| Départ sans document | « Bonjour … je m'appelle Nora » en moins de 5 s ; titre, idée clé et une **illustration dessinée** (tableau de bord de voiture) vers 13 s | Serveur : plan à 2-5 s, étape 1 à 4-8 s ; dans le navigateur, 1er mot entre 20 et 90 s selon la charge du PC (retours 79 et 83) |
| Départ avec un PDF | Envoi instantané ; titre et 1re phrase dite vers 15 s ; schéma du bagging (image dessinée, très propre) vers 25 s | Depuis R11, départ sur le texte brut ; plan à 2,4 s côté serveur |
| Question pendant une question à choix | « pourquoi pas la distance totale ? » : réponse orale en 3 s, puis 2 lignes ajoutées **au tableau principal** (« Position f(t) : … / Dérivée f′(t) : … ») | R12 et R13 : réponse, puis retour à « Ta réponse » ; la réponse va sur une page annexe |
| « efface le tableau » | « C'est fait, tableau propre ! » en moins de 3 s ; tout est effacé, programme compris. **Défaut** : la question à choix en cours est sautée et on passe à l'étape 2 sans réponse | R19 : ordre direct, confirmation en cache, « remets » pour annuler |
| Réponse fausse (B au lieu de C) | Explique l'erreur (« on pourrait penser à quatre car… »), **entoure B en rouge**, écrit la formule de la pente, fait calculer, puis entoure le bon résultat en vert | Verdict, correction écrite ; « Où en es-tu ? » en pas à pas |
| « je comprends pas, explique autrement » | « Pas de souci » en 2 s, puis une analogie (gravir une colline) avec un nouveau schéma. **Défaut** : sa propre question ouverte reste sans réponse | Forme « autrement » de la décision (R10, R16) |
| « recommence à l'étape 1 » | Finit sa phrase, « Très bien, repartons de zéro », **nouveau tableau propre** et étape 1 **réécrite** avec une nouvelle illustration en 8 s | R10 : coupure, retour au tableau d'avant l'étape 1, même contenu |
| « c'est quoi la différence… ? » puis « écris-le au tableau » | Répond à l'oral et écrit un encadré à droite. Après « écris-le », il écrit une liste propre dans la colonne principale sur **l'objet de la question**, pas sur l'étape | R16 : même règle (dernière réponse du tuteur) |
| Changement de notion (« passe plutôt au boosting ») | « Ça marche » en 2 s ; nouvelle zone « Le Boosting » sur le même tableau (la caméra s'y déplace) ; programme réécrit ; schéma en boîtes et flèches (Modèle 1 → 2 → 3 → prédiction pondérée) en 15 s | R10 : même tableau, suite réécrite |
| Fin de leçon | Note de 1 à 5 étoiles ; « Récap » en 10 s : l'essentiel en 4 points, un quiz de 3 questions à 4 choix, 5 cartes mémoire, durée et nombre d'échanges ; « Revoir la leçon », « Continuer la leçon », partager, télécharger | Carte de fin avec les autres notions ; pas de quiz ni de cartes |

## Ce qu'ils ont et que nous n'avons pas

1. **Un clic sur un élément du tableau** l'entoure et ouvre un petit menu : « Expliquer ça », « Plus simple », « Exemple ». Essayé avec « Plus simple » : la réponse vient en 3 s, sur le tableau. C'est le geste le plus naturel de leur produit.
2. **Des illustrations dessinées**, de vraies images au style crayon avec des étiquettes (tableau de bord, trajet A → B, pipeline du bagging), en plus des schémas en vecteurs. Elles arrivent en 8 à 15 s. Ce sont probablement des images générées.
3. **Un récap avec quiz et cartes mémoire** à la fin, en 10 s.
4. **Des réponses rapides en boutons** sous chaque question du tuteur, choix et « Je ne sais pas » compris, y compris pour une question ouverte (« J'ai déjà bien en tête » / « Revoir rapidement »).
5. **La caméra qui se déplace** sur un tableau sans fin, avec un zoom de 50 à 100 %. Une nouvelle notion s'écrit à côté et rien n'est effacé.
6. **« Espaces »** : un manuel ou des notes deviennent un parcours de leçons, chapitre par chapitre (catalogue « Mathématiques 5e : 145 leçons »). Il y a aussi les onglets **Examens** et **Devoirs** sur l'accueil, et des pages « Parents » et « Établissements ».
7. **Le tuteur se change en cours de leçon** (bouton sur son portrait). Le micro reste ouvert en continu, avec un bouton « Couper le microphone » toujours visible.

## Ce que Griboard fait mieux, ou leurs défauts vus

- **Une question du tuteur n'est jamais sautée** (R17, R13). Eux sautent leur question à choix sur « efface le tableau », et leur question ouverte sur « explique autrement ».
- **Le programme suit le changement** : chez eux, l'ancien programme du bagging reste affiché à côté de la zone du boosting jusqu'à ce qu'un nouveau s'écrive plus loin.
- **Une faute dans un titre** : « Réduire l'Variance ».
- **Des graphiques pauvres** : courbe de x² sans graduation ni nom d'axe ; un 2e graphique minuscule, aux étiquettes illisibles ; dans la colline, le triangle « montée / avancée » ne correspond pas à la courbe.
- **Le même contenu écrit deux fois** : l'encadré de droite, puis la liste de la colonne principale.
- **Gribou** (deuxième personnage qui pose des questions) et le choix entre 4 tuteurs avec leurs voix : eux n'ont qu'une tutrice par défaut, « Nora », qu'on peut changer.
- **Prix** : leur offre gratuite donne 10 min d'essai, puis des leçons gratuites chaque jour et une offre « Plus » (prix non trouvé : la page `/pricing` renvoie 404).

## À reprendre (proposition, à trancher par Redouane)

1. **Clic sur un élément du tableau** → menu « Explique ça / Plus simple / Un exemple » (une intervention avec `cible` = l'élément). C'est le plus gros gain, et l'intervention, la `cible` et R16 existent déjà.
2. **Récap de fin** : l'essentiel, un quiz de 3 questions et des cartes mémoire, en un appel court au moment où on termine. Ça sert aussi à l'onglet « Mon examen ».
3. **Réponses rapides en boutons** sous chaque question du tuteur, y compris les questions ouvertes (« Je sais déjà » / « On revoit »).
4. **Illustrations dessinées** : à chiffrer (coût d'une image, délai) avant de décider. Nos schémas vecteurs sont plus justes, mais moins beaux pour une scène de la vie courante.
5. **« Recommence l'étape 1 » avec une étape réécrite** plutôt que rejouée : à proposer en option (« la même » / « autrement »).
