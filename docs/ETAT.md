# État du dépôt

_Dernière mise à jour : 01/12/2026, **S08h faite** : prompt v5 (cahier) en service, génération en direct dans le lecteur (`/lecon/nouvelle`), rapport de comparaison en cahier (durée et coût par minute). Prochaine étape : **la mesure** par Redouane (Haiku sur 18 énoncés, Sonnet sur 8, 4 $ au plus), puis la notation à l'aveugle dans le chat._







## Fait
- Docs de départ (S00) : `CLAUDE.md`, `docs/*`, réglages du dépôt.
- **S01 — Fondations** :
  - `api/` : FastAPI (Python 3.12, `uv`), `GET /health`, config `pydantic-settings` (`app/config.py`), SQLAlchemy 2 asynchrone + psycopg 3 (`app/db.py`), Alembic initialisé (`api/migrations/`, aucune table), dossier `app/scenario/` vide.
  - `api/app/providers/` : seul point d'accès aux fournisseurs. Interfaces `llm.py` (réponse complète + streaming), `tts.py` (audio + horodatage des mots), `stt.py` ; implémentation `fake` pour chacune ; `get_llm()` / `get_tts()` / `get_stt()` choisis par `LLM_PROVIDER` / `TTS_PROVIDER` / `STT_PROVIDER` (instance partagée par processus). Chaque appel passe par `limits.CallLimiter` : appels simultanés plafonnés, délai maximal par essai (par morceau en streaming), nouvelles tentatives sur 429/5xx avec attente exponentielle et aléa, `retry-after` respecté ; erreurs dans `errors.py` (les vrais adaptateurs y traduiront les erreurs de leur SDK).
  - `web/` : Next.js 16 (App Router, TypeScript), page `/` avec Gribou, « Griboard » et la ligne « API : ok » (appel à `/api/health`, redirigé vers FastAPI par les rewrites de `next.config.ts`, variable `API_INTERNAL_URL`), favicon provisoire `src/app/icon.svg`, `src/lib/scenario/` réservé aux types générés, ESLint, Vitest.
  - `docker-compose.yml` (postgres 16, api, web, code monté), `.env.example`, README avec lancement avec et sans Docker.
  - CI `.github/workflows/ci.yml` : jobs `api` (ruff check + format, pytest) et `web` (lint, test, build), ignorée si seuls `docs/**` ou `*.md` changent.
- **S02 — Schéma du scénario v1** (format expliqué dans `docs/SCENARIO.md`) :
  - `api/app/scenario/` : `layout.py` (tableau 1600 × 900, zones réservées, zones par défaut du 1er tableau et des suivants), `expr.py` (caractères permis, fonctions, contrôle lexical des expressions et des `{{expr}}`), `models.py` (modèles Pydantic v2, unions discriminées par `type` / `do`, `extra="forbid"`), `check.py` (contrôles de contexte et chemins d'erreur lisibles ; `validate_header`, `validate_step`, `validate_scenario`), `export.py` (JSON Schema).
  - Fichiers générés committés : `api/app/scenario/scenario.schema.json` et `web/src/lib/scenario/types.ts` (`npm run gen:types`, script `web/scripts/gen-types.mjs`) ; la CI échoue s'ils ne sont pas à jour.
  - Exemples de référence `api/app/scenario/exemples/` : `cone.json` (7 étapes), `pont.json` (8 étapes, 2 tableaux), `gradient.json` (8 étapes).
  - Tests : 46 nouveaux tests pytest (exemples, étapes une par une, 30 cas cassés avec leur chemin, export stable) ; Vitest vérifie les exemples contre les types générés (compilateur TypeScript en mémoire).
- **S03 — Validateur, partie 1 (géométrie)** (règles dans `docs/SCENARIO.md`, sections « Tailles et placement des textes » et « Contrôle géométrique ») :
  - Fiche collée repliable : `note` sans `side`, avec `open` (vrai par défaut) ; coin réservé `NOTE_CORNER` (1376, 0, 224, 112) sur tous les tableaux ; zone `title` raccourcie (1328 puis 1008 de large).
  - `expr.py` : parseur et évaluateur restreints écrits à la main (jetons → arbre → table fixe de fonctions), caches par expression, erreurs claires (nom, syntaxe, arguments, division par zéro, domaine). Aucun `eval` / `exec` / `compile` dans `api/app` (vérifié par un test).
  - `timeline.py` : rejeu temps par temps (apparitions, effacements, tableaux, `set` / `animate` / `clock`, encadré « À toi », solutions), 13 échantillons par mouvement.
  - `metrics.py` + `api/app/assets/fonts/` : 4 polices OFL avec licences, largeur = la plus large des quatre (`fontTools`), tailles s/m/l/xl = 24/32/44/60 px, retour à la ligne, estimation prudente du LaTeX.
  - `layout.py` (rangement des textes en zone et ancrés, encadré « À toi » avec choix en pastilles), `shapes.py` (encre de chaque dessin : traits, surfaces, repères avec graduations et étiquettes, courbes, chemins SVG avec arcs, groupes transformés ; collisions sur l'encre).
  - `validate.py` : contrôles à chaque instant (hors tableau, zones réservées, chevauchements non déclarés y compris sur trajectoire, zone qui déborde, expression qui échoue), corrections automatiques des petits cas (côté / écart d'un texte ancré, autre zone), rapport compact `ok` / `fixes` / `errors` avec suggestion chiffrée ; `validate_scenario(raw, fix=True)` et `validate_step(raw, header, previous)`.
  - Exemples corrigés pour passer sans erreur ni correction (zones `calc` / `q`, repères remontés, superpositions voulues déclarées, QCM raccourcis).
  - Tests : 70 nouveaux tests pytest (132 au total), Vitest inchangé (8).
- **S03b — Validateur, partie 2 (contenu)** (règles dans `docs/SCENARIO.md`, section « Contrôle du contenu (S03b) ») :
  - `colors.py` : fonds `LIGHT_BOARD` #FAFAF7 et `DARK_BOARD` #1E232A, contraste WCAG (texte et repères 4,5:1, traits 3:1, remplissage mélangé selon `fill_opacity`, exigé seulement pour une forme pleine), assombrissement OKLCH à teinte constante (correction automatique si petit changement, sinon erreur `contrast` avec la couleur suggérée), version sombre calculée (table `dark` du rapport, par `id`).
  - `tex.py` : liste blanche LaTeX (commandes, environnements, accolades, `\left`/`\right`, arguments, `$`), erreurs `tex` ; nouvelle estimation des boîtes (modèle de boîtes de TeX, métriques des polices MathJax) qui remplace l'ancienne de `metrics.py`. Calibrage : `web/scripts/measure-math.mjs` (MathJax 3 en Node, `mathjax-full` en devDependency) → `api/tests/fixtures/math_boxes.json` (48 formules) ; estimation entre 1,00 et 1,17 × la vraie boîte ; CI : `--check`.
  - `checks.py` : SymPy construit depuis l'arbre de `expr.py` (fractions exactes), champ `checks` sur `text` / `math` / `list` / `note`, `header.consts`, variables prises à leur valeur au moment du dessin (`Drawn.values` dans `timeline.py`), erreurs `calc`.
  - `answers.py` : unités connues, `tol` cohérente, `answer.expr` (nouveau champ des réponses `number`) recalculé, réponses `expr` convertibles, choix différents (erreurs `answer`) ; `check_answer` (nombre, expression, choix ; texte → `None`) prêt pour S12.
  - `content.py` (orchestration), `report.py` (`Problem`, `Fix`, `TYPES` sortis de `validate.py`), `Report.full()` (rapport + scénario corrigé + `dark`).
  - Endpoints `POST /scenario/valider` et `POST /scenario/valider-etape` (`app/routes/scenario.py`, 512 Ko max, 413 / 422), CLI `python -m app.scenario.cli valider <fichier>` (code 0 / 1). Vérifié en réel : `Invoke-RestMethod` sur `cone.json` → `ok: True`.
  - Exemples : couleurs assombries (22), `checks` et `answer.expr` ajoutés ; passent sans erreur ni correction.
  - Tests : 50 nouveaux tests pytest (182 au total), Vitest inchangé (8).

- **S04 — Lecteur du tableau : rendu et tracé au feutre** (détails dans `docs/LECTEUR.md`) :
  - API : `app/scenario/resolve.py` (mise en page résolue : boîtes, lignes coupées, puces, encadré « À toi » et pastilles, fiches repliée / dépliée, graduations des repères, calculée avec les règles du validateur, variables à leur valeur de départ + `set`) ; `POST /scenario/preparer` (rapport + scénario corrigé + `dark` + `layout` + `metrics`) et `GET /scenario/exemples/{nom}` ; `app/scenario/fixtures.py` (fixtures croisées des expressions). Bug corrigé : `min(x)` / `max(x)` à un seul argument plantaient.
  - Web : `web/src/lib/scenario/expr.ts` (port TS du parseur, sans `eval`), `web/src/lib/board/` : `timing.ts` (rythme), `state.ts` (état à un instant), `shapes.ts` (géométrie des dessins), `math.ts` (MathJax SVG dans le navigateur), `fonts.ts` / `text.ts`, `Board.tsx` (rendu, révélation, pointe turquoise), `Player.tsx` (lecture, pause, temps ±, recommencer, vitesse, QCM, solution), `check.ts` (boîtes réelles, décalage ≤ 8 px, signalement), `qcm.ts`. Page `/dev/lecteur`. Polices copiées dans `web/public/fonts/`. `mathjax-full` passé en dépendance.
  - Tests : 13 nouveaux pytest (195 au total) ; Vitest 126 (118 nouveaux, dont 100 cas croisés d'expressions) ; Playwright local `npm run e2e` : 25 tests (cône avec capture par étape, 3 exemples × 4 polices × 2 thèmes), aucun écart signalé ; un seul décalage automatique (`f_result` du cône, 1 px vers le haut, toutes polices).

- **S05 — Variables animées** (détails dans `docs/LECTEUR.md`, section « Variables animées ») :
  - Web : `web/src/lib/board/vars.ts` (horloge : `set`, `animate` `smooth` / `linear`, `clock` avec borne et `rate: 0`, mouvements qui continuent d'un temps à l'autre ; valeurs = fonction pure du temps de la leçon, donc retour en arrière, recommencer et vitesse déterministes ; instants de sonde début / milieu / fin) ; `advance` (avancée du temps) sorti du lecteur dans `timing.ts` ; `state.ts` prend les valeurs de l'horloge.
  - Rendu : éléments mémorisés (redessinés seulement si ce qu'ils montrent change), texte ancré qui suit un élément qui bouge par un simple `translate` (`inkBounds` / `sidePoint` dans `shapes.ts`, `near.vars` ajouté par `resolve.py`), courbe à domaine lié échantillonnée sur une grille fixe (le bout avance), valeurs vivantes redessinées quand le nombre affiché change, MathJax mis en cache par valeur et préchauffé pendant les temps morts, contrôle des boîtes seulement à la fin d'un texte et aux sondes des mouvements (avec chevauchements entre textes pendant un mouvement), mesure images/s sur `/dev/lecteur`, pilotage `window.__player` / `window.__tex` pour les tests.
  - API : `app/scenario/clock.py` (rythme + horloge, jumeau de `timing.ts` / `vars.ts`), fixtures croisées `web/src/lib/scenario/__fixtures__/vars.json` ; `tex.py` : encre des barres agrandies (MathJax les dessine 1,5 fois plus hautes que leur boîte), plus de décalage de `f_result`.
  - Exemples : gradient, la bille glisse le long de la courbe d'un pas au suivant (au lieu de sauter) ; pont, la courbe enveloppe du moment a sa propre variable `trace` (elle reste entière quand le camion revient au milieu). Les trois restent valides sans correction.
  - Performance (build de production, Edge) : 60 images/s stables sur les trois scènes (2 à 7 ms par image). Processeur ralenti 4× : mesure très variable d'une exécution à l'autre (14 à 60 images/s), fluidité sur téléphone pas encore établie.
  - Bug corrigé dans `validate.py` : la valeur vivante la plus large était cherchée avec les seules variables de l'expression ; une définition utilisant une autre variable échouait partout et la largeur réservée était celle de « 0 » (`lr_val` du gradient dépassait sa boîte en Lexend).
  - Tests : 15 nouveaux pytest (210 au total) ; 25 nouveaux Vitest (151) ; Playwright local : 7 nouveaux (`animation.spec.ts`), 32 au total.

- **S05b — Niveau visuel** (détails dans `docs/LECTEUR.md` « Niveau visuel », `docs/SCENARIO.md` « Symboles », `docs/SYMBOLES.md`) :
  - Trait fait main `web/src/lib/board/rough.ts` (déterministe, ≤ 1,5 px, dépassement ≤ 2 px aux angles, épaisseur ±12 %, intensité réglable, 0 = désactivé) ; marge `ROUGH` = 2 px ajoutée à l'encre par le validateur.
  - Nouvelles primitives : `dimension`, `guide` (avec `links`), `waves`, `arc`, flèche `style: "force"`, remplissages `fill2` (dégradé) et `hatch` ; extrémités `from` / `to` par points d'accroche.
  - Symboles : `header.symbols` + élément `use` (développé en `group` par l'API avant validation, `anchors` gardés) ; bibliothèque `lib:` de 33 symboles (`api/app/scenario/library.py`, `api/app/scenario/symbols/*.json`, avec `params`, `if`, `repeat`, `alias`, `source`, `licence`, `priority`) dont le bonhomme paramétrable ; `GET /scenario/symboles` et page `/dev/symboles`.
  - Nettoyage : mode développeur décoché par défaut (`?dev=1`), fiche sombre « papier », remplissages sombres à teinte et saturation gardées (luminosité OKLCH 0,62–0,80), vrai signe moins (textes et valeurs vivantes), indice-mot LaTeX corrigé en `\text{…}` (correction signalée).
  - Exemples refaits (ids et ordre des actions gardés) : cône (robinet, filet, eau en dégradé, cote, ligne de rappel horizontale vers la courbe, repère aligné sur le cône), pont (treillis, appuis fixe et à rouleaux, chaussée, vagues, camion de la bibliothèque, force P, formules à la main encadrées, appuis sur le tableau 2), gradient (reflet, flèche de pas, pas marqués, annotation). 0 erreur, 0 correction.
  - Tests : 224 pytest (14 nouveaux), 157 Vitest (6 nouveaux) ; Playwright : nouveau `e2e/comparaison.spec.ts` (3/3 verts, aucun écart de boîte ; planches `web/e2e/captures/comparaison-*.png`) ; la suite complète (`npm run e2e`) n'a pas été relancée (machine à court de mémoire).

- **S05c — Moteurs transverses** (détails dans `docs/SCENARIO.md`, « Moteurs », et `docs/SYMBOLES.md`) :
  - Six nouveaux éléments du format (Pydantic → JSON Schema → types TS) décrits par des données : `table` (variation, sign, grid avec Total), `tree` (probability, hierarchy, graph, network), `flow` (5 formes ISO 5807, couches ou grille, gabarits `actantiel` et `pyramide`), `timeline` (registres, périodes, événements avec symbole, durées, ruptures d'échelle), `crowd`, `icon_array` (légende automatique).
  - `api/app/scenario/engines.py` : disposition calculée avec la mesure des textes du validateur, puis développement avant validation (comme `use`) en morceaux ordinaires `<moteur>_<suffixe>` portant `of` ; nouveau placement `at.center` (produit par le code). Le validateur ne compare pas entre eux les traits d'un même moteur, et contrôle un texte contre le seul trait des formes remplies du moteur. Le lecteur n'a rien de nouveau à dessiner.
  - Révélation par parties : `draw.parts`, action `reveal` (même étape), `highlight` / `point` / `erase` / `near` sur `"<moteur>.<partie>"`, chemin `to_<feuille>` d'un arbre ; génération progressive : une étape suivante retrouve les morceaux par leur identifiant. 12 actions écrites par temps (contrôlé avant développement), 400 après.
  - Données incohérentes refusées : probabilités d'un nœud de somme ≠ 1, flèche ou valeurs de f contraires au signe de f′, produit d'un tableau de signes faux, date hors de l'axe ou dans une rupture, effectifs ≠ n, identifiant local qui heurte une partie.
  - Bonhomme : âges bébé et ado, sexe, poses court / lève la main / porte, 10 expressions, 6 états, 16 accessoires, point d'accroche `sign` ; cheveux gris de l'âgé assombris (contraste).
  - Petits manques de S05b : `near` sur un point d'accroche (`"roi.feet"`) ; titres penchés (−0,8°, inclinaison −6°, boîte tournée contrôlée ; zone `title` à y = 30, hauteur 84) ; fiche dépliée en papier ligné (lignes bleues, marge rouge).
  - Exemples : `probas.json` (icon array de 100, arbre construit branche par branche, tableau à double entrée avec totaux, QCM) et `histoire.json` (frise à 2 registres, 1 période, 4 événements dont 2 avec bonhomme d'époque, acteurs avec accessoires et étiquettes, schéma causes → conséquences, 2 tableaux). Les 5 exemples : 0 erreur, 0 correction ; les 2 nouveaux passent aussi étape par étape.
  - Vitrine `/dev/moteurs` (19 cas, petits / moyens / grands), route `GET /scenario/vitrine/{nom}` ; `/dev/lecteur` propose les 5 exemples.
  - Tests : 272 pytest (48 nouveaux, `tests/test_engines.py`), 161 Vitest ; Playwright local : `e2e/moteurs.spec.ts` (2/2) et `e2e/exemples-s05c.spec.ts` (4/4), aucun écart de boîte. Captures : `web/e2e/captures/moteurs-{variation,arbre,frise,icon-array}-{clair,sombre}.png`, `probas-*`, `histoire-*`.

- **S06 — Écran de leçon** (détails dans `docs/LECTEUR.md`, « Écran de leçon (S06) ») :
  - Page `/lecon/[exemple]` (les 5 exemples) : barre du haut fine (retour, titre, « Étape n sur N · titre », Historique, « Signaler une erreur » gardé dans le navigateur, plein écran), tableau en 16:9 à la taille maximale, barre de commandes (temps précédent / suivant, lecture, Passer, progression par étapes cliquable, vitesse 0,5×–2×, sous-titres, « Explique-moi autrement » et « J'ai une question » désactivés « Bientôt », réglages).
  - Logique de lecture sortie de `Player.tsx` dans `web/src/lib/board/usePlayer.ts` (partagée avec `/dev/lecteur`) ; `advance` sait s'arrêter à chaque temps (pas à pas) ; un saut arrête la boucle d'images tout de suite.
  - `web/src/lib/lesson/` : sous-titre karaoké (`words.ts`, `Subtitle.tsx`, interface `WordTiming` / `Segment.words` pour la voix de S11, estimation par longueur des mots et ponctuation, lignes équilibrées, une ligne sur ordinateur et deux sur téléphone), barre de réponse (réponse libre → réponse attendue + Continuer, indices, solution) et historique, pile des anciens tableaux (`stack.ts` : rétraction animée, pile, dérouler, rouvrir, croix, masquer), raccourcis (`keys.ts`), réglages `localStorage` (`settings.ts`), bruit de feutre Web Audio (`felt.ts`), écran « Tourne ton téléphone », téléphone en paysage (barres en icônes, masquées pendant la lecture, rappelées au toucher), `prefers-reduced-motion`, compteur `?fps=1`.
  - Restes visuels de S05b : treillis du pont lisible en sombre (remplissage allégé du symbole), formule `20 R2 = 100 a, donc R2 = 5a` écrite à la main, annotation « moment sous le camion », cote h vivante sur le cône, « vite… » et « …puis lent » sur la courbe. Exemples valides sans correction ; fixtures `vars.json` régénérées.
  - Next : indicateur de dev désactivé (il couvrait les commandes) ; `allowedDevOrigins` lu dans `DEV_ORIGINS` (téléphone sur le Wi-Fi) ; polices du tableau dans `web/src/lib/board/fonts.css`.
  - Tests : 272 pytest ; 180 Vitest (19 nouveaux, `lesson.test.ts`) ; Playwright local, un fichier à la fois : `lecon-cone.spec.ts` 4/4, `lecon-pont.spec.ts` 2/2, `lecon-exemples.spec.ts` 10/10 (5 exemples jusqu'au bout, ordinateur clair et téléphone sombre), et pour `/dev/lecteur` (touchée) `comparaison` 3/3, `exemples-s05c` 4/4, `animation` 7/7. Captures `web/e2e/captures/lecon-*.png`.

- **S07 — Prompt du scénario v1 et outils de recette** (mode d'emploi : `docs/recette/README.md`) :
  - `docs/PROMPT_SCENARIO.md` : prompt système v1 (entrée, sortie JSON seule en génération progressive, ton et pédagogie, tableau et zones, résumé du format, règles de dessin, exactitude, erreurs fréquentes du validateur). Taille estimée (1 jeton ≈ 3,2 caractères) : **≈ 7 400 jetons sans les exemples**, ≈ 12 000 avec. Deux blocs **générés** entre balises par `uv run python -m app.scenario.cli index --write` (`api/app/scenario/prompt.py`) : signatures de tous les éléments tirées des modèles Pydantic, index des 33 symboles `lib:` (alias, paramètres, points d'accroche, origine, sans géométrie), et les exemples en annexe (`cone`, `probas`) en JSON compact, une ligne par temps. `cli index --check` dans la CI et dans pytest ; `--taille` donne la mesure.
  - `docs/PROMPT_REPRISE.md` : gabarit de reprise (erreurs avec chemin et suggestion, ne rendre que les étapes fautives, 3 au plus, en-tête si besoin) et règles côté code pour S08.
  - Recette : `cli recette` (`api/app/scenario/recette.py`) lit `docs/recette/scenarios/NN-*.json`, valide, compte (jetons estimés, étapes, temps, questions, variables animées, symboles, moteurs) et écrit `docs/recette/RAPPORT.md` (une ligne par énoncé, absents compris, colonnes de notes vides, détail des erreurs) ; `scripts/recette.ps1` enchaîne validation, Playwright un scénario à la fois (`web/e2e/recette.spec.ts`, 3 captures début / milieu / fin en clair dans `web/e2e/captures/recette/`) et rapport.
  - Route `GET /scenario/recette/{NN}` (réglage `RECETTE_DIR`, monté dans docker compose) et page `/lecon/recette-NN` (`lessonSource` dans `web/src/lib/lesson/examples.ts`).
  - Scénario d'essai `docs/recette/scenarios/01-equation.json` (3x + 5 = 20 en balance : sacs de x billes, billes qui quittent les deux plateaux, 3 questions dont la vérification) écrit avec le seul prompt : valide du premier coup avec 4 corrections automatiques, ce qui a corrigé le prompt (couleurs de texte trop claires dans la palette, hauteur de l'encadré « À toi » chiffrée, pas de `$x$` pour une lettre seule) ; maintenant 0 erreur, 0 correction.
  - Coupure des lignes : la ponctuation haute après une espace (« x ? ») ne commence plus une ligne, « « » ne la finit plus (`metrics.glue`, utilisé par le validateur et la mise en page résolue).
  - Tests : 285 pytest (13 nouveaux, `tests/test_prompt_recette.py`), 181 Vitest (1 nouveau) ; Playwright local : `recette.spec.ts` 2/2, `lecon-cone.spec.ts` 4/4, `comparaison.spec.ts` 3/3.

- **S07b — Corrections après la recette** :
  - Écran de leçon : rien ne recouvre plus le corps du tableau. Barre de réponse ouverte → le tableau se réduit (16:9, en haut, centré) et la barre passe **sous** lui (téléphone : au-dessus des commandes) ; hauteur de la barre mesurée (`--bar-h`). Sous-titre toujours dans sa bande (828–900), **caché pendant une pause**. Hors question, une croix ferme la barre jusqu'à la reprise. `window.__player.speed()` pour les tests.
  - Tableau : cercles lisses à toute taille (le trait fait main rééchantillonnait tous les 12 px : 8 côtés pour un rayon de 15) ; LaTeX dans `xlabel` / `ylabel` (rendu comme une ligne de texte, mesuré pareil par le validateur, liste blanche contrôlée) ; titre d'une fiche repliée réduit (jusqu'à 19 px) ou coupé au mot avec « … » (`fitTitle`) ; surlignage d'un texte ou d'une liste ligne par ligne, calé sur les lignes écrites.
  - Validateur : une correction « autre zone » ne place jamais un texte au-dessus des lignes écrites avant lui dans sa zone ; sinon l'erreur revient avec une suggestion (« use zone `x` (free from y=…) » seulement si la zone est libre de tout dessin, sinon effacer les éléments nommés, une zone sous la dernière ligne ou un nouveau tableau). Erreur de schéma d'un moteur rapportée sur son champ (`…el.gap: Input should be greater than or equal to 30`) au lieu de « no engine 'x' drawn before » (`EngineInvalid`, toutes les erreurs du moteur). Messages : boîte d'un moteur ou d'un `use` (`` `pont` box (x=…, y=…, w=…, h=…) ``) dans les chevauchements et débordements ; chaque correction dit `champ: avant -> après`, la nouvelle boîte et le problème d'origine (`was: …`).
  - LaTeX : `\top` et `\odot` acceptés (calibrés avec MathJax, `math_boxes.json`). Index du prompt : parenthèse en trop de `_origin` corrigée (`origine = haut`), régénéré.
  - Recette : captures barre fermée (sauf pendant une question). Corrections automatiques des 16 scénarios : **37 avant, 33 après** ; **13/16 valides** (03, 10, 14 : voir plus haut).
  - Tests : 289 pytest (4 nouveaux), 183 Vitest (2 nouveaux) ; Playwright local : `lecon-cone` 4/4 (barre sous le tableau, ordinateur et téléphone), `lecon-exemples` 10/10, `comparaison` 3/3, `recette` 06, 07, 08, 13.

- **S07c — Finitions du lecteur après la recette r3** :
  - Coupure des lignes (`metrics.glue`, utilisée par le validateur et par la mise en page résolue que le lecteur dessine telle quelle) : une unité ou un symbole qui suit un nombre ou une valeur vivante (« 20 € », « 1,1 g/L », « 5 V », « 25 °C », « {{h}} ft ») et un groupe de milliers (« 1 000 ») ne passent plus seuls à la ligne. Unités : liste des réponses sortie dans `api/app/scenario/units.py` (partagée avec `answers.py`).
  - Formules en **MathJax 4 + police MathJax-Fira** (ronde, sans empattements ; décision du bloc C) : `@mathjax/src` et `@mathjax/mathjax-fira-font` 4.1.3 remplacent `mathjax-full` 3 ; plages de glyphes incluses et marquées chargées (conversion synchrone) ; coupure automatique des formules en ligne désactivée. Estimation `tex.py` refaite avec les métriques Fira (relevées par `web/scripts/fira-metrics.mjs`) : tailles des délimiteurs (1,32 / 1,648 / 1,976 / 2,304 / 2,632 em), plus de débord ×1,5 des barres agrandies (avec Fira, encre = boîte) ; `math_boxes.json` remesuré : estimation entre **1,02 et 1,27** × la vraie boîte (exigé : 1 à 1,4).
  - Surlignage d'une formule : bande à la taille du SVG réel (et non de la boîte estimée) ; texte, liste et cellule avaient déjà une bande par ligne ajustée à l'encre (S07b).
  - Carte « À toi » de la dernière étape retirée à la fin de la leçon (`stateAt(..., ended)`), comme le rejeu du validateur. Fiche collée repliée dès la fin du temps qui la dessine (pause de fin d'étape, fin de leçon, captures) ; captures de fin d'étape prises à la fin exacte du temps (`__player.seekEnd`).
  - Validateur : une superposition **déclarée** entre un texte et un dessin ne laisse plus un trait traverser le texte (le trait est comparé à l'emplacement des lettres : boîte sans marge ni interligne, coins coupés ; un remplissage ou un contour proche reste permis). « J(w) » posé sur sa courbe (09 r3) est maintenant refusé, avec un message qui explique pourquoi. Suggestion « or widen its engine » réservée aux textes de moteurs.
  - Test de taille du prompt : limite relevée à **10 500 jetons** hors exemples.
  - Recette sans captures : **avant 16/16 valides, 16 corrections automatiques ; après 14/16 valides, 16 corrections** (mêmes corrections). Les polices et la coupure n'ont rien changé ; les 2 invalides viennent de la nouvelle règle des superpositions déclarées.
  - Tests : 298 pytest (2 nouveaux + 5 cas paramétrés de coupure), 184 Vitest (1 nouveau) ; Playwright local, un fichier à la fois : `comparaison` 3/3 (aucun écart de boîte avec Fira), `lecon-exemples` 10/10 (fin de leçon sans carte « À toi » ni fiche dépliée), `lecon-cone` 4/4, `animation` 7/7, `recette` (12) 2/2.

- **S07d — Chiffre « 1 » lisible et surlignage par étape** :
  - Chiffres : le « 1 » de Shadows Into Light Two et de Kalam se lisait « l ». Leurs chiffres sont maintenant dessinés avec **Handlee** (à 90 %, trait fin comme Shadows) et **Patrick Hand** (même graisse que Kalam, réduite aux chiffres : 12 Ko), polices OFL dont le 1 a un nez ; seconde `@font-face` de même famille limitée à `U+0030-0039` (`fonts.css`), chargée par `loadFonts()`. Caveat (1 avec nez) et Lexend inchangées. Le validateur mesure aussi ces glyphes (`DIGIT_FONT_FILES`, `metrics.py`) : tous plus étroits que la largeur maximale déjà retenue, la mesure ne change pas.
  - **Surlignage effacé à la fin de son étape** (question et solution comprises) : lecteur (`endStep` de `state.ts`, au passage à l'étape suivante ou en fin de leçon, jamais au milieu d'un mouvement), rejeu du validateur (`Frame.highlights` de `timeline.py`, bande retirée aussi quand son élément est effacé), phrase du § 5 de `PROMPT_SCENARIO.md` et tableau des actions de `SCENARIO.md` (index inchangé).
  - Rendu : une `line` en pointillés ou posée sur un repère (tangente de 06, asymptotes) est tracée droite, sans tremblé ; un aplat sur un repère (`polygon` avec `on` et `fill`) passe sous les droites et courbes de ce repère (segment d'« Offre + taxe » qui transparaissait à travers le rectangle État, 14). Cassure de la courbe de glycémie (16) : pas un défaut du lecteur (échantillonnage correct), la fonction du scénario a un angle en t = 4,5 (voir « Reste de S07d »).
  - Recette sans captures : **16/16 valides, 16 corrections automatiques avant et après** (rapports identiques).
  - Tests : 302 pytest (4 nouveaux), 187 Vitest (3 nouveaux) ; Playwright local, un fichier à la fois : `chiffres` 1/1 (nouveau, capture `e2e/captures/chiffres.png`), `lecon-cone` 4/4, `lecteur` 25/25, `moteurs` 2/2, `recette` (06, 14) 3/3.

- **S08 — Génération par API (sans dépense)** (mode d'emploi : `docs/GENERATION.md`) :
  - Adaptateurs dans `api/app/providers/`, tous derrière `CallLimiter` : **Anthropic** (SDK officiel `anthropic` 2.14, prompt système en cache, 2e point de cache sur le dernier tour du modèle pendant les reprises, `output_config.effort`, refus → erreur), **Gemini** (REST `streamGenerateContent?alt=sse`, `thinkingConfig.thinkingLevel`, parties « pensée » ignorées), **OpenRouter** (Mistral Large 4 `mistralai/mistral-large-4-0`, `provider.data_collection = deny`, `zdr = true`, fournisseur Mistral seul ; route UE par `OPENROUTER_BASE_URL`, offre Business), **simulé** (`--simule`, `LLM_PROVIDER=simule`). Chaque réponse rend texte, jetons (entrée, cache lu, cache écrit, sortie, réflexion), délai avant le 1er jeton, durée. **Une seule nouvelle tentative** sur délai dépassé avant le 1er morceau (`LLM_FIRST_CHUNK_TIMEOUT_S`) ; 429/5xx comme avant.
  - **Registre des modèles** `api/config/modeles.toml` : haiku (`claude-haiku-5-5`, effort bas), sonnet, opus, gemini-flash (`gemini-3.8-flash`, LOW : MINIMAL refusé par ce modèle), gemini-flash-lite (`gemini-3.1-flash-lite`, MINIMAL), mistral-large ; prix relevés le 30/11/2026 sur les pages officielles (source dans le fichier) ; cascade `cascade` = haiku → sonnet. Rôles `ROLE_SCENARIO`, `ROLE_ESCALADE`, `ROLE_ECHANGES`, `CASCADE_MODE` (`reprises` | `premiere_erreur` | `non`), `MAX_REPRISES`.
  - **Limiteur** (`limits.py`) : file à priorités (`PriorityGate` : échanges > leçon regardée > voix > bibliothèque, place dans la file signalée), fenêtre par minute (requêtes, jetons d'entrée et de sortie ; Anthropic 4 000 / 2 M / 400 k × `ANTHROPIC_SHARE` = 0,5), estimation réservée puis remplacée par l'usage réel. Une génération active par élève (`GENERATIONS_PER_STUDENT`, 409 sinon).
  - **Boucle** `api/app/generation/` : premier jet → extraction du JSON → validation complète → reprises ciblées (gabarit de `PROMPT_REPRISE.md`, étapes fautives ou en-tête, fusion par `id`) → cascade (motif noté) → étape retirée si rien n'en dépend, sinon arrêt propre à l'étape précédente (« partielle »). Les scénarios enregistrés restent au format écrit par le modèle (les corrections sont refaites à chaque validation) ; la version corrigée n'est renvoyée que dans la conversation de reprise.
  - **Génération progressive** : `POST /generation/lecon` (SSE : `wait`, `header`, `step`, `plan`, `end`) ; chaque étape validée seule dès qu'elle est complète, reprise d'une seule étape pendant que la suite s'écrit.
  - **Journal des appels** : table `llm_calls` (migration Alembic `0001`), un enregistrement par appel (leçon, rôle, modèle, essai, jetons, coût, délais, issue, motif d'escalade) ; en CLI, `journal.jsonl`. Coût par leçon et par minute (durée estimée sans voix).
  - **CLI** : `generer`, `comparer` (un dossier par modèle `NN-<nom>.json`, `etat.json`, `RAPPORT.md`, `SYNTHESE.md` ; garde-fou de budget avant chaque appel ; reprise sans refaire), `rapport --dossier`, `ping`. `scripts/recette.ps1 -Dossier <dossier>` : l'API sert ce dossier, captures dans `web/e2e/captures/<nom>` (`RECETTE_CAPTURES`).
  - **Ping des clés (30/11/2026)** : Anthropic ok (0,000004 $), Gemini ok (0,000003 $), OpenRouter ok (0,000126 $). Aucun autre appel réel.
  - Dépendances : `anthropic`, `httpx2` (client HTTP du SDK, réutilisé pour Gemini et OpenRouter), `greenlet` (SQLAlchemy asynchrone, manquait), `aiosqlite` (tests).
  - Tests : **359 pytest** (57 nouveaux : adaptateurs, file, limites, boucle, progressive, journal, budget, comparaison, route SSE, CLI) ; `comparer --simule` et `generer --simule` vérifiés de bout en bout.

- **S08c — Duo architecte / exécutant (sans dépense)** (mode d'emploi : `docs/GENERATION.md`, « Mode duo ») :
  - `api/app/generation/plan.py` : découpage du plan de scène **en flux** (`PlanSplitter` : sections `# EN-TÊTE`, `# ÉTAPE n`, `# ÉTAT FINAL`, prises quand le titre suivant commence, lignes entières seulement, blocs de code ignorés, étapes numérotées dans leur ordre d'arrivée, titre / `kind` / durée lus dans le titre) ; `plan_of()` fait un plan depuis un scénario (architecte simulé).
  - `api/app/generation/duo.py` (`DuoGenerator`, mêmes événements SSE que S08 : `header`, `step`, `plan`, `end`) : architecte en streaming (prompt `PROMPT_SCENARIO.md` + `PROMPT_PLAN.md`), exécutant (`PROMPT_SCENARIO.md` + `PROMPT_EXECUTANT.md`), les deux prompts en cache. **Stratégie `etapes` gardée** : en-tête + étape 1 dès que la section « ÉTAPE 1 » est complète, puis un appel par étape dans la même conversation (contexte en cache) ; la dernière étape attend « ÉTAT FINAL ». Stratégie `bloc` aussi disponible. Le code tient `header.plan` (une entrée par section, ids `s<n>` imposés) et l'étend pendant que le plan arrive. Reprises côté exécutant (2, avec le plan de l'étape), puis **escalade** de l'étape à l'architecte (motif noté), puis étape retirée / arrêt comme en S08. `run()` : leçon entière + validation complète, coûts par rôle, délais (plan prêt pour l'étape 1, plan entier, 1re étape à l'écran).
  - Registre : section `[duos.*]` (`duo` = sonnet + haiku, `duo-opus` = opus-bas + haiku), utilisable comme un modèle dans `comparer` et `generer`. Réglages `GENERATION_MODE` (`simple` | `cascade` | `duo`, défaut `cascade` = comportement de S08), `ROLE_ARCHITECTE`, `ROLE_EXECUTANT`, `DUO_STRATEGIE` ; la route `/generation/lecon` choisit le générateur selon le mode.
  - Journal : rôles `architecte`, `executant`, `escalade` ; `comparer` garde `NN-<nom>.plan.md`, sépare le coût architecte / exécutant (`etat.json`, `RAPPORT.md`) et note les délais.
  - Simulateur : architecte (plan tiré du scénario de recette) et exécutant (en-tête + étape n, scénario entier) reconnus par leur prompt système ; rythme simulé calé sur des échéances (les `sleep` courts de Windows, ~15 ms, faussaient la vitesse).
  - **Mesure simulée des stratégies** (énoncés 01, 04, 09, 12 ; architecte 40 s de réflexion + 22 s de plan, exécutant 400 jetons/s) : 1re étape à l'écran **56–62 s en `etapes` contre 69–88 s en `bloc`** (13 à 25 s plus tôt) ; écriture totale plus longue en `etapes` (120–265 s contre 81–102 s) mais chaque étape arrive plus vite qu'elle ne se regarde.
  - Prompts `PROMPT_PLAN.md` et `PROMPT_EXECUTANT.md` chargés tels quels (aucune coquille bloquante) ; test de taille (ajouts < 1 500 et < 600 jetons ; ≈ 1 170 et ≈ 400 estimés, prompt du scénario ≈ 14 000 avec ses exemples).
  - Ping (01/12/2026) : Anthropic, Gemini, OpenRouter ok (≈ 0,00016 $). Aucun autre appel réel.
  - Tests : **380 pytest** (21 nouveaux, `tests/test_duo.py`).

- **S08d — Format « cahier » (API)** (mode d'emploi : `docs/SCENARIO.md`, « Mode cahier ») :
  - En-tête `"layout": "cahier"` (défaut `"pages"` : les anciens scénarios ne changent pas). Modèle (`models.py`) : élément `figure` (`w`, `h`, `with`, `large`, `items`), `in` sur tout élément (alias Python `in_`), `at` facultatif pour les textes et l'encadré « À toi », actions `section` et `strike`.
  - Rangement (`layout.py`, `CahierFlow`) : colonne texte 24 + 920, colonne figures 976 + 600, pleine largeur 24 + 1552 ; 16 px entre blocs, 32 au-dessus d'une section ; figure alignée en haut sur son texte (`with`), sinon sur le dernier texte, jamais au-dessus de la figure précédente ; figure large et section sous tout ce qui est écrit ; effacer ne fait rien remonter.
  - Figures « aplaties » avant l'expansion des moteurs (`engines.flatten_figures`) : cadre vide puis un `draw` (fondu) par élément avec `in` ; les pièces des moteurs et les groupes des `use` gardent `in`.
  - Validation (`check.py`, `validate.py`) : refus clairs (figure trop grande, `large` + `with`, `board`, zones, dessin hors figure, `in` inconnu ou pas une figure, `center` hors figure, repère dans une autre figure, `strike` sur un dessin ; `figure`/`in`/`section`/`strike`/texte sans `at` en mode pages) ; géométrie limitée à l'intérieur des figures (encre calculée dans le repère local puis décalée ; `out_of_figure` en coordonnées locales), aux textes `near` et à la largeur de colonne (`column`) ; corrections : figure agrandie dans sa borne, bloc trop large écrit une taille plus petite.
  - Lecteur (`resolve.py`, sortie de `/scenario/preparer`) : `cahier.height`, `columns`, `camera` (par temps : `focus` = dernier bloc écrit, barré, surligné ou pointé + sa figure ; `view` = fenêtre 1600 × 900 au-dessus du sous-titre) ; figures (`kind: "figure"`, `box`), `block: "text" | "section"`, `in`.
  - Exemple `api/app/scenario/exemples/cone-cahier.json` (7 étapes, 2 figures, 5 sections, un `strike`) valide sans correction, entier et étape par étape. Index du prompt : liste des actions ajoutée (`section`, `strike`), `figure` et `in` dans les éléments.
  - Schéma JSON et types TS régénérés (`tsc` sans erreur ; le lecteur actuel lit toujours les scénarios en pages). Les 16 scénarios de la recette : mêmes résultats qu'avant (tous valides, mêmes corrections).
  - Tests : **52 nouveaux** (`tests/test_cahier.py`) ; tests de la recette passés de 16 à 18 énoncés (17 et 18 ajoutés sur `main` sans eux).

- **S08e — Lecteur « cahier »** (mode d'emploi : `docs/LECTEUR.md`, « Lecteur cahier » ; règles de la caméra : `docs/SCENARIO.md`, « Mode cahier ») :
  - API : `cahier.blocks` (`id`, `kind`, boîte entière de chaque bloc) ; caméra : vue gardée si elle montre déjà le bloc, ce qui est écrit passe avant ce qui est pointé / surligné / animé, zoom (≤ 1,3, `"zoom": true`) sur une figure seulement regardée ou animée, retour à la dernière vue pleine largeur ; sur `cone-cahier` la vue ne remonte plus (avant : 2 remontées, 346 et 544 px, dont une de 1 400 px pour un `point` pendant qu'un titre s'écrivait). Fiches collées rangées dans la colonne figures (560 de large, alignées sur le texte en cours, jamais repliées ; `note_size` si > 560 de haut). Index du prompt en pages sans `in`. Rythme : figure = une seule apparition (poids 0,5), section comme un texte, `strike` 0,5 (`clock.beat_weights` = `timing.beatWeights`).
  - Lecteur : `camera.ts` (vue de chaque temps, déplacement doux 0,55–1,4 s, défilement libre, « Suivez-moi », zone rendue ± un écran) ; `Board` : figures décalées de leur boîte, sections, barré au feutre, fiches posées, cadre de bloc au survol / toucher (place de la barre d'actions S13 réservée), place réservée d'une figure en attente.
  - Écran : plan dans la barre du haut (liste déroulante, « ✓ titre » 3 s à chaque étape cochée), carte « Leçon en pause — Prêt à reprendre ? » (`griboard.reprise.<leçon>`), « Je ne sais pas » sous les QCM, pastille « Visualisation… », « Je le dessine pour toi… » ; état `loading` du lecteur (`ready` = temps générés) ; retards simulés `?retard=temps:N:ms` / `figure:<id>:ms`.
  - `/lecon/cone-cahier` jouable ; `recette.spec.ts` : en cahier, captures après la fin du mouvement + `recette-NN-plein.png`.
  - Tests : 439 pytest (7 nouveaux), 201 Vitest (12 nouveaux, `cahier.test.ts`), Playwright `lecon-cahier.spec.ts` 7/7 ; `lecon-cone`, `lecon-pont`, `lecon-exemples` (cone-cahier compris), `lecteur` verts.

- **S08f — Caméra vivante et figure qui suit** (règles : `docs/SCENARIO.md`, « Mode cahier » ; lecteur : `docs/LECTEUR.md`, « Lecteur cahier ») :
  - API, rangement temps par temps (`validate._place_cahier`, `follow.py`, `CahierFlow.glide`) : figures **concernées** par un temps (dessin `in` ou étiquette, `animate` / `clock` d'une variable qu'elles utilisent, directement ou par un `def`, `point` / `highlight`, texte `with`, texte dont une valeur `{{…}}` utilise leurs variables ; une figure effacée ne l'est plus) ; une figure concernée **glisse** vers le bas, alignée en haut sur le bloc écrit à ce temps, seulement si elle est plus haut que lui et que les deux ne tiennent pas dans une vue (780 px) ; jamais vers le haut ; empilées dans l'ordre de création ; jamais sur une autre figure ; une nouvelle figure sous la plus basse ; `large` sous le bloc écrit. Contrôle géométrique inchangé (repère local), rien ne change pour le modèle.
  - Sortie : figure `box` (départ), `glides: [{step, beat, y}]`, `final` ; `cahier.blocks` à la place finale ; hauteur du cahier avec les glissements. Caméra par temps : `focus` = bloc écrit + figures concernées, **vue d'ensemble** dézoomée jusqu'à 0,7 (priorité au bloc écrit au-delà), **zoom avant** jusqu'à 1,4 sur une figure seule (animée, pointée, dessinée dedans sans bloc écrit), `overview` (recul 0,9 à 0,7) au dernier temps de chaque section, `block` et `figures` (pour les tests). Une vue qui montre déjà tout est gardée.
  - `cone-cahier` : le cône descend sous le graphe quand l'horloge tourne (section 2), puis le cône et le graphe rejoignent la conclusion (la valeur qui change et le cône sur la même vue, dézoom 0,73) ; 5 reculs de fin de section ; aucun zoom avant sur cette leçon (chaque animation de `t` touche les deux figures).
  - Lecteur : `cameraShots` / `cameraAt` / `placeOf` (`camera.ts`) : le mouvement du temps suivant et ses glissements partent dans la pause de fin du temps en cours (0,6 s, jamais avant la fin de ses actions ; dates inchangées) ; recul de fin de section pendant les 1,5 dernières secondes du dernier temps ; mouvements 0,6 à 1,2 s. Figures : une transition CSS du groupe (dessins et étiquettes, `figureDy` dans `Board`), crayon, rendu limité, place réservée et cadre au survol à la place du moment.
  - Tests : **457 pytest** (18 nouveaux, `tests/test_follow.py` ; test caméra S08e réécrit), **204 Vitest** (3 nouveaux), Playwright `lecon-cahier` 8/8 (nouveau : chaque temps joué de `cone-cahier`, bloc écrit et figures concernées dans la vue, boîtes réelles du DOM), `lecon-cone` 4/4, `lecon-exemples` 12/12. Captures `web/e2e/captures/suit-debut`, `suit-animation`, `suit-conclusion`, `suit-fin-section.png`.

- **S08f2 — Caméra « comme un prof » et figures fixes** (règles : `docs/SCENARIO.md`, « Mode cahier » ; lecteur : `docs/LECTEUR.md`, « Lecteur cahier ») :
  - API : les figures **ne bougent plus** quand on les pointe, les anime, dessine dedans ou écrit un texte qui en parle ; seule l'**évolution simultanée** (une figure animée pendant qu'un texte visible change avec elle — valeur `{{…}}` de la variable animée — ou qu'un texte s'écrit) les amène à côté du texte (`follow.Concern.evolve` / `changing`, `CahierFlow.follow`) : rien si tout tient déjà dans une vue, sinon glissement empilé (S08f), sinon **rangée** pleine largeur sous le bloc en cours, côte à côte dans l'ordre de création, réduite d'un même facteur (≥ 0,75, `ROW_SCALE_MIN` ; trop large même à 0,75 : passage à la ligne). Une figure de rangée qui glisse ensuite dans la colonne reprend l'échelle 1.
  - Sortie : `glides: [{step, beat, x, y, scale}]`, `final`, `scale` ; `cahier.blocks` à la place finale (réduite). Caméra par temps : écrire → le bloc, sa figure et les figures qui évoluent avec lui (`figures`), les autres figures concernées si tout tient (≥ 0,7), sinon `look` (la figure d'abord) ; ne rien écrire → vue de la figure regardée (zoom avant ≤ 1,4 si seule) puis retour au texte au temps qui écrit ; **un temps d'avance** (figures du temps suivant de la même suite montrées si zoom ≥ 0,7).
  - `cone-cahier` (valide sans correction) : le cône reste en section 1 jusqu'à « Regarde bien » ; là, l'horloge fait changer `h = …` : cône et graphe côte à côte sous le texte (échelle 1, vue à zoom 1) ; à la conclusion, même rangée sous `dh/dt ≈ …`. « Ouvrons le robinet » : cône entier et `h = …` dans la vue.
  - Lecteur : figure déplacée et réduite par une seule transition CSS (`translate(…) scale(…)`, origine 0 0) du groupe, dessins et étiquettes, rien de redessiné (`figureMoves`, `movedBox`, `moveOffset`) ; `look` tenu jusqu'à ce que la caméra doive redescendre pour être sur le texte quand il commence (sinon montré à la fin du temps d'avant, `LOOK_LEAD` 1,5 s) ; « Suivez-moi » seulement après un geste (molette, doigt qui glisse vraiment d'au moins 10 px, barre, Page↑/Page↓ ajoutés) ; départ : premier bloc dans la vue.
  - Cause probable de l'écran vide et du « Suivez-moi » de la vidéo : non reproduite ici (la caméra est sur le premier bloc dès le départ, test ajouté) ; seul chemin trouvé sans vrai geste : un `pointerup` au doigt perdu (bouton de départ qui disparaît), maintenant sans effet.
  - Tests : **465 pytest** (`tests/test_follow.py` réécrit : 26 tests), **206 Vitest** (déplacement réduit, `look` ×2), Playwright `lecon-cahier` 9/9 (chaque temps : figure regardée ou bloc + figures qui évoluent **entiers** dans la vue, pas de « Suivez-moi » ; départ), `lecon-exemples` 12/12, `lecon-cone` 4/4. Captures `web/e2e/captures/prof-depart`, `prof-robinet`, `prof-regarde`, `prof-conclusion.png` regardées.

- **S08g — Style du cahier et mise en valeur** (format : `docs/SCENARIO.md`, « Gras et mises en valeur » ; lecteur : `docs/LECTEUR.md`, « Style du cahier et mises en valeur ») :
  - API : `bold` sur `text`, `list`, `section` (titres en gras par défaut), `**…**` dans un texte ; mesure du gras (graisse 700 de Caveat et Lexend, gras simulé +4 % pour Shadows et Kalam, `metrics.BOLD_FAKE`) ; lignes résolues où chaque mot ferme son gras.
  - Actions `circle`, `underline`, `mark`, `box`, `tick` (`models.Mark`, `marks.py`) : élément, `moteur.partie` (pièces réunies, champ `pieces` posé par le code) ou morceau de texte / d'item (`text`, `nth`) ; refus clairs (cible inconnue ou effacée, morceau introuvable, `nth` trop grand, morceau qui coupe une formule ou une valeur, `box` sur un dessin ou avec `text`, `text` sur un dessin) ; erreur `mark` si elle sort de sa figure ou de sa colonne (12 px de tolérance), jamais comptée comme chevauchement. Sortie `layout.marks` (pièces par ligne, `spans`, `in`). Poids : 0,6 / 0,5 / 0,6 / 0,7 / 0,3. La caméra et `follow` traitent une mise en valeur comme `highlight`. Index du prompt : `circle|underline|mark|box|tick {id, text?, nth?, color?}`, `bold?`.
  - Lecteur : tableau toujours #FAFAF7 en leçon (réglage « Tableau sombre »), interface selon l'appareil ; Caveat par défaut (ancien défaut migré, `SETTINGS_VERSION` 2) ; encre #2B2B2B ; gras 700 ou simulé étiré (`textLength`) ; `marks.ts` : ellipse qui ne se referme pas, soulignement penché, fluo sous le texte, encadré, coche, tracés à la vitesse de la voix, gardés jusqu'à l'effacement de la cible ; morceaux remesurés avec la police choisie.
  - Caméra (suite de S08f) : 60 px gardés au-dessus du bloc écrit quand il tient avec eux (`VIEW_TOP_ROOM`), comptés dans le zoom d'une vue d'ensemble ; la règle « animation texte + figures = vue d'ensemble » ne change pas.
  - `cone-cahier` : gras (« conique », « Cherché »), dh/dt entouré, « elle diminue » au fluo, r/h souligné, ✓ après la solution, résultat encadré ; valide sans correction.
  - Tests : **491 pytest** (26 nouveaux, `tests/test_marks.py`), **218 Vitest** (12 nouveaux, `marks.test.ts`), Playwright `lecon-cahier` 10/10, `lecon-cone` 4/4, `lecon-exemples` 12/12, `lecteur` 25/25. Captures `web/e2e/captures/style-entoure`, `style-fluo`, `style-encadre`, `cahier-plein.png` regardées.

- **S08h — Prompt v5 en service, génération en direct, rapport en cahier** :
  - Prompt : `docs/PROMPT_SCENARIO.md` = v5 (cahier, ≈ 9 075 jetons sans les exemples, ≈ 14 680 avec) ; v4 archivé (`docs/archives/PROMPT_SCENARIO_v4_pages.md`) ; exemples annexés `reservoir` et `probas-cahier` (`api/app/scenario/exemples/`, `PROMPT_EXAMPLES`), valides sans correction ; calculs refaits (h = ∛(6t/π), dh/dt = 0,5/π ≈ 0,159 m/min ; 0,09 / 0,18 = 50 %) : aucune erreur. Jouables sur `/lecon/reservoir` et `/lecon/probas-cahier`. Gabarit de reprise v2 (`docs/PROMPT_REPRISE.md` et `REPAIR_RULES`) : plus de zones ; agrandir la figure, couper une formule trop large.
  - Génération en direct : `/lecon/nouvelle?enonce=…&mode=exercise|notion|exam&niveau=…&arrets=guide|explique` lit le flux SSE de `POST /generation/lecon` (`web/src/lib/lesson/live.ts`, `app/lecon/nouvelle/LiveLoader.tsx`) ; chaque étape reçue est préparée par `POST /scenario/preparer?partiel=1` (leçon partielle : étapes du plan pas encore écrites non comptées comme erreur) et jouée ; le lecteur attend sur « Visualisation… » à la fin de ce qui est reçu (`advance` : `ready` ≥ longueur → `gen`), finit après la dernière étape quand le flux est terminé ; attente « Le tuteur prépare ta leçon… (place N) », message d'échec ; pas de reprise (pause) pour une leçon en direct ; « Étape N sur M » compté sur le plan. `?retard=` reste pour les tests.
  - Rangement (bug trouvé sur `reservoir`) : une figure `large` qui glisse (évolution simultanée) passe sous **tout** le texte déjà écrit (avant : alignée sous le texte qui change, elle couvrait le texte écrit dessous) ; test générique « aucun bloc de texte sous une figure, à aucune de ses places » sur les 3 exemples cahier.
  - Comparaison : le modèle simulé répond en cahier avec le prompt v5 (scénario de recette s'il est en cahier, sinon `probas-cahier` pour une notion, `reservoir` sinon) ; `--enonces tous` = les 18 énoncés ; `SYNTHESE.md` : colonnes **Leçon moy. (min)** et **$ / min de leçon**, et garde les modèles des passes précédentes du même dossier ; rapport de recette : capture `plein` attendue et liée pour un scénario cahier.
  - Tests : **502 pytest** (`tests/test_live.py` : 8 ; prompt v5 : 4), **230 Vitest** (`live.test.ts` 7, `cahier.test.ts` +1), Playwright `lecon-nouvelle` 3/3 (flux simulé dans le navigateur), `lecon-cahier` 10/10 (2 échecs intermittents au démarrage à froid, verts en relance), `lecon-exemples` 16/16 ; `comparer --simule` (haiku 18 + sonnet 8, dossier temporaire) et `recette.ps1 -Dossier` (2 leçons cahier, 4 captures chacune) vérifiés ; 16 scénarios en pages toujours valides.

## Reste de S08h
- « Je le dessine pour toi… » : le flux envoie des étapes entières, jamais une figure à part ; l'attente d'une figure reste simulée (`?retard=figure:…`).
- Leçon partielle : une figure qui glissera plus tard est rangée à sa place du moment ; quand l'étape qui la fait glisser arrive, la mise en page est refaite (même position pour tout ce qui est déjà joué, vérifié pour les blocs de texte).
- Fin `partiel` / `echec` au milieu d'une leçon : elle s'arrête après la dernière étape reçue, sans message (le plan montre les étapes manquantes).
- Pas d'écran de saisie de l'énoncé : `/lecon/nouvelle` se lance par l'URL.
- Duo (architecte + exécutant) : pas adapté au v5 (le simulé y répond encore en pages ; `PROMPT_PLAN.md` / `PROMPT_EXECUTANT.md` non revus).
- Le validateur ne compare pas une figure qui glisse avec les blocs de texte (le test générique le fait sur les exemples) : à ajouter si une leçon générée le montre.

## Reste de S08g
- Les mises en valeur sont dessinées seulement quand leur cible est dans la zone rendue (vue ± un écran) : normal en lecture, mais une capture pleine hauteur ne les montre que si l'élève est passé par là.
- Le navigateur remesure les morceaux de texte avec la police choisie mais ne signale pas d'écart avec la boîte de l'API (`check.ts` ne compare que les textes).
- Coche au bout d'une ligne de la colonne : si la ligne fait presque toute la largeur, la coche sort de la colonne (erreur `mark`, pas de correction automatique).
- Une mise en valeur sur un dessin qui bouge ensuite (animation) reste où elle a été tracée.

## Reste de S08f2
- `look` jamais déclenché sur `cone-cahier` (tout tient à 0,7) : à juger sur des leçons générées avec le prompt v5 ; si le temps d'avant est court (< 4 s), la figure n'est montrée que brièvement.
- La première place d'une figure qui a bougé reste vide (section 2 de `cone-cahier` : la place du cône et du graphe), comme en S08f.
- « Ouvrons le robinet » : le titre « 1. Le réservoir » est coupé en haut (la vue montre le cône entier et `h = …`, le titre n'est pas concerné).
- La vidéo de départ (écran vide, « Suivez-moi ») n'a pas été reproduite : à revérifier sur l'appareil filmé.

## Reste de S08f
- Vue d'ensemble : quand le texte et ses figures remplissent presque toute la vue, le texte d'avant est coupé au bord (S08f2 : la conclusion de `cone-cahier` tient maintenant à zoom 1).
- Zoom avant jamais vu sur `cone-cahier` (les deux figures dépendent de `t`) ; à juger sur des leçons générées avec le prompt v5.
- Recul de fin de section sur une solution non montrée (réponse juste) : pas de recul pour cette section.
- En mode pas à pas, la vue et les figures du temps suivant arrivent déjà pendant l'attente de « Suivant » (même étape).
- Le test Playwright « chaque temps » ne vérifie que les temps joués (solutions vues) et suppose 16:9 (bande du sous-titre 72/900).

## Reste de S08e
- (S08h) Génération progressive branchée (`/lecon/nouvelle`) ; `pendingFigures` reste simulé.
- Plan et reprise seulement en cahier ; reprise gardée dans le navigateur (pas de compte).
- Zoom « animé » : une figure est zoomée quand un temps sans écriture anime une variable dont dépend un de ses dessins (recherche du nom dans l'élément) ; à juger sur d'autres leçons.
- Toucher : un glissement qui finit sur un bloc peut aussi y poser le cadre (pas de seuil de mouvement côté `Board`).
- Pastille « Visualisation… » en haut à droite (pas encore d'avatar).
- Fluidité du cahier sur un vrai téléphone non mesurée.

## Reste de S01
- **`docker compose up` pas vérifié** : Docker Desktop répondait « 500 Internal Server Error » à toute requête sur la machine de dev pendant la session. À vérifier par Redouane après redémarrage de Docker Desktop (http://localhost:3000 doit afficher « API : ok »). Le lancement sans Docker, lui, a été vérifié (page rendue dans Edge : « API : ok », titre « Griboard », favicon).

## Reste de S05b
- **Lancer `npm run e2e` en entier** : toujours pas relancé (machine à mémoire limitée ; seuls les fichiers des pages touchées l'ont été).
- Restes visuels traités en S06 (treillis, formule manuscrite, « moment sous le camion », cote h vivante, « vite… / …puis lent ») ; `M_max` du pont reste en MathJax (indice-mot).
- Pas encore fait : étiquette intégrée à `dimension` et à la flèche de force ; pendule, engrenage, vérin, fondation.

## Reste de S05c
- Arbres : étiquettes de branches placées par une règle simple (au-dessus / en dessous) ; un nœud à trois enfants ou plus peut demander un `gap` plus grand (le validateur le signale).
- Graphes : sommets sur un cercle seulement (pas de disposition par forces) ; arêtes qui se croisent possibles (contrôlées par le validateur).
- Pyramide tronquée (pas de pointe) ; frise : étiquettes d'événements au-dessus de leur point, pas de lignes de rappel vers l'axe.
- Symboles dans les nœuds et sur la frise : case fixe (64 × 84) à l'échelle 0,7, origine en bas au centre (pensée pour le bonhomme).
- Accessoires suivants (stéthoscope, mallette, drapeau, micro, cartable) et pictogrammes génériques : lot à fabriquer dans le chat.

## Reste de S06
- **Fluidité sur un vrai téléphone** : à mesurer par Redouane (marche à suivre dans `docs/LECTEUR.md`). En mode dev sur le PC : 54 à 60 images/s à 1×, 11 à 24 images/s avec le processeur ralenti 4× (mesure instable en mode dev : un passage du cône à 28 images/s, vert deux fois ensuite).
- Plein écran non testé automatiquement (le navigateur de test le refuse sans geste réel) ; écran « Tourne ton téléphone » testé par la taille d'écran, pas sur un vrai téléphone.
- Signalements et historique gardés seulement dans le navigateur (pas d'envoi, pas de compte) ; questions de l'élève : réponse d'attente.
- `npm run e2e` complet toujours pas relancé (mémoire limitée).

## Reste de S07
- **Recette** : 1re passe 4/16 (prompt v1) ; après reprises et prompt v2, 16/16 valides côté géométrie, contraste et LaTeX. Reste à vérifier sur le PC : les calculs (`checks`, réponses), puis les captures, puis la notation (moyenne ≥ 4/5, aucun faux calcul). Notes des rédacteurs : `docs/recette/AMBIGUITES.md`.
- Énoncé n° 2 (cône) très proche de l'exemple `cone` du prompt : sa note sera flattée.
- Taille en jetons **estimée** (3,2 caractères par jeton) : ≈ 8 800 hors exemples pour la v2 ; à mesurer en S08 avec `count_tokens`.
- Défauts du validateur et du lecteur relevés pendant la recette : **corrigés en S07b**.
- Pas traités (notés) : polices mélangées manuscrite / MathJax sur une ligne (unités « kN », « mL »), listes imbriquées, largeur inégale des boutons de choix ; trou laissé par un encadré de question effacé (le rangement ne tasse pas une zone).

## Reste de S07b
- **Scénarios 03, 10, 14 invalides** avec le validateur S07b : la correction qui les rendait valides plaçait un texte au-dessus des lignes précédentes (vérification au-dessus du calcul en 03, ∂L/∂W₁ en 10, bilan au-dessus des prémisses en 14). À régénérer dans le chat (14 n'était pas dans la liste des leçons faibles).
- Le prompt (v3, chat) peut maintenant autoriser `\top` et `\odot` (sa ligne « transposée `^{T}` (pas `\top`) » est devenue trop stricte) et citer les nouveaux messages (boîte d'un moteur, `free from y=…`).
- Téléphone en paysage : la barre du haut (visible à l'arrêt) couvre toujours le haut du tableau (zone du titre), comme en S06.
- `cli recette` réécrit `docs/recette/RAPPORT.md` sans les notes : le rapport r2 noté a été gardé tel quel (la recette r3 le remplacera).

## Reste de S07c
- **Scénarios 10 et 15 invalides** avec la règle des superpositions déclarées (à corriger dans le chat avant la recette r4, les scénarios étant hors périmètre de la session) :
  - 10, étape 8 : `dht` (« h ») et `dglow` (halo dont le rayon va de 4 à 32) : le contour du halo traverse la lettre pendant qu'il grandit. Piste : rayon de départ ≥ 22, ou halo sans contour (`width: 0`).
  - 15, étapes 5 et 8 : `ru_t` « Royaume-Uni » mesure 214,7 px (police la plus large) dans un cadre `ru` de 210 px ; `m_ru_t` pareil. Piste : cadre de 240 px ou texte en taille `s`.
- Symboles absents de Fira (`\top`, `\star`, `\setminus`, `\vdots`, `\ddots`, `\triangle`, `\checkmark`) : dessinés par MathJax avec une police de secours ; boîte estimée prudente (0,6 × 0,95 em). `\top` sert à la rétropropagation (10) : à regarder sur la capture r4.
- Poids de la page : la police Fira et ses plages (~2 Mo de JS non compressé) remplacent la police TeX de MathJax 3 ; pas mesuré finement. Piste si besoin : charger `math.ts` à la demande.
- Un surlignage sur un dessin (cercle, flèche, groupe : 10, 13, 15, 16) ne dessine rien (seuls texte, liste et formule sont surlignés).

## Reste de S07d
- **Courbe à angle vif (16)** : `max(t − 4.5, 0)·exp(…)` fait sauter la pente de −0,06 à −1,08 en t = 4,5 ; c'est le contenu. Piste pour le prompt (S08 ou recette suivante) : une courbe physiologique se raccorde en douceur (pas de `max(x − a, 0)` au démarrage d'une bosse, ou une forme `u²·exp(…)` dont la pente part de 0).
- Handlee a un nom réservé (RFN) : le fichier est servi **tel quel** (non réduit) ; Patrick Hand (sans RFN) est réduite aux chiffres.
- Au choix si besoin : Caveat garde ses chiffres (1 avec nez) ; Lexend aussi.

## Reste de S08
- Pas de reprise de l'en-tête seul en génération progressive (un en-tête invalide fait passer au modèle suivant) ; une reprise d'étape qui renverrait l'en-tête est ignorée (l'en-tête est déjà montré).
- Taille du prompt en vrais jetons (`count_tokens`) toujours pas mesurée (appel non autorisé en S08) : à lire dans le journal de S08b (`cache_write_tokens` du premier appel).
- Jetons de réflexion d'Anthropic comptés dans la sortie (l'API ne les sépare pas) ; Gemini et OpenRouter les séparent.
- Mistral sur OpenRouter : pas de prix de cache publié, cache compté au prix d'entrée (prudent). Route UE seulement avec l'offre Business d'OpenRouter.
- Le lecteur web ne consomme pas encore `/generation/lecon` (à brancher avec l'accueil et les crédits).
- `Report.full()` (endpoint de validation) sérialise avec `exclude_defaults` : un champ mis explicitement à sa valeur par défaut (ex. `x1: 0` d'une flèche) disparaît ; la boucle de génération ne s'en sert pas (scénarios bruts gardés), à revoir si le lecteur en dépend.

## Reste de S08c
- **Mesure payée du duo** (Redouane) : `comparer --modeles duo` puis `duo-opus` sur 01, 02, 04, 06, 09, 10, 12, 15 (commandes dans `docs/GENERATION.md`) ; coût estimé **≈ 0,8 $ pour `duo` et ≈ 1,1 $ pour `duo-opus`** (≈ 1,9 $ en tout, `--budget 3` par commande pour la marge des reprises et escalades). Estimation : plan de Sonnet moyen ≈ 0,09 $ (sa réflexion domine), Haiku ≈ 0,01 $ par leçon ; Opus bas ≈ 0,13 $ par plan.
- Le délai réel de 1er jeton d'Haiku par appel d'étape n'est pas connu (5 s supposées) : à lire dans le journal de la mesure ; si l'écart avec `bloc` est faible, `DUO_STRATEGIE=bloc` est un réglage.
- Pas de reprise de l'escalade elle-même (un seul essai de l'architecte par étape).
- `GENERATION_MODE` reste `cascade` par défaut : passer à `duo` après la notation.
- À vérifier (S08, hors périmètre) : les reprises de la génération progressive de S08 (`progressive.py`, `_repair_step`) appellent `complete()` sans streaming avec `max_tokens = 32000` ; le SDK Anthropic peut refuser une requête non streamée aussi longue. Le duo n'appelle qu'en streaming.

## Reste de S08d
- Un texte `near` placé hors des figures (à côté d'un bloc de texte) est contrôlé contre tout le reste ; pas d'autre usage prévu.
- La correction « couper un texte trop long » est faite en réduisant la taille du bloc (un `text` passe déjà à la ligne ; seule une formule peut dépasser la colonne).
- `test_duo.py::test_etapes_shows_the_first_step_sooner_than_bloc` (chronométrage simulé) échoue par moments sur la machine de dev, aussi sur `main` (intermittent) ; à rendre plus tolérant si la CI le voit.

## Prochaine session
- **La mesure, par Redouane** (commandes dans le résumé de S08h et ci-dessous), puis la **notation à l'aveugle** dans le chat (captures zippées), puis le choix du modèle et des prix.
  1. `cd api` ; `uv run python -m app.scenario.cli comparer --modeles haiku --enonces tous --budget 4 --sortie ..\docs\recette\comparaison-v5`
  2. `uv run python -m app.scenario.cli comparer --modeles sonnet --enonces 02,04,06,08,10,12,14,15 --budget 4 --sortie ..\docs\recette\comparaison-v5`
  3. aucune API sur le port 8000 ; `cd ..` ; `.\scripts\recette.ps1 -Dossier docs\recette\comparaison-v5\haiku` puis `-Dossier docs\recette\comparaison-v5\sonnet` ; zip de `web\e2e\captures\haiku` et `web\e2e\captures\sonnet`.
- Points d'accroche : `Segment.words` attend l'horodatage des mots de la voix (S11) ; la barre de réponse attend l'évaluation (S12) et les questions (S13) ; `cahier.blocks` et `data-block-bar` attendent les actions sur un élément (S13).

## Reste (voir `docs/PLAN.md`)
- Sessions S05b, S05c, puis S06 à S35 (blocs C à L), tous dans le premier prototype.
- Prévu dans le module fournisseurs, pas encore fait : limiteur partagé Redis (bloc L) ; point d'accroche : `CallLimiter._slot()` (file à priorités et limites par minute faites en S08, par processus).
- **Fluidité sur téléphone** à mesurer sur un vrai appareil (voir « Reste de S06 ») ; si elle manque : mettre à jour directement les attributs SVG des dessins liés (sans React) et mesurer sur toute la durée d'un mouvement plutôt que sur une demi-seconde.
- Lecteur : pas de contrôle navigateur des dessins (même géométrie des deux côtés ; le validateur contrôle leur trajectoire) ; Gribou (`point`) ignoré jusqu'en S14.
- Le validateur place un texte ancré avec les valeurs « statiques » (départ + `set`) ; le lecteur le déplace ensuite avec son ancre. Si un texte est dessiné pendant qu'une variable bouge, sa boîte prévue part de ces valeurs statiques (pas de cas dans les exemples).

## À décider
- **S08h** : écran de saisie de l'énoncé pour `/lecon/nouvelle` (aujourd'hui par l'URL) ; message quand une leçon en direct s'arrête avant la fin.
- **Style S08g, à juger à l'œil** sur `/lecon/cone-cahier` : encre **#2B2B2B** (`INK.light`) ; feutre des mises en valeur **#D2553F**, **3,2 px** (`MARK_INK`, `MARK_WIDTH`) ; ellipse 10 × 6 px autour de la cible ; fluo **#FFE14D** à **0,55** (`FLUO`) ; gras simulé de Shadows et Kalam (contour 3,5 %) ; Caveat par défaut.
- **Caméra S08f, à juger à l'œil** sur `/lecon/cone-cahier` : zoom avant au plus **1,4** (`VIEW_ZOOM_MAX`), dézoom au plus **0,7** (`VIEW_ZOOM_OUT`), recul de fin de section **0,9 à 0,7** pendant **1,5 s** (`SECTION_ZOOM`, `STEP_BACK`), anticipation **0,6 s** (`LEAD`), glissement **0,6 s** (`GLIDE_S`).
- Prompt v1 : exemples en annexe (`cone` + `probas`, ≈ 4 600 jetons) ; palette par rôle proposée (eau #1A77B2, inconnue #8E44AD, secondaire #5D6D7E…) ; « arrêts » `guide` = une question une étape sur deux au moins, `explique` = 2 à 4 questions.
- Recette : quel mode d'arrêts pour les énoncés « Mon exercice » (le n° 1 a été écrit en `explique`, 3 questions).
- Écran de leçon (S06) : volume et timbre du bruit de feutre ; taille du sous-titre (≈ 26 px sur 1600) ; durée de la rétraction (0,7 s) ; écran « Lancer la leçon » au départ ; la barre de réponse qui s'ouvre à chaque pause.
- Intensité du trait fait main (1 par défaut) et luminosité des remplissages sombres (0,62–0,80) : à juger sur `/dev/lecteur` et `/dev/symboles`.
- Cône : repère abaissé (h jusqu'à 8,5 ft, t ≤ 50 min) pour que la ligne de rappel soit horizontale ; cône plus jamais plein dans l'exemple.
- Animation `smooth` = *smoothstep* (3p² − 2p³) : à juger à l'œil sur `/dev/lecteur`.
- Nom de domaine (le nom est choisi : Griboard).
- Moteurs : inclinaison des titres (−0,8°) et papier ligné à juger sur `/dev/lecteur` ; palette des registres et des groupes (bleu, orange brûlé, vert, violet ; pastels pour les remplissages).
- Bonhomme « femme » : cheveux + robe triangulaire ; à valider (alternative : seulement les cheveux).

- S07b : la barre de réponse s'ouvre toujours à chaque pause (une croix la ferme) ; sur téléphone, réduire le tableau pour la barre lui fait perdre ≈ 25 % de sa hauteur : à juger sur un vrai appareil.
- Réécriture du scénario par la correction automatique : la suggestion « use zone `x` » ne vérifie pas l'ordre de lecture des autres zones (seulement celle d'où vient le texte).

- S07c : fiche collée repliée dès la fin du temps qui la dessine ; en mode pas à pas, elle se replie donc à l'arrêt de fin de temps (un clic la rouvre).
- S07c : le prompt (v4) peut citer la règle « une superposition déclarée ne laisse jamais un trait traverser un texte ».
- S07d : chiffres de Shadows en Handlee et de Kalam en Patrick Hand (capture `web/e2e/captures/chiffres.png`) : à juger à l'œil ; aplats d'un repère toujours sous ses courbes (règle proposée, sans exception dans les 16 scénarios).

- **S08b** : énoncés de la présélection (proposé : 01, 02, 04, 06, 09, 10, 12, 15 ; Opus sur 02, 06, 10, 15). Estimation (prompt ≈ 14 000 jetons en cache, sortie moyenne de la recette ≈ 5 000 jetons + 30 % de reprises, réflexion non comptée) : haiku 0,03 $, cascade ≈ 0,20 $ (25 % d'escalades), sonnet 0,57 $, opus (4 énoncés) 0,60 $, gemini-flash 0,21 $, gemini-flash-lite 0,08 $, mistral-large 0,19 $ : ≈ 1,9 $ ; prévoir 2 à 3 × pour la réflexion et le tokenizer Claude (≈ 4 à 6 $), puis les 16 énoncés pour les finalistes dans le reste des 15 $.
- Mode de cascade par défaut : `reprises` (Haiku a ses 2 reprises avant Sonnet) ou `premiere_erreur` (plus rapide pour l'élève, plus cher) : à trancher avec les chiffres de S08b.

- S08e : plan placé dans la barre du haut (et non sur le tableau) ; carte de reprise et plan seulement en cahier ; zoom 1,3 au plus ; vitesse de la caméra (0,55 à 1,4 s) : à juger à l'œil sur `/lecon/cone-cahier`.

## Tranché après S05 (voir `docs/DECISIONS.md`)
- Pendant une question, les mouvements s'arrêtent et reprennent après la réponse (gardé).
- Contraste, seuil de correction des couleurs, `header.consts`, `answer.expr`, tolérance des `check`, liste d'unités : validés après S03b.

## Maquettes
- Interface : canevas « Griboard — accueil » (https://claude.ai/artifact/KLUM7AmF4aEzgs5p1eEsS8), parcours retenu en 2e rangée.

## Règle pour le prompt v5 (S08f2)
- Des dessins qui **bougent ensemble** (même variable animée, à voir en même temps) vont dans **la même figure**, large si besoin (`"large": true`), plutôt que dans deux figures que le code devra ranger côte à côte et réduire.
- Une figure de la colonne fait **au plus ≈ 450 de haut** (560 permis, mais deux figures qui évoluent avec un texte tiennent alors mieux dans une vue).
- Le modèle ne s'occupe ni de la caméra ni des déplacements : les figures restent à leur place, la caméra va les voir ; seule une évolution simultanée les fait venir à côté du texte.
