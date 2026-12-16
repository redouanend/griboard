# P1 — Une vraie page « Mon compte », et une flèche de retour sur toutes les pages

Branche `s-p1-compte`. Lis `docs/ETAT.md` (en-tête). La maquette validée par Redouane (15/12, 22 h 20) est dans `docs/design/compte-maquette.png` (capture) et `docs/design/compte-maquette.html` (code de la maquette, polices et images remplacées par des chemins). Cherche ensuite avec grep : `web/src/app/compte/page.tsx`, `components/compte/AccountSection.tsx`, `components/temps/` (solde, `TimePill`), `components/offers/`, `components/tableaux/`, les réglages de la leçon (tuteur, mode, écriture).

## Constat
« Horrible, et il manque la flèche de retour » : la page ne montre que l'e-mail et 3 boutons, au centre d'une page vide.

## À faire, en suivant la maquette
1. **En-tête** : un bouton « ← Retour », puis le logo. Le retour mène à la page précédente du site. Si on arrive directement sur la page, il mène à l'accueil. Le libellé dit où il mène quand c'est connu : « Retour au tableau », sinon « Retour ».
2. **Haut de page** : un avatar (photo Google si on l'a, sinon l'initiale), « Salut <prénom> ! » en Caveat, l'e-mail et le moyen de connexion.
3. **Cartes** sur une grille de 2 colonnes sur ordinateur, 1 colonne sur mobile :
   - **Mes minutes** : le solde avec une barre, la règle de recharge, la date de la prochaine recharge, et un bouton « Avoir plus de minutes ». Pour un administrateur : « ∞ admin », sans barre ni bouton. Ne pas casser la session A1, qui touche `TimePill` : reste compatible.
   - **Mon offre** : un badge avec l'offre en cours. Pour un compte gratuit, les boutons « Passer à Major » et « Voir les offres ». Pour un abonné, « Gérer mon abonnement » (portail Stripe déjà existant) et la date de renouvellement ou de fin.
   - **Mon tuteur préféré** : son avatar, son nom, sa phrase de description (`tuteurs.toml`), et un bouton « Changer de tuteur » qui réutilise le choix existant.
   - **Ma façon d'apprendre** : le choix « Je participe » ou « J'écoute », l'écriture du tableau, le niveau s'il est connu, et un bouton « Modifier ». Ces réglages sont enregistrés comme dans les réglages de la leçon. Pas de nouveau stockage s'il en existe déjà un.
   - **Mes tableaux** : les 3 derniers en vignettes, des cartes vert tableau avec le titre en Caveat, et un lien « Tout voir → » vers `/tableaux`.
   - **Mes données** : « Exporter mes données » et « Effacer mon compte », avec la confirmation qui existe déjà.
   - En bas : « Se déconnecter » et l'adresse de contact.
4. **Flèche de retour partout** : un seul composant `BackLink`, réutilisé sur `/offres`, `/tableaux`, `/compte`, `/connexion`, `/mentions-legales`, `/cgu`, `/cgv`, `/confidentialite`, `/examen`, `/replay`, ainsi que sur chaque autre page sans moyen de revenir. La leçon et l'accueil n'en ont pas besoin.
5. Accessibilité : contraste suffisant, focus visible, `aria-label` sur le bouton de retour, et la page reste lisible à 360 px de large.

## Tests
- Vitest sur `BackLink` : cible précédente ou accueil.
- e2e `b0a-comptes`, `b0e-legal` et `s14d`, un fichier à la fois, plus un nouvel e2e `p1-compte` : les cartes visibles, le retour, la vue mobile, et la carte admin.
- Captures de la page sur ordinateur et sur mobile dans `docs/recette/p1/` (non commitées), en donnant le chemin dans le résumé.
- tsc et build. CI verte. Fin de session selon CLAUDE.md.
