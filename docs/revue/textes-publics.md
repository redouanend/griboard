# Textes publics de SEO1 : relecture (V1, 10/12)

Ce que voient les moteurs de recherche et les liens partagés (Google, WhatsApp, Discord…). **Rien n'est changé dans le code** : chaque ligne donne le texte actuel, où il est, et une proposition. Redouane coche « garder » ou « proposition » (ou écrit la sienne) ; une session courte appliquera le choix.

Rappels : un titre de résultat Google est coupé vers **60 caractères**, une description vers **155**. Les descriptions ne promettent aucun chiffre de réussite et n'emploient pas les mots à éviter des offres (MARKETING).

## 1. Le site (accueil, et toute page qui ne donne pas les siens)

| Élément | Texte actuel | Où | Proposition |
|---|---|---|---|
| Titre (onglet, Google, partage) | « Griboard · Ton prof particulier, à tout moment » (47 car.) | `web/src/lib/seo/site.ts` (`TAGLINE`), `app/page.tsx`, `app/layout.tsx` | **Garder.** Variante plus explicite pour Google : « Griboard · Un tuteur qui t'explique au tableau, à voix haute » (60 car.). |
| Description | « Un tuteur IA qui explique au tableau, à voix haute, étape par étape, et attend tes réponses. Pose ta question ou envoie ton exercice : tu peux le couper à tout moment. » (167 car., coupée par Google vers « …ou envoie ton ») | `site.ts` (`SITE_DESCRIPTION`) ; aussi `manifest` et données structurées (Organization, Product) | « Un tuteur IA qui t'explique au tableau, à voix haute, étape par étape, et te laisse chercher. Envoie ton exercice ou ton cours, coupe-le quand tu veux. » (150 car.) : tient en entier, dit « cours » (Mon examen), garde « tuteur IA ». |
| Nom de l'appli (manifest) | « Griboard » (nom et nom court) | `web/src/lib/seo/routes.ts` | Garder. |

## 2. Page `/offres`

| Élément | Texte actuel | Où | Proposition |
|---|---|---|---|
| Titre | « Offres et prix · Griboard » | `web/src/app/offres/page.tsx` | Garder (court et clair). Variante : « Prix et abonnements · Griboard ». |
| Description (calculée sur la grille) | « Essentiel, Plus ou Intensif : de 120 à 800 minutes de leçon au tableau par mois, à partir de 4,99 € par mois. 30 minutes offertes à la création du compte. » | `offres/page.tsx` (`metadata`) | **À changer** : « à partir de 4,99 € par mois » est le prix **annuel** (59,88 € payés en une fois) ; le mensuel commence à 6,99 €. Proposition : « Essentiel, Plus ou Intensif : de 120 à 800 minutes de leçon au tableau par mois, dès 6,99 € par mois sans engagement. 30 minutes offertes pour commencer. » (≈ 150 car.). « pour commencer » plutôt que « à la création du compte » : depuis V1, les minutes offertes ne vont qu'à une adresse vérifiée, non jetable, 3 nouveaux comptes au plus par connexion et par jour. |
| Phrase sous le titre | « 30 minutes offertes à la création du compte, puis 10 minutes par semaine, sans payer. » | `offres/page.tsx` | Garder, ou « 30 minutes offertes pour commencer (une fois par personne), puis 10 minutes par semaine, sans payer. » (dit la règle d'une offre par personne). |
| Phrases des cartes | « Pour apprendre occasionnellement » / « régulièrement » / « quotidiennement » | `web/src/lib/offers/offers.ts` (`PHRASES`) | Garder (maquette de Redouane). |
| Coches | « Tous les modes », « Tous les tuteurs », « Tous les sujets » | `offers.ts` (`INCLUDED`) | Garder. |
| Pass | « Pass révision : 9,99 €, payé une fois, 280 minutes pendant 7 jours. » | `offres/page.tsx` | Garder. |
| Données structurées (Product / Offer) | une offre par ligne : « 120 minutes de leçon par mois », « 280 minutes de leçon, valable 7 jours », prix facturés | `site.ts` (`productLd`) | Garder (prix exacts facturés, lus dans la grille). |

## 3. Partage (Open Graph, X/Twitter)

| Élément | Texte actuel | Où | Proposition |
|---|---|---|---|
| Titre et description partagés | les mêmes que la page (titre, description ci-dessus) | `publicPage`, `site.ts` | Suivent les choix des sections 1 et 2. |
| Texte de l'image partagée (alt) | « Griboard : un tuteur qui explique au tableau, à voix haute » | `site.ts` (`SHARED_IMAGE`), `app/opengraph-image.alt.txt` | Garder. |
| Nom du site, langue | « Griboard », `fr_FR` | `publicPage` | Garder. |

## 4. Pages légales (titres et descriptions)

| Page | Titre | Description actuelle | Proposition |
|---|---|---|---|
| `/cgu` | « CGU · Griboard » | « Conditions générales d'utilisation de Griboard : le compte, l'usage du tuteur, les minutes offertes et les règles du service. » | Garder. |
| `/cgv` | « CGV · Griboard » | « Conditions générales de vente de Griboard : les offres, leurs prix, le paiement et la résiliation. » | Garder. |
| `/confidentialite` | « Confidentialité · Griboard » | « Comment Griboard traite tes données : ce qui est gardé, pourquoi, combien de temps, et comment les exporter ou les effacer. » | Garder (le texte de la page dit maintenant les 30 jours du texte d'un cours, V1). |
| `/mentions-legales` | « Mentions légales · Griboard » | « Mentions légales de Griboard : l'éditeur, l'hébergeur et le contact. » | Garder. |

Pages privées (jamais indexées, `noindex`) : leçon, Mes tableaux, Mon examen, Compte, Connexion, Admin. Leur titre d'onglet seulement (« Mon examen · Griboard »…) : rien à relire pour les moteurs.

## À décider par Redouane

1. Description du site : garder (coupée par Google) ou la proposition de 150 caractères ?
2. `/offres` : « à partir de 4,99 € » (prix annuel ramené au mois) ou « dès 6,99 € par mois sans engagement » ?
3. « à la création du compte » ou « pour commencer (une fois par personne) » pour les 30 minutes offertes ?
