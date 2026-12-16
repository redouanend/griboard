# P2 — Page Offres en colonnes, compteur de minutes cliquable, logo propre, pas de défilement inutile

Branche `s-p2-offres`. Lis `docs/ETAT.md` (en-tête), puis regarde la maquette validée par Redouane (15/12, 22 h 30) : `docs/design/offres-maquette.png` (capture) et `docs/design/offres-maquette.html` (code). Cherche ensuite avec grep : `web/src/app/offres/`, `components/offers/` (`TimePill.tsx`), la grille des prix (`GRILLE`, API), `home.css`.

## 1. Page Offres (« horrible, refais en colonnes, plus agréable »)
- Suis la maquette :
  - titre « Choisis ton rythme » en Caveat ;
  - un sélecteur Mensuel / Trimestriel / Annuel, **Annuel sélectionné par défaut**, avec son badge de remise calculé à partir de la vraie grille, jamais écrit en dur ;
  - **3 colonnes**, une par offre : nom en Caveat, à qui elle s'adresse, prix par mois en grand, montant facturé en dessous, encadré « N min par mois · environ X leçons » (X calculé avec `MINUTES_PAR_LECON`), avantages, bouton « Choisir <offre> » ;
  - l'offre du milieu mise en avant avec le badge « **Conseillé** ». Ne jamais écrire « le plus choisi » : on n'a pas de chiffres pour le dire ;
  - le **Pass révision** dans un bandeau vert tableau ;
  - en bas, la règle gratuite : « 30 minutes offertes à l'inscription, puis 10 minutes chaque semaine (non cumulables) » (vérifie la règle exacte dans le code), la mention de TVA et le lien vers les CGV.
- Les prix, les minutes et les noms viennent de la grille actuelle (API). Le paiement ne change pas : Checkout Stripe, mêmes `lookup_key`.
- Mobile : une colonne, l'offre conseillée en premier, et le sélecteur reste visible.
- Les textes « Passer à Major » du site ne correspondent à aucune offre de la page. Vérifie avec grep d'où vient « Major », puis harmonise le bouton : « Voir les offres » ou le nom de l'offre conseillée. Note ton choix dans le résumé.

## 2. Compteur de minutes cliquable (en haut à droite)
Aujourd'hui, cliquer dessus ne fait rien. Au clic (et au clavier, Entrée ou Espace), une **petite fenêtre** ancrée au compteur s'ouvre. Elle montre :
- le solde restant, avec le nombre approximatif de leçons ;
- la règle : 10 min par semaine, non cumulables, et le jour où elles reviennent (calculé à partir du code) ; pour un abonné, les minutes de son offre et la date de renouvellement ; pour un administrateur, « ∞ admin » ;
- les boutons « Avoir plus de minutes » (vers `/offres`) et « Mon compte ».

La fenêtre se ferme par Échap, par un clic ailleurs ou à la navigation. Elle est accessible : `aria-expanded`, focus piégé léger, rôle `dialog` ou `menu` selon ce qui convient. La session A1 (« ∞ admin ») touche aussi `TimePill.tsx` : avant de pousser, fusionne `origin/main` et garde les deux.

## 3. Logo propre partout
- Sur `/offres`, le logo « Griboard » s'affiche en **bleu ou violet de lien** (`rgb(0,0,238)`, ou violet si le lien a déjà été visité), parce que le style du logo n'est pas chargé. Un seul composant `Logo` (texte Caveat et trait turquoise), utilisé sur toutes les pages, avec la même taille et la même couleur partout, et sans soulignement de lien.
- Vérifie aussi le favicon, `icon.svg`, `apple-icon.png`, les icônes du manifeste et l'image Open Graph : nettes, bien centrées, sans bord blanc.

## 4. Pas de défilement inutile
Écris un e2e `p2-defilement` qui ouvre chaque page publique et connectée en 1440×900, 768×1024 et 390×844, et échoue si :
- la page défile horizontalement ;
- un élément a une barre de défilement alors que son contenu tient (`overflow: scroll` forcé, ou `auto` avec un écart de 2 px au plus) ;
- la page défile verticalement alors que tout pourrait tenir à l'écran à cause d'une hauteur fixe ou d'une marge.

Pages à tester : `/`, `/offres`, `/compte`, `/tableaux`, `/connexion`, les textes légaux, `/examen`, l'écran de leçon avec le faux serveur. Corrige ce qu'il trouve.

## Tests
- Vitest sur la fenêtre du compteur et sur les prix calculés.
- e2e `p2-defilement`, `b0c-stripe` et `s14-accueil`, un fichier à la fois.
- Captures (ordinateur et mobile) de `/offres` et de la fenêtre du compteur dans `docs/recette/p2/` (non commitées). Donne le chemin dans ton résumé.
- tsc, build. CI verte. Fin de session selon CLAUDE.md.
