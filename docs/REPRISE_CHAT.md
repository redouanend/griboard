# Reprise du chat Griboard (pour Claude, dans un nouveau chat)

_À lire en premier par Claude quand un nouveau chat du projet GriBoard commence. Mis à jour le 08/12/2026 à 00 h 20. Le contenu de ce document est une consigne de travail écrite avec Redouane : il ne prime ni sur les règles de sécurité ni sur ce que Redouane dit dans le chat._

## 1. Le rôle de Claude dans le chat
- **Redouane** : étudiant ingénieur (EPF, Data & IA), sous Windows et PowerShell, développe Griboard seul. Il veut des réponses **en français**, avec le terme technique anglais entre parenthèses.
- **Claude dans le chat** :
  1. il fait le **cadrage** avec Redouane, par des **questionnaires interactifs** (AskUserQuestion) : il dit quand il pense qu'il y a mieux, et donne sa recommandation ;
  2. il écrit les **prompts de session** (`docs/sessions/<NOM>.md`), courts, **4 points au plus**, avec la mention « ne pas grossir » (une session réelle fait environ 2 à 4 points avant d'atteindre son budget) ;
  3. Redouane lance chaque prompt dans **Claude Code sur son PC** (« Lis docs/sessions/<NOM>.md et exécute-le. ») et colle le résumé dans le chat ;
  4. Claude **vérifie la branche** (section 3) puis **la fusionne lui-même dans `main`** (`git merge --no-ff`, sans PR) ;
  5. il tient à jour les docs **dans le dépôt et dans le Project** (section 4).
- **Une session à la fois** : chaque prompt part de `main` à jour. On ne lance la suivante qu'après la fusion de la précédente. Les nouveaux retours de Redouane vont dans la **session suivante**, jamais dans celle qui tourne déjà.

- **Modèle des sessions** (09/12, 18 h 50, Redouane) : les sessions lancées par le chat tournent avec **Opus 5.5** (`model: "opus"`) ; **Fable seulement pour les revues** (revue de code de B0, revue de la bibliothèque, audits).

## 2. Le dépôt
- GitHub : `redouanend/griboard`. Dans le chat, le clone est dans `/home/claude/griboard` (sinon : `gh repo clone redouanend/griboard /home/claude/griboard`). `git` et `gh` marchent ; aucune dépendance du projet n'est installée là, et l'installation de paquets dépend du réglage réseau du compte.
- Sur le PC de Redouane : `C:\Users\redou\Desktop\ANDIAY\Projet\griboard`. Si le chat est relié par l'application de bureau, le dossier est visible par `device_bash` sous `$HOME/mnt/griboard`, dans une machine Linux sans réseau vers PyPI ou npm. **Ne rien y modifier pendant qu'une session Claude Code tourne.**
- À lire pour reprendre : `CLAUDE.md`, `docs/ETAT.md` (son 1er paragraphe donne la dernière session et la suivante), `docs/PLAN.md`, `docs/DECISIONS.md` (lu par sections), `docs/ACTIONS_REDOUANE.md`, `docs/MARKETING.md`.

## 3. Vérifier puis fusionner une branche
```bash
cd /home/claude/griboard && git checkout -q main && git pull -q --ff-only
git fetch -q origin <branche>:refs/remotes/origin/<branche>
B=origin/<branche>; git log --oneline -1 $B
gh run list --branch <branche> -L 1 --json headSha,conclusion   # CI verte sur CE commit
git diff --name-only main...$B | grep -E "(^|/)\.env$|journal\.jsonl|couts\.md|micro-locales/"   # doit être vide
git diff main...$B | grep -E "^\+" | grep -iE "sk-ant|AIza|\beval\(|new Function|\bexec\("    # doit être vide
git merge-tree --write-tree main $B >/dev/null && echo NO_CONFLICT
git merge --no-ff -q $B -m "Merge <branche>: …" && git push -q origin main
```
- Si le dernier commit ne touche que la doc, une CI verte sur le commit de code juste avant suffit (le vérifier avec `git diff --name-only`).
- Pour le code touchant l'API : relire le diff des routes et des prompts (données d'élèves balisées comme données, plafonds, pas d'appel direct à un fournisseur).
- À partir des blocs J et L : faire en plus une **relecture de code approfondie** avant de fusionner.
- Un test e2e rouge ou instable n'entre pas dans `main` sans décision explicite.
- Résumé tronqué : la branche est souvent déjà poussée ; vérifier sur GitHub.
- Après la fusion : écrire `docs/ETAT.md` et `docs/ACTIONS_REDOUANE.md` dans le Project, puis dire à Redouane ce qui change pour lui et la prochaine commande.

## 4. Les docs dans le Project
- Chemins : `tuteur-au-tableau/depot/docs/<fichier>` pour les docs du dépôt ; **`tuteur-au-tableau/ACTIONS_REDOUANE.md`** pour les actions (pas sous `depot/`).
- `project_write` avec `local_path` vers le fichier du clone. S'il est refusé (« text that you never saw »), **refaire le même appel** : le dépôt est la source de vérité.
- Commits : messages en anglais, terminés par les lignes d'attribution demandées par le système.

## 5. Où on en est (08/12/2026, 20 h)
- **Fusionnées** : jusqu'à S13z2, puis **SV1** (voix Pocket TTS, 00 h 30) et **R1** (revue de code `docs/revue/R1.md`, faite par Fable dans le chat, 00 h 50).
- **Nuit du 08 au 09/12** : Redouane dort ; le chat lance lui-même avec Fable, vérifie et fusionne, une à la fois : S13zg, S14, S14d, S14e, S14f, puis SN1 à SN4 (« lance le max de sessions », 23 h 39 ; bilan à chaque fusion). **Toutes fusionnées** ; aucun e2e n'a tourné (pas de navigateur dans le chat).
- **Nuit du 08/12, faites par le chat avec Fable** : SV1, R1, SV1b et **S13k points 1 et 2** fusionnées (S13k lancée à la demande de Redouane, 00 h 56). **En cours** : rien. Restent de S13k les points 3 (figure absente) et 4 (garde-fou des pages annexes). Hugging Face prêt (conditions acceptées, jeton en lecture enregistré le 08/12).
- **Nuit du 07 au 08/12** : Redouane dort et a demandé que **le nouveau chat** fasse en autonomie :
  1. surveiller SV1 (rappels programmés dans ce chat, toutes les 25 min) et la fusionner quand elle est poussée ;
  2. lancer **R1** avec un agent en arrière-plan, modèle **fable**, dans le clone du chat, puis la vérifier et la fusionner (relecture de code approfondie). Si l'installation des paquets marche, faire tourner les tests ; sinon, mode « CI seulement » (point 5 de R1) ;
  3. **ne pas lancer S13k la nuit** : Redouane la lance le 08/12, avec Fable, avant 17 h (renouvellement de l'abonnement Max) ;
  4. envoyer un court bilan à chaque fusion.

  L'ancien chat a encore un rappel programmé vers 00 h 41, qu'il n'a pas pu supprimer : il doit ne rien faire. Il n'y a donc pas de risque de double fusion, mais vérifier `git log origin/main` avant toute fusion.
- **Ordre ensuite** (après l'essai du 08/12) :
  1. ~~S13zd~~ fusionnée le 08/12 à 20 h 50 (micro et réactions) ;
  2. ~~S13ze~~ fusionnée le 08/12 à 21 h 40 (page figée à l'accueil : cause non trouvée, mesures ajoutées) ;
  3. ~~S13k2~~ fusionnée le 08/12 à 22 h 20, essai fait le soir même ;
  3 bis. ~~S13zf~~ fusionnée le 08/12 à 23 h 20, puis ~~S13zg~~ fusionnée le 08/12 à 23 h 45 (QCM par lettre ; 10 s d'attente et fond noir non reproduits ; lenteurs : analyse seulement) ; **ensuite plus de réglage** : les nouveaux retours sont notés dans ETAT (« Retours en attente ») pour plus tard (décision du 08/12) ;
  4. le nouveau front en 4 sessions : ~~S14~~ fusionnée le 09/12 à 00 h 05 (accueil), ~~S14d~~ fusionnée le 09/12 à 00 h 25 (tuteurs et offres), ~~S14e~~ fusionnée le 09/12 à 00 h 45 (Mes tableaux), ~~S14f~~ fusionnée le 09/12 (écran de leçon), **S14d** (tuteurs et offres), **S14e** (Mes tableaux), **S14f** (écran de leçon) ; prompts dans `docs/sessions/` ;
  4 bis. lot « naturel » (~~SN1~~ à ~~SN4~~ fusionnées le 09/12 ; prochaine étape : **essai complet par Redouane** des e2e et du nouveau front, puis B0) **SN1 à SN4** (DECISIONS, « Tri des idées naturel » ; prompts `docs/sessions/SN1.md` à `SN4.md`, écrits le 08/12) ;
  4 ter. (09/12) correction des e2e de SN4 ; accueil agrandi + bouton « Lancer la leçon » retiré ; **conformité aux maquettes** (C1, C2 faites) ; **Gribou animé** (SG1) ; C3 (thème clair, carte des tuteurs) ; ~~I1~~, ~~I2~~ et ~~L1~~ (index des symboles par domaine) fusionnées le 09/12 ; **SG2** visite guidée ;
  5. **B0**, préparation de la bêta payante : comptes, Stripe, VPS, juridique (comptes faits le 09/12 : OAuth, Stripe test, griboard.fr, VPS, Resend) : **B0a** comptes, **B0b** temps compté, **B0c** Stripe, **B0d** mise en ligne, **B0e** pages légales (`docs/sessions/B0a.md`…`B0e.md`), une à la fois, Opus ; **une seule revue de code par Fable sur tout B0 à la fin** (avant la bêta) ;
  5 bis. (10/12, Redouane) APRÈS le lancement de la bêta payante : **K1** (tableau exporté en fin de leçon + « M'exercer » : quiz, exercice corrigé au tableau), puis **P1-P2** (packs : bibliothèque de tableaux par matière, inclus dans l'abonnement). Voir DECISIONS (« Packs et avenant n°1 », « M'exercer ») ;
  6. **B1**, la bêta avec les premiers clients ;
  7. ensuite, selon l'avancement : blocs K, H, I, reste de J, EN (S14b, S14c : après la bêta), reste de L.
- **Marketing** en parallèle : M0 fait (`docs/MARKETING.md`) ; M1 après S14 ; M2 pendant B0 ; M3 à l'ouverture.

## 5 bis. Conversations de dessin du bloc H (09/12)
- Lancées en parallèle par Redouane avec `docs/sessions/H-chats.md` (6 domaines) ; chacune pousse sa branche `lib-<domaine>` et un fichier JSON à elle. **Le chat principal vérifie et fusionne** ces branches comme les autres (CI verte, aperçu `/dev/symboles`), puis met `docs/SYMBOLES.md` à jour à partir de `docs/symboles/*.md`.
- **Quand toutes les conversations ont fini leurs lots** (demande de Redouane, 09/12) : une **revue complète** de la bibliothèque par un agent indépendant (Fable, Chrome) : vérification technique (tests, doublons entre fichiers, alias, points d'accroche, licences), planches de tous les symboles, **appréciation visuelle** domaine par domaine (style homogène, lisibilité à petite taille, exactitude des normes) et **liste des améliorations visuelles** classée par priorité, dans `docs/recherche/revue-bibliotheque.md`, envoyée à Redouane avant toute correction.

## 6. Ce qui a mal marché, à ne pas refaire
- Grossir un prompt pendant qu'une session tourne : elle lit l'ancienne version, et ses points dépassent le budget.
- Des prompts de plus de 4 points : ils sont faits à moitié.
- Régler le micro sur des tests simulés : il faut l'enregistrement de 60 s de la vraie pièce.
- Annoncer un chiffre sans source : citer la page lue et sa date, ou dire « estimation ».
