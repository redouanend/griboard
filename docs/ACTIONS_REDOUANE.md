# Actions de Redouane (hors Claude Code)

Tout ce que Claude Code ne peut pas faire seul : comptes, clés, achats, papiers. Chaque ligne dit **avant quelle session** elle doit être faite. Claude rappelle la prochaine action avant de donner le prompt concerné. Cocher quand c'est fait.

## Avant S01 — Fondations

- [x] Créer le dépôt GitHub privé `redouanend/griboard` (fait le 29/11/2026 ; docs de départ poussées par Claude).
- [x] Sur le PC Windows : Git, GitHub CLI connecté (`gh auth login`), Python 3.12 + `uv`, Node.js LTS, Docker Desktop, VS Code + Claude Code.
- [x] Cloner le dépôt, ouvrir le dossier dans VS Code, lancer Claude Code depuis la racine.

## Avant S08 — Vérifications juridiques (bloquantes)

- [x] **Âge minimal des fournisseurs** : les conditions de l'API Gemini exigent 18 ans et interdisent les services « susceptibles d'être utilisés par des moins de 18 ans ». **Décidé : Gemini utilisé quand même**, avec un modèle et une voix de repli testés et prêts.
- [x] Règles des autres fournisseurs pour les 15–17 ans : **pas vérifiées, décision de Redouane** (même choix que pour Gemini ; fournisseurs remplaçables par configuration).
- [ ] Conditions d'Anthropic, OpenAI et Google sur l'entraînement d'un autre modèle à partir de leurs sorties (distillation) : interdit pour un modèle concurrent ; ne rien faire sans avis juridique.

## Avant S08 — Appels à l'API Claude

- [ ] Console Anthropic : un **workspace dédié** « griboard » et une clé API à lui (coûts séparés de Carrieretudes).
- [ ] Fixer une **limite de dépense mensuelle** et une alerte (ex. 30 $ pendant la recette).
- [ ] Mettre la clé dans `.env` en local (jamais dans le dépôt).

- [ ] Un compte **OpenRouter** avec une limite de dépense, pour la comparaison de S08 ; activer la **rétention zéro des données (ZDR)** dans les réglages de confidentialité, et refuser l'entraînement sur nos requêtes.
- [ ] Noter le **palier** du compte Anthropic et ses limites (requêtes et jetons par minute, page Limits de la console) : S08 les met en configuration.

## Avant S10 — Liens YouTube

- [ ] Choisir avec Claude la méthode de récupération des transcriptions qui respecte les conditions de YouTube ; si c'est l'API YouTube Data : projet Google Cloud + clé.

## Avant S11 — Voix

- [ ] Google Cloud : un **projet dédié**, l'API Gemini activée, la **facturation activée** (clé payante : les clés gratuites peuvent servir à entraîner les modèles de Google).
- [ ] Une clé API Gemini, un plafond de budget et une alerte.

## Avant le bloc J — Comptes et paiement (S23–S26)

- [ ] **Connexion Google** : écran de consentement OAuth (nom, logo, liens vers CGU et confidentialité), client OAuth « Application web », adresses de redirection (local + production). Publier l'application (sinon limitée à 100 testeurs).
- [ ] **E-mails** : un service d'envoi (ex. Resend) avec le domaine vérifié (SPF, DKIM, DMARC) pour les mails de connexion et de paiement.
- [ ] **Stripe** : compte (ou compte de Carrieretudes si l'avenant le prévoit), mode test, produits 5 / 10 / 20 € par mois et recharges de crédits, clé et secret du webhook ; passage en live le jour J.
- [ ] Vérifier que l'activité de la micro-entreprise couvre ce service (code APE, franchise de TVA et seuils).

## Avant la mise en ligne — bloc L (S29–S31)

- [x] **Nom du produit** choisi : **Griboard** (mascotte Gribou).
- [ ] **Nom de domaine** acheté (griboard.ai, et si possible .fr / .app en redirection).
- [ ] Vérifier que « Griboard » est libre à l'INPI (classes éducation et logiciel) ; dépôt de marque si on le garde.
- [ ] **Serveur** : VPS (dédié ou celui de Carrieretudes), DNS du domaine pointé dessus, accès SSH pour le déploiement.
- [ ] **Textes juridiques** relus par un juriste : CGU, CGV, politique de confidentialité, mentions légales.
- [ ] **RGPD** : registre des traitements, sous-traitants listés (Anthropic, Google, Stripe, hébergeur, e-mails) et leurs contrats de traitement (DPA).
- [ ] **Médiateur de la consommation** : celui de Carrieretudes étendu à ce site, ou un nouveau (obligatoire pour vendre à des particuliers en France).
- [ ] Suivi des erreurs (ex. Sentry) et sauvegardes de la base.
- [ ] **Capacité** : monter le palier Anthropic (il dépend des achats de crédits cumulés) et demander à Google les hausses de quota Gemini (modèle et voix) au niveau visé par le test de charge ; vérifier les limites d'OpenRouter ; prévoir un VPS assez gros (et Redis).
- [ ] Google Search Console pour le référencement.

## Lancement

- [ ] Comptes TikTok et Instagram du produit.
- [ ] Contacts avec des écoles et des BDE (démo, offre de lancement).

## Cadre (dès que possible, avant de vendre)

- [ ] Vérifier (avec un avocat ou un expert-comptable) qu'on peut lancer ce produit **dans la micro-entreprise Carrieretudes**, avec un **avenant à l'accord de cofondateurs, signé par Emilie et Lo**, qui dit qu'ils n'ont aucune part ni promesse sur ce produit. Objectif : ne pas créer de nouvelle structure.
- [ ] Demander au médiateur de la consommation de Carrieretudes si son adhésion peut couvrir ce deuxième site (souvent possible pour la même entreprise) ; sinon, en prendre un.
- [ ] Vérifier que le chiffre d'affaires des deux produits réunis reste sous le plafond de la micro-entreprise.
