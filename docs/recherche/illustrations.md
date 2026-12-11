# Illustrations au trait pour les accroches : étude (I1, 11/12/2026)

Session d'étude, sans code. Suite de `docs/recherche/tableau-design.md` (section 3) et de `docs/recherche/ahaboard-1112.md` (leurs « dessins au crayon »).

**Avertissement.** Ce rapport n'est pas un avis juridique. Les prix ont été relevés les 10 et 11/12/2026 (parfois sur une copie plus ancienne, datée dans le texte). Ils changent souvent : les revérifier avant de payer.

## En bref

- **Le besoin** : 150 scènes de la vie courante, une par accroche (voiture et compteur, balance, colline, robinet, foule…). La liste est en section 1.
- **Ce qu'on a déjà** : 910 symboles vectoriels dans `api/app/scenario/symbols/` (dont 227 pictogrammes), avec des alias et des **ancres** nommées. Il manque les **scènes** : un décor, un personnage, une action, dans un style « dessiné ».
- **La piste la moins chère** : générer des dessins au trait avec un modèle ouvert sous licence Apache 2.0 (FLUX.2 klein 4B ou FLUX.1 schnell), **dans le quota gratuit** de Cloudflare Workers AI, puis les vectoriser en SVG avec VTracer (licence MIT). Coût : **0 €**. Temps : environ 2 jours de travail, surtout pour trier et poser les ancres.
- **La piste payante la plus sûre en qualité** : Gemini 3.1 Flash Lite Image en batch, ≈ 0,017 $ l'image, soit **≈ 8 $** pour 150 images gardées sur 450 essais.
- **À éviter** : unDraw (sa licence interdit les recueils et l'usage automatisé), le dessin à la main de 150 scènes (50 à 110 h, ou 7 500 à 15 000 $ chez un illustrateur), et un mélange de banques aux styles différents.
- **Génération en direct** pour un sujet rare : 1 à 4 s avec Flux ou Gemini, 15 à 60 s avec GPT Image. À faire **plus tard** : l'accroche démarre sans image, l'image arrive dans un cadre « Je le dessine pour toi… », et on l'abandonne sans bruit après 12 s.
- **Recommandation** : mélange à 0 €. D'abord composer ce qui peut l'être avec nos symboles. Ensuite générer le reste en local ou dans le quota gratuit, avec un seul style et une seule consigne. Prendre les personnages chez Open Peeps (CC0) seulement si le style colle. Faire d'abord un **essai sur 10 scènes**.

## 1. Le besoin : 150 scènes d'accroche

Une accroche montre une situation concrète **avant** la notion. L'image ne porte aucun chiffre ni aucun texte. Nos étiquettes en vecteurs se posent dessus et s'animent.

La liste part des 22 énoncés de `docs/recette/ENONCES.md` (notés « É n ») et des notions vues dans les essais (dérivée, bagging, boosting, ciel bleu, CNN, modèle à 55 %, montée du nazisme, équation 3x − 7 = 11 ; notés « essai »). Le reste couvre les notions les plus fréquentes du collège à la L1. C'est une **proposition** : Redouane peut en retirer ou en ajouter.

### Maths (25)

1. Voiture et compteur de vitesse : vitesse instantanée, dérivée (essai « dérivée »).
2. Route de A à B avec bornes kilométriques : vitesse moyenne, taux d'accroissement.
3. Randonneur sur une colline : pente, signe de la dérivée, sommet (essai « explique autrement »).
4. Skieur sur une piste : pente, tangente.
5. Balance à deux plateaux : équation, isoler x (É 1, essai « 3x − 7 = 11 »).
6. Gâteau découpé en parts : fractions.
7. Escalier : suite arithmétique, pas constant.
8. Échiquier et grains de riz : suite géométrique, somme (É 20).
9. Tirelire et intérêts : suite géométrique, intérêts composés.
10. Balle qui rebondit : hauteurs en suite géométrique.
11. Cuve couchée qui se remplit : taux liés (É 2).
12. Robinet et baignoire : débit, intégrale.
13. Dés et gobelet : probabilités.
14. Urne et boules : tirages.
15. Jeu de cartes étalé : dénombrement.
16. Roue de loterie : loi de probabilité.
17. Foule dans une rue : statistiques, moyenne, médiane.
18. Sondeur dans la rue : échantillon.
19. Thermomètre et enfant malade : fonction, maximum.
20. Arbre et son ombre au soleil : Thalès, trigonométrie.
21. Échelle contre un mur : Pythagore.
22. Carte au trésor quadrillée : repère, coordonnées.
23. Horloge : angles, modulo.
24. Nénuphars qui couvrent un étang : croissance exponentielle.
25. Tasse de café qui refroidit : exponentielle décroissante, limite (É 17).

### Physique-chimie (29)

26. Bille lâchée du haut d'une tour : chute libre (É 5).
27. Ballon tiré au pied vers un mur : trajectoire parabolique (É 18).
28. Jet d'eau d'une fontaine : parabole, vitesse initiale.
29. Voiture qui freine : énergie cinétique, distance de freinage.
30. Montagnes russes : énergie potentielle et cinétique.
31. Enfant sur une balançoire : oscillations, pendule.
32. Cycliste en montée : travail, puissance.
33. Ascenseur avec une personne sur une balance : forces, poids apparent.
34. Deux patineurs qui se poussent : action et réaction.
35. Bateau et iceberg : poussée d'Archimède.
36. Plongeur sous l'eau : pression.
37. Arc-en-ciel après la pluie : dispersion de la lumière.
38. Ciel bleu et coucher de soleil : diffusion (essai « ciel bleu »).
39. Paille dans un verre d'eau : réfraction.
40. Loupe au soleil : lentille convergente.
41. Orage, éclair et tonnerre : vitesse du son et de la lumière.
42. Concert et haut-parleur : ondes sonores.
43. Bouchon sur des vagues : onde progressive.
44. Appareil photo avec flash : charge d'un condensateur (É 6).
45. Lampe de poche ouverte avec ses piles : circuit, tension.
46. Multiprise et appareils : puissance électrique, facture.
47. Éolienne et barrage : conversion d'énergie.
48. Casserole sur le feu : transfert thermique, convection.
49. Glaçon qui fond dans un verre : changement d'état.
50. Gazinière allumée : combustion du méthane (É 7).
51. Paillasse avec burette et bécher : titrage (É 8).
52. Vinaigre et bicarbonate qui moussent : acide et base, gaz.
53. Clou rouillé : oxydation.
54. Fusée au décollage : quantité de mouvement, réaction.

### SVT (22)

55. Élève qui mange un goûter : glycémie (É 16).
56. Coureur qui transpire : thermorégulation.
57. Coureur essoufflé : respiration, ventilation.
58. Plante au soleil : photosynthèse.
59. Graine qui germe : germination.
60. Potager arrosé : besoins des plantes.
61. Prairie avec herbe, lapin et renard : chaîne alimentaire.
62. Forêt : écosystème, biodiversité.
63. Famille sur trois générations : hérédité.
64. Jumeaux : ADN, génotype.
65. Médecin qui vaccine un enfant : immunité.
66. Personne qui éternue : virus, contagion.
67. Assiette d'un repas : digestion, nutriments.
68. Main qui touche une plaque chaude : réflexe.
69. Œil qui lit un livre : vision.
70. Falaise avec fossiles : strates, temps géologique.
71. Volcan en éruption : tectonique.
72. Maisons fissurées par un séisme : séismes.
73. Girafes qui mangent en hauteur : évolution, sélection naturelle.
74. Élève au microscope : cellule.
75. Pain qui gonfle : fermentation, levure.
76. Abeille sur une fleur : pollinisation.

### Économie et gestion (22)

77. Marché de fruits et légumes : offre et demande (É 13).
78. Station-service et panneau des prix : taxe, prix (É 14).
79. Caisse de supermarché : consommation, TVA.
80. File devant une salle de concert : rareté, prix.
81. Chaîne de montage : production, coûts.
82. Boulangerie : coûts fixes et variables, seuil de rentabilité.
83. Guichet de banque : crédit, taux d'intérêt.
84. Enfant et tirelire : épargne.
85. Salarié qui reçoit sa paie : revenu.
86. Salle de bourse et écran des cours : marchés financiers.
87. Port à conteneurs : commerce international.
88. Famille qui fait ses comptes : budget, arbitrage.
89. File devant une agence pour l'emploi : chômage.
90. Étiquettes de prix qui changent : inflation.
91. Impôts et services publics (école, hôpital) : redistribution.
92. Panneau publicitaire : marketing.
93. Jeunes autour d'un ordinateur dans un garage : innovation, start-up.
94. Réunion d'équipe : organisation.
95. Entrepôt et colis : logistique, stocks.
96. Billets de plusieurs pays : taux de change.
97. Phare au bord de la mer : bien public.
98. Usine qui fume au bord d'une rivière : externalité, pollution.

### Informatique et IA (23)

99. Randonneur dans le brouillard qui descend une vallée : descente de gradient (É 9).
100. Bille dans un bol : minimum, pas d'apprentissage trop grand.
101. Jury d'experts qui votent : bagging, méthodes d'ensemble (essai « bagging »).
102. Élèves qui corrigent tour à tour les erreurs du précédent : boosting (essai « boosting »).
103. Médecin qui pose des questions oui / non : arbre de décision.
104. Tri de fruits par taille et couleur : classification.
105. Boîte aux lettres et prospectus : spam, classification binaire.
106. Photo d'un chat sous une loupe qui montre les pixels : image, CNN (essai « CNN »).
107. Cerveau et neurones reliés : réseau de neurones (É 10).
108. Chaîne d'atelier où le chef renvoie l'erreur vers l'amont : rétropropagation (É 10).
109. Élève qui récite par cœur, un autre qui comprend : surapprentissage.
110. Pièce lancée à pile ou face : mieux que le hasard (essai « modèle à 55 % »).
111. Bibliothécaire devant ses fiches : base de données, index.
112. Pile d'assiettes : pile (LIFO).
113. File à la boulangerie : file (FIFO).
114. Recette de cuisine : algorithme.
115. Dictionnaire ouvert au milieu : recherche dichotomique.
116. Main qui trie des cartes à jouer : tri.
117. Enveloppe avec une adresse : paquet, adresse IP.
118. Coffre-fort et cadenas : chiffrement.
119. Hameçon qui sort d'un courriel : hameçonnage.
120. GPS et carte routière : graphe, plus court chemin.
121. Chien qui reçoit une friandise : apprentissage par renforcement.

### Histoire et géographie (20)

122. Soldats dans une tranchée : Première Guerre mondiale (É 15).
123. Carte de l'Europe en 1914 : alliances (É 15).
124. Voiture de l'archiduc à Sarajevo : élément déclencheur (É 15).
125. Foule à un meeting des années 1930 : montée des totalitarismes (essai « montée du nazisme »).
126. File de chômeurs en 1929 : crise de 1929.
127. Prise de la Bastille : Révolution française.
128. Bureau de vote et urne : suffrage, démocratie.
129. Usine du XIXe et train à vapeur : révolution industrielle.
130. Caravelle en mer : grandes découvertes.
131. Château fort et paysans : féodalité.
132. Pyramides au bord du Nil : Égypte antique.
133. Forum romain : Rome.
134. Agora d'Athènes : démocratie athénienne.
135. Mur de Berlin : guerre froide.
136. Plage du débarquement : Seconde Guerre mondiale.
137. Côte de l'Afrique de l'Ouest avec Dakar : capitale, Sénégal (É 21).
138. Ville vue du ciel avec sa banlieue : urbanisation.
139. Navires sur les routes maritimes : mondialisation.
140. Champ irrigué à côté d'un champ sec : ressource en eau.
141. Ville côtière et mer qui monte : changement climatique.

### Autres domaines (9)

142. Corbeau sur une branche et renard : la fable (É 12).
143. Homme à côté d'un lion : comparaison et métaphore (É 11).
144. Musicien devant sa partition : figures de notes (É 22).
145. Chantier avec une grue : génie civil (É 3).
146. Camion sur un pont : moment fléchissant (É 4).
147. Drone qui tient en équilibre dans le vent : asservissement, retour d'état (É 19).
148. Élève qui révise à son bureau : méthode, révision.
149. Classe devant un tableau : début de leçon.
150. Ampoule qui s'allume au-dessus d'une tête : idée, intuition.

### Ce que nos symboles couvrent déjà

Une partie des **objets** existe déjà en vecteurs : `voiture`, `camion`, `robinet`, `balance_plateaux`, `colline`, `arbre`, `de`, `urne`, `carte`, `tirelire`, `usine`, `banque`, `chateau_fort`, `caravelle`, `train_vapeur`, `tranchee`, `urne_vote`, `portee`, `burette`, `becher`… Il manque le **décor** et le **personnage en action**. Pour une scène simple (balance avec deux paquets, dés sur une table), une composition de nos symboles suffit peut-être. **[Estimation, non mesurée]** : 30 à 40 scènes sur 150. Le reste demande une vraie illustration.

## 2. Comment obtenir les images

Hypothèses communes à toutes les pistes :
- **3 essais par image gardée**, soit 450 générations pour 150 images.
- **Travail humain** : environ 4 min par image gardée pour trier et nettoyer, et 1 à 2 min pour poser les ancres. Cela fait **12 à 15 h**, soit environ 2 jours. **[Estimation]**
- Taux de change : 1 $ ≈ 0,95 € (non vérifié).

### 2.1 Générer avec un modèle d'image

| Modèle | Prix par image (1024 px) | 450 essais | Licence de la sortie | Remarques |
|---|---|---|---|---|
| **FLUX.2 klein 4B** dans le quota gratuit de Cloudflare Workers AI | ≈ 104 « neurones » par image ; **10 000 gratuits par jour** | **0 €** (≈ 95 images par jour, donc 5 jours) | Apache 2.0 | Modèle ouvert. Tourne aussi **en local** avec ≈ 13 Go de mémoire graphique |
| **FLUX.1 schnell**, même quota | ≈ 58 neurones par image | **0 €** (≈ 170 images par jour, donc 3 jours) | Apache 2.0 | Plus ancien, moins fidèle au style |
| FLUX.1 schnell chez fal.ai | 0,003 $ par mégapixel | ≈ 1,40 $ | usage commercial permis | Moins de 1 s par image |
| **Gemini 3.1 Flash Lite Image**, en batch | ≈ 0,017 $ | **≈ 7,60 $** | Google ne revendique pas la propriété | Accepte une image de référence de style |
| Gemini 3.1 Flash Image (Nano Banana 2), en batch | ≈ 0,034 $ | ≈ 15 $ | idem | Meilleure qualité de la famille Flash |
| GPT-Image 2.6, qualité basse | ≈ 0,025 $ | ≈ 11 $ | la sortie appartient au client | Batch annoncé à moitié prix, mais non confirmé pour la 2.6 |
| Recraft V4.1 Vector (SVG directement) | ≈ 0,088 $ | ≈ 40 $ | à vérifier pour l'API | Seul modèle qui sort un vrai SVG |

Sources des prix et des licences :
- Cloudflare : 10 000 neurones gratuits par jour, puis 0,011 $ les 1 000 ; FLUX.1 schnell à 4,80 neurones par tuile de 512 × 512 et 9,60 par pas ; FLUX.2 klein 4B à 26,05 neurones par tuile de sortie ([Cloudflare Workers AI, prix](https://developers.cloudflare.com/workers-ai/platform/pricing/)). Le calcul par image est le nôtre : une image de 1024 × 1024 fait 4 tuiles, et schnell utilise 4 pas.
- FLUX.2 klein : les modèles 4B sont sous Apache 2.0, les 9B sous licence non commerciale ; le 4B tient dans ≈ 13 Go de mémoire graphique, une carte de type RTX 3090 ou 4070 ([Black Forest Labs](https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence)). **Le 9B est donc exclu.**
- FLUX.1 schnell chez fal.ai : 0,003 $ par mégapixel, usage commercial inclus ([fal.ai](https://fal.ai/models/fal-ai/flux/schnell)).
- Gemini : Flash Lite Image à ≈ 0,0336 $ l'image de 1K, ≈ 0,0168 $ en batch ; Flash Image à ≈ 0,067 $, ≈ 0,034 $ en batch ; **pas d'offre gratuite** pour ces modèles par l'API ; on peut essayer Flash Image dans Google AI Studio ([Google, prix de l'API Gemini](https://ai.google.dev/pricing), copie du 27/10/2026).
- Conditions Gemini : Google ne revendique pas la propriété du contenu généré, mais peut produire un contenu proche pour d'autres. Les services gratuits peuvent servir à entraîner leurs modèles. Une application ouverte à des utilisateurs de l'Espace économique européen ou du Royaume-Uni doit passer par les **services payants** ([conditions de l'API Gemini, 17/10/2025](https://ai.google.dev/gemini-api/terms-archive/terms_10_17_25)).
- GPT-Image 2.6 : ≈ 0,025 $ en basse qualité, 0,043 $ en moyenne, 0,053 $ en haute, pour 1024 × 1024 ([LeanOps, 28/11/2026](https://leanopstech.com/blog/gpt-image-pricing-per-image/)). GPT-Image-1 mini a été arrêté le 01/12/2026 ([OpenAI](https://developers.openai.com/api/docs/models/gpt-image-1-mini)). OpenAI cède au client ses droits sur la sortie, et prévient qu'elle peut ressembler à celle d'un autre ([conditions d'OpenAI](https://openai.com/policies/row-terms-of-use/)).
- Recraft : V4.1 Vector à 0,088 $, Pro Vector à 0,33 $, vectorisation d'une image à 0,011 $ ([Recraft, prix de l'API](https://www.recraft.ai/pricing?tab=api)). Avec l'offre gratuite de l'application, **les images appartiennent à Recraft** et sont publiques ; avec une offre payante, elles sont à l'utilisateur. La page ne dit rien de l'API ([Recraft, droits](https://www.recraft.ai/docs/plans-and-billing/commercial-rights-and-ownership)).
- Imagen 4 Fast (0,02 $) a fermé le 17/08/2026 ([InVideo, relevé d'août 2026](https://invideo.io/blog/ai-image-model-pricing/)).

**Droit d'auteur des images générées.** Aux États-Unis, une image produite par un modèle n'est protégée que si un humain y a ajouté assez d'expression. Une consigne seule ne suffit pas. Un arrangement ou une retouche humaine peut l'être ([US Copyright Office, rapport partie 2](https://copyright.gov/newsnet/2025/1060.html)). Conséquence **[inférence]** : un concurrent pourrait recopier nos images brutes. Nos retouches, nos ancres et nos étiquettes resteraient à nous. Le droit français et européen n'a pas été vérifié ici.

**Cohérence du style.** C'est le point faible de la génération. Trois parades :
1. **Une seule consigne de style**, toujours la même, en anglais : « black ink line drawing, uniform stroke, white background, no shading, no text, no letters, no numbers, simple, children's book style ».
2. **Une image de référence** jointe à chaque appel quand le modèle l'accepte (Gemini, FLUX.2 klein en édition).
3. **Un post-traitement qui uniformise** : vectorisation en noir et blanc, puis une seule épaisseur de trait imposée dans le SVG.

**Vectorisation.** VTracer convertit un PNG en SVG. Il a un mode noir et blanc pour le dessin au trait. Il est sous licence MIT, gère aussi la couleur (contrairement à Potrace), et est rapide ([VTracer sur GitHub](https://github.com/visioncortex/vtracer)). Il tourne chez nous, sans coût.

### 2.2 Banques libres

| Banque | Licence | Usage commercial et modification | Style et contenu | Verdict |
|---|---|---|---|---|
| **Open Peeps** | CC0 | libres | Personnages dessinés à la main, en pièces à combiner (plus de 584 000 combinaisons), SVG ([Open Peeps](https://openpeeps.com)) | **Utile pour les personnages**, si le style colle |
| **Open Doodles** | CC0 | libres | 33 scènes de personnages « croquis », SVG ([Open Doodles](https://www.opendoodles.com/)) | Trop peu de scènes |
| **Openclipart** | CC0 1.0 | libres, attribution non requise ; une étiquette « pd_issue » signale les images douteuses ([Openclipart](https://openclipart.org/share)) | Énorme, mais styles très mélangés | Dépannage pour un objet rare, à redessiner |
| **unDraw** | licence propre | commercial et modification permis ; **interdit** de redistribuer en recueil, de bâtir un service semblable, de télécharger de façon automatisée, et tout usage en IA sans accord écrit ([unDraw](https://undraw.co/license)) | Scènes de bureau en couleur plate | **Exclu** |
| **OpenMoji** | CC BY-SA 4.0 | permis, avec attribution, et **toute modification doit rester sous CC BY-SA** ([OpenMoji](https://openmoji.org/faq)) | Émojis, pas des scènes | **Exclu** pour les scènes |
| **Wikimedia Commons** | licence **fichier par fichier**, souvent CC avec attribution ([Commons, guide de réutilisation](https://commons.wikimedia.org/wiki/Commons:Simple_media_reuse_guide)) | selon le fichier | Surtout des photos et des schémas | Utile seulement pour des **cartes** et des faits d'histoire, à redessiner |

Cela confirme le tableau des licences de `docs/recherche/symboles-par-domaine.md`. Le problème des banques n'est pas le prix, c'est le **contenu** : aucune ne contient nos 150 scènes, et leurs styles ne vont pas ensemble.

### 2.3 Dessin à la main

- **Nous-mêmes** : 20 à 45 min par scène simple au trait, soit **50 à 110 h** pour 150. **[Estimation]** Le style est parfait, la licence aussi. Le temps est le problème.
- **Un illustrateur** : 50 à 100 $ pour une petite illustration simple au trait, 250 à 400 $ en couleur ([ManyPixels, 07/11/2026](https://www.manypixels.co/blog/illustrations/custom-illustration-cost)). Soit **7 500 à 15 000 $** pour 150. Il faut un contrat de cession de droits écrit.
- **Claude qui écrit le SVG** (comme nos 910 symboles) : 0 € de plus avec l'abonnement de Claude Code. Le rendu reste celui d'un pictogramme, pas d'un dessin au crayon. C'est ce qu'on a déjà.

### 2.4 Mélange

Le mélange le plus sain garde **un seul style** :
1. Scène simple : composition de nos symboles. 0 €.
2. Scène riche : génération au trait, puis vectorisation. 0 € dans le quota gratuit ou en local.
3. Personnages : Open Peeps (CC0) seulement si l'essai montre qu'ils collent au style généré. Sinon, on les génère aussi.
4. Retouche à la main pour les 10 à 20 images ratées.

## 3. Format : SVG au trait, ancres et mots-clés

### Pourquoi le SVG

- **Léger** : 5 à 30 Ko par dessin au trait vectorisé, contre 100 à 300 Ko en PNG. **[Estimation]**
- **Recolorable** : le trait prend `currentColor`, donc il suit le thème clair ou sombre (« Tableau sombre », C3).
- **Net au zoom** : la caméra zoome de 50 à 100 % et plus (A2).
- **Animable** : un groupe nommé (l'aiguille du compteur, la bille, le plateau de la balance) peut bouger. Un PNG ne le peut pas. C'est un vrai avantage sur ahaboard, dont les images sont figées.

### Règles d'une image de la bibliothèque

- `viewBox="0 0 800 500"` (format paysage, comme les accroches d'ahaboard). **[Proposition]**
- Trait seul, `stroke="currentColor"`, une seule épaisseur (par exemple 3), pas de remplissage, sauf des aplats clairs facultatifs.
- **Aucun texte, aucun chiffre** dans l'image. Les étiquettes sont à nous.
- Les parties utiles sont des groupes avec un `id` (`aiguille`, `plateau_gauche`, `bille`), pour les surligner ou les animer.
- Fichier passé dans un optimiseur de SVG (SVGO), 30 Ko au plus.

### Métadonnées : le même format que nos symboles

Notre catalogue (`api/app/scenario/library.py`) a déjà `name`, `doc`, `alias` (fr et en), `source`, `licence`, `priority` et `anchors`. Une illustration peut suivre le même modèle, avec deux champs en plus : `keywords` (notions) et `zones` (où écrire sans rien cacher).

```json
{
  "name": "scene_voiture_compteur",
  "doc": "Conducteur vu de profil dans sa voiture, compteur de vitesse en gros plan à droite ; route qui défile.",
  "alias": {"fr": ["voiture", "compteur", "tableau de bord", "vitesse"], "en": ["car", "speedometer", "dashboard"]},
  "keywords": ["vitesse instantanée", "vitesse moyenne", "dérivée", "taux de variation"],
  "subjects": ["maths", "physique"],
  "source": "généré (FLUX.2 klein 4B), vectorisé (VTracer), retouché",
  "licence": "Griboard (image générée et retouchée)",
  "priority": "P1",
  "size": [800, 500],
  "anchors": {
    "aiguille": [612, 260],
    "cadran_centre": [612, 290],
    "conducteur": [250, 210],
    "route_debut": [60, 460],
    "route_fin": [520, 440]
  },
  "zones": {
    "haut_gauche": [20, 20, 360, 120],
    "bas_droite": [520, 400, 780, 480]
  },
  "parts": ["aiguille", "roues"]
}
```

- Le modèle **choisit** l'image par `alias` et `keywords`, comme il choisit un `lib:` aujourd'hui.
- Il **pose** ses étiquettes avec `near: "scene.aiguille"` et les écrit dans une `zone` libre. Le contrôle des chevauchements (`validate.py`) reste le même.
- **Poser les ancres** : Claude Code propose des coordonnées en regardant le PNG, puis Redouane valide dans une petite page de dev qui affiche les points. **[Proposition]** Compter 1 à 2 min par image.

## 4. Génération en direct pour un sujet rare

### Délai mesuré dans les sources publiques

| Modèle | Délai par image | Source |
|---|---|---|
| FLUX.1 schnell | 0,3 à 3,5 s selon l'hébergeur (fal.ai 1,6 à 3,5 s ; Replicate 1,8 à 2,7 s ; DeepInfra 0,6 à 0,8 s), mesures du 10 et 11/12/2026 | [Artificial Analysis](https://artificialanalysis.ai/image/providers/flux-1-schnell) |
| FLUX.1 schnell chez fal.ai | ≈ 0,76 s dans leur exemple | [fal.ai](https://fal.ai/models/fal-ai/flux/schnell) |
| FLUX.2 klein | moins de 0,5 s sur un GB200 (mesure de l'éditeur) | [Black Forest Labs](https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence) |
| Nano Banana 2 (Gemini 3.1 Flash Image) | médiane 2 à 4 s, jusqu'à 6 à 8 s aux heures chargées ; méthode non publiée | [Zilliz](https://zilliz.com/ai-faq/what-are-the-latency-benchmarks-for-nano-banana-2-at-1k-resolution.md) |
| GPT Image 2 | ≈ 15 s pour une consigne simple, 40 à 60 s pour une complexe ; chiffres de seconde main | [NeuraPlus, 18/11/2026](https://neuraplus-ai.github.io/blog/ai-image-generator-speed-test-2027.html) |
| ahaboard (observé) | 8 à 15 s entre la phrase et l'image | `docs/recherche/ahaboard-1112.md` |

Il faut ajouter la vectorisation (moins d'une seconde avec VTracer **[estimation]**) et le transfert. En direct, on peut aussi **garder le PNG** et sauter la vectorisation.

### Coût

0,003 à 0,034 $ par image (section 2.1). À une image par leçon de 10 min, cela fait 0,0003 à 0,0034 $ par minute. C'est dans l'ordre de grandeur accepté le 01/12 (`docs/DECISIONS.md`). Le quota gratuit de Cloudflare ne convient pas en direct : il s'épuise vers 100 images par jour.

### Ne pas bloquer la leçon

Le principe est déjà décidé (01/12/2026, `docs/DECISIONS.md` : image sans texte, étiquettes en SVG, « Je le dessine pour toi… »). En pratique :
1. **D'abord la bibliothèque** : le modèle cherche une scène par mots-clés. S'il en trouve une, délai nul.
2. **Sinon, l'accroche commence sans image** : titre, phrase dite, étiquettes en vecteurs posées autour d'un cadre vide.
3. **Le cadre affiche « Je le dessine pour toi… »** avec des points animés. La demande d'image part **en même temps** que la première phrase, pas après.
4. **L'image arrive en fondu** dans le cadre. Une image en direct n'a pas d'ancres connues : ses étiquettes restent **autour** du cadre, avec des traits vers les bords. Un modèle de vision pourrait proposer des ancres, mais cela ajoute un délai.
5. **Après 12 s sans image**, on retire le cadre sans rien dire. L'étape continue avec nos symboles. **[Proposition de seuil]**
6. **Cache par sujet** : l'image produite pour « alambic » est gardée. Après relecture, elle peut entrer dans la bibliothèque.
7. **Jamais** pour une figure chiffrée, animée ou qui se calcule : celles-ci restent en SVG écrit par le modèle.

## 5. Recommandation

### Tableau coût / qualité / risque (150 images)

| Piste | Coût | Temps humain | Qualité du dessin | Cohérence du style | Risque juridique | Risque pratique |
|---|---|---|---|---|---|---|
| A. Composer nos symboles | 0 € | faible | pictogramme | parfaite | nul | ne couvre que 30 à 40 scènes |
| **B. FLUX.2 klein 4B, quota gratuit ou local, puis VTracer** | **0 €** | 12 à 15 h | bonne **[à vérifier à l'essai]** | bonne avec une consigne fixe | faible (Apache 2.0) | quota de ≈ 95 images par jour ; compte Cloudflare à créer |
| C. Gemini 3.1 Flash Lite Image en batch | ≈ 8 $ | 12 à 15 h | très bonne **[à vérifier]** | bonne avec une image de référence | faible | conditions payantes obligatoires pour l'Europe |
| D. GPT-Image 2.6 basse qualité | ≈ 11 $ | 12 à 15 h | très bonne | bonne | faible | lent (15 s et plus) |
| E. Recraft V4.1 Vector | ≈ 40 $ | 8 à 10 h (pas de vectorisation) | bonne, SVG natif | très bonne (styles enregistrés) | à vérifier pour l'API | le plus cher ; SVG parfois lourd |
| F. Banques libres seules | 0 € | élevé (chercher, redessiner) | variable | **mauvaise** | faible si CC0 ; unDraw exclu | ne couvre pas les scènes |
| G. Dessin à la main (nous) | 0 € | 50 à 110 h | dépend du dessinateur | parfaite | nul | trop long |
| H. Illustrateur | 7 500 à 15 000 $ | faible | excellente | parfaite | nul avec un contrat | hors budget |

### Ce qu'on recommande (0 €)

1. **Essai sur 10 scènes** (une prochaine session, par exemple I1b) : voiture et compteur, balance, colline, robinet et baignoire, marché, jury qui vote, tranchée, plante au soleil, randonneur dans le brouillard, corbeau et renard.
   - Générer chaque scène 3 fois avec FLUX.2 klein 4B (quota gratuit ou en local) et la même consigne.
   - Pour comparer gratuitement, en faire quelques-unes à la main dans Google AI Studio avec Gemini. Les conditions des services gratuits s'appliquent alors (données utilisables par Google), ce qui ne pose pas de problème pour une consigne de dessin.
   - Vectoriser avec VTracer, poser les ancres, afficher dans le lecteur de dev avec nos étiquettes.
   - Noter : beauté, lisibilité au zoom, poids du SVG, temps passé par image.
2. **Si l'essai est bon** : produire les 150 avec la piste B, composer les scènes simples avec la piste A, et retoucher à la main les ratées.
3. **Si klein déçoit** : passer à la piste C. C'est la seule dépense, ≈ 8 $.
4. **Génération en direct** : plus tard, quand il y aura un budget. Elle passera par le module d'adaptation unique des fournisseurs (règle de `CLAUDE.md`), avec un délai maximal et des reprises.
5. **Traçabilité** : chaque image garde `source` et `licence` dans ses métadonnées, comme nos symboles. Une page d'attributions est utile si on prend des personnages d'Open Peeps (CC0 : non obligatoire, mais propre).

## 6. Questions pour Redouane

1. **Style** : trait noir seul, ou trait avec quelques aplats de couleur pâle ? « Crayon » (trait irrégulier) ou « feutre » (trait net) ?
2. **Matériel** : as-tu une carte graphique avec au moins 13 Go de mémoire ? Sinon, acceptes-tu de créer un compte Cloudflare gratuit (à ajouter dans `docs/ACTIONS_REDOUANE.md`) ?
3. **Budget** : 0 € avec ≈ 2 jours de travail, ou ≈ 8 $ pour Gemini si l'essai de klein déçoit ?
4. **Liste** : les 150 scènes de la section 1 te vont-elles ? Faut-il plus de lettres, de langues, de géographie ou de musique ?
5. **Relecture** : qui valide les 150 images et leurs ancres (≈ 3 h de relecture) ?
6. **Personnages** : d'accord pour mélanger Open Peeps et des images générées, si l'essai montre qu'ils vont ensemble ?
7. **Génération en direct** : plus tard, comme décidé le 01/12, ou à essayer dès qu'il y a un budget ?
8. **Animation** : veut-on animer des parties des images (aiguille, bille) dès la première version, ou seulement les étiquettes ?

## Sources

- [Cloudflare Workers AI, prix](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- [Black Forest Labs, FLUX.2 klein](https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence)
- [fal.ai, FLUX.1 schnell](https://fal.ai/models/fal-ai/flux/schnell)
- [Artificial Analysis, hébergeurs de FLUX.1 schnell](https://artificialanalysis.ai/image/providers/flux-1-schnell)
- [Google, prix de l'API Gemini](https://ai.google.dev/pricing)
- [Google, conditions de l'API Gemini](https://ai.google.dev/gemini-api/terms-archive/terms_10_17_25)
- [OpenAI, GPT-Image-1 mini (arrêté)](https://developers.openai.com/api/docs/models/gpt-image-1-mini)
- [OpenAI, conditions d'utilisation](https://openai.com/policies/row-terms-of-use/)
- [LeanOps, prix de GPT-Image 2.6](https://leanopstech.com/blog/gpt-image-pricing-per-image/)
- [Recraft, prix de l'API](https://www.recraft.ai/pricing?tab=api)
- [Recraft, droits commerciaux](https://www.recraft.ai/docs/plans-and-billing/commercial-rights-and-ownership)
- [InVideo, prix des modèles d'image](https://invideo.io/blog/ai-image-model-pricing/)
- [Zilliz, délai de Nano Banana 2](https://zilliz.com/ai-faq/what-are-the-latency-benchmarks-for-nano-banana-2-at-1k-resolution.md)
- [NeuraPlus, vitesse des générateurs d'images](https://neuraplus-ai.github.io/blog/ai-image-generator-speed-test-2027.html)
- [US Copyright Office, rapport sur l'IA, partie 2](https://copyright.gov/newsnet/2025/1060.html)
- [VTracer](https://github.com/visioncortex/vtracer)
- [Open Peeps](https://openpeeps.com), [Open Doodles](https://www.opendoodles.com/), [Openclipart](https://openclipart.org/share), [unDraw](https://undraw.co/license), [OpenMoji](https://openmoji.org/faq), [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Simple_media_reuse_guide)
- [ManyPixels, prix d'une illustration](https://www.manypixels.co/blog/illustrations/custom-illustration-cost)
