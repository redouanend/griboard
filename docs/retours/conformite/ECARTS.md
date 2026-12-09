# Conformité aux maquettes — audit (phase 1, aucune correction)

Maquettes : canevas « Griboard — maquettes S14 » (6 planches 1280 × 800). Site : `main` c8a3713, API simulée, faux fil (`fakeFil`, exemple `reservoir`), Chrome, 1280 × 800. Dans chaque image : **maquette à gauche, site à droite**.

| Écran | Image |
|---|---|
| Écran de leçon (début, pilules, barre d'actions d'un bloc) | `lecon.png` |
| Écran de leçon (épingle « mot nouveau », question de Gribou) | `lecon-epingle.png` |
| Accueil avec étagère | `accueil.png` |
| Accueil sans étagère | `accueil-vide.png` |
| Carte du tuteur (1re leçon) | `tuteur.png` |
| Fenêtre « Passer à Major » | `major.png` |
| Mes tableaux (5 cahiers) | `tableaux.png` |
| Carte de fin | `fin.png` |

Estimation : **facile** (CSS ou libellé, moins d'une heure), **moyen** (structure d'un composant), **lourd** (comportement ou plusieurs composants).
« (voulu : …) » = écart qui vient d'une décision de `docs/DECISIONS.md` ou d'une fusion récente.

## Limites du rendu (à ne pas compter comme écarts)
- Les polices Google des maquettes n'ont pas chargé (pas de réseau vers fonts.googleapis.com). **Caveat** a été branchée depuis `web/public/fonts/Caveat-Variable.ttf` (même police), **Inter** vient de la police installée sur la machine : le rendu des maquettes est donc fidèle.
- Les images des maquettes (Gribou, portraits des tuteurs) sont absentes de la copie du canevas : icône d'image cassée à leur place. Taille et dessin de Gribou et des portraits **non comparables**.
- Le contenu diffère (maquette : « Saut à ski » ; site : exemple « Réservoir conique ») : seuls les éléments d'interface sont comparés.
- Côté site, la police d'interface de la leçon est `system-ui` (`lecon.css:23`) : ici elle ressemble à Inter, sur Windows ce sera Segoe UI.

## 1. Écran de leçon (`lecon.png`, `lecon-epingle.png`)
**C2 : pas fait** — « Au programme » passe encore sous la pilule du haut à droite quand la caméra monte à l'étape 1 (il reste une bande jaune sous la pilule) : le post-it est dans la marge du cahier et défile avec lui ; le corriger demande de toucher à la caméra (`web/src/lib/board/camera.ts`) ou d'épingler le post-it, hors du budget de C2. À reprendre.

**C1 (09/12, branche `c1-lecon`) : fait** — points 1 à 9 (pilules : contenu de la maquette, le reste dans le menu « ⋯ », portrait du tuteur, Focus avec libellé, pastille bleu-vert, « 1× » sans liste, Terminer en texte, plus d'emoji dans les pilules ni dans le champ, estompage ramené à 90 %), 10 (marge haute = hauteur réelle des pilules + 16 px, le papier s'efface sous elles), 12 (pastilles foncées, 13 px), 17 (bandeau foncé, texte blanc ≈ 16 px), 18 à 20 (champ « Pose une question… ou parle », micro, main levée ; « Explique-moi autrement » et « Passer » dans le menu « ⋯ » ; phrase d'aide en info-bulle au-dessus du micro), 22 (« Passer à Major » dans le menu « ⋯ ») ; carte de fin (section 6) : points 1 à 4, le lien « Mes tableaux » reste, discret, en bas de la carte. `lecon.png` et `fin.png` refaites. **Reste** — 11 (marge gauche du texte 36 px, non touchée : elle vient de la mise en page du cahier), 13 (cadre du bloc), 14 et 16 (à vérifier sur une vraie leçon), 17 en partie (pas de mots clés en gras : le scénario ne les marque pas pour la voix ; les mots déjà dits sont blancs, les suivants un peu plus clairs), 21 (Gribou dans son disque), section 6 point 3 en partie (durée réelle « N min » seulement à partir d'1 min, pas de score), `lecon-epingle.png` non refaite ; le haut du « Au programme » peut dépasser sous la pilule de droite au début (bande jaune).

Autour du tableau, en haut :
1. **Pilule haut-gauche, contenu** — maquette : « ← Saut à ski · Étape 2 sur 4 », rien d'autre (≈ 220 × 36 px). Site : flèche, titre, étape, **plus « ☰ Plan 2/7 » et « ✓ titre de l'étape » en vert** (≈ 490 × 44 px) ; titre et étape coupés (« Réservoir coniqu… », « Étape 3 sur 7… »). Deux éléments en trop, pilule 2 fois plus large. *moyen*
2. **Pilule haut-droite, contenu** — maquette : 6 éléments (Je participe, J'écoute, 1×, portrait du tuteur, bouton « ⛶ Focus » avec son libellé, Terminer), ≈ 435 px. Site : **12 éléments**, ≈ 745 px : « Passer à Major », Je participe, J'écoute, vitesse, 🔊, CC, 🕘, ⚑, ⛶, ⚙, ◎, Terminer. Six en trop (Passer à Major, son, sous-titres, horloge, drapeau, réglages, cible) ; les deux pilules se touchent presque et occupent toute la largeur. *lourd* (décider où vont les réglages)
3. **Portrait du tuteur dans la pilule** — maquette : pastille ronde du tuteur (Samuel) entre « 1× » et « Focus ». Site : absent. *moyen*
4. **Bouton Focus** — maquette : bouton bordé blanc avec icône et libellé « Focus ». Site : icône seule, gris très pâle, sans libellé (presque invisible). (voulu : le mode focus lui-même, « Autres écrans, décisions pour S14 » ; son aspect, non.) *facile*
5. **Je participe / J'écoute** — maquette : deux libellés, l'actif dans une pastille arrondie **bleu-vert clair** (#DDF0F1, texte foncé gras). Site : bloc à deux cases **grises** à coins peu arrondis, bordé. (voulu : les libellés, « Risque juridique face à ahaboard ».) *facile*
6. **Vitesse** — maquette : texte simple « 1× ». Site : liste déroulante du navigateur, bordée, avec flèche. *facile*
7. **Terminer** — maquette : texte simple dans la pilule. Site : pastille bordée à part. *facile*
8. **Icônes** — maquette : aucune icône emoji. Site : emojis de styles mélangés (🔊 🕘 ⚑ ⚙ ◎ ✋ 🎙), tailles inégales (« CC » plus gros que le reste). *moyen*
9. **Pilules estompées** — maquette : pilules pleines. Site : après quelques secondes sans souris, toutes les pilules passent à ≈ 50 % d'opacité (`lecon-epingle.png` n'en montre pas ; visible au début de la leçon). Aucune décision trouvée. *facile*

Le tableau et ses marges :
10. **Marge haute** — maquette : le texte commence à 80 px du haut, sous les pilules. Site : **le tableau passe sous les pilules** (le titre « 1. Le problème » est caché par la pilule haut-gauche ; une ligne est coupée en haut). *moyen*
11. **Marge gauche du texte** — maquette : 60 px. Site : ≈ 36 px. *facile*
12. **Barre d'actions d'un bloc** — maquette : 3 pastilles **foncées** (#1f2a2a, texte blanc, Inter 13 px, 30 px de haut). Site : 3 pastilles **blanches à bord bleu-vert**, texte ≈ 10 px, 24 px de haut, la première pleine au survol. (voulu : les libellés, « Risque juridique… ».) *facile*
13. **Cadre du bloc** — maquette : pointillé bleu-vert 2 px, serré autour d'une ligne. Site : pointillé plus fin et plus pâle, autour du bloc entier (ici la figure, presque toute la largeur). *facile* pour le trait
14. **« Au programme » en marge droite** — maquette : liste des 4 étapes, étape faite cochée, étape en cours **surlignée en jaune**. Site : **non vu** dans ces captures (l'exemple `reservoir` n'en contient pas) ; le plan n'apparaît que par « ☰ Plan 2/7 » dans la pilule. (voulu : marge de droite inchangée, « Marges de la leçon ».) À vérifier sur une vraie leçon.
15. **Épingle « mot nouveau »** — maquette : carte blanche penchée, punaise violette, sous « Au programme ». Site : même carte, même punaise, même largeur (≈ 240 px), en haut de la marge. **Conforme.** (voulu : seulement là où la marge est libre, « Marges de la leçon ».)
16. **Épingles « Ton énoncé » et post-it « Ta question »** — présentes dans la maquette ; **non capturées** côté site (il faut un document et une interruption).

En bas :
17. **Sous-titre** — maquette : bandeau **foncé** (#1f2a2a ≈ 85 %), texte **blanc** Inter 16 px, mots clés en gras. Site : bandeau **blanc**, texte foncé ≈ 20 px (Lexend), mots à venir en gris ; préfixe « Gribou » en bleu-vert quand il pose une question. Couleurs inversées, texte plus gros, bandeau jusqu'à 950 px de large. *facile* (couleurs) à *moyen* (gras des mots clés)
18. **Barre du bas** — maquette : **un champ de saisie** « Pose une question… ou parle » (545 × 52 px) avec deux boutons ronds à droite (micro bleu-vert clair, main levée beige). Site : **pas de champ visible** ; une pilule de boutons texte « ↺ Explique-moi autrement », micro barré, « ✋ J'ai une question » (≈ 410 px), et au début de la leçon une phrase d'aide dedans (« Tu peux me couper en parlant à tout moment… », pilule ≈ 770 px). *lourd*
19. **« Explique-moi autrement »** — absent de la maquette, présent sur le site. *facile* à retirer, à décider
20. **Transport bas-droite** — maquette : ⏮ ❚❚ ⏭ (≈ 130 × 50 px). Site : les mêmes **plus « ↷ Passer »** (≈ 210 px). *facile*
21. **Gribou bas-gauche** — maquette : Gribou posé directement sur le papier. Site : Gribou dans un **disque blanc ombré** (≈ 62 px), bulle « ? » quand il pose une question. (voulu à venir : « Gribou caché, qui jette un coup d'œil », pas encore fait : il est toujours là en permanence.) *facile*
22. **« Passer à Major » dans la leçon** — absent de la maquette de leçon. Site : bouton plein bleu-vert, l'élément le plus voyant de la barre du haut. Aucune des décisions citées ne le demande ici. *facile*

## 2. Accueil (`accueil.png`, `accueil-vide.png`)
**C2 (09/12, branche `c2-reste`) : fait** — points 1 (trait sous les lettres ; sa place en largeur était déjà celle de la maquette : centré, 56 % du titre), 2 (filigrane en haut au centre seulement, plus sous le logo, ni derrière l'étagère, ni sous la pilule des minutes ; exemple du cône affiché **en mètres**, « 2 m³/min ») et 3 (champ en Inter 16 px). **Reste** : 4 (voulu), 5 (étagère : 5 cahiers, titres sur 2 lignes), 6 (avatar, bloc B0). Le mode deviné reconnaît les verbes d'exercice et une expression littérale (« Isole x dans 4x+3 » → « Un exercice »). Captures refaites.
1. **Soulignement du titre** — maquette : trait sous « que tu veux apprendre », sous les lettres. Site : trait **décalé vers la gauche** (de « ce » à « appren ») et **qui traverse le bas des lettres**. *facile*
2. **Filigrane** — maquette : parabole et formules très pâles, en haut au centre, sans rien toucher. Site : croquis pâle (« Réservoir conique », robinet, cône) en haut à gauche, **sous le logo et derrière l'étagère**, coupé. *moyen*
3. **Champ de saisie, police** — maquette : Inter 16 px. Site : texte d'exemple en petite police **à chasse fixe**. Cause probable : `font: 16px/1.45 inherit` (`home.css:175`) n'est pas une déclaration valide. *facile*
4. **Taille du centre** — maquette : titre ≈ 56 px, pastilles 38 px de haut, carte 640 px de large à 500 px du haut, aide 13 px. Site : titre ≈ 64 px, pastilles 44 px, carte 700 px à 460 px du haut, aide 15 px. (voulu : fusion `home-zoom` du 09/12, « home centre bigger ».)
5. **Étagère, cahiers** — maquette : 3 cahiers d'une ligne (52 px), puis « Tout voir » ; étagère à 160 px du haut. Site : **5 cahiers**, titres sur **2 lignes** (« La montée du nazisme », « Théorème de Pythagore »), étagère à 178 px, deux fois plus haute. *facile*
6. **Avatar** — maquette : pastille avec l'initiale « R ». Site : icône de personne (pas de compte avant le bloc B0). *facile* plus tard
7. **Bouton « Allons au tableau »** — pâle sur le site : seulement parce que le champ est vide (état différent, pas un écart).
8. Sans étagère (`accueil-vide.png`) : mêmes écarts 1 à 4 ; le centre est bien centré.

## 3. Carte du tuteur (`tuteur.png`)
**C2 : fait** — point 1 (« Griboard Caveat »). Point 4 : **plus de bouton « Écouter »** (décision du 09/12) : un clic sur un tuteur le choisit et joue sa voix, un clic sur un autre coupe la première. Point 2 : **écart voulu** (décision du 09/12, 16 h 23) : derrière la carte, seulement le papier (ni titre, ni pilule, ni Gribou, ni barre du bas) ; plus d'écran « Le tuteur prépare ta leçon… » (la phrase s'écrit au feutre sur le papier quand il n'y a pas de carte). Point 3 inchangé (voulu). Capture refaite.
1. **Titre et prénoms** — maquette : Caveat (manuscrite). Site : **police à empattements grasse** : `font-family: Caveat, cursive` (`lecon.css:1777` et `1823`) alors que la police du site s'appelle « Griboard Caveat » ; sur Windows ce sera la police `cursive` du système. *facile*
2. **Derrière la carte** — maquette : le tableau en train de s'écrire (titre souligné), pilule « ← Leçon » en haut à gauche, Gribou en bas à gauche. Site : fond vide avec « Le tuteur prépare ta leçon… » centré en haut ; ni pilule ni Gribou. *moyen*
3. **Note du bas** — maquette : « Les fois suivantes : ton tuteur est préchoisi, la carte reste 3 s avec « Changer ». » Site : « Les fois suivantes, ton tuteur est déjà choisi : tu gardes 5 s pour en changer. » (voulu : 5 s, « Bouton Lancer la leçon retiré ».)
4. **Cartes des tuteurs** — maquette : « ▶ Écouter » suit le texte (hauteurs variables). Site : « ▶ Écouter » aligné en bas, portraits ronds de 74 px (maquette : emplacement carré de 84 px, image absente). Mineur. *facile*

## 4. Fenêtre « Passer à Major » (`major.png`)
**C2 : fait** — points 1 (« Griboard Caveat ») et 2 (plus de vide sous « Je suis étudiant » : la ligne de note ne prend de place que remplie). **Carte Étudiant** : au clic sur « Je suis étudiant », 5e carte « Étudiant » (9,99 €/mois · 240 min), case « Je certifie être étudiant », « Choisir » actif seulement case cochée, « Le paiement arrive bientôt » (aucun paiement). Capture refaite (état avant le clic, comme la maquette).
1. **Titre « Griboard Major »** — maquette : Caveat 44 px. Site : **police à empattements grasse** (même cause : `offers.css:98`, `font-family: Caveat, cursive`). *facile*
2. **Hauteur de la fenêtre** — maquette : 458 px. Site : 504 px, avec ≈ 45 px vides sous « Je suis étudiant ». *facile*
3. Les 4 cartes, « Le plus choisi » sur le Mensuel, la ligne de comparaison, « Je suis étudiant », « Envoyer à mes parents » : **conformes**. (voulu : Mensuel mis en avant, prix par mois, lien étudiant discret, « Autres écrans, décisions pour S14 » ; « Envoyer à mes parents », « Risque juridique… ».)
4. « (au clic : 9,99 €/mois · 240 min) » est une note de la maquette, pas un élément : le site l'affiche après le clic.

## 5. Mes tableaux (`tableaux.png`)
**C2 : fait** — points 1 (une pastille « Tous les modes » au bout de la rangée des matières ; ses 4 choix s'ouvrent dessous), 2 (« Histoire »), 3 (plus de ligne « En cours / Terminée » ; « Cette leçon n'est plus disponible » reste dite), 4 (« Les plus récents d'abord »). **Reste** : 5 (position, cartes un peu moins hautes que la maquette), 6 (trait sous le logo, à trancher). Capture refaite.
1. **Filtre par mode** — maquette : une seule pastille « Tous les modes » au bout de la rangée des matières. Site : **une deuxième rangée** de 4 pastilles (Tous les modes, Une notion, Un exercice, Un examen), et le trait de séparation reste seul en fin de première rangée. (voulu : filtre par matière et par mode, « Autres écrans, décisions pour S14 » ; la forme, non.) *facile*
2. **Libellé de matière** — maquette : « Histoire ». Site : « Histoire-géo » (pastille et carte). *facile*
3. **Ligne d'état** — maquette : rien. Site : « En cours » / « Terminée » sous chaque carte. En trop. *facile*
4. **Sous-titre** — maquette : « Les plus récents d'abord ». Site : « Les plus récents d'abord · gardés dans ce navigateur ». *facile*
5. **Position** — maquette : titre à 185 px du haut, contenu de 80 à 1200 px. Site : titre à 165 px, contenu de 98 à 1182 px, cartes 12 px plus étroites. Mineur. *facile*
6. **Logo** — maquette de cette page : sans trait dessous. Site : avec le trait bleu-vert (comme la maquette d'accueil). Incohérence entre maquettes, à trancher.

## 6. Carte de fin (`fin.png`)
**C2 (ajout du 09/12, 17 h 04) : la carte se ferme** par une croix « × » en haut à droite ou par Échap ; le tableau final reste visible, comme « Revoir le tableau ». `fin.png` non refaite.
1. **Place et taille** — maquette : grande carte **au centre** (560 × 400 px), tableau **voilé** derrière. Site : petite carte (≈ 415 × 180 px) **en bas au centre**, sans voile, posée sur le sous-titre et la barre du bas ; pilules de la leçon toujours actives. *moyen*
2. **Titre** — maquette : « Bravo, c'est fini ! » en Caveat ≈ 40 px, à gauche, **Gribou à côté**. Site : gras d'interface ≈ 18 px, centré, **sans Gribou**. *facile*
3. **Ligne de résumé** — maquette : « Saut à ski · 12 min · 3 questions sur 3 ». Site : le titre entier de la leçon seulement (ni durée ni score). *moyen*
4. **Choix** — maquette : **blocs pleine largeur empilés** (≈ 500 × 52 px, blancs bordés, texte gras à gauche), le premier plein bleu-vert. Site : deux **liens texte côte à côte**, sans fond ni bord. *facile*
5. **« On passe à l'exercice 2 »** — absent sur le site : la leçon de test n'a qu'un exercice. (voulu : la carte n'affiche que ce qui existe, « Autres écrans, décisions pour S14 ».) Non capturé avec un document à plusieurs exercices.
6. **Lien « Mes tableaux »** — absent de la maquette, présent sur le site. *facile*
7. « Plus tard (bloc K) : quiz et fiche… » est une note de la maquette. (voulu : quiz et fiche pas encore faits.)

## Non capturé
- « Au programme » en marge droite, épingle « Ton énoncé », post-it « Ta question ».
- Carte de fin avec « exercice suivant ».
- Carte du tuteur avec le tableau qui s'écrit derrière (avec le faux fil, le fond reste vide).
- Images des maquettes (Gribou, portraits) : absentes de la copie du canevas.
