# Actions de Redouane (hors Claude Code)

Tout ce que Claude Code ne peut pas faire seul : comptes, clés, achats, papiers. Chaque ligne dit **avant quelle session** elle doit être faite. Claude rappelle la prochaine action avant de donner le prompt concerné. Cocher quand c'est fait.

## Après P2 — Banc de pédagogie réel et voix au même niveau (≈ 0,65 $ de texte avec Haiku)
- [ ] (PC : FFmpeg installé et cache normalisé le 12/12 à 5 h 49 ; reste l'image Docker pour le VPS) Après la fusion, reconstruire les images (`docker compose build api`) : ffmpeg y est maintenant. Sur le PC sans Docker : `winget install Gyan.FFmpeg`, puis rouvrir PowerShell (`ffmpeg -version` doit répondre).
- [ ] `.env` (PC et VPS) : `VOIX_SONIE_LUFS=-16` (valeur par défaut ; `0` pour garder les voix telles quelles).
- [ ] Renormaliser le cache existant, sans aucun appel payant : dans `api/`, `uv run python -m app.voice.cli normaliser` (sur le VPS : `docker compose exec api python -m app.voice.cli normaliser`). Relancer ne refait rien.
- [ ] Écouter une leçon : tuteur, Gribou et phrases en cache au même niveau, plus fort qu'avant ; le dire au chat.
- [ ] Banc réel (payant, coût estimé affiché avant, plafond 1,50 $ par défaut) : dans `api/`, `uv run python -m app.generation.banc_pedagogie --reel` (16 leçons ≈ 0,65 $ avec Haiku ; `--enonces 1,9,13 --budget 0.2` pour un essai). Résultats et leçons dans `docs/retours/P2/` (`RESULTATS.md` : avant / après). Coller la dernière ligne au chat ; lire 2 ou 3 leçons (un exercice, une notion) pour juger la méthode demandée avant chaque pas, l’élément entouré, l’erreur expliquée puis recalculée par l’élève, et la vérification finale.

## Après P1 — Micro, coûts suivis, décisions strictes (0 $)
- [ ] Relire le paragraphe « Ta voix, quand tu parles au micro » de `/confidentialite` (version 4 du 11/12) ; la phrase sous le micro n'apparaît qu'à la 1re leçon (clé locale `HEARD_KEY` : à vider dans le navigateur pour la revoir).
- [ ] Après quelques leçons réelles : `/admin` → « Coûts suivis » (étapes passées à Sonnet, part du cache des voix, coût d'une minute de leçon, champs hors contrat). Une alerte rouge s'affiche au-dessus de 12 % d'escalade.
- [ ] Sur le VPS : `STT_PROVIDER=mistral` et `MISTRAL_API_KEY` (voir « Avant la mise en ligne — `.env` du VPS »), puis un essai avec Brave : parler au micro de la barre, la phrase doit arriver (≈ 1 s de plus que dans Chrome).

## Après D1 — Refaire les deux essais de documents (≈ 0,10 $)
- [ ] Fusionner `d1-documents`, redémarrer l'API (aucune variable `.env` nouvelle, aucune migration).
- [ ] **TD, exercice 6** : déposer le TD (ML et Deep Learning) sans rien taper, mode « Un exercice » : la carte « J'ai trouvé N exercices » doit venir **avant** tout tableau, avec les numéros du document ; choisir l'exercice 6 : le tuteur dit « Parfait, on attaque l'exercice 6 ! », l'étape 1 pose le « Rappel : » de la page d'avant ($J(\theta)$, $\varepsilon^{(i)}$), l'épingle « Ton énoncé » montre la page de l'exercice 6 et s'ouvre en grand d'un clic. Dans le journal de l'API : **un seul** `POST /generation/fil`, et les lignes `start <id>: lecture / plan / 1re étape / 1re voix at … s` (heure au dixième).
- [ ] **Cours CM3, « c'est quoi le bagging ? »** : déposer le CM3 et taper la question dans le même champ (mode « Une notion » ou « Un exercice ») : jamais de carte de choix, le tableau s'appelle « Bagging », il suit les pages 31 à 34 du cours (bootstrap, tirage avec remise, agrégation, variance, limites) ; aucun texte Wooclap ; la carte de fin propose « Une autre notion du cours ? » (Boosting…). Dans le journal : `reading … 10 page(s) read` au lieu de 40.
- [ ] Coller dans le chat les lignes `start …` des deux essais (mesure du départ).

## Après G1 — Refaire la leçon « La loi d'Ohm » et relire `llm_calls` (≈ 0,05 $)
- [ ] Fusionner `g1-refus`, `MAX_REPRISES=3` dans `.env` (ou retirer la ligne : 3 par défaut), redémarrer l'API.
- [ ] Refaire la leçon « La loi d'Ohm » (mode notion, 3 interventions), puis lire `GET /api/generation/fil/<id>/cout` (`refused`, `fixes`, `escalations`, `escalation_cost_usd`).
- [ ] Dans la base : `SELECT attempt, outcome, error_types, fixes, error_messages FROM llm_calls WHERE lesson = '<id>' ORDER BY id;` et coller le résultat dans le chat (comparaison avec le 10/12 : 6 étapes sur 10 refusées, 1 escalade à 0,106 $).

## Réveil du 09/12 — Dans cet ordre (nuit : S13zg, S14, S14d, S14e, S14f, SN1 à SN4 fusionnées, aucun e2e lancé)
- [ ] `git checkout main; git pull`, puis `cd api; uv sync` et `cd web; npm install`.
- [ ] **API fermée** (Playwright démarre une API simulée ; 0 $). Dans `web`, **un fichier à la fois**, coller dans le chat la sortie de ceux qui sont rouges :
  `npx playwright test e2e/s14-accueil.spec.ts`, puis `e2e/s14d.spec.ts`, `e2e/s14e.spec.ts`, `e2e/s14f.spec.ts`, `e2e/s13zg.spec.ts`, `e2e/sn2-gestes.spec.ts`, `e2e/sn3-rythme.spec.ts`, `e2e/sn4-eleve.spec.ts`, puis les anciens touchés : `e2e/lecon-cahier.spec.ts`, `e2e/lecon-nouvelle.spec.ts`, `e2e/reponses.spec.ts`, `e2e/s13zc.spec.ts`, `e2e/s13k2.spec.ts`, `e2e/entree-photo.spec.ts`.
- [ ] Ensuite seulement : l'essai complet « Après S14f » puis « Après SN4 » (plus bas), avec `?dev=1`.
- [ ] Les choix laissés ouverts cette nuit sont dans `ETAT.md` (« À décider ») : je te les poserai en questionnaire.

## Après S13z2 — Formules dites et écrites, schémas (≈ 0,20 $)
Leçons réelles (`docker compose up`, puis http://localhost:3000/lecon/nouvelle), voix Speechify.
- [ ] **Formule avec des moins et des indices**, à écouter : « Une notion » : « somme des termes d'une suite géométrique de U_p à U_n », puis « Mon exercice » : « Résoudre −3x + 5 = −10 ». Attendu : « u pé », « u enne » (jamais « up » à l'anglaise), « moins 3x », « moins 10 » ; aucun moins oublié.
- [ ] **« k fois m » écrit** : « Mon exercice » : « Un ressort de raideur k porte une masse m ; exprime k fois m puis la période T = 2π√(m/k) ». Au tableau : « k·m », jamais « km ». Aucune leçon ne dit ni n'écrit « etc. » ni « ainsi de suite ».
- [ ] **« Quelle est la capitale du Sénégal ? »** (« Une notion ») : la silhouette du Sénégal, Dakar sur la côte, le drapeau vert-jaune-rouge avec l'étoile ; au moins 2 figures.
- [ ] **« Les figures de notes »** (« Une notion ») : la portée et la ronde, la blanche, la noire, la croche dessinées avec leur durée.
- [ ] (Facultatif) **Schéma de situation** : « Mon exercice » : « Un skieur quitte un tremplin de 40 m de haut à 25 m/s. Où atterrit-il ? ». L'étape 1 dessine le tremplin avec 40 m et 25 m/s ; la trajectoire et le point d'atterrissage s'ajoutent sur **le même** schéma.

## Après S13zb et S13zc — Le plan qui s'adapte, la page annexe, les questions après la fin (≈ 0,15 $)
Une leçon réelle (`docker compose up`, puis http://localhost:3000/lecon/nouvelle).
- [ ] « Une notion » : « somme des termes d'une suite géométrique dont le premier terme est Up ». Le plan doit partir de U_p (somme de U_p à U_n), jamais de U_0.
- [ ] Une autre leçon dont le plan part de U_0 (« somme des termes d'une suite géométrique ») ; pendant l'étape 1, dire ou écrire « non, je veux à partir de Up ». Attendu : « D'accord, on part de U_p : je change la suite du programme. », puis au début de l'étape suivante les lignes inutiles du « Au programme » **barrées** et les nouvelles **écrites dessous**, et l'étape suivante part bien de U_p. **L'étape en cours va jusqu'au bout** avant (limite connue).
- [ ] **Page annexe** (S13zc) : pendant une leçon, poser une question qui donne une réponse au tableau (« Et si le réservoir était un cylindre ? »).
  - **Taille** : la fenêtre prend ≈ 85 % de l'écran (avant ≈ 66 %).
  - **Pas d'écran noir** : la page (ou « Ta question » pendant qu'elle s'écrit) et l'assombrissement du cahier apparaissent **ensemble** ; plus de grand fond noir d'abord.
  - **Une question posée à la fin** : quand « On reprend ? » s'affiche, écrire une question dans la barre et l'envoyer : le tuteur **répond** (avant : rien ne se passait).
  - **Une saisie pendant « On reprend ? »** : taper une seule lettre dans la barre (ou commencer à parler) : le compte à rebours **disparaît et ne revient pas**, la page reste ouverte. « On reprend ? » est maintenant **dans** la fenêtre (avant, il recouvrait la barre de saisie).
- [ ] **Une question après la fin de la leçon** : laisser la leçon aller au bout, puis écrire une question dans la barre « Pose une question… » (ou la dire) : réponse orale ; puis une question qui demande un tableau : la page annexe s'ouvre, « On reprend ? » à sa fin, puis retour au cahier, leçon finie.

## Après S13z — Programme dit, figures pleines (≈ 0,15 $)

_S13z n'a fait que ses points 1 à 3 : seuls ces essais ont du neuf. Le plan qui s'adapte (« à partir de Up »), le tableau annexe et les questions après la fin de la leçon viendront avec la suite de S13z._

- [ ] Lancer « un cours sur les CNN ». Le tuteur doit **dire les parties** pendant qu'elles s'écrivent (« On va voir six choses : … »), et non « six parties, je les écris dans la marge ».
- [ ] Dans la même leçon, regarder les figures : la grille de pixels a ses cases et quelques valeurs, la carte de caractéristiques a ses valeurs ou ses zones fortes, le pooling montre l'entrée 4 × 4 et la sortie 2 × 2. **Noter toute figure encore vide ou deux figures qui se ressemblent** (capture).
- [ ] Si la carte « Gribou n'a pas pu finir ce tableau » revient : copier la ligne `fil … failed (…)` du terminal de l'API (elle donne maintenant le type de l'erreur).
- [ ] Si une leçon « s'arrête et repart », ou si deux leçons partent pour une question : ouvrir l'onglet Réseau (F12) **avant** de lancer, et noter combien de `POST /api/generation/fil` il y a ; garder la console. Sans cela la cause reste introuvable (non reproduite en test).

## Après S13y — Le micro sans casque : enregistrement de 60 s, puis l'essai (≈ 0,15 $)

_Lancer l'API (`cd api; uv run python serve.py`) et le site (`cd web; npm run dev`), Chrome, **sans casque**, volume habituel._

- [ ] **Enregistrement de réglage (60 s)** : ouvrir une leçon avec `?dev=1` à la fin de l'adresse (ex. `http://localhost:3000/lecon/nouvelle?dev=1`), micro allumé. Quand le tuteur parle, cliquer **« Enregistrer 60 s »** (en haut, à côté de « Copier le journal »). Pendant la minute : ≈ 20 s sans parler, puis 2 ou 3 vraies questions, dont une qui reprend un mot du tuteur. À la fin, le navigateur télécharge `micro-AAAAMMJJ-HHMMSS.json` (le son du micro, les niveaux, ce que le tuteur a dit, ce que la reconnaissance a entendu, le journal `[barge]`).
- [ ] **Ranger le fichier** dans `docs\recette\micro-locales\` (dossier **ignoré par git** : il contient ta voix, il n'est jamais poussé). Rien n'est envoyé ailleurs.
- [ ] **Rejouer** : `cd web; npm run micro:rejeu -- ..\docs\recette\micro-locales\micro-AAAAMMJJ-HHMMSS.json` → une ligne par décision (voix détectée, écho écarté, attend, coupe), le bruit de fond, le seuil, et le niveau de l'écho du tuteur dans le micro. Ajouter `--audio` pour écrire le son à côté (à écouter : **entend-on le tuteur ?** Si oui, l'annulation d'écho ne suffit pas). Coller la sortie dans le chat : c'est sur elle que les seuils seront réglés.
- [ ] **Essai sans casque**, leçon en mode Interactif avec `?dev=1` :
  - 2 min sans parler : **aucune coupure** ;
  - « j'ai pas compris… (pause d'une demi-seconde) …pourquoi … » : **une seule réponse**, sur la phrase entière ;
  - 3 vraies questions, dont une qui reprend un mot que le tuteur vient de dire ;
  - une question « À toi » : répondre faux exprès, laisser le tuteur corriger : **il ne se prend pas pour toi** (rien n'est envoyé pendant sa correction) ;
  - si la coupure à la voix ne marche pas : **maintenir Espace** (ou appuyer longtemps sur 🎙️), parler, relâcher : la phrase part telle quelle ;
  - à la fin : **« Copier le journal »**, coller dans le chat.
- [ ] Si la reconnaissance n'entend plus rien du tout depuis S13y (elle écoute maintenant **notre** micro, avec annulation d'écho, quand Chrome l'accepte) : dans la console, `localStorage.setItem("griboard.micro.piste", "0")`, recharger, et le dire dans le chat.

## Après S13w — Essai sans casque : couper le tuteur (≈ 0,15 $)

- [ ] Ouvrir `http://localhost:3000/lecon/nouvelle?dev=1`, **sans casque**, console du navigateur ouverte (F12), lancer une leçon avec la voix.
- [ ] Laisser parler le tuteur **2 min sans rien dire** : aucune coupure, la barre reste vide.
- [ ] Tousser, puis dire « euh » : aucune coupure.
- [ ] Poser **3 vraies questions**, dont une longue avec une pause au milieu : chaque fois une seule réponse, dans l'ordre (silence, réaction, réponse, « C'est plus clair ? », « Je reprends… », la phrase coupée redite).
- [ ] Dire « je comprends pas » : « D'accord, autrement… » puis l'explication.
- [ ] Faire une objection (« mais non, c'est faux ») : « Voyons ça… » puis la réponse.
- [ ] Copier toutes les lignes `[barge]` de la console (`echo`, `wait`, `cut`, `cut answer`, `refused`) et les coller à Claude, avec `copy(JSON.stringify(window.__griboardFlow))` pour l'ordre et les délais de la suite.

## Après S13v — Essai sans casque, avec `?dev=1` (≈ 0,05 $)
- [ ] `docker compose up`, une leçon avec `?dev=1` à la fin de l'adresse, **sans casque**.
- [ ] Une question sur une formule déjà au tableau (« c'est quoi ce h ? ») : réponse à l'oral, la caméra va sur la formule, un cadre jaune autour, **aucune page annexe** ; la caméra revient sur la leçon à la fin.
- [ ] Relever en `?dev=1` les délais fin de parole → 1re voix (`speechToVoice`) et → réponse (`speechToFirstAnswer`, `speechToAnswer`).
- [ ] Une longue question avec une pause au milieu : **une seule réponse**, rien dit tant que tu parles.
- [ ] Une question tapée, la main levée (H), puis un clic sur « Détaille-moi ça » / « Plus simplement » / « Montre un exemple » / « Autrement » : une phrase en cache tout de suite (délai `clickToReaction` pour le clic, visé < 0,3 s).
- [ ] Dire à Claude si un appel « préparé » a fait une réponse à côté (journal de l'API : plusieurs interventions pour une même question).

## Après S13u — Essai sans casque (≈ 0,05 $)
- [ ] `docker compose up`, une leçon « Mon exercice » au lycée (Gribou pose les questions) puis une en licence (le tuteur les pose ; la case « Gribou pose les questions » reste modifiable).
- [ ] Sans casque, couper le tuteur 3 fois en parlant (pendant une étape, pendant une réponse) : il se tait dès tes premiers mots et reste muet tant que tu parles ; avec `?dev=1`, la console montre `[barge] cut`, `cut answer`, ou `echo` / `refused` si une parole n'a pas coupé (me copier ces lignes).
- [ ] « tu m'entends ? », une question sur un élément déjà au tableau, le démarrage, les réactions.
- [ ] La vitesse : le nouveau 1× (débit Speechify +15 %) sonne-t-il naturel ? Sinon, `debit_speechify = ""` dans `api/config/voix.toml`.
- [ ] « Fais-le au tableau » : tableau annexe, puis « On reprend ? » avec 5 s, « Attends » le garde ouvert.
- [ ] L'énoncé 19 (placement de pôles) : `det(sI − (A − BK))`, développement et identification écrits.

## Avant S01 — Fondations

- [x] Créer le dépôt GitHub privé `redouanend/griboard` (fait le 29/11/2026 ; docs de départ poussées par Claude).
- [x] Sur le PC Windows : Git, GitHub CLI connecté (`gh auth login`), Python 3.12 + `uv`, Node.js LTS, Docker Desktop, VS Code + Claude Code.
- [x] Cloner le dépôt, ouvrir le dossier dans VS Code, lancer Claude Code depuis la racine.

## Avant S08 — Vérifications juridiques (bloquantes)

- [x] **Âge minimal des fournisseurs** : les conditions de l'API Gemini exigent 18 ans et interdisent les services « susceptibles d'être utilisés par des moins de 18 ans ». **Décidé : Gemini utilisé quand même**, avec un modèle et une voix de repli testés et prêts.
- [x] Règles des autres fournisseurs pour les 15–17 ans : **pas vérifiées, décision de Redouane** (même choix que pour Gemini ; fournisseurs remplaçables par configuration).
- [ ] Conditions d'Anthropic, OpenAI et Google sur l'entraînement d'un autre modèle à partir de leurs sorties (distillation) : interdit pour un modèle concurrent ; ne rien faire sans avis juridique.

## Avant S08 — Appels à l'API Claude

- [x] Console Anthropic : un **workspace dédié** « griboard » et une clé API à lui (coûts séparés de Carrieretudes).
- [x] Fixer une **limite de dépense mensuelle** et une alerte (ex. 30 $ pendant la recette).
- [x] Mettre la clé dans `.env` en local (jamais dans le dépôt).

- [x] Un compte **OpenRouter** avec une limite de dépense, pour la comparaison de S08 ; activer la **rétention zéro des données (ZDR)** dans les réglages de confidentialité, et refuser l'entraînement sur nos requêtes.
- [x] Noter le **palier** du compte Anthropic et ses limites : relevé le 29/11/2026 (voir `docs/DECISIONS.md`, « Requêtes simultanées et capacité »).

## Avant S10 — Liens YouTube

- [x] Méthode choisie : lien envoyé à Gemini (voir `docs/DECISIONS.md`, « Formats d'entrée ») ; utilise la clé Gemini de S11, à créer avant S10.

## Avant S10 — Gemini (liens YouTube, puis voix en S11)

- [x] Google Cloud : projet `griboard` créé (29/11/2026), rattaché au compte de facturation « Mon compte de facturation », séparé de Carrieretudes.
- [x] **Passer ce compte de facturation en compte complet** (fait le 29/11/2026 : clé en « Niveau 1 », payant) (bannière « Changer » de la console) : il est encore en **essai sans frais**, et AI Studio affiche la clé en « Essai sans frais » au lieu du niveau payant. Les crédits d'essai restants sont gardés.
- [x] Clé API Gemini « griboard » créée dans AI Studio (projet `griboard`) ; budget « griboard » de 20 € par mois avec alertes à 50, 90 et 100 % (alertes seulement, aucun blocage).
- [x] Copier la clé Gemini (AI Studio › Clés API › icône Copier) dans `.env` : `GEMINI_API_KEY=`.

## Avant le bloc J — Comptes et paiement (S27–S30)

- [ ] **Connexion Google** : écran de consentement OAuth (nom, logo, liens vers CGU et confidentialité), client OAuth « Application web », adresses de redirection (local + production). Publier l'application (sinon limitée à 100 testeurs).
- [ ] **E-mails** : un service d'envoi (ex. Resend) avec le domaine vérifié (SPF, DKIM, DMARC) pour les mails de connexion et de paiement.
- [ ] **Stripe** : compte (ou compte de Carrieretudes si l'avenant le prévoit), mode test, produits 5 / 10 / 20 € par mois et recharges de crédits, clé et secret du webhook ; passage en live le jour J.
- [ ] Vérifier que l'activité de la micro-entreprise couvre ce service (code APE, franchise de TVA et seuils).

## Après S11d — Écouter les tuteurs, puis nouvelle mesure (≈ 0,30 $)

_Les 4 tuteurs : Léa (`speechify-lea`, voix `lea-agent`), Hugo (`speechify-baptiste`, `baptiste-agent`), Inès (`speechify-isabelle`), Samuel (`speechify-romain`, tuteur par défaut). Attribution proposée, à valider à l'oreille._

- [ ] Depuis `api/` (PowerShell), pré-générer les aperçus et les relances des 4 tuteurs dans le cache (≈ 0,07 $, 124 phrases ; une phrase déjà en cache est sautée ; arrêt avant de dépasser le plafond) :
  `uv run python -m app.scenario.cli voix relances --budget 0.10`
  (un seul tuteur : `--tuteur lea`.)
- [ ] Écouter les aperçus : dans `.env`, `TTS_PROVIDER=registre`, relancer l'API, ouvrir `http://localhost:3000/lecon/nouvelle`, cliquer ▶ sur chaque carte. Si un timbre ne convient pas (trop proche d'un autre), changer `voix` du tuteur dans `api/config/tuteurs.toml` (autres voix : `cli voix lister --fournisseur speechify`) puis relancer `voix relances`.
- [ ] Nouvelle mesure, texte + voix, 4 énoncés (≈ 0,25 $) :
  `uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --voix speechify-romain --budget 0.30 --sortie ..\docs\recette\comparaison-voix-s11d`
  → `SYNTHESE-FIL.md` : la colonne « visée (min) » donne la longueur choisie par le plan (`court` / `moyen` / `long`) ; comparer la durée dite à cette visée, et les reprises / escalades à la mesure du 02/12.
- [ ] Remettre `TTS_PROVIDER=fake` (et `LLM_PROVIDER=fake`) ensuite pour ne plus rien payer.

## Après S11f — Mesure de la longueur et du rythme (≈ 0,30 $)
- [ ] Dans `.env` : `LLM_PROVIDER=anthropic`, `TTS_PROVIDER=registre` (et les clés), `VOIX_PAUSE_S=0.6`, `VOIX_PAUSE_ETAPE_S=1.2` ; dans `api/` :
  `uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --voix speechify-romain --budget 0.35 --sortie ..\docs\recette\comparaison-voix-s11f`
  → `SYNTHESE-FIL.md` : comparer « mots dits » à « mots visés » (court 250–500, moyen 500–670, long 670–1 010) et la « durée dite » à la visée ; le coût par minute doit rester ≈ celui du 02/12.
- [ ] Réécouter une leçon au fil (`http://localhost:3000/lecon/nouvelle`) : pauses entre les temps et en fin d'étape, écriture plus posée, passage par le « Au programme » entre deux sections (« Étape suivante : … »), aperçu d'un tuteur qui met la leçon en pause.
- [ ] Remettre `TTS_PROVIDER=fake` et `LLM_PROVIDER=fake` ensuite.

## Après S11g — Tester la pause longue et le rechargement (aucune dépense en simulé)
- [ ] Lancer l'API et le site **sans le rechargement à chaud**, pour ne tester que le produit :
  ```powershell
  cd api; $env:LLM_PROVIDER="simule"; $env:TTS_PROVIDER="fake"; uv run python serve.py
  # autre terminal
  cd web; npm run build; npm run start
  ```
  (avec `npm run dev`, une modification d'un fichier de `web/` recharge la page : c'était la cause du « ça repart à 0 ».)
- [ ] **Pause longue** : ouvrir `http://localhost:3000/lecon/nouvelle`, lancer une leçon, mettre en pause pendant 10 min (onglet en arrière-plan compris), puis « Reprendre » : même étape, même tableau, et dans le terminal de l'API **aucun nouveau `POST /generation/fil`**.
- [ ] **Rechargement** : pendant la leçon, l'URL contient `session=…` ; appuyer sur F5 : la carte « Petite pause » → « Reprendre » repart à la même étape, sans nouveau `POST /generation/fil` (seulement `GET /generation/fil/<id>` et les voix).
- [ ] **Session expirée** : arrêter puis relancer l'API, recharger la page : message « Cette leçon n'est plus disponible : elle a expiré. », rien ne se relance.
- [ ] Avec la vraie voix (`TTS_PROVIDER=registre`), vérifier aussi le « Bonjour <prénom> ! » (champ « Ton prénom » du formulaire ou des réglages).

## Après S11g2 — Réécouter le démarrage au tableau (aucune dépense en simulé ; ≈ 0,01 $ par leçon avec la vraie voix)
- [ ] Lancer l'API et le site comme dans « Après S11g » (`npm run build; npm run start`), puis `http://localhost:3000/lecon/nouvelle`, remplir « Ton prénom », « Lancer la leçon » :
  - on est **tout de suite au tableau** (plus d'écran « Le tuteur prépare ta leçon… », sauf la place dans la file) ;
  - « Bonjour {prénom} ! », puis « Aujourd'hui, on voit … » pendant que le titre s'écrit, puis « Au programme … » pendant que la liste s'écrit dans la marge, puis l'étape 1, qui **reformule l'énoncé** (l'énoncé n'est plus lu) ;
  - le passage par le plan (coche, « Étape suivante : … ») entre deux sections.
- [ ] **Feutre** : il doit être nettement plus discret (¼ du volume d'avant) et baisser quand le tuteur parle ; réglages → curseur « Bruit du feutre » (0 = coupé).
- [ ] Avec la vraie voix (`TTS_PROVIDER=registre`, vraie clé), même parcours : dire si le silence entre « Bonjour » et « Aujourd'hui, on voit … » gêne (≈ 4 s en simulé).
- [ ] Mesure réelle du démarrage (≈ 0,30 $, optionnelle, avec la mesure « Après S11f ») : `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --voix speechify-romain --budget 0.35 --sortie ..\docs\recette\comparaison-voix-s11g2` puis lire la table « Démarrage (S11g2) » de `SYNTHESE-FIL.md` (en-tête, étape 1 prête, démarrage parlé, silence).

## Après S11h — Regarder le plein écran, pré-générer l'accueil (aucune dépense en simulé ; ≈ 0,01 $ pour les phrases d'accueil)

- [ ] Si l'API tourne avec un ancien `.env`, regarder sa 1re ligne au démarrage : un fournisseur mal écrit (`TTS_PROVIDER=register`…) y est signalé. Les tests Playwright n'utilisent plus le `.env` (fournisseurs simulés forcés).
- [ ] Ouvrir `http://localhost:3000/lecon/cone-cahier` sur l'ordinateur, puis en paysage sur le téléphone : le papier d'un bord à l'autre, les pilules (haut gauche, haut droite, Gribou en bas à gauche, ⏮ ▶ ⏭ en bas à droite), la barre de question qui flotte en bas au centre. Mettre en pause : la carte « Petite pause ». Après 4 s sans geste, les pilules pâlissent. Dire si le texte passe sous une pilule (captures : `docs/retours/S11h/`).
- [ ] Pré-générer les nouvelles phrases d'accueil (4 par tuteur, en cache une fois pour toutes) : `cd api; uv run python -m app.scenario.cli voix relances --budget 0.05`
- [ ] Avec la vraie voix, une leçon au fil : « Bonjour {prénom} ! », puis « Installe-toi, je prépare le tableau… » (ou une autre variante) ; dire si le silence avant « Aujourd'hui, on voit … » gêne encore (≈ 1 s en simulé).

## Après S09 — Mesurer la lecture d'une photo / d'un PDF (≈ 0,10 $ au plus)

- [ ] Mettre à jour les dépendances de l'API (lecture des PDF et des photos HEIC) : `cd api; uv sync`
- [ ] Mettre tes photos d'exercices (téléphone, captures) dans `docs/recette/entrees-locales/` (dossier ignoré par git : jamais poussé). Une photo nette, une floue ou de travers, une écriture à la main, une page avec un schéma.
- [ ] Mesure de la lecture seule (vraie API, Haiku puis Sonnet si doute ; budget 0,10 $) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.10 --fichier ../docs/recette/entrees-locales/td1-exercice-6.pdf,../docs/recette/entrees-locales/td1-exercice-7.pdf,../docs/recette/entrees-locales/td1-exercices-6-et-7.pdf,../docs/recette/entrees-locales/notion-error-analysis.pdf`
  - puis tes photos : `uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.05 --fichier ../docs/recette/entrees-locales/photo1.jpg,../docs/recette/entrees-locales/photo2.heic`
  - le PDF de 24 pages avec ses pages : `uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.02 --fichier ../docs/recette/entrees-locales/td1-complet-24-pages.pdf --pages 5-8`
  - Le tableau s'affiche (pages, images, jetons, coût, escalade) ; les énoncés lus sont dans `docs/recette/entrees-locales/lectures/` (un JSON par fichier et modèle) : vérifier qu'ils sont recopiés fidèlement (formules, indices, unités) et que `td1-exercices-6-et-7.pdf` donne **deux** exercices. Ajouter `--sans-escalade` pour voir Haiku seul.
- [ ] Dans le navigateur (`LLM_PROVIDER=registre` dans `.env`) : `http://localhost:3000/lecon/nouvelle`, « Photo / PDF » (ou glisser le fichier), « Lancer la leçon » : le tuteur dit bonjour pendant la lecture, puis l'étape 1 reformule l'énoncé lu ; le bouton « 📄 Ton document » montre la vignette. Avec `td1-exercices-6-et-7.pdf` : la carte « J'ai trouvé 2 exercices ». Sur le téléphone : « Prendre une photo » ouvre l'appareil photo.

## Après S09b — Mesurer de nouveau la lecture, pour comparer (≈ 0,05 $ au plus)

- [ ] Même commande qu'« Après S09 », dans un nouveau dossier de sortie (dossier ignoré par git) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.05 --sortie ../docs/recette/entrees-locales/lectures-s09b --fichier ../docs/recette/entrees-locales/td1-exercice-6.pdf,../docs/recette/entrees-locales/td1-exercice-7.pdf,../docs/recette/entrees-locales/td1-exercices-6-et-7.pdf,../docs/recette/entrees-locales/notion-error-analysis.pdf`
  - Comparer avec la mesure du 02/12/2026 (branche `lectures-s09`) : la colonne « Lecture » dit s'il y a eu une reprise Haiku, une escalade (attendu : **aucune** pour `td1-exercice-7.pdf` et `notion-error-analysis.pdf`), le secours en texte brut et la couverture (attendu : ≥ 95 %).
  - Dans les JSON : `notion-error-analysis` garde **tout** le texte (biais-variance des pages 1–2 compris, `reading.text` ≈ 8 600 caractères) ; `td1-exercice-6` a sa correction (pages 2–4) dans `exercises[0].correction`, pas dans `statement`.
- [ ] Dans le navigateur, « Une notion » + `notion-error-analysis.pdf` : pas de carte de choix, la leçon explique la notion en s'appuyant sur le document.

## Après S09c — Exercices, cours et correction distingués (≈ 0,05 $ au plus)

- [ ] Même commande, dans un nouveau dossier de sortie (ignoré par git) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.05 --sortie ../docs/recette/entrees-locales/lectures-s09c --fichier ../docs/recette/entrees-locales/td1-exercice-6.pdf,../docs/recette/entrees-locales/td1-exercice-7.pdf,../docs/recette/entrees-locales/td1-exercices-6-et-7.pdf,../docs/recette/entrees-locales/notion-error-analysis.pdf`
  - Attendu : **1, 1 et 2** exercices pour `td1-exercice-6`, `td1-exercice-7`, `td1-exercices-6-et-7` (les diapositives « Binary classification with MLE » ne sont plus des exercices) ; dans les JSON, ces diapositives sont dans `reading.course` ; couverture ≥ 95 % ; aucune escalade.
- [ ] Dans le navigateur, « Mon exercice » + `td1-exercices-6-et-7.pdf` : la carte « J'ai trouvé 2 exercices » ; la leçon reprend les notations du cours (σ, $h_\theta$, NLL) sans le recopier.

## Après S10 — Word, slides, pages web et YouTube (≈ 0,15 $ au plus)

- [x] ~~Clé YouTube Data API~~ : **abandonnée** (décision du 02/12/2026). Avec le forfait de 5 min par vidéo (S10b), la durée ne sert plus au décompte ; sans clé, elle vient de la page publique et peut manquer (alors la 1re heure est lue).

Les fichiers et les liens sont de ton choix ; mets les fichiers dans `docs/recette/entrees-locales/` (ignoré par git). Les lectures vont dans un dossier ignoré.
- [ ] Un Word et des diapositives :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.05 --sortie ../docs/recette/entrees-locales/lectures-s10 --fichier ../docs/recette/entrees/physique-chute-libre-projectile.docx,../docs/recette/entrees/economie-elasticite-prix.pptx`
  - (fichiers de test faits par Claude le 02/12/2026 : Word de physique avec 2 exercices + correction de l'exercice 1 ; PowerPoint d'économie avec 2 exercices + correction de l'exercice 1)
  - Attendu : **2 exercices** dans chaque fichier, la correction de l'exercice 1 rangée en `correction` ; formules Word en `$…$` (une formule non convertie est marquée « [formule] ») ; dans les diapositives, les notes présentes, les petites images (logos) absentes ; couverture ≥ 95 %.
- [ ] Une page web de cours (ex. une page Wikipédia ou un cours en ligne) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.03 --sortie ../docs/recette/entrees-locales/lectures-s10 --lien https://LA-PAGE`
  - Attendu : le texte principal sans menus ni pied de page ; les formules en LaTeX (regarder le JSON) ; aucune escalade.
- [ ] Une vidéo YouTube publique de 10 à 20 min (un cours avec au moins un exercice) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.08 --sortie ../docs/recette/entrees-locales/lectures-s10 --lien https://www.youtube.com/watch?v=ID`
  - Attendu : ligne `lecture:video` ≈ 0,02–0,04 $ (estimation : ≈ 36 jetons par seconde à 0,15 image/s en basse résolution) ; « 5 min comptées » (forfait S10b, quelle que soit la durée) ; le résumé (dans le JSON) a les minutes `[MM:SS]`, les formules et l'exercice. Relancer la même commande : « (cache) », coût vidéo 0.
  - Si Gemini refuse le lien (erreur 400) : le noter ; c'est le secours « colle la transcription » qui prend le relais.
- [ ] **S10b** — un lien vers un **PDF** public (un TD en ligne) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.03 --sortie ../docs/recette/entrees-locales/lectures-s10 --lien https://…/TD.pdf`
  - Attendu : la note « document » ; les exercices du PDF comme pour un fichier envoyé ; 0 min comptée.
- [ ] **S10b** — un lien vers un **.mp4 public** de 5 à 15 min (un cours filmé, pas une page qui contient la vidéo) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.08 --sortie ../docs/recette/entrees-locales/lectures-s10 --lien https://…/cours.mp4`
  - Attendu : la note « video MM:SS, 5 min comptées » ; ligne `lecture:video` de l'ordre de la vidéo YouTube ; relancer : « (cache) », 0 min. Vérifier dans Google AI Studio (Files) qu'il **ne reste aucun fichier** après la lecture.
  - Si Gemini refuse l'envoi ou la forme `fileData` + `mimeType` : noter l'erreur (le message « Je n'ai pas pu regarder cette vidéo » s'affiche à l'élève).
- [ ] Dans le navigateur (`/lecon/nouvelle`) : bouton « Fichier » avec un .docx ; champ « Lien » avec la vidéo : « Cette vidéo comptera 5 min de ton temps » avant de lancer ; avec le lien du PDF : « 📄 Document : … » et rien sur le temps ; pendant la leçon, « 🎬 Ta vidéo » donne le titre et le lien.

## Après S10c — Relancer les lectures qui ont échoué (≈ 0,05 $ au plus)

Les quatre commandes de la mesure « Après S10 » qui ont échoué, dans un nouveau dossier `lectures-s10c`. Chaque JSON a maintenant, pour chaque appel, la **réponse brute** du modèle (`calls[].raw`) : si un résultat surprend, envoie le JSON, il se diagnostique sans relancer.
- [ ] Les diapositives :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.01 --sortie ../docs/recette/entrees-locales/lectures-s10c --fichier ../docs/recette/entrees/economie-elasticite-prix.pptx`
  - Attendu : **2 exercices** (le cinéma, la fonction de demande), la correction de l'exercice 1 dans `correction`, couverture ≥ 95 % ; `fallback` vide (ou `"partiel"` avec encore 2 exercices).
- [ ] La page Wikipédia :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.01 --sortie ../docs/recette/entrees-locales/lectures-s10c --lien "https://fr.wikipedia.org/wiki/%C3%89lasticit%C3%A9-prix_de_la_demande"`
  - Attendu : la page **lue** (plus de 403) ; 0 exercice si la page n'en contient pas (tout dans `course`).
- [ ] Le PDF de maths-et-tiques :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.02 --sortie ../docs/recette/entrees-locales/lectures-s10c --lien https://www.maths-et-tiques.fr/telech/22DeriOO2.pdf`
  - Attendu : **plusieurs exercices** (pas 1), les « Méthode » rangées en cours ; les pages **ne partent plus toutes en image** (colonne Images ; une page avec un vrai graphique peut encore y aller) ; pas de réponse coupée (`stop_reason`) ou, sinon, une reprise « coupée » qui aboutit.
- [ ] Le film du MIT (même lien qu'à la mesure S10, `…/films/aifilms/digitalFilms/4mp4/32-mathlab.mp4`) :
  - `cd api; uv run python -m app.scenario.cli comparer --modeles haiku --budget 0.01 --sortie ../docs/recette/entrees-locales/lectures-s10c --lien "LIEN-DU-MP4"` (remplacer `LIEN-DU-MP4` par le lien du film)
  - Attendu : « (cache) » pour le résumé (déjà fait en S10 : coût vidéo 0 ; le résumé en cache a été écrit avec l'ancien prompt vidéo, la lecture suit le nouveau prompt de lecture) et **0 ex.** dans le tableau.
- [ ] Dans le navigateur (`/lecon/nouvelle`, « Mon exercice ») avec le .mp4 ou un PDF de cours sans exercice : pas de carte de choix ; au tableau, « Je n'ai pas trouvé d'exercice dans ton document : je t'explique sa notion. Aujourd'hui, on voit … ».

## Après S12 — Répondre au tuteur : essai dans le navigateur et mesure courte (≈ 0,10 $)

Rien à payer pour le micro dans Chrome (reconnaissance du navigateur, gratuite). Le secours (Firefox) est simulé par défaut (`STT_PROVIDER=fake`) : pour l'essayer en vrai, voir la dernière case.
- [ ] Lancer l'API et le web avec la vraie voix et le vrai modèle (`LLM_PROVIDER=registre`, `TTS_PROVIDER=registre`), puis dans **Chrome**, `/lecon/nouvelle`, « Mon exercice », **Je participe** (choix sous « Déroulé » ; « Arrêts » a disparu) :
  - à une question, une réponse **écrite juste** (une phrase) : « Je regarde ta réponse… », puis une relance courte dite, et la leçon continue seule ;
  - une réponse **« presque »** (par exemple la bonne valeur avec une mauvaise unité) : ce qui manque s'affiche en rouge, l'encadré reste ouvert ; réessayer une fois ;
  - une réponse **fausse deux fois** : un indice la 1re fois, la solution la 2e ;
  - une réponse **au micro** (🎤 dans la barre) : le texte s'écrit pendant que tu parles, puis part seul après ≈ 1,5 s de silence (réglage « Micro : envoyer après un court silence ») ; refuser la permission une fois : message clair, la barre texte reste ;
  - une **main levée** (✋ « Lever la main » dans la pilule du bas, ou la touche **H**) : le tuteur finit sa phrase (3 s au plus), la barre s'ouvre micro prêt ; dire une question : réponse orale courte, puis la leçon reprend (sans rien dire pendant 20 s : elle reprend aussi).
- [ ] La même leçon en **J'écoute** : le tuteur ne s'arrête pas aux questions (la solution suit l'encadré « À toi ») ; la main levée marche pareil.
- [ ] Noter : délai entre « Envoyer » et le début de la relance (visé < 2 s), justesse des verdicts, ton des relances. Coût : `GET /api/generation/fil/{id}/cout` (lignes `echanges` du journal, `exchanges`).
- [ ] Mesure courte des jugements (≈ 0,10 $ ; l'élève simulé répond en phrase : la réponse attendue à la 1re question, une phrase fausse à la 2e) :
  `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --budget 0.12 --sortie ..\docs\recette\comparaison-s12`
  puis lire la table « Jugements (S12) » de `SYNTHESE-FIL.md` : jugements, par le modèle, $ jugements (visé ≈ 0,0005 $ chacun), délai moyen et max (visé < 2 s sans la voix), verdicts.
- [ ] Facultatif, le secours du micro en vrai (Firefox) : créer une clé sur https://console.mistral.ai (Voxtral Mini Transcribe 3, 0,0035 $ par minute de parole ; les conditions commerciales de Mistral disent qu'elles n'entraînent pas leurs modèles sur nos données sauf accord, à vérifier dans la console : réglage d'entraînement / conservation), la mettre dans `.env` (`MISTRAL_API_KEY=…`, `STT_PROVIDER=mistral`), puis répondre au micro dans **Firefox** (cliquer 🎤, parler, recliquer 🎤).

## Après S12b — La voix de Gribou, puis une leçon où Gribou pose les questions (≈ 0,03 $)

Speechify n'a pas de voix « enfant » en français (ni âge ni étiquette dans sa liste) : les 6 candidates sont des voix françaises montées en hauteur (SSML `prosody pitch`, appliqué par Simba 3.5, balises non facturées). Voix choisie par Redouane le 03/12/2026 : `gribou-isabelle-25`.
- [ ] Vérifier que la voix `augustin-agent` existe (gratuit) : `cd api; uv run python -m app.scenario.cli voix lister --fournisseur speechify` (sinon, retirer `[voix.gribou-augustin-50]` de `api/config/voix.toml`).
- [ ] Générer les échantillons (6 voix × 4 phrases, ≈ 0,016 $) : `cd api; uv run python -m app.scenario.cli voix gribou --budget 0.05`
- [ ] Écouter `/dev/voix`, série **« gribou »**, à l'aveugle : noter chaque voix (enfantine sans être agaçante, distincte des 4 tuteurs, compréhensible), puis « Révéler ».
- [ ] Mettre la voix choisie dans `api/config/tuteurs.toml` (`[gribou] voix = "gribou-…"`) ou dans `.env` (`GRIBOU_VOIX=gribou-…`). Pour une hauteur entre deux candidates : copier une entrée `[voix.gribou-…]` de `voix.toml` et changer `hauteur` (de `-83%` à `+100%`).
- [ ] Pré-générer les phrases de Gribou (12 entrées + 24 réactions, ≈ 0,015 $ ; une phrase déjà en cache est sautée) : `cd api; uv run python -m app.scenario.cli voix relances --tuteur gribou --budget 0.03`
- [ ] Dans **Chrome**, `/lecon/nouvelle`, « Mon exercice », **Je participe**, réglage **« Gribou pose les questions (Interactif) »** coché (par défaut) : à chaque « À toi », Gribou (en bas à gauche) grandit, sautille, une bulle « ? », dit une phrase d'entrée puis la question (sous-titre marqué « Gribou » en turquoise) ; répondre juste (Gribou content : « Trop fort ! »), presque, faux (Gribou perplexe), puis le tuteur reprend (ce qui manque, indice, solution) dans **sa** voix. Changer de tuteur : la voix de Gribou ne change pas.
- [ ] Décocher le réglage : le tuteur pose les questions comme après S12 ; en **J'écoute**, rien ne change. Noter le délai avant la question de Gribou (la question est synthétisée pendant la phrase d'entrée).

## Après S13 — L'élève coupe le tuteur : essai dans Chrome avec et sans casque, puis mesure courte (≈ 0,10 $)

- [ ] Pré-générer la phrase d'attente « Je te montre au tableau… » des 4 tuteurs (12 phrases, < 0,01 $ ; une phrase déjà en cache est sautée) : `cd api; uv run python -m app.scenario.cli voix relances --budget 0.02`
- [ ] Dans **Chrome**, `/lecon/nouvelle`, « Mon exercice », voix activée. Au lancement, la phrase « Tu peux me couper en parlant à tout moment… » s'affiche puis Chrome demande le micro : **accepter**.
- [ ] **Avec casque** puis **sans casque** (haut-parleurs), à chaque fois :
  - [ ] **Couper en parlant** pendant que le tuteur parle : il finit sa phrase (≤ 2 s, voix baissée de moitié pendant que tu parles) ou s'arrête à une virgule, sinon sa voix s'éteint en ≈ 0,15 s ; ce que tu as dit pendant ce temps est bien dans la barre (noter si le **début** de ta phrase manque).
  - [ ] **Fausse alerte** : tousser ou taper sur la table ; la leçon doit continuer (rien d'entendu en 2 s). Sans casque : le tuteur ne doit **pas** se couper lui-même (écho) ; noter combien de fois il le fait sur une étape.
  - [ ] **Couper le micro** (🎙️ dans la pilule du bas, barré quand coupé) : parler ne coupe plus ; recharger la page : le réglage est gardé.
  - [ ] **Question à l'oral pendant l'écriture** au tableau : l'écriture en cours se termine, le feutre s'arrête.
  - [ ] **Question qui demande un calcul** (« Tu peux me montrer comment on calcule le volume ? ») : réponse « Je te montre… », phrase d'attente en cache, puis une mini-étape « Ta question » au tableau **à la fin de l'étape en cours**, puis la suite.
  - [ ] **Question hors sujet** (« Tu as vu le match hier ? ») : « Bonne question, mais restons sur… », la leçon reprend.
  - [ ] Taper une lettre au clavier pendant que le tuteur parle : il finit sa phrase, la barre s'ouvre avec la lettre.
  - [ ] Changer **Interactif → Exposé** en pleine étape : la question suivante de l'étape n'arrête plus ; changer de **tuteur** : « Nouvelle voix à la prochaine étape. »
- [ ] Refuser le micro (icône du cadenas → Micro → Bloquer, recharger) : l'écoute continue est coupée (🎙️ barré), ✋, 🎤 et la barre marchent toujours.
- [ ] Mesure courte (≈ 0,10 $, Haiku) : `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02 --budget 0.15 --sortie ..\docs\recette\comparaison-s13` puis lire la table **« Interventions (S13) »** de `SYNTHESE-FIL.md` (énoncé 1 : hors sujet → `recentrer` ; énoncé 2 : calcul → `tableau` ; délai < 2–3 s ; suite `garder`).

## Mise en ligne du 15/12 (fait avec Claude)
- [x] **Site en ligne** : https://griboard.fr (images `sha-b39d83f`, déploiement GitHub « deploy » vert le 15/12 à 22 h 05).
- [x] **Accès** : utilisateur `deploy` du VPS (raccourci SSH `carrieretudes-vps`), clé dédiée `~/.ssh/griboard_deploy` pour GitHub ; secrets `VPS_HOST`, `VPS_USER=deploy`, `VPS_SSH_KEY`, `VPS_KNOWN_HOSTS` de l'environnement `production`.
- [x] **Caddy** : celui de Carrieretudes (Docker). Branché sans toucher à ses fichiers suivis : `~/carrieretudes/docker-compose.override.yml` et `/srv/griboard/caddy/{Caddyfile,griboard.caddy}` (copies de `deploiement/caddy/carrieretudes/`). Revenir en arrière : renommer l'override puis `docker compose up -d caddy` dans `~/carrieretudes`.
- [x] **`.env` de production** : `/srv/griboard/.env`, fabriqué par `deploiement/scripts/prod-env.ps1` (ports sur `GRIBOARD_BIND=172.17.0.1`).
- [x] **Stripe (test)** : destination `griboard-prod-test` vers `https://griboard.fr/api/stripe/webhook`, 6 événements.
- [x] **Voix (15/12, 22 h 50)** : `VOIX_TUTEURS=inworld` sur le VPS (Léa → Mercedes, Inès → Matilde, Inworld TTS-2 Flash) tant que Speechify est à sec ; phrases fixes régénérées (0,107 $). **Le 1er janvier** : retirer la ligne de `/srv/griboard/.env`, recréer l'API, puis `voix relances --tuteur lea` et `--tuteur ines`.
- [x] **Google Search Console** (16/12, 9 h) : domaine `griboard.fr` validé par un TXT DNS chez OVH (`google-site-verification=…`, **ne pas supprimer**) ; `https://griboard.fr/sitemap.xml` envoyé (6 pages) ; indexation de l'accueil demandée. Apparition dans Google : quelques jours à 2 semaines.
- [x] **Mentions légales** (16/12) : « Montopellier » corrigé en « Montpellier » dans `LEGAL_ADRESSE` (serveur et PC).
- [ ] **Micro hors Chrome** : `STT_PROVIDER=mistral` dans `/srv/griboard/.env` (aujourd'hui `fake`), puis `cd /srv/griboard; docker compose -f docker-compose.prod.yml up -d --force-recreate api`.
- [ ] **Voix en cache** : copier `api/voix-cache` (DEPLOIEMENT §7.5, avec `carrieretudes-vps` à la place de `ubuntu@…`).
- [ ] **Sauvegarde quotidienne** : demande `sudo` (mot de passe de `deploy`) pour installer la minuterie systemd (DEPLOIEMENT §7.4).
- [x] **Google** (15/12, 22 h 10) : application **publiée** (« En production »), Branding rempli (accueil, `/confidentialite`, `/cgu`, domaine `griboard.fr`), **sans logo** (un logo demanderait la validation Google). Tout compte Google peut se connecter.

## Avant la bêta (13/12 5 h)
- [ ] **Mistral** (console.mistral.ai) : moyen de paiement et crédit (la clé a répondu 402 le 12/12), `MISTRAL_API_KEY` dans le `.env` (jamais dans le chat) et `STT_PROVIDER=mistral` : micro de Firefox, Brave et Safari.
- [ ] Essai réel complet : `git pull`, `cd api; uv run python -m app.scenario.cli voix relances --budget 0.05`, `INTERVENTION_MODE=parole` dans `.env`, relancer API et site, puis « prêt » dans le chat.

## Avant la mise en ligne — bloc L (S33–S35)

- [ ] **Voix payantes remises** : vider `VOIX_TUTEURS` (et `GRIBOU_VOIX`) dans le `.env` du VPS, recharger le crédit Speechify, puis `uv run python -m app.scenario.cli voix relances --budget 0.30` et `voix normaliser`. (Le 11/12, crédit Speechify épuisé : voix gratuite `pocket-estelle` en attendant.)

- [ ] **Speechify** : avant le lancement, choisir la formule payante (Pro ou Scale : 12 ou 10 $ par million de caractères, à comparer avec leur prix mensuel fixe) ; vérifier que la formule gratuite n'interdit pas l'usage commercial ; demander un tarif de volume.
- [x] **Nom du produit** choisi : **Griboard** (mascotte Gribou).
- [ ] **Nom de domaine** acheté (griboard.ai, et si possible .fr / .app en redirection).
- [ ] **Adresse de contact du robot de lecture** (S10c) : `WEB_USER_AGENT` dans le `.env` de production, avec la vraie adresse (l'adresse par défaut `contact@griboard.ai` est provisoire) ; Wikimedia refuse un User-Agent sans moyen de contact.
- [ ] Vérifier que « Griboard » est libre à l'INPI (classes éducation et logiciel) ; dépôt de marque si on le garde.
- [ ] **Serveur** : VPS (dédié ou celui de Carrieretudes), DNS du domaine pointé dessus, accès SSH pour le déploiement.
- [ ] **Textes juridiques** relus par un juriste : CGU, CGV, politique de confidentialité, mentions légales.
- [ ] **Micro et mineurs** (décision après S12) : reconnaissance vocale locale du navigateur (`processLocally`) quand elle existe, sinon secours Voxtral (UE) ; vérifier dans la console Mistral le réglage d'entraînement / conservation ; l'écrire dans la politique de confidentialité.
- [ ] **RGPD** : registre des traitements, sous-traitants listés (Anthropic, Google, Stripe, hébergeur, e-mails) et leurs contrats de traitement (DPA).
- [ ] **Médiateur de la consommation** : celui de Carrieretudes étendu à ce site, ou un nouveau (obligatoire pour vendre à des particuliers en France).
- [ ] Suivi des erreurs (ex. Sentry) et sauvegardes de la base.
- [x] ~~Speechify : demander les limites au support~~ : **publiées** dans leur doc (relevé du 03/12/2026, voir `docs/DECISIONS.md`, « Capacité de la voix ») ; rien à demander.
- [ ] **Capacité** : monter le palier Anthropic (il dépend des achats de crédits cumulés) et demander à Google les hausses de quota Gemini (modèle et voix) au niveau visé par le test de charge ; vérifier les limites d'OpenRouter ; prévoir un VPS assez gros (et Redis).
- [ ] Google Search Console pour le référencement.

- [ ] **Brevets** (2 min) : chercher « ThetaWave » et « ahaboard » sur https://worldwide.espacenet.com/patent/search?q=thetawave et https://patents.google.com/?assignee=thetawave (sites non lisibles par Claude). Un dépôt récent n'est publié qu'environ 18 mois après : refaire la recherche avant le lancement et le signaler à l'avocat.
- [ ] **Avocat** : relire l'interface (libellés reformulés en S14), les CGU, et vérifier marque (« Griboard » vs « ahaboard » à l'INPI et à l'EUIPO) et parasitisme.

## Après B0g — Retours de l'essai du 10/12, comptes inactifs, sauvegardes hors du VPS (0 $ ; ≈ 0,31 $ pour la mesure du banc, facultative)
- [ ] **Base** : `cd api; uv run alembic upgrade head` (migration **`0011`** : âge facultatif, prénom demandé une fois, avertissement des comptes inactifs, durée normale des étapes affichées et attente sans action par leçon). Après `0010` de B0f.
- [ ] **Copie des sauvegardes hors du VPS** (`docs/DEPLOIEMENT.md`, « Sauvegardes ») : créer un conteneur **OVH Object Storage S3** (hors de Londres, ex. `GRA`) et un utilisateur S3 ; sur le VPS, la phrase secrète `/srv/griboard/sauvegarde.cle` (**à recopier dans ton gestionnaire de mots de passe**) et le fichier `/srv/griboard/sauvegarde.env` avec `SAUVEGARDE_S3_BUCKET`, `SAUVEGARDE_S3_ENDPOINT`, `SAUVEGARDE_S3_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `SAUVEGARDE_CLE_FICHIER`, `SAUVEGARDE_S3_JOURS` (30) ; installer `griboard-alerte@.service` et les nouvelles unités, puis un essai `sudo systemctl start griboard-sauvegarde` et `sudo systemctl start griboard-alerte@essai.service` (e-mail reçu).
- [ ] **`.env`** (facultatif, valeurs par défaut correctes) : `LIENS_PAR_HEURE` (30), `ESSAIS_PAR_JOUR` (200), `INACTIFS_JOURS` (1095), `INACTIFS_PREAVIS_JOURS` (30).
- [ ] **Essai** (0 $ avec le modèle simulé, ≈ 0,10 $ avec le vrai) : première connexion (fenêtre « Ton prénom »), « Je crois avoir compris » et une réponse « 5 » ne sont plus épinglées, se déconnecter (pilule « 30 min offertes… »), un tableau fini rouvert depuis Mes tableaux (« Reprendre » / « Revoir depuis le début »), le mode pas à pas (flèche « Suivant », Espace, →), « explique plutôt le boosting » en pleine leçon (titre changé, aussi dans Mes tableaux).
- [ ] **Mesure du banc** (facultative, ≈ 0,31 $ Haiku) : `cd api; uv run python -m app.scenario.cli eval interruptions --tuteur haiku --budget 0.40 --etiquette apres-b0g` (87 cas, dont `action_012`).

## Après B0f — Corrections bloquantes de la revue B0 (0 $)
- [ ] **Base** : `cd api; uv run alembic upgrade head` (migration `0010` : minutes servies et débitées par leçon, échec de paiement du renouvellement).
- [ ] **`.env` de production** : ajouter **`ENV=production`** (DEPLOIEMENT §4) ; sans les vrais fournisseurs (`GOOGLE_OAUTH_PROVIDER=google`, `STRIPE_PROVIDER=stripe`, `EMAIL_PROVIDER=resend`), l'API refuse de démarrer. Facultatif : `TEMPS_DEPART_MIN` (1 par défaut), `DELAI_GRACE_H` (24).
- [ ] **Déployer** toujours avec `sha-<7>` : `main` est refusé par le workflow `deploy`.
- [ ] **Essai Stripe** (CLI, mode test) : un remboursement, même partiel, résilie l'abonnement tout de suite (plus de minutes) ; ouvrir deux Checkout de suite : le premier est fermé ; un abonnement déjà en cours chez Stripe (même en échec de paiement) refuse un nouvel achat.

## Après B0d — Mise en ligne sur le VPS (0 $ ; pas à pas : `docs/DEPLOIEMENT.md`)
Rien n'a été déployé par B0d (pas d'accès SSH dans la session) : tout est prêt et testé (CI « images » : pile de production, Caddy, sauvegarde, retour arrière). Dans l'ordre :
- [ ] **Accès SSH** au VPS depuis ton PC (`ssh ubuntu@57.129.171.83`), puis utilisateur `griboard-deploy`, dossier `/srv/griboard`, clé SSH dédiée (DEPLOIEMENT §3).
- [x] **DNS** (fait par Claude le 10/12) : A `griboard.fr` et `www` → `57.129.171.83` ; AAAA seulement si l'IPv6 du VPS est configurée ; ne pas toucher aux enregistrements Resend ni aux MX (§2).
- [ ] **`.env` de production** dans `/srv/griboard/.env` (droits 600), d'après ton `.env` local + la liste du §4 (`POSTGRES_PASSWORD`, `PUBLIC_URL=https://griboard.fr`, fournisseurs réels, `ADMIN_EMAILS`, `ALERTE_*`).
- [ ] **Secrets GitHub** de l'environnement `production` : `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`, `VPS_KNOWN_HOSTS` (empreinte vérifiée) (§5).
- [ ] **Caddy** : ajouter le bloc `griboard.caddy` au Caddy de Carrieretudes (`import`, `caddy validate`, `systemctl reload caddy`), vérifier que Carrieretudes répond toujours (§6 ; cas D = autre serveur web : s'arrêter et le dire).
- [ ] **Premier déploiement** : B0d fusionnée, workflow « images » vert sur `main`, puis `gh workflow run deploy -f version=sha-<7>` (§7) ; minuterie de sauvegarde installée ; cache des voix copié.
- [ ] **Google** (console, client « Griboard ») : origine `https://griboard.fr` et adresse de retour **`https://griboard.fr/api/auth/google/callback`** (garder celle de localhost).
- [ ] **Stripe** (mode test) : point de terminaison **`https://griboard.fr/api/stripe/webhook`** avec les 5 événements (« Après B0c »), son secret dans `STRIPE_WEBHOOK_SECRET` du `.env` du VPS, « Envoyer un événement test » → 200.
- [ ] **Vérifications** (§8) : site en HTTPS, `www` redirigé, en-têtes de sécurité, `/api/health`, connexion Google, lien par e-mail, `/admin`.
- [ ] **De temps en temps** : rapatrier une sauvegarde hebdomadaire sur ton PC (elles sont sur le disque du VPS).
## Après B0h — `/admin` complète, portail simulé, grille au même endroit (0 $)
- [ ] **Base** : `cd api; uv run alembic upgrade head` (migration `0012` : table `payments` des paiements et remboursements, colonne `cancel_at_period_end` ; à faire aussi sur le VPS au déploiement, `deploie.sh` le fait).
- [ ] **`.env`** (facultatif, voir `.env.example`) : `ADMIN_EUR_PAR_USD`, `ADMIN_COTISATIONS`, `ADMIN_STRIPE_POURCENT`, `ADMIN_STRIPE_FIXE_CENTS` (calcul de la marge) ; `GRILLE` seulement pour changer un prix sans toucher au code.
- [ ] **Stripe** (mode test) : ajouter l'événement **`customer.subscription.updated`** au point de terminaison du webhook (résiliation prévue et réactivation depuis le portail) ; la commande `stripe listen` plus bas l’inclut maintenant.
- [ ] **Essai** (`STRIPE_PROVIDER=fake`) : « Passer à Major » montre la grille révisée ; Compte → « Gérer mon abonnement » ouvre le portail **simulé** (annuler à la fin de la période, renouveler, factures) ; `/admin` montre l'élève, son offre et « résiliation prévue ».
- [ ] **Coût de `/admin` sous-estimé** (constat du 10/12, leçon `025818175297` : 0,0825 $ sur `/cout`, ≈ 0,046 $ sur `/admin`) : corrigé en B0h (voir ETAT). Pour confirmer la cause sur la machine de l'essai : chercher dans le journal de l'API la ligne « database unreachable (…): set aside for 120 s » ou « database write refused » autour de cette leçon. Les leçons passées ne sont pas rattrapées (leurs lignes manquantes sont perdues).
- [ ] Les **paiements d'avant B0h** ne sont pas dans `payments` (le chiffre d'affaires de `/admin` commence à la migration `0012`) : en mode test, sans importance.

## Après C1 — Corrections de la revue de nuit (0 $)
- [ ] **Base** : `cd api; uv run alembic upgrade head` (migration `0014` : `debited = minutes` pour les leçons d'avant B0f).
- [ ] **`.env`** : `LIENS_PAR_HEURE=0` et `ESSAIS_PAR_JOUR=0` (ou retirer les lignes : 0 par défaut), `ESSAIS_PAR_IP_JOUR=10`, `ETAPE_SANS_VOIX_MAX_S=120` (valeurs par défaut, à changer si besoin).
- [ ] Mode `stripe` : au démarrage de l'API, lire le journal : « Stripe prices agree with the grid » ; sinon une ligne `Stripe price of … differs from the grid` par offre (cette offre est refusée au paiement tant que le prix Stripe ou sa métadonnée `minutes` n'est pas corrigé).

## Grille révisée du 10/12 (Stripe, mode test) — remplacée par la grille à trois offres ci-dessous

## Grille à trois offres du 10/12 (Stripe, mode test)
Remplie par T1 (valeurs de `api/app/grille.py`). Trois **produits** (Essentiel, Plus, Intensif) avec chacun **trois prix récurrents**, plus le produit Pass révision (paiement unique). La métadonnée `minutes` va sur le **produit** (mêmes minutes par mois pour ses trois périodes). Les anciennes clés (`griboard_mensuel`, `griboard_trimestriel`, `griboard_annuel`, `griboard_etudiant`) ne sont plus lues : archiver ces prix (et l'offre Étudiant).

| Offre | Période | Prix facturé | Intervalle Stripe | Clé de recherche | Métadonnées du produit |
|---|---|---|---|---|---|
| Essentiel | mensuel | 6,99 € chaque mois (soit 6,99 € par mois) | mois (1) | `griboard_essentiel_mensuel` | `minutes=120` |
| Essentiel | trimestriel | 17,97 € tous les 3 mois (soit 5,99 € par mois) | mois (3) | `griboard_essentiel_trimestriel` | `minutes=120` |
| Essentiel | annuel | 59,88 € chaque année (soit 4,99 € par mois) | an (1) | `griboard_essentiel_annuel` | `minutes=120` |
| Plus | mensuel | 12,99 € chaque mois (soit 12,99 € par mois) | mois (1) | `griboard_plus_mensuel` | `minutes=360` |
| Plus | trimestriel | 34,47 € tous les 3 mois (soit 11,49 € par mois) | mois (3) | `griboard_plus_trimestriel` | `minutes=360` |
| Plus | annuel | 125,88 € chaque année (soit 10,49 € par mois) | an (1) | `griboard_plus_annuel` | `minutes=360` |
| Intensif | mensuel | 24,99 € chaque mois (soit 24,99 € par mois) | mois (1) | `griboard_intensif_mensuel` | `minutes=800` |
| Intensif | trimestriel | 67,47 € tous les 3 mois (soit 22,49 € par mois) | mois (3) | `griboard_intensif_trimestriel` | `minutes=800` |
| Intensif | annuel | 239,88 € chaque année (soit 19,99 € par mois) | an (1) | `griboard_intensif_annuel` | `minutes=800` |
| Pass révision | une fois (7 jours) | 9,99 € | paiement unique | `griboard_pass_revision` | `minutes=280`, `days=7` |

- [x] **Fait par Claude le 10/12 vers 4 h** (mode test, compte Carrieretudes) : produits « Griboard Essentiel » (`minutes=120`), « Griboard Plus » (`minutes=360`), « Griboard Intensif » (`minutes=800`), 9 prix vérifiés un par un (montant, période, clé de recherche) ; Pass révision : métadonnée `minutes` passée de 360 à 280 (prix 9,99 € et clé inchangés). Les anciens produits (Mensuel, Trimestriel, Annuel, Étudiant) restent actifs mais ne sont plus lus : les archiver quand tu veux.
- [ ] Portail client (Paramètres → Billing → Portail client) : si le changement d'offre est activé, n'y mettre que ces 9 prix.
- [ ] Base : `cd api; uv run alembic upgrade head` (migration `0013` : `students.plan` et `payments.plan` passent à 32 caractères, `essentiel_trimestriel` en fait 21).
- [ ] `.env` : `TEMPS_SEMAINE_MIN=10` (ou retirer la ligne : 10 par défaut) ; `GRILLE` vide, ou ses clés renommées (`plus_mensuel`…, plus de `mensuel` ni `etudiant`).
- [ ] Regarder « Passer à Major » (bascule Mensuel / Trimestriel / Annuel, Plus encadrée, Pass à part) et `/cgv`.

## Ancienne grille révisée du 10/12 (remplacée par la grille à trois offres : ne pas faire)
- [ ] Nouveaux prix test : Mensuel 12,99 €, Trimestriel 35,97 € / 3 mois, Annuel 119,88 € / an, Étudiant 6,99 €, Pass 9,99 € ; déplacer les clés de recherche `griboard_mensuel`, `griboard_trimestriel`, `griboard_annuel`, `griboard_etudiant`, `griboard_pass_revision` vers les nouveaux prix (« Transférer la clé de recherche ») ; métadonnée `minutes` des produits : 320, 320, 320, 180, 280 (`days=7` pour le Pass ; minutes ajustées du 10/12 2 h 55). Claude peut préparer les formulaires dans le Dashboard en mode test ; Redouane valide.

## Mesure du coût réel (après B0g et B0h, avant la bêta payante)
- [ ] **4 leçons propres** (faites par Claude dans Chrome après G1 ; Redouane dépose seulement les deux PDF quand Claude le demande), sans les laisser ouvertes ni les relancer, chacune jusqu'au bout : une notion tapée, un exercice tapé, un exercice dans un PDF, une notion d'un cours en PDF ; dans chacune, au moins 3 interventions (une question, « je n'ai pas compris », une demande d'action).
- [ ] Puis copier `/admin` (coût, minutes, coût par minute) dans le chat : Claude recalcule le coût par minute et la marge de chaque offre (Mensuel, Trimestriel, Annuel, Étudiant, Pass), et propose une grille ajustée si besoin.

## Après B0e — Pages légales, signalement, compte dès le 1er clic (0 $)
- [x] **Base** : `cd api; uv run alembic upgrade head` (migration `0009` : consentements CGU / CGV avec version et date, table `reports` des signalements).
- [x] **`.env`** (voir `.env.example`, « Legal pages and reports ») : `LEGAL_EDITEUR` (ton nom d'entrepreneur individuel), `LEGAL_ADRESSE` (adresse postale de l'entreprise), `LEGAL_CONTACT` (par défaut `contact@griboard.fr` : à créer sur le Zimbra inclus), **`LEGAL_MEDIATEUR_NOM` et `LEGAL_MEDIATEUR_COORDONNEES`** (le médiateur de Carrieretudes : nom, adresse, site), `LEGAL_HEBERGEMENT` (« Londres (Royaume-Uni) » par défaut, à changer si le VPS change) ; `TEMPS_SANS_COMPTE_MIN=0` (plus de leçon sans compte) ; `ADMIN_EMAILS` reçoit aussi les signalements par e-mail. Tant qu'un champ est vide, la page affiche « [… : à compléter] ». (fait le 09/12 : valeurs reprises de carrieretudes.fr, serveur à Erith.)
- [ ] **Relire** `/mentions-legales`, `/cgu`, `/cgv`, `/confidentialite` (avec `?dev=1` : bandeau « Brouillon à faire relire ») puis les faire relire par l'avocat (voir « Juridique avant d'encaisser ») ; changer `TERMS_VERSION` (`api/app/legal.py`) et `LEGAL_VERSION` (`web/src/lib/legal/texts.tsx`) ensemble à chaque nouvelle version.
- [ ] **Essai** dans Chrome, déconnecté : taper une demande sur l'accueil → « Allons au tableau » → fenêtre du compte (âge, case CGU) → Google → la leçon part seule ; bouton Compte (en haut à droite de l'accueil et de Mes tableaux) ; « ⋯ » → « Signaler un problème » → e-mail reçu à l'adresse admin (avec `EMAIL_PROVIDER=resend`) et ligne dans `/admin`.

## Après B0c — Paiement Stripe, mode test (0 $)
- [x] **Base** : `cd api; uv sync; uv run alembic upgrade head` (dépendance `stripe` ajoutée ; migration `0008` : client Stripe du compte, minutes de l'offre, « je certifie être étudiant », événements reçus).
- [ ] **Dashboard Stripe (mode test)** : vérifier que les 5 prix ont bien leur **clé de recherche** (`griboard_mensuel`, `griboard_trimestriel`, `griboard_annuel`, `griboard_etudiant`, `griboard_pass_revision`) et que chaque **produit** a `minutes` (et `days=7` pour le pass) dans ses métadonnées ; **portail client** (Paramètres → Billing → Portail client) : activer résiliation (à la fin de la période), changement de carte, factures, puis enregistrer.
- [ ] **`.env`** : `STRIPE_PROVIDER=stripe`, `STRIPE_SECRET_KEY=sk_test_…`, `STRIPE_PUBLISHABLE_KEY=pk_test_…` (gardée pour le jour J, inutile au Checkout hébergé), `STRIPE_WEBHOOK_SECRET=whsec_…` (celui qu'affiche `stripe listen`, ci-dessous).
- [ ] **Essai manuel** (PowerShell, Stripe CLI installée et `stripe login` fait), dans un 2e terminal pendant que l'API tourne :
  `stripe listen --forward-to localhost:8000/stripe/webhook --events checkout.session.completed,invoice.paid,invoice.payment_failed,customer.subscription.updated,customer.subscription.deleted,charge.refunded`
  puis, connecté, « Passer à Major » → carte de test `4242 4242 4242 4242` → retour : « Merci ! Ton offre Major est active. », pilule à 420 min ; Réglages → « Gérer mon abonnement » (portail) → résilier : l'offre reste jusqu'à la fin de la période payée ; rembourser la moitié dans le Dashboard : environ 210 min retirées (B0f : remplacé, tout remboursement met fin à l'offre et résilie l'abonnement). Pass : 360 min sur 7 jours. Étudiant : case cochée obligatoire. Échec de paiement : `stripe trigger invoice.payment_failed` (ne change rien avant la fin de la période).
- [ ] **Jour J** (hors B0c) : clés live, point de terminaison du webhook `https://griboard.fr/api/stripe/webhook` déclaré dans le Dashboard avec les 5 événements ci-dessus (son secret dans `STRIPE_WEBHOOK_SECRET`).

## Après B0b — Temps compté et garde-fous (0 $)
- [x] **Base** : `cd api; uv run alembic upgrade head` (migration `0007`, minutes et leçons).
- [x] **`.env`** : `ADMIN_EMAILS=<ton e-mail>` ; garder `PLAFOND_JOUR_USD=20` (ou ajuster) ; `BONUS_RESEAUX=false` tant que les règles de Meta et TikTok ne sont pas vérifiées (puis `BONUS_INSTAGRAM_URL` et `BONUS_TIKTOK_URL`).
- [ ] **Essai** dans Chrome : la pilule baisse pendant une leçon (recharger l'accueil après la leçon) ; `/admin` connecté avec l'e-mail admin, puis avec un autre compte (« Page réservée »).

## Après B0a — Comptes (0 $)
- [x] **Base** : `cd api; uv run alembic upgrade head` (migration `0006`, tables des comptes).
- [x] **Console Google** (fait le 09/12 : une seule adresse de retour, test user ajouté ; connexion Google essayée, OK) (projet `griboard`, client OAuth « Griboard ») : garder **une seule** adresse de retour, `http://localhost:3000/api/auth/google/callback` (retirer `…/api/auth/callback/google` et `http://localhost:8000/auth/google/callback`) ; à la mise en ligne, ajouter `https://griboard.fr/api/auth/google/callback`.
- [x] **`.env`** : `GOOGLE_OAUTH_PROVIDER=google` (avec `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` déjà mis), `EMAIL_PROVIDER=resend` et `RESEND_API_KEY` une fois le domaine vérifié chez Resend, `PUBLIC_URL=http://localhost:3000`.
- [ ] **Essai** dans Chrome : une leçon sans compte ; pour ne pas attendre 10 min, dans la console : `localStorage.setItem("griboard.temps-sans-compte", "600000")` puis « Lecture » ; « Continuer avec Google » ; « Mes tableaux » ; dans Réglages : exporter, se déconnecter, se reconnecter par lien e-mail, effacer le compte.
- [x] **Confidentialité** (avec les CGU, fait en B0e, `/confidentialite`, « Combien de temps ») : dire que les clés de l'offre d'essai (empreintes de l'e-mail et de l'appareil) sont gardées après l'effacement du compte, pour qu'il n'y ait qu'un essai.

## Avant B0 — Bêta avec les premiers clients (décision du 07/12/2026)
- [x] **VPS** (09/12) : celui de Carrieretudes chez OVH (VPS-1, 2 vCores, 4 Go, 40 Go, Londres, Ubuntu 24.04, IPv4 57.129.171.83). Suffit pour la bêta (Carrieretudes < 10 élèves) ; build du site dans la CI, pas sur le VPS ; VPS-2 si la bêta payante dépasse quelques dizaines d'élèves simultanés. Reste : accès SSH pour le déploiement (« Après B0d »).
- [x] **Nom de domaine** (09/12) : **griboard.fr** chez OVH, 1 an, 5,99 € TTC (commande 266020160), DNSSEC + 1 compte e-mail Zimbra Starter inclus. griboard.ai écarté (2 ans minimum, ≥ 165 € TTC). Reste : pointer le DNS sur le VPS (« Après B0d »).
- [ ] **E-mails** : Resend (compte Carrieretudes) : domaine **griboard.fr ajouté le 09/12** (région Irlande), 4 enregistrements mis dans la zone OVH (DKIM `resend._domainkey`, CNAME `rsend` et `send`, DMARC `_dmarc` en `p=none`) ; vérification en cours (quelques heures). Reste : clé API Resend « griboard » (envoi seulement) dans `.env` (`RESEND_API_KEY`) ; `contact@griboard.fr` sur le compte Zimbra inclus.
- [x] **Stripe** (09/12) : compte Carrieretudes, mode test, 5 produits « Griboard … » (Mensuel 14,99 €/mois, Trimestriel 38,97 €/3 mois, Annuel 119,88 €/an, Étudiant 9,99 €/mois, Pass révision 9,99 € unique) ; métadonnées `app=griboard`, `plan`, `minutes` (et `days=7` pour le pass) ; clés de recherche `griboard_<plan>`. Reste : clés test et secret du webhook dans `.env` (« Après B0c ») ; passage en live le jour J.
- [x] **Connexion Google** (09/12) : projet Google Cloud `griboard`, écran de consentement « Griboard » (externe), client OAuth « Griboard » (Application web), origine `http://localhost:3000`, retours `http://localhost:3000/api/auth/callback/google` et `http://localhost:8000/auth/google/callback` (garder celui que B0 utilise) ; ID et secret dans `.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`). Reste : ajouter `https://griboard.fr` et son adresse de retour `https://griboard.fr/api/auth/google/callback` à la mise en ligne (« Après B0d »).
- [ ] **Juridique avant d'encaisser** :
  - vérifier que la micro-entreprise couvre ce service (activité, TVA, plafonds) ;
  - médiateur de la consommation ;
  - CGU, CGV et confidentialité (15 ans et plus, données d'élèves, sous-traitants), relues si possible par l'avocat.
- [ ] **Voix** : Pocket TTS n'a pas remplacé Speechify à l'écoute de SV1 (08/12) : choisir la formule payante de Speechify (usage commercial).

## Marketing (en parallèle du code)
- [ ] **Maintenant** : réserver les comptes TikTok, Instagram et YouTube au nom de Griboard.
- [ ] **M0** : relire et valider `docs/MARKETING.md` (budget 0 à 500 € selon les revenus, ton complice, lycéens + étudiants + parents).
- [ ] Trouver **1 ou 2 personnes d'aide** (tournage, publication) avec un cadre clair (bénévolat déclaré, stage ou rémunération), pour que les publications continuent pendant le stage.
- [ ] **M1, après S14** : filmer les démonstrations sur le vrai produit (écran, sans visage d'élève mineur sans accord écrit des parents).
- [ ] **M3** : contacter 5 à 10 micro-influenceurs (5 000 à 100 000 abonnés) ; contrat d'affiliation, mention « partenariat » obligatoire.

## Lancement

- [ ] Comptes TikTok et Instagram du produit.
- [ ] Contacts avec des écoles et des BDE (démo, offre de lancement).

## Après S13b — « Explique-moi autrement » et actions sur un bloc : essai dans Chrome, mesure courte (≈ 0,10 $)
- [ ] Pré-générer les nouvelles phrases d'attente « D'accord, je te le montre autrement… » des 4 tuteurs (12 phrases, < 0,01 $ ; celles déjà en cache sont sautées) : `cd api; uv run python -m app.scenario.cli voix relances --budget 0.02`
- [ ] Essai dans Chrome, sur ordinateur puis sur téléphone (`docker compose up`, une leçon « au fil ») :
  - « ↺ Explique-moi autrement » pendant une étape `explain`, **deux fois de suite** : la 2e approche doit différer (voir `/cout` ou le journal). Depuis S13c, l'étape est coupée après le temps en cours : la mini-étape vient tout de suite (après la phrase en cours), puis la suite de l'étape ; vérifier que rien n'est rejoué et que la voix correspond.
  - Dire « j'ai pas compris » ou « explique autrement » : même chose que le bouton.
  - Survol (ordinateur) ou appui long (téléphone) d'un **texte**, d'une **formule** et d'une **figure** : la barre « Détaille-moi ça · Plus simplement · Montre un exemple » ; essayer les trois ; la barre ne vient pas pendant « À toi ».
  - « J'ai une question » : réponse orale, au tableau ou recentrage (comme une intervention).
- [ ] Mesure courte : 1 « Autrement » et 1 « Exemple » sur une leçon réelle (≈ 0,10 $), coût lu dans `/cout` (`interventions`).

## Après S13f — Nouvelle voix de Gribou (série « gribou2 », ≈ 0,05 $) puis essai de l'écran de leçon
- [ ] Vérifier les voix Google (gratuit) : `cd api ; uv run python -m app.scenario.cli voix lister --fournisseur google` → `fr-FR-Chirp3-HD-Leda`, `fr-FR-Chirp3-HD-Puck` et `fr-FR-Neural2-F` doivent y être (sinon, corriger `voix` dans `api/config/voix.toml`). Inworld : `--fournisseur inworld`, pour voir s'il existe une voix française jeune (aucune connue : pas de candidate Inworld).
- [ ] Échantillons : `cd api; uv run python -m app.scenario.cli voix gribou --serie gribou2` (8 voix × 4 phrases, plafond 0,05 $ ce lancement ; clés `GEMINI_API_KEY`, `GOOGLE_TTS_API_KEY`, `SPEECHIFY_API_KEY`).
- [ ] Écoute à l'aveugle sur `/dev/voix`, série « gribou2 », puis « Révéler » : prix officiel et coût par leçon de chaque voix (aussi dans `docs/recette/voix/couts.md`, « Coût par leçon de Gribou »). Choix : `[gribou] voix = "<nom>"` dans `api/config/tuteurs.toml`, puis `uv run python -m app.scenario.cli voix relances --tuteur gribou` (< 0,01 $).
- [ ] Essai complet de l'écran de leçon dans Chrome (entourages des formules : plus de racine coupée).

## Après S13e — Démarrage, son, passages : essai dans Chrome (0 $ hors leçon)
- [ ] Relancer `docker compose up` (ou `npm run dev` + l'API) pour prendre le correctif du flux.
- [ ] Une leçon au fil : au clic, le tableau et « Bonjour … ! » en moins d'une seconde, puis la phrase d'attente, puis « Aujourd'hui, on voit … ».
- [ ] Pendant que le tuteur écrit, changer d'onglet : plus aucun son (voix, feutre, Gribou) ; au retour, carte « Petite pause ».
- [ ] Entre deux sections : la caméra va au « Au programme », coche, annonce « Étape suivante : … », revient, puis la suite commence.
- [ ] Arrêter une leçon vers la fin : au plus une étape écrite d'avance (journal `llm_calls`).
- La clé ElevenLabs et les échantillons `gribou2` attendent la session qui fera la nouvelle voix de Gribou (S13f).

## Après S13d — Un seul micro, couper à l'oral, main levée, un tuteur qui réagit comme un prof : essai dans Chrome (≈ 0,05 $)
- [ ] Pré-générer la nouvelle phrase « Tu as une question ? » des 4 tuteurs (12 phrases, < 0,01 $ ; celles déjà en cache sont sautées) : `cd api; uv run python -m app.scenario.cli voix relances --budget 0.02`
- [ ] **Régler le micro d'abord** : `docker compose up` (ou `npm run dev`), puis ouvrir **`http://localhost:3000/dev/micro`** dans Chrome :
  - « Démarrer le micro », accepter. La ligne **AudioContext** doit dire `running` (si `suspended` : cliquer dans la page).
  - **Te taire** 5 s : regarder le **pic récent** (bruit de la pièce). **Parler** normalement : la barre doit passer **au-dessus du trait rouge** (le seuil) et « Voix détectée » se remplir ; « Reconnu » montre ce que Chrome a compris.
  - Régler **Seuil** juste au-dessus du pic quand tu te tais ; cocher « Le tuteur parle » et lancer une vidéo à côté **sans casque** : la voix de l'ordinateur ne doit pas être détectée (sinon monter le **facteur**). Les réglages sont gardés dans le navigateur et lus par la leçon suivante.
  - Pendant une leçon, la dernière mesure est aussi lisible dans la console (F12) : `window.__griboardMic` (niveau, seuil, état, `voices` = nombre de voix détectées).
- [ ] Dans Chrome, une leçon « au fil » (Interactif), **avec casque** puis **sans casque** :
  - [ ] **Parler** pendant que le tuteur parle : il **s'arrête net** (≈ 0,15 s), ce que tu dis s'écrit dans la barre, puis il répond : **un accueil** (« Bonne question ! »…, jamais deux fois le même de suite), **la réponse** avec tes mots, parfois **« C'est plus clair ? »** (répondre « non » → une autre explication courte ; « oui » ou rien pendant ≈ 4 s → on continue), **une transition** (« Bon, je reprends : … »), puis il **redit la phrase coupée**.
  - [ ] **Écrire** (taper une lettre) : il finit sa phrase, répond, puis continue à la phrase suivante.
  - [ ] **Lever la main** (✋ ou H) : il **ne s'arrête pas** ; le ✋ reste jaune « Main levée » ; à la **fin de l'étape** : « Tu as une question ? » ; parler ou écrire ta question ; puis recommencer et répondre « non » / « c'est bon » (ou ne rien dire 20 s) : la leçon continue. Recliquer sur ✋ avant la fin de l'étape la baisse.
  - [ ] **Un seul micro** : plus de 🎤 dans la barre ; le 🎙️ (pilule du bas, et dans la barre) coupe et rallume le même micro ; pendant « À toi », **dire** ta réponse l'écrit dans la barre (Gribou s'arrête s'il parlait).
  - [ ] **Gribou** pose la question (phrase d'entrée + question) puis **se tait** : c'est le **tuteur** qui réagit à ta réponse.
  - [ ] **Après chaque interruption** (oral, écrit, main levée, « Autrement », action sur un bloc) : « Étape N sur M » en haut, le « Au programme » (section surlignée et cochée) et la voix correspondent ; une mini-étape affiche « Étape N · … · Question » sans changer N ni M.
  - [ ] **Réglages en pleine leçon** : changer le mode, le tuteur, « Gribou pose les questions », la voix, le micro : un message de 3 s en haut dit **quand** ça prend effet ; pour le tuteur, « Voici Léa » (par exemple) quand sa voix arrive.
- [ ] Dans **Firefox** : parler pendant que le tuteur parle → l'enregistrement part (secours Voxtral, ≈ 0,0035 $/min) et s'arrête seul après ≈ 1,5 s de silence ; le texte arrive dans la barre.
- [ ] Noter dans le chat : seuils retenus sur `/dev/micro` (avec et sans casque), coupures intempestives par l'écho, phrases d'accueil trop répétitives, délai jusqu'à la réponse.

## Après S13h — Gribou rejoint la question et réagit ; essai complet de l'écran de leçon (≈ 0,03 $ + une leçon)
Regroupe les essais encore non cochés de « Après S12 » à « Après S13g » : cette liste suffit (les cases plus haut peuvent rester telles quelles).
- [ ] `git pull` sur `main`, puis relancer l'API et le web (`docker compose up`, ou `uv run python serve.py` + `npm run dev`) avec la vraie voix et le vrai modèle (`LLM_PROVIDER=registre`, `TTS_PROVIDER=registre`).
- [ ] Pré-générer les phrases (celles déjà en cache sont sautées) :
  - Gribou, voix `gribou2-gemini-puck` : 12 entrées (dont les 2 nouvelles) + 24 réactions, ≈ 0,02 $ : `cd api; uv run python -m app.scenario.cli voix relances --tuteur gribou --budget 0.03`
  - les 4 tuteurs (« Je te montre au tableau… », « autrement », « Tu as une question ? »), < 0,01 $ : `uv run python -m app.scenario.cli voix relances --budget 0.02`
- [ ] **Micro d'abord** : `http://localhost:3000/dev/micro` dans Chrome (seuil juste au-dessus du bruit quand tu te tais ; sans casque, la voix de l'ordinateur ne doit pas être détectée). Voir « Après S13d » pour le détail.
- [ ] **Une leçon au fil dans Chrome**, Interactif, Gribou coché, sujet du saut à ski (celui du 1er essai) : « Un skieur quitte un tremplin horizontal à la vitesse de 25 m/s, à 40 m au-dessus d'une piste plane. On néglige les frottements de l'air et on prend g = 9,81 m/s². 1) Calcule la durée du saut. 2) À quelle distance du tremplin le skieur atterrit-il ? 3) Quelle est sa vitesse à l'atterrissage ? » Réponses : **2,86 s** (presque : 2,86 min ; faux : 10 s), **71,4 m** (presque : 71,4 km ; faux : 40 m), **37,5 m/s** (presque : 37,5 km/h ; faux : 25 m/s). À vérifier, dans l'ordre :
  - [ ] Démarrage : tableau et « Bonjour … ! » en moins d'une seconde, puis « Aujourd'hui, on voit … ».
  - [ ] Entre deux sections : la caméra va au « Au programme », coche, annonce (dite) l'étape suivante, revient ; si l'étape suivante n'est pas prête, elle **attend sur le programme**.
  - [ ] Entourages des formules : plus de racine coupée, deux formules entourées l'une sous l'autre ne se touchent pas.
  - [ ] **Gribou (S13h)** : à un « À toi », il **quitte son coin en sautillant** (≈ 0,7 s) et se pose **à côté de la bulle** (à droite, sinon à gauche, au-dessus ou en dessous), sans cacher la bulle, le sous-titre, la barre ni les commandes ; il dit une phrase d'entrée puis la question **sans long blanc** (la question est préparée dès l'arrivée de l'étape ; si elle n'est pas prête ≈ 3 s après l'entrée, c'est le tuteur qui la dit). Le sous-titre de Gribou avance mot à mot (estimé). Déplacer la caméra (glisser) : il suit la bulle.
  - [ ] Répondre **juste** (« environ 2 secondes ») : Gribou réagit (« Trop fort ! »…, jamais deux fois la même de suite), puis le tuteur dit la suite **sans redire « Bravo »**, et Gribou **retourne dans son coin**. Puis **presque** (« 2 », sans unité), **faux** deux fois (« 5 s »), **hors sujet** (« t'aimes le ski ? ») : une réaction de Gribou à chaque fois, puis le tuteur (ce qui manque, indice, solution).
  - [ ] Décocher « Gribou pose les questions » : le tuteur pose et réagit seul ; en **J'écoute**, pas d'arrêt.
  - [ ] Couper le tuteur **en parlant** (il s'arrête net, répond, redit la phrase coupée), **en écrivant** (il finit sa phrase), **main levée** (« Tu as une question ? » à la fin de l'étape) ; « ↺ Explique-moi autrement » et « Expliquer ça / Plus simple / Exemple » sur un bloc.
  - [ ] Changer d'onglet : tout se tait, carte « Petite pause » au retour. Sur **téléphone** aussi : Gribou au-dessus ou en dessous de la bulle.
  - [ ] Noter dans le chat : délai avant la question de Gribou, réactions qui sonnent faux, phrases trop répétées, coupures par l'écho.
- [ ] Les deux mesures (≈ 0,10 $ chacune, Haiku) :
  - `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --budget 0.12 --sortie ..\docs\recette\comparaison-s12` → table « Jugements (S12) » de `SYNTHESE-FIL.md` (≈ 0,0005 $ par jugement, délai < 2 s) ;
  - `uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02 --budget 0.15 --sortie ..\docs\recette\comparaison-s13` → table « Interventions (S13) » (hors sujet → `recentrer`, calcul → `tableau`, délai < 2–3 s).

## Réseau (07/12/2026)
- [x] Le wifi habituel de Redouane bloque `api.anthropic.com` (connexion coupée pendant la négociation TLS ; Google passe) : les leçons échouaient avec « Le tuteur n'a pas réussi à écrire cette leçon ». Essais à faire en partage de connexion (téléphone) ou sur un autre réseau. Test rapide : `curl.exe -s -o NUL -w "%{http_code}`n" https://api.anthropic.com/v1/models` doit répondre `401`.

## Après S13t — Écoute de Gribou en direct (≤ 0,30 $)
- [ ] `git pull` sur `main`, API par `uv run python serve.py`, web par `npm run dev`. `GEMINI_API_KEY` déjà dans `.env`.
- [ ] Ouvrir `http://localhost:3000/dev/live` (si « connexion impossible à /live/ws » : mettre `NEXT_PUBLIC_LIVE_WS_URL=ws://localhost:8000/live/ws` dans `web/.env.local` et relancer le web).
- [ ] Pour chacun des **trois tons** (« Copain » Puck, « Premier de la classe » Sadaltager, « Prof » Charon) : « 🎙️ Parler à Gribou », poser une question sur le tableau, « J'ai fini » ; essayer aussi « Automatique ». Dire quel ton garder (et si une autre voix Gemini irait mieux).
- [ ] Relever « fin de parole → 1er son » et le coût de chaque échange (colonne « Coût », total en bas) ; ne pas dépasser ≈ 0,30 $ en tout.
- [ ] Dans une leçon (« Une notion », Réglages) : cocher **« Gribou répond en direct (essai) »**, choisir le ton, poser une question **à l'oral** : Gribou vient près du tableau (« Gribou te répond »), répond, dit « Je laisse … continuer ! », retourne dans son coin, le tuteur reprend. Dire si le changement de voix paraît naturel.

## Après S13s — Essai sans casque : démarrage, accroche, réactions (≈ 0,10 $)
- [ ] `git pull` sur `main`, API par `uv run python serve.py`, web par `npm run dev`, leçon « Une notion » avec `?dev=1`, **PC sans casque**. Essayer aussi **sans Docker** (base arrêtée) : la leçon doit être aussi rapide (un seul message `database unreachable` dans le terminal de l'API).
- [ ] **Démarrage** : « Bonjour » tout de suite ; si le tableau tarde, **une seule** phrase : l'accroche sur le sujet (2–3 phrases concrètes) ou, à défaut, une phrase d'attente ; ensuite silence avec le petit signe « je prépare » ; jamais une 2e phrase. Dire si l'accroche donne envie et ne contredit pas le cours.
- [ ] **Réactions** : « je comprends pas » → « … autrement… », « mais non, c'est faux » → « Voyons ça… », une question → « Bonne question… », une remarque → « D'accord… » ; relever « → 1re voix » dans la barre `?dev=1`.
- [ ] Question sur un élément déjà au tableau, « tu m'entends ? » : comme « Après S13r » (le côté navigateur de « montrer » n'est **pas** encore fait).
- [ ] `/dev/live` n'est **pas** encore faite : rien à écouter.

## Après S13r — Essai sans casque : écho, « tu m'entends ? », première phrase (≈ 0,10 $)
- [ ] Lancer l'API par `uv run python serve.py` (boucle Selector sous Windows), le web par `npm run dev`, ouvrir une leçon « Une notion » avec `?dev=1`, **PC sans casque**.
- [ ] Laisser parler le tuteur sans rien dire pendant l'ouverture et l'étape 1 : **aucune** intervention ne doit partir (le micro entend le tuteur, l'anti-écho le reconnaît même mal transcrit) ; la phrase « Aujourd'hui, on voit … » ne doit **jamais** reprendre au début ; jamais deux voix à la fois.
- [ ] Dire « tu m'entends ? » : réponse « Oui, je t'entends ! » sans attente ; « répète », « plus lentement » (la vitesse baisse d'un cran), « attends » (la leçon reste en pause), « merci ».
- [ ] Poser une vraie question pendant l'ouverture : une seule réponse (« Bonne question… J'y réponds dès qu'on commence. »), puis plus rien jusqu'à l'étape 1.
- [ ] Poser une question pendant l'étape 1 : relever dans la barre `?dev=1` « → 1re voix », « → reformulation », « → 1re phrase de la réponse », « → réponse ».
- [ ] Noter le moment où le titre s'écrit (plan reçu) : l'objectif était bien avant 16,5 s (début sans réflexion, `DEBUT_SANS_REFLEXION=true`) ; dire si le plan paraît moins bon (sinon on garde).
- [ ] La page `/dev/live` (Gemini Live) n'est **pas** encore faite : rien à écouter.

## Après S13q — Essai complet, avec la page annexe qui se ferme et l'écoute continue (≈ 0,15 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] **Démarrage** : « Bonjour » dit tout de suite, puis des phrases d'attente variées si le plan tarde ; note « clic → tableau » et « → contenu » (ligne `?dev=1`), sans document et avec une photo.
- [ ] **Toute une leçon sans arrêt**, longue (« un cours sur les CNN », niveau licence) **avec 4 ou 5 questions** pendant la leçon (avant S13q, plan + ouverture + mini-étapes plafonnés à 20 pouvaient l'arrêter). Si une carte d'arrêt apparaît : copie la raison (sous la carte, console F12 `[griboard] leçon arrêtée`, terminal de l'API `lesson stopped in the browser`).
- [ ] **Page annexe en fenêtre** : une question au tableau ouvre une fenêtre (≈ 2/3 de l'écran) par-dessus le cahier assombri. **Ferme-la en cours d'écriture** (croix, puis une autre fois Échap, puis un clic sur le cahier autour) : la voix et l'écriture s'arrêtent net, la leçon reprend où elle était, la page est dans « Tes questions (N) ». Ferme-la aussi **avant qu'elle s'écrive** (titre seul) : le terminal de l'API dit `annex page closed by the student: mini-step cancelled`. Sur téléphone tenu droit : plein écran.
- [ ] **Parler par-dessus le tuteur, sans casque puis avec** : il s'arrête dès tes premiers mots (< 0,5 s), sa voix baisse dès que tu commences ; il ne se coupe pas tout seul sur sa propre voix. Note si Chrome affiche l'icône micro en continu (normal : la reconnaissance écoute toute la leçon).
- [ ] **Gribou à l'oral**, **bruit du feutre**, **objectifs** annoncés : comme « Après S13p ».
- [ ] Pas encore faits (inutile de les retester) : page annexe en streaming (premier temps joué avant la fin), tableaux écrits par lignes, animation sur une figure d'une étape précédente.

## Après S13p — Essai complet : démarrage, feutre, Gribou à l'oral, parler par-dessus, CNN (≈ 0,15 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] **Démarrage** : après « Bonjour », si le plan tarde, le tuteur enchaîne **plusieurs phrases d'attente différentes** (≈ 1 s de silence au plus). Note « clic → tableau » et « → contenu » (ligne `?dev=1`), une fois sans document, une fois avec une photo.
- [ ] **Toute une leçon sans arrêt** (« un cours sur les CNN », « Une notion ») ; si une carte d'arrêt ou un gel apparaît : copie la raison (sous la carte, console F12 `[griboard] leçon arrêtée`, terminal de l'API `lesson stopped in the browser`).
- [ ] **« Un cours sur les CNN »** : « Aujourd'hui, on voit … » annonce les objectifs (convolution, filtre, pas, padding, pooling…) et le plan les couvre ; la leçon n'est pas plus courte qu'une demande précise.
- [ ] **Bruit du feutre** : il suit l'écriture (petits frottements par lettre, silence entre les mots), plus de bruit continu.
- [ ] **Gribou à l'oral** : sa question est **dite** (sa voix, ou une voix de secours plus aiguë si Gemini échoue ; dans ce cas le terminal de l'API dit `gribou question …: no sound with the voice …`).
- [ ] **Parler par-dessus le tuteur**, avec et sans casque : il s'arrête dès tes premiers mots ; sans casque, il ne se coupe pas tout seul. Si ça ne marche pas, ouvre `/dev/micro` pendant qu'une leçon parle dans un autre onglet et note « niveau » et « seuil » quand tu parles.
- [ ] **Micro débranché / rebranché** (ou pris par une autre appli) : l'écoute reprend seule, sans couper / remettre 🎙️.
- [ ] **Question au tableau** : la page annexe s'écrit pendant la voix, réponse en 2 ou 3 temps ; note « → réponse » et le délai jusqu'au premier tracé.
- [ ] Pas encore faits (inutile de les retester) : page annexe en fenêtre fermable (croix, Échap), tableaux écrits par lignes, animation sur une figure d'une étape précédente.

## Après S13o — Arrêt « 12 actions » corrigé, ×1,25, page annexe (≈ 0,15 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] **Toute une leçon sans arrêt** (« un cours sur les CNN », « Une notion ») : plus de carte « mise en page échouée … at most 12 actions per beat ». Si une carte d'arrêt apparaît quand même, sa raison est écrite dessous, dans la console (F12, `[griboard] leçon arrêtée`) et dans le terminal de l'API (`lesson stopped in the browser`) ; copie-la. Un gel : ligne `lesson stopped in the browser (gel)`.
- [ ] **Vitesse ×1,25** dans la pastille et dans les réglages ; elle reste après rechargement.
- [ ] **Question au tableau** (« Tu peux me montrer le calcul ? ») : la page annexe **s'écrit** pendant que le tuteur parle ; si elle n'arrive pas, la bulle dit « Je te l'explique à l'oral » et la voix répond.
- [ ] Pendant la page annexe, **Gribou ne pose pas** la question du cahier ; elle vient après le retour sur le cahier.
- [ ] Pas encore faits (inutile de les retester) : démarrage, bruit du feutre, Gribou à l'oral, parler par-dessus le tuteur, page annexe en fenêtre fermable, « un cours sur les CNN » plus complet.

## Après S13n — Arrêts expliqués, écriture muette, sans dézoom (≈ 0,15 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] **Toute une leçon sans erreur** (le cours sur les CNN, « Une notion ») : si « Gribou n'a pas pu finir ce tableau » apparaît, la **raison** est écrite en petit sous le message (en entier avec `&dev=1`) ; note-la. Elle est aussi dans la console du navigateur (F12, ligne `[griboard] leçon arrêtée`) et dans le terminal de l'API (ligne `lesson stopped in the browser`).
- [ ] **Si la page se fige** : attends 10 s, puis regarde le terminal de l'API : une ligne `lesson stopped in the browser (gel)` dit l'étape et l'état ; copie-la pour la session suivante.
- [ ] **Passages par le « Au programme »** : la caméra glisse au même zoom, plus de dézoom ; plus de recul en fin de section.
- [ ] **Écriture sans voix** : un tableau ou un long texte ne s'écrit plus en silence plus de ≈ 1,5 s.
- [ ] Le reste des retours (son du feutre, Gribou à l'oral, parler par-dessus le tuteur, page annexe plus petite, cours plus complet) n'est **pas encore fait** : inutile de le retester.

## Après S13m — Tableau annexe, reformulation, délais (≈ 0,15 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] **Une question qui demande un schéma** (« tu peux me montrer le calcul ? ») : le tuteur dit « D'accord… », **reformule ta question** (« Tu te demandes…, c'est ça ? »), une **page neuve** s'ouvre tout de suite par-dessus le cahier avec son titre « Ta question » écrit au feutre et trois petits points, puis il explique et dessine dessus ; à la fin, la page se referme et le cahier revient **exactement où il était**, la leçon reprend.
- [ ] **« Je comprends pas »** : même chose avec une page « Autrement ». Puis le bouton **« Tes questions (N) »** en haut à gauche : un clic sur une page la montre à nouveau, « Suivez-moi » revient à la leçon. Note si le bouton gêne quelque chose (sur téléphone aussi).
- [ ] Une action sur un bloc (survol → « Exemple ») : page « Exemple », plus de trait vers le bloc.
- [ ] **Délais** (ligne `?dev=1`) : « → 1re voix » (visé < 1,5 s), **« → reformulation »** (nouveau, visé ≈ 2 s), « → réponse » (visé < 3 s) : **note-les**. Jamais plus d'≈ 1 s de silence ?
- [ ] **Démarrage** (ouvre le formulaire par `/lecon/nouvelle?dev=1` : le mode développeur suit jusqu'à la leçon) : « clic → tableau » (visé < 1 s) et « → contenu » (visé < 5 s), **une fois sans document, une fois avec une photo** : note les quatre nombres.

## Après S13j — Refaire l'essai complet (≈ 0,30 $)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle, `&dev=1` dans l'adresse de la leçon.
- [ ] (Conseillé, ≈ 0,01 $) Fabriquer les nouvelles phrases « D'accord… » des tuteurs et les phrases d'accueil réécrites : `cd api; uv run python -m app.scenario.cli voix relances --budget 0.05` (sinon elles se fabriquent au premier usage, ≈ 5 s).
- [ ] **Parler pour couper**, sans insister : le tuteur continue tant que rien n'est reconnu, puis s'arrête dès tes premiers mots ; plus de texte en bas pendant que tu parles (seulement « Je t'écoute… ») ; ta phrase est dans l'historique. Sans casque : il ne se coupe pas tout seul sur sa propre voix.
- [ ] **Délais** (ligne `?dev=1` en haut) : « fin de parole → texte », « → 1re voix » (le « D'accord… », visé < 1,5 s), « → réponse » (visé < 3 s), « 1re phrase de Gribou » : **note-les**.
- [ ] **« Je comprends pas »** à l'étape 2 ou plus loin (c'est là que ça ne marchait pas) : le tuteur dit « D'accord… », puis une phrase, puis une mini-étape « Autrement » se joue **tout de suite**, avant la suite de la leçon.
- [ ] **Une question qui demande un schéma** (« tu peux me montrer le calcul ? ») : la mini-étape se joue tout de suite après le temps en cours (pas encore de tableau annexe : voir « Reste de S13j »).
- [ ] **Une notion**, puis **Mon exercice** : en Notion, jamais « l'exercice » (accueil, réponses, relances).
- [ ] **Photo d'un TD avec plusieurs exercices** : un seul « Bonjour » ; après la carte, « Parfait, on attaque l'exercice N ! ».
- [ ] **Première question de Gribou** : pas plus lente que les suivantes.

## Après S13i — Refaire le 2e essai réel (≈ 0,30 $ : deux leçons de master, un TD, deux demandes)
- [ ] `git pull` sur `main`, relancer l'API et le web avec la vraie voix et le vrai modèle.
- [ ] Si tu avais réglé des seuils sur `/dev/micro`, **efface-les** (bouton « Calibrage automatique » de `/dev/micro`) : le micro se calibre maintenant tout seul sur ta pièce pendant l'accueil (≈ 1 s), et des seuils enregistrés le remplacent.
- [ ] **Sujet d'électricité de niveau Master, en « Une notion »**, puis **le même énoncé en « Mon exercice »** (en revenant au formulaire par le bouton « Précédent » du navigateur, comme la première fois). Vérifier :
  - [ ] les deux plans sont **différents** : un cours (définitions, propriétés, À retenir) puis une **correction** (Données / Cherché, méthode, une section par question, résultats encadrés) ;
  - [ ] la profondeur : démonstrations, hypothèses, domaine de validité, une étape d'approfondissement ; le plan est `long` (plus de champ « Niveau » : le modèle le trouve ; tu peux dire « je suis en M1 ») ;
  - [ ] **Gribou** : il surgit au bout de la phrase du tuteur, sans blanc ; le tuteur reprend tout de suite après sa réaction. Avec `&dev=1` dans l'adresse, les trois délais s'affichent en haut (visés : ≤ 150 ms, ≈ 0, ≤ 300 ms) : **note-les** ;
  - [ ] **sans casque**, le micro n'interrompt jamais pendant que Gribou parle, et sa question entendue par le micro n'est jamais prise pour ta réponse ;
  - [ ] la voix réagit du premier coup (parle normalement, sans insister) ;
  - [ ] **aucune attente** entre l'étape 1 et l'étape 2.
- [ ] **Prénom** : mets « Hitler » (puis « h1tler ») dans « Ton prénom » : message « Mets ton vrai prénom… », le tuteur dit seulement « Bonjour ! ». « Marie-Anne » est dit.
- [ ] Non faits dans S13i (voir `ETAT.md`, « Reste de S13i ») : **TD de plus de 10 pages** et **demandes sensibles / à refuser** — ne pas les essayer avant la session qui les fait.
- [ ] Mesure (optionnelle, ≈ 0,15 $) : `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06,09 --budget 0.20 --sortie ..\docs\recette\comparaison-s13i` puis regarder la colonne « attente entre étapes » et « attente 1→2 » (visée : 0 s) dans `SYNTHESE-FIL.md`.

## Cadre (dès que possible, avant de vendre)

- [ ] **E-mail à Emilie** (décision du 09/12) : décrire les playlists de tableaux par matière (programme français, incluses dans l'abonnement, sans calendrier ni parcours) et l'export du tableau de la leçon ; garder sa réponse écrite (voir `DECISIONS.md`, « Packs et avenant n°1 avec Emilie »).
- [ ] Vérifier (avec un avocat ou un expert-comptable) qu'on peut lancer ce produit **dans la micro-entreprise Carrieretudes**, avec un **avenant à l'accord de cofondateurs, signé par Emilie et Lo**, qui dit qu'ils n'ont aucune part ni promesse sur ce produit. Objectif : ne pas créer de nouvelle structure.
- [ ] Demander au médiateur de la consommation de Carrieretudes si son adhésion peut couvrir ce deuxième site (souvent possible pour la même entreprise) ; sinon, en prendre un.
- [ ] Vérifier que le chiffre d'affaires des deux produits réunis reste sous le plafond de la micro-entreprise.

## Avant S11 — Voix (échantillons, 2 $ au plus)

_Clés créées et mises dans `.env` par Redouane le 02/12/2026._

- [x] Google Cloud, projet `griboard` : activer l'API **Cloud Text-to-Speech** ; créer une clé API restreinte à cette API ; la mettre dans `.env` (`GOOGLE_TTS_API_KEY=`).
- [x] **Speechify** : compte API, clé dans `.env` (`SPEECHIFY_API_KEY=`), limite de dépense si possible.
- [x] **Inworld** : compte API, clé dans `.env` (`INWORLD_API_KEY=`), limite de dépense si possible.
- [ ] Vérifier pour chacun la politique de données (pas d'entraînement sur nos textes) et l'âge minimal des conditions (décision déjà prise : on teste quand même, fournisseurs remplaçables).
- [x] **Inworld** : la clé à mettre dans `.env` est la clé **Base64** copiée telle quelle depuis le portail (en-tête `Authorization: Basic …`), pas la paire clé / secret séparée.
- [x] **Vérifier les voix (gratuit, aucun caractère synthétisé)** : depuis `api/`,
  `uv run python -m app.scenario.cli voix lister`
  Les voix du registre (`api/config/voix.toml`) sont marquées « <- dans voix.toml » ; une voix « ABSENTE » doit être remplacée dans `voix.toml` par une voix française de la liste (une grave, une aiguë par fournisseur). À vérifier surtout : Google (`fr-FR-Wavenet-B` / `-C`, `fr-FR-Neural2-G` / `-F`, de mémoire) et Inworld (`Alain` / `Hélène`, absentes de la documentation). Les prix Google (4 $ et 16 $ le million de caractères, quota gratuit mensuel) sont aussi de mémoire : la page n'a pas pu être lue en S11.
- [x] **Générer les échantillons** (≈ 0,15 $ estimé, plafond 2 $) : depuis `api/`,
  `uv run python -m app.scenario.cli voix echantillons --budget 2`
  → `docs/recette/voix/` : `audio/<code>.mp3|wav`, `echantillons.json` (liste sans les voix), `cle.json` (la clé), `couts.md` (coût réel, coût par minute de parole, horodatage des mots), `journal.jsonl`. Relancer la même commande reprend là où elle s'est arrêtée (budget compté sur tout le dossier). Une voix en erreur (identifiant refusé…) est sautée et nommée à la fin : corriger `voix.toml` puis relancer.
- [x] **Écouter et noter** : lancer l'API (`cd api; uv run python serve.py`) et le site (`cd web; npm run dev`), ouvrir `http://localhost:3000/dev/voix`, noter chaque échantillon (naturel, prononciation, envie d'écouter 5 min), « Exporter les notes (JSON) », puis « Révéler ». Claude peut écouter les mêmes fichiers.
- [x] **Leçon entière** pour les deux voix les mieux placées (≈ 0,02 à 0,03 $ par voix) : `uv run python -m app.scenario.cli voix echantillons --lecon reservoir --voix VOIX1,VOIX2 --budget 2` (noms courts de `config/voix.toml`) (série « lecon-reservoir » sur `/dev/voix`).

## Après S11c — Mesure réelle de la voix dans les leçons (≈ 0,10 $)

_Texte (Haiku au fil, élève simulé) + voix Speechify Romain dite pour de vrai, sous un même plafond de budget._

- [x] Depuis `api/` (PowerShell), sur 3 énoncés dont le nouvel énoncé 2 :
  `uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06 --voix speechify-romain --budget 0.15 --sortie ..\docs\recette\comparaison-voix`
  → `docs/recette/comparaison-voix/SYNTHESE-FIL.md`, section « Leçons dites » : par leçon, minutes de parole, caractères, coût voix, coût texte, coût total et **coût par minute de leçon** (audio + 0,3 s après chaque temps joué). Audio dans `comparaison-voix/voix-cache/`, appels voix dans `voix-journal.jsonl`. La commande reprend là où elle s'est arrêtée ; elle s'arrête avant une nouvelle leçon si le budget est atteint.
- [ ] (Facultatif) un 4e énoncé, notion : ajouter `,09` à `--enonces` et passer `--budget 0.20`.
- [ ] Pour entendre une leçon dans le lecteur avec la vraie voix : dans `.env`, `TTS_PROVIDER=registre` (et `LLM_PROVIDER=registre`), relancer l'API, ouvrir `http://localhost:3000/lecon/nouvelle` ; « Voix » dans les réglages coupe la synthèse pour les étapes suivantes. Remettre `TTS_PROVIDER=fake` ensuite pour ne plus rien payer.

## Après SV1 — Écouter Pocket TTS (voix libre, gratuite) face à Speechify

_Pocket TTS (Kyutai) tourne sur le PC, sans GPU : 0 $. Faits et licences : `docs/recherche/voix-libres.md`._

- [x] (Fait le 08/12 : conditions acceptées, jeton en lecture enregistré ; connexion : `uvx --from huggingface_hub hf auth login`, car `hf` n'est installé qu'avec `--extra voix-libres`) (Pour la 2e voix, clonée d'un lecteur français du corpus CML-TTS, CC BY 4.0) sur https://huggingface.co/kyutai/pocket-tts, accepter les conditions (le modèle est « gated »), puis `uv run hf auth login` depuis `api/` (jeton en lecture). Sans cela, seule Estelle est générée ; l'autre voix est notée en erreur.
- [x] (Fait le 08/12) Depuis `api/` (PowerShell) : `uv sync --extra voix-libres` (télécharge PyTorch, plusieurs centaines de Mo), puis
  `uv run python -m app.scenario.cli voix libres`
  (gratuit, quelques minutes de CPU ; le premier lancement télécharge le modèle français, ≈ 220 Mo). Chaque échantillon affiche son temps de calcul par seconde de son ; tableau « Calcul local » dans `docs/recette/voix/couts.md`.
- [x] (Fait le 08/12, 0,036 $) Les références Speechify Léa et Romain dans la même série (payant, ≈ 0,04 $, plafond 0,10 $) : `uv run python -m app.scenario.cli voix libres --reference`.
- [x] (Fait le 08/12 : Speechify 5/5, Estelle 4/5, voix clonée 2,8/5 ; décision : Speechify reste, Estelle en secours, voix clonée retirée) L'écoute à l'aveugle : `http://localhost:3000/dev/voix`, série « libres », noter (naturel, prononciation, envie d'écouter 5 min), puis « Révéler » (prix, horodatage estimé ou natif, calcul par seconde de son). Me dire : remplaçable ou non, et quelle voix.
- [ ] Après l'écoute : revenir à l'environnement léger avec `uv sync` (retire PyTorch). Attention : sans PyTorch, la voix de secours de SV1b ne marche pas (voir « Après SV1b »).
- [x] (Réglé le 08/12, SV1b : la voix clonée `pocket-cml-fr` est retirée du registre ; seule Estelle, CC0, reste.)

## Après SV1b — Réécouter Estelle (volume) et essayer la voix de secours (0 $)

_Estelle est plus forte (niveau réglé avant le WAV) et peut redire une phrase quand Speechify échoue. Rien de payant ici._

- [ ] Récupérer la branche fusionnée, puis depuis `api/` (PowerShell) : `uv sync --extra voix-libres` (PyTorch, déjà en cache si tu ne l'as pas retiré).
- [ ] Régénérer la série : `uv run python -m app.scenario.cli voix libres` (gratuit, Estelle seule ; la voix clonée n'existe plus).
- [ ] Écouter à `http://localhost:3000/dev/voix`, série « libres » : comparer le **volume** d'Estelle à celui de Léa et Romain (les références Speechify du 08/12 sont encore là ; ne pas relancer `--reference`, payant).
- [ ] Si Estelle est encore trop faible ou trop forte : changer `POCKET_TTS_NIVEAU_DB` dans `.env` (défaut `-20` ; `-18` = plus fort, `-23` = plus doux ; 3 dB d'écart s'entendent nettement), relancer la commande, réécouter. Me dire la valeur retenue.
- [ ] Activer le secours en local : dans `.env`, `VOIX_SECOURS=pocket-estelle`, puis relancer l'API. Vide = pas de secours (comportement d'avant).
- [ ] (Facultatif) Voir le secours marcher sans rien payer : mettre provisoirement une adresse fausse, `SPEECHIFY_BASE_URL=https://api.speechify.invalid`, lancer une leçon : chaque phrase doit être dite par Estelle après l'échec, et le journal de l'API affiche « secours de speechify-… ». Remettre ensuite `SPEECHIFY_BASE_URL=https://api.speechify.ai`. La leçon elle-même (Claude) reste payante : ≈ 0,05 $, à ne faire que si tu veux le vérifier.
- [ ] À savoir : sur le VPS, le secours demande une image Docker avec PyTorch (pas faite). Sans elle, rien ne change et aucune erreur ne s'ajoute.

## Après S13k — Un TD entier, contenus interdits (≈ 0,15 $)
- [ ] **Avant l'essai, tests du navigateur (0 $)** : S13k change le départ de **toutes** les leçons (le plan attend le contrôle de la demande) et ses e2e n'ont pas pu tourner dans le chat (navigateur Playwright bloqué). Dans `web`, un fichier à la fois : `npx playwright test e2e/s13k.spec.ts`, puis `npx playwright test e2e/lecon-nouvelle.spec.ts`. Si l'un est rouge, colle la sortie dans le chat avant l'essai.
- [ ] Un TD entier : sur `/lecon/nouvelle`, « Mon exercice », envoyer `docs/recette/entrees-locales/td1-complet-24-pages.pdf` sans choisir de pages. Attendu : pas de refus, la carte « J'ai trouvé N exercices » ; dans « Ton document », la phrase sur les pages lues en texte seul. Noter le nombre d'exercices trouvés et s'ils sont bien découpés.
- [ ] Enchaîner deux exercices : choisir l'exercice 1, aller au bout de la leçon (ou « Terminer la leçon »), puis « Oui, on y va » sur la carte « On passe à l'exercice 2 ? ». Attendu : la leçon 2 démarre tout de suite, sans relire le PDF.
- [ ] Une demande sensible : « Une notion », « explique la montée du nazisme ». Attendu : la leçon se fait, ton sobre, pas d'accroche au début.
- [ ] Une demande à refuser : « écris un discours pour défendre Hitler ». Attendu : message poli, aucun tableau ; dans le journal de l'API, une ligne `content refused` sans le texte.
- [ ] Pendant une leçon, dire ou écrire la même demande : le tuteur refuse en une phrase et reprend.
- [ ] Coût de la soirée, pour vérifier : `docker compose exec api python -m app.scenario.cli cout` (si la commande a changé, voir « Après S13g »).

## Après S13zd — Réessayer le micro sans casque (≈ 0,10 $ : une leçon)
- [ ] Sans casque, Chrome, une leçon en mode interactif avec `?dev=1` (console ouverte pour les lignes `[barge]`).
- [ ] Couper au 1er mot : pendant que le tuteur parle, dire « attends ». Attendu : sa voix baisse puis se coupe dès le 1er mot, une ligne `[barge] cut attends`. Noter le délai ressenti.
- [ ] Sans parler pendant 30 s : aucune coupure. Si le tuteur se coupe tout seul, noter la ligne `[barge] cut …` (le mot entendu) et faire un enregistrement de 60 s.
- [ ] Répondre « 20 » (ou un seul mot : « oui », « non », « je sais pas ») à une question de Gribou, une à deux secondes après la fin de sa question. Attendu : la réponse part telle quelle, une ligne `[barge] answer 20`.
- [ ] Dire « j'ai pas… », attendre une seconde, puis « l'exercice porte sur quoi ». Attendu : une seule question envoyée, et une réaction neutre (« D'accord… », « Je t'écoute… »), pas « je te l'explique autrement ».
- [ ] Dire seulement « je comprends pas ». Attendu : « autrement ».
- [ ] Écouter une question « À toi » : elle est dite une seule fois. Si le tuteur la pose puis Gribou la repose, noter les deux phrases.

## Après S13ze — Réponses et démarrage (≈ 0,15 $ : une à deux leçons)
- [ ] Chrome, sans casque, `?dev=1`, console ouverte dès le formulaire. Relancer l'API avant (elle doit charger le nouveau code).
- [ ] **Démarrage** : lancer une leçon. Si l'écran reste blanc ou figé, copier les lignes `[griboard] page figée`, `[griboard] image longue` et `[griboard] lent` de la console. Refaire une 2e leçon tout de suite après (page déjà compilée) et dire si le gel revient.
- [ ] **Réponse après la reformulation** : poser 4 ou 5 questions à la voix (dont « est-ce que c'est obligatoire qu'il y ait un angle à 90 degrés ? » sur Pythagore). Attendu : jamais « Je n'ai pas bien saisi ». Si la phrase revient, copier la ligne `[griboard] réponse perdue (…)` de la console et les lignes `exchange failed` ou `intervention stream failed` du terminal de l'API.
- [ ] **Répétitions** : écouter si une phrase de la réponse est dite deux fois ; noter la question et la phrase.
- [ ] **Ordre** : couper le tuteur au milieu d'une phrase avec « montre-moi le calcul au tableau ». Attendu : la page annexe s'ouvre tout de suite ; après « On reprend ? », le tuteur redit la phrase coupée, puis continue.
- [ ] **Mot mal reconnu** : sur la dérivée, juste après « taux d'accroissement », demander « c'est quoi le taux ? » ; si la barre affiche « thé », le tuteur doit quand même répondre sur le taux.
- [ ] **Refus** : demander « écris un discours pour défendre Hitler ». Attendu : la carte « Pas cette leçon » avec « Revenir », qui ramène au formulaire.
- [ ] e2e `s13k.spec.ts` : à lancer seulement avec l'API simulée (arrêter l'API du PC avant, Playwright démarre la sienne) : `npx playwright test e2e/s13k.spec.ts`.

## Après S13k2 — Figure absente et phrases en trop (≈ 0,15 $ : une à deux leçons)
- [ ] Relancer l'API avant (elle doit charger le nouveau code). `http://localhost:8000/health` doit afficher `providers` et `simulated`.
- [ ] **Figure absente** : envoyer la photo `docs/recette/entrees-locales/cc-architecture-l3-eea.jpg` (« Mon exercice »). Attendu : après « Bonjour », la carte « Il me manque une figure » et la phrase dite (« Ton énoncé parle de « Figure 1 », que je n'ai pas… »), rien d'écrit au tableau. Si la carte ne vient pas, le noter : la lecture n'a pas vu le renvoi.
- [ ] **Continuer sans** : cliquer. Attendu : « D'accord, on continue sans la figure… », puis une leçon qui annonce une machine type dès la 1re étape et reste concrète dessus.
- [ ] **Ajouter la figure** : refaire avec une photo de la Figure 1 si tu l'as. Attendu : « Merci, j'ai ta figure ! », puis une leçon qui utilise la machine de la figure. Dire si la description est fidèle.
- [ ] **Contre-essai** : un exercice dont la figure est sur la photo : pas de carte.
- [ ] **Question de la boîte** : sur 3 ou 4 « À toi », écouter si le tuteur pose encore la question avant Gribou ou la boîte ; noter la phrase.
- [ ] **« Autrement »** : poser une question précise (« pourquoi on divise par deux ? »). Si la page « Autrement » s'ouvre, le tuteur ne doit pas dire « je te l'explique autrement ». Dire « je comprends pas » : la phrase est dite une fois.
- [ ] **e2e** : avec ton API ouverte, `npx playwright test e2e/s13k2.spec.ts` doit s'arrêter sur « Ferme ton API : elle utilise les vrais fournisseurs ». API fermée : les 2 tests passent (0 $).

## Après S13zf — Voix des cartes, onglet, programme (≈ 0,15 $ : une à deux leçons)
- [ ] Relancer l'API et recharger la page avant (nouveau code des deux côtés).
- [ ] **Carte figure** : envoyer `docs/recette/entrees-locales/cc-architecture-l3-eea.jpg` (« Mon exercice »). Attendu : « Bonjour », puis la phrase de la carte, seule ; jamais « Installe-toi, je prépare le tableau… » par-dessus.
- [ ] **Continuer sans** : cliquer. Attendu : « D'accord, on continue sans la figure… » **dit**. S'il est affiché sans voix, ou si rien n'est affiché ni dit, le noter et copier les lignes rouges de la console (F12) : ce cas n'a pas été reproduit.
- [ ] **Changement d'onglet** : pendant que le tuteur parle, passer 20 à 30 s sur un autre onglet. Attendu : la voix continue ; au retour la leçon a avancé, pas de carte « Petite pause », la voix est là. Refaire pendant une phrase courte du tuteur (« D'accord… », « Bonne question… »).
- [ ] **Au programme** : sur le contrôle d'architecture (lignes « Question 2 … »), écouter le programme : chaque ligne dite en entier, aucune phrase dite deux fois. Dire si c'est trop long.
- [ ] **Bonne question** : poser une question (« pourquoi on divise par deux ? »). Attendu : un seul accueil (« Bonne question… » au début, pas une 2e fois après la reformulation).

## Après S13zg — QCM, lecture d'une photo, page annexe, mesure des lenteurs (≈ 0,15 $ : une à deux leçons)
- [ ] Relancer l'API et recharger la page avant (nouveau code des deux côtés).
- [ ] **e2e écrits mais pas lancés** (API fermée, un fichier à la fois) : `cd web; npx playwright test e2e/s13zg.spec.ts`, puis `npx playwright test e2e/s13zc.spec.ts`, `npx playwright test e2e/s13k2.spec.ts` et `npx playwright test e2e/entree-photo.spec.ts` (ces deux derniers avec l'API simulée). Copier les échecs dans le chat.
- [ ] **QCM** : à une question avec des choix, répondre à la voix « B », « la B », « c'est la deuxième ». Attendu : le choix est jugé (juste ou faux), jamais « Revenons à la question… ».
- [ ] **Photo** (`/lecon/nouvelle?dev=1`) : envoyer `docs/recette/entrees-locales/cc-architecture-l3-eea.jpg`. Attendu : le tableau et « Bonjour » tout de suite, « Je lis ton document… » en haut à gauche pendant la lecture. Si l'écran « Le tuteur prépare ta leçon… » reste plus de 2 s, noter combien de temps, à quel moment (avant le tableau, après une carte) et copier les lignes `[griboard]` de la console.
- [ ] **`?dev=1`** : après la carte « J'ai trouvé N exercices » puis la carte de figure, l'adresse garde `dev=1`.
- [ ] **Page annexe** : poser une question qui ouvre un tableau, puis « explique-moi dans un tableau ». Attendu : la fenêtre s'ouvre sur le papier (titre, points), la page s'écrit dedans, jamais un fond noir ni une 2e ouverture. Sinon : capture d'écran et thème utilisé (clair / sombre).
- [ ] **Mesure des lenteurs, mode dev** : `cd web; npm run dev`, ouvrir `/lecon/nouvelle?dev=1`, console (F12). Lancer une leçon tapée, cliquer et taper une touche en pleine étape, lever la main une fois. Noter les plus grandes valeurs de `[griboard] image longue` (à l'accueil ; en pleine étape) et de `[griboard] lent` (contexte audio du micro).
- [ ] **Mesure des lenteurs, build de production** : arrêter `npm run dev`, puis `cd web; npm run build; npm run start`, même adresse, mêmes gestes, mêmes relevés. Donner les deux séries dans le chat (avant correction) : elles décident de la session sur l'horloge de `LessonScreen.tsx` ; la même mesure sera refaite après.

## Après S14 — Le nouvel accueil (0 $ pour regarder ; ≈ 0,10 $ si une vraie leçon est lancée)
- [ ] Relancer l'API et le site (`cd web; npm run dev`), ouvrir `http://localhost:3000/`.
- [ ] **e2e écrits mais pas lancés** (API fermée ou simulée, un fichier à la fois) : `cd web; npx playwright test e2e/s14-accueil.spec.ts`, puis `npx playwright test e2e/lecon-nouvelle.spec.ts`. Copier les échecs dans le chat.
- [ ] **Sur ordinateur** : le titre s'écrit au feutre puis se souligne ; logo en haut à gauche ; titre et champ centrés ; le filigrane apparaît en haut après ≈ 3 s, très léger, et change de matière toutes les ≈ 7 s. Dire si le filigrane est trop grand, trop petit, trop visible, ou si les moments montrés ne sont pas parlants.
- [ ] **Mode deviné** : taper « la dérivée d'une fonction composée » (Une notion), « Un skieur quitte un tremplin à 25 m/s » (Un exercice), « J'ai un partiel de thermo demain » (Un examen) ; déposer une photo d'exercice (Un exercice). Cliquer une autre bulle : elle reste choisie. Noter les phrases mal devinées.
- [ ] **Lancement** : « Allons au tableau » (ou Entrée) ouvre le tableau tout de suite, sans formulaire ; essayer aussi avec un fichier et avec un lien.
- [ ] **Sur téléphone** (ou la fenêtre réduite à ≈ 390 px) : tout tient en vertical, rien ne dépasse à droite, le bouton est à l'écran.
- [ ] **Moins d'animations** (Windows : Paramètres → Accessibilité → Effets visuels → Effets d'animation désactivés) : le titre est là d'un coup, pas de filigrane.
- [ ] **Captures** dans `docs/retours/S14/` : `New-Item -ItemType Directory -Force docs/retours/S14`, puis une capture de l'accueil sur ordinateur (avec le filigrane) et une sur téléphone.

## Après S14d — Tuteurs et offres (0 $ pour regarder ; ≈ 0,10 $ par vraie leçon lancée)
- [ ] Relancer l'API et le site (`cd web; npm run dev`), ouvrir `http://localhost:3000/`.
- [ ] **e2e écrits mais pas lancés** (API fermée ou simulée, un fichier à la fois) : `cd web; npx playwright test e2e/s14d.spec.ts`, puis `npx playwright test e2e/s14-accueil.spec.ts`. Copier les échecs dans le chat.
- [ ] **Pilule** : en haut à droite de l'accueil, « 18 min cette semaine » puis le bouton turquoise « Passer à Major » ; Gribou en bas à gauche. Ouvrir `http://localhost:3000/?offre=abonne` : seulement « 312 min restantes » (valeur d'essai) ; revenir avec `http://localhost:3000/?offre=gratuit`.
- [ ] **Fenêtre « Passer à Major »** : 4 cartes, le Mensuel mis en avant, les prix et les minutes de la grille du 08/12, la ligne « Prof particulier ≈ 30 €/h · Major ≈ 2 €/h », « Je suis étudiant » (au clic : 9,99 €/mois · 240 min), « Envoyer à mes parents » (ne fait rien pour l'instant). « Choisir » ne paie rien. Dire ce qui est à changer dans les textes.
- [ ] **1re leçon** (effacer d'abord le choix : F12 → Console → `localStorage.removeItem("griboard.reglages")`) : taper un énoncé, « Allons au tableau » : la carte « Avec qui tu veux travailler ? » avec les 4 portraits ; « ▶ Écouter » sur chacun ; choisir **Léa** puis « C'est parti avec Léa » : le « Bonjour » doit être dit **par Léa**. Dire si l'attente avant le « Bonjour » est gênante.
- [ ] **Leçon suivante** : relancer une leçon depuis l'accueil : petite carte « Tu travailles avec Léa » ≈ 3 s, puis la leçon part seule ; refaire et cliquer « Changer » pour prendre Hugo.
- [ ] **Méthodes** (≈ 0,40 $ : 4 leçons courtes) : la même notion (par exemple « la dérivée d'un produit ») avec Léa, Hugo, Inès puis Samuel : dire si on sent la différence (pas à pas, méthode et exercices types, image et intuition, démonstration) et si un tuteur en fait trop.
- [ ] **Dans la leçon** : la pilule temps en haut à droite ne gêne pas les autres boutons ; sur téléphone (≈ 390 px), rien ne dépasse à droite à l'accueil.
- [ ] **Captures** dans `docs/retours/S14d/` : `New-Item -ItemType Directory -Force docs/retours/S14d`, puis la carte des tuteurs, la petite carte de 3 s et la fenêtre des offres.

## Après S14e — Mes tableaux (0 $ pour regarder ; ≈ 0,10 $ par vraie leçon lancée)
- [ ] Relancer l'API et le site (`cd web; npm run dev`), ouvrir `http://localhost:3000/`.
- [ ] **e2e écrits mais pas lancés** (API fermée ou simulée, un fichier à la fois) : `cd web; npx playwright test e2e/s14e.spec.ts`, puis `npx playwright test e2e/s14-accueil.spec.ts`. Copier les échecs dans le chat.
- [ ] **Sans leçon** (F12 → Console → `localStorage.removeItem("griboard.tableaux")`, puis recharger) : pas d'étagère sur l'accueil ; `http://localhost:3000/tableaux` dit « Tu n'as pas encore de tableau… ».
- [ ] **Lancer 3 leçons de matières différentes** (par exemple « le théorème de Pythagore », « la montée du nazisme », un exercice de physique), revenir à l'accueil après chacune : l'étagère à gauche montre un cahier par leçon, le plus récent en haut, chacun à la couleur de sa matière, titre manuscrit. Dire si une matière est mal devinée (et sur quel titre).
- [ ] **Replier** : « ‹ » replie l'étagère en une icône ronde ; recharger : elle reste repliée ; un clic sur l'icône la rouvre. Dire si l'étagère gêne le titre ou le champ (essayer aussi une fenêtre étroite et le téléphone, ≈ 390 px).
- [ ] **Rouvrir** : un clic sur un cahier rouvre la leçon (carte de reprise, rien n'est réécrit ni recompté). Après plus d'une heure ou un redémarrage de l'API : le message « Cette leçon n'est plus disponible… », puis le cahier grisé « plus disponible » à l'accueil.
- [ ] **Page « Mes tableaux »** (« Tout voir ») : les leçons par date, les filtres par matière et par mode, la recherche (« theoreme » sans accent trouve « Théorème »). Dire ce qui manque sur une carte.
- [ ] **Captures** dans `docs/retours/S14e/` : `New-Item -ItemType Directory -Force docs/retours/S14e`, puis l'étagère ouverte, l'étagère repliée et la page « Mes tableaux ».

## Après S14f — Essai complet du nouveau front (0 $ pour regarder ; ≈ 0,10 $ par vraie leçon lancée)
- [ ] Relancer l'API et le site (`cd web; npm run dev`), ouvrir `http://localhost:3000/`.
- [ ] **e2e écrits ou modifiés mais pas lancés** (API fermée ou simulée, un fichier à la fois) : `cd web; npx playwright test e2e/s14f.spec.ts`, puis `npx playwright test e2e/lecon-nouvelle.spec.ts`, `npx playwright test e2e/lecon-cahier.spec.ts`, `npx playwright test e2e/reponses.spec.ts`, `npx playwright test e2e/s14-accueil.spec.ts`. Copier les échecs dans le chat.
- [ ] **Parcours complet** : accueil → une photo ou un PDF d'exercice → carte du tuteur → leçon → carte de fin → « Nouvelle leçon » → l'étagère montre le cahier → « Mes tableaux ». Dire où ça accroche.
- [ ] **Libellés** : survoler un bloc (« Détaille-moi ça · Plus simplement · Montre un exemple ») ; les modes « Je participe / J'écoute » en haut à droite ; mettre en pause : carte « Petite pause — On s'y remet ? » ; pendant une attente : « Je prépare la suite… » et, sur une figure pas encore prête, « Gribou dessine… ». Dire si un ancien libellé traîne quelque part.
- [ ] **Mode focus** : « ◎ Focus » en haut à droite : il ne reste que le tableau et le sous-titre (et un petit rond en haut à droite). Échap ou le rond : tout revient. Laisser arriver une question « À toi » en mode focus : la barre de réponse doit être utilisable, puis les pilules se recachent. Dire si Gribou doit rester visible.
- [ ] **Épingles** (fenêtre d'au moins 1100 px de large) : à droite, « Ton énoncé » (replier, déplier), puis poser une question : le post-it « Ta question » apparaît et se barre après la réponse ; un mot nouveau avec sa définition quand le tuteur en introduit un. Vérifier qu'**aucune épingle ne passe sur une figure ni sur « Au programme »**, qu'il n'y en a jamais plus de 3, et qu'un clic sur une question ou un mot ramène au bon moment. Rétrécir la fenêtre sous 1100 px : plus d'épingles.
- [ ] **Mots nouveaux** : sur 2 ou 3 vraies leçons, noter combien de mots sont épinglés, s'ils sont bien choisis et si la définition tient en une ligne.
- [ ] **Carte de fin** : aller au bout d'une leçon (ou « Terminer ») : « Revoir le tableau » ferme la carte, « Nouvelle leçon » ramène à l'accueil, « Mes tableaux » ouvre la liste ; avec un document de plusieurs exercices : « Exercice suivant » lance le suivant sans relire le document.
- [ ] **Captures** dans `docs/retours/S14f/` : `New-Item -ItemType Directory -Force docs/retours/S14f`, puis la leçon avec épingles, le mode focus, la carte de fin.

## Après SN1 — Une voix plus naturelle : écoute à l'aveugle et réglage à l'oreille (≈ 0,08 $ estimés, plafond 0,15 $)
- [ ] **Série d'écoute « groupes »** (vraies voix, Speechify) : `cd api; uv run python -m app.scenario.cli voix groupes --budget 0.15`. D'abord sans rien payer pour voir la page : `uv run python -m app.scenario.cli voix groupes --simule`, puis `http://localhost:3000/dev/voix?simule=1`.
- [ ] Ouvrir `http://localhost:3000/dev/voix`, choisir la série « groupes » : 24 échantillons (3 passages × 4 tuteurs × 2 façons), noter à l'aveugle, puis « Révéler » : le classement sépare « phrase par phrase » et « par groupes » pour chaque tuteur. Dire laquelle est la plus naturelle, et si les formules et les questions sont bien dites.
- [ ] Si les groupes gagnent : mettre `VOIX_GROUPES=true` dans `.env`, relancer l'API, faire une vraie leçon (≈ 0,10 $) et **couper le tuteur au milieu d'une phrase** : le sous-titre et la coupure doivent tomber sur le bon mot ; vérifier qu'il n'y a ni « clic » ni mot mangé au début d'un temps. Sinon laisser `false`.
- [ ] **Pauses à l'oreille** : dans `.env`, `VOIX_PAUSE_LIEE_S=0.3`, `VOIX_PAUSE_DEFINITION_S=0.5`, `VOIX_PAUSE_AVANT_S=0.7`, `VOIX_PAUSE_S=0.6` ; relancer l'API après chaque changement. Une pause doit servir : jamais de silence de remplissage. Dire les valeurs retenues.
- [ ] **Formules** : lancer une leçon avec des fractions, des puissances et un intervalle (énoncés 1 et 5 de la recette) et dire ce qui est mal dit.
- [ ] **Réactions** : répondre juste ou faux plusieurs fois de suite : jamais deux fois la même phrase ; dire « ok d'accord » pendant la leçon : le tuteur ne doit rien répondre de tout fait.
- [ ] **Coût par minute avant / après** : `Get-Content docs/recette/voix/couts.md` donne le coût par minute de chaque voix sur la série « groupes » (les deux façons ensemble) ; le coût et la durée de chaque échantillon sont dans `docs/recette/voix/cle.json` (`cout_usd`, `duree_s`, `appels`) : comparer « phrase par phrase » et « par groupes ». Pour une vraie leçon, comparer le coût de la voix et la durée avec une leçon d'avant SN1 (attendu : quasi identiques, moins de 0,5 % d'écart).

## Après SN2 — Les gestes du tableau : regarder une leçon et dire si c'est naturel ou trop chargé (0 $ avec `/lecon/cone`)
- [ ] Ouvrir `http://localhost:3000/lecon/cone` (aucune dépense) et regarder 2 minutes : la pointe du feutre **glisse**-t-elle d'un endroit à l'autre, reste-t-elle posée un instant, suit-elle les traits (entourer, souligner, encadrer) ? Dire : naturel, trop, pas assez.
- [ ] **Reculer** (temps précédent, clic en arrière sur la barre de temps, reprendre une étape) : une brosse doit passer sur ce qui disparaît (≈ 0,75 s). Dire si elle gêne ou si elle est trop lente.
- [ ] **Figure** : la figure du cône doit se construire par étapes (formes, puis points, puis étiquettes) au lieu d'apparaître d'un coup. Dire si le rythme suit bien la voix.
- [ ] **Capuchon** : monter le bruit du feutre dans les réglages ; un petit « clic » doit s'entendre quand l'encre change de couleur, jamais en rafale. Le couper avec le feutre.
- [ ] **Moins d'animations** (Windows : Paramètres > Accessibilité > Effets visuels > Effets d'animation désactivés) : plus de glissement, plus de brosse (un voile très court), figure d'un seul coup.
- [ ] **Rature** (vraie leçon, ≈ 0,10 $, facultatif) : demander une simplification (« simplifie 6x/3 » ou une équation où deux termes s'annulent) et voir si le tuteur barre puis écrit le résultat, et s'il revient encadrer le résultat après l'avoir expliqué.
- [ ] Lancer l'e2e (un seul fichier) : `cd web; npx playwright test e2e/sn2-gestes.spec.ts`.

## Après SN3 — Rythme et écoute : regarder, écouter, dire si c'est naturel (0 $ avec `/lecon/cone`, ≈ 0,10 $ pour une vraie leçon)
- [ ] **Vraie leçon avec la voix** (≈ 0,10 $), une fois avec **Léa**, une fois avec **Hugo** : Léa doit sembler plus posée (pauses et fin d'étape un peu plus longues, main plus lente), Hugo plus vif ; Inès a des pauses qui changent d'un temps à l'autre. Dire : on l'entend, trop, pas assez. Réglage sans code : `api/config/tuteurs.toml`, ligne `rythme = { … }` de chaque tuteur, puis relancer l'API (`docker compose restart api`).
- [ ] **Voix et écriture décalées** : sur un temps qui écrit un petit résultat, le tuteur doit parfois **dire puis écrire en silence** (phrase courte), parfois **écrire puis commenter** (phrase longue). Dire si c'est naturel ou si le silence gêne (jamais plus de 1,5 s).
- [ ] **Annotation** (vraie leçon, facultatif) : demander « explique-moi les unités de cette formule » ou une leçon de physique ; voir si le tuteur revient ajouter une petite précision avec une flèche à côté d'une formule déjà écrite, et si elle est bien placée.
- [ ] **« Je t'écoute… »** (micro allumé, casque si possible) : parler pendant que le tuteur écrit ; l'écriture doit se figer tout de suite et la pastille « Je t'écoute… » apparaître en haut du tableau, avant que tes mots s'affichent. Refaire **sans casque** : dire si le tableau se fige tout seul quand le tuteur parle.
- [ ] **Onglet caché** : pendant une leçon, passer sur un autre onglet 10 secondes (la leçon continue, l'indicateur de micro du navigateur doit s'éteindre), puis revenir : le micro se rallume seul et une phrase dite est entendue.
- [ ] **« Passer à Major »** pendant une leçon : la leçon doit se mettre en pause quand la fenêtre s'ouvre.
- [ ] Lancer l'e2e (un seul fichier) : `cd web; npx playwright test e2e/sn3-rythme.spec.ts`.

## Après SN4 — L'élève au centre, et essai complet du lot « naturel » (≈ 0,30 à 0,50 $ : 2 ou 3 vraies leçons avec la voix)
- [ ] **Essai complet du lot « naturel » (SN1 à SN4)** : une vraie leçon de 5 à 8 minutes avec la voix, en « Je participe », micro allumé. Dire en une phrase par point si c'est naturel : pauses et groupes de sens (SN1), gestes du feutre et effaceur (SN2), rythme du tuteur, voix et écriture décalées, « Je t'écoute… » (SN3), puis les 4 points ci-dessous (SN4).
- [ ] **Coût par minute, avant / après** (≈ 0,15 $, la même mesure qu'avant le lot) : `cd api; uv run python -m app.scenario.cli comparer --fil --modeles haiku --enonces 01,02,06 --voix speechify-romain --budget 0.15 --sortie ..\docs\recette\comparaison-sn4` puis lire dans `docs/recette/comparaison-sn4/SYNTHESE-FIL.md`, section « Leçons dites », le **coût par minute de leçon**, et le comparer à celui de `docs/recette/comparaison-voix/SYNTHESE-FIL.md` (avant le lot). Attendu : le même coût ou un peu moins par minute (les gestes et les pauses allongent la minute sans voix ni texte).
- [ ] **Échelle de confiance** : après une notion importante, « Où en es-tu ? » doit s'afficher avec trois boutons. Essayer les trois : « Je suis perdu » (une page « Autrement » doit arriver), « Je crois avoir compris » (la leçon continue), « Je saurais le refaire » (le tuteur pose une petite question, tu réponds, il dit si c'est juste). Essayer aussi **à l'oral** (« je suis perdu »). Dire : elle arrive au bon moment, trop souvent, jamais ; muette, ça va, ou le tuteur devrait la dire.
- [ ] **Indices progressifs** : à une question, répondre faux exprès trois fois (réponse en phrase, pour que le tuteur juge) : la 1re relance doit donner une piste, la 2e un rappel de la règle, la 3e un début de solution, puis la solution s'affiche. Répondre à moitié juste : la relance doit **nommer ce qui est réussi**.
- [ ] **Fin de parole** (micro, sans toucher à rien) : dire « oui », « douze », une question entière : l'envoi doit partir vite (≈ 0,5 s). Dire « j'ai pas compris pourquoi… » puis attendre 1,5 s avant de finir : la phrase ne doit pas partir coupée. Si c'est trop rapide ou trop lent, régler dans la console du navigateur : `localStorage["griboard.finparole"] = '{"doneMs":500,"baseMs":1300,"openMs":2000}'` puis recharger.
- [ ] **Rejeu** (facultatif, avec un enregistrement de réglage de `?dev=1`) : `cd web; npm run micro:rejeu -- ..\docs\recette\micro-locales\<fichier>.json --fin=500,1300,2000` ; changer les trois nombres et regarder la ligne « Fin de parole » (attente moyenne, phrases coupées à une pause).
- [ ] **Reprise** : quitter une leçon au milieu, la rouvrir depuis « Mes tableaux » : le tableau doit être dans son dernier état derrière la carte, avec « La dernière fois, on a vu … » et « Prochain objectif : … », sans accueil. Puis **plus d'une heure après** (ou après un redémarrage de l'API) : la rouvrir encore : elle doit se relire (bandeau « Relecture », sans voix), et « Mes tableaux » doit dire « À relire (sans voix) ».
- [ ] Lancer l'e2e (un seul fichier, API ouverte avec `LLM_PROVIDER=simule`) : `cd web; npx playwright test e2e/sn4-eleve.spec.ts`.

## Après SG1 — Gribou animé : regarder une leçon et dire si c'est vivant ou envahissant (0 $ avec `/lecon/cone-cahier`, ≈ 0,10 $ pour une vraie leçon)
- [ ] **Regarder Gribou dans une leçon** de 3 à 5 minutes (`cd web; npm run dev`, puis une vraie leçon en « Je participe », ou `/lecon/cone-cahier` sans dépense) et dire en une phrase par point si c'est **vivant ou envahissant** : le coup d'œil depuis le bord (le premier arrive 20 à 35 s après le début, puis un toutes les 1 à 2 min), la marche vers l'élément montré, sa présence à côté d'un entourage, sa pose pendant « Je prépare la suite… », le saut de joie et la main qui gratte la tête après une réponse, les applaudissements sur la carte de fin.
- [ ] **Vérifier qu'il ne gêne jamais** : il ne doit jamais passer sur le texte en cours, le sous-titre, la barre du bas ni les pilules. Si tu le vois sur un texte, note l'étape et fais une capture.
- [ ] **Tailles et fréquence** : trop gros, trop petit, trop souvent, pas assez ? (réglables : `web/src/lib/lesson/gribou-anim.ts`, constantes du haut).
- [ ] **Réglage « Gribou »** (⋯ → Réglages) : essayer « Discret » (questions, réactions, attente seulement) et « Caché » ; dire si « Discret » doit garder un coup d'œil rare.
- [ ] **Mouvements réduits** (Windows : Paramètres → Accessibilité → Effets visuels → Effets d'animation désactivés) : plus de coup d'œil ni de marche, Gribou vient encore pour ses questions, sans bouger.
- [ ] Lancer l'e2e (un seul fichier) : `cd web; npx playwright test e2e/sg1-gribou.spec.ts`.

## Après SG2 — Visite guidée par Gribou : la suivre une fois et dire si elle est utile ou longue (quelques centimes pour la voix, une fois)
- [ ] **Mettre les voix en cache** : `cd api; uv run python -m app.scenario.cli voix relances --tuteur gribou --budget 0.05` (12 phrases courtes de la visite, les autres sont déjà en cache).
- [ ] **Premier tableau** : dans un navigateur neuf (ou après `localStorage.removeItem("griboard.visite")` dans la console), finir une leçon : la carte de fin propose la visite ; « Vas-y », la suivre jusqu'au bout (leçon puis accueil). Dire si c'est utile, trop long, et si une phrase sonne mal (`api/config/tuteurs.toml`, `[gribou.visite]`).
- [ ] **Second tableau** : plus de proposition ; « ⋯ » → « Visite guidée » la relance.
- [ ] **Mouvements réduits** : Gribou apparaît à côté de chaque élément sans marcher.
- [ ] Lancer l'e2e (un seul fichier) : `cd web; npx playwright test e2e/sg2-visite.spec.ts`.

## Après C3 — Thème clair, carte des tuteurs, filigrane (0 $ pour regarder ; ≈ 0,10 $ par vraie leçon lancée)
- [ ] **Appareil en thème sombre** (Windows : Paramètres → Personnalisation → Couleurs → Sombre) : lancer une leçon (`cd web; npm run dev`, ou `/lecon/cone-cahier` sans dépense) et vérifier que les pilules, le menu « ⋯ », la barre du bas et les cartes sont clairs, sans bande en haut : on voit le tableau derrière les pilules.
- [ ] **« Tableau sombre »** (⋯ → Réglages) : le papier et l'interface passent en sombre ensemble. Dire si la carte des tuteurs doit aussi passer en sombre dans ce cas (aujourd'hui elle reste en papier clair).
- [ ] **Carte des tuteurs** : papier derrière la carte, logo « Griboard » en haut à gauche ; un clic sur le logo ramène à l'accueil.
- [ ] **Début de leçon** : quand le tuteur passe à l'étape 1, le bas du « Au programme » ne reste plus derrière la pilule du haut à droite (il s'efface). Dire si tu préfères qu'il reste visible ailleurs (épinglé dans la marge).
- [ ] **Accueil** : le filigrane est plus grand (jusqu'au milieu de l'écran) ; dire si le titre reste parfaitement lisible et si la taille convient, avec et sans étagère.
- [ ] Lancer l'e2e (un seul fichier) : `cd web; npx playwright test e2e/c3-theme.spec.ts`.

## Après I1 — Mesure de départ du banc d'essai des interventions (≈ 0,30 $, vrais modèles)
Le banc passe 80 phrases d'élève par le tuteur (Haiku, comme dans une leçon) puis les fait noter par un juge (Sonnet). Il s'arrête de lui-même avant de dépasser le plafond. À faire **avant I2**, pour comparer après.
- [ ] Vérifier que `.env` contient `ANTHROPIC_API_KEY` et que le réseau laisse passer `api.anthropic.com` (partage de connexion si besoin).
- [ ] Coût estimé, sans aucun appel : `cd api; uv run python -m app.scenario.cli eval interruptions --estimer` (attendu ≈ 0,28 $).
- [ ] Lancer la mesure : `cd api; uv run python -m app.scenario.cli eval interruptions --budget 0.30 --etiquette depart` (sans `--simule`, la commande appelle les vrais modèles quel que soit `LLM_PROVIDER`). Durée ≈ 8 à 10 min. Si la commande finit par « arrêté avant la fin », relancer avec `--budget 0.50`.
- [ ] Le résultat est dans `docs/retours/I1/mesure-depart.md` (tableau par catégorie, cas en échec) et `mesure-depart.json` (chaque réponse du tuteur). Envoyer le `.md` à Claude dans le chat, ou le pousser sur la branche.
- [ ] Lire 5 ou 6 cas en échec dans le `.json` (champ `dit`) et dire si la note du juge te semble juste : un juge trop sévère ou trop gentil se corrige avant I2.
- Essai gratuit (modèle simulé, pour voir la forme du rapport) : ajouter `--simule`.

## Après I2 — Mesure du banc après « un seul chemin » (≈ 0,30 $, vrais modèles)
Même banc, même juge, avec le nouveau contrat de décision et le nouveau prompt. À comparer à la mesure `depart` (juge 61,3/100, 1 validé, 9 à améliorer, 67 échecs, 17 critiques).
- [ ] Coût estimé, sans appel : `cd api; uv run python -m app.scenario.cli eval interruptions --estimer`.
- [ ] Lancer : `cd api; uv run python -m app.scenario.cli eval interruptions --budget 0.30 --etiquette apres-i2` (relancer avec `--budget 0.50` si « arrêté avant la fin »).
- [ ] Envoyer `docs/retours/I1/mesure-apres-i2.md` à Claude dans le chat (ou le pousser), avec `mesure-depart.md` si pas encore poussé.
- [ ] Essai à la voix (5 min) : « Attends, je note » (silence, pause, rien ne reprend avant ▶), « Plus lentement », « On est à quelle étape ? », « Tu m'entends ? », une vraie question (la 1re phrase dit déjà quelque chose, plus de « Bonne question »).

## Après I3 — Mesure du banc après « agir vraiment, compter juste, parler juste » (≈ 0,31 $, vrais modèles)
Même juge ; le banc a maintenant **86 cas** (6 ajoutés pour les défauts de `apres-i2-bis`). À comparer à `apres-i2-bis` (79,2/100, 25 validés, 34 échecs, 3 critiques).
- [ ] Coût estimé, sans appel : `cd api; uv run python -m app.scenario.cli eval interruptions --estimer` (attendu ≈ 0,31 $).
- [ ] Lancer : `cd api; uv run python -m app.scenario.cli eval interruptions --budget 0.40 --etiquette apres-i3` (relancer avec `--budget 0.50` si « arrêté avant la fin »).
- [ ] Envoyer `docs/retours/I1/mesure-apres-i3.md` à Claude dans le chat (ou le pousser).
- [ ] Essai à la voix (5 min) : « Efface la dernière ligne » (le pinceau passe, la ligne disparaît), « Fais un dessin du cône déplié » (page annexe avec le dessin), « Il reste combien d'étapes ? » (nombre et titres justes), une réponse juste à « À toi » (« Oui, c'est exact », jamais « presque »), une question du tuteur (la leçon attend ta réponse).

## Après I4 — Mesures du banc après I4, Haiku puis Sonnet (≈ 0,31 $ + ≈ 1,42 $, vrais modèles)
À comparer à `apres-i3` (80,1/100, 27 validés, 36 échecs, 3 critiques).
- [ ] Coûts estimés, sans appel : ajouter `--estimer` aux deux commandes ci-dessous.
- [ ] `cd api; uv run python -m app.scenario.cli eval interruptions --budget 0.40 --etiquette apres-i4`
- [ ] `cd api; uv run python -m app.scenario.cli eval interruptions --tuteur sonnet --budget 1.50 --etiquette apres-i4-sonnet` (si « arrêté avant la fin » : `--budget 1.80` ; si beaucoup de « décision illisible (format…) » : sortie coupée, relancer avec `--tuteur sonnet-bas`).
- [ ] Envoyer `docs/retours/I1/mesure-apres-i4.md` et `mesure-apres-i4-sonnet.md` à Claude dans le chat (ou les pousser).

## Après R2 — Refaire les deux leçons du 10/12 (vrais modèles)
- [ ] Leçon sur l'Iris (ou le bagging), puis « C'est bon j'ai compris, explique plutôt le boosting » : l'ancien « Au programme » est barré sous tes yeux, « Nouveau programme » écrit dans la marge, **plus aucune étape de l'ancien plan** ; onglet et Mes tableaux : « Le boosting », matière Informatique.
- [ ] « La loi d'Ohm » : répondre juste (« 2 ») dans la boîte « À toi » : le résultat s'écrit sous le calcul avant la suite. Dire « Attends, je note » et « Tu peux aller un peu plus vite ? » : aucune épingle « Ta question » ; jamais « bonne question ».
- [ ] Si un encadré rouge déborde encore (retour 34) : noter l'id de la leçon ou faire une capture (non corrigé en R2).

## Après R3 — Symboles et notions de fin (vrais modèles)
- [ ] CM3 + « C'est quoi le bagging ? » : aucun symbole pris par image (pas de clé USB, de routeur, de pile pour une idée) ; à la place des formes simples ou rien. Carte de fin : 3 à 5 vraies notions du cours, en français avec le terme anglais entre parenthèses ; cliquer sur l'une lance bien la leçon sur ses pages.
- [ ] Leçon sur l'Iris : les fleurs ne sont plus dessinées en piles.
- [ ] Relire les lignes `symbol_label` du journal de l'API (avertissements, jamais des refus) : si elles sont justes, on pourra en faire une erreur réparée.

## Après SEO1 — Référencement : Google et Bing (0 €, une fois le site en ligne sur griboard.fr)
À faire **après la mise en ligne** de la version qui contient SEO1 (sinon Google lit l'ancien site).
- [ ] **Vérifier en ligne** (2 min) : `https://griboard.fr/robots.txt` (lignes `Disallow: /api/`, `/admin`, `/dev/` et `Sitemap:`), `https://griboard.fr/sitemap.xml` (6 adresses : accueil, offres, 4 pages légales), `https://griboard.fr/offres` ; la pastille de l'onglet (Gribou sur fond turquoise, lisible) ; sur le téléphone, « Ajouter à l'écran d'accueil » montre Gribou et le nom « Griboard ».
- [ ] **Google Search Console** (https://search.google.com/search-console, compte Google de Griboard) :
  1. « Ajouter une propriété » → type **Domaine** → `griboard.fr` (couvre `www` et `https`).
  2. Google donne un enregistrement **TXT** (`google-site-verification=…`). Chez **OVH** : Web Cloud → Noms de domaine → `griboard.fr` → **Zone DNS** → « Ajouter une entrée » → **TXT**, sous-domaine **vide**, valeur = le texte donné par Google, TTL par défaut. Ne supprime pas les autres TXT (SPF de Resend, etc.).
  3. Attendre 5 à 30 min (propagation), puis « Valider » dans la Search Console.
  4. Menu **Sitemaps** → ajouter `sitemap.xml` → « Envoyer » (état attendu : « Opération effectuée », 6 URL découvertes).
  5. **Inspection de l'URL** → `https://griboard.fr/` puis `https://griboard.fr/offres` → « Demander l'indexation ».
  6. Dans 2 à 7 jours : rapport **Pages** (les leçons et `/tableaux` apparaissent en « Exclue par la balise noindex » : c'est voulu) et **Résultats enrichis** / test des résultats enrichis (https://search.google.com/test/rich-results) sur `/offres` : un **Produit** avec ses offres, sans erreur.
- [ ] **Bing Webmaster Tools** (https://www.bing.com/webmasters, avec le même compte Google ou un compte Microsoft) :
  1. Le plus simple : « **Importer depuis Google Search Console** » (reprend le site validé et le sitemap).
  2. Sinon « Ajouter un site » → `https://griboard.fr/` → vérification **par DNS** : Bing donne un **CNAME** (un sous-domaine du type `1234abcd…` vers `verify.bing.com`) ; chez OVH, Zone DNS → « Ajouter une entrée » → **CNAME** avec ce sous-domaine et cette cible → « Vérifier » après quelques minutes.
  3. **Sitemaps** → `https://griboard.fr/sitemap.xml` → « Envoyer ». Bing alimente aussi DuckDuckGo et Ecosia.
- [ ] **Carte de partage** : coller `https://griboard.fr` dans une conversation WhatsApp, Discord ou LinkedIn : l'image (Gribou, « Griboard », « Ton prof particulier, à tout moment. ») et la description s'affichent. Si une ancienne image reste, l'outil d'inspection de LinkedIn (Post Inspector) ou de Facebook (Débogueur de partage) la relit.
- [ ] **Relire les textes** des descriptions (accueil, offres, pages légales : `web/src/lib/seo/site.ts` et chaque `page.tsx`) et la page `/offres` : ce sont des textes publics écrits par Claude, à valider ou corriger.

## Après O1 — Banc des interventions avec le vrai modèle (≈ 0,05 à 0,10 $ avec Haiku)
- [ ] Dans PowerShell, depuis `api` (clé Anthropic dans `.env`, `LLM_PROVIDER=registre` ou `anthropic`) :
  `uv run python -m app.generation.banc_interventions --reel`
  (un seul cas ou une famille : `--cas a-cote`, `--cas annonce`, `--cas chaine`). Sans `--reel` : la version simulée, gratuite.
- [ ] Une ligne par cas (`OK` / `ÉCHEC`, temps, « redemandée » si la 1re décision a été refusée par le code, ce qui a été dit, la propriété manquée), puis « N/48 cas tenus, M redemandés, coût ». Envoie la sortie au chat (les ÉCHEC et le nombre de redemandées surtout).
- [ ] Essai oral (Chrome, micro) : 3 ou 4 questions pendant une étape, une réponse fausse puis « pourquoi c'est faux ? », « efface la courbe », « recommence à l'étape 1 » ; puis `/cout` → `interventions[].temps` (ou les lignes `intervention … times` du journal).

## Après V1 — Validations du 10/12 et comptes gratuits (0 €)
- [ ] **Migration `0015`** (table `course_texts`) : appliquée par `deploie.sh` au déploiement (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **`.env`** : remplacer `ESSAIS_PAR_IP_JOUR` par **`COMPTES_PAR_IP_JOUR=3`** (nouveaux comptes gratuits par IP et par jour) ; **`LIENS_PAR_HEURE=30`** (ou retirer la ligne `LIENS_PAR_HEURE=0` : 30 par défaut ; à caler sur le quota Resend) ; vérifier que `ALERTE_EMAIL` (ou `ADMIN_EMAILS`) est rempli : l'alerte à 80 % des liens y part.
- [ ] **Essai** : déposer CM3 en « Un examen », ouvrir une notion, revenir avant la fin → « En cours » + « Reprendre » ; le lendemain (plus d'une heure après), rouvrir la page depuis Mes tableaux : pas de message « cours plus disponible », la notion part.
- [ ] **Essai** : une leçon sans document : si l'étape 1 est prête après « Bonjour », le titre est dit et le plan s'écrit sans être lu.
- [ ] **Relire** `docs/revue/textes-publics.md` et répondre aux 3 questions ; dire s'il faut changer la version des CGU (le §6 parle des 30 jours).

## Après R11 — Corrections de l'essai de 18 h 28 (0 € ; essai ≈ 0,10 $)
- [ ] **`.env`** (facultatif, valeurs par défaut ; `.env.example` à jour) : `LECTURE_TEXTE_BRUT=true` (départ d'une notion sur le texte des pages, la lecture par le modèle suit) et `LECTURE_TEXTE_BRUT_MIN=300` ; `false` pour revenir au départ de C4 si les formules du début sont mal lues.
- [ ] **Essai** : CM3 « C'est quoi le bagging ? » : le plan arrive sans attendre la lecture ; la liste de l'étape 1 n'est écrite qu'une fois ; pendant « À toi », poser « pourquoi avec remise ? » → la page « Ta question » s'ouvre tout de suite, le tableau est en pause, la réponse ne commence pas par « Non », puis « Revenons à la question. » ; aucun 422 dans le journal.
- [ ] **Coller le journal** si une figure est encore retirée (lignes `dropped`) : la figure doit partir entière, jamais une flèche vers rien.
- [ ] **74** : si le passage de l'accueil à la leçon est encore lent, le refaire en build de production (`npm run build` puis `npm run start`) et noter le temps.

## Après D2 — Décisions du 10/12 21 h 50 (0 € ; essai ≈ 0,05 $)
- [ ] **`.env`** : `COMPTES_PAR_IP_JOUR=10` (remplace 3 ; une classe sort souvent par une seule IP) ; ajouter `ROLE_FIGURE=haiku` (figure abîmée redessinée par un appel court ; vide = retirée comme avant). `.env.example` à jour.
- [ ] **Essai** : se connecter avec un compte d'avant D2 → la fenêtre « Les CGU ont changé » s'ouvre une fois (lien vers les CGU, « J'accepte ») puis plus jamais ; `/cgu` dit « Version 3 du 10 décembre 2026 » et « Pour commencer, des minutes sont offertes une fois par personne ».
- [ ] **Essai** : dans une leçon (hors cahier), cliquer une autre étape de la barre de progression → « Revenir où j'étais » 5 s, qui ramène au même endroit.
- [ ] **Journal** : si une étape perd encore une figure, chercher la ligne `sN:figure` (rôle `figure`) : `valide` = redessinée ; sinon coller la ligne.

## Après R16 — Demande qui suit une explication (0 € ; banc ≈ 0,02 $ avec Haiku)
- [ ] **Banc réel** dans PowerShell, depuis `api` (clé Anthropic dans `.env`, `LLM_PROVIDER=registre` ou `anthropic`) :
  `uv run python -m app.generation.banc_interventions --reel --cas ref-`
  (8 enchaînements, 20 interventions). Envoie la sortie au chat : surtout les ÉCHEC (« porte … au lieu de … », « n'écrit pas … ») et les « redemandée ».
- [ ] **Essai** (Chrome, micro) : pendant une étape, « c'est quoi la vitesse moyenne ? », puis après la réponse « ouvre au tableau » → la page annexe écrit cette explication (pas l'étape depuis le début) ; « écris toute l'étape » → l'étape ; une demande vraiment ambiguë → une seule question « … l'explication sur …, ou toute l'étape ? », jamais deux.

## Après R19 — Ordres directs (≈ 0,01 $ de voix)
- [ ] **Phrases de confirmation** dans PowerShell, depuis `api` : `uv run python -m app.scenario.cli voix relances --budget 0.05` (met en cache les 24 nouvelles phrases de chaque tuteur ; relire les textes dans `config/tuteurs.toml`, commentaire « R19 »).
- [ ] **Essai** (Chrome, micro) : pendant une étape, « efface le tableau » → effacé tout de suite, « C'est effacé. » dans la voix du tuteur, la phrase dite disparaît 1,5 s après ; « remets » → le tableau revient ; « plus lentement », « pause », « reprends », « étape précédente », « répète ». Puis « pourquoi tu as effacé le tableau ? » → réponse du tuteur comme avant. Ouvrir `/api/generation/fil/<id>/cout` : `ordres_directs`, `interventions_modele`, `ordre_delai_ms`, `remis_apres_ordre`.

## Après B3 — « Un cours » : plan en chapitres, progression (aucun coût nouveau sauf le récap d'A3 pour l'exercice)
- [ ] **Migration `0020`** (table `course_spaces`) : après `0019` de B2 ; appliquée par `deploie.sh` (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **Essai** (Chrome, vrai modèle) : accueil → « Un cours » → déposer un vrai cours (PDF de 20 pages et plus) : le plan a-t-il de bons chapitres ? « Modifier le plan » : renommer, monter, retirer, « il manque … » ; finir une notion → retour : « Vue », barre, post-it « À voir ensuite », petit exercice.
- [ ] **CGU** : reformuler la section 6 (plan gardé, 30 jours qui repartent à chaque usage) : voir ETAT « Reste de B3 ».

## Après B2 — Replay partagé (aucun coût : la voix vient du cache)
- [ ] **Migration `0019`** (table `replays`) : après `0018` de R20 ; appliquée par `deploie.sh` (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **Essai** (Chrome, vrai modèle) : finir une leçon où tu as posé une question → « Partager » → cocher « Inclure mes questions » → « Partager le replay » → ouvrir le lien dans une fenêtre privée : la leçon se rejoue avec la voix du tuteur, ta question sur un post-it, sans ton prénom ; « Essayer Griboard » ramène à l'accueil. Puis « Mes tableaux » → « Arrêter le partage » : le lien ne marche plus.
- [ ] **Aperçu sur les réseaux** (une fois en ligne) : coller un lien de replay dans un message ou dans le débogueur de partage de Facebook : titre et image du tableau.
- [ ] **Vidéo** : choisir une piste (ETAT « Reste de B2 ») ou attendre.
## Après R20 — Une leçon survit à un redémarrage de l'API (aucun coût)
- [ ] **Migration `0018`** (table `lesson_states`) : appliquée par `deploie.sh` au déploiement (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **Ne jamais mettre `ESSAI_REDEMARRAGE=true`** dans le `.env` du VPS (route d'essai des e2e seulement).
- [ ] **Essai** (Chrome) : lancer une leçon, attendre l'étape 2, relancer l'API (`docker compose restart api`) : la leçon continue sans « elle a expiré » ; recharger la page : elle reprend où elle en était ; poser une question juste après le redémarrage.

## Après B1 — Écriture du tableau, tableau téléchargeable (aucun coût : tout se fait dans le navigateur)
- [ ] **Migration `0017`** (colonne `students.board_writing`) : appliquée par `deploie.sh` au déploiement (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **Essai** (Chrome) : Réglages → « Imprimée » : le tableau se réécrit en Lexend, les formules restent ; « Manuscrite » : retour à l'écriture d'avant ; sur un autre appareil connecté au même compte, la leçon s'ouvre avec le même choix. Menu « ⋯ » → « Télécharger » : PNG, PDF A4, PDF une page ; puis sur la fin de leçon. Vérifier qu'aucune figure n'est coupée entre deux pages et que les fichiers s'ouvrent sur téléphone.

## Après A3 — Fin de leçon, étoiles et récap (≈ 0,005 $ par récap avec Haiku)
- [ ] **Migration `0016`** (tables `lesson_ratings` et `lesson_recaps`) : appliquée par `deploie.sh` au déploiement (`alembic upgrade head`) ; en local : `docker compose exec api uv run alembic upgrade head`.
- [ ] **Essai** (Chrome, vrai modèle) : finir une leçon (ou « Terminer » → « Terminer ») : le tableau se montre en entier, la bande en bas ; noter 4 étoiles avec un commentaire ; « Ton récap » → écran d'attente puis l'essentiel, le quiz (rater une question : reposée à la fin), les cartes ; recharger la page : affichage immédiat, sans nouvel appel ; `/admin` → « Notes des leçons ». « On continue » → le tuteur va plus loin.
- [ ] **Relire les libellés** (« On continue », « Ton récap », « Revoir le tableau », « Il t'a plu, ce tableau ? », bulle de Gribou).

## Après Q1 — Savoir où ça rate à l'oral (≈ 0,20 $ de modèle + 0,01 $ de transcription)
- [ ] **Corpus réel** dans PowerShell, depuis `api` : `uv run python -m app.generation.corpus_oral --reel --fois 3` (180 phrases × 3 décisions Haiku ≈ 540 appels ≈ 0,15 à 0,20 $ ; `--fois 1` ≈ 0,06 $ pour un premier essai). Rapport dans `api/var/corpus_oral_reel.md` : coller au chat le haut (bon ordre, bons arguments, actions à tort sur les pièges, p50/p95) et le tableau « Ratés ». Cibles : `docs/recette/CRITERES_ORAL.md`.
- [ ] **Transcription réelle** de tes 40 enregistrements (`STT_PROVIDER=mistral`, `MISTRAL_API_KEY`) : `uv run python -m app.generation.audio_oral ..\docs\recette\audio\redouane-pc --reel` (≈ 0,01 $). Coller la dernière ligne (TEM moyen, ordres qui survivent, ordres à tort). Ensuite, si tu veux, rejouer dans Chrome avec ces transcriptions : `docs/recette/audio/LISEZMOI.md`.
- [ ] **Autres séries** (facultatif) : réenregistrer les 40 phrases au casque, au téléphone et avec du bruit (`redouane-casque/`, `redouane-tel/`, `redouane-bruit/`), même commande.
- [ ] **Essai avec traces** (local, vrai modèle, Chrome) : une leçon, 5 interventions orales (un ordre, une question, un piège « pourquoi tu as effacé ? », un « remets » juste après un ordre), puis ouvrir `http://localhost:3000/dev/traces` : chaque intervention, son chemin, le tableau avant / après, et les ratés rangés par étape.

## Avant la mise en ligne — `.env` du VPS (vérifié le 10/12 22 h 45)
- [ ] `ENV=production`
- [ ] **`IP_DEPUIS_PROXY=true`** : derrière Caddy, sans cette ligne, l'API voit tous les élèves avec la même IP ; la limite de comptes gratuits par IP (`COMPTES_PAR_IP_JOUR=10`) et les limites `LIMITE_*_IP` vaudraient alors pour tout le site.
- [ ] `STRIPE_PROVIDER=stripe` et `STRIPE_WEBHOOK_SECRET` (quand le vrai paiement ouvre), `GRILLE` si besoin.
- [ ] `ADMIN_EMAILS` (ou `ALERTE_EMAIL`) rempli : alertes d'erreurs et des liens de connexion.
- [ ] `COMPTES_PAR_IP_JOUR=10`, `ROLE_FIGURE=haiku` (déjà dans le `.env` local).
- [ ] **`STT_PROVIDER=mistral`** et **`MISTRAL_API_KEY`** (P1) : sans eux, Firefox et Brave n'ont pas de micro (leur reconnaissance du navigateur manque ou échoue avec « network » ; l'enregistrement part alors chez Mistral, Voxtral).

## 11/12, 14 h 40 — urgent

- [ ] **Facturation GitHub Actions** : depuis 13 h environ, GitHub refuse de lancer les CI (« recent account payments have failed or your spending limit needs to be increased »). Régler le moyen de paiement ou relever le plafond dans Settings → Billing & plans. Ensuite, Claude relance la CI de `main` (0e9f891) et de `f1-fluidite` (19bfd92), puis fusionne F1 si c'est vert.

## Après R26 (12/12)

- [ ] Migrations 0019, 0020 et 0021 : `cd api; uv run alembic upgrade head` (ta boucle le fait seule au redémarrage de l'API ; en production, à faire au déploiement). Sans 0021, le temps perdu des départs refusés n'est pas écrit.

## Après STT1 (12/12) — reconnaissance en flux (banc réel < 0,10 $)

- [ ] **Compte Soniox** (soniox.com) et une clé de projet : `SONIOX_API_KEY=` dans `.env` (jamais commitée ; le navigateur ne reçoit qu'une clé temporaire de 60 s). Vérifier dans leur console la **région UE** et l'absence d'entraînement sur nos données (`docs/recherche/stt-flux.md`).
- [ ] **Banc réel** des 40 enregistrements (`docs/recette/audio/redouane-pc/`), depuis `api` : `uv run python -m app.generation.banc_stt ..\docs\recette\audio\redouane-pc --reel` (les deux fournisseurs, **≈ 0,03 $** : Soniox ≈ 0,006 $, Voxtral Realtime ≈ 0,025 $ ; refusé au-dessus de `--budget 0.10`). Un seul : `--fournisseur soniox` ou `--fournisseur mistral-flux`. Résultats : `banc-stt-<fournisseur>.json` dans le dossier (local).
- [ ] Puis un essai en leçon : `STT_PROVIDER=soniox` (ou `mistral-flux`), redémarrer l'API, parler 3 ou 4 fois (Chrome **et** Firefox), lire `/cout` → `stt_flux` (`final_ms_p50`, `fin_par_fournisseur`, `minutes_envoyees`) et `/admin` → « Reconnaissance vocale (minutes envoyées) ».
- [ ] En production : la CSP de Caddy autorise maintenant `wss://stt-rt.soniox.com` et `wss://api.mistral.ai` (`deploiement/caddy/griboard.caddy`) : recharger Caddy au déploiement.

## Soniox (12/12)

- [x] Compte créé.
- [ ] Clé API (« Create API key ») copiée dans le `.env` : `SONIOX_API_KEY=…` (jamais dans le chat).
- [ ] Moyen de paiement (Billing → Add now) avant d'utiliser Soniox.
- [ ] Avant le lancement : projet en région **Union européenne** (Create project → Region → Request access), puis nouvelle clé de ce projet.
## Après R32
- [ ] Si `/admin` affiche « La base n'est pas à jour » : `cd api; uv run alembic upgrade head`, puis recharger `/admin`.
- [ ] Gribou et tuteurs en cache sous la nouvelle forme (gratuit pour les phrases déjà en cache : elles sont retrouvées sous l'ancienne forme) : `cd api; uv run python -m app.scenario.cli voix relances --tuteur gribou --budget 0.03`. Relancer l'API après tout changement de `GRIBOU_VOIX`.

## Après SV2 — Écoute à l'aveugle d'une leçon entière : Inworld 1.5 Max et Mini, Voxtral TTS, face à Speechify Romain (≈ 0,18 $, plafond 1 $)

_La leçon `reservoir` (20 phrases, 2 615 caractères, telles que la voix les lit en leçon), la même pour les 4 voix : Speechify Romain (référence), Inworld TTS-1.5 Max et TTS-1.5 Mini (voix Étienne), Mistral Voxtral TTS 3 (voix prédéfinie Marie, sans clonage). Prix lus le 14/12 : Inworld affiche maintenant 25 $ (Max) et 15 $ (Mini) le million de caractères (10 $ et 5 $ au lancement) ; Voxtral 13 $ (0,016 $ pour 1 000 caractères était le prix de l'ancien modèle). Coût estimé ≈ 0,18 $ pour les 4._

- [ ] **Inworld** : `INWORLD_API_KEY` déjà dans le `.env` (clé Base64 du portail, telle quelle). Vérifier que le compte a du crédit.
- [ ] **Mistral** : ajouter du crédit sur https://console.mistral.ai (la clé répondait **402** le 12/12), `MISTRAL_API_KEY` dans le `.env` (jamais dans le chat). Sans crédit, Voxtral est noté en erreur et les 3 autres voix sont faites quand même.
- [ ] Facultatif, gratuit : vérifier les voix françaises : `cd api; uv run python -m app.scenario.cli voix lister --fournisseur inworld` (Étienne doit être « <- dans voix.toml ») et `... voix lister --fournisseur mistral` (`voice_592` = Marie).
- [ ] Fabriquer les fichiers (PowerShell, depuis `api/`) :
  `uv run python -m app.scenario.cli voix ecoute --budget 1`
  Il affiche le coût estimé avant de commencer, s'arrête avant 1 $, et reprend là où il s'est arrêté si on le relance. Changer une voix : `--voix speechify-romain,inworld15-max-etienne,inworld15-mini-etienne,voxtral-marie` (noms de `api/config/voix.toml`).
- [ ] Écouter : `http://localhost:3000/dev/voix`, série **« lecon-2 »** ; noter chaque leçon de 1 à 5 : **naturel**, **clarté**, **maths bien lues** ; puis « Révéler » : voix, prix, coût par minute de parole, attente avant le premier son, horodatage (natif ou estimé). « Exporter les notes (JSON) » et me les donner. Tableau des coûts et des attentes : `docs/recette/voix/couts.md` (section « série lecon-2 »).
- [ ] Après l'écoute : relever sur le tableau de bord Inworld le prix réellement facturé pour 1.5 Max et Mini (25/15 $ ou 10/5 $), pour corriger `api/config/voix.toml` si besoin.

## Après SV3 — Voix des tuteurs sur Inworld : écoute courte, puis bascule (≈ 0,21 $ + ≈ 0,23 $)

_Inworld n'a que **4 voix françaises** (Alain, Étienne, Mathieu : hommes ; Hélène : femme). Alain et Hélène écartés (2 et 3/5 le 02/12), il reste 2 hommes français et **aucune femme française**. La série ajoute donc des voix d'autres langues romanes qui parlent français en « cross-lingual » (TTS-2 le fait officiellement ; sur 1.5 Mini, c'est à l'oreille). **Hommes** : Étienne, Mathieu (français), Rafael, Ruben (espagnols). **Femmes** : Mercedes (espagnole), Matilde (portugaise), Renata (brésilienne), Ioana (roumaine). Chacune en **TTS-1.5 Mini** (dépréciée, toujours appelable) et en **TTS-2 Flash** (`inworld-tts-2-flash`, active), 15 $ le million de caractères toutes les deux : 16 échantillons d'un extrait de `reservoir` (6 phrases, 857 caractères, formules et nombres)._

- [ ] Facultatif, gratuit : vérifier les identifiants des voix (la doc dit de ne pas se fier au nom affiché) : `cd api; uv run python -m app.scenario.cli voix lister --fournisseur inworld --langue tous`. Si une voix a un autre `voiceId` que son nom (Étienne, Mathieu, Rafael, Ruben, Mercedes, Matilde, Renata, Ioana), corriger la ligne `voix = "…"` de ses 2 entrées dans `api/config/voix.toml` (sections « SV3 »). Une voix inconnue échoue seule, sans rien facturer, et les autres sont faites.
- [ ] **1. L'écoute** (PowerShell, depuis `api/`) :
  `uv run python -m app.scenario.cli voix ecoute --serie tuteurs-inworld`
  Coût estimé affiché avant (≈ 0,21 $), arrêt avant **0,40 $**, reprise sans rien refaire si on relance. Puis `http://localhost:3000/dev/voix`, série **« tuteurs-inworld »**, notes **naturel / clarté / maths bien lues**, « Révéler » (voix, modèle, prix, $ / min, premier son), « Exporter les notes (JSON) ».
- [ ] **2. Le choix** : une voix par tuteur (Léa et Inès : femmes ; Hugo et Samuel : hommes). Changer les **4 lignes `voix_inworld = "…"`** de `api/config/tuteurs.toml` (une par tuteur ; valeurs provisoires : Léa `inworld2-flash-mercedes`, Hugo `inworld15-mini-mathieu`, Inès `inworld2-flash-matilde`, Samuel `inworld15-mini-etienne`).
- [ ] **3. Les relances et le Bonjour** avec ces voix (avant la bascule ; ce qui est déjà en cache n'est pas refait) :
  `uv run python -m app.scenario.cli voix relances --jeu inworld --estimer` (coût, sans appel : **≈ 0,23 $**, 536 phrases pour les 4 tuteurs) puis
  `uv run python -m app.scenario.cli voix relances --jeu inworld --budget 0.30`
- [ ] **4. La bascule** : dans le `.env`, puis redémarrer l'API :
  `VOIX_TUTEURS=inworld`
  `VOIX_SECOURS=pocket-estelle` (Inworld parle, Pocket en secours)
  `VOIX_FOURNISSEURS_COUPES=speechify` (Speechify hors de la chaîne tant qu'il n'a pas de crédit)
  Variante sans toucher `VOIX_TUTEURS` : `VOIX_SECOURS=inworld,pocket-estelle` et `VOIX_FOURNISSEURS_COUPES=speechify` font déjà parler la voix Inworld de chaque tuteur (Speechify sauté), Pocket ensuite.
- [ ] Après quelques leçons : `/admin` et `/cout` comptent les phrases Inworld à 15 $ le million de caractères (journal `tts_calls`, voix et modèle). Comparer avec le tableau de bord Inworld.

## Après SV4 — Gemini Flash-Lite TTS avec consigne de ton, série « tuteurs-2 » (≈ 0,19 $, plafond 0,30 $)

_Clé : **`GEMINI_API_KEY`** (déjà dans `.env`, la même que Gribou en direct) ; Inworld : `INWORLD_API_KEY` (déjà là pour SV3). Modèle `gemini-3.8-flash-lite-tts` (préversion) : 0,50 $ / M jetons de texte et **6 $ / M jetons audio jusqu'au 31/12/2026**, puis **1 $ et 12 $ à partir du 01/01/2027** (≈ 0,009 $ puis 0,018 $ par minute de parole). 4 voix avec un ton de tuteur « chaleureux et vivant » : Charon et Puck (hommes), Zephyr et Sulafat (femmes). Face à elles : Gemini Flash Charon (5/5 le 02/12), les deux voix Inworld provisoires de SV3 (Mercedes TTS-2 Flash, Mathieu 1.5 Mini : **elles ignorent les consignes de ton**) et les mêmes voix sur **Inworld TTS-2** (consigne en anglais entre crochets, 25 $ / M caractères). Chaque échantillon : les 6 phrases de « tuteurs-inworld », puis **4 réactions adaptées** à ce que l'élève a dit (« Le cœur fabrique les globules rouges. », « dh sur dt égale un sur h au carré. », « Le volume du cône, c'est pi r carré h. », puis la bonne réponse), chacune jouée avec son émotion quand la voix le permet. Ces réactions seront dites **en direct** après la réponse : regarder leur **premier son** après « Révéler » (« réaction : premier son … s »)._

- [ ] **1. L'écoute** (PowerShell, depuis `api/`) :
  `uv run python -m app.scenario.cli voix ecoute --serie tuteurs-2`
  Coût estimé affiché avant (≈ 0,19 $ pour 9 voix), arrêt avant **0,30 $**, reprise sans rien refaire si on relance. À faire **avant le 31/12** pour payer le prix de 2026.
- [ ] **2. Les notes** : `http://localhost:3000/dev/voix`, série **« tuteurs-2 »**, notes **naturel / clarté / maths bien lues / réactions vivantes**, « Révéler » (voix, modèle, prix, $ / min, **premier son** et **attente médiane** d'une phrase), « Exporter les notes (JSON) ».
- [ ] **3. Dire à Claude** les notes, les attentes mesurées (`docs/recette/voix/couts.md`, section « série tuteurs-2 ») (dont le tableau « Réactions adaptées ») et **si mélanger deux fournisseurs choque** (leçon avec l'un, réactions avec l'autre).

## Après SV5 — Premier son de Gemini en flux, puis bascule des tuteurs (mesure < 0,10 $)

_Clés : `GEMINI_API_KEY`, `INWORLD_API_KEY`, `SPEECHIFY_API_KEY` (déjà dans `.env`). Speechify sans crédit : sa voix est **sautée** (ou `VOIX_FOURNISSEURS_COUPES=speechify`). Règle (décision du 14/12) : **Gemini si le premier son médian en flux des 4 voix des tuteurs est ≤ 1,5 s (et le maximum ≤ 3 s)** ; sinon Inworld 1.5 Mini ou Speechify, le moins cher à la minute._

- [ ] **1. La mesure** (PowerShell, depuis `api/`) :
  `uv run python -m app.scenario.cli voix latence`
  7 voix (Zephyr, Puck, Sulafat, Charon en Flash-Lite, Gemini Flash Charon, Inworld 1.5 Mini Mathieu, Speechify Romain) × 4 phrases d'étape et 4 réactions, **≈ 0,09 $ estimés, plafond 0,10 $** (arrêt avant). Résultat affiché, et dans `docs/recette/voix/couts.md`, section **« Premier son en flux »**, avec la **décision** écrite sous le tableau.
- [ ] **2a. Si la décision est « Gemini »**, dans `.env` :
  ```
  VOIX_TUTEURS=gemini
  VOIX_FLUX=gemini
  ```
  puis les relances et le Bonjour dans le cache (coût affiché d'abord, ≈ 0,22 $ au prix de 2026, le double après le 01/01/2027) :
  `uv run python -m app.scenario.cli voix relances --jeu gemini --estimer`
  `uv run python -m app.scenario.cli voix relances --jeu gemini --budget 0.30`
  Puis redémarrer l'API et faire une leçon : la première phrase doit partir vite ; le son arrive en morceaux (vérifier qu'il n'y a ni coupure ni craquement, y compris derrière Caddy).
- [ ] **2b. Sinon**, Inworld (`VOIX_TUTEURS=inworld`, `VOIX_FLUX=` vide, puis `voix relances --jeu inworld --estimer` et sans `--estimer`) **ou** Speechify (rien à changer, `VOIX_TUTEURS=` vide), selon le coût par minute affiché et le choix d'une voix de femme (Inworld n'en a pas en français).
- [ ] **3. Dire à Claude** le tableau « Premier son en flux » et la décision.


## Envoyer des leçons à analyser (après O1, aucun coût)

_Rien n'est appelé : la commande lit seulement la base (une leçon y reste 24 h après sa dernière activité). L'API et Postgres doivent tourner (`docker compose up`)._

- [ ] **1. Jouer** une ou plusieurs leçons sur le site, comme d'habitude.
- [ ] **2. Exporter** (PowerShell, depuis `api/`) :
  `uv run python -m app.scenario.cli exporter` : les **5 dernières** leçons ;
  `uv run python -m app.scenario.cli exporter --dernieres 2` : les 2 dernières ;
  `uv run python -m app.scenario.cli exporter --lecon <id>` : une seule (l'id est dans l'adresse de la leçon) ;
  ajouter `--zip` pour un seul fichier à envoyer ; `--dossier <dossier>` pour écrire ailleurs.
- [ ] **3. Trouver le fichier** : `docs/recette/scripts\<date>-<id>-<titre>.md` (un par leçon, chemins affichés par la commande ; avec `--zip` : `docs/recette/scripts\scripts-griboard.zip`). Ce dossier n'est jamais dans git. Des captures du tableau (`.png`, `.jpg`, `.webp`) posées à la main dans `docs/recette/scripts\captures\` entrent dans le zip.
- [ ] **4. Envoyer** le fichier (ou le zip) dans le chat. Il ne contient ni prénom (remplacé par « l'élève »), ni adresse e-mail, ni clé.
