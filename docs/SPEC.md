# Griboard — spec produit

Source : doc Claude « Tuteur au tableau : fonctionnalités et fonctionnement » (https://claude.ai/artifact/DyGgArFQzuAzAGyiFL1JWa), copie du 29/11/2026. En cas d'écart, le doc Claude fait foi ; cette copie est remise à jour quand il change.

## En bref

Un tuteur IA qui explique au tableau, à voix haute, et qui s'arrête pour faire chercher l'élève avant de continuer. Trois modes : **Mon exercice** (par défaut), **Une notion** et **Mon examen** (construit à partir des cours PDF de l'élève). Pour le supérieur en priorité et les lycéens de 15 ans et plus, dans tous les domaines, en français et en anglais. Nom du produit : **Griboard** ; mascotte : **Gribou**.

## Ce que voit l'élève

En arrivant : un sélecteur à trois modes (**Mon exercice** choisi par défaut, **Une notion**, **Mon examen**) ; le grand titre manuscrit, la phrase d'accroche et l'exemple du champ changent selon le mode. Un grand champ accepte photo, PDF, slides PowerPoint, Word, texte, lien d'une page web ou d'une vidéo YouTube, avec l'interrupteur Voix et son coût (1 ou 2 crédits par minute). En dessous : des idées en post-it et « comment ça marche » en 3 étapes. Il peut écrire ou parler au micro à tout moment.

**Pendant la leçon (bloc D2, 01/12/2026)** : un **tableau-cahier** qui s'allonge vers le bas, texte à gauche, figures à droite ; la caméra suit ce qui s'écrit et zoome sur une figure expliquée ; l'élève peut remonter puis revenir avec « Suivez-moi ». Dans la barre du haut : **plan de résolution** (« ☰ Plan n/N ») qui se coche à chaque étape finie. Au survol d'un bloc, un cadre pointillé l'entoure (puis la barre « Expliquer ça / Plus simple / Exemple », S13). Sous chaque QCM : « Je ne sais pas » (indice, puis solution, sans compter d'erreur). En revenant sur une leçon commencée : « Leçon en pause — Prêt à reprendre ? ». Jamais d'écran figé : la voix commence pendant la génération, pastille « Visualisation… » si la suite n'est pas prête, « Je le dessine pour toi… » à la place d'une figure qui arrive. Prévus : modes **Interactif / Exposé** et **main levée** pour interrompre (S12), tuteurs à personnalité avec aperçu de voix (S11).

Parcours (maquettes du canevas « Griboard — accueil », https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8) : accueil → **tableau prêt** (carte cliquable avec aperçu, durée, crédits estimés, étapes prêtes ou en préparation, choix Guide-moi / Explique-moi) → **leçon en pleine page** → **Mes tableaux** (« Reprendre où tu t'es arrêté », recherche, filtres par mode, cartes Revoir / Fiches / Exporter).

**Compte demandé au dernier moment.** Tout se fait sans compte jusqu'au clic sur « Lancer ». Là, une fenêtre par-dessus la page : « Continuer avec Google » ou e-mail + mot de passe. Ce qui a été envoyé est rattaché au nouveau compte, puis la leçon démarre. Rien n'est envoyé à un modèle avant la création du compte. 10 minutes gratuites, une fois par personne. Fichiers d'un visiteur sans compte effacés au bout de 24 h.

| Mode | Ce que l'élève envoie | Ce qu'il obtient |
|---|---|---|
| Mon exercice (par défaut) | photo, PDF ou texte d'un exercice, plus ce qu'il a déjà essayé | une résolution guidée au tableau, un indice à la fois, jamais la solution d'un coup |
| Une notion | une question (« c'est quoi le gradient descent ? ») et son niveau | une explication au tableau en quelques étapes, une question de vérification à chaque étape |
| Mon examen | ses cours en PDF, la liste des notions, la date | une leçon animée par chapitre ou par cours (selon la longueur), chacune avec un exercice inclus, à consulter quand il veut ; pas de planning |

Fin de chaque leçon : un quiz de 3 questions, 5 cartes mémo, le tableau téléchargeable en image, en PDF ou en vidéo MP4 avec la voix. Les leçons restent dans un historique, rejouables sans rien décompter.

## Déroulé d'une leçon

Chaque étape `question` fige le tableau : bonne réponse → on avance ; erreur ou « je sais pas » → un indice ; deuxième échec → le tuteur montre l'étape en l'expliquant. Les trois modes suivent la même boucle.

- **Fréquence des arrêts (Mon exercice)** : l'élève choisit avant de lancer, « Guide-moi » (un arrêt à chaque étape) ou « Explique-moi » (2 à 4 arrêts aux étapes clés).
- **Navigation** : pause, retour, vitesse, et « Passer » sur n'importe quelle étape, questions comprises (sauter une question montre l'étape et sa réponse).
- **Question de l'élève en cours de leçon** : question courte → réponse orale + annotation ajoutée au tableau (Haiku) ; question qui demande un schéma → mini-scène animée insérée (Sonnet, crédits décomptés), puis reprise là où la leçon en était.

## Animation et voix

Le modèle n'écrit jamais de dessin directement : il écrit un **scénario** JSON, que le site contrôle puis joue dans le navigateur.

1. **Scénario.** Une suite d'étapes. En mode **cahier** (par défaut à partir du prompt v5), le modèle écrit des **blocs dans l'ordre** (textes, formules, tableaux, figures) et **le code les range** : plus de coordonnées au pixel hors des figures, chaque figure a son propre repère local. Les anciens scénarios en pages fixes 1600 × 900 restent jouables. Chaque étape : ce qui se dessine (texte au feutre, formule, flèche, encadré, repère, courbe, schéma, formes libres), la phrase dite à voix haute, et le type `explique` ou `question` (avec réponse attendue et indice). Le site vérifie avant de jouer : tout tient dans le tableau, rien ne se chevauche, formules valides, calculs refaits en code. Un scénario refusé repart au modèle avec la liste de ses erreurs.
2. **Dessin.** Texte tracé comme à la main (SVG animé, trait de feutre), à la vitesse de la voix ; formules en MathJax ; **figures affichées d'un coup** (fondu), au trait fait main, animées seulement quand ça sert. Pas d'images produites par un modèle d'image (≈ 100 fois le prix d'une figure SVG, non vérifiables), sauf peut-être plus tard dans la bibliothèque. Pas de vidéo : net à toutes les tailles, léger.
   - **Rendu libre et coloré** : pas de bibliothèque de composants figés ; le modèle dessine librement en SVG. Quatre moteurs spécialisés prennent le relais : molécules 2D/3D (chimie), simulations (physique), graphes interactifs (maths), exécution de code pas à pas (info/IA).
   - **Niveau visé : des scènes vivantes.** Références : un cône qui se remplit d'eau pendant que la courbe h(t) se trace à côté ; un camion qui traverse un pont pendant que le diagramme du moment fléchissant se construit dessous. Il faut :
     - **des variables animées reliées** : le scénario déclare une variable (temps, position) et ses équations ; niveau d'eau, point sur la courbe et valeurs affichées (h = 6,1 ft, R1, R2) en découlent et bougent ensemble ; équations évaluées en code, donc chiffres justes ;
     - **un style « fait main » soigné** : police manuscrite, couleurs pastel par rôle (eau en bleu, force en rouge), annotations courtes (« fast », « slow… ») ;
     - **une sous-ligne** synchronisée avec la voix, avec lecture, pause, retour ;
     - **du code libre en dernier recours**, exécuté dans un bac à sable sans réseau.
3. **Voix.** TTS par étape (un fichier par étape, gardé). La durée du fichier règle la vitesse du tracé. Relances courtes (« Bien vu ») par la voix du navigateur.
4. **Micro.** Reconnaissance vocale du navigateur ; API en secours.
5. **Attente.** Sur une étape `question` : réponse à l'écrit, à la voix ou par QCM cliquable (corrigé sans appel au modèle). Juste → continue ; fausse → indice ; deuxième échec → étape montrée. La suite peut être réécrite si l'élève part ailleurs.

## Quel modèle fait quoi

| Tâche | Modèle | Pourquoi |
|---|---|---|
| Lire la photo / le PDF d'un exercice | Claude Sonnet (vision) | énoncé exact, formules comprises |
| Lire les cours PDF de Mon examen | Claude Sonnet + prompt caching | documents longs relus sans les repayer |
| Cadrer la demande | Claude Haiku | rapide, peu cher |
| Écrire le scénario | Claude Haiku visé, Claude Sonnet en secours (choix après la mesure S08h) | le format cahier doit suffire à Haiku ; Sonnet en effort moyen reste la référence de qualité |
| Échanges pendant la leçon | Claude Haiku | 1 à 2 s par tour |
| « Explique-moi autrement » | Claude Sonnet | autre angle |
| Recalculer les réponses chiffrées | code (SymPy) | ne se trompe pas |
| Quiz et cartes mémo | Claude Haiku | à partir du scénario validé |
| Voix du tuteur | Gemini TTS ou une voix moins chère (choix en S11) | FR et EN naturels ; la voix est le premier poste de coût |
| Micro | reconnaissance du navigateur, API en secours | gratuit |

## Langues

FR et EN dès le lancement ; changement possible en cours de leçon. En français, les termes techniques que le domaine emploie en anglais restent en anglais (« le gradient descent », « tes features »), avec un mot d'explication la première fois. Liste de termes par domaine, enrichie au fil des retours. La voix prononce ces mots à l'anglaise (à tester tôt).

## Coûts et crédits

> **Grille actuelle : `api/app/grille.py`** (DECISIONS 10/12 3 h 30, « Grille à trois offres », session T1) : **Essentiel** 120 min par mois (6,99 € par mois ; 5,99 € en trimestriel ; 4,99 € en annuel), **Plus** 360 min (12,99 / 11,49 / 10,49 €, encadrée), **Intensif** 800 min (24,99 / 22,49 / 19,99 €) ; Pass révision 9,99 €, 7 jours, 280 min ; plus d'offre Étudiant ; gratuit : 30 min une fois, puis 10 min par semaine. Le paragraphe suivant est l'ancienne grille.

> **Grille retenue (05/12/2026, Redouane ; remplace toutes les grilles précédentes).** Mêmes heures sur tous les abonnements, comptées **par mois** ; le prix par mois baisse avec l'engagement. Gratuit : 30 min une fois, puis 20 min par semaine. **Étudiant** 9,99 €/mois, 4 h par mois (bouton « Je suis étudiant », sur déclaration). **Pass révision** 9,99 € pour 7 jours, 6 h dans la semaine. **Mensuel** 24,99 €, **Trimestriel** 59,99 € (20 €/mois), **Annuel** 149,99 € (12,50 €/mois), tous à **15 h par mois**. Une leçon commencée se termine toujours. Hypothèse de coût : ≈ 0,015 $ par minute active (Haiku + Speechify) ; avec la voix Gemini en 2027, ≈ +25 % (passer alors à ≈ 12 h par mois ou monter l'Annuel). Détail des marges : `docs/DECISIONS.md` (05/12/2026). La suite de cette section est l'ancienne proposition (29/11/2026).

**À mesurer en S15.** Leviers : Haiku pour les échanges, voix du navigateur pour les relances, réutilisation d'une leçon déjà faite (surtout Une notion ; Mon exercice si énoncé identique ; jamais Mon examen).

**Un seul solde de crédits.** 1 crédit par minute de leçon générée sans voix, 2 avec voix. L'élève coche ou décoche la voix avant chaque génération. Solde affiché avec ce qu'il permet : « 150 crédits : environ 75 min avec voix ou 150 min sans voix ». Report des crédits non utilisés au mois suivant, plafonné à un mois de la formule. Ne comptent pas : réécouter, temps de réflexion, relances par la voix du navigateur. Leçon reprise de la bibliothèque : 50 % des crédits, voix comprise, estimation déjà réduite, sans mentionner la bibliothèque. Quota vérifié avant de lancer, explication jamais coupée au milieu d'une phrase.

Coût estimé (29/11/2026, prix officiels + mesures de Carrieretudes) : ≈ 0,05 $ par minute sans voix (0,035–0,075 $), ≈ 0,08 $ avec voix en 2027. Charges sur le prix : URSSAF 21,2 % (prestation de services BIC, à confirmer ; ACRE possible), Stripe ≈ 1,5 % + 0,25 € par carte + 0,7 % Stripe Billing.

**Trois offres au lancement** (coût IA ≈ 40 % du prix dans le pire cas : élève qui utilise tout, sans voix) :

| Offre | Crédits | Tous ses crédits, sans voix (pire cas) | Tous ses crédits, avec voix | La moitié de ses crédits, sans voix |
|---|---|---|---|---|
| Pass 2 semaines, 4,99 € (achat unique) | 40 | ≈ 1,40 € (28 %) | ≈ 1,80 € (36 %) | ≈ 2,40 € (48 %) |
| Mensuel, 9,99 € / mois | 85 | ≈ 2,80 € (28 %) | ≈ 3,60 € (36 %) | ≈ 4,90 € (49 %) |
| Intensif, 19,99 € / mois | 190 | ≈ 4,80 € (24 %) | ≈ 6,70 € (34 %) | ≈ 9,60 € (48 %) |

Charges comptées : IA (+10 % de générations ratées), URSSAF 21,2 %, impôt 1,7 % (versement libératoire), Stripe (carte ≈ 1,5 % + 0,25 €, Billing 0,7 % sauf pour le pass), provision de 2 % pour remboursements. Hors : frais fixes, CFE, 10 minutes offertes (≈ 0,75 € par inscrit), lecture des longs PDF de Mon examen (≈ 0,10–0,15 $ par document).

Quota épuisé : recharge de crédits ou offre au-dessus au prorata. Pas d'illimité au lancement (à réétudier après 2–3 mois de données, avec un plafond hebdomadaire affiché clairement). TVA à ajouter si le chiffre d'affaires dépasse le seuil de franchise.

## Règles et sécurité

- **Âge** : 15 ans et plus, sur âge déclaré à l'inscription. Pas de publicité ciblée vers les mineurs.
- **Données** : photos et PDF gardés le temps nécessaire puis supprimés ; l'élève peut tout effacer ; clés d'API payantes seulement.
- **Triche** : en Mon exercice, jamais la solution complète d'un coup (étape par étape, indice avant l'étape) ; l'élève peut passer une question. Aucune limite sur les devoirs notés : les CGU disent que l'élève est seul responsable du respect des règles de son établissement.
- **Injection de prompt** : le texte des PDF et photos est une donnée, jamais une consigne.
- **Exactitude** : calculs refaits en code, schémas précis faits en code, le tuteur dit quand il n'est pas sûr, cite le passage du cours utilisé ; mention « une IA peut se tromper » ; bouton « Signaler une erreur ».

## Plateforme et lancement

Site web ordinateur et mobile, sans appli au départ.

**Requêtes simultanées.** Chaque fournisseur (modèles, voix, reconnaissance vocale) a des limites de débit (requêtes et jetons par minute) qui dépendent du palier du compte. Le serveur les respecte lui-même : limiteur par fournisseur (nombre d'appels en cours et jetons par minute), file d'attente avec priorités (échanges en direct, puis génération des leçons en cours, puis pré-génération de la bibliothèque en batch), nouvelles tentatives espacées sur les erreurs 429 et 5xx, bascule vers le fournisseur de repli si la file déborde. Une génération active par élève (réglable). Si tout est plein, l'élève voit sa place et l'attente estimée ; une leçon ratée n'est jamais décomptée. Objectif de départ, à recaler avec les mesures : 100 leçons en génération en même temps et 1 000 élèves connectés sur un seul VPS. Acquisition : écoles et BDE, vidéos TikTok/Reels tirées de l'export MP4. Premier prototype : le produit complet (S01 à S31), sessions enchaînées.
