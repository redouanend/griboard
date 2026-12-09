# B0e — Pages légales, signalement, confidentialité

Branche `b0e-legal`. Lire d'abord `docs/ETAT.md` (par lignes), dans `docs/DECISIONS.md` « Juridique, vérifié le 09/12 », « Packs et avenant n°1 » (mots à éviter), « Contenus interdits » et « 15 ans et plus », et dans ACTIONS « Juridique avant d'encaisser ». Textes **en français, clairs, à faire relire** : en tête de chaque page, un bandeau « brouillon à faire relire » visible seulement en mode développeur. Ne pas grossir : 4 points.

1. **Pages** `/mentions-legales`, `/cgu`, `/cgv`, `/confidentialite` : éditeur (entrepreneur individuel, SIREN 131 805 814, adresse et e-mail de contact en variables), hébergeur (OVH), **médiateur de la consommation de Carrieretudes** (nom et coordonnées en variables, à remplir par Redouane), « TVA non applicable, art. 293 B du CGI », offres en minutes, résiliation, droit de rétractation (renonciation expresse pour un service commencé tout de suite), **15 ans et plus**, **mention IA** (contenus générés, erreurs possibles), sous-traitants (Anthropic, Google, Speechify, Stripe, Resend, OVH, Mistral) avec pays et finalités, durées de conservation, droits RGPD (accès, export, effacement : déjà dans B0a). Aucun des mots à éviter de l'avenant.
2. **Consentements.** Case CGU / CGV + âge à la création du compte et à l'achat (enregistrée avec la date et la version du texte) ; seulement des cookies nécessaires (pas de bandeau) : le vérifier et l'écrire dans la page.
3. **« Signaler un problème »** dans le menu « ⋯ » et sur la carte de fin : catégorie (erreur dans la leçon, contenu choquant, bug, paiement), texte libre, étape et tableau joints automatiquement, enregistré en base, e-mail à `ADMIN_EMAILS`, liste dans `/admin` ; anti-abus (5 par heure par compte).
4. **Tests.** pages présentes et liées depuis le pied de l'accueil et les offres ; consentement obligatoire ; signalement (création, limite, admin) ; e2e `e2e/b0e-legal.spec.ts`.

Hors périmètre : analyse d'impact RGPD complète (AIPD) et relecture par un avocat (ACTIONS). Aucun appel réel à une API payante.

**Ajouts du 09/12 (Redouane)**, à faire dans cette session, sans grossir le reste :
- Bouton **Compte** sur `/tableaux` (aujourd'hui inactif) : e-mail, « Se déconnecter », lien vers les réglages ; le même sur l'accueil.
- `/connexion` ouverte sans lien (sans `jeton`) : proposer « Continuer avec Google » et le lien par e-mail au lieu de « Me connecter » (la mise en page est faite par B0b).
- **Compte dès le 1er clic** (remplace les 10 min sans compte) : « Allons au tableau » sans compte ouvre la fenêtre du compte (Google en premier, lien e-mail) ; la demande tapée ou le fichier déposé sont gardés et la leçon part au retour de la connexion (Google comme lien e-mail). Le serveur refuse tout départ sans compte ; `TEMPS_SANS_COMPTE_MIN` à 0 par défaut ; la fenêtre du compte en pleine leçon (B0a) est retirée. Adapter les e2e qui lancent une leçon sans compte (connexion simulée).
- Base lente au départ (> 0,8 s) : contrôle du solde et du plafond juste après le départ ; solde vide ⇒ la leçon s'arrête avec la carte habituelle.
