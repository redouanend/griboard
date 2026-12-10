# Session B0h — Page /admin complète, portail simulé, grille au même endroit

Branche `b0h-admin`. Lire `docs/ETAT.md` (par lignes), la fin de `docs/DECISIONS.md` (10/12 : « page /admin complète », « Grille de la bêta, révisée ») et les points 26-27 de `docs/retours/essai-1012/RETOURS.md`. Ne pas grossir : 4 points. Aucun appel réel à une API payante.

1. **`/admin` complète** (lecture seule, `ADMIN_EMAILS`) : liste des utilisateurs (e-mail, prénom, inscription, dernière visite, offre et fin de période, résiliation prévue), minutes utilisées et restantes, coût par élève (jour, mois, total) et marge par élève ; chiffre d'affaires (jour, mois, total, par offre, remboursements) ; abonnés actifs ; coût total et **coût par minute décomptée** ; signalements. Tri et recherche simples ; aucune donnée d'un élève hors de cette page.
2. **Portail simulé** (27) : avec `STRIPE_PROVIDER=fake`, « Gérer mon abonnement » ouvre une page de portail simulée (résilier à la fin de la période, réactiver, factures simulées) qui passe par les mêmes événements que le vrai webhook ; jamais en production (B0f).
3. **Grille en un seul endroit** : prix et minutes de chaque offre lus depuis une seule source (config côté API, servie au site) pour la fenêtre « Passer à Major », les pages légales et « il te reste environ N leçons » ; valeurs par défaut = **grille révisée du 10/12** (Mensuel 12,99 € 300 min, Trimestriel 11,99 €/mois 300, Annuel 9,99 €/mois 300, Étudiant 6,99 € 150, Pass 9,99 € 7 jours 250) ; les minutes créditées restent celles des métadonnées Stripe.
4. **Tests** : pytest (admin réservé, chiffres justes sur des données simulées), vitest, e2e `b0h-admin.spec.ts` ; ETAT, JOURNAL, ACTIONS.

La refonte visuelle de `/compte` (26) attend une maquette validée par Redouane : ne pas la faire ici.
