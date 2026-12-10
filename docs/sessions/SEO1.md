# SEO1 — Référencement et onglets (branche `seo1-referencement`)

Lis `docs/DECISIONS.md`, les deux lignes « SEO » du 10/12 (01 h 48 et 01 h 55), et `docs/MARKETING.md` (mots interdits, promesses). Pas de pages par matière ni de « Comment ça marche » dans cette session : elles viendront plus tard, avec leur texte relu par Redouane.

1. **Pastille du site** (favicon) : un jeu complet tiré de l'icône actuelle (`favicon.ico` 32 px, PNG 192 et 512, `apple-touch-icon` 180 px, manifeste avec nom et couleur), lisible en 16 px. Génère les images par un script du dépôt, sans outil en ligne.
2. **Titre de l'onglet** : une leçon affiche le titre de son tableau (« La loi d'Ohm · Griboard »), mis à jour quand le titre change, y compris après un changement de sujet. Mes tableaux, Compte, offres et pages légales ont leur propre nom.
3. **Pages publiques** : titre et description par page, Open Graph, image de partage, `robots.txt` et `sitemap.xml` (accueil, offres, pages légales ; jamais les leçons, les tableaux ni `/admin`), données structurées (Organization, et Product/Offer lu dans la grille). Les leçons, les tableaux, le compte et `/admin` sont en `noindex`.
4. **ACTIONS** : une section « Après SEO1 » avec les étapes de Google Search Console et de Bing Webmaster (validation par DNS chez OVH), à faire après la mise en ligne.
