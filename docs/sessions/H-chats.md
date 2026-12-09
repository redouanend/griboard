# Bloc H : prompts des conversations de dessin (une par domaine, en parallèle)

Chaque conversation se lance dans le Projet « GriBoard » avec le **bloc commun** suivi du **bloc du domaine**. Elles dessinent la bibliothèque (`lib:…`) ; le code (moteur de circuits, moteurs de cartes…) reste dans des sessions de code.

## Bloc commun (à coller en tête de chaque prompt)

```
Ce chat n'est PAS le chat principal de Griboard : ne lis pas REPRISE_CHAT.md, ne vérifie ni ne fusionne aucune branche, ne lance aucune session. Ton rôle : dessiner une partie de la bibliothèque de symboles (bloc H), par lots relus par moi.

1. Clone `redouanend/griboard` (gh repo clone) dans ton espace, crée la branche indiquée plus bas depuis main. Lis `docs/SCENARIO.md` (section « Symboles »), `docs/SYMBOLES.md`, `api/app/scenario/symbols/general.json` et `genie-civil.json` (le format exact : items en coordonnées locales, anchors, params, if, repeat, main, alias fr/en, source, licence, priority), et la section de ton domaine dans `docs/recherche/symboles-par-domaine.md` (priorités P1/P2/P3, normes, licences : CC0 / MIT / ISC seulement ; jamais OpenMoji, Noun Project, ARASAAC). Lis les gros fichiers par sections.
2. Écris tes symboles dans **ton propre fichier** `api/app/scenario/symbols/<fichier>.json` (indiqué plus bas). Ne modifie ni `docs/SYMBOLES.md` ni les fichiers des autres domaines (d'autres conversations travaillent en parallèle) : ta liste va dans `docs/symboles/<fichier>.md`. Ne régénère pas `docs/PROMPT_SCENARIO.md` (pas de `cli index --write`), ne touche ni `api/app/scenario/prompt.py` ni `api/app/scenario/library.py` : depuis L1, ton domaine n'est envoyé qu'aux leçons de ta matière (nom du fichier = domaine), et la base du prompt reste fixe. Un nom `lib:` doit être unique dans toute la bibliothèque : `pictos` (fusionné en premier) garde ses noms ; en cas de doublon, renomme le tien avec un suffixe de domaine (`urne_proba`, `prisme_optique`) ou supprime-le si le picto suffit. Budget (09/12) : base + ton fichier < 18 000 jetons, soit ≈ 6 000 pour ton domaine (test `test_each_domain_alone_with_the_base_stays_under_18000_tokens`) ; lignes courtes : 3 alias au plus, `doc` d'une ligne.
3. Par lots de 30 à 50, P1 d'abord. Style : trait de feutre de Griboard (mêmes épaisseurs et couleurs par rôle que les symboles existants), lisible à petite taille, sans texte dans le dessin sauf s'il fait partie de la norme. Points d'accroche nommés là où on branche un fil, une flèche, une étiquette.
4. Vérifie chaque lot : les tests de l'API (`cd api; uv sync; uv run pytest -q -x --tb=short tests/ -k symbol`), puis une **planche d'aperçu** : lance l'API et le site (`docker compose up`, ou `uv run uvicorn app.main:app --port 8000` + `npm run dev` dans web/), ouvre `/dev/symboles` dans Chrome (Playwright, `channel: "chrome"`), fais une capture par lot et **montre-la-moi**. J'annote, tu corriges, puis lot suivant.
5. Un commit par lot validé (message en anglais), pousse ta branche (`git -c push.negotiate=true push -u origin <branche>`), sans PR ni fusion : le chat principal fusionne. CI verte (`gh run list --branch <branche> -L 1`).
6. Aucune dépense : pas d'appel à une API payante. Réponds en français, avec les termes techniques anglais entre parenthèses.
```

## 1. Électricité, électronique, automatique
```
Branche `lib-electricite`, fichier `electricite.json`. Domaine : symboles CEI 60617 (style européen par défaut, variante US en paramètre `style`) : fil, nœud, croisement, borne, masse, terre, rail Vcc, sources de tension et de courant (continue, alternative, commandée), pile, résistance (variable, potentiomètre), condensateur (polarisé), bobine, transformateur, interrupteur, bouton-poussoir, relais, lampe, diode, LED, Zener, photodiode, **transistors bipolaires NPN/PNP et MOSFET canal N/P** (bornes nommées), ALI (ampli-op), ampèremètre, voltmètre, ohmmètre, oscilloscope, moteur, générateur, fusible, portes logiques (ET, OU, NON, NON-ET, NON-OU, OU exclusif), bascule ; flèches de tension et de courant. Automatique : bloc de transfert, sommateur (+/−), point de prélèvement. Chaque composant a ses bornes en points d'accroche (le futur moteur de circuits les reliera).
```

## 2. Mécanique, SI, énergie et thermodynamique
```
Branche `lib-mecanique`, fichier `mecanique-si.json`. Domaine : liaisons normalisées ISO 3952 (pivot, glissière, pivot glissant, rotule, appui plan, linéaire annulaire, linéaire rectiligne, ponctuelle, hélicoïdale, encastrement) en 2D, engrenages, pignon-crémaillère, poulie-courroie, came, vérin, moteur, pendule, palan ; énergie et fluides : pompe, turbine, vanne, conduite, réservoir, échangeur, compresseur, détendeur, piston et cylindre, chaudière ; thermodynamique : gaz en boîte, thermomètre, source chaude et froide. Ne refais pas ce qui existe déjà (`ressort`, `amortisseur`, `masse`, `poulie`, `plan_incline`, `roue`, `levier` dans general.json).
```

## 3. Physique, chimie, SVT
```
Branche `lib-sciences`, fichier `sciences.json` (**depuis L2 : coupé en `physique.json`, `chimie.json` et `svt.json`**, pour tenir sous 18 000 jetons ; un nouveau lot va dans le fichier de sa matière). Domaine : optique (lentille convergente et divergente, miroir plan et sphérique, prisme, rayon, source, écran, œil, fibre), ondes (diapason, haut-parleur, micro), électromagnétisme (aimant, ⊙ et ⊗, bobine de champ), atome et noyau, niveaux d'énergie ; chimie de labo (bécher, erlenmeyer, fiole jaugée, éprouvette graduée, burette, pipette, ballon, tube à essai, réfrigérant, ampoule à décanter, bec Bunsen, agitateur magnétique, pH-mètre, balance) avec points d'accroche pour les montages, pictogrammes SGH (dessinés, licence libre) ; SVT (cellule animale et végétale, noyau, mitochondrie, ADN, chromosome, neurone, globule rouge, cœur, poumons, plante, feuille, racine, bactérie, virus, couches géologiques, volcan).
```

## 4. Mathématiques, informatique, économie
```
Branche `lib-maths-info-eco`, fichier `maths-info-eco.json`. Domaine : maths (compas, rapporteur, équerre, angle droit, codage de longueurs égales, arc d'angle, solides : cube, pavé, cylindre, cône, sphère, pyramide, prisme ; dé, pièce, urne, cartes à jouer, arbre de probabilités en éléments) ; informatique et IA (ordinateur, serveur, base de données, nuage, routeur, neurone artificiel, couche, tableau de pixels, filtre, fichier, dossier, cadenas, clé, robot, puce) ; économie et gestion (pièce, billet, banque, usine, magasin, entreprise, ménage, État, marché, caddie, graphique en hausse et en baisse, balance commerciale, contrat).
```

## 5. Histoire, géographie, société, lettres, arts
```
Branche `lib-humanites`, fichier `humanites.json`. Domaine : histoire (château, temple, église, mosquée, pyramide, navire à voile, caravelle, canon, épée, bouclier, couronne, parchemin, traité, urne de vote, usine du XIXe, train à vapeur, avion ancien, char) ; géographie (figurés de croquis : ville par taille, port, aéroport, frontière, flux, axe, zone, montagne, fleuve, forêt, désert, rose des vents, échelle) ; droit et politique (balance et glaive, hémicycle, tribunal, loi, drapeau générique) ; lettres et philo (livre, plume, masque de théâtre, bulle de dialogue) ; arts et musique (palette, chevalet, portée, clé de sol et de fa, ronde, blanche, noire, croche, double croche, silences, dièse, bémol). Règles : symboles extrémistes jamais dessinés (étiquette texte) ; personnages réels = bonhomme + accessoire, jamais de visage ; drapeaux nationaux seulement s'ils sont exacts.
```

## 6. Pictogrammes du quotidien et bonhomme
```
Branche `lib-pictos`, fichier `pictos.json`. Domaine : le lot « imager les mots » (≈ 450 pictogrammes au total, faire les plus fréquents d'abord) : maison, école, hôpital, magasin, voiture, vélo, bus, train, avion, bateau, arbre, fleur, montagne, mer, soleil, lune, pluie, neige, eau, feu, nourriture courante, animaux courants (chien, chat, oiseau, poisson, vache, cheval, abeille), objets du quotidien (téléphone, ordinateur, livre, horloge, sac, clé, lampe, lit, table, chaise), argent, travail, sport, famille, santé (sans symbole médical réservé), émotions en pictogrammes ; plus les accessoires du bonhomme encore à faire (stéthoscope, mallette, drapeau, micro, cartable) dans `general.json` **seulement pour ces accessoires** (préviens-moi avant). Le bonhomme lui-même existe déjà (`personnage`).
```

## 7. Écoles de commerce (gestion, marketing, finance)
```
Branche `lib-commerce`, fichier `commerce.json`. Domaine : les schémas des cours d'école de commerce et de BTS / BUT GEA-TC, en éléments à assembler (cases, flèches, axes à points d'accroche) : SWOT (4 cases), matrice BCG (étoile, vache à lait, dilemme, poids mort), 5 forces de Porter, chaîne de valeur, PESTEL, 4P / 7P, entonnoir de conversion (funnel), cycle de vie du produit, persona, parcours client ; finance et comptabilité : bilan (actif / passif), compte de résultat, flux de trésorerie, seuil de rentabilité, courbe d'offre et de demande, intérêts composés ; organisation : organigramme (boîtes et liens), chaîne logistique (fournisseur, entrepôt, camion, client), usine, bureau, réunion, poignée de main, contrat, facture, caisse enregistreuse, carte bancaire (générique, sans marque), graphiques en barres et en secteurs (pictogrammes, pas les moteurs de données). Pas de logos ni de marques réelles. Ne refais pas ce que fait la conversation « Maths, informatique, économie » (pièce, billet, banque, usine, marché) : demande-moi si un doublon apparaît.
```

## 8. Médecine et santé (PASS, LAS, études de santé)
```
Branche `lib-medecine`, fichier `medecine.json`. Domaine : schémas de cours, **jamais réalistes ni sanglants** (trait de feutre, style manuel scolaire) : anatomie (squelette entier et os principaux, crâne, colonne et vertèbre, articulation, muscle et fibre, cœur en coupe avec ses 4 cavités et valves, circulation, poumons et alvéole, rein et néphron, foie, estomac et tube digestif, cerveau en coupe et lobes, œil et oreille en coupe, peau en coupe, dent), histologie et cellules (globules rouges et blancs, plaquette, neurone et synapse, cellule épithéliale, cellule musculaire), physiologie (trace d'ECG, potentiel d'action, courbe de glycémie, boucle de régulation), biochimie (enzyme et substrat, récepteur et ligand, membrane et canal ionique), pharmacologie (gélule, comprimé, seringue, perfusion, courbe de concentration), instruments (stéthoscope, tensiomètre, thermomètre, microscope). Règles : pas de croix rouge ni d'autre emblème protégé ; pas de nudité (silhouettes schématiques) ; pas de scène de blessure. Ne refais pas ce que fait la conversation « Physique, chimie, SVT » (cellule, ADN, organes simples du collège-lycée) : ici, le niveau supérieur et la précision anatomique ; signale les doublons.
```

## 9. Informatique avancée : réseaux, systèmes, cloud, structures de données
```
Branche `lib-informatique`, fichier `informatique.json`. Domaine (niveau BTS, BUT, licence, école d'ingénieur) : réseaux (switch, routeur, pare-feu, modem, point d'accès Wi-Fi, poste client, câble, antenne, topologies étoile / bus / anneau / maillée en éléments, paquet, trame, couches OSI et TCP/IP en pile de boîtes, DNS, client-serveur, adresse IP en étiquette) ; systèmes et cloud (processus, thread, mémoire RAM en cases, disque, CPU et cœurs, conteneur, machine virtuelle, cluster, répartiteur de charge, file de messages, API, microservice, pipeline CI/CD, dépôt Git avec branches et commits) ; structures de données (tableau en mémoire, liste chaînée, pile, file, arbre binaire, tas, graphe, table de hachage, pointeur) ; UML et modélisation (classe, acteur, cas d'utilisation, état, transition, entité-association) ; sécurité (clé publique et privée, certificat, attaque, hameçon). La conversation « Maths, informatique, économie » fait déjà ordinateur, serveur, base de données, nuage, routeur, neurone artificiel, fichier, dossier, cadenas : réutilise-les ou demande-moi en cas de doublon ; les portes logiques sont dans « Électricité ».
```
