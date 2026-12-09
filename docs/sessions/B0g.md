# B0g — Retours de l'essai du 10/12 et décisions restantes de B0

Branche `b0g-retours`. Lire `docs/ETAT.md` (par lignes), `docs/retours/essai-1012/RETOURS.md`, la fin de `docs/DECISIONS.md` (09/12) et, dans `docs/revue/B0.md`, I4, I5, I7, I8. Une autre session (B0f) corrige en parallèle les minutes et le paiement : **ne pas toucher** `api/app/accounts/temps.py`, `paiement.py`, `routes/temps.py`, `routes/paiement.py`, `providers/payments.py`, `deploy.yml`, `deploie.sh`. Ne pas grossir : 4 points.

1. **Les 5 retours de l'essai** (`RETOURS.md`) : fenêtre du compte sans champ « âge » (case seule) ; prénom demandé à la première connexion (prérempli par Google) et utilisé par le tuteur ; un choix de l'échelle de confiance n'est pas épinglé comme « Ta question » ; pilule du temps relue à la déconnexion ; réponses non JSON lues proprement, et l'appel qui a donné « Internal Server Error » retrouvé.
2. **Décisions du 09/12** : leçon de médecine ⇒ domaines `medecine` + `svt` (exception au plafond, test adapté) ; **effacement automatique des comptes inactifs après 3 ans** avec un e-mail un mois avant (tâche quotidienne, écrit dans `/confidentialite`) ; **copie chiffrée des sauvegardes hors du VPS** chaque nuit (stockage objet OVH, compatible S3 ; clés en variables, doc dans `docs/DEPLOIEMENT.md` et ACTIONS) avec alerte si une sauvegarde échoue.
3. **Revue B0, non bloquants** : I4 (un seul essai par personne : adresses `+` et points de Gmail normalisés, plafond global des essais par jour) ; I5 (plafond global des liens e-mail par heure) ; I7 (`/entree/*` réservé aux comptes connectés, limite sur `/entree/lien/info`) ; I8 (`restaure.sh` repart d'une base vide ; copies « avant-déploiement » limitées à 5 et 30 jours).
4. **Tests** : pytest, vitest, e2e des pages touchées un fichier à la fois (`b0e-legal`, `b0a-comptes`, `sn4-eleve`…).

Aucun appel réel à une API payante.
