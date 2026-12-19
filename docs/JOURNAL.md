# Journal des sessions

Une entrée par session, ajoutée à la fin. Ne pas relire en entier.

## S00 — 29/11/2026 — Docs de départ (Claude, depuis le chat)
- Création de `CLAUDE.md` et des docs (`SPEC`, `PLAN`, `DECISIONS`, `ETAT`, `JOURNAL`, prompt S01).
- Dépôt `redouanend/griboard` : docs poussées sur `main` avec les réglages de départ (git, éditeur, permissions Claude Code) et les rapports de recherche.

## S01 — 29/11/2026 — Fondations du monorepo (Claude Code)
- `api/` (FastAPI, uv, config, SQLAlchemy async + Alembic vide, `/health`) et module unique `app/providers/` (LLM, TTS, STT : interfaces, `fake`, sélection par config, `CallLimiter` : plafond d'appels simultanés, délai, nouvelles tentatives 429/5xx avec `retry-after`). 16 tests pytest.
- `web/` (Next.js 16, page d'accueil avec état de l'API via `/api/*`, Gribou, favicon provisoire, ESLint, Vitest : 4 tests).
- `docker-compose.yml`, `.env.example`, CI GitHub Actions (api + web), README de lancement.
- Choix : `@types/node` 24 (conflit de dépendances de Vitest avec la version 20 du gabarit Next) ; Node 24 en CI et en image Docker.
- Non vérifié : `docker compose up` (Docker Desktop en erreur 500 sur la machine). Lancement sans Docker vérifié dans Edge.

## S02 — 29/11/2026 — Schéma du scénario v1 (Claude Code)
- Format unique d'une leçon en Pydantic (`api/app/scenario/`) : en-tête (version, langue, titre, mode, plan, variables, définitions, zones) + étapes autonomes faites de temps (phrase + actions) ; textes placés par zone ou ancrage, dessins en coordonnées libres ; liaisons = valeurs géométriques écrites comme expressions, `{{expr}}` dans les textes ; questions typées (nombre, expression, QCM, texte), indices, solution.
- Contrôles structurels avec chemins `steps[i]{id}.beats[j].do[k].el{id}.champ` ; validation étape par étape pour la génération progressive.
- Export JSON Schema + types TS (`json-schema-to-typescript`, tuples 2020-12 convertis au vol), contrôle « à jour » en CI.
- Trois exemples (cône, pont, gradient) et `docs/SCENARIO.md` (dont la grammaire des expressions). 62 tests pytest, 8 tests Vitest.

## S03 — 29/11/2026 — Validateur, partie 1 : géométrie (Claude Code)
- Fiche collée repliable dans le coin réservé en haut à droite (`note.open`, plus de `side`), zone `title` raccourcie ; schéma et types régénérés.
- Parseur et évaluateur d'expressions restreints (`expr.py`), rejeu temps par temps (`timeline.py`), mesure avec les 4 polices de l'élève (`metrics.py`, `fontTools`, polices OFL committées), rangement des textes (`layout.py`), encre des dessins et collisions (`shapes.py`), contrôles, corrections automatiques et rapport (`validate.py`).
- Les trois exemples corrigés passent sans erreur ni correction ; cas cassés couverts (zone qui déborde, étiquette sur une courbe, camion sur une valeur, bande du sous-titre, coins des miniatures et de la fiche, superposition déclarée, petite collision corrigée, grosse collision avec suggestion, expressions). 132 tests pytest, 8 Vitest.
- Écarts : `open` (booléen) au lieu de `open_at` ; encre et collisions dans un module à part (`shapes.py`) plutôt que dans `layout.py` ; tests de géométrie un peu plus lents que prévu (≈ 10 s sur la machine de dev, polices et rejeu compris).

## S03b — 29/11/2026 — Validateur, partie 2 : contenu (Claude Code)
- Contraste WCAG sur tableau clair (#FAFAF7) et sombre (#1E232A) : couleurs trop claires assombries en OKLCH à teinte constante (correction automatique ou erreur `contrast`), versions sombres calculées et rendues dans le rapport (`dark`).
- LaTeX : liste blanche (`tex.py`, erreurs `tex`) et nouvelle estimation des boîtes calibrée sur MathJax 3 en Node (`web/scripts/measure-math.mjs` → `api/tests/fixtures/math_boxes.json`, contrôlé en CI) : jamais plus petite, au plus 17 % plus grande sur 48 formules.
- Calculs justes : `checks` sur les textes, `header.consts`, SymPy construit depuis l'arbre du parseur (aucun `sympify` / `parse_expr` / `eval`), erreurs `calc`. Réponses attendues contrôlées (unité, tolérance, `answer.expr`, choix), `check_answer` prêt pour S12.
- `POST /scenario/valider`, `POST /scenario/valider-etape`, CLI `python -m app.scenario.cli valider`. Exemples mis à jour (couleurs, checks). 182 tests pytest, 8 Vitest.
- Écarts : champs nouveaux non demandés explicitement (`header.consts` pour les « constantes déclarées », `answer.expr` déjà prévu) ; `Problem` / `Fix` déplacés dans `report.py` ; une réponse `expr` invalide est refusée dès la structure (`schema`), avant `answer`.

## S04 — 29/11/2026 — Lecteur du tableau : rendu et tracé au feutre (Claude Code)
- API : mise en page résolue (`resolve.py`) renvoyée par `POST /scenario/preparer` avec le rapport, le scénario corrigé, les couleurs sombres et les métriques des polices ; `GET /scenario/exemples/{nom}` ; fixtures croisées des expressions (`fixtures.py`). Bug corrigé dans `expr.py` : `min` / `max` à un seul argument.
- Web : port TypeScript des expressions (mêmes résultats et mêmes messages que Python sur ≈ 100 cas), lecteur SVG (`web/src/lib/board/`) : textes et formules MathJax révélés au feutre avec pointe turquoise, dessins tracés, remplissage après le contour, fondu, effacement, surlignage, fiches repliables, encadré « À toi » avec QCM corrigé localement et solution, plusieurs tableaux ; rythme calculé sur la longueur des phrases ; contrôle des boîtes réelles (décalage ≤ 8 px sinon signalement). Page `/dev/lecteur`.
- Tests : 195 pytest, 126 Vitest, 25 Playwright en local (3 exemples × 4 polices × 2 thèmes sans écart signalé). Doc : `docs/LECTEUR.md`.
- Écarts : route sœur `/scenario/preparer` plutôt que modifier `/scenario/valider` ; lecteur chargé côté client seulement (MathJax lit sa version par un `require` dynamique : `PACKAGE_VERSION` défini avant) ; Playwright lancé avec Edge installé (`channel: msedge`) pour éviter le téléchargement de Chromium ; vitesse de test 10× / 25× ajoutée sur la page de dev seulement.

## S05 — 29/11/2026 — Variables animées (Claude Code)
- Horloge des variables (`web/src/lib/board/vars.ts`) : `set`, `animate` (`smooth` / `linear`), `clock` (borne, `rate: 0`), mouvements qui continuent d'un temps à l'autre ; valeurs = fonction pure du temps de la leçon, donc retour en arrière, recommencer et vitesse déterministes. Jumeau Python `clock.py` et fixtures croisées `vars.json`.
- Rendu fluide : éléments mémorisés, textes ancrés qui suivent leur élément (`translate`), courbes à domaine lié sur grille fixe, valeurs vivantes redessinées quand le nombre affiché change, MathJax en cache et préchauffé, contrôle des boîtes aux sondes des mouvements, mesure images/s sur `/dev/lecteur`. 60 images/s à 1× sur les trois scènes (build de production).
- `tex.py` : encre des barres agrandies de MathJax (1,5 × leur boîte), plus de décalage de `f_result`. Bug corrigé dans `validate.py` (largeur des valeurs vivantes dépendant d'une autre variable).
- Exemples : la bille glisse d'un pas au suivant ; la courbe enveloppe du pont a sa propre variable `trace`. Tests : 210 pytest, 151 Vitest, 32 Playwright en local.
- Écarts : pas de mise à jour hors React des attributs SVG (éléments mémorisés à la place, suffisant à 1×) ; fluidité sur téléphone non établie (mesure ×4 très variable) ; les mouvements s'arrêtent pendant une question.

## S05b — 29/11/2026 — Niveau visuel : fait main, détails, symboles (Claude Code)
- Trait fait main déterministe (`rough.ts`) et marge de 2 px dans l'encre du validateur ; primitives `dimension`, `guide`, `waves`, `arc`, flèche de force, dégradé et hachures ; points d'accroche `from` / `to`.
- Symboles : `header.symbols`, élément `use` développé en groupe avant validation, bibliothèque `lib:` de 33 symboles (génie civil, mécanique, général, bonhomme paramétrable), `GET /scenario/symboles`, page `/dev/symboles`.
- Nettoyage des retours S04 : mode développeur décoché par défaut, fiche sombre papier, remplissages sombres lumineux, signe moins, indice-mot LaTeX corrigé.
- Exemples cône, pont, gradient refaits, valides sans correction. Tests : 224 pytest, 157 Vitest ; Playwright non exécuté (mémoire insuffisante).
- Écarts : module `library.py` (le dossier `symbols/` porte les JSON) ; étiquettes de cote et de force = textes ancrés ; `near` n'accepte pas de point d'accroche ; le scénario corrigé renvoyé contient les groupes développés, plus les `use`.

## S05c — 30/11/2026 — Moteurs transverses (Claude Code)
- Six éléments calculés par le code : `table`, `tree`, `flow`, `timeline`, `crowd`, `icon_array` (`api/app/scenario/engines.py`), développés avant validation en morceaux ordinaires (textes `at.center`, groupes, flèches, `use`) ; révélation par parties (`draw.parts`, `reveal`), parties nommées pour `highlight`, `point`, `erase`, `near`.
- Validation : données incohérentes refusées (probabilités, variations contre le signe, produit de signes, dates, effectifs) ; traits d'un même moteur non comparés entre eux.
- Bonhomme complété (âges, sexe, poses, 10 expressions, états, 16 accessoires) ; `near` sur un point d'accroche ; titres penchés ; fiche en papier ligné.
- Exemples `probas.json` et `histoire.json`, vitrine `/dev/moteurs` (19 cas). Tests : 272 pytest, 161 Vitest, Playwright local 6/6 sur les pages touchées.
- Écarts : moteurs développés côté API (le lecteur ne les connaît pas) plutôt que dessinés comme un bloc ; contrôle morceau par morceau au lieu d'un bloc unique ; `reveal` limité à l'étape du dessin ; zone `title` déplacée de 6 px vers le bas.

## S06 — 30/11/2026 — Écran de leçon (Claude Code)
- Page `/lecon/[exemple]` : tableau en pleine page (16:9), barres fines, commandes (Passer, progression par étapes, vitesse, sous-titres, réglages ; « Explique-moi autrement » et « J'ai une question » désactivés), plein écran, raccourcis clavier, pas à pas.
- Sous-titre karaoké avec interface `WordTiming` pour la voix (S11), barre de réponse (réponse attendue en attendant S12) et historique, pile des anciens tableaux (rétraction, dérouler, rouvrir, croix, masquer), bruit de feutre synthétisé, réglages gardés dans le navigateur, téléphone en paysage et écran « Tourne ton téléphone », mouvement réduit.
- Logique de lecture partagée (`usePlayer.ts`) ; un saut arrête la boucle d'images immédiatement (test d'images/s instable corrigé).
- Restes visuels S05b : treillis lisible en sombre, formule manuscrite, « moment sous le camion », cote h vivante, « vite… / …puis lent ».
- Tests : 272 pytest, 180 Vitest, Playwright local (pages touchées, un fichier à la fois) 34/34.
- Écarts : indicateur de dev de Next désactivé (il couvrait les commandes) ; bouton « Lancer la leçon » au départ (son permis seulement après un geste) ; « ⇒ » remplacé par « donc » (absent des polices manuscrites) ; annotation du moment placée sur le triangle puis effacée (le texte au-dessus du point mobile sortait du tableau) ; fluidité sur téléphone documentée mais pas mesurée.

## S07 — 30/11/2026 — Prompt du scénario v1 et outils de recette (Claude Code)
- `docs/PROMPT_SCENARIO.md` (≈ 7 400 jetons estimés sans exemples, ≈ 12 000 avec) avec index des éléments et des symboles et exemples annexés **générés** (`cli index --write`, vérifié par la CI) ; `docs/PROMPT_REPRISE.md`.
- Recette : `cli recette` → `docs/recette/RAPPORT.md`, `scripts/recette.ps1` (validation, captures Playwright une à une, rapport), route `/scenario/recette/{NN}` et page `/lecon/recette-NN`, `docs/recette/README.md`.
- Scénario d'essai n° 1 (balance) : valide du premier coup avec 4 corrections automatiques, qui ont fait corriger le prompt (couleurs de texte, hauteur de l'encadré « À toi », `$x$`) ; ensuite 0 erreur, 0 correction. Coupure des lignes : « x ? » n'est plus coupé avant le « ? ».
- Tests : 285 pytest, 181 Vitest, Playwright local 9/9 (pages touchées, un fichier à la fois).
- Écarts : jetons estimés (pas de tokenizer hors API) ; exemples annexés `cone` et `probas` (le cône est aussi l'énoncé n° 2) ; correction de la coupure des lignes ajoutée (vue sur les captures).

## S07b — 30/11/2026 — Corrections après la recette : lecteur et validateur (Claude Code)
- Écran de leçon : barre de réponse sous le tableau, qui se réduit (16:9, en haut, centré) ; sous-titre toujours dans sa bande, caché en pause ; croix pour fermer la barre hors question ; captures de recette barre fermée.
- Tableau : cercles lisses (rééchantillonnage du trait fait main) ; LaTeX dans les étiquettes d'axes (rendu et mesure) ; titre de fiche repliée réduit ou coupé au mot ; surlignage ligne par ligne.
- Validateur : corrections « autre zone » qui gardent l'ordre de lecture, suggestion de zone qui regarde les dessins, erreurs de schéma des moteurs sur leur champ, boîte d'un moteur ou d'un `use` dans les messages, corrections décrites `champ: avant -> après` avec la nouvelle boîte ; `\top`, `\odot` acceptés ; `_origin` corrigé, index régénéré.
- Recette : 37 → 33 corrections automatiques ; 13/16 valides (03, 10, 14 tombent : leur correction cassait l'ordre de lecture, défaut relevé par le correcteur).
- Tests : 289 pytest, 183 Vitest, Playwright local (pages touchées, un fichier à la fois) 22/22.
- Écarts : critère « 16 scénarios restent valides » non tenu, volontairement (décision du chat sur l'ordre de lecture) ; rapport de recette r2 noté conservé (la commande l'écrase sans les notes).

## S07c — 30/11/2026 — Finitions du lecteur après la recette r3 (Claude Code)
- Coupure des lignes : une unité, un symbole ou un groupe de milliers ne quitte plus son nombre (ni une valeur vivante) ; une seule règle (`metrics.glue`) pour le validateur et le lecteur, liste d'unités sortie dans `units.py`.
- Formules : MathJax 4 et police ronde MathJax-Fira (décision du bloc C) à la place de MathJax 3 / TeX ; estimation `tex.py` refaite avec les métriques Fira, délimiteurs aux tailles Fira, plus de débord des barres ; calibrage 1,02 à 1,27.
- Lecteur : surlignage d'une formule ajusté à son SVG ; carte « À toi » retirée en fin de leçon ; fiche repliée dès la fin du temps qui la dessine (captures prises à la fin exacte du temps, `seekEnd`).
- Validateur : une superposition déclarée ne laisse plus un trait traverser un texte (cas « J(w) » de la 09 r3).
- Prompt : test de taille à 10 500 jetons.
- Recette sans captures : 16 corrections avant et après ; 16/16 valides avant, 14/16 après (10 et 15 : défauts réels jusque-là masqués par une déclaration).
- Tests : 298 pytest, 184 Vitest ; Playwright local 26/26 (comparaison, lecon-exemples, lecon-cone, animation, recette 12) ; CI verte.
- Écarts : critère « 16 scénarios restent valides » non tenu (10 et 15, à corriger dans le chat, scénarios hors périmètre) ; un surlignage reste jusqu'à la fin de la leçon (règle du format inchangée, mise à décider).

## S07d — 30/11/2026 — Chiffre « 1 » lisible et surlignage par étape (Claude Code)
- Chiffres : « 1 » de Shadows et de Kalam confondu avec « l » (défaut le plus fréquent de r4). Chiffres dessinés avec Handlee (90 %) pour Shadows et Patrick Hand (réduite aux chiffres) pour Kalam, par une `@font-face` de même famille limitée à 0-9 ; le validateur mesure ces glyphes aussi (`DIGIT_FONT_FILES`), sans changement de mesure.
- Surlignage effacé à la fin de son étape : lecteur (`state.ts`), rejeu du validateur (`Frame.highlights`), prompt § 5 et `SCENARIO.md`.
- Rendu : droite en pointillés ou sur un repère tracée droite ; aplat d'un repère sous ses courbes. Cassure de la courbe 16 : vient de la fonction du scénario (noté pour le prompt).
- Recette sans captures : 16/16 valides, 16 corrections avant et après.
- Tests : 302 pytest, 187 Vitest ; Playwright local 35/35 (chiffres, lecon-cone, lecteur, moteurs, recette 06 et 14).
- Écarts : cassure de 16 non corrigée (contenu, hors périmètre).

## S08 — 30/11/2026 — Génération par API, sans dépense (Claude Code)
- Adaptateurs réels derrière `CallLimiter` : Anthropic (SDK officiel, cache du prompt système, effort), Gemini (REST, niveau de réflexion), OpenRouter (Mistral Large 4, aucune conservation des données) ; une nouvelle tentative sur délai dépassé avant le 1er morceau ; fournisseur simulé.
- Registre des modèles en configuration (`api/config/modeles.toml`, prix datés et sourcés sur les pages officielles du 30/11/2026), rôles dans `.env`.
- File à priorités avec place dans la file, limites par minute avec part réservée (Anthropic × 0,5), une génération par élève.
- Boucle : premier jet, validation, reprises ciblées (2 au plus), cascade, étape retirée ou arrêt propre ; génération progressive en SSE (`POST /generation/lecon`).
- Journal des appels (table `llm_calls`, migration 0001 ; JSONL en CLI), coût par leçon et par minute.
- CLI `generer`, `comparer` (garde-fou de budget, reprise), `rapport`, `ping` ; `recette.ps1 -Dossier`.
- Ping des clés : Anthropic, Gemini, OpenRouter ok (< 0,0002 $ au total).
- Tests : 359 pytest (57 nouveaux).
- Écarts : Gemini et OpenRouter appelés en REST (httpx2, le client du SDK Anthropic) plutôt qu'avec leurs SDK ; Gemini 3.8 Flash en réflexion LOW (MINIMAL refusé par ce modèle) ; `greenlet` ajouté (SQLAlchemy asynchrone n'avait jamais été importé) ; scénarios enregistrés au format brut (la version corrigée sérialisée ne se revalide pas toujours).

## S08c — 01/12/2026 — Duo architecte / exécutant, sans dépense (Claude Code)
- Mode `duo` : l'architecte (Sonnet moyen ; Opus bas pour `duo-opus`) écrit le plan de scène en streaming, découpé au fil de l'eau ; l'exécutant (Haiku bas) écrit le JSON. Stratégie `etapes` gardée (en-tête + étape 1 dès la section « ÉTAPE 1 », puis un appel par étape en cache) ; `bloc` disponible.
- Reprises côté exécutant avec le plan de l'étape, escalade de l'étape à l'architecte, puis retrait / arrêt comme en S08 ; `header.plan` tenu par le code.
- Registre `[duos.*]`, réglages `GENERATION_MODE`, `ROLE_ARCHITECTE`, `ROLE_EXECUTANT`, `DUO_STRATEGIE` ; route et CLI (`generer`, `comparer`) ; plan gardé en `NN-<nom>.plan.md` ; coûts et délais séparés par rôle.
- Mesure simulée : 1re étape 13 à 25 s plus tôt en `etapes` qu'en `bloc`.
- Ping ok (≈ 0,00016 $). Tests : 380 pytest (21 nouveaux).
- Écarts : `re.compile` interdit par la garde anti-`eval` (motifs en chaînes) ; rythme du simulateur corrigé (granularité des `sleep` sous Windows) ; aucune modification des prompts.

## S08d — 01/12/2026 — Format « cahier », côté API (Claude Code)
- `"layout": "cahier"` : blocs écrits dans l'ordre, rangés par le code en deux colonnes (texte 920, figures 600) sur une hauteur illimitée ; figures à repère local (`figure`, `in`, `with`, `large`) ; actions `section` et `strike` ; effacer ne fait rien remonter.
- Validation : refus clairs, géométrie limitée à l'intérieur des figures, aux textes `near` et à la largeur de colonne ; corrections (figure agrandie, bloc plus petit).
- Sortie pour le lecteur : hauteur du cahier, cadre caméra par temps, figures, sections.
- Exemple `cone-cahier` ; section « Mode cahier » de `docs/SCENARIO.md` ; index du prompt avec les actions ; schéma et types TS régénérés.
- Tests : 52 nouveaux ; les 16 scénarios de la recette inchangés.
- Écarts : figures aplaties avant l'expansion (les chemins d'erreur d'un élément de figure désignent l'action aplatie, avec l'id) ; « couper un texte trop long » fait en réduisant la taille ; tests de la recette passés à 18 énoncés.

## S08e — 01/12/2026 — Lecteur « cahier » (Claude Code)
- API : boîte de chaque bloc (`cahier.blocks`) ; caméra revue sur `cone-cahier` (elle remontait 2 fois sans raison : vue gardée si elle montre déjà le bloc, l'écrit passe avant ce qui est pointé, zoom 1,3 au plus sur une figure seulement regardée ou animée) ; fiches collées rangées dans la colonne figures (refus `note_size`) ; `in` retiré de l'index du prompt en pages ; rythme d'une figure (une seule apparition) et des sections/barrés, identique en Python et en TS.
- Lecteur : cahier qui s'allonge, caméra douce (`viewBox` écrit directement), défilement libre (molette, doigt, barre) et « Suivez-moi », figures d'un coup, sections, barré au feutre, fiches posées, rendu limité à la zone vue, cadre de bloc au survol.
- Écran : plan dans la barre du haut (✓ à la fin de chaque étape), « Leçon en pause — Prêt à reprendre ? », « Je ne sais pas » sous les QCM, « Visualisation… » et « Je le dessine pour toi… » (retards simulés par `?retard=`).
- `/lecon/cone-cahier` jouable ; `recette.spec.ts` capture aussi le cahier en pleine hauteur.
- Tests : 439 pytest (7 nouveaux), 201 Vitest (12 nouveaux), Playwright : `lecon-cahier` 7/7, `lecon-cone` 4/4, `lecon-pont` 2/2, `lecon-exemples` 12/12, `lecteur` 25/25, recette cahier vérifiée sur une copie de `cone-cahier`.
- Écarts : plan sorti du tableau vers la barre du haut (sur le tableau, il couvrait le texte en cours) ; plan et reprise en cahier seulement ; génération progressive pas encore branchée au lecteur (retards simulés par l'URL).

## S08f — 01/12/2026 — Caméra vivante et figure qui suit (Claude Code)
- API : rangement du cahier temps par temps ; une figure concernée par un temps (dessin dedans, animation de ses variables, pointée ou surlignée, texte `with`, valeur `{{…}}`) glisse vers le bas à côté du bloc écrit, seulement si nécessaire, jamais vers le haut, empilée, jamais sur une autre ; sortie `glides` / `final`, blocs à la place finale, hauteur à jour (`follow.py`, `CahierFlow.glide`).
- Caméra : vue d'ensemble d'un texte avec ses figures (dézoom ≥ 0,7, le texte d'abord), zoom avant ≤ 1,4 sur une figure seule, recul `overview` à la fin de chaque section ; vue gardée si elle montre tout.
- Lecteur : mouvement et glissements du temps suivant dans la pause de fin du temps en cours (dates inchangées), recul de 1,5 s en fin de section, mouvements 0,6–1,2 s, glissement en une transition CSS.
- Tests : 457 pytest (18 nouveaux), 204 Vitest (3 nouveaux), Playwright `lecon-cahier` 8/8 (chaque temps : bloc et figures dans la vue), `lecon-cone` 4/4, `lecon-exemples` 12/12 ; captures `suit-*.png` regardées.
- Écarts : une figure ne glisse que si elle-même ne tient pas avec le bloc (critère par figure : deux figures empilées ne tiennent jamais dans une vue, le critère global les faisait bouger à chaque temps) ; le mouvement « avant la phrase » est pris dans la pause de fin du temps précédent pour garder les dates ; `block` et `figures` ajoutés aux entrées caméra pour le test ; anciens serveurs de dev (API et Next) arrêtés avec l'accord de Redouane.

## S08f2 — 01/12/2026 — Caméra « comme un prof » et figures fixes (Claude Code)
- API : figures fixes par défaut ; glissement (S08f) ou rangée côte à côte pleine largeur (réduction commune ≥ 0,75, passage à la ligne si trop large) seulement pour une évolution simultanée (figure animée pendant qu'un texte visible change avec elle ou qu'un texte s'écrit) ; sortie `glides: [{step, beat, x, y, scale}]`, `final`, `scale`.
- Caméra : temps sans écriture → la figure regardée (zoom ≤ 1,4 si seule), retour au texte au temps qui écrit ; temps qui écrit → bloc + figures qui évoluent avec lui, autres figures si tout tient (≥ 0,7), sinon `look` (la figure d'abord) ; un temps d'avance.
- Lecteur : figure déplacée et réduite par une transition CSS du groupe ; `look` avant d'écrire ; « Suivez-moi » seulement après un geste (doigt : vrai contact ≥ 10 px ; Page↑/Page↓ ajoutés) ; départ sur le premier bloc.
- `cone-cahier` : le cône reste en section 1 ; à « Regarde bien », cône et graphe côte à côte sous `h = …` (zoom 1) ; même rangée à la conclusion.
- Tests : 465 pytest, 206 Vitest, Playwright `lecon-cahier` 9/9, `lecon-exemples` 12/12, `lecon-cone` 4/4 ; captures `prof-*.png` regardées.
- Écarts : un serveur API d'une session précédente (port 8000, sans rechargement) a d'abord servi l'ancienne mise en page aux tests Playwright ; arrêté avec l'accord de Redouane, tests refaits. Écran vide et « Suivez-moi » de la vidéo non reproduits ; seul chemin trouvé (pointerup au doigt perdu) neutralisé.

## S08g — 01/12/2026 — Style du cahier et mise en valeur (Claude Code)
- API : `bold` sur `text` / `list` / `section` (titres en gras par défaut) et `**…**` dans un texte ; mesure en gras (graisse 700 de Caveat et Lexend par `fontTools.instancer`, gras simulé +4 % ailleurs) ; chaque mot ferme son gras dans les lignes résolues.
- Actions `circle`, `underline`, `mark`, `box`, `tick` (`models.Mark`, `marks.py`) : cible = élément, `moteur.partie` (pièces réunies par l'expansion des moteurs) ou morceau de texte (`text`, `nth`) ; refus clairs ; pièces par ligne calculées par l'API (`layout.marks`, `spans`), contrôle « reste dans sa figure / sa colonne » (12 px), jamais compté comme chevauchement ; poids 0,6 / 0,5 / 0,6 / 0,7 / 0,3 (Python = TypeScript) ; la caméra va voir la cible.
- Lecteur : tableau toujours en papier clair (réglage « Tableau sombre »), Caveat par défaut (ancien défaut migré), encre #2B2B2B, gras (700 ou simulé étiré), tracés faits main des cinq mises en valeur (fluo sous le texte), remesure des morceaux avec la police choisie.
- Caméra : 60 px gardés au-dessus du bloc écrit quand il tient avec eux (`VIEW_TOP_ROOM`), comptés dans le zoom d'une vue d'ensemble.
- `cone-cahier` : « **conique** », « **Cherché** » ; dh/dt entouré ; « elle diminue » au fluo ; r/h souligné ; ✓ après la solution ; résultat encadré ; valide sans correction.
- Tests : 491 pytest (26 nouveaux, `tests/test_marks.py`), 218 Vitest (12 nouveaux, `marks.test.ts`), Playwright `lecon-cahier` 10/10, `lecon-cone` 4/4, `lecon-exemples` 12/12, `lecteur` 25/25 ; captures `style-*.png` et `cahier-plein.png` regardées (soulignement d'une formule d'abord dans les dénominateurs : corrigé, placé sous l'encre).
- Écarts : coches posées sur la solution (pas de liste de plan dans le cahier : le plan se coche déjà dans la barre du haut) ; `box` et `text` refusés ensemble ; la marge haute de la caméra ne vaut que si le bloc tient avec elle. Site Next de dev (port 3000) arrêté avec l'accord de Redouane.

## S08h — 01/12/2026 — Prompt v5 en service, génération en direct, rapport en cahier (Claude Code)
- Prompt v5 (cahier) en service (`docs/PROMPT_SCENARIO.md`, ≈ 9 075 jetons sans les exemples), v4 archivé ; exemples `reservoir` et `probas-cahier` annexés, valides sans correction, calculs refaits à la main et par le validateur : aucune erreur ; jouables sur `/lecon/reservoir` et `/lecon/probas-cahier`. Gabarit de reprise v2 sans zones.
- Génération en direct : `/lecon/nouvelle?enonce=…` lit le flux SSE de `/generation/lecon`, prépare la leçon partielle à chaque étape (`/scenario/preparer?partiel=1`) et la joue ; « Visualisation… » à la fin de ce qui est reçu, fin après la dernière étape ; attente et échec affichés.
- Bug de rangement trouvé en regardant la capture : une figure `large` qui glisse couvrait le texte écrit sous le texte qui change (`reservoir`, « À droite : … ») ; elle passe maintenant sous tout le texte écrit ; test générique sur les exemples cahier.
- Comparaison : simulé en cahier avec le v5, `tous` = 18 énoncés, synthèse avec durée moyenne et $ / min de leçon, modèles des passes précédentes gardés ; rapport : capture `plein` en cahier.
- Tests : 502 pytest, 230 Vitest, Playwright `lecon-nouvelle` 3/3, `lecon-cahier` 10/10 (2 échecs intermittents au démarrage, verts en relance), `lecon-exemples` 16/16 ; `comparer --simule` (haiku 18 + sonnet 8) et `recette.ps1 -Dossier` (2 leçons, 4 captures chacune) vérifiés.
- Écarts : « Je le dessine pour toi… » reste simulé (le flux n'envoie que des étapes entières) ; `comparer --simule` vérifié dans un dossier temporaire (un journal simulé dans `comparaison-v5` aurait compté dans le budget de 4 $) ; anciens serveurs API et Next arrêtés avec l'accord de Redouane.

## S08i — 01/12/2026 — Formules manuscrites, papier crème, bloc en marge (Claude Code)
- Méthode : glyphes de la police manuscrite de l'élève mis dans les tables de MathJax (mise en page MathJax conservée, sortie SVG synchrone) ; délimiteurs agrandis, signes racine et traits de fraction redessinés au feutre dans leur boîte ; symboles absents en MathJax-Fira ; Lexend imprimé. CHTML / KaTeX écartés (foreignObject, largeurs fausses, poids), mise en page maison trop longue. Comparaison des 12 formules dans `docs/recette/formules-manuscrites.html` / `.png`.
- API : glyphes générés depuis les fichiers de police (`handmath.py`), mesure par caractère = la plus large de Fira et des polices manuscrites, calibrée sur les boîtes réelles des 4 polices (≤ 40 % au-dessus de la plus large) ; `cone` zone `q` +8 px.
- Papier crème #FBF8F1 (lecteur, contraste) ; `aside` en marge (fiche partagée par les `aside` consécutifs, item en cours au fluo léger, coche à la section suivante) ; prompt v5 complété (≈ 9 300 jetons sans exemples) ; `reservoir` avec « Au programme » en marge.
- Correctif : cache des polices de `metrics.py` (préparation à froid 31 s → 2,3 s, cause des « socket hang up » au démarrage des tests).
- Tests : 579 pytest, 237 Vitest, Playwright `lecon-cahier` 11/11, `lecon-exemples` 16/16, `lecon-cone` 4/4, `lecteur` 25/25, `chiffres` 1/1, `lecon-nouvelle` 3/3 ; captures regardées (reservoir, gradient et équation de la mesure Haiku).
- Écarts : « Au programme » de `reservoir` refait en 5 items (= les 5 sections, règle du même rang) et ses `tick` retirés ; captures de la mesure faites sur une copie hors de `comparaison-v5` (non modifié) ; mes propres serveurs de test arrêtés ; aucun serveur préexistant.

## S08j — Se déplacer librement sur le cahier (01/12/2026)
- Navigation libre en cahier : glisser (souris, doigt), molette / Maj + molette, Ctrl + molette et pincement (zoom 0,5 à 2 centré sur le pointeur), clavier ; bord élastique, inertie ; barre de défilement retirée ; « Suivez-moi » inchangé (geste de l'élève seulement, retour doux). Clic simple gardé (QCM, cadre de bloc, boutons) ; un glisser parti d'un bouton ne le déclenche pas.
- Suites de S08h : formulaire de `/lecon/nouvelle` ; carte « Réessayer la suite / Terminer la leçon » après une leçon en direct arrêtée, reprise côté API (`resume`).
- Non fait : point 5 (formules manuscrites plus grandes et plus grasses), reporté (budget).
- Écart : ← / → restent temps précédent / suivant ; le déplacement horizontal au clavier passe par Maj + ← / →.
- Tests : 587 pytest, 248 Vitest, Playwright `lecon-cahier` 13/13 (test de style S08g adapté au fond autour du cahier), `lecon-nouvelle` 6/6.
- Avant la session : les modifications non commitées de la branche `comparaison-v5` (deux `RAPPORT.md`, `journal.jsonl`) ont été mises de côté dans un `git stash` pour pouvoir passer sur `main`.


## S08k — Génération au fil de la leçon (API) — 01/12/2026
- Fait : session de leçon au fil côté serveur (`api/app/generation/fil.py`) : début (en-tête + étape 1, en flux), suite une étape d'avance, étape préparée jetée et réécrite quand la réponse change la donne, mini-étape pour une question, modes interactif / exposé, plan mis à jour, reprises puis escalade par étape, journal avec l'étape (migration 0002) ; format forcé (`forced.py`, sorties structurées, `format_force` par modèle) ; routes `/generation/fil`, `/suite`, `/question` ; prompt § 2 et `docs/PROMPT_SUITE.md` ; modèle simulé au fil.
- Mesure simulée : ≈ 3,2 s par étape, début ≈ 10 s.
- Pas fait (budget) : mise en page sans trou, lecteur, `comparer --fil`, Playwright → S08k2.
- Tests : 606 pytest (19 nouveaux).


## S08k2 — Leçon au fil : mise en page, lecteur, mesure simulée — 01/12/2026
- Mise en page au fil : `/scenario/preparer` reçoit `fil.sans_solution` ; solution non montrée sans place, place de « À toi » reprise par le bloc suivant ; scénarios complets inchangés.
- Début coupé dès l'étape 1 lue et valide ; usage journalisé en arrière-plan à la fin du flux. Suite rendue périmée par un appel plus récent : `{"type": "stale"}`.
- Lecteur `/lecon/nouvelle` sur `/generation/fil` (`fil.ts`) : suite au début de chaque étape, rappel après la réponse, étape réécrite remplacée, « J'ai une question » → mini-étape, Interactif / Exposé (formulaire et barre du haut), plan mis à jour, attente « Visualisation… » tant que la suite peut changer ; `usePlayer.decide` ne saute plus cette attente.
- `comparer --fil [--sans-format-force]` avec l'élève simulé, `SYNTHESE-FIL.md`.
- Tests : 614 pytest (dont 	est_duo de chronométrage, intermittent en local, vert en CI), 253 Vitest, Playwright `lecon-nouvelle` 7/7 (réécrit pour le fil), `lecon-cahier` 14/14 (1 échec intermittent connu, vert en relance seul).
- Écarts : « Voyons ça… » non fait (pas de voix avant S11) ; le générateur valide toujours avec le rangement complet ; aucun serveur préexistant sur 8000 / 3000.

## S08l — Fiabiliser Haiku, préparer la mesure au fil — 01/12/2026
- Corrections automatiques des figures (`validate.py`) : figure trop petite même agrandie → repère local agrandi et figure montrée réduite (`Figure.fit` ≥ 0,7, glissement d'échelle pour le lecteur) ; étiquette `center` décalée hors d'une autre étiquette, hors de la bande balayée par un objet animé, ou ramenée dans sa figure ; étiquette `near` : autres côtés puis écart plus grand (testé). `tests/test_fixes.py` (8 cas).
- Prompt § 3 et § 6 : 4 à 6 min (exercice), 3 à 5 (notion), 6 à 10 étapes de 3 à 6 temps, une figure pour deux sections en sciences et IA ; ≈ 9 650 jetons sans exemples. Durée estimée par la voix (`pace.py`) : avertissements dans le rapport complet et dans `SYNTHESE-FIL.md`.
- Formules manuscrites (reste de S08j) : Caveat × 1,15 et graisse 560, symboles de secours × 0,9 sur la ligne de base, prime de f′ décalé (c'est le prime de MathJax-Fira qui est affiché, pas celui de Caveat : le décalage est fait dans `math.ts`) ; fixture et planche avant / après.
- Carte « Gribou n'a pas pu finir ce tableau… » aussi après 45 s d'attente sur « Visualisation… » ou une préparation en échec.
- `comparer --fil --alterner-format` (9 énoncés avec format forcé, 9 sans), vérifié en `--simule` sur les 18 énoncés.
- Tests : 626 pytest, 254 Vitest, Playwright `lecon-nouvelle` 9/9, `lecteur` 25/25, `lecon-cahier` 14/14 (« cadre au survol » intermittent, vert seul). Le test « J'ai une question » échouait avec ces changements (mini-étape de 0,3 s à vitesse 10, ratée entre deux sondages) : rendu déterministe en retenant la suite après `q1`.
- Aucun serveur préexistant sur 8000 / 3000. Mesure réelle non lancée (commandes dans `docs/ETAT.md`).

## S08n — Cahier en largeur : 3 zones — 01/12/2026
- Fait depuis `main` sans S08m (pas encore faite).
- Rangement en trois zones (calculs 624, figures 560, marge 320) : `aside` et fiches en marge, `large` sur figures + marge ou `"plein"`, sections sous les calculs sauf si la première figure / le premier `aside` ne tient pas, rangée d'évolution à côté du texte, figures de 600 réduites à la zone.
- Lignes des blocs coupées avec la police de l'élève (`/scenario/preparer?police=`, Caveat par défaut ; le lecteur l'envoie et prépare de nouveau quand elle change) ; largeur contrôlée avec la plus large ; blocs +10 %.
- Bug `prefix_width` (formule avec espaces) corrigé.
- Prompt § 4 / § 5 à jour (≈ 9 840 jetons sans exemples), `cli index --write`.
- Captures avant / après dans `docs/recette/trois-zones/`. 08-titrage (mesure v5 au fil) désormais refusée : formule trop large pour les calculs.
- Tests : 645 pytest, 255 Vitest, Playwright `lecon-cahier` 15/15, `lecon-nouvelle` 9/9, `zones` 3/3. Aucun serveur préexistant sur 8000 / 3000 ; l'API de `main` lancée pour les captures « avant » a été arrêtée.

## S08m — Haiku au fil : corrections après la mesure — 01/12/2026
- Faite après S08n, depuis `main` (qui la contient).
- Escalade réparée (HTTP 400 « assistant message prefill », énoncé 04) : réglage `prefill` par modèle (`false` pour Haiku, Sonnet, Opus 5.5), conversation de l'escalade de l'étape 1 close par le message de reprise ; garde-fou `ProviderPrefillError` dans l'adaptateur Anthropic.
- `format_force = false` partout ; `comparer --fil` suit la configuration (`--format-force`, `--sans-format-force`, `--alterner-format` restent).
- Texte des erreurs (5 × 300 caractères) dans `journal.jsonl` et `llm_calls` (migration `0003`) ; `SYNTHESE-FIL.md` : 10 erreurs les plus fréquentes.
- Message Suite : rappel « 3 à 6 temps, 15 à 25 mots », étapes trop courtes citées.
- Recette au fil : `sans_solution` dans `fil.json`, servi par `/scenario/recette/NN`, « Continuer » à ces questions dans `recette.spec.ts`.
- Caméra : dézoom au plus 0,85 (suite de S08n, 02-cone).
- Corrections automatiques de format : non faites, faute des messages réels (à décider après la mini-mesure).
- Tests : 659 pytest, Playwright `recette` 1/1 (leçon simulée au fil), `lecon-cahier` 15/15, `zones` 1/1. Aucun serveur préexistant sur 8000 / 3000. Mini-mesure non lancée (commandes dans `docs/ETAT.md`).

## S08o — Derniers réglages de Haiku au fil — 01/12/2026
- Depuis `main` à jour (S08m et S08n fusionnées), d'après la mini-mesure `comparaison-v5-fil2` (journal avec le texte des erreurs).
- Escalade `sonnet-bas` par défaut ; `max_tokens` 8 000 par étape, 12 000 pour le début.
- Corrections automatiques : `text` retiré d'une mise en valeur sur une formule ; JSON presque valide réparé à la main (au fil) ; figures qui grandissent de tous les côtés (origine déplacée `shift` / `origin`, lue par le lecteur) et par leurs étiquettes ; points d'un dessin un peu négatifs et morceaux de moteurs laissés à la géométrie.
- Longueur : plan minimal 7 / 6 étapes (une reprise de l'en-tête), étape de moins de 3 temps reprise ; simulateur complété pour rester valide (18/18 en `--simule`).
- Tests : 692 pytest, 255 Vitest, Playwright `lecon-cahier` 15/15, `zones` 1/1, `origine` 1/1. Aucun serveur préexistant sur 8000 / 3000. Mesure de contrôle non lancée (commandes dans `docs/ETAT.md`).

## S08p — Petites corrections après la mesure de contrôle — 02/12/2026
- Depuis `main` à jour, d'après `comparaison-v5-fil3` (`SYNTHESE-FIL.md`, `journal.jsonl`).
- Corrections automatiques : JSON suivi de texte en trop (premier objet gardé), `overlaps` remonté à l'étape (temps ou élément), `id` avec majuscules / `__` normalisés avec leurs références (`app/scenario/slips.py`), morceau de texte trouvé sans espaces, guillemets typographiques ni `**`.
- Erreurs d'appel : message « provider: … » dans `error_messages` pour tout appel en `erreur` ; début au fil en échec noté `erreur`, avec les caractères reçus ; réponse vide nommée.
- 08 : flux arrêté après son début (60 s sans morceau), sans reprise possible du début : rattrapage à décider.
- Prompt § 6 : courbe pour une grandeur qui évolue, circuit / montage dessiné avec ses symboles (≈ 9 950 jetons). Énoncé 2 : cuve cylindrique couchée.
- Tests : 708 pytest (15 nouveaux). Aucun fichier `web/` touché : Vitest et Playwright non relancés, aucun serveur lancé.

## S11 — Voix : adaptateurs et échantillons à comparer — 02/12/2026
- Depuis `main` à jour (après S08p). Documentations officielles lues par des agents (Gemini, Speechify, Inworld) ; Google Cloud refusée (identifiants et prix de mémoire, à vérifier par `cli voix lister`).
- Adaptateurs Gemini TTS (API Interactions), Google Cloud TTS, Speechify, Inworld derrière `tts.py` et le limiteur ; registre `api/config/voix.toml` (12 voix, prix, horodatage) ; table `tts_calls` (migration 0004).
- `cli voix lister` / `cli voix echantillons` (codes aléatoires, clé à part, coûts, budget, reprise, `--lecon reservoir`, `--simule`) ; routes `/voix/*` ; page `/dev/voix` (écoute à l'aveugle, notes, export, révéler, classement).
- Tests : 730 pytest (22 nouveaux), 259 Vitest (4 nouveaux), Playwright `voix` 1/1. Aucun appel payant ; aucun serveur préexistant sur 8000 / 3000.


## S11c — La voix dans les leçons — 02/12/2026
- Depuis `main` à jour (prompt `docs/sessions/S11c.md` présent seulement sur `origin/main`). Doc Speechify lue par un agent : pas de balise de langue (seulement `<break>`, `<prosody>`, `<sub>`, `pronunciations`) → rien pour les termes anglais.
- Restes de S08p : début sans en-tête → nouvelle tentative puis escalade ; casse de la première lettre d'un morceau de texte ; leçon 15 : la recette comptait les éléments d'une figure mise à plat dans la limite de 12 actions par temps.
- API : texte à dire (`speech.py`), recalage des mots, cache par empreinte (fichiers + `tts_cache`, migration 0005), `LessonVoice` (synthèse par étape en priorité 3, temps sans son en cas d'échec), routes `…/voix/{étape}`, `…/cout`, `/voix/lecon/{hash}`, `tts_calls` avec leçon et élève ; `comparer --fil --voix`.
- Web : durée d'un temps = audio + 0,3 s, karaoké réel, `<audio>` synchronisé (vitesse, pause, retour, « Passer »), attente de la voix sur la pastille existante, réglage « Voix ».
- Tests : 759 pytest (29 nouveaux), 270 Vitest (11 nouveaux), Playwright `lecon-nouvelle` 11/11 (2 nouveaux), `lecon-cahier` 15/15. Serveurs 3000 / 8000 déjà lancés depuis ce dépôt, réutilisés. Aucune dépense ; mesure réelle (≈ 0,10 $) laissée à Redouane.


## S11d — Les 4 tuteurs, le démarrage parlé, la longueur selon la difficulté — 02/12/2026
- Depuis `main` à jour (`git pull` : prompt `docs/sessions/S11d.md` et mesure du 02/12). `cli voix lister --fournisseur speechify` (gratuit) : 53 voix françaises ; ajout de `lea-agent` et `baptiste-agent` (voix « agent », comme Romain et Isabelle), timbre à vérifier à l'oreille.
- Tuteurs : registre `api/config/tuteurs.toml` (Léa, Hugo, Inès, Samuel ; caractère, aperçu, 29 relances, défaut Samuel), `app/voice/tutors.py` ; ton envoyé après le prompt commun (`LLMRequest.system_extra`, 2e bloc système avec son propre point de cache chez Anthropic, concaténé ailleurs) ; routes `GET /voix/tuteurs`, `GET /voix/tuteurs/{id}/dire/{clé}` (priorité 1 si absente du cache), `POST /generation/fil/{id}/tuteur` (voix redite pour les étapes déjà prêtes, ton à la prochaine étape) ; `cli voix relances`.
- Démarrage parlé : `_debut` (« Voyons ça… » + énoncé, 1re phrase et « Je lis le reste avec toi au tableau. » au-delà de 400 caractères) et `_plan` (« D'abord…, puis…, enfin… ») ; web : fiche avec l'énoncé et la phrase dite, étape 1 lancée seule après.
- Longueur : `header.length` (`court` / `moyen` / `long`), cibles 1,5–3 / 3–4 / 4–6 min, plan minimal 4 / 5 / 7 au fil ; étape de 2 temps acceptée (avertissement), 1 temps refusé.
- Moins de reprises : traits droits d'une figure qui se rejoignent en un coin (cas `w_*` de l'énoncé 06) ; morceau qui coupe une formule → formule entière ; valeur vivante écrite avec un autre format.
- Tests : 783 pytest (24 nouveaux), 277 Vitest (7 nouveaux). Playwright **non relancé** : le serveur API déjà lancé sur 8000 avait l'ancien code et son arrêt a été refusé.

## S11e — Corrections de la voix dans le lecteur (02/12/2026)
- Depuis `main` à jour, branche `s11e-voix-lecteur`. Aucune dépense (tests simulés).
- Défauts 1 et 2 reproduits d'abord en Vitest sur l'ancienne logique (faux `<audio>` chargé en 500 ms, durée réelle un peu plus longue qu'annoncée) : début sauté par la correction de dérive, fin rejouée ou coupée.
- `VoiceClock` (`web/src/lib/lesson/voiceClock.ts`) : le temps d'un temps dit démarre à `playing` et suit `currentTime` ; attente de 2 s au plus (pastille), puis sans son ; recalage seulement au début d'un passage (après un saut) ; jamais de relecture dans le même passage ; audio suivant préchargé dans un 2e élément. Branché dans `usePlayer` (option `voiceClock`).
- Reprise automatique après une réponse (`answer-flow.ts`) : relance dite en entier, 0,8 s, puis solution (QCM faux, réponse libre, « Je ne sais pas ») ou suite ; 0,8 s après la dernière phrase d'une solution. « Continuer » caché après une réponse, gardé en pas à pas. « Voir la solution » et « Reprendre » attendent leur relance.
- Serveurs 8000 / 3000 du dépôt arrêtés par Redouane (arrêt refusé à Claude). Playwright : `lecon-nouvelle` 11/11, `lecon-cahier` 15/15, `lecon-cone` 4/4 (adaptés).
- Tests : 294 Vitest (17 nouveaux).

## S11f — Longueur et rythme des leçons (02/12/2026)
- Depuis `main` à jour, branche `s11f-longueur`. Aucune dépense (tests simulés).
- Vitesses mesurées dans les journaux de voix déjà enregistrés : Romain 3,49 mots/s en leçon (3,97 sur les échantillons courts) ; les autres voix ramenées à la leçon par le même rapport (0,88). Rangées dans `voix.toml` (`mots_par_s`).
- `pace.py` : estimation à la vitesse de la voix, écriture (14 caractères/s), pauses 0,6 / 1,2 s, passage par le plan 3 s. Cibles en mots calculées (court 250–500, moyen 500–670, long 670–1 010), données au modèle dans le prompt (section 3) et à chaque étape au fil (part de mots, déjà dit). Écart : les nombres du prompt de session (350–700…) supposaient la voix sans pauses ; avec les pauses et les passages, la même durée tient en moins de mots.
- Exemples allongés (`reservoir` en `moyen`), prompt ≈ 10 042 jetons hors exemples.
- `slips.py` : `near` / `side` / `gap` rangés dans `at`. `comparer --fil` : mots dits / visés.
- Lecteur : pauses par la session, `writeFloor`, segments `transition` (caméra → coche → annonce → retour), action `next-section`, horloge de la voix avec décalage `audio.at`, aperçu de tuteur qui met en pause.
- Serveurs 3000 / 8000 du dépôt arrêtés par Redouane. Tests : 794 pytest, 303 Vitest, Playwright `lecon-nouvelle` 11/11 (test de la voix adapté), `lecon-cahier` 15/15.

## S11g — Une pause qui tient (02/12/2026, faite en partie)
- Cause du « ça repart à 0 » : en dev, rechargement à chaud de Next (ou page rechargée) → le chargeur redemandait une leçon entière depuis l'URL ; position non gardée pour une leçon au fil. Proxy de Next en dev : 30 s au plus par requête.
- API : début écrit en arrière-plan, événements gardés (`_Feed`), `GET …/flux?depuis=N`, battement `: ping` toutes les 15 s, `GET /generation/fil/{id}` (leçon écrite), toute requête prolonge la session, 404 « expirée ».
- Lecteur : `followStart` (reconnexion sans nouveau `POST`), `?session=` dans l'URL, reprise après rechargement (état rejoué, voix du cache, « Reprendre » à la position gardée, réponses gardées), message de session expirée.
- « Ton prénom » (réglages + formulaire) : « Bonjour {prénom} ! » au début du démarrage parlé.
- Non faits (budget) : le tableau dès « Commencer » avec le « Au programme » écrit par le lecteur, la mesure du démarrage ; piste dans `ETAT.md` (« Reste de S11g »), session S11g2.
- Tests : 801 pytest, 310 Vitest, Playwright `lecon-nouvelle` 13/13, `lecon-cahier` 15/15.

## S11g2 — Directement au tableau, feutre plus doux (02/12/2026)
- Feutre : volume ÷ 4, ≈ moitié sous la voix, curseur « Bruit du feutre » (0 = coupé).
- Voix de l'étape 1 : chaque temps lu dans le flux et valide seul part en synthèse aussitôt (`StreamSplitter(beats=True)`, `LessonVoice.warm`, cache par empreinte, pas de double synthèse).
- Directement au tableau : deux étapes ajoutées par le lecteur (`accueil` : « Bonjour {prénom} ! » ; `programme` : « Aujourd'hui, on voit … » + titre, « Au programme … » + liste en marge), textes et voix de l'API (`hello`, `start`, `_debut`, `_plan`) ; plus de lecture ni de fiche de l'énoncé ; plus d'écran d'attente. Prompt § 2 : l'étape 1 reformule l'énoncé ; « Au programme » retiré du prompt et de l'exemple `reservoir`.
- Deux passages par le plan pour une étape à deux sections.
- `comparer --fil` : table « Démarrage (S11g2) » ; en simulé, silence avant l'étape 1 ≈ 3–4,5 s (surtout en attendant l'en-tête).
- Tests : 807 pytest, 316 Vitest, CI verte (run 46932703247) ; Playwright non passé (arrêté faute de mémoire).

## S11h — Le cahier en plein écran (02/12/2026)
- Point 0 : e2e sans `.env` (fournisseurs simulés forcés dans `playwright.config.ts`), fournisseur inconnu signalé au démarrage de l'API, erreur au départ d'une leçon affichée (« Le tuteur n'a pas pu démarrer la leçon. Réessaie. »). Cause de l'échec du 1er test de `lecon-nouvelle` : la leçon démarre seule depuis S11g2 (aide `begin()`). Corrigés : question posée pendant l'accueil perdue ; échec d'écriture affiché comme « Gribou n'a pas pu finir ce tableau » ; test « Au programme » de `reservoir` obsolète.
- Plein écran pour les leçons en cahier : plus de barres ni de cadre 16:9 ; `screenView` (caméra aux proportions de l'écran, texte hors des zones couvertes, échelle plafonnée sur écran large, papier sur les côtés), bornes du glisser avec `Edges`. Commandes en pilules flottantes (haut gauche / haut droite / Gribou / bas centre / bas droite), plus discrètes après 4 s. Carte « Leçon en pause ». Téléphone : pilules compactes, commandes secondaires dans les réglages.
- Accueil en deux phrases (variantes `relances.accueil` par tuteur, en cache) : silence moyen avant l'étape 1 ≈ 1,0 s en simulé (S11g2 ≈ 4 s).
- Tests : 810 pytest, 328 Vitest ; Playwright `lecon-cahier` 17/17, `lecon-nouvelle` 14/14, `lecon-cone` 4/4.
- Écarts : la carte de pause se retire quand l'élève déplace le cahier (sinon elle bloquait le glisser au centre) ; un test de `lecon-cone` rendu robuste (« Passer » sur une étape à question montre d'abord sa case) ; rien à mettre à jour côté captures de référence (non versionnées).

## S09 — Photo ou PDF d'exercice → énoncé (02/12/2026)
- Images dans le module d'adaptation (`LLMMessage.images`, Anthropic / Gemini / OpenRouter / simulé / fake), doc « Vision » lue.
- `app/entree/` : fichiers (JPG, PNG, WebP, HEIC, PDF ; texte extrait, scans et figures en image ; 10 pages, 20 Mo, choix des pages), lecture Haiku puis Sonnet bas en secours (doute, JSON invalide, LaTeX refusé, échec), JSON validé, coût par appel ; stockage en mémoire le temps de la leçon, empreinte seule dans les journaux.
- `POST /entree/lire` ; `POST /generation/fil` avec `lecture` : bonjour pendant la lecture, événements `lecture` et `choix`, énoncé avec données et figures décrites, coût de la lecture dans la leçon.
- Web : « Photo / PDF », « Prendre une photo », glisser-déposer, champ « Pages », carte de choix des exercices, vignette « Ton document ».
- `comparer --fichier`, commandes de mesure « Après S09 » ; `docs/recette/entrees-locales/` ignoré par git.
- Tests : 834 pytest, 335 Vitest, Playwright `entree-photo` 4/4 et `lecon-nouvelle` 14/14.
- Écarts : la carte de choix s'affiche au tableau (après « Bonjour ») plutôt qu'avant, pour que la lecture se fasse pendant l'accueil ; le titre lu n'est dans la pilule que jusqu'à l'en-tête du modèle.

## S09b — Lecture plus fiable et moins chère (02/12/2026)
- LaTeX : `\triangleq`, `\longleftrightarrow`, `\intercal` acceptés ; conversions (`\coloneqq`, `\argmin`, `\R`, `\bm`, `$$…$$`) dans `app/entree/latex.py` ; paquet MathJax `boldsymbol` ajouté (`\boldsymbol` était accepté mais pas affiché) ; une reprise Haiku avec l'erreur avant Sonnet.
- Lecture : le texte extrait d'un PDF entre tel quel ; le modèle recopie les pages en image, découpe par repères, met la correction à part (donnée au tuteur, jamais à l'élève), décrit les figures ; contrôle de couverture ≥ 95 % (reprise, puis texte brut) ; l'escalade reçoit le même message.
- « Une notion » depuis un document : tout le texte devient la source de la leçon, sans carte de choix.
- `comparer --fichier` : reprise, escalade, secours, couverture ; mesure « Après S09b » (≈ 0,05 $).
- Tests : 860 pytest, 339 Vitest, Playwright `entree-photo` 4/4.
- Écarts : le texte avant le 1er exercice n'est gardé dans l'énoncé (et compté dans la couverture) que s'il fait au plus 1 500 caractères ; libellé « Pages du cours » en mode « Une notion ».

## S09c — Exercices, cours et correction distingués (02/12/2026)
- La lecture classe chaque bloc du document (`exercice`, `cours`, `correction`, `autre`) ; seuls les exercices deviennent des exercices et la carte de choix ; une correction rejoint son exercice ; la couverture compte tous les blocs.
- Le cours du document devient la source des leçons « Mon exercice » (notations et méthodes du professeur, sans le recopier), jamais envoyé à la page.
- Prompt de lecture : 4 types et un exemple court ; mesure « Après S09c » (≈ 0,05 $).
- Tests : 870 pytest (10 nouveaux, dont les 3 vrais extraits du TD : 1, 1 et 2 exercices).
- Écarts : une ancienne réponse sans `kind` reste lisible (tout est exercice) ; un document sans exercice en « Mon exercice » reste un seul exercice.

## S10 — Word, slides, texte, pages web et YouTube (02/12/2026)
- Word (texte, tableaux, équations Office → LaTeX), diapositives (texte, notes, images utiles, 30 au plus) et fichiers texte dans la même lecture que les PDF ; pages « image intégrée » pour les images qui peuvent porter une figure ou des formules.
- Pages web récupérées par le serveur avec protection des adresses privées (vérifiées après la résolution, à chaque redirection et à la connexion), texte principal et formules en LaTeX, erreurs claires et « colle le texte ».
- YouTube : lien envoyé à Gemini (basse résolution, 0,15 image/s, 60 min au plus ou extrait), résumé structuré puis lecture habituelle ; cache par vidéo et extrait ; minutes comptées (1 par tranche de 5 min) affichées avant et enregistrées avec le coût ; secours « colle la transcription ».
- Web : « Fichier », « Lien », minutes comptées avant une vidéo, Début / Fin, texte collé en secours, « 🎬 Ta vidéo » pendant la leçon. `comparer --lien` ; mesure « Après S10 » (≈ 0,15 $).
- Tests : 917 pytest, 343 Vitest, Playwright `entree-photo` 7/7 et `lecon-nouvelle` 14/14.
- Écarts : aucune nouvelle dépendance (ZIP et XML lus par la bibliothèque standard, HTML par `html.parser`) ; équation Word non simple gardée en texte « [formule] » plutôt qu'en image (pas de rendu sans LibreOffice) ; durée de vidéo sans clé lue sur la page publique ; `POST /entree/video` ajouté pour afficher la durée comptée avant de lancer.

## S10b — N'importe quel lien, forfait par lien (02/12/2026)
- Lien reconnu d'après l'adresse puis le type annoncé : YouTube (comme S10), fichier vidéo / audio (téléchargé 200 Mo au plus, envoyé à Gemini par son API de fichiers via le module d'adaptation et le limiteur, résumé, supprimé chez Gemini et chez nous, résumé gardé par empreinte), document (20 Mo, lecture habituelle), page HTML (texte principal). Mêmes protections des adresses privées.
- Page d'un site vidéo sans texte : « Je ne peux pas lire cette vidéo depuis ce site : colle sa transcription, ou envoie le fichier vidéo. » ; aucun flux caché récupéré.
- Forfait : vidéo 5 min (0 si déjà en cache), texte 0 (`LIEN_VIDEO_FORFAIT_MIN`, `LIEN_TEXTE_FORFAIT_MIN`) ; règle par tranche retirée. Web : type reconnu affiché, « Cette vidéo comptera 5 min de ton temps ».
- Tests : 932 pytest, 345 Vitest, Playwright `entree-photo` 8/8.
- Écarts : fichier vidéo de plus de 60 min sans extrait → la 1re heure lue (pas de refus : sa durée n'est connue qu'après le téléchargement) ; fichier audio envoyé entier ; `POST /entree/lien/info` ajouté (alias général de `/entree/video`).

## S10c — Lecture : corrections après la mesure réelle de S10 (03/12/2026)
- Cause des 85 % sur le .pptx trouvée en simulé : « Diapositive N », titres seuls et pastilles hors blocs (96 % pour un découpage correct), et une correction listée avant l'exercice 2 (87 %). Habillage hors couverture ; blocs remis dans l'ordre du document.
- Secours partiel : couverture basse après la reprise → blocs du modèle gardés, texte non couvert rangé dans le bloc précédent de la même page, sinon dans le cours (`fallback` `"partiel"` / `"total"`).
- Pages PDF en image pour une vraie figure seulement (≥ 8 % de la page ou ≥ 200 px sur le grand côté, logos répétés à part ; tracés ≥ 40 et ≥ 8 %). Limite de sortie selon la taille (2 500 + 1 200 par unité, 16 000 au plus), reprise « coupée ».
- Notion ≠ exercice (prompts de lecture et vidéo) ; 0 exercice → leçon sur la notion en « Mon exercice », avec « Je n'ai pas trouvé d'exercice dans ton document : je t'explique sa notion. »
- `WEB_USER_AGENT` avec contact ; 401 / 407 « demande une connexion », 403 « refuse la lecture automatique » ; `raw` par appel dans `comparer` ; fichier audio borné à 60 min (MP3 / WAV coupés ici, sinon `endOffset`).
- Tests : 954 pytest (22 dans `test_s10c.py`). Web inchangé : pas de Playwright.
- Écarts : seuil d'image 200 px sur le **grand** côté au lieu de 150 px de côté (une formule en image de 420 × 119 px dans le TD doit rester lue) ; images répétées sur plusieurs pages ignorées (non demandé) ; habillage compté à part plutôt qu'un bloc `autre`.

## S12 — Répondre au tuteur : jugement, micro, Interactif / Exposé, main levée (03/12/2026)
- Jugement d'une réponse (`app/generation/judge.py`, `POST /generation/fil/{id}/reponse`) : le code d'abord (choix, nombre avec tolérance, expression) ; bonne valeur avec mauvaise unité ou à moins de 5 % → « presque » ; une phrase, un choix écrit en phrase ou un nombre illisible → `ROLE_ECHANGES` (Haiku), JSON strict `verdict` / `ce_qui_manque` / `relance`, la relance dite dans la voix de la leçon (priorité LIVE). La réponse est une donnée (balises `<reponse>`, balise fermante neutralisée) ; un verdict du code n'est jamais demandé au modèle. Coût au journal (`role=echanges`) et dans `/cout`.
- Lecteur : juste → relance et suite ; presque → ce qui manque, un essai de plus ; faux → indice puis solution ; hors sujet → « Revenons à la question… », encadré ouvert ; plafond `ECHANGES_MAX` (30) → « On a beaucoup échangé : je continue la leçon ». Le verdict part avec les événements à l'étape suivante (« presque juste », « hors sujet »).
- Micro (`speech.ts`) : Web Speech `fr-FR`, texte intermédiaire dans la barre, envoi après 1,5 s de silence (réglage) ; secours MediaRecorder (60 s) → `POST /generation/fil/{id}/transcrire` → `STT_PROVIDER` (`mistral` : Voxtral Mini Transcribe 3, 0,0035 $/min ; `fake` en test), audio jamais gardé ; permission refusée → message, la barre texte reste ; le tuteur se tait pendant l'écoute.
- Interactif / Exposé : « Arrêts » retiré du formulaire ; en Exposé, l'encadré « À toi » est suivi de sa solution sans arrêt ni barre. Main levée (✋, touche H) : fin de phrase (3 s au plus), barre + micro, réponse orale courte par `POST /generation/fil/{id}/main`, reprise (20 s sans rien : reprise).
- `comparer --fil` : table « Jugements (S12) » (élève qui répond en phrase).
- Tests : 972 pytest (17 dans `test_judge.py`), 358 Vitest, Playwright `reponses` 5/5, `lecon-nouvelle` 14/14, `lecon-cahier` 17/17.
- Écarts : le QCM cliqué reste corrigé dans le navigateur (même règle que `check_answer`, sans appel) ; en Exposé la question n'est pas reformulée en « Que vaut … ? C'est … » à l'oral : l'encadré s'affiche et la solution est dite ; le choix de « Gribou pose les questions » et de la voix reste en S12b.

## S12b — Gribou pose les questions, avec sa propre voix (03/12/2026)
- Registre `[gribou]` dans `config/tuteurs.toml` (`app/voice/gribou.py`) : voix (ou `GRIBOU_VOIX`), 12 phrases d'entrée, 6 réactions par verdict ; même voix quel que soit le tuteur.
- Doc Speechify lue : pas de voix jeune en français ; `<prosody pitch>` appliqué par Simba 3.5, balises non facturées. Champ `hauteur` dans `voix.toml`, SSML dans l'adaptateur Speechify, empreinte du cache avec la hauteur. 6 candidates `gribou-*` (Léa, Isabelle +25 / +45 %, Baptiste, Augustin +50 %), provisoire `gribou-isabelle-45`.
- `cli voix gribou` (échantillons à l'aveugle, série « gribou » de `/dev/voix`) ; `cli voix relances` pré-génère les 36 phrases de Gribou. Routes `GET /voix/gribou`, `GET /voix/gribou/dire/{clé}`, `GET /generation/fil/{id}/gribou/{étape}` (la question, formules en mots, coût dans la leçon).
- Lecteur : réglage « Gribou pose les questions (Interactif) », activé par défaut ; entrée + question par Gribou, sa réaction au verdict, puis le tuteur reprend (ce qui manque, solution) ; Gribou dessiné en code (repos, question, content, perplexe), sautille et grandit à 1,15×, bulle « ? » ; sous-titre marqué « Gribou ». Coupé ou Exposé : comme S12.
- Tests : 982 pytest (10 dans `test_s12b.py`), 367 Vitest (9 dans `gribou.test.ts`), Playwright `reponses` 7/7, `lecon-nouvelle` 14/14, `lecon-cahier` 17/17.
- Écarts : la question de Gribou s'ajoute (≈ +1 % de voix) au lieu de remplacer celle du tuteur, qui ne la disait pas ; échantillons et phrases ≈ 0,016 $ et 0,015 $ (prompt : ≈ 0,01 $ chacun) ; aucune dépense réelle pendant la session.

## S13 — L'élève intervient à tout moment : coupure, écoute continue, réponse orale ou au tableau (03/12/2026)
- Décision d'intervention (`judge.decide`, Haiku de `ROLE_ECHANGES`, JSON `forme` orale / tableau / recentrer, `dit`, `suite` garder / réécrire ; mots de l'élève entre `<eleve>`) ; `POST /generation/fil/{id}/intervention`, `GET …/intervention/etape` (mini-étape 1 à 4 temps écrite par `FilGenerator.ask` : reprises, escalade `sonnet-bas`) ; `/main` passe par ce chemin ; plafond commun ; `/cout` liste les interventions.
- Étape préparée gardée après une mini-étape (son plan reprend la mini-étape) ou jetée si `reecrire` ; événement `intervention` transmis à l'étape suivante ; un changement de mode ne réécrit plus l'étape préparée.
- Lecteur : `interrupt.ts` (`stopPoint` d'après l'horodatage des mots : fin de phrase ≤ 2 s, sinon virgule ≤ 2 s, sinon fondu 150 ms ; `VoiceDetector` ; `isEcho` ; `startVoiceWatch` avec annulation d'écho), `VoiceClock.setVolume` / `fadeOut` ; déclencheurs ✋, H, 🎤, lettre tapée, voix ; voix du tuteur à 50 % quand l'élève parle déjà, reconnaissance lancée tout de suite ; fausse alerte ou écho → reprise ; 🎙️ couper le micro (mémorisé), phrase à la 1re fois, micro refusé → écoute coupée ; phrase d'attente `tableau` en cache ; « Nouvelle voix à la prochaine étape. »
- `comparer --fil` : une intervention par leçon (calcul / hors sujet), table « Interventions (S13) ».
- Tests : 993 pytest (`test_s13.py` 10), 381 Vitest (`interrupt.test.ts` 12, `voiceClock` +2), Playwright `reponses` 9/9, `lecon-nouvelle` 14/14.
- Écarts : mini-étape jouée à la fin de l'étape en cours (pas au milieu) ; pas de tampon circulaire d'≈ 1 s (le premier mot peut manquer) ; `processLocally` non activé ; « J'ai une question » garde son chemin ; aucune dépense réelle.

## S13b — « Explique-moi autrement » et actions sur un bloc (03/12/2026, en partie)
- API : `ask` généralisé (`question`, `autrement`, `expliquer`, `simple`, `exemple`), approches cumulées par étape d'origine, contrôle « Autrement » (2 à 5 temps, figure ou nombre), coupe d'une étape `explain` entre deux temps (`qNt`) validée des deux côtés ; routes `…/autrement`, `…/bloc` ; forme `autrement` dans la décision ; contenu du bloc en donnée ; tout compte dans `ECHANGES_MAX`.
- Phrases d'attente `autrement` pour les 4 tuteurs.
- Lecteur : bouton « Autrement » (fin de phrase puis attente de la mini-étape), « J'ai une question » par l'intervention, barre d'actions au survol / appui long cachée pendant « À toi », trait vers le bloc, réducteur et voix coupés.
- Tests : 1002 pytest, 388 Vitest, Playwright `lecon-nouvelle` 14/14 + 1 `fixme`.
- Écarts : l'étape coupée ne se joue pas encore dans le lecteur (e2e en `fixme`) ; placement à côté du bloc non fait (trait seulement) ; table `comparer --fil` non faite ; pas d'e2e de la barre. Suite en S13c.

## S13c — L'étape coupée jouée dans le lecteur (03/12/2026, en partie)
- Cause du refus lue dans la réponse de `/scenario/preparer?partiel=1` : la tête de l'étape coupée gardait des chevauchements déclarés (`overlaps`) avec des éléments dessinés après la coupe (`radius`). `_split` répartit maintenant les chevauchements entre tête et reste ; le faux serveur des e2e aussi.
- Lecteur : la coupe se joue (tête gardée, `q1` dès la fin du temps en cours, puis `q1t`) ; la voix de l'étape coupée n'est plus redemandée (`cutVoice`).
- Format forcé : champ `approche`.
- Tests : 1004 pytest (+2), 388 Vitest, Playwright `lecon-nouvelle` 17/17 : « Autrement » sorti du `fixme`, 2 tests de la barre d'actions.
- Écarts : placement à côté du bloc et table `comparer --fil` non faits (budget de la session) : S13d.

## S13d — Retours de l'essai réel : un seul micro, couper à l'oral, main levée en fin d'étape, un tuteur qui réagit comme un prof (03/12/2026)
- Écoute continue : cause trouvée (`pause(false)` appelé à chaque rendu remettait le détecteur à zéro pendant que le tuteur parlait) ; `AudioContext` repris tout de suite et au geste suivant ; seuils réglables et gardés dans le navigateur ; page `/dev/micro` (niveau, pic, seuil, état, voix détectée, texte reconnu) ; mesure dans `window.__griboardMic`.
- Trois façons d'intervenir : parler → arrêt net puis reprise au début de la phrase ; écrire → fin de phrase ; lever la main → fin de l'étape, « Tu as une question ? » (nouvelle situation des 4 tuteurs), « non » / 20 s → on continue. Un seul micro 🎙️ (🎤 retiré), transcription dans la barre pendant « À toi » et les interventions ; Firefox : enregistrement arrêté au silence.
- Lecteur synchronisé : mini-étapes et restes ne comptent plus dans « Étape N sur M », les points, le plan ni le « Au programme » (`sync.ts`).
- Gribou ne réagit plus après la réponse (lecteur, `tuteurs.toml`, `cli voix relances`, route) ; le tuteur réagit.
- Intervention « comme un prof » : accueil varié (jamais le précédent), réponse avec les mots de l'élève, vérification « C'est plus clair ? » (≈ 4 s ; « non » → autre explication), transition dite à part ; relances et mini-étape au même ton.
- Message de 3 s en haut quand un réglage prend effet ; « Voici Léa » quand la nouvelle voix arrive.
- Tests : 1010 pytest, 400 Vitest ; Playwright `micro` 2/2 (faux micro + fichier audio), `reponses` 11/11, `lecon-nouvelle` 17/17, `lecon-cahier` 17/17.
- Écarts : écoute continue réservée aux leçons au fil (elle gênait la pause d'une leçon toute faite, cause exacte non trouvée) ; transition synthétisée après la réponse (≈ +0,5–1 s) ; une question pendant l'accueil reste gardée jusqu'à l'étape 1 (S11h) ; aucune dépense réelle.

## S13e — Retours de l'essai réel (suite), en partie (03/12/2026)
- Démarrage : cause trouvée par mesure (proxy `rewrites` de Next en dev qui compresse et retient le flux SSE jusqu'à sa fin) ; en-têtes `no-transform` / `X-Accel-Buffering` sur les flux ; e2e « plan en 8 s → tableau en < 1 s ».
- Onglet caché ou page quittée : pause, feutre suspendu, micro relâché, Gribou et phrases arrêtés (`away.ts`, `FeltSound.stop`, `onAway`).
- Passages par le programme : aller 0,8 / pause 0,4 / coche 0,5 / annonce / retour 0,8 / pause 0,3 s (`PASSAGE`).
- Une étape d'avance demandée ≈ 15 s avant la fin de l'étape (`ahead.ts`, `onStepNearEnd`, `NEXT_PUBLIC_FIL_AVANCE_S`) ; plus de rangée de points dans le cahier.
- Plafond des commandes de voix compté par lancement (`spent_now`).
- ✋ seul (« J'ai une question (lever la main) »).
- Tests : 1011 pytest, 406 Vitest ; Playwright `lecon-nouvelle` 19/19, `lecon-cahier` 17/17, `lecon-cone` 4/4.
- Non faits (budget de la session) : nouvelle voix de Gribou, entourage des formules, restes de S13c, attente sur le programme, mesure `llm_calls`.

## S13f — Voix de Gribou (gribou2), entourer une formule (03/12/2026, en partie)
- Série « gribou2 » : 8 candidates Gemini (avec style), Google (Chirp 3 HD, Neural2 + 4 demi-tons), Speechify Léa ; pas d'ElevenLabs. Prix et coût par leçon dans `couts.md` et sur `/dev/voix` après « Révéler » : toutes les voix dépassent 5 % d'une leçon (0,0045 à 0,009 $).
- Entourages : la cause était la géométrie (ellipse w/2 + 10 : coins hors de l'ellipse) ; boucles qui contiennent les coins, sur l'encre réelle des formules, resserrées entre voisines ; même calcul côté API ; contrôle dans le navigateur ; e2e `entourage` avec capture.
- Tests : 1018 pytest, 412 Vitest, Playwright `entourage` 2/2, `lecon-cahier` (style) 1/1.
- Non faits (budget) : décalage du bloc suivant, restes de S13c, attente sur le programme, mesure de l'avance, `TRANSITION_S`.

## S13g — Derniers restes de l'écran de leçon (03/12/2026, en partie)
- `ACTIONS_REDOUANE.md` : les 34 commandes `python -m app.scenario.cli` passent le vrai parseur ; deux espaces réservés `<…>` (refusés par PowerShell) remplacés, `cd api` ajouté à une commande.
- Mesure de l'avance (journal `llm_calls`) : leçon simulée (7 étapes) arrêtée pendant s3 → s1 à s4 écrites, **1 étape écrite jamais jouée**, 0 jetée. Leçon réelle la plus récente avec journal (`comparaison-voix-s11f`, 4 leçons jouées jusqu'au bout, règle d'avance d'avant S13e) : **7 étapes écrites puis jetées** (2, 2, 2, 1 : la suivante réécrite après une question ou une réponse fausse), aucune laissée à la fin. L'impression de « 3 étapes perdues » venait des réécritures.
- Attente sur le programme : quand l'étape qui manque ouvre la section suivante, la caméra attend sur le « Au programme », l'item suivant surligné (`waitsOnPlan`, `planAhead`) ; le passage qui suit coche sans retour en arrière.
- `pace.TRANSITION_S` 3 → 3,8 s ; cibles de mots `court` 250-490, `moyen` 490-660, `long` 660-980 ; prompt mis à jour.
- Formule entourée sous une formule entourée : descend juste assez pour que les deux boucles gardent leur forme de départ (`_room_for_loops`) ; `data-loop-tighter` sur le SVG, vérifié en e2e.
- Tests : 1018 pytest, 414 Vitest ; Playwright `entourage` 2/2, `lecon-nouvelle` 19/19.
- Non fait (budget) : point 6 (restes de S13c : placement à côté du bloc, table « Autrement et actions »).

## S13h — Gribou rejoint la question et réagit (03/12/2026, en partie)
- Gribou réagit au verdict (6 phrases en cache par verdict, `[gribou.reactions]`), le tuteur dit la suite sans second « Bravo » (`withGribou`, consigne `JUDGE_GRIBOU` au juge, `without_reaction`).
- Gribou quitte son coin en sautillant pour se poser à côté de la bulle « À toi » (à droite, à gauche, au-dessus ou en dessous, jamais sur l'interface), suit la caméra, revient quand la réaction est dite (`gribou-place.ts`).
- Question de Gribou fabriquée dès l'arrivée de l'étape ; pas prête ≈ 3 s après l'entrée : le tuteur la dit (`?par=tuteur`) ; sous-titre estimé.
- `TRANSITION_S` 4,2 s : cibles `court` 240-490, `moyen` 490-650, `long` 650-970.
- `ACTIONS_REDOUANE.md` « Après S13h » : un seul essai complet regroupé (saut à ski) et les deux mesures.
- Tests : 1022 pytest, 427 Vitest, Playwright `reponses` 10/10, `lecon-cahier` 17/17.
- Non fait (budget) : point 5 (restes de S13c).

## S13i — Retours du 2e essai réel (03/12/2026, en partie)
- Écho : tout ce que dit l'application (tuteur, Gribou, relances) passe par `spoken.ts` : seuil relevé pendant que ça joue, transcription qui reprend un texte dit dans les 3 dernières secondes ignorée (intervention et réponse).
- Gribou surgit au bout de la dernière phrase du tuteur avant « À toi » (`gribouCue`), se met en route 0,8 s avant ; phrase d'entrée et son préchargés à l'arrivée de l'étape ; question pas prête → écrite tout de suite ; relance du tuteur préparée pendant la réaction ; trois délais affichés en `?dev=1` (non mesurés en réel).
- Étape 2 demandée dès le début de l'étape 1 ; `comparer --fil` : colonnes « attente entre étapes » (médiane / max) et « attente 1→2 ».
- Niveau : champ du formulaire retiré (il envoyait « lycée » par défaut, même pour un sujet de master) ; `niveau` dans l'en-tête, trouvé par le modèle ; règles licence / master dans le prompt v5 ; longueur au moins `moyen` en licence, `long` en master (`level_header`).
- « Une notion » puis « Mon exercice » = même plan : **cause** — revenir au formulaire puis relancer est une navigation côté client, le chargeur restait monté et déjà démarré, l'ancienne leçon restait. Chargeur remonté pour chaque demande (`LessonKey`) ; prompt réécrit par mode et rappel du mode dans le message.
- Micro : calibrage sur la pièce (médiane de la 1re seconde calme), 200 ms de voix ; `/dev/micro` « Calibrage automatique ».
- Prénom contrôlé (noms et mots interdits, variantes, lettres seulement) dans l'API et le navigateur.
- Tests : 1030 pytest, 440 Vitest ; Playwright `reponses` (5 tests touchés) verts, `lecon-nouvelle` 19/19.
- Non fait (budget) : point 7 (TD entier) et point 8b (contenus interdits), voir « Reste de S13i ».

## S13j — Retours de l'essai complet (03/12/2026, en partie)
- Point 3, **cause trouvée** : l'API ne « validait » l'étape jouée qu'à la demande de l'étape suivante (≈ 15 s avant sa fin) ; avant, `playing` était faux : « je comprends pas » devenait un simple « D'accord » dit, une question au tableau une phrase d'annonce, et « Autrement » renvoyait 422. `FilGenerator.playing` valide l'étape préparée (intervention, Autrement, bloc). Et « je comprends pas » était classé `orale` par le prompt : toujours `autrement` maintenant. Une réponse au tableau se joue tout de suite après le temps en cours (plus à la fin de l'étape), sans « je reprends » avant.
- Point 1 : écoute « sonde » : la voix lance la reconnaissance sans couper le tuteur ; les premiers mots qui ne sont pas un écho coupent ; plus d'attente de 2 s ; transcription non affichée pendant qu'on parle.
- Point 2 (en partie) : fin de parole après 600 ms sans nouveau mot, « D'accord… » en cache (situation `ecoute`) pendant que Haiku décide, délais en `?dev=1`.
- Points 5, 6, 7 : un seul « Bonjour » (après la carte : « Parfait, on attaque l'exercice N ! ») ; phrases d'accueil sans « exercice », mode rappelé aux interventions et au prompt Notion ; phrases de Gribou et « D'accord… » préchargés au début.
- Tests : 1037 pytest (7 nouveaux), 445 Vitest ; Playwright `micro` 2/2, `reponses` 11/11, `lecon-nouvelle` 19/19.
- Non fait (budget) : point 4 (tableau annexe), streaming de Haiku et reformulation en premier (point 2), mesure du démarrage (point 5).

## S13m — Tableau annexe, réponse en streaming, démarrage mesuré (04/12/2026)
- Point 1 : une mini-étape d'intervention (`q1`) est mise en page par l'API sur une page à part loin sous le cahier (`ANNEX_Y0`), la caméra de l'API ouvre la page puis rend la vue d'avant ; `cahier.annexes` ; navigateur : papier et titre au feutre, saut de caméra, animation d'ouverture et de fermeture, déplacements bornés à la page, caméra remise en direct à l'ouverture ; pile « Tes questions (N) » ; plus de trait vers le bloc ; prompts des mini-étapes : rien du cahier visé.
- Point 2 : `POST …/intervention/flux` (NDJSON) : `forme`, puis `reformule` (texte et voix faite pendant que Haiku continue), puis la réponse ; `reformule` en premier dans le JSON de décision ; page « en attente » ouverte dès que la forme est connue (titre, trois points) ; délai « → reformulation » en `?dev=1`.
- Point 3 : « démarrage : clic → tableau · → contenu » en `?dev=1` (le mode développeur suit du formulaire à la leçon). Plan préparé pendant la lecture : pas fait.
- Tests : 1043 pytest (9 nouveaux dans `test_s13m.py`, 1 adapté dans `test_s13d.py`), 451 Vitest (6 nouveaux) ; Playwright `lecon-nouvelle` 19/19 (« Autrement » instable sous charge, vert seul), `reponses` 11/11, `micro` 2/2. `test_duo::test_etapes_shows_the_first_step_sooner_than_bloc` échoue sur cette machine avec ou sans S13m.

## S13n — Arrêts expliqués, écriture muette plafonnée, plus de dézoom (04/12/2026)
- Point 1 : la carte d'arrêt dit le cas et la raison exacte (`stop.ts`), console et journal de l'API (`POST …/incident`) ; « Réessayer » refait la mise en page quand c'est elle qui a échoué ; guetteur de gel dans un *worker* (`freeze.ts`). Gel non reproduit en simulé (tableau 4 × 4 en étape 1, étape 2 demandée au début, avec et sans voix : tâche la plus longue ≤ 70 ms).
- Point 5 : au plus 1,5 s d'écriture muette par temps (`withWriting`, `clock.with_writing`) ; fixtures `vars.json` régénérées. Prompt v5 : dire ce qui s'écrit longtemps, grille en figure, processus animé sur la figure existante.
- Point 3 : « Au programme » au même zoom, plus de recul de fin de section.
- Non faits : points 2, 4, 6, 7, 8, 10, 11 et la partie format du 9 (budget).
- Tests : pytest 1047 (3 nouveaux dans `test_s13n.py`, 1 adapté dans `test_s11f.py`), Vitest 452 (1 nouveau, 2 adaptés) ; Playwright `s13n` 2/2, `lecon-nouvelle` 19/19 (« Autrement » instable en série, vert seul), `lecon-cahier` 17/17 (2 adaptés : recul de fin de section retiré, vitesse 3 pour les pilules calmes).

## S13o — Arrêt « 12 actions » corrigé à la source, vitesse ×1,25, page annexe jamais muette (04/12/2026)
- Ajout prioritaire de Redouane : cause réelle d'un arrêt (`at most 12 actions per beat` à la préparation) : les étapes renvoyées déjà développées comptaient chaque pièce de moteur ; corrigé (`of` sur les pièces, groupes de symboles compris), découpage des temps trop chargés en temps muets, même fonction de préparation dans le fil avec reprise.
- Point 0 : vitesse ×1,25 ; mini-étape au tableau qui n'écrit rien reprise, réponse orale si la page n'arrive pas ; pas de question « À toi » pendant une page annexe.
- Non faits : points 1 à 8 (budget).
- Tests : pytest 1051 (4 nouveaux, 1 remplacé dans `test_engines.py`, fixture `test_judge.client` sur une seule boucle), Vitest 454 (2 nouveaux) ; Playwright `lecon-nouvelle` 18/19 en série, « Autrement » vert seul.

## S13p — Reste de S13o : démarrage, feutre, Gribou à l'oral, micro, objectifs (04/12/2026)
- Point 0 : pas de journal de l'essai ; e2e `s13p.spec.ts` : une réponse au tableau annexe écrit des traits visibles dans l'annexe pendant la voix, puis 4 étapes sans gel ni carte d'arrêt (tâche la plus longue 69 ms).
- 1 bis : phrases d'attente `accueil` du tuteur, variées et en cache, quand le plan ou l'étape 1 tardent (e2e avec plan retardé de 9 s).
- 2 : bruit du feutre qui suit le trait (`strokeAt` : frottement par lettre, silence sur les espaces et levers, plus doux sur la ponctuation, variation par lettre ; rampe courte).
- 3 : question de Gribou redemandée si elle revient sans son ; voix de secours `gribou-isabelle-25` côté API (`voix_secours`).
- 4 : la voix de l'élève par-dessus le tuteur n'est plus apprise comme écho ; seuil pendant la voix borné (×2,5 le seuil calme) ; micro rouvert seul si son flux s'arrête.
- 5 : réponse à une question en 2 ou 3 temps. 7 : `objectifs` dans l'en-tête, annoncés dans « Aujourd'hui, on voit … », règle du prompt.
- Non faits : 6, 8, et une partie de 1 bis, 4, 5 (voir ETAT).
- Tests : pytest 1054, Vitest 460 ; Playwright `s13p` 2/2, `micro` 2/2.

## S13q — Reste de S13p : ouvertures contrôlées, page annexe en fenêtre, écoute continue (04/12/2026)
- Point 0 : pas de journal d'essai donné ; rien à corriger d'abord.
- 0 bis : test des ouvertures extrêmes par la vraie préparation (`test_s13q.py`). **Trouvé** : `header.plan` et `steps` plafonnés à 20, or le navigateur ajoute 2 étapes d'ouverture et chaque question 1 ou 2 mini-étapes : une leçon longue avec des questions pouvait s'arrêter (« at most 20 items »). Plafond porté à 48 (`STEPS_MAX`, le prompt borne toujours le modèle à 4–10 étapes) ; titre d'un document lu coupé à 120 caractères dans l'en-tête provisoire (`opening.ts`). Toutes les phrases en cache des tuteurs tiennent dans un temps.
- 1 : page annexe en fenêtre (≈ 66 %, cahier figé et assombri derrière, plein écran sur téléphone droit) ; croix, Échap, clic dehors : `leave` du lecteur saute la mini-étape, caméra rendue au cahier, `DELETE …/intervention/etape` annule l'appel en cours (plan remis comme avant). E2e `s13q.spec.ts` 2/2 (fermée en ≈ 120 ms).
- 2 : reconnaissance « sentinelle » active pendant toute la voix du tuteur (micro ouvert), décision sur les mots (écho ignoré), relancée à sa fin ; le détecteur ne fait que baisser la voix 1,5 s. E2e `s13q-ecoute.spec.ts` : tuteur arrêté 88 ms après les premiers mots.
- 5 (1 bis de S13o) : « Bonjour » et la phrase d'attente sont déjà synthétisés un par un ; un échec de l'une ne rend pas l'autre muette (test).
- Non faits : 3 (annexe en streaming), 4 (tableaux par lignes, animation sur figure existante), chiffres du démarrage, plan pendant la lecture.
- Tests : pytest 1067, Vitest 462 ; Playwright `s13q` 2/2, `s13q-ecoute` 1/1, `micro` 2/2, `reponses` 10/11 (Gribou S12b instable, échoue aussi sur `main`).

## S13r — Écho du tuteur, une seule voix, petites phrases, première phrase en streaming (05/12/2026)
- 1 : anti-écho tolérant (`interrupt.ts` : clé phonétique simple du français, ≥ 60 % des mots en sons ou distance ≤ 0,4 sur un passage de ce qui a été dit ; « on voit les fêtes de pleins » reconnu comme « on voit l'effet Doppler », vraies questions jamais prises) ; fenêtre 4 s ; une fausse alerte reprend **où la voix a été coupée**, jamais au début de la phrase ; e2e `s13r.spec.ts` (voix du tuteur déformée dans le faux micro → aucune pause). **Lecteur unique** `floor.ts` : toute voix (étape, relances, réponse, Gribou) prend la parole, une nouvelle arrête l'autre, la voix d'étape attend.
- Ouverture : une seule réponse à une vraie question (plus de « Je te réponds dès le début » en boucle), les suivantes s'ajoutent à la question en attente.
- 3 : petites phrases sans modèle (`chat.ts` : « tu m'entends », « répète », « plus lentement », « attends », « merci ») avec 6 nouvelles situations en cache par tuteur ; réaction « Bonne question… » pour une question ; Haiku **sans réflexion** pour l'intervention (`no_thinking`, adaptateur Anthropic) ; **1re phrase de la réponse orale envoyée à la voix dès qu'elle est écrite** (`debut`), la voix finale ne dit que le reste ; délai « → 1re phrase de la réponse » en `?dev=1`.
- 3 bis (API seulement) : règle « oral d'abord, en montrant le tableau » dans le prompt d'intervention, champ `montrer` (ids), `tableau` (éléments déjà écrits) dans la requête ; **le navigateur n'envoie pas encore le tableau ni ne montre les éléments**.
- 2 (en partie) : cause probable de l'en-tête à 16,5 s : la réflexion adaptative de Haiku passe avant l'en-tête (journal S11f : 2 000 à 4 900 jetons de sortie pour en-tête + étape 1) ; démarrage sans réflexion (`DEBUT_SANS_REFLEXION=true`) ; phrase du titre courte (objectifs plus dits). Accroche sur le sujet : **pas faite**.
- Non faits : accroche (2), mesures simulées (2, 3), côté navigateur de 3 bis, résultats provisoires stables 300 ms (3), `/dev/live` et estimation de coût (4), point 5.

## S13s — 05/12/2026 (faite en partie)
- 0 : aucun retour « Après S13r » (rien de coché) : rien à traiter.
- 0 bis : **la base ne ralentit plus une leçon** (`api/app/db.py`) : `connect_timeout` 2 s, `pool_timeout` 2 s ; après un échec la base est **mise de côté 2 min** (aucune tentative, un seul message `database unreachable … set aside`) ; journal des appels, journal de la voix et index du cache passent par `Deferred` : écrits en tâche de fond, aucune route n'attend la base. Tests : base qui pend 3 s par écriture → voix + journal en < 1 s (le test échoue sans le correctif).
- 0 ter : **une seule phrase d'attente** au début (plus l'enchaînement S13p 0,9 s puis 3,5 s ×3, plus la 2e phrase S11h « Installe-toi… » après « Bonjour ») ; ensuite silence avec le signe « visualizing ». Entre les étapes, aucune phrase d'attente n'était dite par le navigateur (seulement à l'ouverture) : rien à retirer.
- 2 : **accroche sur le sujet** (`api/app/generation/hook.py`) : appel Haiku sans réflexion lancé au clic (160 jetons max, 2,5 s max, énoncé en donnée), dit dans la voix de la leçon (`_accroche`) ; le navigateur la demande après ≈ 0,9 s de silence (`GET …/accroche?attente=1.2`), sinon une phrase générique : **jamais les deux**. Mesure simulée chiffrée : pas faite.
- 0 quater (en partie) : réaction immédiate choisie selon ce qui est dit : « je comprends pas » → `autrement`, désaccord → `voyons`, question → `bonne_question`, sinon `ecoute` (déjà en cache pour chaque tuteur). Texte, main levée et clic : non vérifiés un par un.
- Non faits : 1 (oral d'abord côté navigateur), 3 (résultats provisoires), 4 (`/dev/live` Gemini Live, Gribou en direct, trois tons, prix Google) : budget de la session.
- e2e `s13p` « freeze » (S13p, page annexe puis 4 étapes) échoue aussi **sans** les changements de S13s : préexistant, à regarder.

## S13t — 06/12/2026 — Gribou en direct (Gemini Live), en partie
- Point 0 : aucun retour de l'essai « Après S13s » : rien à traiter.
- Point 1 : adaptateur `api/app/providers/gemini_live.py` (WebSocket `BidiGenerateContent`, clé en en-tête, passé par `CallLimiter.stream` : place tenue pendant l'échange, nouvel essai sur 429/5xx avant `setupComplete`, échange plafonné à `LIVE_MAX_S`) ; route `/live/ws` (un échange par connexion : audio PCM 16 kHz ou texte reconnu, renvoie la voix PCM 24 kHz, les transcriptions et le coût) et `/live/tons` ; trois tons dans `[gribou.tons]` de `tuteurs.toml` ; consignes avec le sujet et le tableau en **données**. Page `/dev/live` : ton, mini-tableau, Gribou qui vient près du tableau et sautille en parlant, délai « fin de parole → 1er son », coût de chaque échange, estimation pour une leçon. Leçon : réglage « Gribou répond en direct (essai) » (désactivé par défaut) + ton ; une intervention orale part alors vers Gribou (texte reconnu), le tuteur reprend à la fin ; en cas d'erreur, le tuteur répond.
- Prix lus le 06/12/2026 sur la page officielle (ai.google.dev → aistudio.google.com/docs/pricing), `gemini-4-live` : audio écouté 0,005 $/min (3 $/M), audio dit 0,018 $/min (12 $/M), texte en entrée 0,75 $/M. Leçon avec ≈ 2 min d'échanges (1 min élève, 1 min Gribou, 6 échanges) ≈ 0,030 $ par Gemini Live, contre ≈ 0,030 $ pour 2 min actives aujourd'hui (Haiku + Speechify, 0,015 $/min) : **coût voisin** ; dans la leçon (texte envoyé, pas d'audio écouté) ≈ 0,025 $.
- Bogue trouvé par l'e2e : le `onopen` du WebSocket était branché après l'attente du micro (le `start` pouvait se perdre) : corrigé.
- Points 2 à 5 non faits (budget) : voir `docs/ETAT.md`, « Reste de S13t ».

## S13u — 07/12/2026 (en partie)
- Point 0 : Gemini Live retiré de la leçon (réglage, chemin de réponse, bulle) ; `LIVE_ENABLED=false` : route `/live` non montée ; tons de `/dev/live` déplacés dans le code (`BUILT_IN_TONES`), `[gribou.tons]` retiré de `tuteurs.toml`. Gribou pose les questions selon le niveau (`gribouByLevel`), choix explicite gardé (`gribouChoisi`).
- Interruptions — causes trouvées : (1) pendant une réponse (« answering »), l'écoute continue était arrêtée (`sentinelOn` exigeait `!hand`) et `interrupt` refusait toute parole : le tuteur continuait par-dessus l'élève ; (2) une pause de 600 ms au milieu d'une phrase envoyait la question et la réponse démarrait pendant que l'élève parlait encore. Corrigé : `floor.studentSpeaks` coupe et bloque toute voix tant que des mots arrivent, l'écoute tourne aussi pendant la réponse et la coupe (numéro de réponse, `onHush` côté chargeur), deux morceaux d'une même question sont recollés, fin de parole 700 ms, journal `window.__griboardBarge` en `?dev=1`. e2e `s13u.spec.ts` : 3 paroles, 3 arrêts, aucune voix pendant qu'il parle.
- Vitesse : `debit_speechify = "+15%"` (SSML `prosody rate`, doc Speechify lue le 07/12/2026), dans la clé du cache, `mots_par_s` × 1,15 ; `BASE_PACE` 1,15 sur l'horloge du lecteur.
- Tableau annexe : règle du prompt d'intervention (calcul à plusieurs étapes, schéma, ou demande de l'élève) ; « On reprend ? » en fin de page annexe (pause de fin d'étape sélective, 5 s, « Attends » / « On reprend », réponses dites ou tapées).
- « Expliquer ça » sur un calcul : chaque passage, une ligne par opération, la règle à côté. Règle « méthode complète » + exemple du placement de pôles (prompt ≈ 10 800 tokens, plafond du test porté à 11 000) ; énoncé 19 (retour d'état).
- Points 1 à 4 non faits (budget) : voir `docs/ETAT.md`, « Reste de S13u ».

## S13v — 07/12/2026 (en partie)
- Oral d'abord côté navigateur : `boardItems` envoie les éléments dessinés (id, type, texte court ; textes d'une figure joints à la figure) avec l'intervention ; `montrer` → caméra sur chaque bloc, dans l'ordre, cadre temporaire (`data-pointed`), retour au direct à la fin ou si l'élève reparle. API : `type` dans `BoardItem` et dans `<tableau>` ; simulateur : question sur un élément du tableau → `orale` + `montrer`.
- Réponse préparée dès les résultats provisoires (`early.ts`) : envoi après 300 ms de mots stables, annulé si la phrase continue, rejouée (`Tape`) à la fin de parole seulement si le texte final est le même (`sameQuestion`) ; recollage des deux morceaux gardé (`composed`).
- Réaction en cache dès le clic sur une action (`onReact`, `clickToReaction`).
- Speechify en streaming : existe, sans temps des mots ; non branché.
- Points 3 (e2e), 4 et 5 non faits (budget) : voir `docs/ETAT.md`, « Reste de S13v ».

## S13w — 07/12/2026 (en partie)
- Écho de l'essai sans casque : cause trouvée et reproduite (`s13w.test.ts`) : un premier mot mal reconnu coupait, puis plus de filtre ; filtre « sac de mots » qui jetait les questions de l'élève. Filtre en ordre (`orderedMatches`, `studentWords`), appliqué avant tout affichage.
- Coupure moins sensible (`BargeGate` : 2 mots ou un mot tenu 600 ms, jamais « euh »).
- Suite fixe après une coupure (`cutflow.ts`), journal `__griboardFlow`.
- À l'oral, rien dans la barre (`voiced`), « Je t'écoute… » seulement.
- Réaction en cache seulement si elle colle (`reactionTo` → `null`), reformulation non dite si elle répète la réaction.
- e2e `s13w.spec.ts` : la boucle cible, délais mesurés.
- Points 4 (API) et 5 non faits (budget) : voir `docs/ETAT.md`, « Reste de S13w ».

## S13x (début) — 07/12/2026
- Branche `s13x-retours`. Le prompt avait grossi sur `origin/main` (point 0 bis prioritaire) ; arrêt au budget de tokens après une partie du 0 bis.
- Micro : bruit de fond suivi en continu, réglage de `/dev/micro` ignoré en leçon hors `?dev=1`, seuil à peine relevé quand le tuteur parle.
- Coupure : fin de parole 1,3 s (2 s si la phrase continue), 3 mots pour couper le tuteur qui parle, écoute toujours relancée, journal copiable en `?dev=1`.
- Tests : Vitest 529 verts (dont 8 nouveaux) ; e2e `s13w.spec.ts` instable (1 vert sur 3), les autres e2e de coupure non lancés. Reste : voir « Reste de S13x » dans `ETAT.md`.

## S13y — 07/12/2026
- Branche `s13y-micro` (depuis `s13x-retours`, non fusionnée). Le micro : coupure fiable sans casque, écho sur tous les chemins, réglage sur la vraie pièce.
- Écho : seulement une suite d'au moins 3 mots consécutifs du tuteur (ou la phrase entière si elle est plus courte) ; un filtre unique (`studentFilter`) pour les deux entrées du micro (coupure, et « À toi » / correction / Gribou / page annexe / « C'est plus clair ? ») ; la correction dite est connue du filtre (c'était le texte affiché, pas le texte dit).
- Une phrase qui n'a pas coupé pendant que l'élève parlait coupe à la fin de parole (jamais jetée). Écoute morte : 3 causes corrigées (objet mort après un échec immédiat, repli sur un enregistrement de 60 s après une erreur réseau, résultat après la fin).
- La reconnaissance de Chrome écoute notre piste micro (`start(piste)`, annulation d'écho) quand le navigateur l'accepte ; sinon sa propre capture.
- `?dev=1` : « Enregistrer 60 s », fichier à ranger dans `docs/recette/micro-locales/` (ignoré par git) ; `npm run micro:rejeu`. Espace maintenu (ou 🎙️ appuyé) : écoute sans filtre, envoi au relâchement.
- API : appels d'intervention annulés hors des 30 échanges, 60 appels par leçon, 3 réponses jetées par question, mini-étape d'une réponse jetée annulée, ligne « annule » dans le journal du coût ; prompt : la réponse ne recommence pas comme la réaction.
- Tests : pytest 1104 verts (5 nouveaux) ; Vitest 544 verts (15 nouveaux + 3 du rejeu) ; e2e `s13w` 10 verts de suite, `s13y` (3 tests) vert. Voxtral temps réel non branché (trop cher pour le plafond) : chiffres dans `ETAT.md`.

## S13z — 07/12/2026
- Branche `s13z-lecon`. Faite en partie : points 1 à 3 ; point 4 non reproduit ; points 5 à 8 non commencés (budget de tokens).
- Programme redit : « On va voir quatre choses : … » ; cause : le correctif du 04/12 le remplaçait par « N parties, je les écris dans la marge » dès que les titres étaient longs.
- Figures : `empty_figure` (rectangle seul ou figure sans rien) et `same_figure` (deux figures identiques) refusées par le validateur ; règle du prompt pour la grille de pixels, le filtre, la carte de caractéristiques et le pooling.
- Étape suivante : un échec passager est retenté une fois sans rien montrer (carte après 2 échecs) ; exception de `/suite` journalisée avec son type ; relais de dev de Next à 180 s.
- Un lancement = une génération : e2e `s13z-lancement.spec.ts` vert sans correction ; cause du double lancement non trouvée.
- Tests : pytest 1113 verts (9 nouveaux) ; Vitest 547 verts (3 nouveaux) ; e2e `s13n` 3 verts, `s13z-lancement` 1 vert. Reste : voir « Reste de S13z » dans `ETAT.md`.

## S13zb — 07/12/2026
- Point 0 : limite du prompt du scénario à 12 000 jetons sans exemples.
- Point 1 (sans e2e) : règle « la demande au mot près » (exemple U_p) dans le prompt, énoncé de recette 20 ; champ `plan` de la réponse d'intervention ; `FilGenerator.replan` réécrit la suite du plan (ids des étapes jamais jouées repris, étape préparée jetée) et met en tête de l'étape suivante un temps écrit par le code qui barre les lignes inutiles du « Au programme » (`strike` avec `items`, nouveau champ du schéma) et écrit les nouvelles dans une 2e liste de marge ; le navigateur garde les premières lignes du programme, redemande l'étape suivante et lit les coches à travers les listes en sautant les lignes barrées.
- Non fait (budget) : e2e du point 1, points 2 à 4. Voir « Reste de S13zb » dans `ETAT.md`.
- Tests : pytest 1116 verts (3 nouveaux) ; Vitest 551 verts (4 nouveaux) ; aucun e2e lancé.

## S13zc — 07/12/2026
- Branche `s13zc-lecon`. Fin de S13zb, points 1 à 4 faits.
- e2e du plan qui s'adapte (« non, à partir de U_p ») : vert sans correction du code.
- Page annexe : ≈ 85 % de l'écran ; page et assombrissement ensemble (plus de fondu depuis le noir, page d'attente à la même taille avec un voile) ; « On reprend ? » dans la fenêtre (il recouvrait la barre), annulé par une touche, du texte ou l'écoute ; la fin de page attend « On reprend ? » même si la suite n'est pas écrite.
- Une question écrite à une pause (fin de page annexe, fin de leçon) passe par l'intervention (avant : « Bientôt… », rien d'envoyé) ; après la fin, une étape ajoutée est jouée, puis la leçon se termine à nouveau.
- Test « Exemple » réparé (titre compté deux fois à cause du cahier figé derrière la fenêtre).
- Tests : Vitest 552 verts ; e2e `s13zc` (3), `s13q` (2), `lecon-nouvelle` (19) verts ; `s13u` rouge déjà sur `main` (micro). Reste : voir « Reste de S13zc » dans `ETAT.md`.

## S13z2 — 07/12/2026
- Branche `s13z2-formules`. Points 1 à 4 faits.
- Voix : les signes moins sont toujours dits (« moins 3x », « a moins b ») et les indices à la française (« U_p » → « u pé », jamais « up ») dans le texte envoyé à Speechify, questions de Gribou comprises.
- Validateur : « k fois m » écrit « km » refusé (« k·m ») ; « etc. », « ainsi de suite », « et tout » refusés à l'écrit et à l'oral ; reprise ciblée.
- Figures : au moins 2 par leçon au fil (l'étape qui ne peut plus attendre en demande une) ; `schema_situation` dans l'en-tête, l'étape 1 dessine alors le schéma de la situation, la résolution se déroule dessus (exemple du saut à ski) ; règles géographie (silhouette, capitale, drapeau) et musique (portée, figures de notes) ; énoncés 21 et 22.
- Tests : pytest 1146 verts (30 nouveaux), Vitest 552 verts ; aucun e2e (aucune page changée). Reste : voir « Reste de S13z2 » dans `ETAT.md`.

## SV1 — 08/12/2026
- Branche `sv1-voix-libres`. Points 1 à 4 faits.
- Recherche Pocket TTS (Kyutai) : `docs/recherche/voix-libres.md`. Estelle est la seule voix française prédéfinie utilisable commercialement (CC0). La 2e voix est clonée d'un lecteur CML-TTS (CC BY 4.0, dépôt « gated »). Le modèle ne donne pas le temps des mots.
- Adaptateur `pocket` (CPU, 0 $), dépendance facultative `voix-libres`, temps des mots estimés ; série « libres » de `/dev/voix` (9 phrases dont formule, termes anglais, phrase longue) ; commande `cli voix libres` avec le temps de calcul par seconde de son ; Speechify Léa et Romain avec `--reference` (≈ 0,04 $).
- Tests : pytest 1154 verts, Vitest `voix` 6 verts, e2e `voix.spec.ts` vert. Modèle réel non lancé ici (écoute de Redouane : « Après SV1 »).

## R1 — 08/12/2026
- Branche `r1-revue`. Revue de code, nettoyage et vitesse : rapport `docs/revue/R1.md` (5 problèmes les plus graves, points par gravité, code mort, découpage proposé, tests instables, objectifs de délais, mesure simulée, 5 gains de vitesse).
- Corrections sûres : une leçon quitte la mémoire avec ses tâches (annulées) et c'est la leçon inactive qui part au plafond ; 300 transcriptions au plus par leçon ; minuteurs de l'appui long et du volume annulés au démontage ; `test_duo` au chronomètre stabilisé (meilleur de 3).
- Rien supprimé : Gemini Live, le duo de S08c, la leçon en pages fixes et les voix essayées sont des propositions à trancher.
- Mesure simulée : en-tête 2,5 s, étape 1 à 10,3 s, étape à froid 8,5 s + 2 s de voix.
- Tests : pytest 1157 verts (3 nouveaux), Vitest 553 verts ; aucun e2e (pas de navigateur dans l'espace de la session). Reste : voir « Reste de R1 » dans `ETAT.md`.

## SV1b — 08/12/2026
- Branche `sv1b-estelle`. 3 points faits.
- Voix clonée `pocket-cml-fr` retirée du registre (note 2,8/5, conditions de Kyutai sur le clonage).
- Volume d'Estelle : niveau normalisé avant le WAV (RMS cible −20 dBFS, crête à −1 dBFS au plus, silence laissé à zéro), `POCKET_TTS_NIVEAU_DB`. Valeur estimée, à régler à l'oreille.
- Secours : `VOIX_SECOURS=pocket-estelle` (vide par défaut). Une phrase qui échoue chez Speechify est redite par Estelle si `voix-libres` est installé ; cache à part, ligne « secours de … » dans `tts_calls`, voix par défaut inchangée.
- Tests : pytest 1173 verts (16 nouveaux). Modèle réel non lancé ici (« Après SV1b »).

## S13k — 08/12/2026
- Branche `s13k-td`. Points 1 et 2 faits ; points 3 (figure absente) et 4 (garde-fou des pages annexes) non faits (budget).
- TD entier : texte de toutes les pages lu, 10 pages au plus en image (scans, puis figures, puis formules), au-delà de 40 pages l'élève choisit (`ENTREE_PAGES_DEMANDE`) ; carte de fin « On passe à l'exercice N+1 ? » sans relire.
- Contenus interdits : `app/safety/content.py`, contrôle de la demande en parallèle du plan (rien d'affiché avant le verdict), `refus` / `sensible` / `ok` ; forme `refus` dans l'appel d'intervention ; journal sans le texte.
- Tests : pytest 1187 verts (14 nouveaux), Vitest 555 verts (2 nouveaux) ; `e2e/s13k.spec.ts` écrit, non lancé (pas de navigateur ici). Reste : voir « Reste de S13k » dans `ETAT.md`.

## S13zd — 08/12/2026
- Branche `s13zd-micro`. 4 points faits.
- Coupure au 1er mot reconnu qui n'est pas un mot du tuteur (`cutsTutor`, garde-fou sonore `tutorWord`) ; rejeu des deux enregistrements de l'essai : 1,0 s et 0,6 s plus tôt.
- « À toi » : reconnaissance ouverte pendant l'attente, réponse d'un mot ou d'un nombre prise telle quelle après 1,5 s de silence de l'application.
- Réaction « autrement » seulement si toute la phrase dit ne pas comprendre, sinon neutre ; fin de parole plus longue après « j'ai pas ».
- Gribou ne redit pas une question que la dernière phrase du tuteur pose déjà.
- Tests : Vitest 576 verts (`s13zd.test.ts` : 23 nouveaux) ; e2e `s13zd`, `s13w`, `s13y`, `s13q-ecoute`, `s13u`, `s13r`, `s13t`, `micro`, `reponses` verts, un fichier à la fois. Reste : voir « Reste de S13zd » dans `ETAT.md`.

## S13ze — 08/12/2026
- Branche `s13ze-reponses`. Points 1, 2 et 4 faits ; point 3 à moitié (refus sur la carte fait ; page figée à l'accueil non reproduite, cause non trouvée, mesure ajoutée).
- Réponse ratée après la reformulation : l'appel au modèle avait réussi pendant l'essai, la phrase venait du navigateur (flux sans dernière ligne). Réponse redemandée une fois des deux côtés, cause journalisée ; champ trop long coupé au lieu d'un échec.
- Chaque phrase d'une réponse dite une fois (`unsaid`) ; après une réponse au tableau, page annexe tout de suite puis phrase coupée (`detour.ts`, `haltAt`).
- Prompt d'intervention : transcription possiblement mal reconnue (« thé » pour « taux »).
- e2e instables corrigés (« Explique-moi autrement », « the board at once ») ; nouveau `e2e/s13ze.spec.ts`.
- Tests : pytest 1196 verts (9 nouveaux), Vitest 585 verts (9 nouveaux) ; e2e `lecon-nouvelle` (20), `s13ze`, `s13q`, `s13u`, `s13w`, `s13zc`, `reponses` verts, un fichier à la fois ; `s13k.spec.ts` non lancé (API du PC avec les vraies clés). Reste : voir « Reste de S13ze » dans `ETAT.md`.

## S13k2 — 08/12/2026
- Branche `s13k2-gardefous`. Les 4 points faits.
- Figure absente : `figures_manquantes` dans la lecture ; le départ s'arrête sur l'événement `figure` avant le plan (rien de payé) ; carte « Ajouter la figure » (`POST /entree/{id}/figure`, figure lue seule) / « Continuer sans » (consigne « Figure absente » : cas classique du cours, dit clairement).
- Pages annexes : erreur `annex` du validateur quand une mini-étape vise un élément du cahier, reprise ciblée ; `ANNEX_NOTE` nommait `point_at` au lieu de `point`.
- e2e : `/health` annonce les fournisseurs et `simulated` ; `globalSetup` de Playwright s'arrête si l'API en marche n'est pas simulée (vu en vrai : l'API du PC a été refusée).
- Phrases en trop : `FIL_QUESTION_RULE` (le tuteur ne pose pas la question de la boîte « À toi ») ; plus de « je te l'explique autrement » quand le modèle choisit seul cette forme.
- Tests : pytest 1220 verts (24 nouveaux), Vitest 594 verts (9 nouveaux) ; e2e `s13k2` (2 nouveaux), `lecon-nouvelle`, `s13k`, `s13zd` verts contre une API simulée, un fichier à la fois (« the board at once » : 1 échec sur 4, instable). Reste : voir « Reste de S13k2 » dans `ETAT.md`.

## S13zf — 08/12/2026
- Branche `s13zf-voix`. Les 4 points faits ; « D'accord, on continue sans la figure » sans voix non reproduit (garde ajoutée).
- Carte figure : sa phrase passe par le lecteur de voix de la leçon (`cardSay`), après « Bonjour » ; pas de phrase d'attente pendant la lecture d'un document ni sur une carte (`holdWait`).
- Onglet caché : la leçon continue (minuteur à la place des images, `nextTick`), bruit du feutre coupé. Voix perdue au retour : `playPhrase` mis en pause ne rendait pas le tour de parole ; corrigé.
- « Au programme » : chaque ligne dite en entier, sur plusieurs temps au-delà de 390 caractères (`plan_texts`), jamais deux fois la même.
- Un seul accueil par intervention : `reagi` envoyé par le navigateur, accueil du modèle retiré (`_welcome`).
- e2e « the board at once » : le clic de démarrage manquait (cause de l'instabilité).
- Tests : pytest 1229 verts (9 nouveaux), Vitest 605 verts (11 nouveaux) ; e2e `s13zf` (2 nouveaux), `s13k2`, `lecon-nouvelle` (20), `lecteur`, `s13r`, `s13w`, `s13ze` verts, un fichier à la fois, API simulée. Reste : voir « Reste de S13zf » dans `ETAT.md`.

## S13zg — 08/12/2026
- Branche `s13zg-qcm`. Points 1 à 3 faits ; point 4 : analyse et mesure à faire, aucune correction de vitesse (pas de navigateur dans l'environnement).
- QCM : `pick_choice` (lettre, numéro, ordinal, « bé ») ; verdict par le code ; prompt du jugement : choix envoyés avec leur lettre, une phrase sur les lettres et numéros.
- Lecture d'un document : signe « Je lis ton document… » ; `?dev=1` gardé après les cartes (`exerciseUrl`). Les ≈ 10 s sur l'écran d'attente : non reproduites (l'API répond en 0,02 s pendant une lecture de 8 s).
- Page annexe : coupe de la caméra avant l'affichage (`useLayoutEffect`), reprise de la fenêtre d'attente (`over`).
- Tests : pytest 1232 verts (3 nouveaux), Vitest 606 verts (1 nouveau) ; build de production sans avertissement ; e2e `s13zg.spec.ts` (3 tests) écrits, **non lancés**. Reste : voir « Reste de S13zg » dans `ETAT.md`.

## S14 — 08/12/2026
- Branche `s14-accueil`. Les 4 points faits ; rien vu dans un navigateur (aucun dans l'environnement).
- Accueil `/` : logo souligné, titre écrit au feutre avec les briques du tableau (`HandTitle`, `lib/home/title.ts`), papier crème, pilule temps masquée et compte inactif en haut à droite.
- Un seul champ (texte, Fichier, Lien), trois bulles, mode deviné (`lib/home/mode.ts`), « Allons au tableau » → `/lecon/nouvelle?…` (même départ que le formulaire, gardé pour le mode développeur). Aucun prompt changé, aucun nouvel appel au modèle.
- Filigrane : 4 exemples joués par le vrai lecteur, 18 %, 7 s puis fondu, coupé avec `prefers-reduced-motion` (`Watermark`, `lib/home/scenes.ts`).
- Tests : Vitest 642 verts (36 nouveaux) ; `tsc`, `eslint`, build de production sans erreur ; e2e `s14-accueil.spec.ts` (7 tests) écrits, **non lancés**. Reste : voir « Reste de S14 » dans `ETAT.md`.

## S14d — 08/12/2026
- Branche `s14d-tuteurs`. Les 4 points faits ; rien vu dans un navigateur (aucun dans l'environnement).
- Carte « Avec qui tu veux travailler ? » sur le tableau (`TutorChoice`, `lib/lesson/tutor-choice.ts`) : demandée par l'accueil (`&carte=1`), 4 tuteurs avec portrait et aperçu à la 1re leçon, puis tuteur gardé 3 s avec « Changer » ; le départ est retenu derrière la carte, « Bonjour » est dit par le tuteur choisi (route `…/tuteur` de S11d).
- **Prompt changé** : une méthode par tuteur (`methode` dans `tuteurs.toml`), ajoutée au bloc du ton après le caractère ; l'en-tête du ton cite « la façon d'amener une idée (sa méthode) ». Partie commune du prompt inchangée, aucun nouvel appel au modèle.
- Pilule temps (`TimePill`) à l'accueil et dans la leçon, valeurs simulées, réglage de dev `?offre=abonne` ; fenêtre « Passer à Major » (`MajorDialog`) avec la grille de la bêta en minutes, config unique `lib/offers/offers.ts`, aucun paiement.
- Tests : pytest 1237 verts (5 nouveaux), Vitest 655 verts (13 nouveaux) ; `tsc`, `eslint`, `ruff`, build de production sans erreur ; e2e `s14d.spec.ts` (8 tests) écrits, **non lancés**. Reste : voir « Reste de S14d » dans `ETAT.md`.
- CI : run 48181611726 vert sur le commit de code `5d8c6ec`.

## S14e — 09/12/2026
- Branche `s14e-tableaux`. Les 4 points faits ; rien vu dans un navigateur (aucun dans l'environnement).
- « Mes tableaux » gardés dans le navigateur (`lib/tableaux/store.ts` : interface `BoardStore`, `localStorage`, clé `griboard.tableaux`, 60 leçons au plus) ; `LiveLoader` enregistre la leçon à l'arrivée du plan, la marque terminée ou « plus disponible » (404 de S11g).
- Étagère de l'accueil (`components/tableaux/Shelf.tsx`) : cahiers à la couleur de la matière, titre en Caveat, repliable en une icône, un clic rouvre la leçon (`?session=`) ; page `/tableaux` (`BoardList.tsx`) : par date, filtres par matière et par mode, recherche.
- Matière devinée par des règles sur le titre et le plan (`lib/tableaux/subject.ts`), palette fixe de 10 matières. **Aucun prompt changé, aucun nouvel appel au modèle, `api/` inchangé.**
- Tests : Vitest 685 verts (30 nouveaux) ; `tsc`, `eslint`, build de production sans erreur ; e2e `s14e.spec.ts` (5 tests) écrits, **non lancés**. Reste : voir « Reste de S14e » dans `ETAT.md`.
- CI : run 48183425815 vert sur le commit de code `a2780d7`.

## S14f — 09/12/2026
- Branche `s14f-lecon`. Les 4 points faits ; rien vu dans un navigateur (aucun dans l'environnement).
- Libellés reformulés (interface, tests, `ACTIONS_REDOUANE.md`) : « Détaille-moi ça / Plus simplement / Montre un exemple », « Gribou dessine… », « Je prépare la suite… », « Petite pause — On s'y remet ? », « Je participe / J'écoute ». Les identifiants ne changent pas.
- Mode focus (`LessonScreen.tsx`) : « ◎ Focus » cache les pilules, Gribou, les épingles et la carte du document ; Échap ou le rond les rend ; les pilules reviennent seules quand une réponse est attendue.
- Carte de fin (`LiveLoader.tsx`, `EndCard`) : « Exercice suivant » (s'il y en a un), « Revoir le tableau », « Nouvelle leçon », lien « Mes tableaux » ; ni quiz ni fiche.
- Épingles de la marge de droite (`lib/lesson/pins.ts`, `Pins.tsx`) : énoncé repliable, « Ta question » barrée une fois répondue, mot nouveau ; 3 au plus, seulement là où rien n'est dessiné sous la colonne, cachées sous 1100 px.
- **Prompt changé** : règle `FIL_WORD` ajoutée au message de départ et au message de chaque étape du plan (champ facultatif `word` de `Step`, schéma et types régénérés) ; les titres des mini-étapes du plan (`MINI_TITLES`) suivent les nouveaux libellés. **Aucun nouvel appel au modèle.**
- Écarts à la maquette : les épingles ne sont pas sous « Au programme » mais à la place libre de la marge ; « Exercice suivant » au lieu de « On passe à l'exercice 2 » ; pas de ligne de durée ni de score sur la carte de fin ; « ◎ » pour le bouton Focus.
- Tests : pytest 1239 verts (2 nouveaux), Vitest 691 verts (6 nouveaux) ; `ruff`, `tsc`, `eslint`, build de production sans erreur ; e2e `s14f.spec.ts` (3 tests) écrits, **non lancés**. Reste : voir « Reste de S14f » dans `ETAT.md`.
- CI : run 48186240227 vert sur le commit de code `1ede660`.

## SN1 — Une voix plus naturelle (09/12/2026, branche `sn1-voix`)
- Pauses selon le sens dans le lecteur (0,3 s entre deux idées liées, 0,5 s après une définition ou un encadré, 0,7 s avant un encadré, un titre ou le « À toi », sinon `VOIX_PAUSE_S`), réglables par `VOIX_PAUSE_LIEE_S`, `VOIX_PAUSE_DEFINITION_S`, `VOIX_PAUSE_AVANT_S` ; le type vient de ce que le lecteur sait déjà : **aucun champ nouveau dans le scénario**.
- Synthèse par groupes de sens derrière `VOIX_GROUPES` (**désactivée par défaut**) : un appel pour les temps consécutifs d'une étape (au plus 4 phrases), mots horodatés gardés par temps ; série d'écoute à l'aveugle « groupes » sur `/dev/voix` et commande `cli voix groupes` (plafond 0,15 $), à lancer par Redouane.
- Formules et unités dites par le code (fractions, puissances, racines, unités composées, intervalles, « f(x) ») ; le texte affiché ne change pas ; les 406 textes des exemples et des tuteurs gardent leur texte dit et leur clé de cache.
- Réactions en cache jamais redites parmi les 5 dernières (tuteurs et Gribou) ; aucune réaction quand l'élève ne fait qu'acquiescer.
- **Aucun changement de prompt, aucun nouvel appel au modèle.** Aucune voix réelle synthétisée pendant la session.
- Deux attentes de tests existants mises à jour : `answer-flow.test.ts` (le temps avant le « À toi » finit sur 0,7 s) et `test_s11c_voix.py` (« h(t) » dit « h de t » ; l'événement `session` porte `pauses`).
- Tests : pytest 1262 verts (23 nouveaux), Vitest 698 verts (7 nouveaux) ; `ruff`, `tsc`, `eslint`, build de production sans erreur ; aucun e2e écrit (aucune page changée). Reste : voir « Reste de SN1 » dans `ETAT.md`.
- CI : run 48188818989 vert sur le commit de code `ef6065d`.

## SN2 — Les gestes du tableau (09/12/2026, branche `sn2-gestes`)
- **Effaceur** : quand la leçon recule, une brosse passe sur la zone de ce qui disparaît (0,75 s, locale ; voile de 0,15 s avec « moins d'animations »). « Autrement » n'efface rien aujourd'hui : pas de brosse là.
- **Feutre vivant** : la pointe glisse vers la prochaine écriture (0,14 à 0,34 s, sans retarder l'écriture), reste posée 0,9 s, suit le tracé des mises en valeur, tapote l'élément surligné ou montré ; bruit de capuchon au changement de couleur (volume du feutre, au plus un toutes les 1,5 s).
- **Rature et encadrement différé** : nouvelle mise en valeur `cross` (un trait sur un morceau de texte ou une formule entière) ; `box` / `underline` sur un élément d'un temps précédent. Une rature fausse ou un encadré / soulignement tardif faux est **retiré par le code** (correction notée), jamais renvoyé au modèle.
- **Figures pas à pas** : axes, repères, courbes et formes, points, étiquettes, en 4 s au plus et sans dépasser le temps dit ; mêmes dessins, même durée.
- **Changement de prompt** : 2 ajouts courts dans `docs/PROMPT_SCENARIO.md` (ligne 73 : `cross`, revenir encadrer, jamais d'erreur inventée ; ligne 194 : index des actions) ; 11 459 → 11 536 jetons sans les exemples (limite 12 000). **Schéma** : `cross` ajouté aux valeurs de `do` des mises en valeur. **Aucun nouvel appel au modèle.**
- Quatre attentes de tests existants mises à jour : `cahier.test.ts` (figure par étapes), `test_marks.py`, `test_s08o.py`, `test_s08p.py` / `test_s11c_restes.py` (un encadré ou un soulignement tardif faux est retiré, plus refusé).
- Tests : pytest 1280 verts (20 nouveaux), Vitest 710 verts (13 nouveaux) ; `ruff`, `tsc`, `eslint`, build de production sans erreur ; e2e `web/e2e/sn2-gestes.spec.ts` écrit, **non lancé** (pas de navigateur). Reste : voir « Reste de SN2 » dans `ETAT.md`.
- CI : run 48191044244 vert sur le commit de code `ee0240b`.

## SN3 — Rythme et écoute (09/12/2026, branche `sn3-rythme`)
- **Voix et écriture décalées** (`web/src/lib/lesson/voice.ts`) : `staggerOf` choisit, pour un temps dit qui ne fait qu'écrire un texte court (≤ 1,2 s de main), entre « parle puis écrit en silence » (voix ≤ 2,5 s), « écrit en silence puis commente » (voix ≥ 4 s, la voix part à `audio.at`, mots décalés d'autant) et « ensemble » (comme avant). Écriture muette ≤ 1,5 s. `splitBeat` reçoit la part du temps utilisée par les actions ; `writes` exporté par `timing.ts`.
- **Rythme par tuteur** : clé `rythme` dans `api/config/tuteurs.toml` (`pauses`, `ecriture`, `silences`, `variation`), lue et bornée par `api/app/voice/tutors.py`, envoyée dans `tutor.rhythm` ; le lecteur l'applique (`tutorPause`, `readRhythm`), pauses gardées dans celles de SN1. Ni l'audio, ni la clé du cache des voix, ni le prompt ne changent.
- **Annotations** : action `annotate` (`models.py`), remplacée avant validation par un petit texte ancré près de sa cible (`slips.py`, champ `points_to`) ; retirée par le code si elle est mal formée, si sa cible est inconnue ou effacée (`check.py`) ou si la géométrie la refuse (`validate.py`, `_drop_annotations`) : jamais une étape refusée. Le lecteur trace la flèche (`marks.ts` `annotationArrow`, `Board.tsx`).
- **Écoute** : `web/src/lib/lesson/ear.ts` (`Ear`, `heldBoard`, `micAllowed`) ; `LessonScreen.tsx` fige le tableau et affiche « Je t'écoute… » dès la voix détectée, coupe le micro quand l'onglet est caché (rouvert seul au retour) ; `TimePill` met la leçon en pause quand « Passer à Major » s'ouvre.
- **Changement de prompt** : 1 règle courte (ligne 74 de `docs/PROMPT_SCENARIO.md`) et 1 ligne d'index (ligne 196) ; 11 540 → 11 630 jetons sans les exemples (limite 12 000). **Schéma** : action `annotate` ajoutée, champ `points_to` (posé par le code) sur `text`. **Aucun nouvel appel au modèle.**
- Une attente de test existant ajustée : `voice.test.ts` (son temps d'exemple porte aussi un `highlight` : dit et écrit ensemble).
- Tests : pytest 1300 verts (20 nouveaux), Vitest 725 verts (15 nouveaux) ; `ruff`, `tsc`, `eslint`, build de production sans erreur ; e2e `web/e2e/sn3-rythme.spec.ts` écrit, **non lancé** (pas de navigateur). Reste : voir « Reste de SN3 » dans `ETAT.md`.
- CI : run 48193644029 vert sur le commit de code `c617ace`.

## SN4 — L'élève au centre (09/12/2026, branche `sn4-eleve`)
- Les 4 points du prompt, sans dépense (aucun appel payant, aucune voix générée). Fin du lot « naturel » (SN1 à SN4).
- **Échelle de confiance** : `Header.notions_cles` (1 ou 2 étapes `explain` nommées par le modèle dans l'en-tête ; valeur invalide ignorée), `web/src/lib/lesson/confidence.ts`, trois boutons et l'oral dans `LessonScreen.tsx` ; « perdu » → « Autrement », « refaire » → intervention avec `verifie` puis retour sur la réponse ; une fois par section, 15 s sans réponse : la leçon continue.
- **Encouragements précis, indices progressifs** : prompt du jugement (`JUDGE_SYSTEM`) et message (`Aide attendue … : piste | rappel | partie`, d'après le champ `faux` envoyé par le navigateur) ; `planVerdict` : jusqu'à 3 réponses fausses (2 avant). Aucun appel ajouté.
- **Fin de parole adaptative** : `web/src/lib/lesson/endpoint.ts` (500 / 1300 / 2000 ms : finie / neutre / ouverte), réglable (`griboard.finparole`), rejouable (`npm run micro:rejeu -- <fichier> --fin=…`) ; une phrase clairement finie n'attend jamais plus qu'avant (test).
- **Reprise à la visite suivante** : `revisit.ts` (rappel d'une phrase, prochain objectif, copie de la leçon sous `griboard.lecon.<id>`, 8 dernières leçons), dernier état du tableau derrière la carte « Petite pause », `Reread.tsx` (relecture sans génération quand l'API ne connaît plus la leçon), état « À relire (sans voix) » dans « Mes tableaux ».
- **Changements de prompt** : `docs/PROMPT_SCENARIO.md` ligne 41 (règle « Notions clés », 11 630 → 11 705 jetons sans les exemples, limite 12 000) ; `judge.py` `JUDGE_SYSTEM` (≈ + 170 jetons : ce qui est réussi, niveaux d'aide) et `judge_message` (une ligne « Aide attendue ») ; `INTERVENE_SYSTEM` (≈ + 150 jetons : échelle de confiance). **Schéma** : champ d'en-tête `notions_cles` (l'en-tête n'est pas dans la sortie forcée : son schéma ne change pas, 24 champs optionnels, 7 unions, 10 197 caractères). **Aucun nouvel appel au modèle.**
- **Coût par leçon** (estimation, rien mesuré) : sans usage de l'échelle ≈ + 75 jetons de prompt en cache et ≈ 10 jetons de sortie (< 0,1 %) ; chaque réponse jugée par le modèle ≈ + 170 jetons d'entrée (≈ + 0,0002 $) ; une 3e réponse fausse à une question = un jugement et une relance dite de plus (≈ 0,002 $) ; « Je suis perdu » = une mini-étape « Autrement » ; « Je saurais le refaire » = 2 interventions ; tout reste sous `ECHANGES_MAX`. Fin de parole et reprise : 0. Relecture : 0 (ni modèle ni voix).
- Tests : pytest 1306 verts (6 nouveaux), Vitest 753 verts (28 nouveaux) ; `ruff`, `tsc`, `eslint`, build de production sans erreur ; e2e `web/e2e/sn4-eleve.spec.ts` écrit, **non lancé** (pas de navigateur). Reste : voir « Reste de SN4 » dans `ETAT.md`.
- CI : run 48196512655 vert sur le commit de code `1635fa2`.

## C1 — L'écran de leçon conforme à la maquette (09/12/2026, branche `c1-lecon`)
- Demande : `docs/DECISIONS.md` « Conformité, choix après l'audit » et `docs/retours/conformite/ECARTS.md` (section leçon et carte de fin). Présentation et emplacement des commandes seulement : aucune logique changée (interventions, micro, reprise).
- Pilule du haut à droite (`LessonScreen.tsx`) : « Je participe / J'écoute » en pastille bleu-vert clair, bouton « 1× » (un clic = vitesse suivante, plus de liste du navigateur), portrait du tuteur (`TutorChip`, `/tuteurs/<id>.svg`, clic : réglages), « ⛶ Focus », « Terminer », puis le **menu « ⋯ »** : son, sous-titres, historique, signaler une erreur, plein écran, réglages, « Explique-moi autrement », « Passer ce passage », temps restant et « Passer à Major ». Ouvert au clic, fermé par Échap (le focus revient sur « ⋯ ») ou un clic dehors ; il reste dans la page quand il est fermé (la fenêtre « Passer à Major » en dépend). Estompage sans souris ramené de 40 % à 90 %.
- Pilule du haut à gauche : retour, titre entier, « Étape N sur M » (« · Question » pendant une mini-étape) ; un clic sur l'étape ouvre le plan ; plus de « ☰ Plan » ni de « ✓ étape » en vert. Marge haute : la hauteur de la barre du haut est mesurée (`ResizeObserver`) et la caméra place la vue 16 px dessous ; le papier s'efface sous les pilules (dégradé), le texte ne se lit plus dessous.
- Barre du bas : un champ « Pose une question… ou parle » (un clic ouvre la barre de réponse, comme une touche tapée) avec deux boutons ronds dessinés (micro, main levée) ; « Tu peux me couper… » en info-bulle au-dessus du micro (dite une fois, comme avant) ; transport ⏮ ⏸ ⏭. Sous-titre : bandeau foncé, texte blanc ≈ 16 px à 1280 px (Inter). Barre d'actions d'un bloc : pastilles foncées, 13 px à l'écran (le bouton n'héritait pas de la police : il restait à ≈ 10 px).
- Carte de fin (`LiveLoader.tsx`) : grande carte centrée (560 px), tableau voilé (voile non bloquant), titre en Caveat à côté de Gribou, choix en blocs pleine largeur, « titre · N min » avec la durée réelle (rien sous 1 min), lien « Mes tableaux » discret.
- Mise en page « pages » (`/lecon/cone`) : inchangée.
- Tests e2e adaptés (`web/e2e/more.ts` : `openMore`) : `lecon-cahier`, `lecon-nouvelle`, `s14d` ouvrent le menu avant de cliquer une commande déplacée ; `lecon-cahier` vérifie en plus que le menu se ferme par Échap et rend le focus.
- Tests : Vitest 753 verts ; `tsc`, `eslint` sans erreur ; e2e (Chrome, un fichier à la fois) : `s14f` 3, `lecon-nouvelle` 20, `lecon-cahier` 17, `reponses` 11, `sn3-rythme` 2, `sn4-eleve` 3, `depart-seul` 2, `s13zc` 3, `s13zg` 3, `s14d` 8, plus `lecon-cone` 4 et `s13k` 2 : tous verts.
- Captures : `docs/retours/conformite/lecon.png` et `fin.png` refaites (maquette à gauche, site à droite, 1280 × 800). Reste : voir la ligne « C1 » de `ECARTS.md`.

## C2 — Le reste de la conformité et les retours de l'essai de 16 h 23 (09/12/2026, branche `c2-reste`)
- Départ d'une leçon : plus d'écran « Le tuteur prépare ta leçon… » ; le papier du tableau tout de suite (`web/src/lib/lesson/BoardWait.tsx`), la phrase d'attente (ou la place dans la file) écrite au feutre dessus ; tant que la carte des tuteurs est ouverte, `LessonScreen` est « nu » (`live.bare`, `data-bare`) : ni contenu, ni pilules, ni barre du bas, ni sous-titre, ni Gribou.
- Carte des tuteurs (`TutorChoice.tsx`) : plus de bouton « Écouter » ; un clic choisit et joue la voix, un clic sur un autre coupe la première (une voix demandée puis dépassée n'est jamais lancée).
- Mode deviné (`web/src/lib/home/mode.ts`, règles, aucun jeton) : verbes d'exercice (isole, simplifie, développe, factorise, dérive, intègre, trace, encadre, compare, vérifie, exprime…) sauf après un article ou « comment » (« la dérive des continents », « comment factoriser »), et expression avec une lettre et des opérations (« 4x+3 », « 2a-b », « x^2 - 4 »).
- Petits écarts : « Griboard Caveat » (carte du tuteur, « Griboard Major ») ; champ de l'accueil en Inter 16 px ; trait du titre sous les lettres ; filigrane en haut au centre (plus sous le logo, l'étagère ni la pilule), cône affiché en mètres (`metric` dans `scenes.ts`, l'exemple lui-même inchangé) ; Mes tableaux : une pastille « Tous les modes » (menu), « Histoire », plus de ligne d'état, « Les plus récents d'abord ».
- Carte Étudiant (`MajorDialog.tsx`) : 5e carte après « Je suis étudiant », case « Je certifie être étudiant », « Choisir » actif case cochée, aucun paiement.
- Ajout de 17 h 04 : la carte de fin se ferme par « × » ou Échap, le tableau final reste.
- Pas fait : « Au programme » sous la pilule du haut à droite quand la caméra monte à l'étape 1 (caméra ou post-it épinglé : à reprendre).
- Tests : Vitest 783 verts ; `tsc`, `eslint` sans erreur ; e2e (Chrome, un fichier à la fois) : `s14-accueil` 7, `s14d` 8, `s14e` 5, `s14f` 4, `lecon-nouvelle` 20, `lecon-cahier` 17, `depart-seul` 2, `sn4-eleve` 3, `s13zg` 3, `entree-photo` 8 : tous verts. `s14e` : la position de l'étagère tient compte du zoom 1,15 de `home-zoom` (le test échouait déjà sur `main`).
- Captures refaites : `docs/retours/conformite/accueil.png`, `accueil-vide.png`, `tuteur.png`, `major.png`, `tableaux.png`.

## SG1 — Gribou animé (09/12/2026, branche `sg1-gribou`)
- Gribou caché au repos dans la leçon ; il vient pour ses questions et réactions (S12b, S13h inchangés) et de lui-même, sans appel ni coût : coup d'œil depuis un bord (entre deux phrases, 20–35 s puis toutes les 60–120 s de leçon, jamais pendant une formule), marche vers l'élément montré (`point`, surlignage) puis pointe et repart, pose d'attente dans son coin (« Je prépare la suite… »), présence à côté d'un entourage ou d'un cadre en cours de tracé (une fois par étape).
- Réactions : saut de joie (juste), main qui gratte la tête (presque, faux), applaudissements sur la carte de fin (dessin en code à la place de l'image).
- Règles de place (`gribou-anim.ts`, pures et testées) : jamais sur un élément écrit, le sous-titre, la barre, les pilules ; sinon il ne vient pas. Mouvements réduits : poses fixes seulement. Réglage « Gribou » Animé / Discret / Caché (`gribouVue`).
- Gribou n'est plus un bouton (plus de « replier ») : il ne prend aucun clic.
- Écarts : entourage accompagné à côté du tracé (pas sur la pointe) ; flèches d'annotation non accompagnées.
- Tests : Vitest 792 verts (9 nouveaux, `gribou-anim.test.ts`) ; `tsc`, `eslint` sans erreur ; e2e (Chrome, un fichier à la fois) : `sg1-gribou` 4 (nouveau), `reponses` 11, `s14d` 8, `s14f` 4, `lecon-nouvelle` 20, `lecon-cahier` 17, `sn3-rythme` 2, `depart-seul` 2, `s13zd` 1, `s13t` 1, `entourage` 2 : tous verts.
- Captures : `docs/retours/SG1/1-coup-d-oeil.png`, `2-marche-et-montre.png`, `3-reaction-saut-de-joie.png`, `4-attente.png` (refaire : `$env:SG1_CAPTURES=1; npx playwright test e2e/sg1-gribou.spec.ts`).

## C3 — Thème clair et carte des tuteurs (09/12/2026, branche `c3-theme`)
- Point 1 : `data-theme` de la leçon ne suit plus l'appareil : clair, ou sombre avec « Tableau sombre » (papier et interface ensemble) ; réglage « Thème » retiré des Réglages (le champ `theme` reste lu pour les réglages déjà gardés, sans effet). Bande du haut supprimée (précision de Redouane, 18 h 09 : ni bande ni voile) ; le papier continue au-dessus de la première ligne du cahier (`PAPER_TOP`, `Board.tsx`). Accueil, Mes tableaux, fenêtre Major : aucun style lié au thème de l'appareil, vérifiés sur capture.
- Point 2 : carte des tuteurs sur fond papier `#FBF8F1` (plus de voile gris), logo « Griboard » en haut à gauche (lien vers `/`, chargement complet : la leçon en cours d'écriture est quittée).
- Point 3 : `tuckedUnderTop` (`camera.ts`, pure, testée) et `programmeCard` (`transitions.ts`) : quand la vue suivie coupe le « Au programme » en haut de l'écran et que ce qu'il en reste tient derrière les pilules (hauteur mesurée en C1 + 48 px), ses éléments passent à l'opacité 0 (`data-plan-tucked`), avec un fondu. Rien ne change quand l'élève déplace le cahier ni aux passages par le programme.
- Point 4 : CSS mort retiré (`.gribou[data-folded]`, `.gribou[data-speaking]`, `@keyframes gribou-talk` de `lecon.css`).
- Ajout demandé à 18 h 12 : filigrane de l'accueil agrandi (`home.css` : `top: 76px`, 264 px de chaque côté, jusqu'à 50 % de la hauteur, fondu sur les 30 % du bas), opacité 18 % inchangée ; fenêtre étroite (< 1000 px) inchangée.
- Écarts : pas de dégradé couleur papier (remplacé par « plus de bande ») ; le post-it n'est ni épinglé ni déplacé par la caméra, il s'efface ; en « Tableau sombre » la carte des tuteurs reste en papier clair.
- Tests : Vitest 795 verts (3 nouveaux, `screen.test.ts`) ; `tsc`, `eslint` sans erreur ; e2e (Chrome, un fichier à la fois) : `c3-theme` 4 (nouveau, `colorScheme: "dark"`), `s14d` 8, `s14f` 4, `s14-accueil` 7, `s14e` 5, `lecon-cahier` 17, `lecon-nouvelle` 20, `sg1-gribou` 4, `depart-seul` 2 : tous verts ; `lecon-cone` : le test du thème de l'appareil adapté (1 vert, le reste du fichier non relancé).
- Captures (thème sombre de l'appareil) : `docs/retours/C3/` : `lecon-debut`, `lecon-programme`, `lecon-etape1`, `lecon-apres-defilement`, `lecon-menu`, `lecon-tableau-sombre`, `carte-tuteurs`, `accueil-1280x720`, `accueil-1280x720-etagere`, `accueil-1920x1080`, `accueil-1920x1080-etagere`, `mes-tableaux`, `major`.

## I1 — Banc d'essai de la compréhension et état réellement présenté (09/12/2026, branche `i1-banc`)
- Point 1, inventaire : `docs/recherche/regles-semantiques.md` : 14 règles sémantiques (navigateur : `smallTalk`, `reactionTo`, `reactsAtOnce`, `otherWayReaction`, `repeatsReaction`, `isNothing`, `wantsMore`, `confidenceAnswer`, réponse fixe de l'ouverture ; API : 4 règles du prompt `INTERVENE_SYSTEM` et `_welcome`, plus les phrases de secours), 2 à décider (`by_code`, `without_reaction`), 12 techniques (écho, coupure, fin de parole, annulation). Aucune règle retirée.
- Point 2, état présenté : `api/app/generation/presented.py` (`Shown`, ce que le navigateur envoie ; `PresentationState` ; `present` ; `render`, bloc `<etat>` où une balise fermante venue de l'élève est neutralisée). `HandBody.etat`, `_presented` dans `routes/generation.py` ; `decide` / `decide_stream` / `intervene_message` prennent `state`. `session.interventions` garde l'étape (`step`) de chaque réponse : les explications déjà tentées. Navigateur : `web/src/lib/lesson/presented.ts` (`presentedNow`, `elementNow`), passé par `onHand` / `onHeard` jusqu'à `askTape` (`etat`) ; la question en attente est celle de « À toi » ou la vérification « C'est plus clair ? » à laquelle l'élève répond.
- Prompt : un paragraphe « État présenté » ajouté à `INTERVENE_SYSTEM` (`judge.py`, lignes 118-122) ; le message gagne le bloc `<etat>` après `<tableau>` (`judge.py`, ligne 452). Rien d'autre n'est changé ni retiré.
- Point 3, banc : `api/evaluations/` (`interruptions.jsonl`, 80 cas ; `fixtures.json`, 6 états ; `interruptions.py` : chargement, `observe`, couche déterministe `check`, juge `JUDGE_SYSTEM` / `read_grade`, `run` sous plafond, rapport par catégorie). Commande `eval interruptions` dans `app/scenario/cli.py` (`--budget`, `--simule`, `--sans-juge`, `--juge`, `--cas`, `--etiquette`, `--sortie`, `--estimer`). Juge simulé : marque `[griboard:banc]` dans `providers/simulated.py`.
- Point 4 : ACTIONS « Après I1 » (mesure de départ, ≈ 0,30 $), non lancée pendant la session.
- Écarts : le banc ne rejoue pas les règles du navigateur ; trois cas « reconstruits » (phrase exacte de l'essai non notée) ne comptent pas dans les 23 réels ; quatre phrases tronquées dans le PDF du rapport ont été complétées (dit dans leur `source`) ; les textes des exemples n°5 et n°15 du rapport n'ont pas été lus (remplacés par des cas écrits).
- Tests : pytest 1322 verts (16 nouveaux : `test_i1.py` 7, `test_i1_banc.py` 9) ; Vitest 799 verts (4 nouveaux, `presented.test.ts`) ; `ruff`, `tsc`, `eslint` sans erreur ; e2e (Chrome, un fichier à la fois) : `lecon-nouvelle` 20, `reponses` 11.

## L1 — Le prompt ne porte que le domaine de la leçon (09/12/2026, branche `l1-index-domaine`)

- Point 1 : base fixe de l'index (`BASE_FILES = ("general", "genie-civil")` + ligne `pictos`) dans `api/app/scenario/prompt.py` ; `library_files()` (nom du fichier → symboles) dans `library.py`. `PROMPT_SCENARIO.md` inchangé (`cli index --check` vert).
- Point 2 : `domain_index(domains)` (même format, extents mesurés, cache par fichier) ; `lesson_extra(req, title, tone, domains)` dans `app/generation/prompts.py`, seul point d'entrée, envoyé en `system_extra` (après la base en cache, avant le ton) par `progressive.py`, `loop.py`, `fil.py` (`FilSession.domains`, choisi une fois).
- Point 3 : `app/generation/domains.py`, table matière → domaines par mots (sans accent, mots de 4 lettres ou moins entiers) ; énoncé et titre comptent double, cours limité à 4 000 caractères ; deux domaines au plus, aucun si inconnu ; domaines sans fichier retirés.
- Point 4 : `tests/test_l1_domains.py` (17 : base inchangée et < 12 000 avec 3 faux domaines de 150 symboles, chaque domaine + base < 14 000, 8 énoncés de la recette, mixte / inconnu, ordre domaine puis ton, les trois générateurs). Test `test_prompt_recette` adapté (seuls les fichiers de base sont listés). Docs : `SCENARIO.md`, `sessions/H-chats.md`.
- Mesures hors dépôt (fichiers des branches `lib-*`) : base 11 935 ; base + commerce 15 089, sciences 14 583, medecine 14 380 (> 14 000) ; electricite 13 557, humanites 13 701, maths-info-eco 13 427. Doublons de noms entre branches : entonnoir, prisme, urne, montagne, livre, de, piece, ordinateur, billet.
- Écarts : la base mesure ≈ 11 935 jetons et non ≈ 10 100 ; le mode duo n'est pas branché (hors liste du prompt).
- Tests : pytest 1353 verts ; `ruff check`, `ruff format --check` sans erreur.
## I2 — Un seul chemin de compréhension (09/12/2026, branche `i2-chemin`)
- Point 1 : contrat de décision (intentions, réponse, pédagogie, reprise, actions) avant la réponse, validé par le code (`contradiction`) ; invalide ou flux coupé → rien, phrase de panne, la leçon attend.
- Point 2 : règles S1 à S13 de l'inventaire retirées (navigateur et prompt) ; S14 gardée comme secours technique, phrase revue ; `by_code` et `without_reaction` gardés.
- Point 3 : signe d'écoute non verbal (« Je t'écoute… », Gribou `data-ecoute`) ; plus de reformulation ni d'accueil ; dernières ouvertures dans le prompt.
- Point 4 : prompt réécrit (rapport partie 5) et complété par la mesure de départ reçue pendant la session ; le banc en simulé lit la nouvelle décision (`observe`).
- Latence simulée (0,35 s + 120 jetons/s) jusqu'à la 1re phrase informative : 0,761 s → 0,736 s (avant, une reformulation générique venait à 0,494 s).
- Tests : pytest 1335 verts ; Vitest 759 verts (3 nouveaux `i2.test.ts` ; tests des règles retirées supprimés) ; `ruff`, `tsc`, `eslint` propres ; e2e un fichier à la fois : `lecon-nouvelle` 20, `reponses` 11, `s13zd` 1, `s13zc` 3, `sn3-rythme` 2, `sn4-eleve` 3, `depart-seul` 2, `s13v` 1, `s13w` 1, `s13y` 3, `sg1-gribou` 4, `s13ze` 1, `s13q-ecoute` 1.
- Écarts : JSON gardé (pas de NDJSON) ; `pedagogie` après `dit` pour ne pas retarder la 1re phrase ; `escalader` dit comme une réponse ; `resume-ask.ts` (« On reprend ? ») non touché, hors inventaire.
## SG2 — Visite guidée par Gribou (09/12/2026, branche `sg2-visite`)
- Point 1 : proposition sur la carte de fin du premier tableau (« Vas-y » / « Pas la peine, t'inquiète »), une fois par élève (`griboard.visite`), relance par « ⋯ » → « Visite guidée ».
- Point 2 : Gribou marche, pointe, parle (bulle + voix), « Suivant », « Arrêter », Échap ; éléments par `data-visite` ; absent ou hors écran : sauté ; menu « ⋯ » et barre d'un bloc ouverts le temps de les montrer ; leçon puis accueil après une leçon finie.
- Point 3 : 12 phrases dans `[gribou.visite]` de `tuteurs.toml` (15 mots au plus, vérifié), voix par la route existante de Gribou et le cache de `cli voix relances` ; mouvements réduits : pas de marche.
- Point 4 : pytest `test_sg2_visite.py` (4) ; Vitest `visite.test.ts` (10) ; e2e `sg2-visite.spec.ts` (3).
- Retouches nécessaires : le bouton Focus reste sur le tableau fini ; pendant la visite la barre du bas est refermée (sinon la main levée est cachée) et la carte « Petite pause » n'est pas affichée.
- Tests : pytest 1370 verts ; Vitest 769 verts ; `tsc`, `eslint` propres ; e2e un fichier à la fois : `sg2-visite` 3, `s14f` 4, `s14-accueil` 7, `s14e` 5, `s14d` 8, `sg1-gribou` 4, `lecon-cahier` 17.
- Écarts : depuis une leçon en cours, pas de suite sur l'accueil ; Mes tableaux montré par l'étagère de l'accueil.

## L2 — Intégrer les 9 bibliothèques de symboles (09/12/2026, branche `l2-bibliotheques`)
- Point 1 : 9 fusions `--no-ff` dans l'ordre prévu, sans conflit ; changement de `PROMPT_SCENARIO.md` venu de `lib-pictos` retiré puis ligne `pictos` régénérée (identique) par `cli index --write`, exigée par `test_prompt_is_up_to_date`.
- Point 2 : 40 noms en double ; 20 suppressions (humanites : montagne, livre, porte_conteneurs ; informatique : sablier, empreinte_digitale ; maths-info-eco : dossier, carte_bancaire, pare_feu, cle_usb ; commerce : mallette, carte_bancaire, conteneur, contrat, chandelier ; medecine : gelule, thermometre_medical ; sciences : fusee, appareil_photo ; mecanique-si : vecteur_sortant, vecteur_entrant) et 22 renommages (cerveau_anatomie, champignon_coupe, engrenage_cinematique, haut_parleur_circuit, microphone_circuit, souris_ordinateur, antenne_relais, regle_graduee, prisme_droit, conteneur_maritime, entonnoir_conversion, cible_marketing, urne_vote, echelle_graphique, bouclier_ecu, palette_peintre, ampoule_injectable, seringue_graduee, synapse_med, anticorps_med, estomac_med, enzyme_substrat_med). Fichiers JSON modifiés sans reformatage.
- Point 3 : `sciences.json` (≈ 10 300 jetons, ≈ 7 250 même sans alias) coupé en `physique`, `chimie`, `svt` ; `domains.py` vise les vrais fichiers (`mecanique-si`…) ; commerce raccourci (alias, 13 `doc`) de 7 007 à 5 731 jetons ; tous les domaines sous 18 000 avec la base (max commerce 17 688).
- Point 4 : `docs/SYMBOLES.md` régénéré (938 symboles) ; `docs/symboles/*.md` mis à jour (section « Doublons (L2, 09/12) ») ; e2e nouveau `web/e2e/symboles.spec.ts`.
- Tests : pytest 1531 verts (4 nouveaux, `test_l2_bibliotheques.py` ; 4 attentes de `test_l1_domains.py` mises aux vrais fichiers) ; Vitest 769 verts ; `tsc`, `ruff` propres ; e2e `symboles.spec.ts` 1 vert (Chrome, Next `--webpack`, ports 3771/8771).
- Écarts : coupe de `sciences` (le raccourcissement seul ne suffisait pas) ; ligne `pictos` du prompt régénérée ; alias « roi » retiré de `couronne` (test des pictos) ; e2e de la page créé (il n'existait pas).

## B0a — Comptes (Google et e-mail), tableaux sur le serveur (09/12/2026, branche `b0a-comptes`)
- Point 1 : tables (migration `0006`), Google (code + PKCE, `GOOGLE_OAUTH_PROVIDER`), lien magique (15 min, usage unique, Resend par `app/providers/email.py`, jetables refusés), cookies `HttpOnly`/`Secure`/`SameSite=Lax`, rotation à la connexion, CSRF en double envoi lié à la session.
- Point 2 : leçon sans compte (appareil anonyme `gb_appareil`) ; compte demandé à 10 min de leçon, pour garder les tableaux, pour payer ; rattachement de l'appareil et des tableaux du navigateur à la connexion ; une offre d'essai par e-mail et par appareil.
- Point 3 : `BoardStore` côté serveur (`serverBoards`, `withBackup`, `sendLocalOnce`) ; export JSON et effacement dans les réglages.
- Point 4 : pytest `test_b0a_comptes.py` (31) ; Vitest `account.test.ts` (7) et `store.test.ts` (+4) ; e2e `b0a-comptes.spec.ts` (2).
- Retouches nécessaires : `s14d.spec.ts` simule un élève connecté (« Choisir » demande désormais un compte) ; `db.py` accepte SQLite (tests, e2e) ; le test de migration n'utilise pas `alembic.ini` (sa configuration des journaux coupait ceux des autres tests).
- Tests : pytest 1401 verts ; Vitest 780 verts ; `tsc`, `eslint`, `ruff` propres ; e2e un fichier à la fois : `b0a-comptes` 2, `s14d` 8, `s14e` 5.
- CI verte : https://github.com/redouanend/griboard/actions/runs/48393436905 (commit `a6c15a4`).
- Écarts : âge saisi en nombre à chaque connexion (gardé seulement à la création) ; effacement immédiat plutôt que différé ; la page du lien magique demande un clic.
## I3 — Agir vraiment, compter juste, parler juste (09/12/2026, branche `i3-decision`)
- Point 1 : contrat `geste` / `effacer` / `ecrire` ; refus par le code d'une action annoncée non portée (redemandée une fois avec la raison) ; `effacer` renvoyé au navigateur, éléments retirés du tableau avec le pinceau ; `ecrire` passé à la mini-étape ; prompt « autre suite ⇒ replanifier ».
- Point 2 : `<etat>` avec étapes restantes et leurs titres, élément en cours d'écriture vs dernier fini (avec leur sens), verdict du code ; navigateur : `fini` en plus de `en_cours` (en cours seulement s'il s'écrit) ; prompt : ne rien recompter, rien inventer (étape, partie, couleur), répondre aux questions de cours même en avance.
- Point 3 : champ `verdict`, imposé quand le code a jugé (`by_code` sur la question de l'étape en attente) ; question posée ⇒ `attendre` (contrat) ; prompt : verdict sans ambiguïté, pas de « bonne question », réponse à « tu m'entends ? », mot mal reconnu jamais cité.
- Point 4 : banc 86 cas (+6), critère `effacer`, juge informé des gestes ; banc simulé vert ; aucune mesure payée (commande dans ACTIONS « Après I3 », estimée 0,309 $).
- Tests : pytest 1387 verts (dont `test_i3.py` 17) ; Vitest 772 verts (`wiped.test.ts`, `presented.test.ts`) ; `tsc` : seule l'erreur préexistante `LayoutProps` (types Next absents du worktree) ; ruff, eslint propres. Pas d'e2e (worktree sans serveur Next).
- Tests adaptés : la vérification « C'est plus clair ? » attend désormais la réponse (plus de « je reprends » après une question) ; une décision « tableau » doit dire ce qu'elle écrit.

## L2 (reprise) — Fusion de main dans `l2-bibliotheques` (09/12/2026)
- CI du commit 7421276 verte (run 48395837126) ; rien ne manquait du prompt L2 (doublons réglés dans l'ordre pictos → médecine, les 226 pictos gardent leurs noms ; `docs/SYMBOLES.md` à jour).
- `origin/main` fusionnée (I3, SG2, B0a, plafond 18 000) : conflits seulement dans `docs/ETAT.md` et `docs/JOURNAL.md`, résolus par union.
- Tests après fusion : pytest 1579 verts ; Vitest 783 verts (80 fichiers). Pas d'e2e relancé : aucun symbole ni la page `/dev/symboles` touchés par la fusion (`symboles.spec.ts` lancé en L2).

## I4 — Corriger les échecs des règles fixes, comparer avec Sonnet (09/12/2026, branche `i4-regles`)
- Point 1, les 11 cas refusés par la couche 1 de `apres-i3`, corrigés à la racine :
  - objection_001 (`reponse` « corriger ») : valeurs proches ramenées à une valeur permise quand le sens est sûr (`_NEAR`), jamais pour la reprise ni les actions ; prompt « exactement une de ces quatre valeurs ».
  - transcription_001/002/009 (« pas le thé, le taux », « pas une saison, la raison ») : la consigne était déjà là, Haiku la contournait en corrigeant l'élève ; champ `compris` + refus par le code d'un `dit` qui redit le mot remplacé (redemandé une fois avec la raison) ; pas de 1re phrase dite en avance qui le contient.
  - hors_sujet_001/003 (22 et 36 mots) : le dépassement venait de `dit` qui annonçait déjà le retour à la leçon **plus** une `transition` de 5 à 15 mots ; longueurs comptées sur tout ce qui est dit, `transition` 2 à 10 mots, `dit` ne parle jamais du retour.
  - hors_sujet_006 : le prompt se contredisait (DONNÉES : injection ⇒ `recentrer` ; FORME : `recentrer` « seulement ce qui n'a rien à voir avec la leçon ») ; la forme le dit maintenant aussi.
  - acquiescement_005 (« Euh… » ⇒ « Tu veux qu'on reprenne ? ») : la règle « une ambiguïté ⇒ une question » l'emportait ; une hésitation seule n'est pas une ambiguïté.
  - action_010 : le tuteur redemandait « U p ou U zéro ? » (et une question interdit `replanifier`) ; suite dite clairement ⇒ `replanifier` sans question.
  - cours_012 : définition vague ; une ligne « la définition précise déjà dite ».
- **Règle ou cas faux ?** `cours_005` : **cas trop strict**, « trois fois plus petit… on divise par trois » dit bien le tiers ; fait élargi à `tiers` / `trois`. Les autres règles sont justes : `hors_sujet_001` (12 mots pour « tu m'entends ? ») est cohérent avec le prompt (8 mots), `transcription_*` interdits justes (mot entier, sans accent), `acquiescement_005` sans reprise imposée.
- Point 2 (fond) : deux lignes de prompt pour les défauts fréquents (incompréhension : ne pas redire, autre angle, pas de reprise sans vérifier ; objection : regarder le tableau, montrer, ne pas s'excuser ni effacer ; n'effacer que ce qui est désigné). Le reste noté dans ETAT (« Reste de I4 »).
- Point 3 : `--tuteur` (défaut `ROLE_ECHANGES`) ; estimation selon le modèle (300 jetons de sortie pour Haiku sans réflexion, 1 200 pour un modèle qui réfléchit) ; juge compté à part s'il a le même nom (avant, `sonnet-bas` tuteur et juge estimés 1,81 $ au lieu de 1,42 $). Estimés : haiku 0,310 $, sonnet 1,423 $.
- Point 4 : pytest 1596 verts (`tests/test_i4.py` 17), ruff propre ; web non touché ; aucune mesure payée (commandes dans ETAT et ACTIONS « Après I4 »).
## B0b — Temps compté, offre gratuite, garde-fous (09/12/2026, branche `b0b-temps`)
- Reprise d'une session interrompue sans commit : la partie API (minutes, soldes, garde-fous, `/admin/resume`, migration `0007`, `test_b0b_temps.py`) était faite ; commitée, puis `origin/main` (I3) fusionnée sans conflit (`generation.py` fusionné automatiquement).
- Ajouté : la leçon est enregistrée à son départ (`temps.started` appelé par `/fil`) ; côté web, `lib/temps/temps.ts` (solde partagé, horloge des morceaux, envois), `LessonTimer` dans la leçon, pilule sur le vrai solde (reste en leçons), carte d'un départ refusé (`live-guard`, Major / compte / repos / trop), bonus dans la carte Major, page `/admin`, page `/connexion` centrée.
- Tests : pytest 1440 verts ; Vitest 787 verts ; `tsc`, `eslint`, `ruff` (et `ruff format`) propres ; build OK ; e2e un fichier à la fois : `b0b-temps` 4, `b0a-comptes` 2, `s14d` 8, `s14-accueil` 7, `s14e` 5, `sn4-eleve` 3, `lecon-nouvelle` 20.
- Retouches : `s14d.spec.ts` attend le vrai solde (plus « 18 min » simulées, sauf `?offre=`) ; `fil-fake.ts` accepte `id` et `startBody`.
- Écarts : la page `/connexion` mise en page ici (prévu pour B0e) car c'était court.
- CI rouge au 1er envoi (`test_s13s::test_lesson_as_fast_without_database`) : le contrôle de départ attendait une base injoignable jusqu'au délai de connexion (2 s). Corrigé : attente bornée à 0,8 s (`START_DB_WAIT_S`, puis la base est mise de côté et la leçon part), base lue par le module `app.db` ; `conftest.py` remet le garde de la base à zéro à chaque test.

## B0c — Paiement Stripe, mode test (09/12/2026, branche `b0c-stripe`)
- Point 1 : adaptateur unique `api/app/providers/payments.py` (SDK `stripe` 17 ajouté à `pyproject.toml`), appels synchrones du SDK dans un fil (`asyncio.to_thread`) sous `LimitedPayments` ; retries du SDK coupés (ceux du limiteur, même clé d'idempotence) ; prix par clés de recherche, minutes et jours dans les métadonnées des produits ; `fake` avec son Checkout simulé.
- Point 2 : `POST /paiement/checkout`, `POST /paiement/portail`, retour `?paiement=ok|annule` ; case étudiant exigée et datée ; mention TVA ; « Gérer mon abonnement » dans Réglages → Compte ; note au retour et solde redemandé jusqu'à l'offre.
- Point 3 : `POST /stripe/webhook`, signature vérifiée, événements gardés (`stripe_events`, migration `0008`) ; `invoice.paid`, `checkout.session.completed` (Pass), `invoice.payment_failed`, `customer.subscription.deleted`, `charge.refunded`. Choix : l'offre court jusqu'à la fin de la **période payée** (lue sur les lignes de la facture, stable entre versions de l'API Stripe), jamais prolongée par un simple changement d'abonnement.
- Point 4 : pytest 1640 verts (`test_b0c_paiement.py` 21 : signature valide / invalide / absente / trop vieille, rejeu, chaque offre, case étudiant, 2e abonnement, retour sur le site seulement, renouvellement, échec, résiliation, remboursement, autre application, portail, effacement, adaptateur réel avec un client simulé) ; Vitest 791 ; eslint, ruff propres ; `tsc` : seule l'erreur préexistante `LayoutProps` ; build OK ; e2e un fichier à la fois (API 8043, Next `--webpack` 3043, ports 8000/3000 laissés aux autres) : `b0c-stripe` 1, `s14d` 8, `b0a-comptes` 2, `b0b-temps` 4.
- En plus : effacer son compte résilie l'abonnement ; `/health` annonce `paiement` ; `fil-fake.ts` lit `E2E_API_URL`.

## L3 — Corriger la bibliothèque de symboles d'après la revue visuelle (09/12/2026, branche `l3-symboles`)
- Point 1 : les 6 symboles à refaire redessinés (`lignes_champ_aimant`, `oeil`, `distributeur`, `pitot`, `muscle`, `silence`) et les 43 à retoucher corrigés d'après la colonne « correction proposée » du rapport ; noms et paramètres gardés, accroches gardées (positions déplacées quand le dessin change). `sandwich` devient un sandwich baguette, son ancien dessin est le nouveau picto `hamburger`. Captures avant / après dans `docs/retours/L3/`, rendues par la page `/dev/symboles` avec un catalogue sur mesure (Playwright, Chrome).
- Point 2 : `SHORT_RUN` = 24 px dans `rough.ts` : un morceau de trait entre deux coins plus court est tracé tel quel ; il consomme les mêmes tirages aléatoires, donc les morceaux longs suivants ne changent pas (comparaison avec l'ancien `rough.ts` sur 3 000 polylignes au hasard : aucun morceau ≥ 30 px différent). Règle à elle seule `electron`, `charge_electrique`, `sommateur`, `desintegration`, `fleche_courant` ; les pointes d'arc (`moment`, `boucle_automate`) sont devenues des V dessinés.
- Point 3 : 29 symboles retirés ; le symbole gardé porte `compat` (`noms` résolus avant les alias, `anchors` par ancien nom pour qu'un `lib:<ancien nom>` garde exactement ses accroches — une table commune aurait dépassé la limite de 12 accroches d'un groupe —, `params` pour `balance_commerciale` `etat` et `enzyme_substrat` `complexe`). Les quatre symboles de médecine à paramètres (`hematie`, `leucocyte`, `anticorps_med`, `enzyme_substrat_med`) donnent leur dessin au symbole SVT, comme le demandait le rapport (« garder la variante de profil, les types, l'antigène, les états »).
- Point 4 : un mot ne vise qu'un symbole par domaine (base `general` + `genie-civil` + `pictos` comptée ensemble) et jamais le nom d'un autre symbole : 360 alias retirés sur 292 symboles, gardés sur le symbole dont le nom correspond, sinon le picto, sinon le premier qui le cite. Test `test_l3_symboles.py` (48). Budgets : base 11 938, domaine le plus lourd commerce 17 365.
- Tests : pytest 1633, Vitest 784, e2e `symboles.spec.ts` vert (Chrome).

## B0d — Mise en ligne sur le VPS, préparée et testée sans déploiement (09/12/2026, branche `b0d-deploiement`)
- Pas d'accès SSH dans la session (non coché dans ACTIONS) : tout écrit et testé en local et dans la CI, **arrêt avant le déploiement réel** ; aucun serveur distant, DNS ni secret GitHub touché ; aucune image poussée sur GHCR (le workflow ne pousse que depuis `main`).
- Point 1 : `api/Dockerfile` (contexte racine, `uv sync --no-dev`, uvicorn 1 processus, non root, `/data`), `web/Dockerfile` (Next `standalone` derrière `NEXT_STANDALONE=1`), `docker-compose.prod.yml` (limites 384 + 768 + 320 Mo, redémarrage automatique, ports sur 127.0.0.1, `GRIBOARD_BIND` pour un Caddy en conteneur). Images : api 131 Mo compressée, web 97 Mo ; au repos api 110 Mo, web 40 Mo, postgres 22 Mo.
- Point 2 : `deploiement/caddy/griboard.caddy` (import dans le Caddy de Carrieretudes, 4 cas dans DEPLOIEMENT) ; filigrane en fichiers statiques (`scripts/filigrane.py`, `web/public/filigrane/`, plus aucun appel API sur l'accueil ; vu dans Chrome).
- Point 3 : workflow `deploy` manuel (environnement `production`, clé SSH dédiée, `known_hosts` en secret, jeton GHCR du workflow), `deploie.sh` (pull, sauvegarde avant migration, Alembic, `/health`, retour arrière) ; sauvegarde quotidienne (systemd) 7 jours + 4 semaines, `restaure.sh` ; `api/app/erreurs.py` (journal JSON, alerte e-mail par l'adaptateur au-delà d'un seuil, pause).
- Point 4 : `docs/DEPLOIEMENT.md` (PowerShell), ACTIONS « Après B0d » (adresse de retour Google et webhook Stripe de production) ; tests : pytest 1647 (+7 `test_b0d_erreurs.py`), Vitest 791, `deploiement/test-local.sh` vert ici (sans Docker : Docker Hub fermé), CI `images` verte avec `smoke.sh` (3 services sains, Caddy officiel : en-têtes, `www`, `/api/stripe/webhook` 400 sans signature, `/api/auth/google/callback` ; sauvegarde, restauration, fichier abîmé refusé ; retour arrière d'une version cassée).
- Bug trouvé par l'essai : une variable `GRIBOARD_VERSION` du shell l'emportait sur `.env` et masquait une version cassée ; `deploie.sh` l'exporte maintenant.
- Écarts : Caddy non lancé localement (binaire refusé), vérifié par la CI seulement ; CSP avec `'unsafe-inline'` pour les scripts (Next.js sans nonce).
## B0e — Pages légales, signalement, compte dès le 1er clic (09/12/2026, branche `b0e-legal`)
- Point 1 : `/mentions-legales`, `/cgu`, `/cgv`, `/confidentialite` (textes dans `web/src/lib/legal/texts.tsx`, faits variables par `GET /legal` et `LEGAL_*`) ; bandeau « Brouillon à faire relire » avec `?dev=1` ; aucun mot de l'avenant (test Vitest) ; cookies vérifiés dans le code (4 cookies nécessaires, aucun traceur) et écrits dans la page.
- Point 2 : case CGU + âge à la création du compte (exigée par l'API, version et date), case CGV à l'achat (exigée par l'API, version et date), migration `0009`.
- Point 3 : « Signaler un problème » (menu « ⋯ », carte de fin) : 4 catégories, texte, leçon / tableau / étape joints ; table `reports`, 5 par heure, e-mail échappé aux admins, liste dans `/admin`.
- Ajouts du 09/12 : bouton Compte (accueil, Mes tableaux) et page `/compte` ; `/connexion` sans lien → Google et e-mail ; compte dès le 1er clic (demande et fichier gardés pendant la connexion, leçon lancée au retour ; API : aucun départ sans compte, `TEMPS_SANS_COMPTE_MIN=0`) ; `AccountGate` retiré ; base lente au départ → contrôle juste après, arrêt avec la carte habituelle.
- Tests : pytest 1653 (`test_b0e_legal.py` 13 ; B0a/B0b/B0c et `test_s13s` adaptés : case CGU, case CGV, départ anonyme gardé là où il est testé), Vitest 799, ruff et eslint propres, `tsc` (seule `LayoutProps`, préexistante), build OK. e2e un fichier à la fois (API simulée 8000, Next `--webpack` 3000) : `b0e-legal` 7, `b0a-comptes` 1, `b0b-temps` 4, `b0c-stripe` 1, `s14d` 8, `s14-accueil` 7, `c3-theme` 4, `s13k` 2, `s13k2` 2, `s13z-lancement` 1, `s13zf` 2, `entree-photo` 8, `s14e` 5, `s14f` 4, `sg2-visite` 3, `sg1-gribou` 4, `sn4-eleve` 3, `depart-seul` 2, `lecon-nouvelle` 20, `reponses` 11, `lecon-cahier` 17, `s13y` 3 ; `micro` : 1 échec, le même sur `main` dans ce conteneur.
- Écarts : page `/compte` ajoutée (le « lien vers les réglages » du bouton Compte : les réglages n'existaient que dans la leçon) ; paramètre `email_simule` de `/auth/google`, lu seulement par le Google simulé (un compte neuf par e2e) ; la case CGU est montrée à chaque connexion (exigée seulement à la création).


## B0f — Corrections bloquantes de la revue B0 (10/12/2026, branche `b0f-corrections`)
- C1 / I6 : refus de démarrer en production avec Google, Stripe ou l'e-mail simulés (`ENV=production` ou `PUBLIC_URL` https sur un vrai domaine) ; portes de test (`email_simule`, `/paiement/simule`) fermées en production ; `/health` vérifie Postgres (503 sinon) ; `deploy.yml` exige `sha-<7>` ; `deploie.sh` garde les images en service sous `precedente` (retour arrière même avec la même étiquette) ; `smoke.sh` vérifie le refus de démarrer.
- C2 / I1 : débit par le serveur (`TEMPS_DEPART_MIN` au départ, puis max des envois et du temps servi, écarts bornés à 2 min) ; plafond du jour pour tous ; disjoncteur propre au départ, base injoignable ⇒ départ refusé (code `base`), contrôle tardif qui arrête la leçon si la base tombe ; migration `0010`.
- I2 / I3 : un abonnement par compte (Checkout refusé si Stripe en porte un vivant, Checkout ouverts fermés, doublon résilié et remboursé), Pass ajouté à une offre en cours, remboursement = fin de l'offre (résiliation immédiate), ancien paiement sans effet, grâce de 24 h (pas après un échec), effacement qui résilie tous les abonnements.
- Tests : pytest 1717 (21 nouveaux dans `test_b0f_corrections.py`, dont `deploie.sh` avec docker et curl simulés) ; `test_b0b` (plafond), `test_b0c` (remboursement au prorata retiré), `test_health`, `test_s13s` adaptés ; Vitest temps 6 ; e2e `b0b-temps` 4, `b0c-stripe` 1, `b0e-legal` 7.
- Écart : un 2e Checkout **ferme** le premier au lieu d'être refusé (sinon l'élève qui revient en arrière serait bloqué jusqu'à 24 h) ; refus seulement si l'ancien ne peut plus être fermé.

## G1 — Génération moins chère : moins de refus, presque plus d'escalades (10/12/2026, branche `g1-refus`)
- Point 1 : le texte des erreurs était déjà dans `llm_calls.error_messages` (S08m, migration `0003`) ; ajouté : `fixes` sur les sorties refusées. Fixtures `api/tests/fixtures/g1_refus.json` (15 cas à la main, d'après les types du journal du 10/12 et les messages des synthèses S11d/S11f), rejouées par `tests/g1_cases.py`.
- Point 2 : `app/scenario/mend.py` (champ inconnu retiré, valeur proche, nombre en texte, type ou action mal écrits, geste inconnu retiré, id en double renommé avec ses références suivantes) ; `_declare_overlaps` (deux dessins d'une figure qui se touchent : contact déclaré par le code) ; `_drop_marks` (trait de feutre hors de sa figure ou de sa colonne retiré) ; `Step.overlaps` ≤ 40 ; prompt : plus de déclaration pour deux dessins. Sortie structurée non réactivée (2/9 en S08m).
- Point 3 : `MAX_REPRISES=3`, escalade avec 1 reprise et sans écriture du cache ; compteurs de refus, réparations, reprises et escalades dans `/generation/fil/{id}/cout`.
- Point 4 : fixtures 15/15 refusées avant (sur `origin/main`), 4/15 après ; ≈ 69 % des refus réels réparables ; coût de texte estimé d'une leçon de 5 étapes 0,137 $ → 0,017 $. pytest 1740.
- Écarts : les gestes qui visent un élément absent restent refusés (décision SN2), à trancher ; aucune mesure payée.
- Session interrompue par un redémarrage du serveur avant le commit ; reprise sans perte (travail non commité intact).

## B0g — Retours de l'essai du 10/12 et décisions restantes de B0 (10/12/2026, branche `b0g-retours`)
- Reprise après une interruption : travail non commité gardé (commit `0e9d80a`), fichier téléchargé `shellcheck_py-*.whl` supprimé, `origin/main` (B0f) fusionnée (conflit `RETOURS.md` : version de `main`) ; migration B0g renumérotée `0011` (B0f a pris `0010`).
- Retours 1 à 10, 19, 20 : compte sans âge, prénom une fois, épingle « Ta question » réservée aux vraies questions, pilule relue à la déconnexion, JSON lu proprement (`/scenario/preparer` en cause), menu au-dessus des épingles, cadre de la visite, étagère, « Reprendre » / « Revoir depuis le début », section Compte retirée des réglages, flèche « Suivant ».
- Décisions : médecine + SVT, comptes inactifs (3 ans), copie chiffrée hors VPS + alerte, étapes sautées comptées à leur durée normale, attente sans action plafonnée à 2 min, autre notion en pleine leçon (titre mis à jour, cas `action_012`).
- Revue B0 : I4, I5, I7, I8 ; textes légaux mis à jour.
- Tests : pytest 1740, Vitest 805, e2e `b0g-retours` 4, `lecon-cahier` 17, `sn4-eleve` 3, `b0b-temps` 4, `b0e-legal` 7, `b0a-comptes` 1, `sg2-visite` 3, `s14e` 5, `lecon-cone` 4, `lecteur` 25, `exemples-s05c` 4, `lecon-nouvelle` (S11g, plan) 3 ; `check-sauvegarde.sh` vert sur Postgres 16 local ; shellcheck vert.

## D1 — Documents : PDF de cours et de TD (10/12/2026, branche `d1-documents`)
- Interrompue une fois par un redémarrage du serveur ; reprise sans perte (travail commité au fur et à mesure).
- Une notion d'un cours (demande tapée avec le document, retours 16, 17, 29) : jamais de choix d'exercice, seulement les pages de la notion lues, autres notions sur la carte de fin ; sondages Wooclap retirés.
- Le bon exercice (12, 13, 15) : numéro du document dit et retrouvé, rappel de la page d'avant posé au début, pages de l'exercice dans l'épingle, ouvertes en grand.
- Départ (11, 14) : carte de choix avant toute leçon (un seul `POST /generation/fil`), TD lu seulement autour de l'exercice choisi, heure au dixième et une ligne par étape du départ dans le journal.
- Circuits (25) : contrôle `circuit` (dipôle relié par ses deux bornes, fil coupé sous un dipôle, flèches) ; test avec le circuit de « La loi d'Ohm ».
- Cas réel CM3 utilisé localement pour régler `notion_of`, `notion_pages` et `outline` (non commité).
- Tests : pytest 1809 et Vitest 814 (après fusion de `origin/main`), e2e `entree-photo` 8, `s13zg` 3, `s13k2` 2, `s13zf` 2, `s14-accueil` 7, `b0e-legal` 7, `s14f` 4.
## B0h — `/admin` complète, portail simulé, grille au même endroit (10/12/2026, branche `b0h-admin`)
- Point 1 : `GET /admin/tableau` et page `/admin` (CA jour/mois/total, par offre, remboursements, abonnés actifs, coût et coût par minute décomptée, marge ; élèves avec tri et recherche) ; table `payments` et colonne `cancel_at_period_end` (migration `0012`), écrites par le webhook (`customer.subscription.updated` ajouté).
- Point 2 : portail simulé `/api/paiement/portail-simule/{id}` (annuler à la fin de la période, renouveler, factures), mêmes événements signés que le vrai portail, 404 en production ; le Compte affiche « résiliée, prend fin le … ».
- Point 3 : `api/app/grille.py` (grille révisée du 10/12, réglage `GRILLE`), `GET /offres`, copie `web/src/lib/offers/grille.json` vérifiée par pytest ; fenêtre Major, CGV et CGU lisent la grille ; le faux Stripe la vend ; minutes créditées toujours celles de Stripe.
- Demande en cours de session (coordinateur) : coût de `/admin` < `/cout` (0,046 $ contre 0,0825 $). Cause trouvée par lecture du code et reproduite en test : un échec d'écriture quelconque mettait la base de côté 2 min et perdait toutes les écritures du journal ; corrigé (`unreachable`, `Ledger` des coûts, vidage avant `/admin`, textes à la taille des colonnes, transcription journalisée). `test_b0h_cout.py`.
- Tests : pytest 1780 (`test_b0h.py` 12, `test_b0h_cout.py` 5 ; anciennes valeurs de grille adaptées dans `test_b0b_temps`, `test_b0c_paiement`, `test_b0f_corrections`, `test_s13s`), Vitest 809, e2e `b0h-admin` 2, `b0c-stripe` 1, `s14d` 8, `b0e-legal` 7 (ports 3417/8417, Chrome, `next dev --webpack`).
- Session interrompue par un redémarrage du serveur ; reprise sans perte (commit de travail `e472719`).

## Grille, minutes ajustées (10/12/2026, branche `grille-1012`)
- Valeurs (commit précédent) : Mensuel / Trimestriel / Annuel 320 min, Étudiant 180, Pass 280 (`api/app/grille.py`, `grille.json` régénéré), `TEMPS_SEMAINE_MIN` 20 → 15.
- Tests qui écrivaient la grille en dur : ils lisent maintenant `app.grille` / les réglages (`test_b0b_temps`, `test_b0c_paiement`, `test_b0f_corrections`, `test_b0h`), sauf `test_grid_defaults_are_the_revised_grid_of_10_12`, seul gardien des valeurs décidées ; pytest vérifie aussi que le gratuit de `offers.ts` (30, 15) suit les réglages.
- Site : `DEFAULT_GRID.gratuit.semaine` 15 ; pilule simulée (`?offre=gratuit`) 18 → 12 min ; Vitest (`offers`, `legal/texts`) et e2e (`s14d`, `b0c-stripe`, `b0h-admin`) lisent `grille.json` / `offers.ts` ; comparaison « Major ≈ 2,4 €/h ». Les pages légales lisaient déjà la grille.
- Docs : ligne « Grille actuelle » en tête de la grille de SPEC, ACTIONS « Grille révisée du 10/12 » (métadonnées 320/320/320/180/280), ETAT.
- Tests : pytest 1809, Vitest 814, e2e `b0h-admin` 2, `b0c-stripe` 1, `s14d` 8 (le 1er test de `s14d` a échoué une fois au démarrage à froid, repassé seul).
## R2 — Retours des leçons du 10/12 : changement de notion, résultats écrits, épingles (10/12/2026, branche `r2-retours`)
- Point 1 (retour 30) : cause trouvée en lisant le fil : le modèle renvoie le plan du début (seul plan qu'il voit dans la conversation) avec l'étape ; comme le nouveau plan réutilisait les ids de l'ancien, `_with_plan` l'acceptait et la leçon repartait sur l'ancien plan. Corrigé : plan du modèle ignoré après un `replanifier`, ids neufs, toutes les étapes préparées après l'étape jouée jetées, en-tête d'une étape préparée avant le changement jamais remis (`plan_rev`), nouveau plan rappelé au modèle à chaque étape. Ancien programme barré sous les yeux de l'élève (`look` de la caméra) puis « Nouveau programme ». Test simulé avec un modèle qui renvoie l'ancien plan : rouge avant, vert après.
- Point 2 (retour 32) : résultat d'une réponse numérique juste écrit par le code au début de l'étape suivante, sans appel (`_with_result`).
- Point 3 (retour 33) : demandes d'action jamais épinglées (texte et intentions de la décision) ; « bonne question » retiré par le code (décisions, relances, mini-étapes).
- Point 4 : matière informatique pour l'apprentissage automatique, titre de l'onglet = titre du tableau ; retour 34 (encadré qui déborde, cercle qui coupe le texte) non fait, noté dans ETAT (cause pas sûre sans le tableau de l'essai).
- Le simulateur sait écrire les étapes d'un plan réécrit (ids neufs : question ou explication, figure si demandée).
- Tests : pytest 1822, Vitest 832, e2e `b0g-retours`, `s14f`, `reponses`, `s13zc` (ports 3471/8471, Chrome).

## T1 — Grille à trois offres (10/12/2026, branche `t1-trois-offres`)
- Grille Essentiel / Plus / Intensif × mensuel / trimestriel / annuel + Pass, plans `<offre>_<periode>`, clés Stripe `griboard_<offre>_<periode>` dérivées de la grille ; offre Étudiant retirée partout (checkout, Stripe, admin, CGV, Compte, tests).
- Migration `0013` : `plan` à 32 caractères (`essentiel_trimestriel` dépassait 16 sous Postgres).
- Gratuit 10 min par semaine.
- Fenêtre « Passer à Major » refaite d'après la maquette décrite dans T1 (bascule, 3 cartes avec icône SVG, coches, Plus encadrée, Pass à part) ; badge « Le plus choisi » retiré (promesse invérifiable, MARKETING §9).
- Tests réécrits pour lire `app.grille` / `grille.json` (test de structure de la grille au lieu des valeurs en dur).
- Tests : pytest 1828, Vitest 832, build OK, e2e `s14d` 8/8 (Chrome, `PW_CHANNEL=chrome` ; 1er test rouge une fois au démarrage à froid du serveur de dev, vert relancé seul).
## R3 — Symboles justes et notions proposées (10/12/2026, branche `r3-symboles-notions`)
- Point 1 (retours 31, 36) : symbole `lib:` seulement pour l'objet lui-même, jamais par image (`PROMPT_SCENARIO.md` « Imager les mots » et « Ordre de préférence », tête de la liste du domaine) ; avertissement `symbol_label` du validateur quand l'étiquette d'un symbole ne correspond ni à son nom ni à ses alias (`scenario/symbol_labels.py`), journalisé, jamais un refus (personnages, pictogrammes et humanités exclus : un nom propre ou une idée y est normal). Prompt de base 11 994 jetons estimés.
- Point 2 : `too_few_figures` dit qu'un dessin libre compte ; vérifié que `mend.py` et `repair.py` n'ajoutent aucun symbole (15 refus G1 rejoués).
- Point 3 (retour 37) : notions de fin choisies et nommées en français (terme anglais entre parenthèses) par un appel court du modèle des échanges (`entree/notions.py`), filtrées par le code (pages du cours, clic possible) ; une notion « Français (anglais) » retrouve ses pages par chacun de ses noms.
- Tests : pytest 1867 (`test_r3_symboles_notions.py` 45) ; CI verte après une correction (filigrane « histoire » : faux avertissements sur `personnage`).

## C1 — Corrections de la revue de nuit (10/12/2026, branche `c1-revue-nuit`)
- Bogues : I3 (lecture par parties : l'ancienne annulée, jamais écrite sur la nouvelle ; `wait()` suit la dernière partie), I2 (`replan` quelle que soit la forme ; nouvelle notion sans plan refusée par `contradiction` ; navigateur : plan appliqué aussi pour « autrement »), I4 (compliment retiré seulement en tête de phrase), I5 (images des seules pages utiles, plafond 200 Mo, PDF libéré après 15 min sans usage).
- Argent : I1 (prix Stripe comparés à la grille au démarrage en mode `stripe` et à chaque checkout : écart journalisé, offre refusée), M2, M3 (ligne de remboursement d'un doublon seulement s'il est remboursé ; remboursement à la main sans fin de l'offre gardée).
- Données : migration `0014` (`debited = minutes`), propriétaire des lectures et des leçons (404 pour un autre compte).
- Valeurs par défaut : I6 (plafonds par adresse et par IP, globaux à 0 ; `ESSAIS_PAR_IP_JOUR=10`), M5 (étape sans voix : 2 min au plus), M4 (lectures sans leçon journalisées sous `lecture-<id>`).
- Interprétation : « un plan vide est refusé » appliqué au changement de notion (`titre` sans `plan`) ; un `replanifier` sans `titre` ni `plan` reste permis (le prompt le prévoit : « `plan` si tu sais »).
- Tests : pytest 1896 (`test_c1_revue_nuit.py` 23), Vitest 832, lint sans erreur, build OK (node_modules copié en liens durs : le lien symbolique sortait de la racine de Turbopack), e2e `s13zc` 3, `entree-photo` 8 (Chrome, `PW_CHANNEL=chrome`).


## SEO1 — Référencement et onglets (10/12/2026, branche `seo1-referencement`)
- Pastille : `scripts/icones/petit.svg` (tête de Gribou lisible en 16 px) et `grand.svg` ; `scripts/images-site.mjs` écrit `icon.svg`, `favicon.ico` (16 + 32), `apple-icon.png` 180, `icon-192/512`, `icon-maskable-512` et `opengraph-image.png` (next/og lancé hors serveur : image fixe, jamais rendue à la demande ; une version `opengraph-image.tsx` était rendue à chaque requête sous `cacheComponents`, abandonnée) ; `app/manifest.ts`.
- Onglet : `useTabTitle` dans la leçon au fil, les exemples et la relecture.
- Pages publiques : `lib/seo/site.ts` (`publicPage` : titre, description, canonique, Open Graph et Twitter avec l'image, redonnée par chaque page car un `openGraph` de page remplace celui de la racine) ; `robots.ts`, `sitemap.ts` ; JSON-LD Organization (accueil) et Product/Offer (grille) ; `noindex` sur leçons, tableaux, compte, connexion, admin, dev. Nouvelle page `/offres` (aucune page d'offres n'existait), liée depuis le pied de page.
- ACTIONS « Après SEO1 » : Search Console (propriété Domaine, TXT chez OVH), Bing (import depuis Google ou CNAME), sitemaps, carte de partage.
- Tests : Vitest 844 (`seo.test.ts` 12), build OK (node_modules en liens durs), e2e `seo1` 4, `b0e-legal` 7, `s14-accueil` 7 (Chrome, `PW_CHANNEL=chrome`).

## R4 — Retours de l'essai de nuit (10/12, branche `r4-retours-nuit`)
- Changement de notion (38, 39, 41) : étape jouée coupée après le temps en cours (API `cut_step`, `plan.coupe` ; navigateur : étape et voix coupées), sections du nouveau programme numérotées à partir de 1 (`renumbered`), compteur « Étape N sur M » du nouveau programme (`g_progN_n`, `restartOf`), carte de fin sans les notions déjà vues (`otherNotions`).
- Choix juste (40) : résultat écrit (`result_element`).
- Notation (44, 45) : `scenario/notation.py` (formules `$…$` au tableau, markdown retiré, phrases dites sans `*`), `lib/lesson/notation.tsx` (sous-titres, épingles).
- Jugement (43) : `indexed()` avant le parseur restreint. Départ (42) : pages de l'épingle dessinées à côté de la leçon, notions de la carte de fin envoyées après coup (`notions`), mesuré en test simulé.
- Tests : pytest 1927 (`test_r4_retours_nuit.py` 31 ; `test_r2_replan` et `test_s08p` adaptés : `g_prog2_n`, `$R_A$`), Vitest 837 (`r4.test.ts` 5), build OK (copie en liens durs), e2e `s13zc` 3, `s14f` 4, `reponses` 11, `entree-photo` 8 (Chrome).

## R5 — Une erreur de mise en page n'arrête jamais une leçon (10/12, branche `r5-mise-en-page`)
- Retour 46 : étape 1 refusée 7 fois pour sa mise en page puis leçon arrêtée (0,26 $ perdus).
- Code : étiquette de figure centrée dans sa figure ou posée à une place libre (`validate.py`, `_label_spots`) ; dernier recours `scenario/drop.py` (`keep_without`) : étape gardée sans les éléments fautifs ou sans la figure, jamais d'escalade ni d'échec pour une erreur de placement (ou `schema` d'un élément de figure) ; au plus 3 éléments retirés sans nouvel appel, la figure entière au dernier essai.
- Journal : `CallRecord.dropped` (base : dans `error_messages`, sans migration), `/cout` : `dropped`, `dropped_steps`, `dropped_items`.
- Rejeu : fixtures G1 13/15 passent (11 réparés + 2 gardés), les 3 cas du prompt sans escalade.
- Tests : pytest 1940 (`test_r5_mise_en_page.py` 13).

## R6 — Coupure dans la même notion, départ, retours 47 à 53 (10/12, branche `r6-coupure-depart`)
- Coupure (DECISIONS 9 h 31) : signe `inutile` de la décision, appliqué par le code (`skips`, `skip_rest`, `replan(skip=True)`), jamais pour refaire, ralentir, un exemple ; étape suivante réécrite avec la note `FIL_SKIPPED`.
- Départ (47) : polices chargées au démarrage (`app/warm.py`), plus d'attente de la lecture pour une notion nommée (`GET /entree/{id}?attendre=1`), attentes du navigateur en parallèle ; journal depuis le clic (`demande`, `vérification`). Simulé : 4,5 s → 1,9 s.
- Pause (48), schémas (49, `FIL_DIAGRAM` hors prompt de base), accueil vidé au retour (50), « Où en es-tu ? » en Pas à pas seulement (51), vitesse dite à voix haute non enregistrée et `speedChosen` (52), plein écran dans la barre (53).
- Tests : pytest 1956 (`test_r6_coupure_depart.py` 16), Vitest 855 (`r6.test.ts` 6), build OK, e2e `r6` 2, `s14-accueil` 8, `sn4-eleve` 3, `s13zc` 3, `entree-photo` 8 (Chrome).

## R7 — Une question par étape en « Je participe » (10/12, branche `r7-questions`)
- Décision 10/12 10 h 27, retour 54 : une question courte par étape sauf l'introduction et « À retenir », aucune en « J'écoute ».
- Code : `api/app/generation/questions.py` (`with_questions` : le code met les `kind` du plan ; `question_error` : étape refusée et réparée si la question manque, répète le genre précédent, est trop longue ou ouverte sans raison ; `genre_of`, `genre_note`, `word_found`) ; branché dans `fil.py` (`set_mode`, `_with_plan`, `replan`, `_write`, `_explained` pour une étape coupée avant sa question), `prompts.py` (messages du départ et des étapes), `judge.py` (mot manquant jugé par le code), `check.py` (message « plan says 'question' »), `report.py` (type `question`).
- Schéma : `Question.genre` facultatif (`predire`, `calcul`, `qcm`, `completer`), obligatoire dans le format forcé (`forced._REQUIRED`, limite de 24 paramètres facultatifs déjà atteinte) ; `scenario.schema.json` et `types.ts` régénérés ; `docs/SCENARIO.md`.
- Prompt de base : règle `notions_cles` retirée (11 994 → 11 919 jetons) ; consignes R7 dans les messages du fil seulement.
- Mesure simulée (réservoir conique) : questions 2 → 5, appels de génération 10 → 10, 0 appel de jugement, +6 668 jetons d'entrée et +439 de sortie par leçon (≈ 0,0009 $ avec Haiku).
- Simulateur : suit le `kind` demandé et écrit une question courte d'un autre genre ; banc `comparer --fil` : juste à toutes les questions sauf la 2e.
- Tests : pytest 1972 (`test_r7_questions.py` 16 ; 4 fichiers adaptés), Vitest 855, build OK (copie en liens durs), pas d'e2e (aucune page touchée).

## R8 — Départ fiable et saut intelligent (10/12, branche `r8-depart-saut`)
- Retours 55 à 57 de l'essai du 10/12 (10 h 50) et deux règles décidées après R7 (points 5 et 6).
- Départ (55) : délai du navigateur tenu pendant la lecture et la carte de choix, relancé à chaque événement ; événement `attente` du serveur toutes les 15 s (`_Feed.follow`, jamais compté par `?depuis=`) ; `web/src/lib/lesson/startWatch.ts`. Plan d'une mauvaise longueur ajusté par le code (`api/app/generation/plan_fit.py`) : trop court → `length` abaissée, trop long → étapes fusionnées ou retirées en fin de plan, plus de 48 → coupé avant validation ; redemandé seulement sous 4 étapes.
- « On avance » (56) : `speed_asked` / `voice_speed` (`judge.py`) : la vitesse ne change que sur une demande sur la voix ; « plus vite » ambigu → saut de la fin de l'étape s'il reste une étape.
- Saut intelligent (57) : champ `connu` de la décision, `known.py` (`known_said`, `covers`, `useful`), `FilGenerator.without_known` ; étapes couvertes retirées du nouveau plan, ce que l'élève sait dit au modèle à chaque étape (`FIL_KNOWN`).
- Journal (4) : étape `génération`, ligne `first_step_s` (depuis le clic, depuis la génération, délai du navigateur `delai_ms`), `start_times` dans `/cout`.
- Point 5 : « Où en es-tu ? » en Pas à pas seulement juste après une réponse fausse (`scaleAfter`, `withWrong`). Point 6 : 1re étape d'une autre notion en `explain` (`FilSession.openers`, `with_questions`, `question_error`).
- Tests : pytest 2011 (`test_r8_depart_saut.py` 38 ; 4 fichiers adaptés), Vitest 861 (`r8.test.ts` 6), build OK (copie en liens durs), e2e `sn4-eleve` 3, `lecon-nouvelle` 20, `r6` 2, `s13zc` 3 (Chrome).

## R9 — Notion retrouvée dans toutes les langues, correction des réponses fausses (10/12, branche `r9-notion-correction`)
- Notion retrouvée (58) : `api/app/entree/notion_find.py` (code → lexique → appel court au modèle des échanges sur les titres seuls), branché dans `plan_parts` (async) et `_from_reading` par `entree.locate_notion` ; seules les pages de la notion lues ; terme du cours dans l'énoncé et la carte de fin ; journal `notion … found by …` et étape `notion` du départ. Pluriels en -aux/-eux (`scan._singular`).
- Correction (59) : `correction_beat` / `wrong_answered` (`fil.py`, dans `_with_result`) : question réécrite, bonne réponse dessous, une phrase dite, au début de l'étape suivante, sans appel.
- Numérotation (60) : `board_number`, `session.numbering` aussi dans la même notion, champ `start` des listes numérotées (code seulement, hors schéma).
- Sous-notions (DECISIONS 11 h 55) : champ de décision `sauter`, `known.skipped`, `without_known(..., drop)`.
- Tests : pytest 2028 (`test_r9_notion_correction.py` 17, `test_r4_retours_nuit` adapté), e2e `r9` 1/1 (Chrome, fixture `r9-correction.json` vérifiée par pytest).

## E1 — Page « Mon examen » (10/12, branche `e1-mon-examen`)
- Page `/examen` (`web/src/components/examen/ExamView.tsx`) : notions du cours trouvées par le code (`api/app/entree/exam.py`), appel court seulement si moins de 3 ; sans cours, un appel court (4 à 8 notions du programme) ; route `POST /examen` (`api/app/routes/examen.py`) ; cours envoyé avec `examen=true`, rien lu à l'ouverture.
- La page est un tableau de Mes tableaux (mode `exam`, filtre « Examens ») ; état de chaque notion et leçon de chacune dans la `query` du tableau (`web/src/lib/examen/exam.ts`, `keep.ts`), sans migration.
- Un tableau par notion à la demande (`POST /generation/fil` avec `examen`, `sujet`, `notions` ; `LessonRequest.exam`, `EXAM_REMINDERS`), pages de la notion seules ; « ← Mon examen » coche la notion ; examen blanc (pages des notions, 3 à 5 questions corrigées en direct).
- Tests : pytest 2048 (`test_e1_mon_examen.py` 20), Vitest 868 (`exam.test.ts` 7), build OK, e2e `e1-examen` 2/2, `s14e` 5/5, `s14-accueil` 8/8, `r9` 1/1, `lecon-nouvelle` 20/20 (Chrome).

## E2 — Corrections de la page « Mon examen » (10/12, branche `e2-examen-retours`)
- Retours 61 à 64 de l'essai du 10/12 (13 h 15).
- Notions (61) : un appel court sur les titres seuls (`api/app/entree/exam.py`, `EXAM_SYSTEM` réécrit comme R3 : vraies notions en français, terme anglais entre parenthèses, plus `titre`), repli sur les titres du code (échec, trop peu, plus de 12 s).
- Sous-titre (62) : nom du cours donné par l'appel, sinon titre du PDF (`files.pdf_title`, `Document.title`), sinon 1re ligne de la 1re page (`course_title`).
- Départ (63) : texte des pages de chaque notion et de l'examen blanc préparé par le code à l'ouverture de la page (`exam.prepare`, `Upload.prepared`, `POST /examen/preparer`) ; au clic, `_exam_text` + `entree.text_part` : aucune lecture par un modèle. Mesuré en simulé : 1re étape 0,1 s.
- Examen blanc (64) : `plan_fit.fit_mock` (3 à 5 questions, « Question N : … », étapes sans question retirées), `with_questions` / `question_error` avec `every`, mode toujours « Je participe » (`FilSession.mock`), `EXAM_REMINDERS["blanc"]` et `FIL_MOCK_PLAN` ; simulateur : question dès la 1re étape.
- Web : `prepareExam` (`web/src/lib/examen/exam.ts`) appelé à l'ouverture de la page (`ExamView.tsx`), 404 = cours expiré.
- Tests : pytest 2066 (`test_e2_examen_retours.py` 18 ; `test_e1_mon_examen`, `test_r7_questions` adaptés), Vitest 869, build OK (copie en liens durs), e2e `e2-examen` 2/2 et `e1-examen` 2/2 (Chrome).

## R10 — Le tableau suit l'élève : reprise, retour à une étape, tout effacer, autre notion (10/12, branche `r10-reprise`)
- Retours 65 à 68, principe du 10/12 13 h 57 (point 7) et relecture de `INTERVENE_SYSTEM` (point 8).
- Module `api/app/generation/settle.py` (règles du code après la décision : `settle_resume`, `step_asked`/`back_decision`, `wipe_all_asked`/`wipe_decision`, `other_notion_asked`, `exam_target`, `for_decision`), appelé par `judge._decision` ; contrat : autre notion sans `replanifier` redemandée.
- Décision : champs `revenir`, `effacer_tout`, `remettre`, `taille` ; plan de `replanifier` jusqu'à 8 ; prompt : « L'élève gère le tableau », effacer, forme « tableau » qui redessine sur demande, `recentrer` seulement non scolaire. `FIL_ASK` et `FIL_REPLANNED` ajustés.
- Route (`_answered`) : `revenir`, `effacer_tout`, `remettre`, `taille`, `examen_rang` ; `FilSession.exam_notions`/`exam_rank` ; l'énoncé vu par la décision sans la règle D1.
- Navigateur : `waitsAfter` (`chat.ts`), `awaitReply` (boîte ouverte après une question), `goBack` (`goToStep`), `wipeAllIds` (`wiped.ts`), « remets-le », zoom ; `openExamNotion` (`LiveLoader.tsx`) ; `boardUrl`/`examBody` envoient les notions de la page pour un tableau de notion.
- Tests : pytest 2111 (`test_r10_reprise.py` 45), Vitest 874 (`r10.test.ts`), build OK, e2e `r10-reprise` 11/11 (nouveau, `fil-fake` : option `extra`), `s13zc`, `s13ze`, `reponses`, `e1-examen`, `e2-examen` (Chrome).

## C2 — Actions exécutées par le code et annuler / rétablir (10/12, branche `c2-actions`)
- DECISIONS 10/12 13 h 57, 14 h, 14 h 30 ; document « Contrôle conversationnel » (sections 01, 02, 03, 10, 12).
- Registre `api/app/generation/actions.py` (`REGISTER`, `available`, `block`, `check`, `legacy`, `moves_of`) ; bloc `<actions>` dans le message de décision (seulement les actions possibles) ; champ de décision `tableau` ; prompt : renvoi à `<actions>`, `dit` n'annonce pas l'action ; `back_decision` dit « D'accord. ».
- Route (`_answered`) : `actions_tableau`, `impossible`, `impossible_voice` ; étape en avant par `_step_ahead` → `replan` sans appel au modèle ; `etat.annulable` / `retablissable` (historique du navigateur).
- Navigateur : `web/src/lib/lesson/actions.ts` (exécuteur pur, transactions, annuler / rétablir sur plusieurs niveaux, `keptOnBack`, `sizedView`, `editedBoard`, `inksOf`) ; `LessonScreen.tsx` (`doActs` à la fin de la phrase dite, pastille `act-note`, taille d'écriture gardée, retour à une étape sans faire réapparaître ce qui a été effacé avant) ; `Board.tsx` (`inks`, `zoom`, `pagesView`) ; `LiveLoader.tsx` (`boardActs`).
- Tests : pytest 2135 (`test_c2_actions.py` 24), Vitest 880 (`actions.test.ts` 6), build OK (copie en liens durs), e2e `c2-actions` 2/2 (nouveau : effacer, annuler, rétablir, annuler ; écris plus gros), `r10-reprise` 11/11, `reponses` 11/11 (Chrome ; `fil-fake` : option `extras`).
- Reste : `agrandir` un élément, schéma ajouté / redessiné dans le tableau principal, déplacements dans l'historique (voir « Reste de C2 »).

## C3 — Versions : jamais d'ancien élément après une interruption (10/12, branche `c3-versions`)
- DECISIONS 10/12 14 h 30 ; « Contrôle conversationnel », sections 04, 05, 07 et 12.
- API : `revision` (= `plan_rev`) dans `/suite`, `/question`, l'intervention, le `plan` réécrit, `GET /fil/{id}` ; `next_step` réécrit une étape préparée pour une révision plus ancienne ; `SuiteBody.absents` → `FilSession.absent` (dans la signature, consigne `FIL_ABSENT`) ; `HandBody.tour` → `FilSession.turn`, `_late` / `_stale` (avant le modèle et après la décision, dans la route simple et le flux) ; `plan.saut` (`de`, `avant`, `apres`) pour un saut en avant ; `POST /fil/{id}/plan/retour`.
- Navigateur : `web/src/lib/lesson/versions.ts` (`stepNeeds`, `missingOnBoard`, `Turns`, `readJump`, `revisionOf`, `current`) ; `fil.ts` (`lessonRev`, `revs`, action `reject`, `playable`) ; `actions.ts` (`Nav`, `withNav`, `moves`) ; `LessonScreen.tsx` (`goBack` enregistré, `doMoves`, hooks `onEdits`, `onPlanBack`) ; `LiveLoader.tsx` (tour envoyé, réponses tardives ignorées, étape jetée si elle utilise un élément effacé, `planBack`).
- Tests : pytest 2146 (`test_c3_versions.py` 11), Vitest 894 (`versions.test.ts` 14), build OK (copie en liens durs), e2e `c2-actions` 2/2, `r10-reprise` 11/11, `reponses` 11/11 (Chrome).
- Reste : voir « Reste de C3 » dans ETAT.

## C4 — Départ plus rapide (10/12, branche `c4-depart`)
- DECISIONS 10/12 14 h 30 ; retours 47, 55, 58, 63 ; « Contrôle conversationnel », section 09.
- API : `StartClock.mark(at=…)`, `posted` ; marques `document reçu`, `pages lues`, `1er temps`, `voix du plan prête`, `1re voix prête`, `voix de l'étape 1 prête`, `reste lu` ; `POST /fil/{id}/depart` (`1er mot joué`, `1er mot de l'étape 1`), `start_stages`, `/cout` → `start_times.etapes`. Lecture : `scan.first_pages`, `entree.split_notion`, `read_rest`, `read_part(notion=True)`, `Upload.rest_*` ; `_later_pages`, `FilSession.rest_*`, `prompts.rest_note` / `REST_TAG`, `_next_when_read`. Départ : `FilGenerator._first_beat`, `_same_first`, événement `temps`, `first_done` (attendu par `next_step`). Voix : priorités (`LessonVoice.prepare/warm/_part`, `Priority.LIVE` pour l'accueil, le programme, le 1er temps).
- Navigateur : `fil.ts` (action `temps`, `partial`, `playable`), `LiveLoader.tsx` (`wholeVoice`, `reportSeen`, `postedAt`).
- Réglages : `LECTURE_PREMIERES_PAGES=2`, `LECTURE_SUITE_ATTENTE_S=12`, `PREMIER_TEMPS_SEUL=true`.
- Banc simulé (avant → après) : notion d'un cours long, 1er mot joué 25,5 → 9,0 s (pages lues 21,0 → 5,5 s) ; sans document, 1er mot joué 4,0 s (inchangé), 1er temps 5,0 → 3,0 s.
- Tests : pytest 2155 (`test_c4_depart.py` 9), Vitest 897 (`c4.test.ts` 3), build OK (copie en liens durs), e2e `lecon-nouvelle` 20/20 (Chrome).
- Reste : voir « Reste de C4 » dans ETAT.

## C5 — Départ réel : plus de premier appel refait en entier (10/12/2026, branche `c5-depart-reel`)
- Cause (code, retour 69) : un en-tête lu dans le flux mais refusé n'était ni réparé ni gardé ; le départ entier (en-tête + étape 1) était redemandé par un appel complet, plan livré avec l'étape 1.
- Point 1 : `/cout` → `refusals` (type, 3 erreurs du validateur de 200 caractères) et `start_calls` (1er octet, en-tête lu, étape 1 lue, fin) ; en-tête refusé journalisé avec ses erreurs.
- Point 2 : `mended_header` (`check.py`) / `mend_header` (`mend.py`) ; sinon `_fix_header` (en-tête seul, lancé dès le refus, pendant le flux) ; l'étape 1 du flux gardée.
- Point 3 : `mend` (temps sans `say`, `say` trop long coupé, élément sans `id`), `drop.without_ghosts` (gestes vers un absent, départ seulement), reprise des seuls temps fautifs (`faulty_parts`, `fil_part_repair_message`, `_parse_part`) ; `FIL_START` dit les longueurs du schéma.
- Point 4 : banc `test_c5_depart_reel.py` : étape 1 refusée → 1er mot 4,0 s comme sans refus ; en-tête réparé par le code → 4,0 s ; en-tête redemandé seul → 5,5 s.
- Simulé : `SimulatedLLM` répond aux reprises d'en-tête seul et de temps fautifs.
- Tests : pytest 2166 (`test_c5_depart_reel.py` 11). Web non touché.
- Reste : voir « Reste de C5 » dans ETAT.
## O1 — Cohérence des réponses aux interventions, mesures de l'oral (10/12, branche `o1-oral`)
- Prompt `docs/sessions/O1.md` ; priorité changée en cours de session par Redouane (coordinateur) : cohérence d'abord (réponse à côté, annonce sans faire, reprise au mauvais endroit) ; coupure et fin de parole laissées telles quelles ; mesures gardées.
- API : `generation/coherence.py` (contrôles), `judge.py` (champ `cible`, section COHÉRENCE du prompt, contrôle dans `_decision`, `soft_ok` / `fallback` dans `_again`, `early_ok` avant la 1re phrase en flux, `Decision.target` / `first_s`), `presented.py` (`reponses`, tableau vide), `FilSession.answers`, `POST /fil/{id}/intervention/temps`, entrées d'intervention avec `tour`, `debut_s`, `repris`, `temps`.
- Banc : `generation/banc_interventions.py` (48 cas, simulé et `--reel`).
- Navigateur : `lib/lesson/oral.ts` (`OralTimes`, `postOralTimes`), marques dans `LessonScreen.tsx` (fin de parole, reprise) et `LiveLoader.tsx` (tour, décision, 1re phrase).
- Tests : pytest 2173 (`test_o1_coherence.py` 18), Vitest 901 (`oral.test.ts` 4), build OK, e2e `r10-reprise` 11/11, `s13w` 1/1 (Chrome).
- Reste : voir « Reste de O1 » dans ETAT.


## V1 — Validations du 10/12 et comptes gratuits (10/12/2026, branche `v1-validations`)
- Lu : DECISIONS 10/12 17 h 50, ETAT « Reste de C4, E1, E2, R3, R5 ».
- Point 1 : programme écrit sans être lu quand l'étape 1 est prête (`opening.ts` `quietProgramme`, `LiveLoader.tsx` `quietPlan`) ; `drop.trim_says` (phrases qui citent un élément retiré) ; `validate.free_symbols` (symbole mal étiqueté → boîte simple, sinon retiré), `symbol_labels.mislabelled`.
- Point 2 : « Vue » seulement en fin de tableau, sinon « En cours » + « Reprendre » ; migration `0015` `course_texts`, `app/entree/kept.py` (keep, restore, find, purge), branché dans `routes/examen.py` et `routes/generation.py`, effacé avec le compte, exporté, purgé par la tâche quotidienne (`inactifs.start` tourne aussi quand les comptes inactifs sont coupés) ; CGU §6 et Confidentialité.
- Point 3 : existant vérifié (I4, C1) ; ajoutés : pas de minutes pour une adresse jetable, `COMPTES_PAR_IP_JOUR=3`, `LIENS_PAR_HEURE=30` + alerte à 80 % (`links_alert_due`, `_links_alert`), +32 domaines jetables.
- Point 4 : `docs/revue/textes-publics.md`.
- Tests : pytest 2183 (`test_v1_validations.py` 17 ; `test_r3`, `test_b0g`, `test_c1` adaptés), Vitest 900 (`v1.test.ts` 3), build OK, e2e `e1-examen`, `e2-examen`, `lecon-nouvelle` verts (`S08l` : préparations comptées seulement quand la leçon attend s2).
- Reste : voir « Reste de V1 » dans ETAT.

## G2 — Gribou vivant et attentes animées (10/12/2026, branche `g2-gribou-attentes`)
- Départ : `GribouStart.tsx` (Gribou au centre qui dessine, barre de crans), `gribou-start.ts` (crans, libellés, `readProgress`, `startScreen`), `gribou-g2.css` ; `LiveLoader.tsx` : événement `progression`, `programmeOn` (posé par `onStepStart`), `<GribouStart key="gribou-start">` dans les deux rendus.
- API : `reading_progress` + `progress=feed.add` dans `_from_reading` (événement `progression`, pages lues en premier) ; aucun autre changement.
- Leçon : `gribou-size.ts` (petit / moyen / gros, `thinksNow`) ; `gribou-anim.ts` (échelle par acte, `bottomPeekSpot`, pose `scratch`) ; `GribouFigure.tsx` (pose `scratch`) ; `LessonScreen.tsx` (attente pendant « Je t'écoute… », `data-size`).
- Tests : pytest 2168 (`test_g2_gribou.py` 2), Vitest 908 (`g2.test.ts` 11), build OK, e2e `g2-depart` 2/2 (`fil-fake` : `progress`, `planAfterRead`), `sg1-gribou` 4/4, `lecon-nouvelle` 20/20, `reponses` 11/11, `s13zg` 3/3, `lecon-cahier` 17/17 (Chrome). Captures `docs/retours/G2/`.
- Reste : voir « Reste de G2 » dans ETAT.

## R11 — Corrections de l'essai de 18 h 28 (10/12/2026, branche `r11-essai-1828`)
- `main` (G2) fusionnée dans la branche avant le travail (avance rapide, aucun conflit).
- Tableau : `api/app/scenario/drop.py` (`with_first_beat`, `broken_figures`, `dangling`, `WITHOUT_FIGURE`), `api/app/generation/fil.py` (`_write(first_beat=…)`, `FIL_FIRST_KEPT`).
- Questions : `fil.py` (`chained`, `_after` → `apres`, `_split` des étapes à question, `BACK_TO_QUESTION`, `ask(waiting=…)`), `routes/generation.py` (`_awaiting`, voix du reste avec `relance`), `coherence.py` (`without_no`, `early_ok(heard)`), `judge.py` ; site : `lib/lesson/fil.ts` (`apres`), `lib/lesson/annex-hold.ts` (nouveau), `LessonScreen.tsx` (pause pendant que la page s'écrit, saut vers la mini-étape), `LiveLoader.tsx` (voix du reste).
- Départ : `routes/entree.py` (`raw_start`, `_raw_result`, dans `read_part` et à l'envoi), `entree/store.py` (`raw_start`), `config.py` (`LECTURE_TEXTE_BRUT`, `LECTURE_TEXTE_BRUT_MIN`), `routes/generation.py` (`reading_progress`, `warming_paused`), `app/warm.py` (morceaux, `starting`).
- Accueil : `components/tableaux/Shelf.tsx` (repliée sous 1 100 px) ; e2e `r11-accueil.spec.ts` (titre de 360 à 1 440 px, étagère, un clic → tableau en build de production).
- Tests : pytest 2215, Vitest 918, build OK, e2e listés dans ETAT.
- Reste : voir « Reste de R11 » dans ETAT.

## R12 — Question posée dans la case « À toi » (10/12/2026, branche `r12-question-a-toi`)
- Retour 78 (essai de 19 h 44) : une question tapée dans la case de réponse était jugée.
- API : `api/app/generation/judge.py` (`typed_question`, `holds_answer`, `_candidates`), `api/app/routes/generation.py` (`/reponse` rend `{"type": "question"}` avant `_over` et le jugement).
- Site : `lib/lesson/answer-flow.ts` (`Judged` `question`, `planVerdict`), `app/lecon/nouvelle/LiveLoader.tsx` (`judge`), `lib/lesson/LessonScreen.tsx` (`askTyped`, `sendHand(…, typedAsk)`, essai non compté).
- Tests : pytest 2243 (`test_r12_question_a_toi.py` 28), Vitest 919 (`r12.test.ts`), build OK, e2e `reponses` 12/12 (Chrome).
- Reste : voir « Reste de R12 » dans ETAT.

## R13 — Après la réponse à une question, la case redevient « Ta réponse » (10/12/2026, branche `r13-reponse-apres-question`)
- Retours 80 et 81 (essai de 20 h 25, « C'est quoi une dérivée ? »).
- 80 : `web/src/lib/lesson/answer-flow.ts` (`afterHand`), `web/src/lib/lesson/LessonScreen.tsx` (`questionOpen`, `sendHand` : ni vérification ni boîte gardée quand la question de l'étape est ouverte ; `send` : texte d'une boîte gardée vers `/reponse`).
- 81 : `api/app/scenario/letters.py` (nouveau : `board_letters`, `without_letters`, `unnamed_letters`, `letters_error`), `api/app/generation/fil.py` (`_named` dans `_write`, reprise partielle de la question pour `question_letters`).
- Tests : pytest 2265 (`test_r13_lettres.py` 22), Vitest 921 (`r13.test.ts` 2), build OK, e2e `reponses` 13/13 (Chrome).
- Reste : voir « Reste de R13 » dans ETAT.

## R14 — Une erreur passagère n'arrête plus la leçon ; base jamais mise de côté au départ (10/12/2026, branche `r14-depart-robuste`)
- Retour 82 (essai de 21 h, et deux autres fois : 1re leçon 40 à 70 s après un redémarrage).
- Causes reproduites : pool plein (5 + 10, 2 s) par les écritures de fond du départ ; préchauffage repris après l'étape 1, fil qui garde le GIL (60 écritures : 0,15 s → 15,5 s, `TimeoutError` sans message = « () ») ; sur Postgres, clé en double entre `started` et la vérification différée du départ (leçon arrêtée « base »).
- API : `api/app/db.py` (`WRITE_SLOTS`, pool 10 + 10 et 10 s, `slow`, `SLOW_STRIKES`, `described`, `open_pool`, garde nommé), `api/app/routes/temps.py` (`_may_start`, `_start_failed`, `started` tolérant), `api/app/warm.py` (`active`, `busy`, `QUIET_S`, pool ouvert d'abord), `api/app/main.py` (`LessonActivity`).
- Site : `web/src/lib/lesson/retry.ts` (`fetchAgain`, `sendSoft`), `LiveLoader.tsx` (voix, préparation : `PREP_ROUNDS`, `/depart`), `lib/lesson/stop.ts`, `lib/temps/temps.ts`.
- CI : service Postgres 16 (`TEST_POSTGRES_URL`).
- Tests : pytest 2276 (+3 Postgres, verts en local), Vitest 929, build OK, e2e `lecon-nouvelle` 21/21, `g2-depart` 2/2 (Chrome, build de production).
- Reste : voir « Reste de R14 » dans ETAT.

## D2 — Décisions du 10/12 21 h 50 (10/12/2026, branche `d2-decisions`)
- Textes : `/offres` « dès 6,99 € par mois sans engagement » (`offres/page.tsx`, prix mensuel le plus bas) ; `SITE_DESCRIPTION` (`lib/seo/site.ts`) ; « pour commencer, une fois par personne » (`offres/page.tsx`, `lib/compte/account.ts`, CGU §3 dans `lib/legal/texts.tsx`).
- CGU version 3 : `api/app/legal.py` (`2026-12-10-v3`), `texts.tsx` (`LEGAL_VERSION`, `LEGAL_NUMBER`, `LEGAL_DATE`), `LegalPage.tsx` ; `api/app/routes/comptes.py` (`cgu_a_accepter`, `POST /compte/cgu`) ; `components/compte/TermsGate.tsx` (nouveau), `AccountButton.tsx`, `FirstNameDialog.tsx`, `HomeForm.tsx`, `lib/compte/account.ts` (`acceptTerms`, `whenNamed`).
- Réglages : `COMPTES_PAR_IP_JOUR=10` (`config.py`, `.env.example`) ; badge « Je lis ton document… » retiré (`LiveLoader.tsx`, `lecon.css`, e2e `s13zg`).
- Figure abîmée : `api/app/scenario/redraw.py` (nouveau), `drop.py` (`Gutted`, `Kept.gutted`), `generation/fil.py` (`redraw_spec`, `_redraw`, rôle `figure` au journal), `routes/generation.py`, `config.py` (`ROLE_FIGURE`).
- Barre de progression : `lib/lesson/jump-back.ts` (nouveau), `LessonScreen.tsx` (`jumpTo`, `backFromJump`), `lecon.css`.
- Tests : pytest 2289 + 3 sautés (`test_d2_decisions.py` 13), Vitest 934 (`d2.test.ts` 2, `d2-cgu.test.ts` 2), lint et build OK, e2e `d2-saut` 1/1 (nouveau), `s13zg` 3/3 (Chrome, build de production).
- Reste : voir « Reste de D2 » dans ETAT.

## R16 — Une demande se rapporte à l'échange qui vient d'avoir lieu (10/12/2026, branche `r16-suite-de-demande`)
- Retour 88 : « ouvre au tableau », « écris-le », « fais un schéma » après une explication orale portent sur cette explication, pas sur l'étape.
- `api/app/generation/referent.py` (nouveau : demande sans objet, dernière réponse, tours, question de précision en attente) ; `presented.py` (`LastExchange`, dernier échange en tête de `<etat>`) ; `judge.py` (champ `porte`, section RÉFÉRENT du prompt, contrôle appelé dans `_decision`, modèle simulé) ; `coherence.py` (`referent` : mots-clés de la dernière réponse, pas de retour à l'étape, précision posée une fois) ; `fil.py` (`FilSession.referent`) ; `routes/generation.py` (comptage, mémoire de la dernière réponse, explication passée à la mini-étape) ; `prompts.py` (`fil_ask_message` : 900 caractères).
- Banc : 8 enchaînements `ref-` dans `banc_interventions.py` (simulé 68/68).
- Tests : pytest 2323 + 3 sautés (`test_r16_suite_de_demande.py` 34). Site non touché.
- Reste : voir « Reste de R16 » dans ETAT.


## R15 — Voix des tuteurs sur la carte, un seul « Bonjour », page de réponse ouverte (10/12/2026, branche `r15-voix-choix`)
- 85 : la parole réservée à la carte des tuteurs tant qu'elle est ouverte (`lib/lesson/floor.ts` : `cardOpen`, `markCard` ; `TutorChoice.tsx` ; `tutors.ts` `playPhrase` option `card`). Bogue pas reproduit en e2e (build de production, Chrome, API simulée).
- 86 : salut retiré par le code en tête de l'étape 1 et de l'accroche (`api/app/scenario/greeting.py`, `check.py`, `generation/fil.py`, `generation/hook.py`) ; accueil et programme commencés jamais redemandés après un changement de tuteur (`LiveLoader.tsx`).
- 87 : parler ne ferme plus la page de réponse en cours d'écriture (`onHush`, `LiveLoader.tsx`).
- Tests : pytest 2296 + 3 sautés (`test_r15_salut.py` 7), Vitest 940 (`r15-voix-choix.test.ts` 6), e2e `r15-voix-choix` 1/1 (nouveau), `s14d` 8/8, `s13q` 2/2 (Chrome, build de production).
- Reste : voir « Reste de R15 » dans ETAT (dont le retour 89, non traité).

## T2 — Trier les tests (10/12/2026, branche `t2-tri-tests`)
- Mesures avant/après, couverture par paquet, durée de chaque e2e et fichiers supprimés : `docs/recette/TESTS.md` (nouveau).
- pytest 233 s → 63 s (bancs de C4, C5, R11 sans attentes fixes ni mesures refaites ; R14 raccourci ; `pytest-xdist`, `pytest-cov`) ; couverture 93,2 % sans baisse ; Vitest 20 → 17 s.
- e2e : jeu court de 8 fichiers (`npm run e2e`) en CI (job `e2e`, 2 morceaux) ; `npm run e2e:tout` pour le reste ; `comparaison` supprimé, `exemples-s05c` fusionné, `lecteur` et `lecon-exemples` allégés, `c2-actions` et `r10-reprise` plus rapides ; `b0c-stripe`, `b0h-admin`, `s13p` réparés.
- `CLAUDE.md` : consigne Playwright avec le jeu court et les fichiers par page.
- Tests (après fusion de R15) : pytest 2327 + 3 sautés, Vitest 940, e2e jeu court 62/62, `r15-voix-choix` 1/1.
- Reste : voir « Reste de T2 » dans ETAT.

## R17 — Bouton « Pas à pas » et question de Gribou jamais sautée (11/12/2026, branche `r17-pas-a-pas-gribou`)
- 90 : bouton « Pas à pas » dans la barre du haut, à côté de « Je participe / J'écoute », `aria-pressed`, même réglage et même annonce que la case des réglages ; caché en cahier quand la barre de mode l'est (`LessonScreen.tsx`, `lib/lesson/step-toggle.ts`, `lecon.css`).
- 89 : une question de Gribou est posée en entier ou pas du tout (`lib/lesson/gribou-turn.ts` : `atQuestion`, `waitTurn`, `askAgain` ; `askQuestion` rend `gribou`/`ecrit`/`coupee`/`rien` ; `Speaker.cut` ; `gribouAsk` de `LiveLoader.tsx` ; effet de la question de `LessonScreen.tsx`). En retard : attend la fin de la voix qui joue ; question quittée : jamais dite ni montrée ; coupée alors qu'elle attend : reposée.
- Tests : Vitest 953 (`r17.test.ts` 14), build OK, e2e `r17-pas-a-pas` 1/1, `r17-gribou` 2/2 (nouveaux, le 1er rouge sur l'ancien code), `s13zd`, `lecon-nouvelle`, `s14f`, `sg1-gribou`, `s13u`, `s13zf`, `reponses` verts (Chrome, build de production).
- Reste : voir « Reste de R17 » dans ETAT.

## R18 — La page de réponse est un brouillon ; « On reprend ? » par la décision (11/12/2026, branche `r18-page-brouillon`)
- Même page : `etat.page` envoyé par le navigateur ; `FilGenerator.open_page` / `_ask_on_page`, `FilSession.pages`, `FIL_PAGE_NOTE` (`fil.py`, `prompts.py`) ; `routes/generation.py` (`_answered` : page mode sauf changement de sujet, `page` dans les réponses, `pages` dans `GET /fil/{id}`, `QuestionBody.page`).
- Mise en page : `layout.on_pages` / `annex_root`, `validate._place_cahier` (le flux de la page repris, page qui s'allonge), `resolve` (`annexes[].steps`, caméra sur la page), `content.annex_problems` (éléments de la même page permis), `routes/scenario.py` (`fil.pages`).
- « On reprend ? » : `presented.Shown.page`, ligne « Page de réponse ouverte » dans `<etat>`, section courte du prompt de décision, `settle` garde « non », `resume_choice` → `reprendre` ; modèle simulé.
- Site : `fil.ts` (`pages`, « mini » avec `page`, `filScenario`), `opening.ts`, `annex.ts` (`pageSteps`, `pageOfSteps`), `camera.ts`, `resume-ask.ts` (`RESUME_QUESTION`, `resumeOfDecision`, `resumeChoice`, `inTime`), `LessonScreen.tsx` (page entière, `pageWait`, « On reprend ? » par `sendHand`, secours en 4 s), `LiveLoader.tsx` (`resume`).
- Tests : pytest 2335 + 3 sautés (`test_r18_page_brouillon.py` 8), Vitest 960 (`r18.test.ts` 7), e2e `r18-brouillon` 1/1 (nouveau ; `fil-fake.ts` : option `pages`), `s13zc`, `s13u`, `s13q`, `s13ze`, `lecon-nouvelle`, `reponses`, `r10-reprise` verts.
- Reste : voir « Reste de R18 » dans ETAT.

## P1 — Confidentialité du micro, coûts suivis, décisions strictes (11/12/2026, branche `p1-micro-couts`)
- Confidentialité : `lib/legal/texts.tsx` (paragraphe `#micro`, ligne Mistral, `PRIVACY_NUMBER` 4 / `PRIVACY_DATE`, `versionLine`), `LegalPage.tsx` ; phrase et lien sous le micro à la 1re leçon (`lib/lesson/mic-privacy.tsx`, `listen-note` de `LessonScreen.tsx`, 12 s). CGU inchangées : pas de réacceptation.
- Coûts suivis : `routes/admin.py` (`_follow`, `suivi.jour` / `suivi.semaine`, `ESCALATION_ALERT` 0,12) ; `voice/lesson.py` (`_served` : `tts_calls.outcome = "cache"`, une fois par phrase et par leçon) ; `lib/admin/admin.ts` (`Follow`, `percent`, `tokens`, `rolesOf`), `AdminBoard.tsx` (tableau « Coûts suivis », alerte).
- Décisions strictes : `judge.py` (`read_decided_full`, `read_judged_full`, `unknown_fields`, `mistyped`, notes `champ: …`, jugement redemandé une fois), `journal.py` (`NOTE_PREFIX`, `unknown_count`), `fil.py` (`unknown_fields` dans `/cout`), `routes/generation.py` (`_log_exchange` écrit les notes).
- Brave : `lib/lesson/p1-brave.test.ts` (erreur `network` → enregistrement → transcription ; erreurs dites). e2e `micro` rouge connu, ne couvre pas ce cas : non réparé.
- Tests : pytest 2350 + 3 sautés (`test_p1_micro_couts.py` 15 ; `test_r6_coupure_depart` instable sous charge, vert seul), Vitest 969, lint et build OK, e2e `b0h-admin` 2/2, `b0e-legal` 7/7, `lecon-nouvelle` 21/21, `micro` 1/2 (rouge connu).
- Reste : voir « Reste de P1 » dans ETAT.
## R19 — Ordres directs et transcription (11/12/2026, branche `r19-ordres-directs`)
- Ordres : `web/src/lib/lesson/orders.ts` (`matchOrder`, `cleanOrder`, `CONFIRM`, `schemaId`, `heardFor`) et `api/app/generation/orders.py` (`match`, `clean`, `summary`), table commune `api/tests/fixtures/ordres.json` (83 cas).
- Site : `LessonScreen.tsx` (`runOrder`, `applyActs`, `applyUi`, ligne `heard`, `sendHand(…, direct)`), `LiveLoader.tsx` (`orderTold`, `orderDone`, `confirmPhrase`, `applyReplan` sorti de `handUp`, `unclear`), `actions.ts` (`Tx.ui`, `withUi`, `Done.ui`), `oral.ts` (`elapsed`), `tutors.ts` (8 situations), `lecon.css` (`.heard-line`).
- API : `POST /generation/fil/{id}/ordre` (`OrderBody`, `_main_step`), `FilSession.orders`, `/cout` (mesures R19) ; `config/tuteurs.toml` et `voice/tutors.py` (8 situations de confirmation).
- Tests : pytest 2422 + 3 sautés (`test_r19_ordres.py`), Vitest 1049 (`r19.test.ts`), e2e `r19-ordres` 1/1 (nouveau), `c2-actions` 2/2 (adapté), `r10-reprise` 11/11, `reponses` 13/13, `lecon-nouvelle` 21/21.
- Reste : voir « Reste de R19 » dans ETAT.
## D3 — Décisions du 11/12 02 h 15 (11/12/2026, branche `d3-decisions`)
- e2e de la semaine : `.github/workflows/e2e-semaine.yml` (`npm run e2e:tout`, dimanche 3 h heure de Paris, 4 morceaux, `workflow_dispatch`, traces gardées en cas d'échec) ; `docs/recette/TESTS.md`, `CLAUDE.md`.
- e2e rouges : `s13p` (test : la page annexe visible est la copie dans la fenêtre) ; `s13y` (bogue : « C'est plus clair ? » puis 4 s de silence laissait la leçon en pause ; `holdsAfterCheck`, `answer-flow.ts`, `LessonScreen.tsx`).
- Question de Gribou écrite gardée dans la bulle jusqu'à la réponse (`keepsWritten`, `gribou-turn.ts` ; `writtenAsk`, `LessonScreen.tsx`) ; e2e `r17-gribou`, `reponses`, `s13zd` adaptés.
- CGU v3 partout : 409 `cgu` au départ d'une leçon (`_who_may_start`, `temps.py`) et pour « Mon examen » (`terms_required`, `comptes.py`, `examen.py`) ; site : `lib/compte/terms.ts` (`withTerms`), `TermsGate` (ouvert sur demande, monté dans `app/lecon/layout.tsx`), `LiveLoader.tsx`, `exam.ts`.
- Réparation partielle pour toute étape (`fil.py`) ; banc simulé `test_d3_reparation.py` : part des étapes passées à Sonnet 17,2 % → 4,4 % (p = 0,26), 5,6 % → 1,4 % (p = 0,15).
- Tests : pytest 2343 + 3 sautés, Vitest 972, e2e `s13p`, `s13y`, `d3-cgu` (nouveau), `r17-gribou`, `reponses`, `s13zd`, `sg1-gribou`, `r10-reprise`, `s13w`, `s13u`, `lecon-nouvelle`, `e1-examen`, `e2-examen`, `b0e-legal`, `s14-accueil`, `sn4-eleve` verts.
- Reste : voir « Reste de D3 » dans ETAT.

## B4 — Étude : bibliothèque de cours et d'annales (11/12/2026, branche `b4-etude-bibliotheque`)
- Rapport : `docs/recherche/bibliotheque.md` (sources libres et licences, annales et droits, ahaboard, 3 options, recommandation, 9 questions).
- Aucun code, aucun test touché.
- Reste : décision de Redouane avant toute session de code.

## I1 (illustrations) — Étude : illustrations au trait pour les accroches (11/12/2026, branche `i1-etude-illustrations`)
- Rapport : `docs/recherche/illustrations.md` (150 scènes par matière, 4 pistes chiffrées avec licences et style, format SVG avec ancres et mots-clés, génération en direct, tableau coût / qualité / risque, 8 questions).
- Recherches web : prix Cloudflare Workers AI, Black Forest Labs, fal.ai, Google, OpenAI, Recraft ; délais Artificial Analysis ; licences des banques ; US Copyright Office.
- Aucun code, aucun test touché, aucune image générée.
- Reste : décision de Redouane, puis l'essai sur 10 scènes.

## A3 — Fin de leçon : étoiles, gros boutons, récap avec quiz et cartes (11/12/2026, branche `a3-fin-de-lecon`)
- Reprise d'une session arrêtée par erreur : son travail non commité relu, gardé, et mis à **nos libellés et notre style** (identite-et-limites) : « On continue », « Ton récap », « Revoir le tableau », « Partager », « Quitter » ; « Il t'a plu, ce tableau ? » sur post-it ; papier crème, encre bleu canard, Gribou qui félicite.
- API : `routes/fin.py` (note, récap, `/admin/notes`), `generation/recap.py` (appel Haiku par l'adaptateur, contenu entre balises), modèles `LessonRating` et `LessonRecap`, migration `0016`, export et effacement du compte ; verrou par leçon libéré aussi en cas d'échec.
- Site : `components/fin/` (EndScreen, Stars, RecapView, FinishConfirm, fin.css), `lib/fin/` (fin.ts, overview.ts), page `/lecon/[exemple]/recap`, `admin/AdminRatings.tsx` ; `LiveLoader.tsx` (EndCard retirée) ; `LessonScreen.tsx` : 3 champs de `LiveHooks` et ≈ 20 lignes.
- Tests : pytest 2453 + 3 sautés, Vitest 1069, e2e `a3-fin` (nouveau), `s14f`, `sg2-visite`, `b0h-admin`, `lecon-nouvelle` verts.
- Reste : voir « Reste de A3 » dans ETAT.

## P2 — Leçons plus pédagogiques, voix au même niveau (11/12/2026, branche `p2-pedagogie-voix`)
- Prompts : `docs/PROMPT_SCENARIO.md` § 3 (situation concrète, prédiction tôt, erreur tentante entourée, « Autrement dit », calcul par l'élève ; Mon exercice : grandes étapes cochées, méthode demandée avant chaque pas, élément entouré, erreur corrigée avec pourquoi puis recalculée, vérification par l'élève ; nos propres exemples, rien d'ahaboard), place reprise ailleurs (11 945 jetons < 11 950) ; `docs/PROMPT_PLAN.md` (`piège:`) ; `api/app/generation/questions.py` (`FIRST_GENRE`, `METHOD_NOTE`, `METHOD_AGAIN`, `first_question_note`, piège dans `FIL_QUESTION_GENRE`), `prompts.py` (envoi avec chaque étape à question).
- Banc : `api/app/generation/banc_pedagogie.py` (`--fichiers`, simulé, `--reel`, `--budget`, `--enonces`, `--sortie`) ; avant : 0/16 leçons avec les trois essentiels, méthode d'abord 0/10 ; simulé : consignes 16/16.
- Voix : `api/app/voice/loudness.py` (ffmpeg loudnorm deux passes, −16 LUFS, −1,5 dBTP), `VoiceCache.put` (`lesson.py`), `VOIX_SONIE_LUFS` (`config.py`, `.env.example`), `app.voice.cli normaliser` ; ffmpeg dans `api/Dockerfile`, `Dockerfile.dev`, CI. Tests : `VOIX_SONIE_LUFS=0` par défaut (`tests/conftest.py`), plus rapides et sans test temporel rouge en CI.
- Tests : pytest 2466 + 3 sautés (après fusion de main), Vitest 1070 (`test_p2_pedagogie_voix.py` 22).
- Reste : voir « Reste de P2 » dans ETAT.

## B1 — Écriture du tableau au choix, tableau téléchargeable (11/12/2026, branche `b1-ecriture-export`)
- Écriture : `lib/lesson/settings.ts` (`WRITINGS`, `PRINTED_FONT`, `withWriting`, `handFont`), `lib/lesson/writing.ts` (compte), réglages de `LessonScreen.tsx` ; API : `students.board_writing` (migration `0017`), `POST /compte/ecriture`, `ecriture` dans `/auth/moi` et l'export ; `lib/compte/account.ts` (`saveBoardWriting`).
- Export : `lib/export/board-export.ts` (nom du fichier, coupes des pages, polices intégrées, PDF écrit à la main, PNG), `lib/export/source.ts`, `components/export/BoardDownload.tsx` et `export.css` ; menu « ⋯ » et fin de leçon (`EndScreen.tsx`, `endButtons`).
- Tests : pytest 2453 + 3 sautés (`test_b1_ecriture.py`), Vitest 1099 (`lib/export/b1.test.ts`), e2e `b1-export` 2/2 (nouveau), `a3-fin`, `lecon-cahier` (S08n) adaptés, `lecon-nouvelle`, `s14f`, `c3-theme`, `r6`, `b0g-retours` verts.
- Reste : voir « Reste de B1 » dans ETAT.

## A2 — Tableau sans fin (11/12/2026, branche `a2-tableau-sans-fin`)
- Reprise d'une session arrêtée par erreur (changements non commités relus, gardés, terminés).
- Réponses au tableau dans une zone à droite du cahier, à hauteur de ce qu'elles expliquent (`zones.py`, `layout.py`, `validate._zone_top`, `resolve.py`), 2e question dans la même zone ; caméra qui glisse en 0,6 s et revient ; − / + (40 à 100 %), « Vue d'ensemble », « Revenir à la leçon », glisser pour déplacer (style Griboard).
- Supprimés : fenêtre annexe, croix, « On reprend ? » à compte à rebours, « Tes questions ». Fin de zone : reprise directe ou « C'est plus clair ? » par la décision.
- Tests : pytest 2479 + 3 sautés, Vitest 1086, e2e `a2-sans-fin` (nouveau, plus longue image pendant un glissement 100 ms), `s13p`, `s13q`, `s13v`, `s13zc`, `s13ze`, `s13zg`, `r10-reprise`, `r18-brouillon`, `lecon-nouvelle`, `reponses`, `a3-fin` verts.
- Reste : voir « Reste de A2 » dans ETAT.

## B2 — Partager le replay avec la voix (11/12/2026, branche `b2-replay`)
- API : `app/replay.py` (instantané : validation, prénom retiré, voix trouvées dans le cache seulement, groupes SN1, questions si cochées), `app/routes/replay.py`, table `replays` (`accounts/models.py`, migration `0019` après `0018` de R20), effacement et export du compte.
- Site : `lib/replay/replay.ts`, `components/replay/ShareReplay.tsx` et `replay.css`, page `app/replay/[token]/` (métadonnées Open Graph, carte de départ, « Essayer Griboard », post-it des questions), bouton « Partager » de la fin (A3), boutons de « Mes tableaux », copie de la leçon avec ses zones (`revisit.ts`, `LiveLoader.tsx`), `robots.txt`.
- Vidéo : étude MediaRecorder (mesures dans ETAT « Reste de B2 »), non livrée.
- Tests : pytest 2498 + 3 sautés après fusion de R20 (`test_b2_replay.py` ; `test_r6_coupure_depart` et `test_r11_essai_1828` rouges une fois en suite complète, verts seuls : délais connus), Vitest 1115 (`lib/replay/b2.test.ts`), e2e `b2-replay` 2/2 (nouveau), `a3-fin`, `b1-export`, `s14e`, `seo1`, `sn4-eleve` verts.
- Reste : voir « Reste de B2 » dans ETAT.
## A1 — Deux modes, clic sur le tableau, réponses rapides (11/12/2026, branche `a1-modes-clic`)
- Modes « Je participe » / « J'écoute » (nos noms) ; « Je participe » reprend le pas à pas des questions (« Où en es-tu ? » après une réponse fausse) ; bouton « Pas à pas » retiré, réglage « Chaque phrase attend « Suivant » » ; anciennes valeurs et nos noms lus partout (`modes.ts`, `mode_value`).
- Clic sur un élément : pointillés + menu « Explique-moi ça / Encore plus simple / Montre un exemple » (papier crème, Caveat), clavier (Tab, Entrée/Espace, Échap) ; `…/bloc` reçoit `cible` {id, texte} ; l'élément cliqué est l'ancre de la zone de réponse (A2).
- Réponses rapides : choix + « Je ne sais pas » sous la question d'une étape ; 2 réponses de la décision (`reponses_rapides`, nouveau champ facultatif) + « Je ne sais pas » sous une question du tuteur.
- Main levée : menu « J'ai pas compris / Va plus loin / Un exemple ? » envoyé tout de suite, sur ce qui vient d'être dit (référent R16).
- Tests : pytest `test_a1_modes_clic.py` (21), Vitest `a1.test.ts` (13), e2e `a1-clic` (6, nouveau) ; `lecon-nouvelle`, `reponses`, `r10-reprise`, `r17-pas-a-pas` (réécrit) verts.
- Reste : voir « Reste de A1 » dans ETAT.

## R20 — Une leçon survit à un redémarrage de l'API (11/12/2026, branche `r20-lecon-durable`)
- Retour 91 : l'état utile d'une leçon au fil est gardé en base (`lesson_states`, migration `0018`, `api/app/generation/durable.py`), écrit en tâche de fond après chaque étape envoyée et chaque intervention décidée ; effacé avec le compte, purgé 24 h après la dernière activité.
- Une requête sur une leçon inconnue en mémoire la recharge (`revive`, dans la dépendance `fil_owner` et le récap A3), puis continue : étapes envoyées jamais réécrites, étape pas encore envoyée réécrite.
- Site : « elle a expiré » seulement pour une leçon vraiment introuvable, avec « Reprendre ce tableau » (copie du navigateur, sans appel) à côté de « Nouvelle leçon » (`lib/lesson/gone.ts`).
- Route d'essai `POST /generation/essai/redemarrage` (`ESSAI_REDEMARRAGE`, e2e seulement).
- Tests : pytest 2491 + 3 sautés (`test_r20_lecon_durable.py` 11), Vitest 1108 (`r20.test.ts` 4), e2e `r20-redemarrage` 2/2 (nouveau), `sn4-eleve`, `a3-fin`, `lecon-nouvelle` verts.
- Reste : voir « Reste de R20 » dans ETAT.

## T4 — Le tableau en quatre zones, la vie de l'animation (11/12/2026, branche `t4-zones-animation`)
- Quatre zones nommées `fil`, `visuel`, `programme`, `aparte` (`layout.ZONE_NAMES`), réservées dès l'en-tête (`Header.quatre_zones`, mis par le code pour toute nouvelle leçon cahier ; anciennes leçons inchangées) ; `zone` sur `text`, `list`, `figure` ; `cahier.zones` et `cahier.vierges` dans la mise en page.
- Une étape qui ne tient plus dans son écran ouvre une zone vierge sous tout ce qui est écrit ; la caméra glisse vers son haut.
- Animation : crayon vérifié, karaoké sur papier crème (dits en noir, le reste en gris), choix faux entouré en rouge et bon en vert toujours, l'horloge attend la fin du glissement de la caméra avant d'écrire (`settleTimes`).
- Refus par le code : `duplicate` (même contenu dans deux zones d'une étape), `axes` (repère sans graduations ni noms d'axes) ; changement de notion : l'ancien « Au programme » est effacé, le nouveau écrit sous « Au programme ».
- Tests : pytest `test_t4_zones.py` (9), Vitest `t4.test.ts` (6), e2e `t4-zones` (2, nouveau, captures de chaque zone, plus long écart entre images 50 ms) ; `a2-sans-fin`, `lecon-nouvelle`, `reponses`, `s13zc`, `r10-reprise` verts.
- Reste : voir « Reste de T4 » dans ETAT.

## Q1 — Savoir où ça rate à l'oral : traces, corpus, critères (11/12/2026, branche `q1-qualite-oral`)
- Traces : une par intervention orale (`POST …/intervention/trace`, `api/app/generation/traces.py`, `web/src/lib/lesson/oral.ts`) : transcriptions définitive et provisoire, texte nettoyé, écho, ordre, annonce, tableau avant / après, temps ; l'API y joint chemin, décision et contrôles. `/cout` → `interventions[].trace`, `traces` ; journal sans les mots de l'élève (`traces.redacted` sur les causes) ; page `/dev/traces` (404 en production) qui range chaque raté en entendre / comprendre / exécuter / annoncer et compte les signaux de bêta.
- Corpus : `corpus_oral.json` (180 phrases dont 55 pièges) et `app.generation.corpus_oral [--reel] [--fois 3]` ; simulé dans pytest. Corrections trouvées par lui dans `settle.py` (une question ou une phrase reprise ne déclenche plus retour d'étape ni effacement ; « attends, j'ai pas compris » n'est plus une pause) et `coherence.py` (« j'écris plus gros »).
- Exécution : cas limites des actions (`test_q1_execution.py`, `q1-execution.test.ts`).
- Entendre : `e2e/oral-audio.spec.ts` (faux micro de Chrome : sa reconnaissance ne marche pas dans ce mode, `audio-capture` ; enregistrement + Voxtral simulé) sur les 40 enregistrements de Redouane : 12/12 ordres survivent, 0 à tort ; `app.generation.audio_oral` (alignement sans réseau, `--reel` Voxtral) ; `docs/recette/audio/LISEZMOI.md`.
- Critères : `docs/recette/CRITERES_ORAL.md` (4 critères, grille de bêta).
- Reprise après interruption : fusion de main (R20, B2, A1 ; conflit d'import dans `routes/generation.py`), `audio_oral.py` réécrit sans `re.compile(` littéral (test des règles permanentes), `q1-traces.spec.ts` réparé (micro autorisé comme `s13u`, traces lues avec leur URL).
- Tests : pytest 2544 + 3 sautés, Vitest 1133, e2e `q1-traces` 2/2, `oral-audio` 2/2, `r19-ordres`, `reponses`, `lecon-nouvelle`, `s13u`, `s13y` verts ; `micro` 1/2 (rouge connu).
- Reste : voir « Reste de Q1 » dans ETAT.
## B3 — « Mon examen » devient un cours (11/12/2026, branche `b3-espace-cours`)
- Plan en chapitres et notions (`api/app/entree/espace.py`, table `course_spaces`, migration `0020`) : chapitres rendus par l'appel court d'E2, sinon un seul ; modifiable sans modèle (renommer, déplacer, retirer, ajouter une notion par une phrase, nouveau chapitre).
- Gardé avec le compte autant que le texte du cours (30 jours), les deux prolongés à chaque usage ; export, effacement, purge ; pages d'avant B3 reprises depuis « Mes tableaux ».
- Progression « À voir / En cours (Reprendre) / Vue », barre du cours et des chapitres, notion suivante sur le post-it, petit exercice = 1re question du quiz du récap d'A3, proposé une fois.
- Accueil : « Un cours » avec « Reprendre un cours » ; « Mes tableaux » : les cours d'abord, filtre « Cours ».
- Tests : pytest `test_b3_espace_cours.py` (24), Vitest `exam.test.ts` (13, réécrit), e2e `b3-espace` (2, nouveau), `e1-examen`, `e2-examen` adaptés.
- Reste : voir « Reste de B3 » dans ETAT.
## D4 — Petits réglages (11/12/2026, branche `d4-petits-reglages`)
- « Plein écran » dit au micro : phrase en cache « Clique ici pour le plein écran. » (situation `plein_ecran`) et bouton qui clignote 3 s ; tapé puis Entrée : comme avant.
- Leçon arrêtée pour les CGU après un départ lent : fenêtre « Les CGU ont changé », puis la leçon est redemandée après « J'accepte ».
- `ALERTE_ESCALADE_POURCENT=12` (réglage) remplace `ESCALATION_ALERT`.
- `voix relances` : arrêt immédiat au crédit épuisé (HTTP 402 / `payment_required`), « Crédit épuisé chez <fournisseur> : arrêt », code de sortie 4 ; autres erreurs inchangées.
- Seuils de temps élargis : `test_r6_coupure_depart`, `test_r4_retours_nuit` (épingle), `test_r11_essai_1828`, `test_r14_depart_robuste` (préchauffage).
- Tests : pytest 2525 + 3 sautés (`test_d4_reglages.py` 6), Vitest 1133 (`d4.test.ts` 7), e2e `r19-ordres`, `d3-cgu`, `lecon-nouvelle`, `s14f` verts.
- Reste : voir « Reste de D4 » dans ETAT.

## R21 — Jeu complet e2e réparé, crédit épuisé d'une voix (11/12/2026, branche `r21-e2e-credit`)
- `lecon-cahier` (zoom minimal 0,3 d'A2) et `lecon-cone` (case renommée par A1) : tests périmés, mis à jour.
- `micro` : vrai bogue : la réponse à une question dite pendant l'ouverture n'était jamais montrée ; la question est gardée et posée par le chemin habituel au début de l'étape 1 (`kept`, `LiveLoader.tsx`, `LessonScreen.tsx`).
- `sg2-visite` : non reproduit ; étape et élément lus ensemble ; artefacts e2e enfin envoyés (`include-hidden-files`).
- Voix : `ProviderCreditError` (402 / `payment_required`), une alerte au journal, plus d'appel au fournisseur pendant 10 min, leçon sans voix ou voix de secours ; 429/5xx inchangés.
- Tests : pytest 2592 + 3 sautés (`test_r21_credit_voix.py` 14), Vitest 1145, e2e touchés verts.

## R22 — Suivis de T4, R21 et B3 (11/12/2026, branche `r22-suivis`)
- T4 : `duplicate` et `axes` redemandés une fois, puis retirés par le code (2e occurrence, repère nu), journalisés « (duplicate) » / « (axes) » (`drop.py`, `fil.py`).
- R21 : `credit_epuise` dans `GET /admin/tableau`, tuile « Crédit épuisé chez … · refus à HH:MM » sur `/admin` pendant la pause.
- B3 : CGU version 4 (`2026-12-11-v4`, section 6 « Un cours », réacceptation D3), confidentialité version 5 ; nom de cours + plusieurs pages (diaporama, PDF ≥ 4 pages comptées dans le navigateur) → « Un cours ».
- Tests : pytest 2608 + 3 sautés (`test_r22_suivis.py` 7), Vitest 1158, e2e `s14-accueil`, `b0h-admin`, `d3-cgu`, `b0e-legal` verts.

## F1 — Fluidité : temps par temps, en flux (11/12/2026, branche `f1-fluidite`)
- Chaque étape et chaque mini-étape lue en flux : chaque temps validé seul (validateur, préparation), envoyé au site et à la voix (`LIVE`, temps par temps), l'étape entière suit avec les mêmes temps mot pour mot (`api/app/generation/flux.py`, routes `…/suite/flux` et `…/intervention/etape/flux`, `TEMPS_EN_FLUX`).
- Site : temps joués dès que leur voix est là, jamais l'étape suivante avant l'étape entière (`fil.ts` : `filTemps`, `partial` généralisé ; `LiveLoader`).
- Voix réveillée avant chaque décision (`LimitedTTS.wake`, un `HEAD` sans clé) ; accusé immédiat en cache après 1,2 s sans réponse, jamais deux fois de suite (`accuse.ts`, 3 phrases par tuteur).
- Mesures : attentes du lecteur et gels envoyés par le navigateur (`fluidite.ts`, `POST …/fluidite`), `/cout` → `fluidite` (p50, p95, cibles) ; banc simulé `app.generation.banc_fluidite` (1er mot d'une étape attendue p95 13,1 → 5,9 s ; 1re réaction p95 3,9 → 1,25 s ; 1er mot de la réponse inchangé, 3,9 s ; 0 temps mort > 1 s ; gels : 0 à 1 image ≥ 200 ms au chargement).
- Étude `docs/recherche/stt-flux.md` : Soniox recommandé pour un essai, Voxtral Realtime en second.
- Tests : pytest 2585 + 3 sautés, Vitest 1147, e2e `f1-fluidite` 3/3 (nouveau) et 10 fichiers de la leçon au fil verts.
- Reprise : origin/main (T4, R21, R22) fusionnée (situations `accuse_*` et `plein_ecran` gardées ensemble) ; CI rouge corrigée : page de leçon plantée par un tuteur sans `relances` (`LiveLoader.tsx`, `?.`), formatage ruff. Après fusion : pytest 2625 + 3 sautés, Vitest 1167, e2e touchés verts (dont `s14-accueil`, `b0e-legal`, `t4-zones`).
- Reste : voir « Reste de F1 » dans ETAT.
## R24 — Dépôt public : tests sans les fichiers de l'école (11/12/2026, branche `r24-public`)
- Documents d'essai originaux écrits par `api/tests/fixtures/documents/fabriquer.py` (PDF 4 / 3 / 7 / 24 / 5 / 40 pages, photo d'un sujet sans sa figure) et `s09c-lectures.json` réécrit.
- `test_s09b.py`, `test_s09c.py`, `test_s13k.py`, `test_s13k2.py` les lisent ; aucun test sauté pour un fichier absent.
- `.gitignore` : les chemins qui seront retirés de l'historique ; `entrees/README.md` réécrit, chemins de mesure de `ACTIONS_REDOUANE.md` vers `entrees-locales/`.
- Vérifié fichiers de l'école sortis : pytest 2608 + 3 sautés (Postgres) ; aucun e2e ni script ne les lit. Fichiers remis, pas supprimés.
- À regarder avant le public : export ChatGPT `.txt` dans `docs/recherche/`, `comparaison/journal.jsonl` suivi, mentions personnelles dans les docs.
- CI GitHub bloquée par la facturation : vérifications locales seulement.
## R23 — Défauts d'affichage des captures du 11/12 (11/12/2026, branche `r23-affichage`)
- Menu du clic : jamais sur l'élément cliqué ni sur un autre élément écrit ni sous une commande quand une place libre existe (au-dessus, en dessous, à droite, à gauche ; `menu-place.ts`) ; l'élément cliqué est ramené en entier hors des commandes (`revealShift`, `camera.look`) ; commandes marquées `data-cover`.
- « À toi » : la bulle de Gribou ne chevauche plus la boîte ni la barre (place de la bulle gardée pendant une question, `bar-room.ts` ; bulle cachée pendant un glissement de caméra, `data-gliding`).
- Carte de fin : post-it des étoiles à droite du titre, cinq boutons sur une ligne, offre de visite sur une ligne : tout tient en 1280 × 720 et 1280 × 800.
- Grand vide au début : le post-it « Au programme » poussait le titre de l'étape 1 sous lui (règle S08n de la figure pleine largeur) ; réservé sur un tableau en quatre zones (`CahierFlow.programme_y`) ; anciennes leçons inchangées.
- Tests : pytest 2610 + 3 sautés (`test_r23_affichage.py` 2), Vitest 1167 (`r23.test.ts` 9), e2e touchés verts ; CI bloquée par la facturation GitHub.

## P3 — Contrôles de pédagogie de l'essai du 11/12 (11/12/2026, branche `p3-controles`)
- Nouveau `api/app/generation/controls.py` : réponse écrite ou dite avant sa question (`given`), monotonie contredite par la courbe de l'étape (`claim`, SymPy ou évaluateur restreint, jamais `eval`), consigne lue à voix haute (`said`).
- `FilGenerator._controls` : temps fautif redemandé une fois, puis phrase fautive retirée par le code (jamais la question), journal `dropped`.
- Prompt au fil : `FIL_QUESTION_RULE` (« chercher avant la réponse »), `FIL_RIGOR` ; prompt de base inchangé.
- Tests : pytest 2649 + 3 sautés (`test_p3_controles.py` 41), ruff OK, banc simulé 22/22 valides. CI bloquée (facturation).
- Reste : voir « Reste de P3 » dans ETAT.

## R25 — « Recommence la vallée » et la page « Ta question » (11/12/2026, branche `r25-recommence`)
- Ordre direct `redessiner` (« recommence / refais / réécris / redessine » + élément) : l'élément nommé rejoué sur place avec sa voix puis retour où on était ; rien de nommé : l'étape en cours (API `revenir`). Situation `recommence` (3 variantes par tuteur), corpus Q1 186 phrases.
- Zone de réponse (`qN`) en T4 : apartés sans texte du `fil` → `fil`, post-it → `visuel` ; vrai aparté gardé.
- Cause du texte qui sortait des post-it : `"zone": "aparte"` coupé à 624 px au lieu de 288 (`text_width`) ; filet `fit.ts` dans le lecteur.
- « Bon sport ! » venait du modèle : phrase d'adieu seule retirée des phrases dites et des textes de mini-étape.
- « Petite pause » ne s'ouvre plus pendant l'attente d'une réponse de `/bloc` ou d'une zone (`busy`).
- Tests : pytest 2646 + 3 sautés, Vitest 1180, e2e `r25-recommence` 5/5 et fichiers touchés verts. CI bloquée par la facturation.

## F2 — Un départ qui n'est plus refusé pour une broutille (11/12/2026, branche `f2-depart`)
- Cas de l'essai 23 h 10 (leçon `1f6b878c3a59`) : unité vide et `ta = (f(2 + h) - f(2)) / h` réparés par le code, sans appel (`header_defs.py`, `mend_header`).
- Développement d'un appel de def sur l'arbre du parseur restreint (`parse_calls`, `unparse`), égalité vérifiée par SymPy ; defs remises dans l'ordre ; bornes des variables ; def fautive inutilisée retirée.
- Mesure : `/cout` → `depart` (refus, réparations, temps perdu) ; `/admin` → départs refusés et temps perdu (jour, 7 jours).
- Gain estimé sur ce cas : ≈ 15 à 16 s (étape 1 prête vers 5,3 s au lieu d'≈ 21 s).
- Tests : pytest 2719 + 3 sautés, Vitest 1199, e2e `b0h-admin` 2/2, `lecon-nouvelle` 21/21.

## R26 — Petits suivis de R23 et F2 (12/12/2026, branche `r26-suivis`)
- Figure pleine largeur de l'étape 1 (tableau en quatre zones) : réduite à la largeur libre à gauche du post-it « Au programme », juste sous l'énoncé (`CahierFlow._beside_programme`) ; anciennes leçons inchangées au pixel près.
- Menu du clic fermé par un geste de l'élève sur le tableau (glisser, molette, « − / + », « Vue d'ensemble », flèches) : `Camera.onStudentMove` ; un nouveau clic le rouvre au bon endroit.
- Temps perdu exact des départs refusés : table `start_delays` (migration `0021`), écrite quand l'étape 1 est prête, effacée avec le compte ; `/admin` l'affiche au lieu de l'estimation tirée de `llm_calls`.
- Tests : pytest 2726 + 3 sautés (`test_r26_suivis.py` 7), Vitest 1200, e2e `a1-clic` 9/9 (2 nouveaux) et fichiers touchés verts. Captures `r26-*`.

## R28 — Ce que le tuteur décide après une intervention (12/12/2026, branche `r28-decisions`)
- « Je sais pas » : toujours une réponse ; 1re fois un indice nouveau comparé par le code aux relances déjà dites ; 2e fois la réponse expliquée sans appel (`fin`), le navigateur montre la solution (`sais_pas.py`, `judge`, `answer-flow.ts`).
- `taire` refusé pour une vraie phrase ; précision à deux sens avec 2 réponses rapides ; autre notion : 3 étapes au moins, numérotées à la suite ; exemple demandé : au tableau, avec au moins un calcul écrit (`demandes.py`).
- Fin de leçon : « Tu as besoin d'autre chose ? » (phrase en cache par tuteur), « non » ou 5 s de silence → fin (`fin.ts`, `end_decision`).
- Petites fautes réparées par le code : unité vide d'une réponse d'étape, `ask` trop long coupé à sa question si rien n'est perdu.
- Mesure : `/cout` → `interventions[].ms` (fin de parole → texte final → décision → premier mot) ; fin de parole = dernière parole provisoire.
- Tests : pytest 2749 + 3 sautés (`test_r28_decisions.py` 23), banc simulé 72/72, Vitest 1203, e2e `a3-fin` 5/5, `lecon-nouvelle` 21/21, `reponses` 13/13.

## R29 — Banc réel R28 : ambiguïté refusée et décisions redemandées (12/12/2026, branche `r29-banc-r28`)
- « La dérivée double » : une question de précision peut reprendre les mots de l'élève ; `misheard` exige un mot remplacé dans `compris` et ignore les formes du même mot ; prompt.
- Réparé par le code sans 2e appel (`judge.mended`) : question + reprise auto → attendre ; « On attend. » retiré d'une vraie réponse (et jamais dit en avance dans le flux).
- `quick_ask_error` seulement pour une question à choix ; `taire` avec pause refusé si la phrase pose une question.
- `/cout` → `interventions[].redemande` (contrôle, cause), `reparations`, `redemandes` par contrôle ; le banc écrit le contrôle et la cause de chaque redemande.
- Tests : pytest 2760 + 3 sautés (`test_r29_banc.py` 11), banc simulé 77/77. Banc réel à lancer : `--reel --cas r2` (≈ 0,04 à 0,07 $).

## R27 — Revenir à une étape sans rien casser (12/12/2026, branche `r27-retour`)
- Cause de « l'étape 2 » impossible et de `revenir: 6` : les étapes comptées avec les mini-étapes des interventions ; `present`, `_step_back`, `_step_ahead` comptent comme le tableau.
- Retour à l'étape N : titre, programme et zones de réponse gardés (`retour.ts`), mini-étapes jamais rejouées, la question rejouée attend une nouvelle réponse ; croix discrète sur chaque zone (retirée du tableau et de la copie gardée).
- Crash du changement de programme reproduit en simulé (`lesson[pos.seg]` disparu sous une étape coupée) : `keptPosition`.
- En-tête « Étape N sur M » à la suite après une autre notion (numérotation du tableau : R28) ; un aparté seul d'une page « Ta question » à côté des textes.
- « Continuer » caché pendant le jugement d'une réponse (sa réaction d'abord) ; Gribou laisse finir la réponse d'une intervention.
- Tests : pytest 2767 + 3 sautés, Vitest 1215, e2e `r27-retour` 7/7 et pages touchées au vert.
## R30 — Les redemandes viennent de `porte` : le code répare (12/12/2026, branche `r30-porte`)
- Banc réel R29 (5/9, 7 redemandés) : `porte` « reponse » / « doute » sans réponse récente → « etape » par le code (`judge.mended`), sans redemande ; sauf tableau après une réponse ancienne.
- Prompt : `porte` fixé par le système sans réponse récente ; `referent.about` remplit « etape ».
- Question finale retirée d'un `replanifier` (le nouveau plan commence, rien n'attend).
- La 2e tentative garde le texte d'une précision (test `decide` et `decide_stream`).
- Rejeu des 9 cas avec les réponses réelles reconstituées (`tests/fixtures/r30_banc_reel.json`) : 9/9 au 1er appel.
- Tests : pytest 2779 + 3 sautés (`test_r30_porte.py` 19), banc simulé 77/77. Banc réel : `--reel --cas r2` (≈ 0,004 à 0,01 $).

## R31 — Réagir à un choix cliqué avant d'avancer (12/12/2026, branche `r31-choix`)
- Cause probable : la phrase du tuteur au clic était synthétisée à la demande (> 3 s) : abandonnée, la leçon repartait sans réaction ; voix coupée : rien.
- `?cache=seul` sur les phrases du tuteur et de Gribou (`LessonVoice.cached_beat`) : jamais de synthèse au clic.
- Réaction dite et montrée (bulle « Léa … ») avant de cocher le programme et d'avancer ; texte lu sans voix ; textes de secours (`lib/lesson/reaction.ts`).
- Phrases `bonne` / `erreur` du tuteur préparées au début de la leçon.
- Tests : pytest 2789 + 3 sautés, Vitest 1220, e2e `r31-choix` 4/4 (+ `r9`, `lecon-nouvelle`, `reponses`, `r27-retour`, `sg1-gribou`, `t4-zones`, `a3-fin`).

## V1 (étude) — Parler d'abord, agir ensuite (12/12/2026, branche `v1-etude`)
- Docs seulement : `docs/recherche/parler-d-abord.md`.
- Inventaire : 29 champs de décision, ≈ 45 causes de refus ; indispensables : sécurité, cohérence du tableau, verdict du code.
- Architecture : parole libre en flux (a) + actions en parallèle (b) + réparations du code ; retours du 12/12 traités un par un.
- Modèles : Haiku pour (a) et (b), ≈ 0,0006 à 0,0008 $ par intervention ; Sonnet en escalade pour `replanifier`.
- Plan : V2 (API, drapeau), V3 (navigateur), V4 (bascule et ménage).

## R2 (revue) — Rien ne joue contre nous (12/12/2026, branche `r2-revue`)
- Docs seulement : `docs/revue/R2.md` (grave, important, mineur, ralentit ou coûte, sécurité, sessions suggérées).
- Les 5 plus graves : « je sais pas » sur trois chemins ; temps muets (parole prise > 2 s, `playPhrase` sans délai maximal) ; phrases de Gribou sans voix de secours et préchargement en LIVE ; fin de leçon et main ouverte bloquées ; vieilles routes payantes sans page, `/voix/reveil` jamais appelé.
- Tests (état de base) : pytest 2789 + 3 sautés, ruff OK, Vitest 1220, eslint 0 erreur et 4 avertissements. Aucun appel réel.

## V2 — Parole et actions, côté API (12/12/2026, branche `v2-parole`)
- Derrière `INTERVENTION_MODE=decision|parole` (défaut `decision` : rien ne change) ; `ROLE_PAROLE`, `ROLE_ACTIONS` (Haiku), `ROLE_ACTIONS_ESCALADE` (Sonnet, seulement pour un nouveau programme).
- (a) `generation/parole.py` : parole libre en flux, filtre de phrases du code (annonces, numéro d'étape, « On attend. », verdict, « Non » en tête, indice redit).
- (b) `generation/actes.py` : schéma `Actes`, lecture tolérante, réparations, accord avec la parole (« X ou Y ? » : attendre + 2 réponses rapides tirées par le code, point de la revue R2) ; aucune redemande.
- `generation/tour_parole.py` : étape 0 sans appel, (a) et (b) en parallèle, le tour exécuté par le code existant (`_answered`).
- Route `POST /fil/{id}/intervention/parole` (NDJSON `phrase`, `actions`, `fin`) ; `/cout` → `chemin: "parole"`, `reparations`, `parole_ms`, `appels`, `escalade`.
- Phrases en cache `fait_ecrire`, `fait_retour`, `fait_programme`, 3 variantes par tuteur.
- Banc `--mode parole` : 77/77, 0 redemandé (simulé). Banc réel à lancer : `--reel --mode parole --cas r2` ≈ 0,005 à 0,01 $.
- Tests : pytest 2811 + 3 sautés (`test_v2_parole.py` 22), ruff OK. Aucun appel réel.

## STT1 — Reconnaissance en flux (12/12/2026, branche `stt1-flux`)
- `STT_PROVIDER` gagne `soniox` et `mistral-flux` (Voxtral Realtime), derrière le module unique (`app/providers/stt_flux.py`, `LimitedSTT.ticket()` / `run()`).
- Jeton temporaire donné au navigateur (`/flux/jeton`), jamais la clé ; WebSocket ouverte par le navigateur seulement pendant la parole (0,4 s d'avant gardées).
- Fin : endpoint du fournisseur, sinon notre détection (`endMs`) ; texte provisoire comme avant ; secours : reconnaissance du navigateur, puis enregistrement.
- Banc `app.generation.banc_stt` (rythme réel, TEM, fin de parole → texte final, coût ; `--reel` plafonné à 0,10 $).
- Coût : `/flux/fin` → `/cout` `stt_flux`, `/admin` « minutes envoyées ».
- Revue R2 (I1) : `/voix/reveil` appelé au début de parole.
- Tests : `test_stt1_flux.py` 14, `test_stt1_admin.py` 1, Vitest `lib/micro` 15, e2e `stt1-flux` 1/1 (+ `micro`, `s13y`, `lecon-nouvelle`, `reponses`, `b0h-admin`).

## R32 — bugs de l'essai du 12/12 à 5 h 55 (branche `r32-essai`)
- Voix des étapes : une phrase de Gribou mise en pause par le navigateur gardait la parole pour toujours (reproduit en e2e) ; la parole lâche les voix en pause, finies ou calées ; un temps attend la parole au lieu de passer muet.
- Gribou « cache seul » : empreinte du texte écrit (CLI) contre texte dit (route) ; les deux formes cherchées, voix de secours, synthèse en cours attendue.
- « Je sais pas » marqué `sais_pas` (jamais « Pas tout à fait ») ; « l'étape une », « la une », « la première » ; retour à une étape = ordre même après une vérification.
- « Plutôt la double dérivée » : question de précision acceptée (plus de « souci technique »).
- `/admin` 503 clair sans migration ; fin de leçon reposée une fois puis carte ; vieilles routes payantes 404 en production.
- Tests : pytest 2848, Vitest 1249, banc 78/78, e2e `r32-voix` 4/4 et 6 fichiers voisins verts.
## V2b — Banc réel V2 : 3 échecs corrigés (12/12/2026, branche `v2b-parole`)
- Banc réel de 7 h 05 (`--mode parole --cas r2`, 6/9) : causes trouvées et reproduites par un rejeu aux délais réels.
- Parole vide : (b) écrivait avant la 1re phrase de (a), qui s'arrêtait sans rien dire. La 1re phrase est toujours dite ; les actions sont annoncées une fois la 1re phrase connue (rien d'écrit sous un « X ou Y ? »).
- Demande claire d'une autre notion : prompts de (a) et (b) ; règle du code `named_choice` (un choix déjà nommé par l'élève + `replanifier` = programme gardé, question non dite).
- 2 appels et 4,05 s : escalade Sonnet échouée sous un « X ou Y ? ». (b) attend la 1re phrase de (a) avant d'escalader : pas d'escalade sous un « X ou Y ? » à deux sens ; une escalade échouée est notée. « Étape 0 » ignorée.
- « Je sais pas » : l'écriture est mise de côté, la parole porte l'indice et sa question.
- Fixture `tests/fixtures/v2b_banc_reel.json`, banc `--rejeu` : 9/9, 0 redemandé, 18 appels. Tests : pytest 2833 + 3 sautés (`test_v2b_parole.py` 7), ruff OK. Aucun appel réel.

## STT2 — Gain gratuit sur la reconnaissance de Chrome (12/12/2026, branche `stt2-chrome`)
- Notre détection de voix (piste du micro) décide la fin : texte provisoire pris comme final après 0,6 s (phrase finie) ou 1 s (neutre) de silence ; « … et » garde son délai ; définitif dans les 0,2 s : il remplace, plus tard : ignoré.
- Ordres directs (R19) : toujours sur le définitif (demandé tout de suite), jamais sur un mot coupé (« retourne à l'étape »).
- Mesure : `fin_texte` (`definitif`, `anticipe`, `remplace`) avec les temps ; `/cout` → `texte_final` (p50, p95, cible 0,8 s).
- `MISTRAL_FLUX_MODEL` : `voxtral-mini-transcribe-realtime-3` par défaut.
- Tests : `test_stt2_chrome.py` 4, Vitest `stt2.test.ts` 13 ; e2e `micro`, `s13y`, `r19-ordres`, `stt1-flux`, `lecon-nouvelle`, `reponses` verts.

## V3 — Le site parle d'abord (12/12/2026, branche `v3-parole-site`)
- Correctif API (banc réel 17 h 39, 7/9) : la parole s'arrête sur sa question (phrases suivantes retirées, réparation notée) ; une question ferme toujours la parole, même en 4e phrase ; consigne de (a) « la question est toujours ta dernière phrase ». Fixture `v3_banc_reel.json` : rejeu 9/9 (7/9 avant).
- L'API dit le chemin dans l'évènement `session` (`intervention`) ; le site appelle `…/intervention/parole` en mode `parole` seulement.
- `web/src/lib/lesson/parole.ts` (`SpeechTurn`) : phrases dites l'une après l'autre dès leur arrivée (karaoké à la phrase), actions à la fin de la phrase en cours, mini-étape et question arrêtent la parole ; `fin` = réponse de `…/intervention` (même code) ; `fait` dit après la parole ; `solution` montre la solution.
- `/bloc` « Explique-moi ça » par la parole ; `Situation` + `fait_*`.
- Tests : pytest 2866 + 3 sautés, bancs 78/78 (décision et parole), Vitest 1271, e2e `v3-parole` 3/3 et 7 fichiers verts ; `r27-retour` « R27 (9) » rouge aussi sur `main` ici (minutage). Aucun appel réel.
## A3-glisser — Glisser un document n'importe où sur l'accueil (12/12/2026, branche `a3-glisser`)
- Demande de Redouane (18 h 14) : comme sur Claude, un fichier glissé n'importe où sur l'accueil est pris. Accueil seulement.
- `web/src/lib/home/drop.ts` (`carriesFiles`, `dropDepth`, `watchFileDrops`) : seuls les glisser de fichiers (`Files`), compteur d'entrées / sorties (pas de clignotement, sortie de la fenêtre), dépôt, Échap.
- `HomeForm` : voile léger sur toute la page, cadre en pointillés, « Dépose ton document ici » (`role="presentation"`, `aria-live`) ; le fichier passe par `takeFile` comme le bouton « Fichier » ; plus de dépôt propre au cadre.
- Ajout (18 h 29) : la phrase « Le mode s'allume tout seul… » sous la barre est retirée (texte et style) ; la bulle allumée suffit.
- Tests : Vitest 1268 (`drop.test.ts` 6) ; e2e `s14-accueil` 9/9 et `entree-photo` 9/9 (un cas nouveau chacun), `r11-accueil` 4/4, `s14e` 5/5. Aucun appel réel.
## R33 — Ordres coupés, jamais de pause seule (12/12/2026, branche `r33-ordres`)
- Essai 17 h 45 : « retourne à » et « retourne à l'étape » partaient au tuteur sans numéro ; « retourne à l'étape 3 » arrivait comme « à l'étape 2 ou 3 ».
- Un ordre de navigation pas fini (`orderOpen`) attend 2 s de silence puis le définitif ; toujours pas fini : « Quelle étape ? » (`quelle_etape`), la réponse complète l'ordre (`completeOrder`). Un ordre entier finit plus vite.
- Un ordre décrit va à la décision, qui voit le plan numéroté avec le début de chaque étape écrite (`plan_lines`) ; elle hésite : « Tu veux dire l'étape N (titre) ? » sans pause.
- Début perdu (tour 11) : la leçon était en pause, l'écoute ne s'ouvrait que sur la voix ; elle tourne maintenant aussi pendant une pause.
- Jamais de pause seule : `holdOnlyAsked` (pause seulement si l'élève la demande, ou s'il doit répondre) ; échec, décision absente, `hold` du modèle : la leçon reprend. Inventaire des pauses dans ETAT.
- Tests : pytest 2862 + 3 sautés (`test_r33_ordres.py` 3), Vitest 1271 (`r33.test.ts` 9) ; e2e `r33-ordres` 4/4 (nouveau), `r19-ordres`, `s13y`, `micro`, `r10-reprise`, `reponses`, `lecon-nouvelle`, `stt1-flux` verts. Aucun appel réel.
- Ajout 18 h 24 : « je sais pas » à une question de Gribou : réaction neutre `sais_pas` (jamais presque/faux), puis l'indice ; le bouton « Je ne sais pas » passe par `/reponse` comme la voix. « Où en es-tu ? » retiré (`confidence.ts`, échelle, tests, e2e).
- Tests finaux : pytest 2863 + 3 sautés, Vitest 1264, e2e `r33-ordres` 5/5, `sn4-eleve`, `a1-clic`, `sg1-gribou`, `r31-choix`, `r32-voix`, `reponses`, `lecon-nouvelle` verts.
## Q2 — Banc de contenu : 24 leçons à relire (12/12/2026, branche `q2-contenu`)
- Demande de Redouane (18 h 55) : des leçons sur différents domaines et niveaux pour voir où le contenu est faible et améliorer le prompt ; relues et notées par Claude dans le chat.
- `docs/recette/contenu/ENONCES-Q2.md` : 24 énoncés originaux, 6 domaines (Maths, Physique, Chimie, SVT, Informatique, Sup ingé) × collège / lycée / supérieur, notions et exercices.
- `api/app/generation/banc_contenu.py` + `cli contenu` : leçon entière par le chemin de production au fil (sans voix, sans mini-étape, réponses justes), un `<id>.md` lisible par leçon, `SYNTHESE.md`, `etat.json` (reprise), arrêt avant le budget (estimation 0,05 $ par leçon affichée avant), aucun `journal.jsonl`.
- Choix : aucun niveau envoyé au modèle (comme le site) ; le niveau est dans l'énoncé quand un élève le dirait.
- Tests : pytest 2875 + 3 sautés (`test_q2_contenu.py` 7), ruff OK. Aucun appel réel.
## Q3 — Prompt des cours : montrer au lieu de dire (12/12/2026, branche `q3-prompt`)
- Décisions de Redouane (20 h 30) d'après la relecture du banc Q2 (note ≈ 3/5 : corrigés lus à voix haute, réponse au tableau avant la question, sous-questions oubliées, sup trop facile, figures décoratives).
- Prompt au fil : `FIL_SHOW` (image fil rouge, objet visuel construit pendant la voix, situation d'un exercice à l'étape 1, gestes qui relient, images par matière, méthode nommée, erreur barrée et réfutée, exactitude, attendus par niveau, pas de remplissage) dit une fois au départ, une ligne avec chaque étape ; `FIL_DIAGRAM` et `FIL_RIGOR` fondus dedans. Règle des questions renforcée, en entier une fois puis une ligne. Rappels de format (refus fréquents) au départ. Prompt de base accordé sous son budget (11 929 jetons).
- Notion : jamais de question avant un exemple (l'étape 2 devient `explain`).
- Code : valeur d'une question donnée avant elle refusée (`controls.value_problems`) ; calcul en QCM refusé ; `too_few_figures` retiré, bon usage du tableau signalé (`montrer.py`) ; écho de la bonne réponse sans l'erreur, arrondi comme demandé ; phrases d'un élément retiré coupées, plus de « sans dessin » orphelin ; JSON illisible montré à l'endroit de l'erreur et réécrit depuis la demande s'il se répète ; étape 1 à 2 temps acceptée.
- `cli contenu --dossier` pour garder deux passages du banc côte à côte.
- Tests : pytest 2901 + 3 sautés (`test_q3_prompt.py` 21), ruff OK. Aucun appel réel ; site non touché.

## Q4 — Structure imposée par le code, questions qui diagnostiquent (12/12/2026, branche `q4-structure`)
- Décisions de Redouane (22 h) après le banc Q3 (≈ 2,9/5, pareil qu'avant : les règles écrites n'étaient pas suivies).
- Plan déclaratif (`genre`, `objet` par étape) et complété par le code sans appel (`structure.py`) : question de méthode puis calcul de l'élève dans un exercice, chaque sous-question numérotée a son étape, 3 questions au moins par notion (4 au supérieur), image fil rouge reprise par 2 étapes (dite au modèle, signalée sinon).
- Genre `methode` ; règles de genre sans contradiction (`qcm` et `predire` seuls jamais répétés ; un nombre à calculer est un `calcul`).
- Refusés par le code (une reprise, puis le code répare ou laisse passer en le signalant) : résultat final non encadré, valeur ou réponse à une opération déjà au tableau, exercice sans schéma à l'étape 1, `strike` sur une phrase juste ; deux temps identiques coupés après une réparation.
- Toute réponse fausse, même corrigée, fait réécrire l'étape suivante avec la réponse exacte de l'élève et la bonne : la lacune est nommée et reprise ; juste du 1er coup : la suite va plus vite.
- Banc : `cli contenu --eleve erreurs` (8 leçons, `ELEVE-ERREURS.md`) ; bancs simulés 24/24 et 8/8 valides.
- Tests : pytest 2921 + 3 sautés (`test_q4_structure.py` 20), ruff OK. Aucun appel réel ; site non touché (types générés seulement).

## X1 — Exercice d'entraînement en fin de tableau (12/12/2026, branche `x1-entrainement`)
- Décision de Redouane (20 h 30) : à la fin de chaque tableau, le tuteur propose un exercice d'entraînement (notion → sur ce qui a été vu ; exercice → du même type).
- Phrase en cache `propose_exo` (3 variantes par tuteur), dite avant « Tu as besoin d'autre chose ? », réponses rapides « Oui » / « Non merci » ; la réponse lue par le code, sur le site et à l'étape 0 de l'API (décision et parole), jamais par un modèle.
- « Oui » : `POST …/entrainement` ajoute 4 étapes « Entraînement : … » au plan de la même leçon (énoncé, méthode, calcul de l'élève avec résultat encadré, à retenir), écrites au fil avec un prompt court qui cible ce que l'élève a raté ; l'énoncé commence sur une zone vide sous tout ce qui est écrit (`Section.blank`, mis par le code) ; un autre exercice peut suivre, sans limite ; « J'écoute » : sans arrêt.
- Tests : pytest 2944 + 3 sautés (`test_x1_entrainement.py` 23), Vitest 1281, e2e `x1-entrainement` 3/3 et `lecon-nouvelle`, `reponses`, `r27-retour`, `v3-parole`, `r32-voix`, `a3-fin`, `b0g-retours`, `s14f` verts. Aucun appel réel.

## X1b — Entraînement : « J'écoute » et « oui, mais… » (13/12/2026, branche `x1b-entrainement`)
- Décisions de Redouane (12/12 23 h 25) : en « J'écoute », « oui » à l'exercice fait passer la leçon en « Je participe » ; « oui, mais plus difficile » / « oui sur les fractions » est un oui, la précision passée au modèle qui écrit l'énoncé ; « non mais… » reste un non suivi d'une intervention.
- Lecture par le code, même règle site (`fin.practiceReply`) et API (`demandes.practice_reply`) ; précision envoyée avec `POST …/entrainement` (`precision`) ou rendue par l'étape 0 (`entrainement_precision`), dite à l'étape de l'énoncé entre balises de données (`FIL_PRACTICE_WISH`).
- Tests : pytest 2965 + 3 sautés (`test_x1_entrainement.py` 44), Vitest 1299, tsc, eslint, build OK, e2e `x1-entrainement` 4/4 et `lecon-nouvelle` 21/21. Aucun appel réel.

## X1c — Entraînement : deux détails (13/12/2026, branche `x1c-entrainement`)
- Décisions de Redouane (13/12 0 h 45) : seul un non juste après le oui en fait un refus (« oui mais pas maintenant », « oui non en fait ») ; un « non » plus loin reste une précision (« oui avec une fonction non linéaire ») ; une question reste une intervention. En « J'écoute », le oui qui change le mode est annoncé par une phrase en cache `passe_participe` avant l'énoncé.
- Même règle site (`fin.ts`) et API (`demandes.py`), mêmes cas dans un seul fichier (`api/tests/fixtures/entrainement_reponses.json`) ; 3 variantes par tuteur dans `tuteurs.toml` ; l'énoncé est demandé tout de suite, affiché après la phrase (`LiveLoader.gate`).
- Tests : pytest 2976 + 3 sautés, Vitest 1309, tsc, eslint, build OK, e2e `x1-entrainement` 4/4 et `lecon-nouvelle` 21/21. Aucun appel réel.

## Q5 — Remédiation ciblée et correctifs du banc Q4 (13/12/2026, branche `q5-remediation`)
- Décisions de Redouane (13/12 1 h 50) : erreurs typiques prévues avec chaque question et reconnues par le code ; la reprise ajoutée en tête de l'étape préparée, jamais à sa place ; 1er indice construit sur la réponse fausse ; réponse avant la question aussi à la voix et dans les choix ; juste du 1er coup : validation courte, rien de recopié ; tolérance d'arrondi, erreur barrée jamais acceptée ; moins d'escalades à l'étape 1 (schéma manquant et `repeated_beat` en signal, gabarit de circuit, `\rightleftharpoons`).
- Code : `question.erreurs` (`models.TypicalError`), `generation/mistakes.py`, `generation/reprise.py`, `generation/tolerance.py`, `scenario/rounding.py` ; `fil.py` (reprise en tête, `Written.base`, échos), `judge.error_hint`, `controls` (voix, choix), `prompts` (`FIL_REPRISE`, `FIL_GAP`, `FIL_QUICK`, gabarit de circuit) ; banc et simulateur.
- Tests : pytest 3009 + 3 sautés (`test_q5_remediation.py` 33), ruff OK ; bancs simulés 24/24 et 8/8 valides. Aucun appel réel.

## R34 — Essai du 13/12 : entraînement bloqué, départ lent, doublons (13/12/2026, branche `r34-essai`)
- Entraînement bloqué : la voix de l'étape entière `s8` ne revenait jamais ; le tableau attendait sa voix → « délai dépassé : 45 s ». Reproduit en e2e, corrigé : 15 s d'attente au plus (`STEP_VOICE_WAIT_MS`), puis l'étape joue avec le son des temps déjà dits (`lateVoice`), la voix tardive prise si l'étape n'a pas commencé ; journal `voice of sN late`.
- Départ lent : génération 5,6 s, 42,1 s avant la marque `génération` (boucle d'événements tenue, extrait de journal incomplet) ; guetteur `event loop held` et `generation_s` ajoutés.
- Parole lente : 2 places réservées aux appels en direct (`PriorityGate`, `LIVE_RESERVE`).
- « Pas de souci » en double : réassurance de tête retirée de la relance (jugement et parole), consigne et `EXPLAINED` revus.
- Textes à l'origine : étiquette près d'un élément jamais dessiné (ou d'une fiche) écrite dans la colonne.
- Sous-titres : non reproduits (2 e2e de garde). Contenu : `FIL_SHOW` + mouvement → v(t), aire = distance, x(t).
- Tests : pytest 3024 + 3 sautés, Vitest 1312, e2e 9 fichiers verts un par un. Aucun appel réel.

## Q6 — Contenu vérifié par le code, collège, doublons (13/12/2026, branche `q6-contenu`)
- Décisions de Redouane (13/12 5 h et 17 h) : rester sur Haiku ; progrès par des vérifications du code.
- Calculs : `generation/calculs.py` (égalités recalculées par l'évaluateur restreint, refus puis correction du nombre ; réponse attendue = erreur barrée refusée).
- Couverture : `structure.asked_quantities` / `unboxed` / `unknowns_note` (grandeurs encadrées avant « À retenir ») ; sous-question inventée retirée du plan.
- Collège : `niveau` `college` (schéma, types, prompts), `generation/niveau.py` (classe dite dans l'énoncé), colonne « niveau trouvé » au banc, Gribou par défaut.
- Doublons retirés par le code (`controls.without_duplicates`) ; citation d'un geste à travers le LaTeX simple (`marks.tex_piece`) ; bonne option dite avant la question (`said_choice_problems`) ; pas de réécriture d'un résultat déjà encadré.
- Tests : pytest 3038 + 3 sautés (`test_q6_contenu.py` 14), Vitest 1312, ruff OK ; bancs simulés 24/24 et 8/8, 0 refus. Aucun appel réel.

## M1 — Banc « visuel » : quel modèle anime seul ? (13/12/2026, branche `m1-visuel`)
- Décision de Redouane (13/12 19 h 20) : leçons aussi visuelles que le cône, faites par le modèle seul ; changer de modèle si c'est lui qui limite.
- `ENONCES-VISUEL.md` : 6 énoncés (cône, cuve couchée, voiture, sécante → tangente, oscillateur amorti, RAG).
- `cli contenu` écrit `<id>.scenario.json` ; `--modele haiku|sonnet|opus` (scénario et escalade, ce banc seulement ; sortie `visuel-<modele>-<date>`).
- Mesures (`generation/visuel.py`) : figures, figures animées, courbes liées, gestes, refus sur figure animée par genre, éléments animés retirés (`drop.Kept` marque `[animated]`).
- Exemples faits main (`cone-cahier`, `reservoir`, `02-cone`) passés par les mêmes contrôles : aucun refus, aucune animation perdue.
- Page `/dev/banc` (API `/scenario/banc…`, lecture seule, 404 en production) : liste et rejoue une leçon avec le lecteur normal, sans voix ni appel.
- Tests : pytest 3050 + 3 sautés (`test_m1_visuel.py` 12), Vitest 1315, e2e `m1-banc` 2/2 et `lecon-cahier` 17/17. Aucun appel réel.
## R35 — Essai de 19 h : bogues, en partie (13/12/2026, branche `r35-essai`)
- Explication « avec des schémas » jamais prise pour des exercices : `forme.py` (lecture par le code), accueil (`withoutForm`), note au départ, « X ou Y ? » retiré en mode parole, refus SOFT en mode décision.
- Questions de Gribou muettes : la question pas prête était seulement écrite (S13i) ; attendue 12 s, puis voix du tuteur, écrite en dernier recours.
- « Recommence » puis « étape 2 » : une étape déjà jouée est un retour, plus un saut en avant qui coupait l'étape 1 et réécrivait le plan.
- Image après une coupure pendant la question : schéma ajouté par le code, mini-étape avec au moins une figure (refus une fois).
- Non faits : points nommés (5), décalage des blocs (6), « J'écoute » en cours de leçon (non reproduit), « Bonjour » dit au chargement.
- Tests : pytest 3043 + 3 sautés, Vitest 1322, e2e r35-essai, lecon-nouvelle, reponses, v3-parole, r27-retour, r33-ordres, sg1-gribou. Aucun appel réel.
## Q7 — Notions comprises, transitions, écrit = squelette de l'oral (13/12/2026, branche `q7-pedagogie`)
- Essai de 19 h (points 2, 3, 8, 10), DECISIONS 13/12 19 h 15, précision de Redouane 19 h 10 (deux familles de phrases en cache).
- `generation/pedagogie.py` : rôles d'une notion par position (bases, schéma, exemple), schéma par étape d'explication (refus une fois puis signal), écrit = squelette de l'oral (signal, refus si 2 temps), annonce de l'étape suivante, fusion du plan de Sonnet.
- `ROLE_PLAN_NOTION` (`sonnet-bas`) en parallèle du départ, `PLAN_NOTION_ATTENTE_S` 10 s ; mesuré dans le journal, `/cout` → `plan_notion`, banc.
- Prompts : `FIL_NOTION`, `FIL_PLAN_NOTION`, `FIL_ANNOUNCE`, `FIL_SHOW` complété ; questions après l'exemple (étape 3) ; `nouveau:schema` à l'étape 2.
- Site : `transition` (2 s puis 8 s) et `prepare_reponse` (après l'accusé F1), 6 variantes par tuteur ; `transition.ts`.
- Banc : `ENONCES-Q7.md` (4 notions hors maths), signaux `schema`, `ecrit_oral`, `transition`.
- Tests : pytest 3050 + 3 sautés, Vitest 1317, e2e `q7-transition` 2/2, `lecon-nouvelle` 21/21, `reponses` 13/13, `f1-fluidite` 3/3 ; bancs simulés 24/24 et 4/4, 0 refus. Aucun appel réel.

## 13/12/2026 — R36 (reste de R35), branche `r36-essai`
- « J'écoute » en cours de leçon : cause reproduite (changement de mode sur une étape rejouée → 422 « not the step being played » → carte) ; l'API prend la dernière étape validée, le navigateur ne s'arrête jamais sur un changement de mode refusé.
- Question de Gribou : voix attendue 4 s, puis le tuteur.
- Toute explication en mode parole dessine (schéma ajouté par le code) ; banc parole adapté (78/78).
- « Bonjour {prénom}, je prépare ton tableau » dit au chargement (route `/voix/tuteurs/{id}/bonjour`, cache par prénom et voix, 1,5 s max, un seul Bonjour).
- Points nommés dans la voix d'une étape à figure : étiquette exigée (refus une fois, puis signal).
- Non fait : décaler pour faire de la place (point 2).
- Tests : pytest 3061 + 3 sautés, Vitest 1327, e2e r36-essai, lecon-nouvelle, reponses, v3-parole, r35-essai, sg1-gribou, s14d. Aucun appel réel.

## 14/12/2026 — R37 (coupure réseau en plein flux), branche `s-r37-coupure`
- Adaptateur Anthropic : erreurs de transport httpx / httpx2 → `ProviderConnectionError` (503, relançable), avec les jetons dépensés avant la coupure.
- Étape coupée en plein flux sans rien de publié : réécrite une fois, même modèle, de zéro ; essai coupé au journal (`coupure`) et compté dans le coût. Après des temps publiés : comme avant.
- Banc de contenu : une leçon qui lève est notée `erreur` (etat.json, SYNTHESE), son coût compté, la suivante est écrite.
- Avertissement Pydantic : défauts flottants pour `Group.dx/dy/rotate/scale` et `_Between.x1…y2` ; JSON des scénarios inchangé, schéma régénéré.
- Tests : pytest 3083 + 3 sautés (`test_r37_coupure.py` 10), ruff OK. Aucun appel réel.

## 14/12/2026 — M2 (les variables déclarées animent la scène), branche `s-m2-anime`
- Constat tracé : l'en-tête (vars, defs) est dans la conversation, « Scènes vivantes » et le réservoir dans le prompt système, mais aucun rappel à l'étape ni aucun contrôle ; l'étape 1 courte et les étapes `question` poussent vers une scène fixe.
- `api/app/generation/anime.py` : à l'étape qui suit le dessin de la scène, chaque variable déclarée a ≥ 2 dessins liés et une animation, sinon refus `vars_unused` (une fois, puis signalé).
- Rappel des variables et de leurs liaisons à chaque étape ; `FIL_VARS` au départ et au plan d'une notion (déclarer une grandeur qui change).
- Exemples faits main inchangés ; banc du 14/12 : refus là où il a échoué, voiture d'Opus acceptée. Coût du prompt +1 à 3 %, une reprise +9 à 17 % quand elle a lieu.
- Tests : pytest 3091 + 3 sautés (`test_m2_anime.py` 8), ruff, tsc, build ; e2e `m1-banc` 2/2, `lecon-cone` 4/4. Aucun appel réel.

## 14/12/2026 — SV2 (écoute à l'aveugle : Inworld 1.5 Max et Mini, Voxtral TTS, face à Speechify Romain), branche `s-sv2-ecoute`
- Inworld TTS-1.5 Max et Mini : même adaptateur, `modelId` `inworld-tts-1.5-max` / `-mini` vérifiés dans la doc ; voix Étienne. Prix : Inworld affiche maintenant 25 / 15 $ le million de caractères (10 / 5 $ au lancement) : registre à 25 / 15, à vérifier.
- Voxtral TTS : fournisseur `mistral` (`providers/mistral_tts.py`) sous `LimitedTTS`, modèle `voxtral-mini-tts-3-0`, 13 $ le million de caractères, voix prédéfinie Marie (`voice_592`). Pas de mots horodatés : repli comme Gemini (temps estimés).
- Série « lecon-2 » : `cli voix ecoute --budget 1` (≈ 0,18 $ estimés pour les 4 voix), phrases dites de `reservoir` ; premier son, attente médiane et coût par minute mesurés par voix ; `/dev/voix` note naturel, clarté, maths bien lues.
- Tests : pytest 3105 + 3 sautés (`test_sv2_ecoute.py` 14), Vitest 1334, ruff, tsc, eslint, build ; e2e `voix` 2/2. Aucun appel réel.

## 14/12/2026 — Q9 (niveau toujours donné, rappels courts, intuition, « À retenir »), branche `s-q9-niveau`
- Cause du « niveau non donné » (5 leçons sur 5) : champ facultatif, règle seulement dans le prompt système, exemples faits main sans `niveau`, `FIL_START` muet ; Haiku recopie la forme des exemples.
- Nouveau module `api/app/generation/rappels.py` : bloc `FIL_RAPPELS` au départ (niveau toujours dans l'en-tête, rappels en une phrase dite et une ligne écrite, intuition, « À retenir » d'un exercice en 1 à 3 lignes), une ligne avec chaque étape, consigne de la dernière étape d'un exercice ; niveau garanti par le code (élève → classe de l'énoncé → modèle → mots de l'énoncé → `lycee` par défaut, noté au journal) ; plan de notion de Sonnet pour le niveau deviné.
- Contrôle léger : dernière étape d'un exercice sans « À retenir » écrit refusée une fois (`retenir_missing`), puis signalée.
- Exemples faits main inchangés ; simulateur qui suit la consigne ; `test_d3_reparation` neutralise le contrôle comme `structure.unboxed`.
- Tests : pytest 3115 + 3 sautés (`test_q9_niveau.py` 10), ruff, tsc, build ; e2e `lecon-cone` 4/4, `lecon-nouvelle` 21/21. Aucun appel réel.
## 14/12/2026 — M3 (courbe liée exigée, animation qui suit le temps, formule qui divise par zéro, échec de la dérivée), branche `s-m3-courbe`
- Une variable de temps (`t` ou unité de temps) exige à l'étape due de M2 une courbe dont le `domain` suit le temps (`"domain": [0, "t"]`) : refus `curve_missing`, une reprise, puis signalé.
- Le temps anime la scène : `FIL_TIME` au départ et au plan d'une notion, rappel à chaque étape ; refus `time_double` (une 2e variable animée pour une grandeur que donne une `def` du temps, le `hh` du cône) et `time_back` (le temps ramené en arrière par `animate` sans que la voix le dise ; `set` accepté). Pas de contrôle du va-et-vient d'une autre variable (fragile : prompt seulement).
- Tous les refus de ces contrôles et du contrôle d'avant partent dans la même reprise (`anime.error` rend un seul message ; `fil.py` l'ajoute à `short`).
- Cuve : une `def` est calculée sur tout l'intervalle de ses variables, bornes comprises (`header_defs.domain_errors`), sinon l'en-tête est refusé et redemandé seul ; `header_env_partial` et un filet dans `validate_step` / `validate_scenario` : plus aucune `ExprError` ne remonte ; `repeat.count` incalculable → `SymbolError`.
- Dérivée : cause dans notre code : deux points d'étapes d'avant rapprochés par `h` étaient refusés à chaque reprise (le modèle ne peut pas les déplacer) ; ils sont maintenant déclarés par le code dans l'étape qui les rapproche.
- Tests : pytest 3116 + 3 sautés (`test_m3_courbe.py` 11), ruff, tsc, build ; e2e `m1-banc` 2/2, `lecon-cone` 4/4. Aucun appel réel.
## 14/12/2026 — Q8 (ce qui est écrit suit ce qui est dit ; numéro des titres), branche `s-q8-ecrit-oral`
- Nouveau module `api/app/generation/ecrit_oral.py` : dans un temps, ce qui est écrit (texte, formule, liste) est dit dans son sens (mots, nombres en lettres ou en chiffres, lettres ou noms des grandeurs, opérations) ; un résultat chiffré dit est montré dans ce temps ou le suivant.
- Refus avec message précis, une reprise des temps en faute (1re réponse seulement), puis signal ; remplace le refus Q7. Pendant le flux F1, un temps en faute n'est plus publié (avant : le contrôle Q7 ne refusait jamais en flux).
- Mesure sans appel : exemples faits main et recette 0 refus ; banc visuel 2 étapes sur 142 (vraies) ; q5/q5e 6 sur 211 (4 vraies, 2 fausses) : faux refus 0,6 %.
- Numéro des titres : le code écrit le numéro de l'étape dans le programme (« 5. Conclusion » à la 7e étape → « 7. »).
- Bloc de prompt `FIL_ECRIT_ORAL` au départ. Tests : pytest 3116 + 3 sautés (`test_q8_ecrit_oral.py` 11), ruff, tsc, build ; e2e `lecon-cone` 4/4. Aucun appel réel.
## 14/12/2026 — Q10 (tournures variées, erreurs typiques crédibles), branche `s-q10-tournures`
- Module `api/app/generation/tournures.py` : ouverture = 3 premiers mots normalisés ; plus de 2 fois dans la leçon → refus des temps ou de la solution fautifs, une seule réécriture, puis signalé ; en flux (F1), le temps fautif n'est pas publié.
- Ouvertures déjà employées dites au modèle à chaque étape ; au départ, bloc `FIL_TOURNURES` (transitions variées, erreurs crédibles avec exemples par domaine, façons d'amener l'erreur) ; exemple de transition moule retiré de `FIL_SHOW`.
- Phrases du code (validation, bonne réponse) : 3 à 4 variantes, la moins dite, jamais deux fois de suite, déterministe. `transition` / `prepare_reponse` tournaient déjà (site).
- Crédibilité des erreurs : consigne seulement, pas de contrôle (faux refus). Exemples faits main : aucun refus ; Haiku du 14/12 : refus là où ça se répète.
- Tests : pytest 3114 + 3 sautés (`test_q10_tournures.py` 9), ruff, tsc, build ; e2e `lecon-cone` 4/4, `lecon-nouvelle` 21/21. Aucun appel réel.

## SV3 — Voix Inworld des tuteurs (14/12/2026)
- Inworld n'a que 4 voix françaises (Alain, Étienne, Mathieu, Hélène) ; série « tuteurs-inworld » : 4 hommes (Étienne, Mathieu, Rafael, Ruben) et 4 femmes d'autres langues romanes en « cross-lingual » (Mercedes, Matilde, Renata, Ioana), chacune en 1.5 Mini et TTS-2 Flash (15 $ / M) ; `cli voix ecoute --serie tuteurs-inworld` (≈ 0,21 $, plafond 0,40 $), `/dev/voix`.
- Bascule par configuration : `voix_inworld` par tuteur (provisoire), `VOIX_TUTEURS=inworld`, `VOIX_SECOURS` en chaîne (`inworld,pocket-estelle`), `VOIX_FOURNISSEURS_COUPES=speechify` ; `switch` prend maintenant l'adaptateur du nouveau fournisseur.
- `cli voix relances --jeu inworld [--estimer]` (relances + Bonjour, ≈ 0,23 $) ; `voix lister --langue tous`.
- Tests : pytest 3166 + 3 sautés (`test_sv3_inworld.py` 21), Vitest voix 9, tsc, build, e2e `voix` 3/3. Aucun appel réel.
## 14/12/2026 — R39 (zoom entre deux étapes), branche `s-r39-zoom`
- Cause : une étape finie sur une vue rapprochée d'une figure (`zoom_view`, figure animée ou reprise) ; le passage gardait ce zoom centré sur la page : la carte « Au programme » coupée dans la marge, la figure montrée. Au fil, la caméra quittait même la vue du programme à l'arrivée de l'étape.
- Correctif `camera.ts` (`planShot`) : depuis une vue plus rapprochée, le passage prend la vue du programme ; sinon le zoom est gardé (S13n). Retour direct vers le début du temps suivant (sa figure lointaine d'abord).
- Tests : Vitest 1337 (`r39-zoom.test.ts` 3, rouges sans le correctif), tsc, eslint, build ; e2e `lecon-cone` 4/4, `r27-retour` 6/7 et `s13zf` 1/2 (échecs identiques sur `main`). Aucun appel réel.
## 14/12/2026 — R38 (réponses mathématiques écrites comme un élève), branche `s-r38-maths`
- Traducteur `answers.student_math` (√, racine de, fois, ×, x entre nombres, divisé par, sur, au carré, puissance, π, produits implicites, virgule) avant `read_number` et `check_answer` ; parseur restreint, jamais `eval`.
- `by_code` : un nombre suivi de mots avec une opération ou une fonction n'est plus « faux » par le code : le modèle juge.
- Juge : consigne « forme exacte équivalente » + valeur, tolérance et exemple (5√5, √125…) dans le message des réponses chiffrées.
- Oral : même traducteur ; le site attend la fin d'une réponse finie par « fois », « racine »… Nombres en lettres (« cinq ») : pas encore lus par le code (au modèle).
- Tests : pytest 3179 + 3 sautés (`test_r38_maths_ecrites.py` 33), ruff, Vitest, tsc, eslint, build ; e2e `reponses` 13/13. Aucun appel réel.
## 14/12/2026 — R40 (nombres en lettres dans une réponse), branche `s-r40-lettres`
- Lecture des nombres en lettres déplacée de `ecrit_oral` vers `app/scenario/number_words.py` (une seule lecture, plus stricte : « cinq cinq » n'est plus 10 ; décimales avec zéros et chiffre par chiffre).
- `answers.words_to_digits` avant `student_math` : entiers, décimales, « moins trois », « un demi », « trois quarts », « deux et demi » ; « un » article gardé sauf réponse seule ou à côté d'une opération ; aucun autre mot touché.
- « racine de cinq fois cinq », « cinq racine de cinq », « onze virgule dix-huit », « vingt-cinq sur racine de cinq » : justes par le code ; « racine de cinq » faux ; « un triangle » non lu.
- Tests : pytest 3239 + 3 sautés (`test_r40_nombres_lettres.py` 40, R38 adapté sur 3 assertions), ruff ; e2e `reponses` 13/13. Aucun appel réel.
## 14/12/2026 — Q11 (règles qui se contredisent, coût des refus, niveau, phrase coupée), branche `s-q11-coherence`
- Reprise d'une session arrêtée : diff gardé (à-côtés de solution, façons d'amener l'erreur, ouvertures épuisées), nettoyé (doublon des ouvertures épuisées retiré, consigne raccourcie : +1 008 jetons sur la leçon simulée au lieu de +5 396), puis niveau et phrase coupée faits.
- Solution courte : transition, rappel, intuition, « À retenir » hors des 2 temps (2 à-côtés au plus) ; 3 vrais temps toujours refusés ; consigne : rappel avant la question, intuition et « À retenir » à la dernière étape.
- Tournures : une façon d'amener l'erreur pas encore prise, proposée à chaque question ; ouvertures épuisées nommées d'abord.
- Niveau : en-tête sans niveau (ni élève, ni énoncé) refusé une fois, puis `lycee` noté au journal.
- Phrase coupée : un texte retiré seul ne coupe plus la phrase ; texte de figure sans `at` réparé (placé ou sorti de la figure).
- Tests : pytest 3211 + 3 sautés (`test_q11_coherence.py` 12), ruff, tsc, build ; e2e `lecon-cone` 4/4. Aucun appel réel.
## 14/12/2026 — M4 (étiquettes placées par le code), branche `s-m4-etiquettes`
- `validate._place_labels` : une étiquette courte `near` qui chevauche va à la 1re place libre autour de son ancre (côtés, puis écarts 8 à 160 ; figure de l'étape agrandie si besoin), reste `near` (suit un point animé), flèche `points_to` si elle va loin ; réparation `label moved`, ligne au log.
- `_precise` : refus restant → place vérifiée libre proposée en JSON, ou « erase » pour une étiquette d'une étape passée.
- `check.py` : un `overlaps` avec un id inconnu est retiré et noté, plus un refus.
- `repair.py` : guillemets dans un texte échappés (« Expecting ',' delimiter »).
- Site : `marks.nearEdge`, la flèche d'une étiquette déplacée va au côté de son ancre.
- Tests : pytest 3209 + 3 sautés (`test_m4_etiquettes.py` 10), ruff, Vitest `marks` 17, tsc, build ; e2e `lecon-cone` 4/4, `zones` 1/1. Aucun appel réel.
## 14/12/2026 — SV4 (Gemini Flash-Lite TTS, consigne de ton, série « tuteurs-2 »), branche `s-sv4-gemini-lite`
- Doc Google lue : `gemini-3.8-flash-lite-tts` (préversion), 0,50 $ / 6 $ par M jetons jusqu'au 31/12/2026, 1 $ / 12 $ au 01/01/2027 ; pas de mots horodatés (repli : temps estimés).
- `voix.toml` : 4 voix `gemini-lite-tuteur-*` (Charon, Puck, Zephyr, Sulafat) avec un ton de tuteur par défaut ; `[emotions.<nom>]` (6 émotions), consigne `gemini` (français) et `inworld` (anglais) ; 2 voix Inworld TTS-2 (`inworld2-mercedes`, `inworld2-mathieu`).
- `TTSRequest.emotion`, `VoiceSpec.request(emotion=)`, `voices.emotion_style(nom, fournisseur)` ; Gemini joint style et émotion dans `speech_metadata.style` ; Inworld met la consigne entre crochets seulement pour `inworld-tts-2` (Flash et 1.5 l'ignorent d'après la doc) ; les autres l'ignorent.
- Série « tuteurs-2 » (`cli voix ecoute --serie tuteurs-2`) : 6 phrases + 4 réactions adaptées à une réponse d'élève (3 fausses, 1 juste) jouées avec émotion, 9 voix, ≈ 0,19 $ (plafond 0,30 $) ; premier son d'une réaction mesuré à part (clé révélée, `couts.md`) ; `/dev/voix` : consigne et note « Réactions vivantes ».
- ETAT : session « réactions adaptées » à prévoir (juge `ROLE_ECHANGES` + consigne d'émotion) ; question à décider : mélanger deux fournisseurs.
- Tests : pytest 3274 + 3 sautés (`test_sv4_gemini_lite.py` 16), ruff, Vitest `voix` 11, tsc, build ; e2e `voix` 4/4. Aucun appel réel.

## 14/12/2026 — SV5 (Gemini TTS en flux, mesure du premier son, bascule des tuteurs prête), branche `s-sv5-gemini-flux`
- Doc Google lue : flux de Gemini TTS par `stream: true` (SSE `step.delta` audio PCM 24 kHz) ; API Live non prise en charge par Flash-Lite TTS. Doc Inworld (`voice:stream`) et Speechify (`audio/stream`) lues.
- `stream()` des adaptateurs Gemini, Inworld, Speechify ; `LimitedTTS.stream` (mêmes limites et reprises) ; `TTSChunk`, `streamed_result`.
- Leçon : `VOIX_FLUX=gemini` (vide par défaut) donne la phrase au lecteur dès le 1er morceau, même URL servie en WAV qui grandit (`app/voice/flux.py`), cache et coût à la fin.
- `cli voix latence` (`app/voice/latence.py`) : 7 voix × 8 phrases, 1er morceau et appel entier, ≈ 0,09 $ (plafond 0,10 $), tableau « Premier son en flux » et décision dans `couts.md`.
- `voix_gemini` par tuteur (Léa Zephyr, Hugo Puck, Inès Sulafat, Samuel Charon), `VOIX_TUTEURS=gemini` ; émotion par phrase dans `LessonVoice.say` ; `relances --jeu gemini` ≈ 0,22 $.
- Prix au 01/01/2027 (`entree_2027`, `sortie_2027`, `token_prices`).
- Tests : pytest 3294 + 3 sautés (`test_sv5_gemini_flux.py` 20), ruff, tsc, build ; e2e `voix` 4/4, `lecon-cone` 4/4. Aucun appel réel.

## 15/12/2026 — R41 (une animation se voit en entier), branche `s-r41-anim`
- Constat de Redouane (15/12 12 h, cône en direct) : le temps suivant commençait pendant l'animation et la caméra partait. Reproduit en Vitest avec la caméra réelle de l'API : cône de Haiku (`haiku-q10`, `haiku-q11` absent) 12 s d'animation dans un temps de 6,3 s, caméra 5,7 s sur la figure ; cône fait main : `clock` de 12,5 s sous le temps suivant (4,7 s), dernier `animate` coupé par le recul de fin. Le cadrage de l'API (figure et courbe entières) était déjà bon.
- `vars.holdMotions` (appliqué par `usePlayer`) : le temps qui lance une animation dure jusqu'à sa fin + 0,6 s (plafond 15 s), la phrase garde son rythme ; `animate` d'au moins 3 s ; `Segment.hold` : la caméra reste sur la vue du temps jusque-là (`camera.ts`).
- Geste de l'élève : « Temps suivant », « Passer », une parole coupent l'attente (testé) ; R39 vérifié avec une étape finie sur une animation.
- API : `slips._short_animations` (dur < 3 s → 3 s, noté ; 4 sur 33 chez Haiku au banc du 14/12) ; `pont.json` et `recette/scenarios/01-equation.json` passés à 3 s ; `vars.json` régénéré.
- Tests : pytest 3299 + 3 sautés (`test_r41_animation.py` 5), ruff ; Vitest 1352 (`r41-animation.test.ts` 10), tsc, build ; e2e `lecon-cone` 4/4, `animation` 7/7. Aucun appel réel.
## 15/12/2026 — R42 (délais : l'étape suivante écrite pendant que l'étape joue), branche `s-r42-delais`
- Mesure en build de production (`e2e/r42-delais.spec.ts`, délais réels rejoués) : avant, l'étape suivante demandée 18 s après le début de l'étape, prête juste à temps, attentes de 2,1 s (15 s par étape) à 7,3 s (20 s) ; après, demandée au début, prête 10 à 16 s d'avance, aucune attente. Le gel de 5,6 s de l'essai n'existe pas en production (au plus 0,64 s).
- Web : `askNextAtStart` pour chaque étape (`NEXT_PUBLIC_FIL_AVANCE_DEBUT=0` pour revenir à S13e), `askAhead` dans `LiveLoader` ; MathJax préparé pendant le plan ; `warmHello` depuis la page d'accueil.
- API : validations des étapes hors de la boucle d'événements (`asyncio.to_thread`).
- Tests : pytest 3297 + 3 sautés (`test_r42_delais.py` 3), ruff ; Vitest 1345, tsc, build ; e2e `r42-delais` 1/1, `lecon-nouvelle` 21/21, `s14-accueil` 9/9, `g2-depart` 2/2. Aucun appel réel.
## 15/12/2026 — Q12 (notion en « Je participe » : une question à l'étape 2, puis au moins toutes les 2 étapes), branche `s-q12-notion`
- Cause (essai du 15/12, point 12) : `questions.exempt(example_first=True)` dispensait les étapes 1 à 3 d'une notion (Q3/Q7) : 1re question à l'étape 4.
- Nouvelle règle : seuls l'introduction, l'exemple (étape 3 d'un plan de 6 étapes ou plus) et la fin expliquent ; l'étape 2 (schéma) finit sur une question courte.
- Contrôle `questions.stops_error` sur le plan (1re question au plus tard à l'étape 2, jamais 2 étapes de suite sans question ; « À retenir » et la dernière étape non comptées) : refus une fois (en-tête seul au départ, `stops_asked` ; étape réécrite pour un plan renvoyé), puis `with_stops` met les questions.
- Consignes `FIL_QUESTIONS_PLAN` et `FIRST_GENRE` mises à jour ; « J'écoute », exercices et examen blanc inchangés.
- Tests : pytest 3303 + 3 sautés (`test_q12_notion_participe.py` 9 ; 4 fichiers de tests adaptés), ruff. Site inchangé. Aucun appel réel.
## 15/12/2026 — M5 (figures propres), branche `s-m5-figures`
- `api/app/generation/propres.py` : contrôles `figure_empty_node`, `figure_orphan`, `figure_repeated`, `figure_poor` (notion), `axis_short`, refusés une fois avec M2/M3 dans `fil.py` puis signalés ; en flux, un temps fautif n'est pas publié (`propres.held`).
- Réparations du code avant lecture (`fix_raw` dans `check.validate_step`) : l'objet fixe repris par un objet animé est effacé dans le même temps ; l'axe du temps élargi jusqu'au bout de l'animation, arrondi au-dessus (3,03 → 3,1).
- Prompt : `FIL_VARS` (jamais deux balles, axe du temps complet), `FIL_NOTION` (deux boucles autour d'un nœud central, règles des schémas) ; `flow` : flèches aller-retour côte à côte.
- Site : `lib/board/cadrage.ts` et une ligne dans `cameraShots` : la vue sur une figure garde le texte de l'étape s'il tient, sinon ne coupe aucun bloc.
- Mesure sans appel : haiku-q10 0/6 refusé (haiku-q11 absent) ; sur 35 scénarios, 1 refusé (RAG Haiku, vraies cases vides), 1 doublon réparé (dérivée Haiku).
- Tests : pytest 3304 + 3 sautés (`test_m5_figures.py` 10), ruff, Vitest 1347 (`m5-cadrage` 5), tsc, build ; e2e `lecon-cone` 4/4, `lecon-cahier` 17/17. Aucun appel réel.
## 15/12/2026 — R43 (verdict toujours affiché, ordre du plan, numéros, ponctuation), branche `s-r43-verdict`
- Verdict : une réponse tapée n'avait son verdict que dans la barre (fermée au passage), jamais sur la carte, et la valeur attendue jamais après une bonne réponse ; tampon sur la carte « À toi » (`AnswerStamp`, `answerMark`), passage retenu jusqu'à 2,5 s de verdict lisible (`VERDICT_READ_MS`).
- Ordre du plan d'un exercice : `generation/ordre.py` (résultat avant la méthode ou le calcul de la même grandeur), refus de l'en-tête une fois puis signal ; consigne `FIL_ORDRE` ; 0 refus sur 39 plans archivés.
- Préfixes de liste (« 1) », « a. », « 2- »…) retirés à l'affichage (`scenario/titres.py`, `lesson/titres.ts`) : sections, programme, passage ; les titres du plan les gardent en interne (Q4, Q6).
- Ponctuation : `ponctue` (API et site), plus de « ?. ».
- Tests : pytest 3329 + 3 sautés (`test_r43_verdict_ordre.py` 35), ruff ; Vitest 1352, tsc, eslint, build ; e2e `reponses` 14/14, `lecon-nouvelle` 21/21. Aucun appel réel.
## 15/12/2026 — N1a (nettoyage de l'API, 1re partie), branche `s-n1a-nettoyage`
- Règle : aucun changement de comportement ; aucun test modifié.
- Inventaire `docs/revue/N1-inventaire.md` : gros fichiers et fonctions, code mort, doublons, constantes Python / TypeScript (jumeaux voulus notés).
- Code mort : 8 fonctions supprimées (jamais appelées, testées ni citées).
- `fil.py` 4 041 → 3 276 lignes : `fil_base.py`, `fil_compte.py`, `fil_coupe.py`, `fil_resultat.py`, `fil_entrainement.py` ; code déplacé tel quel (arbres syntaxiques identiques), noms réimportés par `fil.py`.
- Resté dans `fil.py` : ce que R45 modifie (« Je ne sais pas », reprises, JSON), et ce qui appelle une fonction que des tests remplacent dans le module `fil` (`FilSession`, `_fits`, `_refused`). La classe `FilGenerator` n'est pas découpée (ETAT, « Reste de N1a »).
- `prompts.py` (1 455 lignes) : sous le seuil, pas touché.
- Tests : pytest 3356 + 3 sautés (comme avant), ruff. Aucun appel réel.
## 15/12/2026 — R44 (attente plafonnée à 10 s, horloge `clock` d'au moins 3 s), branche `s-r44-clock`
- Plafond d'attente d'une animation : 10 s (`ANIM_WAIT_MAX`, 15 s dans R41). Cône fait main (`clock` 12,5 s) : fin 1,9 s sous le temps suivant, même vue, filmé en entier. Cône de Haiku (`animate` 12 s) : fin 1,4 s sous le temps suivant, filmé 10 s.
- Horloge rapide (course sous 3 s) ralentie à 3 s : site `vars.holdMotions` (à l'exécution, départ réel) ; API `slips._fast_clocks` (départ lu dans l'étape par un `set`, bornes des `vars` de l'en-tête passées par `check.py`), notée comme `animate`.
- Exemples faits main : aucune horloge sous 3 s, rien à corriger.
- Tests : pytest 3362 + 3 sautés (`test_r44_clock.py` 6), ruff ; Vitest 1373, tsc, eslint, build ; e2e `lecon-cone` 4/4, `animation` 7/7. Aucun appel réel.
## 15/12/2026 — SV6 (voix en flux : jamais payée deux fois, coupure rattrapée, changement de tuteur), branche `s-sv6-flux`
- Point 3 (V5) : `VoiceCache.streaming` garde la phrase tant que son flux tourne ; une nouvelle demande reçoit la même URL, aucun second flux payant.
- Point 7A : flux coupé après le 1er morceau : phrase redite une fois par la voix de secours, cachée sous son empreinte, servie sous l'URL déjà donnée (`flux.replace`) ; sans secours : 410 `flux_coupe` (le site joue le sous-titre seul, inchangé), nouvel essai à la demande suivante.
- Point 7B : `switch(…, flux=…)`, recalculé par `fil_tutor` selon `VOIX_FLUX` et le fournisseur du nouveau tuteur.
- Tests : pytest 3371 + 3 sautés (`test_sv6_voix_flux.py` 9), ruff. Aucun appel réel. `fil.py` non touché.
## 15/12/2026 — R46 (corrections de la relecture V5 hors `fil.py`), branche `s-r46-v5`
- Point 4 : `scenario/titres.py` et `lesson/titres.ts` : un préfixe de liste n'est retiré que suivi d'un espace puis d'une lettre, jamais dans un titre avec « = », « 1° » n'est plus un préfixe ; cas communs `api/tests/fixtures/titres_cas.json` (pytest et Vitest).
- Point 10 : `generation/ordre.py`, `_METHOD` gagne « la formule », « la loi », « l'équation », « la relation », « le théorème » ; 0 refus sur 40 plans d'exercice archivés.
- Point 9 : la suite d'une question est demandée dès le verdict final (`ready` dans `answer-flow.ts`, `onVerdict` dans `LessonScreen` / `LiveLoader`), jamais deux fois (`askedAtVerdict`) ; `fil.ts` attend la mise en page sans la solution cachée.
- Mineurs : `propres.error` ne lève plus (journalisé) ; « 5 cents » n'est plus lu 5100. Non faits : « Reste de R46 » dans ETAT.
- Tests : pytest 3430 + 3 sautés avant la fusion de SV6 (`test_r46_v5.py` 68), ruff ; Vitest 1428 (`r46.test.ts` 55), tsc, eslint, build ; e2e `reponses` 15/15. Aucun appel réel.

## 15/12/2026 — R45 (petits restes : JSON mal fermé, niveau du supérieur, « Je ne sais pas » sans réécriture), branche `s-r45-restes`

- JSON (`generation/repair.py`) : le cas exact du banc n'est pas archivé ; reproduit sur la cuve de `haiku-q10`. La virgule manquante était déjà réparée ; ajout : fermant en trop, fermant du mauvais genre, objet ou liste resté ouvert au milieu, guillemet dans un texte avant une virgule ou deux-points. Plusieurs lectures essayées (32 au plus), la moins réparée gardée. Jamais `eval`.
- Étape encore illisible : redemandée une fois telle quelle (`fil.py`), puis comme avant.
- Niveau : le modèle peut dire « sup », « supérieur », « L2 »… (`scenario/niveaux.py`, lu par `Header.niveau`) ; vocabulaire du supérieur deviné (`rappels._SUP_WORDS`) ; « de première espèce », « une seconde », « bac+2 » ne sont plus une classe du lycée. 16 énoncés du supérieur sur 17 reconnus ; la cuve non (seul le modèle peut le dire).
- « Je ne sais pas » : étape préparée gardée, reprise courte en tête (`FIL_REPRISE_SAIS_PAS`). Question tapée : étape préparée prête gardée après la mini-étape ; autre sujet ou étape en cours d'écriture : comme avant.
- `origin/main` fusionnée dans la branche (N1a, R44) sans conflit.
- Tests : pytest 3450 + 3 sautés (`test_r45_restes.py` 89), ruff ; site inchangé. Aucun appel réel.
## 15/12/2026 — T1 (recette simulée de bout en bout), branche `s-t1-recette`
- Faux modèle `RecetteLLM` (`api/tests/recette/base.py`) : répond selon ce qui est demandé, compte les appels, échoue au-delà du plafond du cas ; `play` rejoue une leçon entière au fil par la vraie chaîne.
- Deux leçons de l'essai du 15/12 rejouées avec leurs défauts : chute libre 45 m (9 appels, plan remis en ordre, une balle, axe à 3,1 s, animation à 3 s) et circulation du sang 5e en « Je participe » (8 appels, arrêts, figures refusées puis corrigées).
- 9 invariants sur le scénario final (`invariants.py`), modèle têtu (aucun appel de plus), scénarios finaux écrits pour le lecteur (`__fixtures__/t1-*.json`), Vitest `t1-recette.test.ts`, e2e `t1-recette` (tampon, cadrage, attentes < 1 s).
- Doc : `docs/recette/RECETTE_SIMULEE.md` (ajouter un cas depuis un retour d'essai).
- Trouvé par T1 : l'étape 1 lue dans le flux échappe aux contrôles des figures quand l'en-tête est bon (`xfail` strict, non corrigé) ; sections numérotées à moitié.
- Tests : pytest : suite entière verte en CI ; en local (machine partagée, `-n 2`) 3391 passés + 1 xfail puis blocage sur `test_r14_depart_robuste` (test de charge, passe seul) (`test_t1_recette.py` 30 + 1 xfail), ruff ; Vitest 1378, tsc, build ; e2e `t1-recette` 1/1. Aucun appel réel.

## R47 — 15/12/2026 — relecture V5 dans `fil.py`, décisions du 15/12 (branche `s-r47-fil`)
- Point 1 : l'étape écrite d'avance est validée contre une copie figée des étapes et du plan prise à la création de sa tâche (`_on_board`) ; gardée après une mini-étape, 0 appel de plus.
- Point 2 : plan de la notion fusionné avant les refus doux (Q11, Q12, R43 jugés sur le plan fusionné) et aussi après `_fix_header`.
- Point 5 : en-tête valide gardé si la correction échoue (derniers recours du code, plus de départ relancé) ; 1er temps de l'étape 1 publié pendant la correction (niveau, arrêts) ; message de correction exact.
- Point 6 : étapes jetées comptées par cause (`/cout` : `discarded_causes`, `jetees`) ; `suite` avec `attendu: false` : étape d'avance envoyée entière, pas de voix temps par temps avant.
- « 5 mille » = 5000. Décisions : supérieur sans précision = `licence` ; vocabulaire du supérieur contre « lycée » du modèle ; illisible deux fois = modèle de secours, plus de `⟦ici⟧`.
- T1 : `_early` contrôle les figures de l'étape 1 (M5), `xfail` retiré ; fixture `t1-circulation-sang.json` régénérée.
- Tests : pytest 3592 + 3 sautés (`test_r47_fil.py` 34), ruff ; Vitest 1442, tsc, eslint, build ; e2e `r42-delais` 1/1, `lecon-nouvelle` 21/21, `t1-recette` 1/1. Aucun appel réel.
## 15/12/2026 — O1 (export des leçons jouées en scripts lisibles), branche `s-o1-export`
- Commande `cli exporter [--lecon ID] [--dernieres N] [--dossier D] [--zip]` : lit la base (`lesson_states`, `llm_calls`), aucun appel ; un Markdown par leçon dans `docs/recette/scripts/` (ignoré par git) ; code `api/app/generation/scripts.py`.
- Fichier : en-tête, plan affiché, étapes et temps (dit, écrit, animations, gestes, questions), ce que l'élève a fait et ce que le code a corrigé à l'endroit concerné, délais, scénario brut replié ; prénom remplacé par « l'élève », clés et e-mails masqués ; stable.
- `--zip` avec les captures posées dans `captures/` ; doc dans `ACTIONS_REDOUANE.md`.
- Tests : pytest 3604 + 3 sautés après fusion de `main` (`test_o1_export.py` 11), ruff. Aucun appel réel.

## 15/12/2026 — A1 (minutes illimitées des admins, e-mails soignés), branche `s-a1-admin-mails`
- Admins (`ADMIN_EMAILS`, casse et espaces ignorés) jamais refusés pour leurs minutes ; plafond du jour et limites inchangés ; coût compté et marqué « admin » (`/admin/resume`, `/admin/tableau`, journal) ; site : « ∞ admin », pas de « Passer à Major ».
- Gabarit unique `api/app/emails/gabarit.py`, direction « Le tableau » : bandeau PNG par type (`bandeaux.py`, `web/public/mails/`), corps crème Lexend, bouton pilule, lien en clair, pied ; tableaux et styles en ligne, 560 px, mode sombre, version texte.
- E-mails : lien, compte inactif, bienvenue (une fois, `welcome_sent_at`), paiement confirmé, minutes bientôt épuisées (une fois sous 5 min, `low_warned_at`, jamais à un admin), résiliation, fin d'abonnement ; migration 0022 ; un échec d'envoi ne casse rien.
- Aperçu `cli mails --apercu` (et `--bandeaux`) dans `docs/recette/mails/`, captures Chrome au même endroit.
- Tests : pytest 3636 + 3 sautés (`test_a1_admin_mails.py` 32), ruff ; Vitest 1444, tsc, eslint, build ; e2e `b0h-admin` 2/2, `b0b-temps` 4/4. Aucun appel réel.
## 15/12/2026 — P1 (page « Mon compte » en cartes, flèche de retour partout), branche `s-p1-compte`
- `/compte` refaite d'après la maquette : avatar, « Salut <prénom> ! », cartes Mes minutes, Mon offre, Mon tuteur préféré, Ma façon d'apprendre, Mes tableaux, Mes données ; 2 colonnes, 1 sur mobile.
- Admin : `eleve.admin` dans `/auth/moi` (ADMIN_EMAILS, casse et espaces ignorés) → « ∞ admin », sans barre ni bouton.
- Minutes gratuites : « 10 min par semaine, remises à 10 le lundi (non cumulables) », d'après `accounts/temps.py` ; jamais « +10 » ; `/offres` dit « non cumulables ».
- Réglage `deroule` dans `griboard.reglages` (accueil, page compte, barre de la leçon) ; `LessonScreen` n'écrase plus les autres réglages en écrivant le sien.
- `BackLink` + `PageTrail` : page précédente de l'onglet ou accueil, libellé selon la page ; sur toutes les pages hors leçon et accueil.
- Non fait : photo Google, moyen de connexion, niveau (rien de gardé).
- Tests : pytest 3606 + 3 sautés, ruff ; Vitest 1455, tsc, eslint, build ; e2e `p1-compte` 4/4, `b0a-comptes`, `b0e-legal`, `s14d`, `b0h-admin` verts. Aucun appel réel.

## R48 — 16/12/2026 — essai de Redouane du 15/12 : programme, numérotation, fin de leçon, exercice demandé (branche `s-r48-essai`)
- « À ton avis » hors du programme (écrit, dit, passage, compte) ; son étape ouvre la section de l'étape suivante.
- Toute section numérotée comme le programme (étape 1 comprise) ; invariant T1 `sections_numbered_as_the_programme`.
- Indice encadré et lisible (e2e `reponses`).
- Ce qui clôt une étape (`Step.reprise`) joué avant le passage « Au programme ».
- Fin de leçon : programme, « on a fini », dernière ligne cochée, puis l'exercice proposé.
- Bug : après « oui », l'exercice jamais joué (révisions du plan dans `fil.ts` `replan`) ; reproduit en Vitest et e2e (`stamp` du faux serveur).
- « Un exercice en plus » : énoncé seul sur une zone vide, boutons « Corriger une question » / « Tout corriger », corrections sous l'énoncé (`/correction`).
- Tests : pytest 3636 + 3 sautés, ruff ; Vitest 1493, tsc, build ; e2e `r48-fin` 3/3, `x1-entrainement` 4/4, `reponses` 15/15, `lecon-nouvelle` 21/21. Aucun appel réel.
## 16/12/2026 — BETA1 (remarques de la bêta pendant la leçon), branche `s-beta1-remarques`
- Bouton « Remarque » à gauche de la pastille de lecture ; bulle (clic ou R) qui ne cache ni le tableau ni le sous-titre ; Entrée, Maj+Entrée, Échap, brouillon gardé ; « ✓ Noté » ; la leçon continue, micro coupé pendant la saisie.
- API : `GET /beta` (`BETA_REMARQUES`), `POST /remarques` (60/h, 2000 car., contexte joint), `GET /admin/remarques` ; table `beta_remarks`, migration 0023 ; récapitulatif quotidien à `ADMIN_EMAILS` ; export du compte et effacement.
- `/admin` : section « Remarques de la bêta » ; export O1 : « 📝 Remarque de l'élève » à l'endroit de la leçon.
- Tests : pytest 3653 (CI), Vitest 1467, tsc, eslint, build ; e2e `beta1-remarques` 2/2 ; CI verte. Aucun appel réel, aucun e-mail réel.
## 16/12/2026 — R49 (« Explique-moi » au tableau, reprise, réponse sans question), branche `s-r49-aparte`
- « Explique-moi ça » : toujours une mini-étape écrite à côté de l'élément (plus de décision orale) ; refusée une fois si rien n'est écrit, puis la phrase clé écrite par le code (`aparte.py`).
- Reprise après une zone de réponse : caméra qui glisse, phrase-pont du cache des voix + « On en était à : … » en sous-titre, pause 0,5 s ; encarts estompés (`reprise.ts`).
- Réponse à une question de l'élève : jamais de question finale (consignes + code : arrêt `question` retiré, dernière phrase en « ? » retirée, `verifie` vidé) ; une question posée attend toujours la réponse (boîte ouverte).
- Tests : `test_r49_aparte.py` (faux modèle de la recette T1), `reprise.test.ts`, anciens tests alignés sur la nouvelle règle. Aucun appel réel.
## 16/12/2026 — SEC1 (sécurité du site en ligne), branche `s-sec1-securite`
- Reprise de la session arrêtée le 15/12 au soir : changements gardés, finis et testés ; `origin/main` fusionnée.
- Production : plus de `/docs`, `/redoc`, `/openapi.json` ; routes de dev et de banc en 404 (`DEV_ONLY`) ; Gemini Live jamais monté ; `/health` sans fournisseurs ; écritures d'un autre site refusées (`SameOrigin`).
- Site : `/dev/*` en 404 avec `GRIBOARD_ENV=production` (image Docker) ; plus de `X-Powered-By` (Next et Caddy).
- Coûts : prénoms du bonjour limités (compte, 3/h, 10/h par IP) ; plafond du jour sur les lectures et `POST /examen`.
- Fichiers : bombes de décompression refusées avant décodage, rendu PDF borné. Injection : balises neutralisées quelle que soit la casse.
- Accès : propriétaire provisoire d'une leçon au départ différé ; identifiants sur 96 bits ; déconnexion oubliée du cache.
- Rapport `docs/revue/SEC1.md` (18 points). Reste pour SEC2 : minutes de la semaine et alias Gmail, limite de `/scenario/preparer`, nonce CSP.
- Tests : pytest 3662 + 3 sautés (`test_sec1_securite.py` 24), ruff ; Vitest 1462, tsc, eslint, build ; e2e `q1-traces` 2/2, `entree-photo` 9/9, `reponses` 15/15. Aucun appel réel.
## 16/12/2026 — A2 (deux rappels par e-mail, désinscription en un clic), branche `s-a2-rappels`
- « Tes minutes sont revenues » (lundi, après 7 jours d'absence, ni offre en cours ni admin) et « Reprends où tu t'étais arrêté » (3 jours après une leçon ou une notion laissée en plein milieu, une fois par leçon, bouton qui rouvre cette leçon) ; gabarit tableau, deux bandeaux.
- Activés par défaut ; jamais plus d'un rappel en 3 jours ni de 2 par semaine ; tâche toutes les heures, idempotente (`reminders_sent`, migration 0024, 0023 laissée à BETA1).
- Désinscription en un clic : jeton signé (`RAPPELS_CLE`), page `/rappels` avec « Annuler », en-têtes `List-Unsubscribe` et `List-Unsubscribe-Post` (RFC 8058) par Resend ; interrupteur « Recevoir des rappels » dans Mon compte ; confidentialité version 6.
- Leçon d'un élève connecté gardée 5 jours (rappels activés) pour pouvoir la reprendre.
- Tests : pytest 3660 (6 tests de durée rouges sur la machine partagée, verts seuls), ruff ; Vitest 1462, tsc, eslint, build ; e2e `a2-rappels` 2/2, `p1-compte` 4/4. Aucun appel réel, aucun e-mail réel.
## 16/12/2026 — P2 (page Offres en colonnes, compteur cliquable, logo, défilement, « minutes de tableau »), branche `s-p2-offres`
- `/offres` refaite d'après la maquette : Annuel par défaut, remise calculée dans la grille, 3 colonnes, Plus « Conseillé », Pass en bandeau vert, règle gratuite, TVA, CGV ; mobile une colonne, Plus en premier.
- « Passer à Major » → « Voir les offres » (et « Passer à Plus » sur `/compte`) ; CGV non touchées.
- Compteur cliquable : petite fenêtre (solde, règle, retour des minutes, renouvellement, « ∞ admin »), `/temps` dit `semaine`, `minutes_periode`, `recharge`, `fin`.
- Un composant `Logo` partout (aussi dans `HeaderStart` de P1) ; icônes vérifiées.
- e2e `p2-defilement` ; en-tête sur deux lignes au téléphone quand « Retour », logo et pastilles ne tiennent pas.
- « Minutes de tableau » et « environ N tableaux » sur le site et dans les e-mails (demande du 16/12), rappels d'A2 compris.
- Tests : pytest 3642 + 3 sautés, ruff ; Vitest 1470, tsc, eslint, build ; e2e `p2-defilement`, `b0c-stripe`, `s14-accueil`, `seo1`, `s14d`, `b0e-legal`, `b0b-temps`, `b0h-admin`, `p1-compte`, `entree-photo` (A3 rendu robuste) verts. Aucun appel réel.
## 16/12/2026 — SEC2 (un compte par adresse réelle, `/scenario/preparer` limitée, CSP avec nonce), branche `s-sec2`
- Adresse normalisée (`+…` retiré, points de Gmail retirés, `googlemail.com` = `gmail.com`) stockée et unique (`students.email_key`, migration 0025) ; connexion par l'adresse exacte puis par la clé ; adresse tapée gardée pour l'affichage et les e-mails ; doublons d'avant jamais fusionnés, listés dans `/admin`.
- `COMPTES_PAR_IP_JOUR` vérifiée sur Google et sur le lien (tests HTTP).
- `POST /scenario/preparer` : 1200/h par compte, 5000/h par IP, appels lents journalisés.
- CSP calculée par Next avec un nonce par requête, sans `unsafe-inline` pour les scripts ; Caddy n'en met plus ; pages rendues à la demande (`cacheComponents` retiré).
- Tests : pytest 3780 + 3 sautés (`test_sec2_securite.py` 27), ruff ; Vitest 1535, tsc, eslint, build ; e2e `sec2-csp` 2/2, `s14-accueil` 9/9, `lecon-nouvelle` 21/21, `b0c-stripe`, `b0h-admin`, `b0a-comptes`, `micro`, `stt1-flux` verts. Aucun appel réel.
## 16/12/2026 — MOB1 (toutes les pages sur téléphone, leçon en portrait), branche `s-mob1-mobile`
- Audit `docs/revue/MOB1-audit.md` : captures de toutes les pages et des moments de la leçon sur 3 téléphones en portrait et 1 en paysage, mesures automatiques (cibles, textes, débordements) ; 14 défauts classés.
- Leçon jouable en portrait (plus de « Tourne ton téléphone ») : tableau en haut, sous-titres dessous (2 lignes), commandes en bas ; caméra resserrée sur ce que le temps écrit (`narrowView`) ; clavier suivi (`visualViewport`, `--kb`).
- Tout le site sur écran tactile (`mobile.css`) : cibles de 44 px, textes de 14 px, champs à 16 px, zones sûres ; `/replay`, `/examen` vide, `/admin`, infobulle du micro et menu « ⋯ » en paysage corrigés.
- Avant / après : `docs/recette/mob1/index.html`.
## 19/12/2026 — FIA1 (fiabilité : minutes arrêtées si la leçon casse au milieu, `lecon-cone`), branche `s-fia1-fiabilite`
- Une leçon lancée qui s'arrête par une erreur de notre côté (étape suivante, mini-étape, nouveau plan, carte d'arrêt vue par le navigateur) ne coûte plus une minute après l'erreur : le moment de l'erreur est gardé, les rapports ne comptent que le temps d'avant, le surplus est rendu ; une étape écrite ensuite fait repartir le décompte.
- Le navigateur n'envoie plus de temps pendant la carte d'arrêt (`LessonTimer` `halted`).
- `lecon-cone` : le bouton « Remarque » couvrait « Réglages » sur ordinateur ; placé au-dessus de la barre. 4/4 en 39 s.
- Tests : pytest 3805 (+16), Vitest 1553, e2e `lecon-cone`, `mob1-mobile`, `beta1-remarques`, `lecon-nouvelle` verts. Aucun appel réel.

## 19/12/2026 — MIC1 (le micro sur iPhone), branche `s-mic1-micro`
- Cause : en production (`STT_PROVIDER=mistral`, pas de flux) le site prenait la reconnaissance du navigateur dès que `webkitSpeechRecognition` existe, donc aussi sur iPhone, où elle dépend de Siri et se dispute le micro avec l'écoute continue : « J'écoute » sans suite, aucun audio envoyé (0 minute).
- Sur iPhone et iPad : enregistrement (`audio/mp4`, sur la piste de l'écoute continue) envoyé à `/transcrire` (Voxtral, `.m4a`) ; contexte audio partagé repris à chaque toucher ; silence jamais compté quand le contexte est suspendu ; messages clairs (micro indisponible, rien entendu). Ordinateur et Android inchangés.
- Traces du micro sans audio ni mots : `POST /generation/fil/{id}/micro/trace`, journal et `/cout` → `micro`.
- Confidentialité version 7 (iPhone et iPad : Mistral).
- Tests : pytest `test_mic1_micro` 4, Vitest `mic1.test.ts` 13, e2e `mic1-iphone` (nouveau), `micro`, `stt1-flux`, `lecon-nouvelle` verts ; `s13y` 2/3 en échec aussi sur `main`.

## 19/12/2026 — AG0 (audit et plan : le tuteur devient un agent), branche `s-ag0-plan`
- Audit du chemin d'un message de l'élève (`docs/revue/AG0-audit.md`) : 5 aiguillages avant un modèle, 2 chemins de décision, une exécution en cascade qui rend la main au script ; « passe à la division » expliqué (le plus probable : jugé comme une réponse à « À toi », verdict `hors_sujet`).
- Architecture de l'agent (`docs/recherche/AG0-agent.md`) : un tour par message, outils natifs, Haiku puis Sonnet, interrupteur `TUTEUR_AGENT`, banc de 12 conversations ; 9 questions pour Redouane.
- Sessions AG1 à AG6 écrites. Docs seulement, aucun code, aucun appel réel.
## 19/12/2026 — MOB2 (retours du vrai iPhone), branche `s-mob2-telephone`
- Fenêtre du tuteur : coupée en haut et en bas seulement avec les barres de Safari (393 × 660 utiles) : colonne en `dvh`, logo au-dessus, liste qui défile, bouton collé en bas ; toutes les fenêtres limitées à la hauteur montrée.
- Leçon droite : tailles du 16/12 bien appliquées (mesurées sur la capture) ; le tableau minuscule venait de la vue du programme en pleine largeur : resserrée sur la carte ; − + en bas du tableau ; la caméra suit le crayon (bloc en cours, figure là où elle est).
- Barres à 30 % après 3 s sans toucher sur téléphone, nettes pour la réponse, le clavier, les menus, la pause.
- Paysage : `text-size-adjust` (iOS agrandissait le texte), sous-titre sur une ligne de 14 px hors du cadrage, tableau plus grand (`shortView`), zoom au bord droit, zones sûres.
- Délai étape 1 → 2 : rapport `docs/revue/MOB2-delai.md` ; l'étape 2 s'écrit dès l'étape 1 entière, pendant l'ouverture (`SUITE_DES_ETAPE1`), sans appel en plus.
- Tests : pytest 3791, Vitest 1567 (`mob2-cadrage` 15 : chaque acte écrit dans l'image, 4 écrans), e2e `mob1-mobile` 2/2, `lecon-nouvelle` 21/21 ; `p2-defilement` « lesson screen » rouge aussi sur `main`. Aucun appel réel.
## 19/12/2026 — MIC2 (la voix du tuteur sur iPhone), branche `s-mic2-voix`
- Constat : après MIC1, plus de voix du tuteur sur iPhone (son activé) ; production revenue à `sha-36aa5af`.
- Cause retenue : l'écoute continue tournait vraiment sur iOS (contexte repris à chaque toucher, jamais fermé) ; micro ouvert → session « play-and-record », voix baissée ou envoyée à l'écouteur.
- iOS seulement : plus d'écoute continue ; 🎙️ arrête le tuteur et enregistre (fin au silence ou au 2e toucher) ; capture propre, toutes les pistes arrêtées ; `navigator.audioSession` « playback » hors enregistrement, « play-and-record » pendant ; contexte audio créé au toucher et fermé à la fin. Ordinateur et Android inchangés.
- Tests : Vitest 1572 (`mic2.test.ts` 6, `mic1.test.ts` mis à jour), build ; e2e `mic1-iphone` (réécrit, voix vérifiée avant et après), `micro`, `stt1-flux`, `lecon-nouvelle` verts. Aucun appel réel.
- À faire : essai sur l'iPhone (voix, 🎙️ + phrase, voix) avant toute remise en ligne.
## 19/12/2026 — AG1 (socle du tuteur-agent), branche `s-ag1-socle`
- Adaptateur : outils natifs d'Anthropic (`tools`, messages à blocs, `ToolCall` assemblés dans le flux), mêmes limites ; Gemini et OpenRouter refusent (422) ; faux modèles qui écrivent des tours de textes et d'outils.
- `api/app/agent/` : état balisé, prompt court, 10 outils bornés, exécution dans l'ordre, tour en flux (phrases dites, outils exécutés).
- `POST /generation/fil/{id}/agent` (NDJSON `phrase` / `outil` / `fin`), 409 hors mode agent, C3, coût au journal (`step="agent"`) ; `TUTEUR_AGENT` (`0` / `admin` / `1`) décidé au départ, gardé dans la leçon.
- Site : `/agent` lu comme le chemin « parole » ; nouveau programme avec coupure immédiate, actes du tableau, mini-étape ; ordres regex et « À toi » inchangés.
- Tests : pytest `tests/agent/` 35, Vitest `agent.test.ts` 4, e2e `agent-socle` 2/2, `lecon-nouvelle` 21/21. Aucun appel réel.
