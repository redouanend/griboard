# MOB1 — Audit du site sur téléphone (16/12/2026)

Méthode : captures Playwright (`web/e2e/mob1-mobile.spec.ts`, `MOB1_SHOTS=avant`), faux serveur (leçon « réservoir » simulée, Google, Stripe et e-mails simulés : aucun appel payant), écran tactile émulé (`isMobile`, `hasTouch`), sur 3 téléphones en portrait (iPhone SE 375×667, iPhone 14 390×844, Android 360×800) et un en paysage (844×390). Chaque capture a sa mesure automatique (même fichier `.json`) : défilement de côté, cibles tactiles sous 44 px (boutons, liens hors phrase, champs, cases), textes sous 14 px, éléments coupés par le bord de l'écran. Captures « avant » : `docs/recette/mob1/avant/` (non commitées) ; comparaison : `docs/recette/mob1/index.html`.

## Défauts trouvés, par gravité

| # | Page / moment | Téléphones | Défaut | Gravité | Corrigé |
|---|---|---|---|---|---|
| 1 | Leçon, tous les moments | 3 portraits | « Tourne ton téléphone » couvre tout et met la leçon en pause ; l'écran d'attente (« J'écris le plan… ») et « Remarque » se chevauchent par-dessus | **bloquant** | oui : agencement portrait dédié |
| 2 | Leçon, barre du haut | 3 portraits | 4 boutons hors de l'écran à droite (Focus, Terminer, plein écran, ⋯ : x 333 → 559 sur 390 px) | **bloquant** | oui (2 rangées, Focus / vitesse / plein écran dans « ⋯ » et les réglages) |
| 3 | `/replay/<jeton>` | 3 portraits | carte de départ sans style (feuille `export.css` non chargée) : « Regarder le replay » de 22 px de haut ; la barre du haut chevauche le titre | **grave** | oui |
| 4 | `/examen` vide | tous | « Retour à l'accueil » invisible (texte turquoise sur fond turquoise) | **grave** | oui |
| 5 | `/admin` | tous | la carte fait 990 px de large : titres et tableaux coupés à droite | grave (admin seulement) | oui (tableaux qui défilent dans la carte) |
| 6 | Leçon, paysage, micro | paysage | l'infobulle « Tu peux me couper… » devient une colonne d'un mot de large sur le tableau | grave | oui |
| 7 | Leçon, paysage, menu « ⋯ » | paysage | le menu dépasse le bas de l'écran (« Visite guidée », « Voir les offres » inaccessibles) ; « Remarque » par-dessus | grave | oui (menu qui défile dans l'écran) |
| 8 | Leçon, paysage, réponse | paysage | le zoom « − + Vue d'ensemble » passe sous la barre de réponse | moyen | oui (caché tant que la barre est ouverte) |
| 9 | Leçon, clavier ouvert | tous | rien ne suit le clavier (`visualViewport` non écouté) : sur iOS la barre fixée en bas passe sous le clavier | grave | oui (`--kb`, `keyboard.ts`) |
| 10 | Toutes les pages | tous | cibles sous 44 px : pastille du temps (21 px de haut), liens du pied de page (16 px), « Retour » (40 px), bulles de mode (37 px), boutons de compte (40 px), « Je participe / J'écoute » (32 px), « Partager le replay » (28 px), périodes des offres (34 px) | moyen | oui (`mobile.css`, écrans tactiles) |
| 11 | Toutes les pages | tous | textes sous 14 px : pied de page, titres de rubriques du compte, notes grises (`cp-muted`), « facturés une fois par an » (12,5 px), remises « −14 % » (11 px), `/admin` (13 px), « Remarque » (12,5 px) | moyen | oui |
| 12 | Champs de saisie | iPhone | champs à 14-15 px : iOS zoome la page au toucher | moyen | oui (16 px sur écran tactile) |
| 13 | Encoche et barre d'accueil | iPhone | `viewport-fit=cover` absent : `env(safe-area-inset-*)` valait 0 partout | moyen | oui |
| 14 | Leçon portrait, réponse | portrait (après la 1re correction) | Gribou en visite et « Remarque » passaient au-dessus de la barre de réponse et prenaient le toucher de « Voir la solution » | grave | oui (trouvé par l'e2e) |

Pas de défilement de côté sur les pages publiques ni connectées (déjà corrigé par P2), sauf `/admin` (carte trop large, n° 5).

## Bilan des mesures

Sur toutes les captures : **cibles sous 44 px : 1 307 avant (104 captures) → 289 après (128 captures, la leçon en portrait en plus)** ; **textes sous 14 px : 1 389 → 389**. Ce qui reste : liens dans une phrase, « Je participe / J'écoute » de « Mon compte », tri de `/admin`, quelques libellés de la leçon en paysage (voir « Reste de MOB1 » dans `docs/ETAT.md`).

## Mesure automatique, avant (page × téléphone)

| Page | iPhone SE 375×667 | iPhone 14 390×844 | Android 360×800 | Paysage 844×390 |
|---|---|---|---|---|
| `accueil` | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `accueil-exam` | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `accueil-exercise` | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `accueil-notion` | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `admin` | 21 coupé(s) ; 14 cible(s) < 44 px ; 79 texte(s) < 14 px | 21 coupé(s) ; 14 cible(s) < 44 px ; 82 texte(s) < 14 px | 21 coupé(s) ; 14 cible(s) < 44 px ; 85 texte(s) < 14 px | 15 coupé(s) ; 13 cible(s) < 44 px ; 87 texte(s) < 14 px |
| `cgu` | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 6 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `cgv` | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 6 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `compte-abonne` | 19 cible(s) < 44 px ; 25 texte(s) < 14 px | 19 cible(s) < 44 px ; 25 texte(s) < 14 px | 19 cible(s) < 44 px ; 25 texte(s) < 14 px | 18 cible(s) < 44 px ; 24 texte(s) < 14 px |
| `compte-admin` | 17 cible(s) < 44 px ; 25 texte(s) < 14 px | 17 cible(s) < 44 px ; 25 texte(s) < 14 px | 17 cible(s) < 44 px ; 25 texte(s) < 14 px | 16 cible(s) < 44 px ; 24 texte(s) < 14 px |
| `compte-gratuit` | 20 cible(s) < 44 px ; 25 texte(s) < 14 px | 20 cible(s) < 44 px ; 25 texte(s) < 14 px | 20 cible(s) < 44 px ; 25 texte(s) < 14 px | 19 cible(s) < 44 px ; 24 texte(s) < 14 px |
| `confidentialite` | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 6 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `connexion` | 3 cible(s) < 44 px ; 1 texte(s) < 14 px | 3 cible(s) < 44 px ; 1 texte(s) < 14 px | 3 cible(s) < 44 px ; 1 texte(s) < 14 px | 3 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `examen-gratuit` | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 8 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `fenetre-cgu` | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px | 12 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `fenetre-compteur` | 15 cible(s) < 44 px ; 17 texte(s) < 14 px | 15 cible(s) < 44 px ; 17 texte(s) < 14 px | 12 cible(s) < 44 px ; 17 texte(s) < 14 px | 14 cible(s) < 44 px ; 16 texte(s) < 14 px |
| `fenetre-major` | 15 cible(s) < 44 px ; 19 texte(s) < 14 px | 15 cible(s) < 44 px ; 19 texte(s) < 14 px | 15 cible(s) < 44 px ; 19 texte(s) < 14 px | 16 cible(s) < 44 px ; 19 texte(s) < 14 px |
| `fenetre-replay` | 13 cible(s) < 44 px ; 8 texte(s) < 14 px | 13 cible(s) < 44 px ; 8 texte(s) < 14 px | 11 cible(s) < 44 px ; 8 texte(s) < 14 px | 12 cible(s) < 44 px ; 7 texte(s) < 14 px |
| `fenetre-signalement` | — | — | — | 32 cible(s) < 44 px ; 17 texte(s) < 14 px |
| `lecon-clavier` | — | — | — | 26 cible(s) < 44 px ; 7 texte(s) < 14 px |
| `lecon-depart` | **Tourne ton téléphone** ; 4 coupé(s) ; 23 cible(s) < 44 px ; 6 texte(s) < 14 px | **Tourne ton téléphone** ; 4 coupé(s) ; 23 cible(s) < 44 px ; 6 texte(s) < 14 px | **Tourne ton téléphone** ; 4 coupé(s) ; 23 cible(s) < 44 px ; 6 texte(s) < 14 px | 18 cible(s) < 44 px ; 28 texte(s) < 14 px |
| `lecon-figure` | — | — | — | 18 cible(s) < 44 px ; 25 texte(s) < 14 px |
| `lecon-indice` | — | — | — | 26 cible(s) < 44 px ; 7 texte(s) < 14 px |
| `lecon-menu` | — | — | — | 35 cible(s) < 44 px ; 20 texte(s) < 14 px |
| `lecon-programme` | — | — | — | 26 cible(s) < 44 px ; 24 texte(s) < 14 px |
| `lecon-question` | — | — | — | 26 cible(s) < 44 px ; 17 texte(s) < 14 px |
| `lecon-remarque` | — | — | — | 26 cible(s) < 44 px ; 17 texte(s) < 14 px |
| `mentions-legales` | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 7 cible(s) < 44 px ; 7 texte(s) < 14 px | 6 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `offres` | 13 cible(s) < 44 px ; 15 texte(s) < 14 px | 13 cible(s) < 44 px ; 15 texte(s) < 14 px | 10 cible(s) < 44 px ; 15 texte(s) < 14 px | 12 cible(s) < 44 px ; 14 texte(s) < 14 px |
| `rappels` | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 8 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `replay` | 3 cible(s) < 44 px ; 2 texte(s) < 14 px | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 3 cible(s) < 44 px ; 2 texte(s) < 14 px | 3 cible(s) < 44 px ; 1 texte(s) < 14 px |
| `tableaux-avec` | 10 cible(s) < 44 px ; 7 texte(s) < 14 px | 10 cible(s) < 44 px ; 7 texte(s) < 14 px | 10 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `tableaux-gratuit` | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 9 cible(s) < 44 px ; 7 texte(s) < 14 px | 8 cible(s) < 44 px ; 6 texte(s) < 14 px |

## Mesure automatique, après

| Page | iPhone SE 375×667 | iPhone 14 390×844 | Android 360×800 | Paysage 844×390 |
|---|---|---|---|---|
| `accueil` | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `accueil-exam` | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `accueil-exercise` | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `accueil-notion` | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `admin` | 8 coupé(s) ; 5 cible(s) < 44 px ; 24 texte(s) < 14 px | 8 coupé(s) ; 4 cible(s) < 44 px ; 24 texte(s) < 14 px | 8 coupé(s) ; 5 cible(s) < 44 px ; 24 texte(s) < 14 px | 3 coupé(s) ; 4 cible(s) < 44 px ; 24 texte(s) < 14 px |
| `cgu` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `cgv` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `compte-abonne` | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px |
| `compte-admin` | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px |
| `compte-gratuit` | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px | 2 cible(s) < 44 px ; 2 texte(s) < 14 px | 1 cible(s) < 44 px ; 2 texte(s) < 14 px |
| `confidentialite` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `connexion` | 2 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 2 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `examen-gratuit` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `fenetre-cgu` | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `fenetre-compteur` | 1 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 1 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px |
| `fenetre-major` | 3 cible(s) < 44 px ; 10 texte(s) < 14 px | 3 cible(s) < 44 px ; 10 texte(s) < 14 px | 3 cible(s) < 44 px ; 10 texte(s) < 14 px | 3 cible(s) < 44 px ; 10 texte(s) < 14 px |
| `fenetre-replay` | 1 cible(s) < 44 px ; 1 texte(s) < 14 px | 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 1 cible(s) < 44 px ; 1 texte(s) < 14 px | 0 cible(s) < 44 px ; 1 texte(s) < 14 px |
| `fenetre-signalement` | 2 cible(s) < 44 px ; 1 texte(s) < 14 px | 2 cible(s) < 44 px ; 1 texte(s) < 14 px | 6 coupé(s) ; 2 cible(s) < 44 px ; 1 texte(s) < 14 px | 24 cible(s) < 44 px ; 16 texte(s) < 14 px |
| `lecon-clavier` | 1 coupé(s) ; 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 22 cible(s) < 44 px ; 16 texte(s) < 14 px |
| `lecon-depart` | 1 coupé(s) ; 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 17 cible(s) < 44 px ; 21 texte(s) < 14 px |
| `lecon-figure` | 1 coupé(s) ; 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 17 cible(s) < 44 px ; 30 texte(s) < 14 px |
| `lecon-indice` | 1 coupé(s) ; 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 22 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `lecon-menu` | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 6 coupé(s) ; 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 30 cible(s) < 44 px ; 18 texte(s) < 14 px |
| `lecon-programme` | 1 coupé(s) ; 0 cible(s) < 44 px ; 8 texte(s) < 14 px | 0 cible(s) < 44 px ; 8 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 8 texte(s) < 14 px | 22 cible(s) < 44 px ; 13 texte(s) < 14 px |
| `lecon-question` | 1 coupé(s) ; 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 1 coupé(s) ; 0 cible(s) < 44 px ; 1 texte(s) < 14 px | 22 cible(s) < 44 px ; 16 texte(s) < 14 px |
| `lecon-remarque` | — | — | — | 22 cible(s) < 44 px ; 6 texte(s) < 14 px |
| `lecon-verdict` | 2 cible(s) < 44 px ; 0 texte(s) < 14 px | 2 cible(s) < 44 px ; 0 texte(s) < 14 px | 2 coupé(s) ; 2 cible(s) < 44 px ; 0 texte(s) < 14 px | — |
| `mentions-legales` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `offres` | 1 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px | 1 cible(s) < 44 px ; 3 texte(s) < 14 px | 0 cible(s) < 44 px ; 3 texte(s) < 14 px |
| `rappels` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `replay` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `tableaux-avec` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
| `tableaux-gratuit` | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px | 1 cible(s) < 44 px ; 0 texte(s) < 14 px | 0 cible(s) < 44 px ; 0 texte(s) < 14 px |
