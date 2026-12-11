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

## Leur page « Nouveautés » (19 octobre – 29 novembre 2026), rapprochée de Griboard

Ils publient une nouveauté par semaine.

| Leur nouveauté | Chez nous | Suite proposée |
|---|---|---|
| Barre compacte en bas (micro et message réunis) ; la main levée envoie en un clic « Pas compris », « Plus de détails » ou « Un exemple » | Barre du bas avec micro, main levée et champ | **Ajouté à A1** : la main levée propose ces 3 envois en un clic |
| Écriture du tableau « Manuscrite » ou « Imprimée » dans les réglages | Polices manuscrites seulement dans la leçon (le lecteur de dev a plusieurs polices) | Petite session : réglage « Écriture du tableau » |
| PDF : barre de progression page par page ; le tuteur voit les schémas et figures de chaque page | G2 : crans « Je lis ton document (pages 3 et 4) » ; depuis R11, l'étape 1 part du **texte brut**, sans les figures | À surveiller : une notion dont le cours repose sur un schéma perd ce schéma à l'étape 1 |
| Déplacer le tableau à la souris (glisser) ; un clic pose une question | Rien | **Ajouté à A2** (glisser pour se déplacer) ; le clic est dans A1 |
| Mode sombre ; barre Leçon / Espaces / Explorer, historique | Thème sombre (C3) ; « Mes tableaux » | — |
| Télécharger le tableau (avec la progression, le nom de la leçon, formules et images gardées) | Rien | Plus tard : export PNG ou PDF du tableau |
| Partager le replay avec la voix, exporter une vidéo, Communauté | Lien de partage seulement | Plus tard (la vidéo coûte cher à produire) |
| « Espaces » : un manuel ou des diapos deviennent des chapitres et des leçons, avec un plan modifiable et la reprise là où on s'était arrêté | « Mon examen » : notions d'un cours, un tableau par notion, « Vue », reprise | Proche : « Mon examen » pourrait devenir un espace de cours (plan modifiable, progression) |
| Bibliothèque de cours (13 cours complets, puis des dizaines), exercices de manuel, annales par région, petit exercice après chaque leçon | Rien | Stratégie de contenu, à décider (coût, droits des manuels) |
| 6 tuteurs avec leur style et leur voix, changeables en pleine leçon | 4 tuteurs + Gribou ; changement possible dans les réglages | — |
| Corrections : la voix ne grésille plus quand le micro est actif (iPhone) ; boutons du bas qui ne se chevauchent plus sur téléphone | À vérifier sur téléphone | Ajouter au prochain essai sur téléphone |

## Comment ils obtiennent leur fluidité (observé dans le navigateur, 11/12 3 h 15)

J'ai lancé une leçon « Pourquoi le ciel est bleu ? » et posé une question tapée (« pourquoi pas violet alors ? »). Les mesures viennent des requêtes réseau vues par la page (Resource Timing), plus une écoute des envois WebSocket. Ce qui suit est **déduit** de ces requêtes, pas lu dans leur code.

1. **Le tour en flux** : chaque avancée de la leçon est un `POST /api/turn` en HTTP/2. Son **premier octet arrive en 150 à 230 ms**, puis la réponse coule pendant 1 à 18 s. Le tableau et le texte s'affichent donc au fil de la génération, morceau par morceau, et non après la réponse entière. La leçon avance par **petits tours** enchaînés (un `/api/turn` d'environ 1 s, puis le suivant), pas par grosses étapes. Chaque tour envoie une trace (`/api/turn/trace`), comme nos traces de Q1.
2. **Leur propre serveur de voix** : `tts.ahaboard.ai/v1/speak`. Juste avant chaque tour, la page appelle `tts.ahaboard.ai/v1/warm` pour réveiller le serveur. Pour une question tapée, la voix a démarré **environ 2,9 s** après l'envoi : la décision part en flux et la voix commence sur la première phrase. Les phrases de leçon déjà dites sont gardées sur un stockage Cloudflare R2 (`voice-audio`) et resservies.
3. **Reconnaissance vocale en flux chez Soniox** : la page récupère un jeton (`/api/stt-token`), puis ouvre `wss://stt-rt.soniox.com` directement depuis le navigateur. C'est un service payant en temps réel, et non la reconnaissance du navigateur : la qualité est la même sur tous les navigateurs, et le texte provisoire arrive tout de suite. Le micro reste ouvert pendant toute la leçon.
4. **Peu d'appels, tous courts** : `events` (lu toutes les 2 à 3 s), `heartbeat`, `presence`, `live`. Hors tours, aucune requête ne dépasse 300 ms. Le site est servi depuis un CDN (`static.ahaboard.ai`) et KaTeX est chargé d'avance.
5. **Le temps de réaction se cache** : une phrase immédiate (« Ça marche », « Pas de souci », « Très bonne question ») arrive en 2 à 3 s, puis le contenu suit. C'est la même idée que notre première phrase envoyée tôt (S13r), mais avec une voix et un tour plus rapides.

**Pour Griboard, dans l'ordre :**
1. **Tours plus petits et en flux jusqu'au tableau** : chaque temps d'une étape s'affiche et se dit dès qu'il est validé (C4 le fait déjà pour le 1er temps de l'étape 1 seulement), sans attendre l'étape entière. Une réponse à une question part aussi en flux, temps par temps.
2. **Voix** : réveiller le fournisseur avant chaque tour, et commencer la voix sur la 1re phrase validée. Mesurer notre délai réel jusqu'au 1er son (Q1). Un serveur de voix à nous est à étudier plus tard (coût, qualité en français).
3. **Reconnaissance en flux** (Soniox, Deepgram, Gladia, ou Voxtral en temps réel) : à étudier pour la qualité et les navigateurs sans reconnaissance (Firefox, Brave). Le coût est à la minute.
4. **Le navigateur ne doit jamais geler** : c'est A2 qui s'en charge, avec la mesure des gels.

## Prix et derniers essais (11/12 3 h 20)

- **Prix** (fenêtre « Continuez avec Plus ») :
  - **gratuit** : 2 leçons par jour de 10 min, documents jusqu'à 20 pages, questions « limitées » ;
  - **Plus** : leçons illimitées et sans limite de durée, 2 000 pages, tableau téléchargeable ; **12,99 € par semaine**, **68,99 € par trimestre** (5,31 € par semaine) ou **145,99 € par an** (2,80 € par semaine).

  Il y a aussi un bouton « Montrer à mes parents » et jusqu'à −30 % chacun en groupe. Un tableau compare avec un « prof particulier » (à la séance, sur rendez-vous, sans quiz). Chez nous : 6,99 / 12,99 / 24,99 € par mois avec des minutes. Leur annuel revient à environ 12,20 € par mois, sans limite.
- **Devoirs** (« Résous 3x − 7 = 11 ») : le tuteur entoure le −7, écrit les étapes (isoler, trouver, vérifier) et pose une question à choix (« quelle opération des deux côtés ? »). Il ne donne pas la réponse.
- **Deux blocages vus chez eux** :
  - « Pourquoi le ciel est bleu ? » : seul le titre était au tableau après 30 s, et rien de plus ;
  - dans Devoirs, une réponse tapée (« on ajoute 7 donc 3x = 18 ») n'a reçu **aucune réaction en 17 s**.

  Les deux fois, le micro était ouvert et sa barre bougeait. Le compte n'avait plus que 4 minutes gratuites, ce qui a pu jouer. Leur fluidité n'est donc pas parfaite non plus.
