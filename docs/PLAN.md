# Griboard — plan de développement

Spec produit : `docs/SPEC.md`. Décisions : `docs/DECISIONS.md`. État : `docs/ETAT.md`.

## Règles des sessions

- Les choix de chaque bloc se font avec Redouane dans le chat Claude, avant le prompt : le prompt et `docs/DECISIONS.md` contiennent déjà ces décisions. Claude Code ne pose pas de questions de cadrage, il exécute le prompt.
- Une session = un prompt = moins de 150k tokens. Claude Code lit `CLAUDE.md`, `docs/ETAT.md`, puis seulement les fichiers que le prompt cite.
- Fin de session : tests verts, branche `sNN-<nom>`, push, `docs/ETAT.md` et `docs/JOURNAL.md` à jour, résumé final au format de `CLAUDE.md`.
- Redouane lance le prompt et colle le résumé dans le chat. Claude vérifie sur le dépôt, met à jour ce plan, puis écrit le prompt suivant.
- Moteur de tableau réécrit de zéro (rien n'est copié de Carrieretudes).
- **Recette sans dépense d'API d'abord** : le prompt du scénario est mis au point à la main dans claude.ai (abonnement de Redouane) ; le JSON obtenu est collé dans le lecteur `/dev/lecteur`, qui le valide et le joue. L'API n'arrive qu'ensuite, avec une comparaison des modèles.

## Stack

- `api/` : FastAPI (Python 3.12), SQLAlchemy + Postgres, Pydantic, SymPy, SDK Anthropic (Sonnet, Haiku), Gemini TTS.
- `web/` : Next.js + TypeScript, tableau en SVG animé, MathJax (sortie SVG), police manuscrite.
- Schéma du scénario défini en Pydantic, exporté en JSON Schema puis en types TypeScript (une seule source).
- Docker Compose (api, web, postgres) ; Caddy sur un VPS en production.

## Blocs et sessions

### Premier prototype complet (S01 à S35, plus S03b, S05b et S05c)

Le premier prototype contient **tout** le produit : rendu riche, les trois modes, comptes et paiement, fin de leçon et exports, règles et mise en ligne. Les sessions s'enchaînent sans pause (rythme visé : environ une par jour) ; la date de mise en ligne sera fixée quand le rythme sera connu.

| Bloc | Session | Objectif |
|---|---|---|
| A. Fondations | S01 | Monorepo : api `/health`, web vide, Docker Compose de dev, CI GitHub Actions (pytest, lint, build) ; emplacement unique par fournisseur (modèles, voix, reconnaissance vocale), **asynchrone, avec limiteur de requêtes simultanées et nouvelles tentatives** |
| B. Format du scénario | S02 | Schéma v1 (tableau 1600×900 en paysage, placement mixte : zones nommées pour texte et formules, coordonnées pour les dessins ; étapes découpées en temps « phrase + dessin » ; plusieurs tableaux par leçon) : étapes `explique`/`question`, primitives SVG libres, **fiche collée** (feuille scotchée : énoncé, rappel, croquis), couleurs libres, variables animées et liaisons ; JSON Schema et types TS ; 3 scénarios écrits à la main (cône, pont, gradient descent) ; **format qui permet la génération progressive** (une étape jouée pendant que la suivante s'écrit) ; `docs/SCENARIO.md` |
| | S03 | Validateur, partie 1 : parseur et évaluateur d'expressions sûrs (pas d'`eval`), ligne de temps échantillonnée, mesure des textes avec la plus large des 4 polices, rangement des zones et des éléments ancrés, **chevauchements sur toute la durée des animations**, superpositions voulues déclarées, zones réservées (sous-titre, miniatures, coin de la fiche collée), **petites collisions corrigées par le code**, rapport d'erreurs ciblées avec suggestions ; fiche collée repliable en coin |
| | S03b | Validateur, partie 2 : contraste des couleurs (clair et sombre), LaTeX valide et mesuré, valeurs affichées recalculées (SymPy), réponses attendues vérifiées ; endpoint `POST /scenario/valider` |
| C. Lecteur du tableau | S04 | Rendu SVG d'un scénario, tracé « à la main », police choisie par l'élève (3 manuscrites + 1 lisible), MathJax ; **contrôle des chevauchements dans le navigateur** (boîtes réelles après rendu, petit décalage automatique sinon refus) ; page `/dev/lecteur` avec une zone « coller un scénario » qui valide puis joue |
| | S05 | Variables animées : horloge, éléments liés recalculés à chaque image ; le cône et le pont doivent rejoindre les références |
| | S05b | **Niveau visuel** (références `docs/design/references/`) : nettoyage des captures S04, trait « fait main » léger, primitives cote / ligne de rappel / vagues / dégradé / hachures, **symboles** (définis dans le scénario + bibliothèque intégrée, génie civil et mécanique d'abord), formules simples écrites à la main, cône / pont / gradient refaits au niveau des références |
| | S05c | **Moteurs transverses** (avant la recette S07) : tableaux (variations, signes, double entrée), nœud + arête avec disposition automatique (arbre pondéré, graphe, arbre généalogique, réseau de neurones), boîtes + flèches typées étiquetées (institutions, causes-conséquences, schéma actantiel), frise à registres, conteneurs et bulles, accessoires et expressions du bonhomme, foule et grille de N silhouettes (proportions) |
| | S06 | Tableau pleine page et bouton plein écran ; **mode pas à pas** (sans voix) et **bruit de feutre** désactivable ; **changement de tableau** : l'ancien se rétracte en miniature en haut à gauche, pile des anciens tableaux qui se déroule au clic, rouvrir en grand / croix pour rétracter, miniatures masquables ; lecture, pause, retour, vitesse, « Passer » ; sous-titre karaoké dans la bande réservée en bas ; encadré « À toi » avec QCM cliquables ; barre de réponse (cachée pendant l'animation) ; historique en panneau dépliable ; étape `question` qui fige ; sur téléphone, leçon en paysage avec écran « Tourne ton téléphone » ; mobile et ordi ; captures Playwright |
| D. Génération | S07 | **Prompt du scénario v1** (`docs/PROMPT_SCENARIO.md`, index des symboles généré), gabarit de reprise, **commande de recette** (validation + captures + `docs/recette/RAPPORT.md`), route `/lecon/recette-NN` ; puis **recette dans le chat** : Claude écrit les 16 scénarios en suivant le prompt et les pousse, Redouane lance la recette et renvoie rapport et captures, jusqu'au seuil (≥ 4/5, 14/16 valides en 2 reprises au plus, aucun faux calcul) |
| | S08 | Appel d'API : boucle validateur → reprise ciblée (2 essais) ; journal tokens/coût ; CLI `generer` ; **comparaison des modèles** (budget 15 $ : présélection sur 8 énoncés, les 16 pour les finalistes) : Claude (Haiku, Sonnet, Opus) **et des modèles moins chers ou open source** (via un fournisseur d'API compatible) : qualité, taux de validation, coût, temps ; **cascade Haiku → modèle plus fort avec le validateur** (taux de scènes renvoyées = chiffre clé) ; **limites de débit réelles de nos comptes** (requêtes et jetons par minute) relevées et mises en configuration, file d'attente avec priorités, une génération active par élève ; liste priorisée dans « Tests de coûts » ci-dessous ; une nouvelle tentative sur délai dépassé |
| | S09 | Photo/PDF → énoncé (vision) ; cadrage par Haiku |
| | S10 | Autres entrées : slides (PowerPoint), Word et texte (.docx, .txt, .md), liens de pages web (texte de la page), liens YouTube (lus par Gemini à partir du lien : basse résolution, faible fréquence d'images, durée maximale, coût en crédits affiché, résumé gardé par vidéo ; transcription collée en secours) ; tout est traité comme une donnée (injection de prompt) |
| E. Voix | S11 | **Comparaison des voix** : Gemini Flash TTS, Gemini Flash-Lite TTS (moins chère) et une voix open source hébergée, **test d'écoute à l'aveugle avec des étudiants** (naturel, français, termes anglais) ; une voix « robot » est éliminée d'office ; puis la retenue par étape, cache par hash, durée → vitesse du tracé ; instant de chaque mot pour le sous-titre karaoké ; voix du navigateur pour les relances ; prononciation des termes anglais |
| F. Interaction | S12 | Choix « Guide-moi » / « Explique-moi » avant de lancer ; réponses texte, QCM (corrigé localement), micro (Web Speech en local, API en secours) ; évaluation rapide : juste / indice / étape montrée ; latence < 2 s ; plafond d'échanges par leçon |
| | S13 | Questions de l'élève en cours de leçon (courte → réponse orale + annotation au tableau ; schéma → mini-scène insérée puis reprise) ; recentrage hors sujet ; « Explique-moi autrement » ; réécriture de la suite si l'élève part ailleurs |
| G. Interface et mesures | S14 | **Interface et identité visuelle**, d'après les maquettes du canevas « Griboard — accueil » : accueil retenu (titre qui change selon le mode, sélecteur des 3 modes, zone de dépôt, post-it, 3 étapes), écran « tableau prêt », leçon, Mes tableaux ; thème clair et sombre, turquoise, Gribou dans un coin et ses expressions (variantes du SVG), paramètres (police, voix), sous-titre et barre aux couleurs de la marque |
| | S15 | Mon exercice de bout en bout (point d'étape, pas la fin du prototype) ; coût réel par minute avec et sans voix ; **minutes réellement générées dans une leçon typique** (contre le temps passé par l'élève) ; choix entre crédits mensuels et limites semaine + jour ; part des leçons reprises de la bibliothèque ; cône et pont générés depuis un énoncé ; **petit test de charge** avec fournisseurs simulés (20 leçons en même temps) ; `docs/mesures/prototype.md` → recalage des crédits |
| H. Rendu riche et bibliothèques | S16–S23 | Selon `docs/recherche/symboles-par-domaine.md` : **H1** électricité et automatique (dipôles CEI, variante US en paramètre, circuits sur grille, ALI, schéma-bloc, Bode) + optique, vecteurs, ⊙/⊗, lignes de champ, niveaux d'énergie ; **H2** chimie de labo (verrerie à points d'accroche, montages, pictogrammes SGH) et SVT (cellule, génétique, cycles, régulation) ; **H3** géographie et histoire (figurés paramétrables, légende automatique, **fonds de carte libres**, carte historique, pictogrammes d'époque) ; **H4** ≈ 450 pictogrammes (dessinés **dans le chat Claude** par lots relus, dès que S05b a fixé le format ; le code se limite au chargement et aux contrôles) ; puis code libre en bac à sable, graphes interactifs (maths), simulations (physique), molécules (chimie), code pas à pas ; P2/P3 si les mesures le justifient ; musique plus tard |
| I. Modes | S24–S26 | Une notion + bibliothèque (réutilisation à 50 %, pré-génération en batch des leçons fréquentes) ; Mon examen (PDF découpé une fois par Haiku, plan et crédits estimés affichés, génération à la demande, longueur selon la difficulté, une leçon par chapitre avec exercice) ; FR/EN + liste des termes anglais |
| J. Comptes et paiement | S27–S30 | Compte au dernier moment (Google, e-mail, envois rattachés, effacement à 24 h) ; crédits (1 par minute sans voix, 2 avec), **limites par semaine + par jour** (structure préférée) ou crédits mensuels, réglables par configuration ; offres Pass 4,99 € / Mensuel 9,99 € / Intensif 19,99 € (Stripe), recharges, changement d'offre ; **offre gratuite hebdomadaire** (Mon examen et export MP4 réservés aux abonnés) ; suivi du budget gratuit |
| K. Fin de leçon | S31–S32 | Quiz, cartes mémo, historique rejouable, export image/PDF ; export MP4 (dont format vertical pour TikTok) |
| L. Règles et mise en ligne | S33–S35 | 15 ans et plus (âge déclaré), **bascule de secours testée si Gemini est coupé**, analyse d'impact RGPD (AIPD), CGU/CGV/confidentialité, mention IA, « Signaler une erreur », tests d'injection de prompt ; anti-abus (essais liés au compte, limites, recentrage du tuteur) ; **capacité** : limiteur partagé (Redis), test de charge complet avec fournisseurs simulés (objectif 100 leçons en génération, 1 000 élèves connectés), message d'attente avec place dans la file ; déploiement VPS ; **page admin** (coût par leçon, conversion des essais, élèves qui reviennent, file d'attente, erreurs 429, bascules) ; **recette finale** des trois modes de bout en bout, du compte au paiement et à l'export |

## Idées pour plus tard

- Licences pour les écoles : comptes groupés, et une option réglée par l'école pour bloquer « Passer » ou les solutions sur les devoirs.

## Tests de coûts (S08, S11)

**Gemini est utilisé malgré sa clause des 18 ans (décision de Redouane)** : un modèle et une voix de repli sont testés en même temps. Rapport complémentaire : `docs/recherche/complements-ue-distillation.md`. Fine-tuning et distillation : pas un levier à court terme.

Liste priorisée dans le rapport `docs/recherche/modeles-et-couts.md` (gros fichier : lire par sections) : S08 — Haiku 5.5 seul, cascade Haiku → Sonnet avec le validateur (mesurer le taux de scènes renvoyées), Gemini Flash / Flash-Lite, coordonnées calculées par le lecteur, échanges rapides, photos, puis GPT-6 Luna et Mistral Large 4 UE ; pas de DeepSeek, Kimi ni Mistral Small 4 (RGPD ou qualité). S11 — écoute à l'aveugle (Gemini Flash et Flash-Lite, WaveNet, Neural2, Simba, Kyutai, Kokoro), alignement des mots local ou Voxtral, coût GPU de Kyutai, reconnaissance vocale locale du navigateur. Piste forte : bibliothèque de leçons générées en batch puis rejouées.

## Hors code

Toutes les actions de Redouane (comptes, clés, Google, Stripe, domaine, juridique), avec la session avant laquelle chacune doit être faite : `docs/ACTIONS_REDOUANE.md`.
