# A1 — Minutes illimitées pour les administrateurs, et des e-mails soignés

Branche `s-a1-admin-mails`. Lis `docs/ETAT.md` (en-tête), puis cherche avec grep : `admins(` dans `api/app/routes/temps.py`, le décompte des minutes (B0b), `magic_message` dans `api/app/routes/comptes.py`, `api/app/accounts/inactifs.py`, `api/app/providers/email.py`.

## 1. Minutes illimitées pour les administrateurs (décision de Redouane, 15/12 22 h 11)
- Un compte dont l'e-mail est dans `ADMIN_EMAILS` n'est **jamais bloqué** par les minutes : ni les 30 min offertes, ni les 10 min par semaine, ni le plafond des leçons. Les autres garde-fous ne changent pas : plafond de coût par jour (`PLAFOND_JOUR_USD`), limites d'appels par IP et par compte, alertes.
- Son **coût reste compté** : il apparaît dans `/admin`, dans le coût du jour et dans le journal, marqué « admin ».
- Côté site, le compteur de minutes d'un admin affiche « ∞ admin » au lieu d'un solde. Le bouton « Passer à Major » n'est pas montré à un admin.
- Tests :
  - un admin lance une leçon avec un solde à 0, alors qu'un non-admin est bloqué ;
  - le coût de l'admin est bien compté ;
  - la casse et les espaces de `ADMIN_EMAILS` ne gênent pas.

## 2. Des e-mails beaux et agréables
Aujourd'hui, les e-mails envoyés aux élèves sont du HTML brut, sans mise en forme : le lien de connexion, l'avis de compte inactif et les éventuels autres e-mails pour l'élève.
- **Un seul gabarit HTML pour tous** (`api/app/emails/gabarit.py` ou équivalent) :
  - la charte du site : couleurs de `web/src/app/globals.css`, fond crème, accent turquoise, titre en écriture manuscrite avec une police de secours sûre pour les messageries ;
  - en haut, le nom « Griboard » en texte (pas d'image distante obligatoire) ;
  - un gros bouton d'action ;
  - le lien en clair en dessous, pour les messageries qui bloquent les boutons ;
  - en pied de page : « Gribou, de Griboard », un lien vers le site, la raison de l'e-mail.
- **Compatibilité des messageries** : tableaux et styles en ligne (pas de CSS externe ni de `<style>` seul), largeur maximale de 560 px, lisible en mode sombre (couleurs contrastées) et sur mobile. Garder la version texte de chaque e-mail.
- **Ton** : tutoiement, chaleureux, court, sans les mots interdits du public (« parcours », « programme », « carnet », « fiche de révision », « dossier de révision »).
- **Aperçu** : une commande `uv run python -m app.scenario.cli mails --apercu` écrit chaque e-mail en HTML dans `docs/recette/mails/`, un dossier ignoré par git. Ajoute des captures Playwright dans `web/e2e/` si c'est simple, sinon au moins un test qui vérifie que le HTML est valide (balises fermées, lien présent dans le bouton et dans le texte).
- Les **alertes envoyées à l'administrateur** (`[Griboard] …`) restent simples, sans gabarit élèves.

## Tests
- Un test par point.
- pytest (`-n 2`), puis tsc et Vitest si le site change.
- e2e touchés, un fichier à la fois.
- CI verte.
- Fin de session selon CLAUDE.md.
