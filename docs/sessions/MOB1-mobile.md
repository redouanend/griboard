# MOB1 — Toutes les pages sur téléphone, et la leçon jouable en portrait

Branche `s-mob1-mobile`. Lis `docs/ETAT.md` (en-tête, entrées P1 et P2), `docs/recette/TESTS.md` (quel e2e pour quelle page) et l'e2e `p2-defilement` (défilement inutile, 3 tailles).

## Demande de Redouane (16/12, 21 h 05)
« Travaille sur la version mobile de toutes les pages. » Décisions :
- **La leçon doit se jouer en portrait.** Aujourd'hui, un téléphone tenu droit affiche « Tourne ton téléphone ». Il faut :
  - le tableau en haut, sur toute la largeur ;
  - les sous-titres juste en dessous ;
  - la barre de réponse, le micro, le bouton Remarque et les commandes en bas, à portée de pouce.

  Le mode paysage reste possible et soigné. L'écran « Tourne ton téléphone » disparaît, ou devient seulement une suggestion discrète si le tableau est vraiment trop petit.
- **Méthode : audit, puis corrections, puis avant/après.**

## 1. Audit (avant toute correction)
Captures Playwright de **toutes** les pages, sur 3 téléphones en portrait (iPhone SE 375×667, iPhone 14 390×844, Android 360×800) et sur un en paysage (844×390), avec le faux serveur :
- `/` (accueil et ses 3 modes) ;
- `/connexion` ;
- `/compte` (compte gratuit, abonné, admin) ;
- `/offres` et la fenêtre du compteur ;
- `/tableaux` ;
- `/examen` (Un cours) ;
- `/replay` ;
- `/rappels` ;
- les 4 pages légales ;
- `/admin` ;
- la **leçon**, à ces moments : départ, temps avec figure et formules, question à choix, réponse tapée avec le clavier ouvert, indice, « Explique-moi », bulle Remarque, fin de leçon et exercice en plus, programme, réglages et menu « ⋯ », choix du tuteur ;
- les fenêtres : Major et offres, CGU à accepter, signalement.

Écris `docs/revue/MOB1-audit.md` : un tableau page × téléphone avec chaque défaut (texte coupé, débordement, bouton trop petit sous 44 px, chevauchement, clavier qui cache le champ, police trop petite sous 14 px, zone tactile trop proche) et sa gravité. Garde les captures « avant » dans `docs/recette/mob1/avant/` (non commitées).

## 2. Corrections
- Corrige tout ce que l'audit trouve, en restant dans le style du site, sans le redessiner :
  - unités `dvh` et zones sûres (`env(safe-area-inset-*)`) pour l'encoche et la barre du navigateur ;
  - champ de saisie visible au-dessus du clavier (`visualViewport`) ;
  - cibles tactiles de 44 px au moins ;
  - texte de 14 px au moins ;
  - pas de survol nécessaire pour accéder à une fonction.
- **La leçon en portrait** :
  - un agencement dédié ;
  - la caméra et le cadrage tiennent compte d'un tableau étroit (les figures restent lisibles, le zoom suit) ;
  - les sous-titres font 2 lignes au plus ;
  - le pincement pour zoomer fonctionne si c'est simple.
  - Vérifie que les e2e de la leçon passent toujours en ordinateur.
- Ne touche pas à la logique des leçons ni à l'API, sauf si un défaut mobile l'exige.

## 3. Avant/après
- Captures « après » dans `docs/recette/mob1/apres/` (non commitées).
- Une page `docs/recette/mob1/index.html` qui montre l'avant et l'après côte à côte, page par page, pour que je la montre à Redouane. Donne son chemin dans le résumé.

## Tests
- Un e2e `mob1-mobile` (un seul fichier) : la leçon jouée en portrait de bout en bout, sans « Tourne ton téléphone », avec une réponse tapée et le clavier simulé. `p2-defilement` doit rester vert.
- Vitest, tsc, build.
- Les e2e touchés, un fichier à la fois.
- CI verte. Fin de session selon CLAUDE.md.
