# Bibliothèque « informatique » (bloc H, branche `lib-informatique`)

Fichier : `api/app/scenario/symbols/informatique.json` · aperçu : `/dev/symboles` (domaine « informatique »). Dessins originaux Griboard. Format : `docs/SCENARIO.md`, « Symboles ».

Réutilisés d'autres conversations (pas redessinés ici) : ordinateur, serveur, base de données, nuage (`lib:nuage`, général), routeur, fichier, dossier, cadenas (« Maths, informatique, économie ») ; portes logiques (« Électricité »).

## Lot 1 (P1)

### Réseaux

- `switch_reseau` : Commutateur (switch) réseau, vue schéma : boîtier plat, flèches d'échange ; ports en bas (p1 à p4).
- `pare_feu` : Pare-feu (firewall) : mur de briques ; origine = centre.
- `modem` : Modem (box) : boîtier gris, voyants verts, prise de ligne à droite.
- `point_acces_wifi` : Point d'accès Wi-Fi (access point) : boîtier plat et trois ondes au-dessus ; origine = dessous du boîtier.
- `antenne` : Antenne émettrice : mât sur trépied et ondes de part et d'autre du sommet ; origine = pied.
- `cable_reseau` — L (160) : Câble réseau de longueur L avec une fiche à chaque bout ; origine = bout gauche.
- `paquet` : Paquet réseau : en-tête (bleu) à gauche, données (jaune) à droite ; origine = centre.
- `trame` : Trame (frame) : en-tête (bleu), données (jaune), contrôle d'erreur FCS (vert) ; origine = centre.
- `pile_osi` : Modèle OSI : 7 couches empilées, de 1 (physique, en bas) à 7 (application) ; r1..r7 au bord droit de chaque couche (étiquettes, flèches ; flip pour les avoir à gauche) ; origine = bas.
- `pile_tcpip` : Modèle TCP/IP : 4 couches (1 accès réseau, 2 internet, 3 transport, 4 application), mêmes hauteurs que pile_osi pour les comparer côte à côte ; r1..r4 et l1..l4 aux bords droit et gauche de chaque couche ; origine = bas.
- `etiquette_ip` — w (110) : Étiquette (adresse IP, MAC, nom) : languette pointue à gauche et œillet ; le texte se place au point « text » ; origine = pointe.
- `topologie_etoile` : Topologie en étoile : un commutateur au centre relié à 6 postes (n1 en haut, sens horaire).
- `topologie_bus` : Topologie en bus : un câble commun (bouchons aux bouts) et 5 postes ; origine = milieu du bus.
- `topologie_anneau` : Topologie en anneau : 6 postes sur une boucle (n1 en haut, sens horaire).
- `topologie_maillee` : Topologie maillée complète : 5 postes tous reliés entre eux (n1 en haut, sens horaire).

### Structures de données

- `cases_memoire` — n (6), w (36) : Tableau en mémoire : n cases (au plus 8) de largeur w (indices 0 à n-1) ; t0..t5 au milieu du bord haut (flèche d'un pointeur, valeur au-dessus), b0..b5 au milieu du bord bas (indice en dessous) ; au-delà de n, les points restent sur la dernière case. Origine = bord gauche, milieu.
- `pointeur` — L (60) : Pointeur : point plein (l'adresse stockée) et flèche de longueur L vers la droite (tourner avec rotate) ; origine = le point.
- `noeud_liste` — suivant (pointeur) : Maillon de liste chaînée : case valeur et case « suivant » (point d'où part le pointeur, ou barre si suivant = nul) ; origine = bord gauche, milieu.
- `pile_donnees` — n (4) : Pile (stack, LIFO) : n éléments empilés dans un bac ouvert en haut ; e0 (fond) .. e7 au centre des éléments, « sommet » au-dessus du dernier ; origine = bas, milieu.
- `file_donnees` — n (4) : File (queue, FIFO) : n éléments dans un tube ouvert aux deux bouts ; on défile à gauche (« tete »), on enfile à droite (« queue ») ; e0 (tête) .. e7 ; origine = bord gauche du premier élément.
- `noeud_arbre` : Nœud d'arbre ou de graphe (cercle) ; « left_child » et « right_child » en bas à gauche et à droite pour les arêtes vers les fils ; origine = centre.
- `table_hachage` — n (5) : Table de hachage : n alvéoles, au plus 6 (index gris à gauche, case à droite) ; i0..i5 à gauche de l'index (flèche de la fonction de hachage), b0..b5 au bord droit (chaînage) ; origine = coin haut gauche.

### Systèmes et cloud

- `processus` : Processus (programme en cours d'exécution) : boîte arrondie avec un engrenage ; origine = centre.
- `thread` — L (110) : Fil d'exécution (thread) : trait ondulé vertical de longueur L terminé par une flèche ; origine = début (en haut).
- `cpu` — coeurs (4) : Processeur (CPU) : puce sombre à broches, avec 1, 2 ou 4 cœurs (paramètre coeurs) ; origine = centre.
- `disque` : Disque dur (stockage) : boîtier, plateau et bras de lecture ; origine = centre.
- `conteneur` : Conteneur logiciel (Docker…) : conteneur maritime à nervures ; origine = centre.
- `machine_virtuelle` : Machine virtuelle : une fenêtre d'ordinateur dans une machine hôte (cadre pointillé) ; origine = centre.
- `repartiteur_charge` : Répartiteur de charge (load balancer) : une entrée à gauche répartie vers trois sorties à droite (out1 en haut) ; origine = centre.
- `file_messages` : File de messages (broker) : tube contenant des enveloppes qui avancent vers la droite ; origine = centre.
- `interface_api` : API (interface) : notation « sucette » d'UML, un trait et un rond ; origine = bout du trait (côté fournisseur), rond à droite.
- `microservice` : Microservice : hexagone ; origine = centre.
- `pipeline_cicd` — n (4) : Pipeline CI/CD : n étapes en chevrons de gauche à droite (build, test, déploiement…) ; s0..s5 au centre des étapes, b0..b5 en dessous (étiquettes) ; origine = bord gauche, milieu.
- `depot_git` : Dépôt Git : branche principale (bleue, commits m1 à m4) et une branche (rose, b1, b2) partie de m2 et fusionnée en m4 ; origine = premier commit.
- `commit_git` : Commit Git : rond sur une branche ; origine = centre (relier par des lignes).
- `cluster` : Cluster (grappe) : trois nœuds de calcul dans un cadre pointillé ; origine = centre.

## Lot 2

### UML et modélisation

- `classe_uml` (P1) — w (200), na (2), nm (2) : Classe UML : nom, attributs (na lignes), méthodes (nm lignes), largeur w ; origine = coin haut gauche. Texte : `near` « nom », « attributs » ou « methodes », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `acteur_uml` (P1) : Acteur UML (bonhomme en bâtons) ; origine = pieds (nom en dessous).
- `cas_utilisation` (P1) — w (180) : Cas d'utilisation (ellipse de largeur w) ; origine = centre. Texte : `near` « label », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `systeme_uml` (P1) — w (260), h (320) : Cadre du système (diagramme de cas d'utilisation), w × h ; origine = coin haut gauche ; titre sous « titre ».
- `etat_uml` (P1) — w (150) : État (diagramme d'états) : rectangle arrondi de largeur w ; origine = centre. Texte : `near` « label », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `etat_initial` (P1) : État initial (disque plein) ; origine = centre.
- `etat_final` (P1) : État final (cible) ; origine = centre.
- `decision_uml` (P1) : Nœud de décision ou de fusion (petit losange) ; origine = centre.
- `barre_synchro` (P1) — L (100) : Barre de synchronisation (fourche ou jointure, diagramme d'activité), longueur L ; origine = milieu.
- `lien_uml` (P1) — L (140), type (heritage) : Relation UML de longueur L vers la droite (tourner avec rotate), extrémité à droite (« end ») : héritage et réalisation (triangle vide, vers le parent), composition (losange plein) et agrégation (losange vide) côté du tout, dépendance (pointillé, flèche ouverte), association (trait simple) ; origine = début.
- `ligne_de_vie` (P1) — w (120), L (240) : Ligne de vie (diagramme de séquence) : boîte de l'objet (largeur w) et trait pointillé de longueur L ; « a1 » .. « a4 » le long de la ligne (messages) ; origine = haut, milieu. Texte : `near` « nom », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `note_uml` (P1) — w (170), h (70) : Note (commentaire UML) : feuille au coin plié, w × h ; origine = coin haut gauche. Texte : `near` « texte », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `paquetage_uml` (P1) — w (180), h (100) : Paquetage UML (dossier à onglet), w × h ; origine = coin haut gauche du corps ; nom sous « nom ».
- `entite_er` (P1) — w (180), n (3) : Entité (modèle entité-association, MCD) : en-tête (nom) et n lignes d'attributs, largeur w ; origine = coin haut gauche. Texte : `near` « nom » ou « attributs », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `association_er` (P1) — w (150) : Association (losange du modèle entité-association, largeur w) ; origine = centre ; cardinalités près de « card_left » et « card_right ». Texte : `near` « label », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `attribut_er` (P1) — w (120) : Attribut (notation de Chen : ellipse de largeur w) ; origine = centre. Texte : `near` « label », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `sous_programme` (P1) — w (170) : Organigramme ISO 5807 : sous-programme (rectangle à doubles bords), w × 50 ; origine = centre. Les autres formes (traitement, décision, entrée/sortie, début/fin) : moteur `flow`. Texte : `near` « label », `side: below`, `gap: 0`, taille s, chevauchement déclaré.
- `connecteur_iso` (P1) : Organigramme ISO 5807 : connecteur (petit cercle, renvoi vers une autre partie) ; origine = centre.

### Sécurité

- `cle_chiffrement` (P1) — type (publique) : Clé de chiffrement : verte (publique) ou rouge (privée) ; origine = centre de l'anneau, panneton à droite.
- `certificat` (P1) : Certificat (numérique, X.509) : feuille avec lignes et sceau à rubans ; origine = centre.
- `attaque` (P1) : Attaque (éclair rouge) ; origine = centre, pointe en bas (« tip »).
- `hamecon` (P1) : Hameçon (hameçonnage, phishing) : hampe, œillet et pointe ; origine = œillet (en haut), à relier par une ligne.
- `bouclier` (P2) : Bouclier (protection, sécurité) avec une coche ; origine = centre.
- `bogue` (P2) : Bogue (bug, logiciel malveillant) : insecte ; origine = centre.
- `mot_de_passe` (P2) : Champ de mot de passe masqué (points) ; origine = centre.

### Compléments (P2)

- `barrette_ram` (P2) : Barrette de mémoire vive (RAM) : carte verte, puces noires, contacts dorés ; origine = centre.
- `ecran_terminal` (P2) : Terminal (console, invite de commande) : écran sombre avec chevron et curseur ; origine = centre.
- `liaison_sans_fil` (P2) — L (140) : Liaison sans fil (éclair en zigzag) de longueur L ; origine = bout gauche.
- `echange_requete` (P2) — L (200) : Échange client-serveur : requête (flèche du haut, vers la droite) et réponse (flèche du bas, vers la gauche), longueur L ; origine = bout gauche, entre les flèches ; étiquettes au-dessus de « req » et sous « rep ».
- `signal_numerique` (P2) : Signal numérique (créneaux 0 1 1 0 1 0 0 1) ; origine = début, niveau bas.

## Doublons laissés aux autres conversations

Routeur, poste client (= `ordinateur`), DNS (= serveur + étiquette « DNS ») : non dessinés ici. Clé générique et cadenas : « Maths, informatique, économie » ; ici seulement `cle_chiffrement` (publique verte, privée rouge).
