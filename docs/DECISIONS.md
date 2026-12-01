# Décisions

Une section par bloc, remplie avec Redouane dans le chat Claude **avant** le premier prompt du bloc. Les décisions produit générales sont dans `docs/SPEC.md`.

## Général (29/11/2026)

- Nouveau dépôt `redouanend/griboard`, séparé de Carrieretudes.
- Moteur de tableau **réécrit de zéro** : rien n'est copié du dépôt Carrieretudes.
- Front JS moderne : Next.js + TypeScript ; API FastAPI.
- **Fusion des branches** : depuis S01, Claude (dans le chat) vérifie chaque branche de session puis la fusionne lui-même dans `main` (décision du 29/11/2026).
- Sessions de moins de 150k tokens ; les choix de chaque bloc se font dans le chat Claude, et le prompt donné à Claude Code les contient déjà (pas de questions de cadrage dans Claude Code).
- **Premier prototype = produit complet** (S01 à S31, décision du 29/11/2026) : Redouane enchaîne les sessions ; plus de coupure entre « prototype » et « après le prototype ».
- Recette du rendu sans dépense d'API d'abord : prompt du scénario mis au point à la main dans claude.ai, JSON collé dans le lecteur `/dev/lecteur` ; ensuite seulement l'API, avec une comparaison des modèles (Haiku, Sonnet, Opus).

## Bloc A — Fondations (29/11/2026)

- Dépôt créé vide par Redouane ; docs de départ poussées par Claude, puis session S01.
- Front : **Next.js** (pages publiques référencées, leçons partagées).
- Machine de dev : **Windows, PowerShell**.
- CI **légère** : tests unitaires + build à chaque push ; e2e Playwright seulement à la demande.

## Concurrence et inspiration visuelle (29/11/2026)

- **ahaboard** (ahaboard.ai, lancé le 27/10/2026) fait presque le même produit : tuteur IA qui parle et dessine au tableau, modes Topic / Exam Prep / Homework, photo, voix, PDF, liens ; freemium (2 leçons gratuites), offre Plus, réduction en groupe jusqu'à 30 %. À suivre de près.
- **Inspiration visuelle** pour l'accueil : fond crème chaud, accent jaune doux, un avatar du tuteur qui pose la question (« Qu'est-ce que tu veux apprendre ? »), trois grandes cartes de mode, un champ avec « Ajouter un fichier » et glisser-déposer, puis « Tableaux récents » avec « Continuer ». On s'en inspire (ambiance, hiérarchie), sans copier leur mise en page, leur avatar ni leurs textes.
- **whiteboard-ai-tutor** (open source, licence MIT) : protocole de tutorat au tableau + banc d'essai de 6 LLM. À regarder avant S08 (comparaison des modèles).
- Différences à garder : chiffres justes (équations et calculs refaits en code), scènes vivantes à variables liées, français d'abord, avec les termes techniques en anglais seulement quand le domaine les emploie ainsi (ex. IA : gradient descent, overfitting ; pas en chimie ni en droit), crédits avec ou sans voix.

## Formats d'entrée (29/11/2026)

- Acceptés dans Mon exercice et Mon examen, **dès le prototype** (session S10) : photo, PDF, slides (PowerPoint), Word et texte (.docx, .txt, .md), liens de pages web (texte de la page récupéré), liens YouTube (transcription).
- Tout contenu récupéré est une donnée, jamais une consigne (injection de prompt).
- **Liens YouTube (décision du 29/11/2026)** : on ne télécharge rien nous-mêmes ; le lien est envoyé à **Gemini**, qui lit les vidéos publiques et rend un résumé structuré (notions, formules, exemples), traité ensuite comme un PDF. Outils non officiels de récupération des sous-titres écartés (conditions de YouTube).
  - Coût maîtrisé : lecture en **basse résolution et à faible fréquence d'images** par défaut (une image toutes les 5 à 10 s) ; **durée maximale** (≈ 60 min, au-delà l'élève choisit un extrait) ; lecture **décomptée en crédits selon la durée**, affichée avant de lancer ; **résumé gardé par vidéo** (même vidéo = pas relue ni repayée).
  - Ordre de grandeur (prix Gemini 3.x Flash : 0,75 $ par million de jetons en entrée jusqu'au 31/12/2026, 1,5 $ ensuite) : 20 min de vidéo ≈ 0,25–0,50 $ en réglages par défaut, ≈ 0,05–0,10 $ avec les réglages ci-dessus (à mesurer en S10).
  - **Transcription collée par l'élève** : toujours possible, presque gratuite, proposée en premier pour les vidéos longues et en secours si le lien échoue (vidéo privée ou non répertoriée).

## Déroulé d'une leçon (29/11/2026)

- Question de l'élève en cours de leçon : **selon la question** — courte : réponse orale + annotation au tableau (Haiku) ; demande un schéma : mini-scène insérée (Sonnet, crédits décomptés), puis reprise.
- Arrêts en Mon exercice : **l'élève choisit** avant de lancer, « Guide-moi » (chaque étape) ou « Explique-moi » (2 à 4 étapes clés).
- Navigation : pause, retour, vitesse et **« Passer » partout**, questions comprises (l'étape et sa réponse sont montrées).
- Devoirs notés : **aucune limite** dans le produit ; les CGU disent que l'élève est seul responsable du respect des règles de son établissement.
- Plus tard, avec des licences pour les écoles : option possible pour bloquer « Passer » ou les solutions sur les devoirs, réglée par l'école (à voir).

## Identité visuelle (29/11/2026, en cours)

- Ambiance : **tableau blanc lumineux** (fond blanc cassé #FAFAF7, feutres pastel sur le tableau).
- Couleur signature : **turquoise** #0E8C96 (teinte claire #DDF2F3) pour les boutons, l'onglet actif, les liens, la progression. Les couleurs du tableau restent pastel et séparées de la marque.
- Thèmes **clair et sombre**, qui suivent l'appareil par défaut.
- Les maquettes montrées servaient à juger le thème, pas la mise en page de l'accueil (dessinée plus tard).
- Tuteur : **mascotte feutre turquoise**, pas enfantine (traits simples, pas de joues roses), petite, dans un coin, qui ne cache jamais le tableau (repliable) ; elle sert aussi de logo. Pendant le tracé, on voit le feutre dessiner. Dessin final à soigner (graphiste possible).
- Écriture du tableau : **au choix de l'élève dans ses paramètres** : Shadows Into Light Two (par défaut), Kalam, Caveat penchée, et une option « lisible » non manuscrite (type Lexend, accessibilité et dyslexie). Formules en MathJax. Le validateur mesure avec la police la plus large ; le navigateur revérifie avec la police choisie ; les exports utilisent la police de l'élève.
- Couleurs des feutres : **libres**, le modèle est encouragé à être créatif et à choisir la couleur selon ce qu'il dessine (eau, camion, arbre…). Garde-fous dans le validateur : contraste minimal vérifié sur tableau clair et sur tableau sombre, version sombre calculée automatiquement si besoin. Le nuancier par objet sert d'exemples dans le prompt, pas de liste fermée.
- **Fiche collée** : élément du tableau en forme de feuille scotchée, légèrement penchée (énoncé, rappel de formule, croquis de départ), sur le côté sans gêner le tableau.
- **Chevauchements : tolérance zéro** quand ce n'est pas voulu. Une superposition voulue (étiquette sur une courbe, eau dans le cône) est déclarée dans le scénario. Contrôle à trois niveaux : validateur avec les vraies métriques de la police, vérification sur toute la durée des animations (un camion qui passe sur une étiquette), contrôle des boîtes réelles dans le navigateur après rendu ; captures Playwright sur les 16 énoncés de la recette.
- Mascotte : **Gribou**, un gribouillis vivant turquoise (nom provisoire). Il ne se balade pas sur le tableau : pendant le tracé, seul le trait apparaît, avec une pointe de feutre turquoise au bout. Gribou reste petit dans un coin, repliable, réagit (juste, erreur, fin de leçon), et pointe un élément aux moments clés sans le cacher. Héros de l'accueil, des chargements et des vidéos. Dessin : **le croquis tel quel** (`docs/design/gribou.svg`), pas de graphiste. Ses expressions (content, perplexe, applaudit, pointe) seront des variantes du même SVG, faites en code.

## Écran de leçon (29/11/2026)

- Pendant les animations, **le tableau occupe toute la page** ; bouton **plein écran** (ordinateur, Android) ; sur iPhone, qui ne permet pas le vrai plein écran d'une page, interface masquée en paysage et site ajoutable à l'écran d'accueil.
- Échanges : **question du tuteur et QCM écrits sur le tableau** (encadré « À toi », choix cliquables, repris dans les exports) ; **barre en bas** pour répondre librement ou poser une question (apparaît quand le tableau s'arrête ou au toucher de la bulle, cachée pendant l'animation) ; **historique** en panneau qui se déplie à la demande.
- **Sous-titre en direct** : dans une **bande réservée en bas du tableau** (environ 8 % de la hauteur) où le scénario ne dessine jamais (règle du validateur), une ligne sur ordinateur et 2 au plus sur téléphone, en petite pilule discrète comme dans la vidéo de référence, cachée quand le tuteur ne parle pas, au-dessus de la barre quand elle est ouverte, masquable. Effet karaoké : les mots foncent au moment où la voix les dit, ceux à venir restent clairs.
- Synchronisation mot à mot : il faut l'instant de chaque mot dans l'audio. À vérifier en S11 si la voix Gemini le fournit ; sinon, horodater une fois le fichier audio par reconnaissance vocale et le garder en cache (repli : estimation par la longueur des mots).
- Les croquis montrés dans le chat sont des maquettes de placement, pas le niveau visé : la qualité des schémas se juge sur les deux scènes de référence (cône, pont), qui doivent être au moins aussi réussies que dans la vidéo avant de passer au bloc suivant.

## Prix (29/11/2026)

- **Trois offres** : Pass 2 semaines 4,99 € (40 crédits, achat unique), Mensuel 9,99 € (85 crédits), Intensif 19,99 € (190 crédits). Coût IA ≈ 40 % du prix dans le pire cas ; reste ≈ 32–36 % après URSSAF (21,2 %) et Stripe.
- Pas d'illimité au lancement (risque de perte sur les gros utilisateurs, et « illimité » plafonné bas = pratique trompeuse) ; à réétudier avec les données réelles.
- Calcul complet : section « Coûts et crédits » du doc Claude et de `docs/SPEC.md`.

## Mon examen et longs PDF (29/11/2026)

- **Génération à la demande** : le plan du cours (chapitres, estimation des crédits par leçon) est montré d'abord ; une leçon n'est créée et décomptée que quand l'élève l'ouvre.
- **Longueur décidée par le modèle selon la difficulté** de la notion, de l'exercice ou du chapitre, de façon réaliste, sans bâcler ; l'estimation de durée et de crédits est affichée avant de lancer.
- Longs PDF : texte extrait par le site ; pages en image seulement si schémas ou scan ; Haiku découpe le cours une fois en chapitres et notions ; chaque leçon ne reçoit que son chapitre ; limite de pages pour les PDF scannés.
- Crédits API du plan Max de Redouane (100 $/mois) : utilisables pour les 10 minutes offertes et la recette S08 ; promotionnels, le modèle économique n'en dépend pas.

## Points ouverts tranchés (29/11/2026)

- Pas de test de marché avant de coder (décision de Redouane). Concurrent ahaboard : nombre de clients non public ; offre gratuite généreuse (30 min offertes, puis 2 leçons de 10 min par jour, payant illimité) → notre argument doit être la qualité, pas le prix.
- **Génération progressive** : la leçon démarre sur la 1re étape pendant que les suivantes s'écrivent (à intégrer au format du scénario, bloc B).
- Téléphone : site en vertical, **leçon en paysage** avec un écran « Tourne ton téléphone » au démarrage (validé). Export MP4 vertical pour TikTok (tableau au centre, sous-titre en grand).
- **Abus** : 10 minutes offertes liées au compte Google ; e-mail vérifié, adresses jetables refusées, limite d'essais par appareil et par connexion ; plafond d'échanges par leçon (≈ 30) ; tuteur recentré sur la leçon (hors sujet → proposer une nouvelle leçon, décomptée) ; contenus inappropriés refusés et signalés.
- **Page admin** : coût réel par leçon et par minute, conversion des essais en payants, élèves qui reviennent la semaine suivante.
- **Fournisseurs interchangeables** : un seul emplacement dans le code par service (modèles, voix, reconnaissance vocale), réglé par configuration.
- Disponibilité de Redouane pendant le PFE : gérée par Redouane.

## Baisse des coûts (29/11/2026)

- Tester des **modèles moins chers ou open source** pour le scénario et les échanges (S08), et des **voix moins chères** (S11), avec les mêmes 16 énoncés et la même grille de qualité. Un modèle bon marché n'est retenu que s'il tient la qualité ; mélange possible selon la difficulté.
- Mesurer les **minutes réellement générées** dans une leçon typique (S15) et la part de la bibliothèque, pour recaler les crédits et éventuellement élargir l'offre gratuite.
- Prix d'ahaboard relevés en octobre 2026 (dollars australiens) : 15,99 A$ par semaine, 82,99 A$ tous les 3 mois, 174,99 A$ par an, illimité ; gratuit : 30 min puis 2 leçons de 10 min par jour.
- **Voix** : critère éliminatoire, pas de voix « robot ». Test d'écoute à l'aveugle en S11 ; une voix moins chère n'est retenue que si elle est jugée aussi agréable.
- **Contenu toujours complet** : la longueur suit la difficulté ; les crédits comptent les minutes générées, jamais le temps de réflexion de l'élève. Mon exercice contient plus d'attente que Une notion et Mon examen ; le rapport réel par mode sera mesuré en S15.
- **Offre gratuite et crédits API du plan Max (100 $/mois)**, piste à décider après S08 : essai de 10 min avec le meilleur modèle (première impression) ; ensuite une petite offre gratuite quotidienne avec un modèle moins cher, sans voix, payée par ces crédits et coupée quand le budget du mois est atteint ; offres payantes avec le meilleur modèle et la voix. La version gratuite doit rester correcte, juste moins riche.
- Objectif : **si la baisse des coûts fonctionne (S08, S11, S15), élargir l'offre gratuite**, en gardant la marge des offres payantes.
- **Au lancement : les offres à crédits prévues** (Pass 4,99 €, Mensuel 9,99 €, Intensif 19,99 €). Des offres limitées par jour à la place des crédits seront étudiées après les mesures de S08, S11 et S15 : elles ne sont rentables dans le pire cas que si le coût par minute baisse fortement (modèle et voix moins chers).
- **Préférence de Redouane : crédits limités par jour** (remis à zéro chaque jour, 1 crédit par minute sans voix, 2 avec voix). La comparaison et la réduction des coûts (autres modèles, voix moins chères) commencent dès la phase de test (S07 à S15), pour choisir avant le lancement entre crédits mensuels et crédits quotidiens.
- Contrainte des crédits quotidiens : la limite du jour doit couvrir la leçon la plus longue courante (un exercice complexe avec voix ≈ 20 crédits), sinon prévoir qu'une leçon commencée se termine en empruntant sur le lendemain.
- **Si les crédits quotidiens passent** : (1) **réserve** — 50 % des crédits non utilisés d'un jour vont dans une réserve, plafonnée à 2 jours de crédits ou plus (à fixer avec les vrais coûts, sans jamais baisser la qualité), valable jusqu'à la fin de la période payée ; (2) **dépassement** — une leçon commencée se termine toujours, d'abord sur la réserve, puis en empruntant jusqu'à 1 jour de crédits sur le lendemain. Le total consommé sur la période ne dépasse jamais les crédits payés : la marge du pire cas ne change pas ; seule la marge de l'usage réaliste baisse un peu (≈ 5 points, à mesurer).
- **Objectif : garder les prix 4,99 € / 9,99 € / 19,99 €** avec des crédits quotidiens (cible : 20 / 25 / 50 crédits par jour), ce qui suppose une forte baisse des coûts (≈ 0,005 € par crédit dans le pire cas). Si la baisse n'est que modérée : Pass 6,99 €, Mensuel 11,99 à 14,99 €, Intensif 24,99 €.
- **Budget de l'offre gratuite** : les 100 $ mensuels de crédits API du plan Max servent de budget gratuit (en pratique, une réduction sur la facture Claude). Le site suit ce que coûtent les essais et l'offre gratuite ; budget atteint → **à décider plus tard**, une fois le produit fini : passer l'offre gratuite sur des modèles moins chers, et/ou la faire couvrir par les revenus des abonnements si ils le permettent (pas de pause automatique décidée). Les abonnés payants sont toujours servis. Appels Claude en direct chez Anthropic (cache des prompts, pas de frais) ; autres modèles via OpenRouter, avec « aucune conservation des données » activé.
- **Principe de l'offre gratuite** : elle fait goûter le produit, elle ne suffit pas à un usage régulier. Un élève qui s'en sert souvent (sans abus) doit avoir besoin de payer. Retenu : **limite hebdomadaire de crédits** (pas quotidienne), consommée selon la complexité de ce que fait l'élève (mêmes règles de crédits) ; assez pour goûter de temps en temps à un exercice long, pas assez pour s'en contenter. **Réservés aux abonnés** : Mon examen et l'export MP4 ; les exercices longs restent accessibles dans la limite hebdomadaire. Voix **comprise dans le gratuit** (2 crédits par minute, donc la semaine passe plus vite). Tout ce réglage sera revu selon les coûts réels et leur baisse ; montant exact fixé une fois le produit fini.
- **Structure préférée pour les abonnements : limite par semaine + limite par jour** (comme Claude). Quota principal par semaine, renouvelé chaque semaine ; limite du jour plus large que la part d'une journée (≈ 2×) pour permettre les grosses journées sans vider la semaine en une fois. Remplace la réserve et le dépassement des crédits quotidiens. Cible avec forte baisse des coûts : Pass 140/sem et 40/jour, Mensuel 175/sem et 50/jour, Intensif 350/sem et 100/jour (marge du pire cas 32–40 %). Avec les coûts actuels, le Mensuel ne permettrait que ≈ 18 crédits par semaine. Montants fixés après les mesures.
- **Écarté** : gabarits de scènes calculés par le code que le modèle se contenterait de paramétrer, et cache de leçons « proches » d'une leçon déjà faite. Le dessin reste libre et chaque leçon est générée pour la demande de l'élève (la bibliothèque ne reprend que les demandes identiques).
- **Gemini (modèles et voix) : utilisé quand même** (décision de Redouane), malgré la clause des conditions de l'API Gemini qui interdit les services « susceptibles d'être utilisés par des moins de 18 ans ». Risque connu : suspension de l'accès par Google en cas de contrôle. Parade : Gemini reste remplaçable par configuration (règle des fournisseurs interchangeables), avec une voix et un modèle de repli testés et prêts (S08, S11).

## Nom (29/11/2026)

- **Nom du produit : Griboard** ; **mascotte : Gribou**. Remplace le nom de travail « Tuteur au tableau ». Aucun usage existant trouvé pour « griboard » (recherche du 29/11/2026) ; proche de « gridboard » (correction automatique possible au début).
- À faire avant de communiquer : vérifier le domaine (griboard.ai, .app, .fr, .com) et l'INPI (classes éducation et logiciel). Risque connu : le suffixe « -board » rapproche le nom d'ahaboard.
- **Logo : piste B** du canevas Claude Design « Griboard — logo » (https://claude.ai/artifact/Xr1b2kfkwWBqN1TtaAJmVX) : « Griboard » écrit en Shadows Into Light Two (police libre, licence OFL), souligné d'un trait de feutre turquoise #0E8C96. Gribou reste la mascotte à côté.
- **Déclinaisons** (même canevas, artboard « Declinaisons ») : logo sombre = « Griboard » couleur craie #EEEBE3 sur #14201F, trait turquoise éclairci #3FB8C2 ; **icône réseaux et favicon = carré turquoise avec Gribou au centre** (rond pour TikTok/Instagram) ; en 32 et 16 px, Gribou simplifié (tête et yeux).

## Accueil et parcours (29/11/2026)

- Maquettes : canevas Claude Design « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8). Trois pistes montrées (A tableau d'abord, B Gribou te parle, C aperçu en direct) ; **retenu : A avec le bas de B** (artboard « 1 — Accueil retenu »).
- Accueil : fond quadrillé léger, grand titre manuscrit souligné au feutre turquoise, **qui change selon le mode** (« Un exercice qui coince ? On le refait au tableau. » / « Une notion qui reste floue ? On la dessine au tableau. » / « Un examen qui approche ? On révise au tableau. »), avec la phrase d'accroche et l'exemple du champ ; sélecteur des 3 modes ; champ avec Photo/PDF/cours, Lien ou YouTube, interrupteur Voix et coût par minute ; « Gratuit pour commencer, sans carte bancaire » ; idées en post-it ; « comment ça marche » en 3 étapes.
- Après « Commencer » : écran **« Ton tableau est prêt »** (Gribou dans une bulle, carte cliquable avec aperçu et bouton lecture, durée, pauses, crédits estimés, étapes prêtes ou en préparation grâce à la génération progressive, choix Guide-moi / Explique-moi, « Passer sans voix »).
- **Leçon** : tableau en pleine page, fiche de l'énoncé collée, encadré « À toi » (réponse écrite, micro, QCM, Indice, Passer), Gribou petit et repliable, sous-titre karaoké en bas, barre : lecture, progression par étapes, vitesse, sous-titres, « Explique-moi autrement », « J'ai une question » ; en haut : retour, titre, étape, « Signaler une erreur », plein écran.
- **Mes tableaux** : « Reprendre où tu t'es arrêté », recherche, filtres (Tous, Mes exercices, Notions, Examens), cartes avec la formule clé manuscrite, mode, date, statut ou score du quiz, Revoir / Fiches / Exporter ; un examen = un tableau avec ses chapitres. Solde affiché en haut : « 84 crédits · 42 min avec voix ou 84 min sans ».
- « Explique-moi autrement » garde ce nom : mini-scène qui réexplique l'étape en cours autrement (autre analogie, schéma, exemple chiffré, étapes plus petites), puis reprise (S13).

## Requêtes simultanées et capacité (29/11/2026)

- Les limites de débit des fournisseurs (requêtes, jetons d'entrée et de sortie par minute, selon le palier du compte) sont respectées **par notre serveur**, pas découvertes par des erreurs : limiteur par fournisseur dans le module d'adaptation (appels en cours + jetons par minute), délai maximal, nouvelles tentatives espacées (en suivant `retry-after`) sur 429 et 5xx.
- **File d'attente avec priorités** : 1) échanges en direct (réponse de l'élève, indice, question), 2) génération des leçons regardées, étape suivante d'abord, 3) voix des étapes, 4) pré-génération de la bibliothèque (Batch API, hors limites temps réel).
- **Une génération active par élève** (réglable par offre) ; plafond d'échanges par leçon (déjà prévu) ; anti-abus par compte.
- Saturation : l'élève voit « Gribou finit un autre tableau » avec sa place et l'attente estimée ; jamais d'échec muet ; rien n'est décompté pour une leçon ratée. Si la file dépasse un seuil, **bascule vers le fournisseur de repli** (déjà exigé pour Gemini).
- Réduction de charge : cache des voix par hash, bibliothèque réutilisée, génération progressive (l'élève regarde pendant que la suite s'écrit).
- Serveur : FastAPI asynchrone, streaming (SSE), pool de connexions Postgres dimensionné ; **limiteur partagé (Redis) dès qu'il y a plusieurs processus** (bloc L).
- Objectif de départ, à recaler avec les mesures : **100 leçons en génération simultanée, 1 000 élèves connectés** sur un VPS. Test de charge avec des fournisseurs simulés (latences réalistes) en S15 (petit) et au bloc L (complet).
- **Limites Anthropic relevées le 29/11/2026** (niveau « Start », organisation entière, par groupe de modèles) : 2 M jetons d'entrée / min, 400 k jetons de sortie / min, 4 000 requêtes / min. Avec ≈ 3 500 jetons de sortie par minute de leçon, la sortie permet ≈ 110 minutes de leçon générées par minute : assez pour l'objectif de 100 leçons en génération simultanée. Ces limites sont partagées avec Carrieretudes (même organisation) ; S08 les met en configuration et peut réserver une part au workspace griboard.
- Avant le lancement : monter les paliers d'API (Anthropic, Google, OpenRouter) et demander les hausses de quota nécessaires ; suivre file, attente, erreurs 429 et bascules dans la page admin.

## Bloc B — Format du scénario (29/11/2026)

- **Placement mixte** : le texte et les formules sont rangés par le code dans des **zones nommées** (le modèle dit dans quelle zone, ou à côté de quel élément) ; les dessins (formes, courbes, schémas) sont en **coordonnées libres**. Moins de chevauchements et de jetons.
- **Tableau virtuel en paysage partout** : 1600 × 900 (16:9), mis à l'échelle de l'écran ; mêmes rendus et mêmes exports sur ordinateur et téléphone.
- **Tableau plein → nouveau tableau** : le modèle décide quand passer à un nouveau tableau. L'ancien **se rétracte en miniature en haut à gauche** du nouveau ; on peut masquer ou afficher les miniatures ; un clic rouvre l'ancien tableau en grand, une croix le rétracte. Plusieurs anciens tableaux **s'empilent** ; un clic sur la pile les déroule pour choisir celui à afficher. Le coin haut gauche est donc **réservé** (rien n'y est dessiné) sur tous les tableaux sauf le premier, comme la bande du sous-titre en bas.
- **Synchronisation par phrase** : chaque étape est découpée en **temps** : une phrase dite + ce qui se dessine pendant qu'elle est dite.
- Délais dépassés (*timeouts*) : **une seule nouvelle tentative**, ajoutée avec les vrais adaptateurs en S08 (avant le premier morceau en streaming).
- Valeurs du format en anglais (`explain`, `exercise`…) : **gardées** (décision après S02).
- Solution montrée (élève qui passe ou échoue deux fois) : ses éléments **restent au tableau**.
- **Fiche collée repliable en coin** : repliée dans un coin réservé en haut à droite sur tous les tableaux, dépliée par-dessus le tableau au moment où elle est introduite puis à la demande (clic). Remplace « en haut du côté choisi ».
- **Chevauchement non déclaré** : le code corrige lui-même les petits cas (déplacer une étiquette, un texte ancré, changer de zone) et ne renvoie au modèle que le reste, avec une suggestion chiffrée.
- Validateur découpé en **S03** (géométrie) et **S03b** (contraste, LaTeX, SymPy, réponses, endpoint) : 32 sessions au total.
- Après S03 : fiche collée avec `open` (booléen) au lieu de `open_at` ; conventions du rejeu validées (encadré « À toi » effacé en fin d'étape, place d'une solution gardée même non montrée, variable libre dans sa plage après une horloge, zone qui ne remonte pas après un effacement) ; tests du validateur ≈ 10 s acceptés.
- **Nombres écrits en dur** : chaque nombre calculé écrit dans un texte ou une formule porte un `check` vérifié par SymPy (construit depuis le parseur maison, jamais `sympify`), sinon il s'affiche en valeur vivante `{{…}}` (S03b).
- Après S03b : validés tels quels — seules les formes pleines (même couleur que leur trait) doivent atteindre 3:1 en remplissage, les autres remplissages sont décoratifs ; correction automatique d'une couleur si la luminosité baisse de 0,25 au plus en gardant au moins la moitié de la saturation ; champs `header.consts` et `answer.expr` ; tolérance par défaut d'un `check` = une demi-unité du dernier chiffre écrit ; liste d'unités connues (une unité hors liste : omettre `unit`). Fonds : clair #FAFAF7, sombre #1E232A.

## Bloc C — Lecteur du tableau (29/11/2026)

- **Texte révélé au feutre** : chaque texte se découvre de gauche à droite, la pointe du feutre turquoise avance au bout ; formules MathJax révélées de la même façon.
- **Dessins tracés au feutre** : chaque trait se trace à la vitesse de la voix ; les surfaces se remplissent après leur contour. Le champ `fade` du format reste possible pour un remplissage ou un élément qui doit apparaître en fondu (eau, zone colorée).
- **Leçon sans voix** : durée de chaque temps calculée sur la longueur de la phrase (vitesse de lecture, réglable avec la vitesse de lecture du lecteur) ; **mode « pas à pas »** dans les réglages (chaque temps attend un clic ou « Suivant »).
- **Bruit de feutre** discret pendant le tracé, sous la voix, désactivable dans les réglages (S06).
- Après S04 : rythme sans voix par défaut 15 caractères par seconde, 1,5 s au moins par temps, 85 % du temps pour les actions (à revoir à l'usage) ; fiche dépliée 560 px en haut à droite, légèrement penchée ; route `/scenario/preparer` (mise en page résolue) séparée de `/scenario/valider`.
- **Retours sur les captures de S04** (`docs/retours/S04-captures.md`), à traiter en S06 : cadres de debug et coins réservés invisibles hors mode développeur ; versions sombres des remplissages lumineuses (teinte et saturation gardées, jamais « boueuses ») ; vrai signe moins « − » ; indices-mots en `\text{…}`.
- **Formules en police mathématique ronde** (sans empattements, type Fira) pour s'accorder avec le feutre, si MathJax la propose ; sinon TeX. Le calibrage de la mesure LaTeX (S03b) est refait avec cette police.
- **Niveau visuel** (après les captures de S04, références dans `docs/design/references/`) : session **S05b** ajoutée. Trait « fait main » **léger** (légère irrégularité, petits dépassements, épaisseur qui varie un peu).
- **Formules** : le moins cher — égalités simples écrites **à la main** en texte ; police mathématique ronde seulement pour fractions, racines, intégrales, sommes, matrices.
- **Symboles** : dessin libre + bibliothèque de symboles normalisés par domaine (génie civil et mécanique d'abord : appui simple, à rouleaux, articulation, encastrement, charges ponctuelle et répartie, moment, treillis…) **et** symboles définis par le scénario lui-même (dessinés une fois, réutilisés) pour ne jamais être bloqué par un symbole manquant. La bibliothèque grandit domaine par domaine (liste à compléter dans `docs/SYMBOLES.md`, bloc H).
- **Imager les mots** (décision du 29/11/2026) : dans les animations, les éléments de l'énoncé et du récit sont **illustrés par des croquis**, pas seulement écrits. Exemples : en probabilités, « 30 % de vieux, 70 % de jeunes » → un bonhomme âgé et un bonhomme jeune (et leurs effectifs) ; en histoire, les acteurs, lieux et événements en croquis (roi, soldat, navire, ville, traité). Règle pour le prompt du modèle (S07) et besoin d'une large bibliothèque de **pictogrammes** (personnages et leurs variantes, objets du quotidien, lieux, véhicules, animaux…) en plus des symboles techniques.
- **Inventaire des symboles par recherche** : la liste de `docs/SYMBOLES.md` est trop courte ; elle sera refaite à partir de ce que dessinent les corrigés d'exercices et les manuels de chaque domaine (recherche du 29/11/2026, rapport dans `docs/recherche/`).

## Bibliothèque visuelle (recherche du 29/11/2026, `docs/recherche/symboles-par-domaine.md`)

- **Sept couches**, du plus exact au plus libre : primitives de tracé ; moteurs paramétrés (tableaux, arbres et graphes, boîtes et flèches, frises, cartes avec légende, circuits, schémas-blocs, diagrammes thermodynamiques) ; symboles normalisés `lib:` (liaisons ISO 3952, dipôles CEI 60617, SGH, ISO 5807, figurés de croquis…) ; bonhomme paramétrable avec accessoires, foule et grille de silhouettes ; ≈ 450 pictogrammes faits une fois hors ligne ; symboles définis par le scénario ; dessin libre sous gabarit.
- **S05c ajoutée avant S07** : moteurs transverses (décision de Redouane). Bloc H étendu (S16–S23) avec les bibliothèques par domaine ; blocs suivants renumérotés (I S24–S26, J S27–S30, K S31–S32, L S33–S35).
- **Personnages réels** : bonhomme générique avec accessoire d'époque et étiquette du nom, jamais de visage reconnaissable.
- **Symboles extrémistes** : étiquette texte (« drapeau nazi »), jamais dessinés ; règle dans le prompt et le validateur.
- **Drapeaux nationaux** : réels, vérifiés source par source et exacts pour l'époque.
- Validés tels que recommandés : électricité en **style CEI par défaut**, style américain en variante ; **OpenMoji exclu** (share-alike), ARASAAC, unDraw, Noun Project et Streamline gratuit exclus, socle CC0 / MIT / ISC (Open Peeps, Humaaans, Openclipart, Tabler, Phosphor, Iconoir, Lucide) ; logos officiels remplacés par des versions génériques ; scènes sensibles traitées sobrement, sans violence graphique ; droit français : balance et glaive plutôt que marteau de juge ; musique plus tard.
- Priorités P1/P2/P3 à **mesurer** en S07 sur les 16 énoncés et quelques annales.
- **Fabrication de la bibliothèque dans le chat Claude** (pas par l'API) : après S05b (format fixé), Claude dessine les symboles par lots de 30 à 50, domaine par domaine, rend une planche d'aperçu, Redouane relit, Claude corrige, vérifie avec le validateur et pousse sur `main` (mise à jour de `docs/SYMBOLES.md`). Ordre : symboles normalisés (génie civil, mécanique, électricité), bonhomme et accessoires, pictogrammes du quotidien, chimie et SVT, histoire-géographie. Une conversation par grand domaine dans le Projet.
- Après S05 : pendant une question, les mouvements s'arrêtent et reprennent après la réponse (l'élève n'est pas distrait) ; lissage `smooth` = smoothstep, à juger à l'œil ; fluidité sur vrai téléphone à mesurer en S06 (si besoin : mises à jour SVG directes hors React).
- Après S05b : format des symboles fixé (`api/app/scenario/symbols/*.json`, `library.py`, `use`, `header.symbols`), 33 symboles ; cône jamais plein dans l'exemple accepté ; intensité du trait fait main (1 par défaut) et luminosité des remplissages sombres à juger à l'œil ; **Playwright : seulement les pages touchées, un fichier à la fois** (mémoire limitée), règle ajoutée à `CLAUDE.md`.
- Après S05c : palette des registres et groupes (bleu, orange brûlé, vert, violet, remplissages pastel) gardée ; **bonhomme « femme » : seulement les cheveux par défaut**, vêtement (robe, pantalon) en paramètre facultatif, pour éviter un stéréotype ; titres penchés (−0,8°) et fiche en papier ligné à juger à l'œil ; pyramide tronquée acceptée.

## Bloc D — Génération (30/11/2026)

- **Recette sans API, jouée par Claude dans le chat du Projet** : Claude écrit les 16 scénarios en suivant uniquement `docs/PROMPT_SCENARIO.md` et les pousse dans `docs/recette/scenarios/` ; Redouane lance la recette sur son PC (validation, captures, rapport) et renvoie rapport et captures ; Claude note et corrige le prompt.
- **Seuil pour passer à l'API (S08)** : note moyenne ≥ 4/5, au moins 14/16 valides après 2 reprises au plus, aucun faux calcul.
- **Budget de la comparaison des modèles (S08) : 15 $** — présélection sur 8 énoncés, les 16 seulement pour les finalistes.
- Après S06 : bouton « Lancer la leçon » au départ (le son demande un geste) ; « ⇒ » écrit « donc » (absent des polices manuscrites) ; à juger à l'œil : volume et timbre du bruit de feutre, taille du sous-titre, rétraction 0,7 s, barre de réponse qui s'ouvre à chaque pause ; **fluidité sur vrai téléphone à mesurer par Redouane** (`/lecon/cone?fps=1`, marche à suivre dans `docs/LECTEUR.md`).
- Après S07 : exemples annexés au prompt `cone` et `probas` (biais connu : l'énoncé 2 est proche de `cone`, sa note sera flattée) ; recette en mode `explique`, sauf les énoncés 3 et 12 en `guide` ; palette par rôle acceptée ; dossier de la recette réglable par `RECETTE_DIR`.
- **Recette, 1re passe (30/11/2026)** : prompt v1 → 4/16 valides. Les erreurs étaient presque toutes de place (chevauchements, débordements) : le modèle ne connaissait pas l'emprise des symboles, des repères, des moteurs ni de l'encadré « À toi ». Reprises faites par Claude dans le chat avec le validateur complet (sans les calculs, vérifiés sur le PC) : 12/16 ; puis **prompt v2** (emprises mesurées, générées pour les symboles ; règles de rangement ; limites) et les 4 échecs réécrits de zéro avec v2 : **16/16 valides** côté géométrie.
- **Taille du prompt** : cible relevée de 8 000 à **9 500 jetons hors exemples** (v2 : ≈ 8 800). Le prompt est en cache : le surcoût est faible et la précision évite des reprises, qui coûtent plus cher.
- **Notation de la recette r2 (30/11/2026)** : 16/16 valides, aucun faux calcul, **note moyenne 3,8/5** (correcteur indépendant, `docs/recette/NOTES-r2.md`). Meilleures : cône, méthane, titrage, taxe (scènes vivantes) ; les notions illustrent moins. Seuil non atteint → **prompt v3** (chaque tableau garde une image, étiquettes collées à leur objet, scène cohérente aux bornes, pas d'affichage périmé, relecture de l'état final) et **session S07b** pour les défauts du lecteur et du validateur, puis régénération des leçons à 3,5 et moins et recette r3.
- **Barre de réponse ouverte : le tableau se réduit** (16:9 gardé, en haut) pour que la barre tienne dessous ; le sous-titre reste dans sa bande, caché pendant une pause ; rien ne recouvre jamais le dessin. Les corrections automatiques ne cassent jamais l'ordre de lecture d'une zone.
- **Recette r3 (30/11/2026)** : 16/16 valides, aucun faux calcul, **3,78/5** (nouveau correcteur indépendant, `docs/recette/NOTES-r3.md`) : même niveau qu'en r2, les notes d'une leçon varient d'une demi-note selon le correcteur. Choix de Redouane : **le mieux pour la qualité** → prompt **v4** (dernier tableau = synthèse visuelle, chaque idée clé se voit sur le dessin, bon pictogramme, annotations reliées, même arrondi partout), réécriture des leçons sous 4, **session S07c** (finitions du lecteur) et **recette r4** avant S08.
- Après S07c : **un surlignage s'efface à la fin de son étape** (il attire l'œil sur le moment ; correction du lecteur et de la règle du format à faire dans une prochaine session) ; en mode pas à pas, la fiche se replie aussi à la fin de son temps, un clic la rouvre (gardé).
- **Recette r4 (30/11/2026)** : 16/16 valides, aucun faux calcul, **4,00/5** (correcteur indépendant, `docs/recette/NOTES-r4.md`) : **seuil atteint**, passage à la génération par API. Restent à améliorer : lisibilité (étiquettes mal placées, 1 qui ressemble à l), notions abstraites encore peu imagées (15 à 3,5).
- **Découpage du bloc D (suite)** : **S07d** (chiffre 1 lisible, surlignage par étape) avant **S08** (code de génération par API, sans dépense) puis **S08b** (comparaison payée, 15 $).
- **Modèles comparés en S08b** : Claude (Haiku 5.5 effort bas, cascade Haiku → Sonnet avec le validateur, Sonnet 5.5, Opus 5.5 sur 4 énoncés), Gemini 3.8 Flash et 3.1 Flash-Lite, Mistral Large 4 (UE, via OpenRouter). GPT-6 Luna écarté (lent, erreurs factuelles).
- **Notation de la comparaison** : sur les captures, dans le chat, par un correcteur indépendant avec la grille de la recette (pas de juge automatique payé).
- Après S07d : chiffres des polices Shadows Into Light Two et Kalam dessinés avec Handlee et Patrick Hand (1 avec un nez) ; **une surface colorée posée sur un repère passe sous ses courbes et droites** (validé) ; courbes par morceaux : raccord lisse demandé dans le prompt.
- **S08b, résultats (01/12/2026, notation à l'aveugle, `docs/recette/comparaison/NOTES.md`, `NOTES-2.md`)** : Sonnet effort moyen 3,7–4,1/5, ≈ 0,09 $/min, 1re étape ≈ 128 s ; Sonnet effort bas 2,8/5, ≈ 0,07 $/min, ≈ 6 s ; Opus effort bas 4,1/5, ≈ 0,23 $/min, 14–143 s ; cascade Haiku → Sonnet 2,9/5 ; Haiku 2,6/5, 0,006 $/min ; Gemini 3.1 Flash-Lite 1,6/5 ; Gemini 3.8 Flash et Mistral Large 4 écartés (2/8 et 1/8 valides, Mistral très lent). La qualité du dessin vient de la réflexion.
- **Idée de Redouane retenue : duo architecte / exécutant** (S08c) : Sonnet (effort moyen) écrit un plan de scène court (`docs/PROMPT_PLAN.md`), Haiku écrit le JSON en le suivant (`docs/PROMPT_EXECUTANT.md`), étape par étape pour que la 1re étape arrive tôt ; reprise côté exécutant, escalade d'une étape à l'architecte. À mesurer et noter à l'aveugle contre Sonnet seul.
- **Coût de lancement (prix, crédits) : décision remise à plus tard**, après les mesures du duo, de la voix (S11) et de la bibliothèque (S15).

## Bloc D2 — Tableau-cahier et baisse des coûts (01/12/2026)

- **Comparaison directe avec ahaboard** (vidéos de Redouane sur nos énoncés 17 et 2, et le ballon) : déroulé complet et juste, plan coché, actions sur chaque ligne ; graphes en croquis sans échelle, rien d'animé, LaTeX brut dans les boutons de QCM. Leur offre réelle (capture du 01/12/2026) : **8 h / semaine** remises à zéro le lundi (heures en plus achetables), **12,99 €/semaine, 68,99 €/trimestre (5,31 €/sem.), 145,99 €/an (2,80 €/sem.)**, 2 leçons gratuites de 10 min par jour, 2 000 pages de documents, groupe jusqu'à −30 %, bouton « Montrer à mes parents ». Leur « illimité » est un fair use (8 h/semaine ; 3 h/jour cité par leur blog).
- **Objectif : la même offre, moins chère qu'eux** (montants fixés après la mesure du coût réel : nouveau format, Haiku, voix moins chère).
- **Tableau-cahier infini** (remplace les pages fixes de 1600 × 900 pour les nouvelles leçons) : le modèle écrit des **blocs dans l'ordre** (texte, formules, figures), **le code les range** et **la caméra suit** (déplacement, zoom) ; l'élève peut remonter. Plus de coordonnées au pixel hors des figures ; une figure (graphe, schéma, scène) est un **bloc avec son propre repère local**. But : format plus simple → moins de jetons, presque plus de reprises, **Haiku suffisant** (Sonnet en secours) → viser ≈ 0,002–0,005 € la minute en usage moyen, voix comprise.
- **Dessin** : le texte s'écrit au feutre comme aujourd'hui ; **les figures apparaissent d'un coup**, style main levée ; les animations liées aux grandeurs restent possibles quand elles servent.
- **À reprendre d'ahaboard** : actions sur un élément du tableau (« Expliquer ça / Plus simple / Exemple ») ; tuteurs à personnalité avec aperçu de voix ; modes Interactif / Exposé ; pause et reprise (« Prêt à reprendre ? ») ; « Je ne sais pas » dans chaque QCM ; **plan de résolution visible qui se coche** ; déroulé complet comme une copie de prof ; barre du bas avec message, micro et **main levée** pour interrompre.
- **Prix** : décision après la mesure du coût avec le cahier, Haiku et une voix moins chère.

- **5e vidéo ahaboard (nomenclature en chimie organique)** : (1) au démarrage, la voix parle déjà pendant que le tableau se génère, avec une pastille « Visualisation… » ; (2) avant leur illustration (des cubes en aquarelle, image matricielle (raster) sans doute produite par un modèle d'image), un emplacement « Je le dessine pour toi… » avec des points animés ; la formule développée, elle, est en traits vectoriels et arrive sans attente ; (3) le cadre pointillé ne décore pas : c'est le cadre de sélection au survol, ajusté à chaque bloc (définition de 4 lignes, figure), avec la barre « Expliquer ça / Plus simple / Exemple ». Repris : boîte par bloc dans `/scenario/preparer` (S08d), cadre au survol et attentes visibles (S08e). Pas repris pour l'instant : les illustrations par modèle d'image (≈ 0,04 $ l'image), à revoir avec la bibliothèque.
- **Voix d'ahaboard** (vidéos du 01/12/2026) : on entend que c'est une IA mais elle passe ; pauses aux bons endroits (médiane ≈ 0,43–0,50 s) ; elle parle **75–80 % du temps**. Gardée comme référence pour le test des voix (S11), coûts calculés à 40 % et à 75 % de parole.
- **Coût après toutes les charges** (URSSAF, Stripe, TVA au-delà de la franchise) : un élève à 100 % de son temps, à 9,99 €, reste rentable avec Haiku + une voix bon marché (≈ +1,90 € sans TVA, ≈ +0,55 € avec TVA) ; un élève moyen laisse ≈ 6,10 € ; avec la voix Gemini, l'élève à 100 % coûte plus qu'il ne paie. La voix est le premier poste de coût.
- **Pas d'images de modèle d'image** dans les leçons (01/12/2026) : ≈ 0,02–0,04 $ l'image contre ≈ 0,0004 $ une figure SVG écrite par Haiku, lente, non animable, non vérifiable ; à revoir seulement pour des illustrations réutilisées de la bibliothèque.
- **Choix après S08d / S08e** : fiches collées rangées dans la colonne figures ; `in` seulement dans l'index du cahier ; plan dans la barre du haut (sur le tableau, il cachait le texte en cours) ; plan et carte de reprise seulement en cahier (les pages ne servent plus qu'aux anciens scénarios) ; vitesse de caméra et zoom 1,3 à juger à l'œil par Redouane ; branchement du lecteur sur le flux de génération ajouté à S08f.
