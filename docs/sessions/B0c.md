# B0c — Paiement Stripe (mode test)

Branche `b0c-stripe`. Lire d'abord `docs/ETAT.md` (par lignes), dans `docs/ACTIONS_REDOUANE.md` la ligne **Stripe** (produits test, clés de recherche `griboard_<plan>`, métadonnées `minutes`), dans `docs/DECISIONS.md` « Grille de la bêta, en minutes » et « Affichage de l'offre Étudiant ». Ne pas grossir : 4 points. Revue de code approfondie de tout B0 par Fable à la fin.

1. **Adaptateur unique** `app/providers/payments.py` (SDK Stripe, `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`), prix trouvés par **clé de recherche** (`griboard_mensuel`, `griboard_trimestriel`, `griboard_annuel`, `griboard_etudiant`, `griboard_pass_revision`), jamais par un id en dur ; minutes lues dans les métadonnées du produit.
2. **Achat et gestion.** Stripe Checkout (abonnement ou paiement unique pour le Pass), client Stripe rattaché au compte, retour sur le site ; **portail client** Stripe (résilier, changer de carte, factures) depuis les réglages ; Étudiant : case « Je certifie être étudiant » enregistrée avec la date ; mention « TVA non applicable, art. 293 B du CGI » sur la page des offres.
3. **Webhook signé** (`/stripe/webhook`, signature vérifiée, événements idempotents gardés en base) : paiement réussi → minutes du mois créditées (420 / 240), Pass → 360 min valables 7 jours ; renouvellement → nouveau mois ; échec de paiement ou résiliation → retour au gratuit à la fin de la période payée ; remboursement → minutes retirées au prorata.
4. **Tests.** Tout simulé (aucun appel réel à Stripe) : signature valide / invalide, événement rejoué, chaque plan, renouvellement, résiliation ; e2e `e2e/b0c-stripe.spec.ts` (« Passer à Major » → Checkout simulé → retour → minutes visibles). Noter dans ACTIONS la commande `stripe listen --forward-to localhost:8000/stripe/webhook` pour l'essai manuel en mode test.

Hors périmètre : passage en mode réel (le jour J), mise en ligne.
