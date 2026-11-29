# Bâtir le vocabulaire visuel de Griboard

Griboard n'a pas besoin de milliers de dessins figés. Il lui faut **trois choses à la fois**. D'abord, un petit noyau de **symboles normalisés exacts** : liaisons et appuis de mécanique, dipôles CEI, verrerie, figurés de croquis, pictogrammes SGH, formes d'organigramme. Ensuite, une douzaine de **moteurs paramétrés** qui produisent les objets les plus fréquents des corrigés : repère et courbe, tableaux, arbres et graphes, frise, carte avec légende, schéma-bloc, circuit, diagrammes thermodynamiques. Enfin, un **bonhomme paramétrable** avec ses accessoires, plus environ 450 pictogrammes génériques pour « imager les mots » des énoncés. Le dessin libre du modèle ne vient qu'en dernier recours.

Une règle simple fixe le partage. Tout ce qui est **normé** va en bibliothèque, parce qu'une forme approximative y serait fausse. Tout ce qui est une **situation** (plan incliné, montage, schéma d'institutions) se compose à partir de primitives. Tout ce qui est **illustratif** (un roi, une urne, un camion) passe par le bonhomme, les pictogrammes ou le dessin libre.

Le gros de l'effort, c'est le transverse. Les primitives et moteurs partagés servent tous les domaines : un même moteur « nœud + arête » dessine l'arbre pondéré, l'arbre généalogique, le réseau de neurones et le graphe des liaisons. Ils passent donc avant les bibliothèques de domaine.

Pour les icônes, la base la plus sûre en usage commercial est en **CC0** (Open Peeps, Humaaans, Openclipart) et en **MIT/ISC** (Tabler, Phosphor, Iconoir, Lucide). OpenMoji impose le share-alike. ARASAAC, unDraw, Noun Project et Streamline gratuit sont à écarter.

Dernière précaution : presque toutes les priorités ci-dessous sont des **jugements d'expert**, pas des mesures. Aucune note n'a compté les figures d'un corpus de corrigés. Il faut donc les valider sur les 16 énoncés de recette et sur quelques annales avant de figer la bibliothèque.

**Comment lire ce rapport.** Une affirmation suivie d'un lien vient d'une source lue (programme officiel, norme, cours, licence). Une affirmation marquée **[inférence]** vient de la connaissance du domaine ou d'un raisonnement de conception, sans source vérifiée. Dans l'inventaire final, la colonne « Base » distingue **S** (sourcé) et **I** (inférence).

## Les programmes officiels prescrivent déjà la plupart des dessins

Le vocabulaire visuel des corrigés n'a rien d'arbitraire : les textes officiels l'exigent souvent mot pour mot.

**Physique.** Au lycée, il faut « représenter les vecteurs vitesse et accélération à partir d'une chronophotographie » et « représenter le schéma d'une lunette afocale modélisée par deux lentilles minces convergentes » ([Programme Tle spécialité](https://cache.media.education.gouv.fr/file/SPE8_MENJ_25_7_2019/92/9/spe249_annexe_1158929.pdf)). En 1re, le programme demande d'« exploiter un diagramme de niveaux d'énergie » et de réaliser un montage « conformément à un schéma électrique normalisé » ([Programme 1re spécialité](https://www.snes.edu/IMG/pdf/physique_spe_annexe_1eg_bo.pdf)). En PCSI, on doit « tracer l'allure des cartes de champs magnétiques pour un aimant droit, une spire circulaire et une bobine longue » et tracer le diagramme de Bode d'un ordre 1 ([Programme PCSI](https://agreg.phys.ens.fr/documents/Programmes/CPGE1_PCSI_physique.pdf)).

**Chimie.** Le programme de Terminale demande de représenter :
- le schéma de Lewis, les formules topologiques et les flèches courbes d'un acte élémentaire ;
- le diagramme de prédominance d'un couple acide-base ;
- le fonctionnement d'une pile.

Il demande aussi de réaliser un chauffage à reflux, une distillation fractionnée, une CCM et un titrage pH-métrique ([BO Tle physique-chimie](https://cache.media.education.gouv.fr/file/SPE8_MENJ_25_7_2019/92/9/spe249_annexe_1158929.pdf)). La BCPST ajoute Cram, Newman, le conformère du cyclohexane, les profils réactionnels, la VSEPR AXnEm et les orbitales s et p ([Programme BCPST1](https://perso.ens-lyon.fr/iris.mercier/fichiers/programmes/progBCPST1.pdf)).

**Maths.** La spécialité de Terminale impose de « représenter la situation par un arbre ». Elle impose aussi les tableaux de variations de ƒ, ƒ′ et ƒ″, les solides usuels (cube, pavé, tétraèdre) dans un repère orthonormé et le triangle de Pascal ([Programme spécialité Terminale](https://eduscol.education.gouv.fr/sites/default/files/document/spe246annexe1158907pdf-84159.pdf)). Le corrigé complet du bac 2024 Métropole confirme ce socle étroit : il n'emploie que des courbes avec asymptote, un arbre pondéré à trois branches, une figure de l'espace, un tableau de signes et une **aire hachurée** entre deux courbes ([Corrigé bac 2024](https://groupe-reussite.fr/ressources/wp-content/uploads/Annales/bac/maths/corrige-bac-maths-2024-metropole.pdf)).

**SES.** Le programme exige d'« illustrer et interpréter les déplacements des courbes et sur les courbes », ainsi que les surplus du consommateur et du producteur ([Programme SES 1re](https://www.snes.edu/IMG/pdf/ses_spe_annexe_1eg_bo.pdf)).

**SVT.** Le programme demande de représenter un réseau d'interactions biotiques, de construire un cycle biogéochimique, de réaliser des caryotypes et d'exploiter des arbres généalogiques ([Programme SVT 1re](https://eduscol.education.gouv.fr/sites/default/files/document/spe648annexe1063542pdf-82878.pdf)). Le bac SVT 2025 demandait un schéma du poil absorbant, du xylème, du stomate et du chloroplaste. Il demandait aussi un échiquier de croisement et une électrophorèse d'allèles ([Nomad Education, bac 2025](https://www.nomadeducation.fr/blog/articles/2025-06-13/bac-2025-sujets-et-corriges-de-spe-svt-nw17a026)).

**Ce que cela implique.** Le contenu est stable et prévisible, mais il se répartit en deux natures très différentes.

La première est faite de **symboles à forme fixe**. La France suit la NF EN 60617, reprise de la CEI 60617. Les normes américaines IEEE/ANSI 315 et 91 ont été inactivées en 2019 ([Wikipedia, Electronic symbol](https://en.wikipedia.org/wiki/Electronic_symbol)). La mécanique compte **12 liaisons usuelles** normalisées par l'ISO 3952, avec la règle « degrés de liberté + degrés de liaison = 6 » ([Wikipédia, Liaison](https://fr.wikipedia.org/wiki/Liaison_(m%C3%A9canique))). Le CLP compte **9 pictogrammes de danger**, de SGH01 à SGH09 ([INRS](https://inrs.fr/dms/inrs/PDF/pictogrammes-CLP/pictogrammes-CLP.pdf)).

La seconde est faite de **constructions à données** : courbes, tableaux, arbres, diagrammes N/T/M, cycles thermodynamiques. Aucune image figée ne peut les produire ; seul un moteur qui calcule à partir des valeurs le peut. Cette distinction structure toute l'architecture proposée plus bas.

Une limite à garder en tête : les tableaux graphiques des normes (NF EN ISO 3952-1, ISO 1219, NF EN 60617, ISO 10628-2) sont payants et n'ont pas été lus. La forme exacte de chaque symbole devra être vérifiée sur la base en ligne de la CEI ([IEC 60617 DB](https://library.iec.ch/grasymb/grasymb.nsf/(SysSymbol)/S01457)) ou par un enseignant.

## Les sciences humaines reposent sur des grammaires, pas sur des images

En histoire, géographie, lettres, droit et philosophie, ce qui est normé, ce sont des **règles de composition**, pas des formes.

**Le croquis de géographie** suit une grammaire stricte :
- trois familles de figurés : ponctuels, linéaires, zonaux ;
- « un figuré = un élément » ;
- la taille traduit l'importance ;
- le bleu est réservé aux flux maritimes ;
- couleurs chaudes pour les phénomènes dynamiques, froides pour les phénomènes marginaux ;
- aucune zone blanche ;
- ordre de pose : ponctuels, puis linéaires, puis zonaux ([Clio-prépas](https://clio-prepas.clionautes.org/wp-content/uploads/prepa/2022/11/methodologie.pdf)).

La nomenclature est elle aussi codifiée : mers en bleu, en majuscules, écrites droit ; pays en noir et en majuscules ; fleuves écrits le long du cours d'eau. Échelle, orientation et titre sont obligatoires ([andurand.net](https://andurand.net/eleves/methodologie/CroquisGeo.pdf)). La légende, en deux ou trois parties, se construit avant le croquis ([SchoolMouv](https://www.schoolmouv.fr/methodes-bac/le-croquis-cartographique/fiche-methode-bac)).

Conséquence produit : une quinzaine de figurés paramétrables (forme × taille × couleur), une légende générée automatiquement et quelques fonds de carte simplifiés couvrent l'essentiel du lycée **[inférence]**.

**Les fonds de carte sont le vrai verrou.** Le modèle ne sait pas tracer de façon fiable le contour de la France ou de la Méditerranée **[inférence]**. Et les notes n'ont identifié aucune source libre de fonds de carte : c'est à rechercher.

**La frise chronologique** a ses propres règles. Elle porte un axe gradué « comme une règle », avec les dates sous la frise. Les périodes sont des barres, les règnes et les biographies des flèches. Pour plusieurs thèmes, on superpose des registres, et « une rupture dans l'écoulement du temps doit être visuelle » ([Fiche méthode frise](https://lewebpedagogique.com/madameanselme/files/2021/09/FM-LYCEE-FRISECHRONO.pdf)).

**En lettres**, le modèle actantiel de Greimas a six actants en trois couples : sujet/objet, adjuvant/opposant, destinateur/destinataire ([Wikipedia, Actantial model](https://en.wikipedia.org/wiki/Actantial_model)).

**En droit**, la pyramide de Kelsen compte « en général 4 ou 5 étages » : constitutionnalité, conventionnalité, légalité, principes généraux du droit, réglementaire ([Les Sherpas](https://sherpas.com/blog/pyramide-kelsen/)). Les fiches des institutions de la Ve République s'organisent autour de relations précises : élection, nomination, motion de censure, dissolution, saisine ([vie-publique.fr](https://www.vie-publique.fr/fiches/institutions-de-la-republique)).

Tous ces schémas se ramènent à **un seul moteur de boîtes et de flèches typées et étiquetées par un verbe**, avec des gabarits de disposition (pyramide, triangle, deux colonnes, entonnoir) **[inférence]**.

**Imager les mots.** C'est ici que la demande du produit est la plus forte : un roi, une foule, un soldat de 1914. Aucune source ne liste les personnages ou les objets à dessiner par période. Les listes de l'inventaire sont des propositions éditoriales.

La recommandation qui ressort de toutes les notes est l'**assemblage**. On part d'un bonhomme de base, on lui ajoute un accessoire d'identité (couronne, casque, bonnet phrygien, fourche) et une couleur. On compose ensuite la scène : « le roi signe le traité devant la foule ». Ce modèle est validé par Open Peeps, construit à partir de bras, de jambes et d'expressions combinables, qui annonce « over 584,688 possible combinations » ([Open Peeps](https://openpeeps.com)). Humaaans suit la même logique ([Humaaans](https://www.humaaans.com)).

Les probabilités ont besoin du même système. Les contextes d'un seul cours de 1re couvrent déjà le dépistage (malades/sains, positif/négatif), les élèves d'une classe (garçons, lunettes), le contrôle qualité d'une chaîne et le dé ([Cours 1re, L. Paternault](https://paternaultlouis.forge.apps.education.fr/cours-1generale-math-tronccommun/1statsproba/cours.pdf)). Le dépistage avec faux positifs est un classique documenté par Eduscol ([Eduscol doc 25492](https://eduscol.education.fr/document/25492/download)). D'où l'intérêt d'une **grille de N silhouettes** (icon array) dérivée du bonhomme, pour visualiser « 1 000 personnes dont 2 % malades » **[inférence, pratique anglophone non vérifiée dans les manuels français]**.

## La bibliothèque s'organise en sept couches, du plus exact au plus libre

Le format déjà prévu en S05b fournit la plomberie : `header.symbols` (un symbole est un groupe de dessins en coordonnées locales, avec des points d'accroche nommés), l'élément `use`, la bibliothèque `lib:` en JSON par domaine dans `api/app/scenario/symbols/`, et un trait « fait main » déterministe (`rough.ts`, graine = identifiant de l'élément). Il reste à décider ce qui va dans quelle couche. La proposition ci-dessous est une **inférence de conception**, fondée sur les notes.

| Couche | Contenu | Qui la produit | Garantie |
|---|---|---|---|
| 1. Primitives de tracé | trait, flèche (droite, courbe, épaisse, double, pointillée), cote, ligne de rappel, vagues, hachures, dégradé, conteneurs (cadre, bulle de parole et de pensée, parchemin, bannière), surlignage | code (existe en partie depuis S05b) | exacte |
| 2. Moteurs paramétrés | repère + courbe + aire ; tableaux (variations, signes, double entrée, trace, bilan, compte en T, échéancier, confusion) ; nœud + arête (arbres, graphes, réseaux de neurones, organigrammes) ; boîtes + flèches typées ; frise à registres ; carte (fond + figurés + légende auto) ; circuit sur grille ; schéma-bloc ; diagrammes spécialisés (cloche de saturation, Bode, oscillogramme, N/T/M) ; molécules ; portée musicale | code, à partir de données du scénario | exacte, calculée |
| 3. Symboles normalisés `lib:` | liaisons et appuis, dipôles CEI, portes logiques, verrerie, SGH, formes ISO 5807, figurés de croquis, symboles d'arbre généalogique, solfège | humain + Claude hors ligne, relus | conforme à la norme |
| 4. Bonhomme paramétrable | âge, silhouette, pose (angles d'articulation), expression, accessoires ancrés, foule et icon array | code (générateur) | cohérent partout |
| 5. Pictogrammes génériques | environ 450 objets, lieux, animaux, véhicules, concepts | générés hors ligne par Claude, contrôlés par vision, relus | style unifié, validé |
| 6. Symboles du scénario | dessin propre à une leçon, défini une fois et réutilisé | le modèle pendant la génération | validé comme un groupe |
| 7. Dessin libre | dernier recours, sous gabarit strict | le modèle | aucune au-delà du validateur |

**Couche 3 : pourquoi le normé ne peut pas être laissé au modèle.** Une résistance en zigzag dans un corrigé CEI, une liaison pivot sans butées, une porte logique mal formée : chacune est une erreur au sens de la norme, pas un simple défaut de style. La note sur l'électricité en tire la règle de partage qui fonde toute l'architecture : tout symbole normé en bibliothèque, toute situation composée, toute illustration laissée au modèle ou aux pictogrammes.

Chaque entrée du catalogue devrait porter **[inférence]** :
- les noms français et anglais avec leurs alias, pour retrouver le symbole à partir des mots de l'énoncé ;
- les points d'accroche (bornes d'un dipôle, col d'un ballon) ;
- les paramètres, par exemple `style: cei|us` ou le nombre de panneaux d'un treillis ;
- la source et la licence ;
- le statut de relecture et la priorité.

Le prompt ne recevrait que l'index des noms du ou des domaines détectés, pas les géométries, pour économiser des tokens.

**Couche 4 : le bonhomme.** On ne trouve pas de bibliothèque open source de bonhommes paramétriques en SVG prête à l'emploi. Il faut donc l'écrire. La conception proposée **[inférence]** :
- un squelette d'une dizaine de points ;
- un paramètre `age` qui joue sur le rapport tête/corps, avec dos voûté et canne pour la personne âgée ;
- des poses définies par angles d'articulation ;
- des accessoires ancrés sur des points (couronne sur la tête, épée en main, blouse sur le torse) ;
- une expression des yeux et de la bouche, avec 8 à 12 variantes.

La foule est formée de n instances avec des variations tirées d'une graine. Ce seul générateur remplace quatre catégories de la taxonomie : personnes, métiers, émotions et groupes.

**Couche 5 : les pictogrammes.** Les LLM ne suffisent pas à les dessiner à la volée. Le banc d'essai SVGenius (2 377 requêtes, 22 modèles) montre que les modèles propriétaires dominent mais que **tous se dégradent quand la complexité augmente** ([SVGenius](https://arxiv.org/abs/2506.03139v1)). StarVector relève des pertes précises : nombre exact de cercles, formes imbriquées, sens des flèches ([StarVector](https://arxiv.org/html/2312.11556v3)).

L'effort de réflexion maximal n'est pas une solution. Dans le test informel du pélican de Simon Willison (novembre 2026), Sonnet 5.5 en effort max a consommé 128 000 tokens pour 1,28 $ sans produire de SVG. Opus 5.5 a connu le même échec. Claude Fable 5.2 en effort xhigh a donné le meilleur résultat ([Simon Willison](https://simonwillison.net/tags/pelican-riding-a-bicycle/?page=1)). Ce test est désormais visé par l'optimisation des labos, et ces noms de modèles n'ont pas été recoupés ailleurs.

La bonne voie est donc de **générer les pictogrammes une fois, hors ligne** **[inférence]** :
1. Claude dessine chaque concept sous un gabarit strict : viewBox 0 0 100 100, 3 à 8 primitives, un trait distinctif, pas de texte.
2. Un rendu PNG est produit.
3. Un modèle de vision répond à « que représente ce dessin ? », et sa réponse est comparée au mot attendu.
4. Un humain relit.
5. Le pictogramme validé entre dans le catalogue.

Ce choix garantit le même « roi » dans toutes les leçons. Il évite aussi de payer à chaque scène des tokens et de la latence pour un résultat instable.

**Couches 6 et 7 : le filet de sécurité.** Le modèle reste libre, mais il obéit à des consignes tirées du sketchnoting. Mike Rohde résume le principe en une formule, « Ideas, Not Art », et il recommande de se constituer une bibliothèque d'éléments visuels ([The Big Draw](https://thebigdraw.org/5-keys-to-better-sketchnoting) ; [Sketchnote Handbook, index](https://ptgmedia.pearsoncmg.com/images/9780321857897/samplepages/0321857895.pdf)). Il identifie cinq éléments de base : cercle, point, ligne, carré, triangle.

Consignes proposées pour le prompt **[inférence]** :
- composer d'abord à partir de l'existant (une ville = trois bâtiments, une armée = cinq soldats) ;
- ne jamais dessiner un humain à main libre, toujours passer par le générateur ;
- ajouter une étiquette courte sous le dessin quand la reconnaissance est douteuse.

Les dessins de la couche 6 qui reviennent souvent devraient être mis en cache, relus, puis promus en couche 5.

Les mises en page de Rohde (linéaire, radiale, en chemin, modulaire) correspondent directement à des gabarits Griboard : la frise, la carte mentale, le schéma en colonnes.

**Le style.** Le trait « fait main » de S05b unifie déjà le rendu. Les icônes « contour » MIT/ISC, faites de chemins simples sans aplats avec un trait uniforme sur une grille de 24, se prêtent bien à cette conversion **[inférence]**. Material Symbols, conçu pour une police variable, est plus lourd à convertir. rough.js (MIT, moins de 9 ko, graine reproductible, option `preserveVertices` pour garder les articulations jointes) reste une référence ou un repli si `rough.ts` atteint ses limites ([rough.js](https://github.com/rough-stuff/rough)).

## Les licences tracent une frontière nette entre CC0/MIT et le reste

Pour un produit payant qui **modifie** les dessins et les **embarque** dans un logiciel, les conditions de licence décident de tout. Ces notes ne sont pas un avis juridique.

| Source | Licence | Usage commercial et modification | Verdict pour Griboard |
|---|---|---|---|
| Open Peeps | CC0 | libres ([Open Peeps](https://openpeeps.com)) | **Socle** (modèle de construction du bonhomme) |
| Humaaans | CC0 | libres ([Humaaans](https://www.humaaans.com)) | **Socle** |
| Openclipart | CC0 1.0, plus de 180 000 vecteurs | illimités, attribution non requise ([Openclipart](https://openclipart.org/share)) | **Socle** pour les sujets rares (châteaux, navires, animaux) ; qualité variable |
| Tabler (6 200+), Phosphor (9 000+), Iconoir (1 600+), Lucide (1 800+) | MIT / ISC | libres, garder le texte de licence ([allsvgicons](https://allsvgicons.com/blog/best-free-svg-icon-libraries-2026/) ; [Iconoir](https://github.com/iconoir-icons/iconoir)) | **Socle** (liste de concepts et géométries de référence) ; licences Tabler et Phosphor à revérifier dans les fichiers LICENSE |
| Material Symbols | Apache 2.0 | libres, avec mentions | Possible, conversion plus lourde |
| Remix Icon | Apache 2.0 jusqu'à la v4.8.0, licence propre ensuite | à vérifier ([allsvgicons](https://allsvgicons.com/blog/best-free-svg-icon-libraries-2026/)) | Figer une version ≤ 4.8.0 ou éviter |
| Dépôt des bibliothèques Excalidraw | dépôt marqué MIT, bibliothèques d'auteurs non précisées ([GitHub](https://github.com/excalidraw/excalidraw-libraries)) | incertain | Vérifier bibliothèque par bibliothèque |
| OpenMoji | CC BY-SA 4.0 | permis, mais attribution obligatoire et **remix distribués sous CC BY-SA** ([OpenMoji FAQ](https://openmoji.org/faq)) | À isoler dans un dossier séparé avec sa licence, ou à éviter |
| Streamline (gratuit) | propre | attribution avec lien, **plafond de 50 icônes et 25 illustrations par projet**, interdit de les offrir comme bibliothèque ([Streamline](https://help.streamlinehq.com/en/articles/5354376-streamline-free-license)) | **Exclu** |
| unDraw | propre | interdit de compiler pour un service concurrent, de redistribuer en packs, d'entraîner une IA ([unDraw](https://undraw.co/license)) | **Exclu** |
| Noun Project | CC BY 3.0 ou payant | modification soumise à accord écrit, entraînement IA interdit ([Noun Project](https://thenounproject.com/legal/terms-of-use/)) | **Exclu** |
| ARASAAC | CC BY-NC-SA | usage commercial « excluded » ([ARASAAC](https://aulaabierta.arasaac.org/en/terms-of-use)) | **Exclu** |
| Pictogrammes SGH/CLP, symboles CEI/ISO | réglementaires ou normalisés | les formes sont publiques par nature ; les tableaux des normes sont payants | Redessiner soi-même d'après la description, ne pas copier les PDF AFNOR **[inférence]** |
| Notation musicale (VexFlow, abcjs, polices SMuFL comme Bravura) | non vérifiées | — | À vérifier avant S-musique |

Deux règles pratiques en découlent **[inférence]** :
- tenir un dossier `LICENSES/` par source et un fichier `ATTRIBUTIONS.md`, et remplir un champ `source`/`licence` pour chaque symbole du catalogue ;
- ne donner comme exemples en contexte à Claude, lors de la génération hors ligne, que des sources dont la licence le permet. unDraw et Noun Project interdisent explicitement l'usage en IA.

Wikimedia Commons, qu'on pourrait vouloir utiliser pour les drapeaux ou les fonds de carte, a une licence fichier par fichier. Ce point n'a pas été vérifié.

## Inventaire priorisé par domaine

Légende. **P1** : indispensable (présent dans une majorité de corrigés du niveau). **P2** : fréquent. **P3** : occasionnel. Couche : **N** symbole normalisé (`lib:`), **G** moteur ou primitive paramétrés, **B** bonhomme, **Pi** pictogramme, **L** laissé au dessin libre ou aux symboles du scénario. Base : **S** sourcé (lien dans le corps du rapport ou ci-dessous), **I** inférence de domaine.

### Transverse : imager les mots (tous domaines)

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Bonhomme : bébé, enfant, ado, adulte, âgé (canne, dos voûté) ; homme ou femme ; poses debout, assis, marche, court, pointe, lève la main, porte un objet ; 8 à 12 expressions (content, triste, en colère, surpris, malade, pensif, qui parle) | B | S pour le principe modulaire ([Open Peeps](https://openpeeps.com)), I pour le détail |
| P1 | États et attributs : malade/sain, positif/négatif, lunettes, fumeur, élève (sac) ; foule ; icon array de N personnes | B | S pour les contextes ([Cours 1re](https://paternaultlouis.forge.apps.education.fr/cours-1generale-math-tronccommun/1statsproba/cours.pdf)), I pour le dessin |
| P1 | Accessoires de métier (environ 40) : médecin, enseignant, ouvrier, agriculteur, policier, pompier, cuisinier, scientifique, vendeur, client, juge | B | I |
| P1 | Hasard : dé (faces 1 à 6), pièce pile/face, urne et boules colorées et numérotées, cartes (♠ ♥ ♦ ♣), roue de loterie | Pi | I |
| P1 | Concepts et connecteurs : ampoule, ?, !, coche/croix, loupe, cible, engrenage, balance, escalier, cœur, cerveau, œil, horloge, sablier, globe, cadenas, lien, cycle | Pi | I (sketchnoting, liste non sourcée) |
| P2 | Catalogue générique d'environ 450 entrées : corps humain, animaux, plantes et nature, météo et ciel, nourriture (gâteau découpable en parts pour les fractions), objets du quotidien, bâtiments et lieux, véhicules, outils et labo, argent | Pi | I (taxonomie proposée) |
| P3 | Scènes composées (marché, classe, hôpital, chantier) | L | I |

### Génie civil et RDM

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Appui simple/rouleau, articulation, encastrement, sol hachuré, articulation interne ; biellette | N | S pour les types ([LibreTexts](https://eng.libretexts.org/Bookshelves/Civil_Engineering/Structural_Analysis_(Udoeyo)/01%3A_Chapters/1.03%3A_Equilibrium_Structures_Support_Reactions_Determinacy_and_Stability_of_Beams_and_Frames) ; [Cours RDM Sétif](https://iast.univ-setif.dz/Old-Websites/documents/Cours/Cours2RDMSTATIQUEPartie2L2Arch21.pdf)), I pour les formes |
| P1 | Charges : concentrée (et inclinée), répartie uniforme, triangulaire ou trapézoïdale, couple (flèche courbe), poids en G | N | S (LibreTexts) |
| P1 | Diagrammes N, T, M sous la poutre (aires hachurées, extrêmes) | G | S ([Synthèse diagrammes](https://moodle.luniversitenumerique.fr/pluginfile.php/873/mod_resource/content/1/SYNTHESE-DIAGRAMMES.pdf)) |
| P1 | Cotation (portée L, positions a et b), points nommés A, B, G | G | I |
| P2 | Treillis (nœuds, barres, coupe de Ritter), sections (rectangle, profilé en I, tube) avec axe neutre, répartition des contraintes σ ; portiques | N+G | S pour les structures, I pour le reste |
| P2 | Cercle de Mohr, courbe contrainte-déformation, déformée ; poussée hydrostatique triangulaire sur une paroi | G | I |
| P3 | Appui élastique, lignes d'influence, Cremona, ferraillage du béton armé, hachures de matériaux ISO 128, soudure ISO 2553 ; silhouettes de pont, barrage, grue | N / L | I |

### Génie mécanique et SI

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | 12 liaisons en 2D (deux vues chacune) : encastrement, pivot, glissière, hélicoïdale, pivot glissant, sphérique à doigt, rotule, appui plan, linéaire rectiligne, sphère-cylindre, sphère-plan, libre ; bâti hachuré ; une couleur par solide | N | S pour la liste ([Wikipédia](https://fr.wikipedia.org/wiki/Liaison_(m%C3%A9canique)) ; [Ellipses](https://editions-ellipses.fr/PDF/9782729860127_extrait.pdf)), I pour les formes exactes (norme payante) |
| P1 | Graphe des liaisons (solides = nœuds) ; schéma cinématique ; dynamique des forces (polygone) | G | S ([Ellipses](https://editions-ellipses.fr/PDF/9782729860127_extrait.pdf) ; [Bac STI2D 2013](https://sti.eduscol.education.fr/sites/eduscol.education.fr.sti/files/concours-examens/1001/1001-sti2d-ett-metropole-juin-2013-non-doublant.pdf)) |
| P1 | Repères et bases liées, figure de changement de base (angle θ), ⊙/⊗, vecteur action « A 1→2 » | G | S pour les torseurs et les bases, I pour les figures |
| P2 | Engrenages, roue et vis sans fin, pignon-crémaillère, poulies et courroie, came, bielle-manivelle, vérin, moteur « M », ressort, amortisseur | N | I |
| P2 | Chaîne d'énergie et d'information, diagrammes SysML (cas d'utilisation, exigences, états), éclaté avec nomenclature | G | S (bac STI2D 2013) |
| P3 | Liaisons en perspective 3D, symboles ISO 1219 complets (distributeurs, clapets), GRAFCET | N | S pour l'existence de la norme ([AFNOR ISO 1219-1](https://www.boutique.afnor.org/en-gb/standard/nf-iso-12191/fluid-power-systems-and-components-graphic-symbols-and-circuit-diagrams-par/fa024075/55032)), I pour le reste |

### Énergie, mécanique des fluides, thermodynamique

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Diagrammes (P,v) de Clapeyron, (T,s), (log P,h) avec cloche de saturation, isothermes et isentropiques, cycle numéroté de 1 à 4 | G | S ([ENS Lyon (P,h)](https://perso.ens-lyon.fr/fabrice.fourcade/Lec%cc%a7ons/Physique/LP14%20Machines%20thermiques/cpge-diagramme_ph.pdf.pdf) ; [Programme PCSI](https://agreg.phys.ens.fr/documents/Programmes/CPGE1_PCSI_physique.pdf)) ; (T,s) moins sourcé |
| P1 | Machine thermique en 4 blocs (compresseur, condenseur, détendeur, évaporateur), flèches Q et W, sources chaude et froide, frontière du système en pointillés | N+G | S |
| P1 | Réservoir, conduite, sections S1 et S2, niveaux z, surface libre ▽, Venturi, Pitot, manomètre en U, vidange (Torricelli) | N | S pour les objets ([Poly MDF Guelma](https://dspace.univ-guelma.dz/jspui/bitstream/123456789/14248/1/polycopie%20MDF-2ann%c3%a9e.pdf)), I pour ▽ |
| P1 | Paroi multicouche avec profil de température et schéma électrique équivalent | G | I |
| P2 | Échangeurs co-courant et contre-courant, profils de T, abaque ε-NUT ; lignes de courant ; Poiseuille et Couette ; courbes pompe/réseau ; Moody | G | S ([Mines Paris](https://direns.minesparis.psl.eu/Sites/Thopt/DiapJS/doc/S18/Echangeurs.pdf) ; Guelma), I pour pompe et Moody |
| P2 | Cycles Otto, Diesel, Rankine, Brayton ; pompe, turbine, compresseur | G+N | I |
| P3 | Psychrométrique, Mollier (h,s), tuyère avec choc, métacentre ; silhouettes de centrale, d'éolienne, de turboréacteur | G / Pi | S pour la tuyère et le métacentre (Guelma), I pour le reste |

### Électricité, électronique, électrotechnique, automatique

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Fil, nœud, croisement, borne, masse, terre ; flèches de tension (convention récepteur/générateur) et de courant | N | S pour les catégories ([Wikipedia](https://en.wikipedia.org/wiki/Electronic_symbol)), I pour la convention de flèche française |
| P1 | Générateurs de tension et de courant idéaux, pile, GBF ~, modèles de Thévenin et Norton ; résistance (rectangle CEI), condensateur, bobine, interrupteur, lampe, potentiomètre | N | S ([Wikipedia](https://en.wikipedia.org/wiki/Electronic_symbol) ; [Programme 1re](https://www.snes.edu/IMG/pdf/physique_spe_annexe_1eg_bo.pdf)) |
| P1 | Diode, LED, voltmètre et ampèremètre ; ALI (triangle, ∞, v+ et v−) et montages types (suiveur, inverseur, non-inverseur, intégrateur, comparateur, trigger de Schmitt) | N+G | S ([Cours ALI](https://davawen.github.io/Cours/rendered/Physique_Electricite_10-Amplificateur-Lineaire-Integre_main.typ.pdf)) |
| P1 | Schéma-bloc : bloc H(p), comparateur ±, point de prélèvement, perturbation, boucle de retour ; réponses indicielles d'ordre 1 et 2 ; Bode | G | S ([ENS Lyon, asservissements](https://perso.ens-lyon.fr/alexandre.klein/Historique/MP/MP27_Syst%c3%a8mesBoucl%c3%a9s/Introduction_aux_asservissements.pdf) ; PCSI) |
| P1 | Oscillogramme (grille, V/div, deux voies), charge et décharge RC (τ, 63 %), caractéristique I(U) avec point de fonctionnement | G | S (Tle, PCSI) |
| P2 | Zener, pont de Graetz, transistors bipolaire et MOSFET, thyristor ; portes logiques **CEI et US** ; bascules RS, D, JK, T ; chronogrammes | N+G | S (Wikipedia, programme PSI) |
| P2 | Moteur M (= ou 3~), génératrice, transformateur ; sectionneur, fusible, disjoncteur, contacteur KM, relais thermique, boutons marche et arrêt ; L1 L2 L3 N PE ; hacheur, onduleur | N | S ([ICAM](https://korokira.github.io/AlexandrIcam/Apprentissage/Deuxieme_Annee/CE/1101-06-Normes-composants-schemas-electriques.pdf) ; PSI) |
| P2 | Sources commandées (losange), Nyquist, Black-Nichols, Fresnel, cycle d'hystérésis | N+G | S (ENS Lyon, PSI) |
| P3 | IGBT, triac, diac, optocoupleur, quartz, antenne, câble blindé, CAN et CNA détaillés, GRAFCET | N | S pour les catégories, I pour la priorité |

### Physique (mécanique, optique, ondes, électromagnétisme, atome, astro)

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Vecteur nommé avec point d'application, composantes, angle, repères cartésien, polaire et de Frenet, ⊙/⊗, axe de rotation, support hachuré | G | S pour le trièdre local et le bilan des forces ([PCSI](https://agreg.phys.ens.fr/documents/Programmes/CPGE1_PCSI_physique.pdf)), I pour le reste |
| P1 | Chronophotographie (M0, M1…), trajectoire ; forces P, R, f, T ; plan incliné, pendule, ressort ; mouvement circulaire ; tir parabolique | G+N | S (programmes 1re et Tle) |
| P1 | Lentilles convergente et divergente, axe, O, F et F′, objet AB et image A′B′, rayons particuliers, miroir plan, dioptre et normale, lunette afocale | N+G | S (programmes 1re, Tle et PCSI) |
| P1 | Fente et diffraction, fentes d'Young (D, i), laser ; sinusoïdes spatiale (λ) et temporelle (T), onde sur une corde, cuve à ondes | G+N | S (Tle, 1re) |
| P1 | Diagramme de niveaux d'énergie, photon ondulé hν, spectres de raies ; noyau ᴬ_Z X, désintégration, diagramme (N,Z), N(t) avec demi-vies | G+N | S ([Programme 1re](https://www.snes.edu/IMG/pdf/physique_spe_annexe_1eg_bo.pdf) ; [Ac. Bordeaux](https://ent2d.ac-bordeaux.fr/disciplines/physique-chimie/wp-content/uploads/sites/82/2026/04/Chapitre-15-cours-La-radioactivite-finale.pdf)) |
| P1 en prépa, P2 au lycée | Lignes de champ (charge, dipôle, condensateur plan), équipotentielles, aimant droit, spire, solénoïde, fil ⊙/⊗, rails de Laplace | G+N | S (1re, PCSI, PSI) |
| P2 | Graphe Ep(x), portrait de phase, Michelson, réseau, polariseur, Doppler, ondes stationnaires, orbites elliptiques (Kepler), piston-cylindre, enceinte calorifugée ; synthèse additive et soustractive des couleurs | G+N | S en partie (Tle, PCSI, PSI), I pour Michelson (programme non lu) |
| P2 | Objets d'accroche : ballon de basket, voiture, fusée, satellite, Terre, Lune, Soleil, guitare, appareil photo, œil, smartphone | Pi | S pour l'exemple du basket ([Labolycée 2024](https://www.labolycee.org/sites/default/files/2024-06/2024-Metro-J2-Exo1-Correction-BasketBall-11pts_0.doc)), I pour le reste |
| P3 | Diagramme HR, corps noir (Wien), télescope, tuyaux sonores, Cx/Cz | G | S pour Cx/Cz (PSI), I pour le reste |

### Chimie

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Verrerie en coupe 2D, avec niveau de liquide et graduations : bécher, erlenmeyer, burette sur potence, pipette jaugée, fiole jaugée, éprouvette, ballon, réfrigérant, chauffe-ballon, agitateur, ampoule à décanter, Büchner, thermomètre, sonde pH | N | S pour la liste ([Fiche ENS Lyon](https://perso.ens-lyon.fr/pascal.wang/Agr%c3%a9gation%20externe/Fiches_chimie/FIche_9_techniques_exp%c3%a9rimentales.pdf)), I pour le dessin |
| P1 | Montages composés avec points d'accroche (col, rodage) : titrage, reflux, distillation fractionnée, CCM (Rf), extraction, filtration, dilution | N+G | S ([BO Tle](https://cache.media.education.gouv.fr/file/SPE8_MENJ_25_7_2019/92/9/spe249_annexe_1158929.pdf)) |
| P1 | Moteur moléculaire : Lewis, semi-développée, topologique, Cram, flèches courbes, mésomérie | G | S (BO Tle, BCPST1) |
| P1 | Axe de prédominance, courbe pH = f(V) avec équivalence, conductimétrie, C = f(t) avec tangente et t½, profil réactionnel ; pile avec pont salin, électrolyseur | G+N | S (BO Tle, BCPST1) |
| P1 | 9 pictogrammes SGH01 à SGH09 ; équipements de protection | N | S ([INRS](https://inrs.fr/dms/inrs/PDF/pictogrammes-CLP/pictogrammes-CLP.pdf) ; [sante.fr](https://www.sante.fr/node/16320051)) ; correspondance code-dessin à revérifier |
| P2 | Newman, chaise du cyclohexane, Fischer, VSEPR, orbitales s et p ; spectres IR et RMN (axes inversés), UV-visible, chromatogramme ; Dean-Stark, évaporateur rotatif, Soxhlet | G+N | S (BCPST1, fiche ENS) |
| P2 | E-pH, courbes i-E, diagramme binaire, diagramme (T,P), Ellingham, distribution | G | S pour (T,P), I pour le reste (niveau non confirmé) |
| P3 | Schémas de procédés ISO 10628 et ISA (réacteurs, colonnes, vannes, bulles d'instruments), orbitales moléculaires, mailles cristallines | N | S pour l'existence de la norme ([ISO 10628-2](https://standards.iteh.ai/catalog/standards/iso/8bc45867-650c-4d1c-b32f-726b336223ba/iso-10628-2-2012) ; [Lucidchart P&ID](https://lucid.co/fr/lucidchart/symboles-et-notation-pid)) |

### Biologie, SVT, médecine, géologie

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Règles du schéma SVT : traits de légende horizontaux à la règle et sans flèche, titre avec grossissement, flèches « a pour conséquence », codes de couleur | G | S ([Méthode schéma](https://lewebpedagogique.com/brefjailuleblogduprofdesvt/files/2016/02/COMMENT-REUSSIR-UN-SCHEMA-.pdf) ; [Schéma fonctionnel](https://lewebpedagogique.com/newsvt/files/2020/03/Methode-schema-fonctionnel.pdf)) |
| P1 | Plante : stomate, poil absorbant, xylème et phloème, chloroplaste ; cellules animale et végétale, organites, membrane bicouche | N | S pour les objets du bac 2025 ([Nomad](https://www.nomadeducation.fr/blog/articles/2025-06-13/bac-2025-sujets-et-corriges-de-spe-svt-nw17a026)), I pour les cellules |
| P1 | Génétique : arbre généalogique (carré, rond, plein, demi-plein, générations en chiffres romains), échiquier de croisement, caryotype, électrophorèse ; chromosomes, mitose et méiose, crossing-over ; ADN, transcription, traduction | N+G | S pour la présence au programme et au bac, I pour les symboles d'arbre (page NSGC non lue) |
| P1 | Réseau trophique, pyramides, cycle du carbone (réservoirs et flux) ; Michaelis-Menten, tangente en t0, ADN en paliers, croissance | G | S ([Programme SVT 1re](https://eduscol.education.gouv.fr/sites/default/files/document/spe648annexe1063542pdf-82878.pdf)) |
| P1 (I) | Neurone, synapse, potentiel d'action, réflexe myotatique ; cœur et double circulation ; boucle de régulation de la glycémie ; anticorps en Y, réponse immunitaire | N+G | I (programme de Tle non lu) |
| P1 | Coupe géologique (figurés lithologiques, failles, plis), structure du globe, limites de plaques | N+G | S pour les notions ([ISTerre](https://www.isterre.fr/IMG/pdf/polybasecarto2012-Xav.pdf)), I pour les figurés |
| P2 | Bactérie, virus, boîte de Pétri, courbe de croissance ; organes et appareils ; Lineweaver-Burk ; δ¹⁸O et diagramme pollinique ; phylogénie, PCR ; seringue, gélule, sang | N+G+Pi | S en partie (bac 2025), I pour le reste |
| P3 | Anatomie PASS, histologie, ECG, pharmacocinétique, dose-effet, Ramachandran | N+G | I (programme PASS non lu) |

### Mathématiques

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Repère, courbe avec asymptote, tangente, extremum, inflexion ; **aire hachurée** sous ou entre des courbes | G | S ([Programme Tle](https://eduscol.education.gouv.fr/sites/default/files/document/spe246annexe1158907pdf-84159.pdf) ; [Bac 2024](https://groupe-reussite.fr/ressources/wp-content/uploads/Annales/bac/maths/corrige-bac-maths-2024-metropole.pdf)) |
| P1 | Tableaux de variations et de signes ; tableau à double entrée avec totaux | G | S (Tle, [Cours 1re](https://paternaultlouis.forge.apps.education.fr/cours-1generale-math-tronccommun/1statsproba/cours.pdf)) |
| P1 | Arbre pondéré (2 à 3 niveaux, chemin surligné), arbre de dénombrement, triangle de Pascal | G | S (Tle, bac 2024) |
| P1 | Solides en perspective cavalière (cube, pavé, tétraèdre) avec arêtes cachées, repère (O ; i, j, k), plans et sections ; vecteurs et Chasles | G | S (Tle) |
| P1 | Codages géométriques (angle droit, segments égaux, arcs d'angle) ; figures planes usuelles | N+G | S ([Maths-et-tiques](https://www.maths-et-tiques.fr/telech/TFigu.pdf)), formes exactes I |
| P1 (I) | Suites en escalier ou en toile d'araignée ; cercle trigonométrique ; graphe orienté et pondéré avec sa matrice | G | S pour graphes et Markov ([xymaths](https://xymaths.fr/Lycee/Terminale-maths-expertes/Cours/Cours-graphes-chaines-de-markov.pdf)), I pour le reste |
| P2 | Statistiques (histogramme, boîte à moustaches, nuage de points et régression), loi binomiale en bâtons, cloche normale avec aire, Venn, plan complexe, courbe de Lorenz | G | S pour Lorenz (Tle), I pour le reste |
| P3 | Instruments animés (règle, compas, rapporteur), patrons, algèbre linéaire illustrée, crible d'Ératosthène | G+N | I |

### Informatique, IA, data

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Organigramme ISO 5807 : terminal, traitement, décision, entrée/sortie, connecteur, sous-programme | N | S ([ISO 5807](https://assets.vde-verlag.de/iec-normen/preview-pdf/info_iso5807%7Bed1.0%7Den.pdf) ; [Wikipedia Flowchart](https://en.wikipedia.org/wiki/Flowchart)) |
| P1 | Code ou pseudo-code avec ligne courante et tableau de trace ; tableau indexé avec pointeurs ; pile, file, liste chaînée, arbre, graphe (BFS, DFS, Dijkstra) ; table relationnelle | G | S pour le programme ([NSI Tle](https://lyc-descartes-montigny.ac-versailles.fr/wp-content/uploads/sites/57/2021/02/NSITerminale.pdf)), I pour les formes |
| P1 | Neurone artificiel (x, w, Σ, activation), réseau dense, propagation avant et arrière ; frontière de décision, courbes d'apprentissage, matrice de confusion, descente de gradient | G | S pour la composition par cellules ([Neural Network Zoo](https://www.asimovinstitute.org/neural-network-zoo/)), I pour le reste |
| P2 | Schéma réseau (PC, serveur, routeur, switch, nuage, pare-feu), couches OSI, von Neumann, table de hachage, UML et Merise, automates, CNN, RNN et LSTM déplié, Transformer et carte d'attention, ROC | N+G | S pour la référence Cisco ([Cisco](https://www.cisco.com/c/en/us/about/brand-center/network-topology-icons.html)), I pour le reste |
| P3 | Symboles ISO 5807 secondaires, UML de séquence, autoencodeur, GAN, embeddings 2D, Alice et Bob avec clés | N+G+B | I |

### Économie, gestion, finance

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Offre et demande : équilibre, projections, **surplus hachurés**, déplacements, taxe et perte sèche ; courbes de coûts (CM en U, Cm) | G | S ([Programme SES 1re](https://www.snes.edu/IMG/pdf/ses_spe_annexe_1eg_bo.pdf)) |
| P1 | Graphiques de données (barres, séries, secteurs, indices base 100) | G | S (SES) |
| P1 | Bilan en grandes masses, FRNG, BFR et trésorerie ; compte en T ; tableau de financement | G | S ([CERPEG](https://cerpeg.ac-versailles.fr/IMG/pdf/analyse_du_bilan.pdf) ; [Vuibert DCG](https://www.dcg.vuibert.fr/system/files/atomix/9782311412307/9782311405828-pdf-dcg06-schema-06.pdf), signes à revérifier) |
| P1 | Matrice BCG (bulles d'aire proportionnelle au CA), SWOT ; échéancier de flux et tableau d'amortissement ; circuit économique | G+Pi | S pour la BCG ([Digischool](https://www.digischool.fr/cours/matrice-bcg-definition-et-ressources)), I pour le reste |
| P2 | IS-LM (et AD-AS, Phillips, frontière des possibilités de production) ; seuil de rentabilité ; 5 forces et chaîne de valeur de Porter ; organigramme d'entreprise ; courbe de taux ; Lorenz et Gini ; pictogrammes d'agents (usine, banque, ménage, État) | G+Pi | S pour IS-LM ([Dagorn](https://etiennedagorn.github.io/edagorn/media/cours/25_26/macro/Macro_Seance4_ED.pdf)), I pour le reste |
| P3 | Ishikawa, Gantt, PERT, PESTEL, Maslow, payoff d'options, frontière efficiente, chandeliers | G | I |

### Histoire et géopolitique

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Frise à registres : axe gradué, barres de période, dates, flèches de règne, rupture, registres superposés | G | S ([Fiche frise](https://lewebpedagogique.com/madameanselme/files/2021/09/FM-LYCEE-FRISECHRONO.pdf)) |
| P1 | Carte historique : figurés de géographie, plus offensives, fronts, zones occupées, alliances | G | S pour le contenu des cartes ([Clionews](https://lewebpedagogique.com/clionews/files/2017/09/Fiche-bac-2-Des-cartes-pour-comprendre-le-monde.pdf)), I pour les figurés de guerre |
| P1 | Boîtes et flèches : organigramme de pouvoir, causes et conséquences, deux blocs face à face | G | I |
| P1 | Personnages par accessoire : roi ou reine, soldat, paysan, ouvrier, bourgeois, moine, chevalier, foule à pancartes, diplomate, révolutionnaire, migrant, électeur, suffragette | B | I |
| P1 | Symboles transverses : traité, poignée de main, épées croisées, colombe, drapeau générique, couronne, urne, chaîne cassée, poing levé, explosion | Pi | I |
| P2 | Objets par période : temple, pyramide, galère, château fort, cathédrale, caravelle, imprimerie, bonnet phrygien, barricade, usine, locomotive, tranchée, barbelés, char, biplan, mur, missile, porte-conteneurs | Pi | I |
| P3 | Empereur, pharaon, philosophe antique ; scènes sensibles (camps, esclavage) traitées avec sobriété | B / L | I |

### Géographie

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Figurés ponctuels (rond de taille variable, carré, triangle, losange, étoile), linéaires (flux d'épaisseur proportionnelle, frontière, axe, front, façade, détroit) et zonaux (aplat chaud ou froid, dégradé, hachures) | N+G | S ([Clio-prépas](https://clio-prepas.clionautes.org/wp-content/uploads/prepa/2022/11/methodologie.pdf) ; [andurand.net](https://andurand.net/eleves/methodologie/CroquisGeo.pdf) ; [Langage cartographique](https://lewebpedagogique.com/mfreyschmidt/files/2017/04/langage-cartographique.pdf)), I pour le détail des formes |
| P1 | Légende auto-générée en 2 ou 3 parties, flèche du nord, échelle, titre, nomenclature typographique | G | S ([SchoolMouv](https://www.schoolmouv.fr/methodes-bac/le-croquis-cartographique/fiche-methode-bac)) |
| P1 | Fonds de carte simplifiés : monde, Europe, France, Méditerranée | G (données) | I ; source libre non identifiée |
| P1 | Schémas types : centre et périphérie, métropolisation, littoralisation, archipel métropolitain, triade | G | I |
| P2 | Chorèmes de Brunet (28 chorèmes, 7 dynamiques, 4 figures de base) ; pictogrammes (derrick, pioche, parasol, épi) | G+Pi | S ([Érudit, 1991](https://assets.erudit.tech/fr/revue/cgq/1991/v35/n96/022213ar.pdf)) |

### Lettres, langues, philosophie

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Schéma actantiel (6 cases, 3 axes), schéma narratif quinaire | G | S pour les actants ([Wikipedia](https://en.wikipedia.org/wiki/Actantial_model)), I pour la disposition |
| P1 | Annotation sur le texte : surlignage par champ lexical, marges fléchées, connecteurs encadrés ; versification (/, //, e muet, AABB, enjambement) | G | I |
| P1 | Frise des mouvements littéraires ; plan dialectique, arbre thèse-arguments, balance pour/contre, couples de notions | G | I |
| P1 | Pictogrammes de notions (justice = balance, liberté = chaîne brisée, inconscient = iceberg, autrui = deux bonshommes…) | Pi+B | I |
| P2 | Micro-schémas des figures de style, schéma de Jakobson, carré logique, allégorie de la caverne, frise des temps verbaux | G+L | I |

### Droit et science politique

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Pyramide de Kelsen (4 ou 5 étages) | G | S ([Les Sherpas](https://sherpas.com/blog/pyramide-kelsen/)) |
| P1 | Institutions de la Ve République (flèches étiquetées par un verbe et typées : élit, nomme, censure, dissout, saisit) ; institutions de l'UE ; deux ordres de juridiction | G | S pour les acteurs et les relations ([vie-publique](https://www.vie-publique.fr/fiches/institutions-de-la-republique)), I pour le détail |
| P1 | Syllogisme juridique, parties au procès, séparation des pouvoirs, hémicycle (demi-camembert) | G | I |
| P1 | Symboles : balance, glaive, code, fronton à colonnes, urne, Marianne générique, cercle de douze étoiles, main levée | Pi | I |
| P2 | Navette parlementaire, boussole politique, schéma d'Easton ; marteau de juge (iconographie anglo-saxonne, à signaler) | G+Pi | I |

### Arts et musique

| Prio | Contenu | Couche | Base |
|---|---|---|---|
| P1 | Frise des styles ; analyse d'œuvre (règle des tiers, lignes de force, point de fuite, plans, cercle chromatique) | G | I (aucune source consultée) |
| P1 (si la musique est retenue) | Portée, clés de sol, de fa et d'ut, figures de notes et silences, altérations, mesures, clavier de piano, via une bibliothèque de notation | G (externe) | I ; licences VexFlow, abcjs et Bravura non vérifiées |
| P2 | Nuances, armure, accords, cercle des quintes ; instruments et plan d'orchestre ; arcs (plein cintre, brisé), ordres de colonnes, arc-boutant, plan basilical | N+Pi | I |

## Feuille de route : du transverse vers les domaines

Le plan actuel range la « bibliothèque de symboles des autres domaines » dans le bloc H (S16–S19). Ce même bloc contient aussi le code en bac à sable, les graphes interactifs, les simulations, les molécules et le code pas à pas. Mais la recette S07 teste dès le départ 16 énoncés de neuf domaines, et beaucoup demandent un tableau, un arbre, une frise ou une carte. La proposition est donc de **sortir les moteurs transverses du bloc H et de les placer avant S07**, puis de garder les bibliothèques de domaine dans le bloc H **[inférence, à arbitrer]**.

| Session | Contenu | Pourquoi à ce moment |
|---|---|---|
| S05b (prévue) | Mécanisme `use` et `lib:`, symboles de génie civil, de mécanique et généraux, **bonhomme paramétrable**, page `/dev/symboles` ; ajouter les champs `source`, `licence`, `alias FR/EN` et `priorité` au format du catalogue | Le format du catalogue doit être fixé avant de le remplir |
| S05c (nouvelle) | Moteurs transverses : tableaux (variations, signes, double entrée, trace), nœud + arête avec disposition automatique (arbre pondéré, graphe, arbre généalogique, réseau de neurones), boîtes + flèches typées étiquetées, frise à registres, conteneurs et bulles, accessoires et expressions du bonhomme, foule et icon array | Couvre maths, info, éco, histoire, droit, lettres et bio d'un coup ; débloque la recette S07 |
| S07 (prévue) | Ajouter au prompt les consignes de dessin libre (gabarit 100×100, 3 à 8 primitives, trait distinctif, étiquette, « jamais d'humain libre ») et l'index des noms `lib:` ; **compter les dessins réellement demandés** par les 16 énoncés pour recaler P1, P2 et P3 | Remplace le jugement d'expert par une mesure |
| H1 | Électricité et automatique : dipôles CEI (variante US en paramètre), placement de circuit sur grille, ALI, schéma-bloc, oscillogramme, Bode ; optique (lentilles, rayons) ; vecteurs et ⊙/⊗ ; lignes de champ ; niveaux d'énergie | Symboles normés à fort risque d'erreur s'ils sont dessinés librement |
| H2 | Chimie de labo (verrerie à points d'accroche, montages, SGH) et SVT (règles de légende, cellule, plante, génétique, cycles, boucle de régulation) ; diagrammes thermodynamiques à cloche | Les énoncés 7, 8 et 16 de la recette |
| H3 | Géographie et histoire : figurés paramétrables, légende auto, **fonds de carte** (source libre à trouver d'abord), carte historique ; pictogrammes de période | Le plus gros manque des moteurs actuels ; l'énoncé 15 de la recette |
| H4 | **Chaîne hors ligne de pictogrammes** : Claude dessine les environ 450 entrées sous gabarit, contrôle par un modèle de vision, relecture humaine, entrée au catalogue ; promotion des symboles de scénario fréquents | Coût payé une fois, style stable ; peut tourner en batch en parallèle des autres sessions |
| H5 et suivantes | P2 et P3 par domaine (électrotechnique, ISO 1219, P&ID, UML, finance, chorèmes) ; notation musicale via une bibliothèque externe, après vérification des licences | Seulement si les mesures d'usage le justifient |

## Points à trancher par Redouane

| Décision | Options | Recommandation des notes |
|---|---|---|
| Personnages historiques réels (Napoléon, de Gaulle…) | caricature reconnaissable / bonhomme générique avec étiquette de nom | Bonhomme générique avec un accessoire d'époque et une étiquette ; pas de visage reconnaissable **[inférence]** |
| Logos officiels (Marianne bloc-marque, logos d'institutions ou d'entreprises) | logos réels / versions génériques dessinées | Versions génériques : le statut d'usage du logo Marianne n'a pas été vérifié |
| Symboles extrémistes (croix gammée, etc.) en histoire | dessinés / étiquette de texte seule / dessin sobre et contextualisé | Étiquette de texte plutôt qu'un symbole dessiné, avec une règle explicite dans le prompt et le validateur **[inférence]** |
| Drapeaux nationaux réels | réels / génériques | Les notes estiment les drapeaux libres de droits, sans l'avoir vérifié ; le risque est surtout éditorial (exactitude, sensibilité). À décider, et à vérifier source par source si réels |
| Style des symboles électriques | CEI seul / CEI par défaut et US en paramètre | **CEI par défaut** (norme française en vigueur, normes US inactivées), **US en variante** pour les portes logiques et pour les cours ou énoncés anglophones ([Wikipedia](https://en.wikipedia.org/wiki/Electronic_symbol)) |
| Scènes sensibles (camps, esclavage, colonisation, guillotine) | dessinées / sobres / texte | Traitement sobre, sans violence graphique **[inférence]** |
| Iconographie anglo-saxonne en droit (marteau de juge) | autorisée / remplacée | La signaler comme telle et préférer la balance et le glaive en droit français |
| OpenMoji (share-alike) | intégré dans un dossier isolé / exclu | Exclu du socle pour garder une bibliothèque propriétaire, sauf avis juridique |
| Périmètre musique | dès le bloc H / plus tard | Plus tard : c'est un vrai sous-système qui dépend de licences non vérifiées |
| Place des moteurs transverses | dans le bloc H / avant S07 (S05c) | Avant S07 |

## Conclusion

Ce travail montre un renversement. On croit d'abord que « savoir tout dessiner » est un problème d'images. Les notes montrent que c'est surtout un problème de **grammaires** : l'arbre pondéré, la légende de croquis, le schéma-bloc, la pyramide de Kelsen et le schéma actantiel sont des structures que le code peut garantir. Les images vraiment indispensables sont en petit nombre et fermées : liaisons, dipôles, verrerie, SGH, figurés. L'illustratif, lui, se ramène à un bonhomme et à ses accessoires.

C'est une bonne nouvelle pour le coût et pour la qualité. Le modèle n'a plus à réussir un dessin difficile à chaque scène. Il choisit et paramètre, et le validateur peut vérifier ce qu'il produit. Le « fait main » de S05b donne ensuite à l'ensemble une même écriture.

Le principal risque est que toutes les priorités de ce rapport restent des estimations. La première action utile n'est donc pas de dessiner davantage. C'est de **mesurer**, en S07, ce que les 16 énoncés et quelques annales demandent réellement, puis de laisser ces mesures réordonner l'inventaire. Les deux vrais manques à combler ensuite sont une **source libre de fonds de carte** et une **chaîne hors ligne de pictogrammes relus**. Aucune des notes ne les fournit tout faits, et ce sont eux qui feront la différence en histoire-géographie et pour « imager les mots ».
