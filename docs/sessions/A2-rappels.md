# A2 — Deux e-mails de rappel, activés par défaut, désinscription en un clic

Branche `s-a2-rappels`. Lis `docs/ETAT.md` (en-tête, entrées A1 et P1). Cherche ensuite avec grep : `api/app/emails/` (le gabarit tableau, `envoi.py`, `bandeaux.py`), `accounts/temps.py` (la semaine gratuite : elle repart le lundi à 0 h, heure de Paris), les leçons en cours et les cours (`lesson_states`, `course_spaces`), la page compte (`AccountOverview.tsx`) et le texte de confidentialité (`/confidentialite`).

## Décisions de Redouane (15/12, 22 h 45)
- **Deux rappels seulement** :
  1. **« Tes minutes sont revenues »** : le lundi, au plus une fois par semaine, et seulement si l'élève n'est pas venu depuis 7 jours au moins. Il n'est pas envoyé à un abonné qui a encore des minutes de son offre, ni à un administrateur.
  2. **« Reprends où tu t'étais arrêté »** : 3 jours après une leçon ou une notion d'un cours laissée en plein milieu (ni finie, ni rouverte depuis), avec un bouton « Reprendre » qui rouvre exactement cette leçon. Une seule fois par leçon.
- **Les rappels sont activés par défaut**, sans case à cocher. Redouane a été informé des risques (CNIL, réputation d'expéditeur) et les accepte. En contrepartie, ces points sont **obligatoires** :
  - un **lien de désinscription en un clic** dans chaque rappel, sans connexion, avec un jeton signé propre au compte. Il mène à une page « Tu ne recevras plus de rappels » avec un bouton « Annuler » ;
  - les en-têtes **`List-Unsubscribe`** et **`List-Unsubscribe-Post: List-Unsubscribe=One-Click`** (RFC 8058), que Gmail demande. Vérifie que Resend les accepte, via le module e-mail ;
  - un interrupteur **« Recevoir des rappels »** dans la page Mon compte (carte « Mes données », ou une nouvelle petite carte « E-mails ») ;
  - une phrase dans la politique de confidentialité : quels rappels, à quelle fréquence au plus, et comment les arrêter. Si la page de confidentialité est un texte versionné comme les CGU, suis la procédure de version existante.
  - Les e-mails de service (connexion, paiement, résiliation, compte inactif, bienvenue) **ne sont jamais touchés** par cet interrupteur.
- **Fréquence maximale** : un élève ne reçoit jamais plus d'un rappel par période de 3 jours, tous types confondus, et jamais plus de 2 par semaine.

## À faire
1. Les deux e-mails avec le gabarit tableau : un bandeau PNG par type (`cli mails --bandeaux`), un ton chaleureux et court, sans les mots interdits. Pour « Reprends », le titre de la leçon et l'étape où l'élève s'est arrêté.
2. **Une tâche planifiée** dans l'API (une boucle de fond, comme les tâches de nettoyage déjà en place : regarde comment `inactifs.py` est lancé). Elle tourne toutes les heures, et ses envois sont **idempotents** : si l'API redémarre, rien n'est envoyé deux fois. Garde une trace des envois en base (une table `reminders_sent` ou des colonnes ; migration Alembic numérotée après la dernière de main, avec une seule tête).
3. Des réglages `.env`, ajoutés à `.env.example` : `RAPPELS` (1 par défaut, 0 coupe tout), `RAPPEL_REPRENDRE_JOURS=3`, `RAPPEL_ABSENCE_JOURS=7`.
4. L'aperçu `cli mails --apercu` avec les deux nouveaux e-mails, et des captures dans `docs/recette/mails/` (non commitées).

## Tests
- Envoi au bon moment, une seule fois, jamais à un désinscrit, jamais à un admin, et la limite de fréquence respectée.
- Le lien de désinscription : un jeton invalide est refusé, le clic désinscrit, « Annuler » réinscrit, et le POST en un clic (RFC 8058) fonctionne.
- L'interrupteur de Mon compte.
- Les e-mails de service sont toujours envoyés à un désinscrit.
- pytest (`-n 2`), Vitest. Un e2e, un seul fichier, pour la page de désinscription et l'interrupteur. CI verte. Fin de session selon CLAUDE.md, avec le chemin des captures.
