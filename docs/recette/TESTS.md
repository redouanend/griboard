# Tests : mesures et tri (T2, 10/12/2026)

Mesures sur la machine des sessions cloud (Linux, **2 cœurs**, 7 Go ; d'autres sessions tournaient à côté), Chrome, build de production pour les e2e (`npm run build` puis `PW_PROD=1`). « Avant » = `main` au début de T2 ; « après » = branche `t2-tri-tests` (avec D2, R15 et R16 fusionnées dedans).

## Résumé avant / après

| | Avant | Après | Cible |
|---|---|---|---|
| pytest (nombre) | 2 276 + 3 sautés | 2 327 + 3 sautés (D2, R16 et R15 en ajoutent 54 ; T2 en retire 3) | — |
| pytest (durée, `pytest -q`) | **233 s** (3 min 53, un processus) | **63 s** (`-n auto`, 2 processus ici) ; 108 s en un seul processus (`-n 0`) | < 90 s |
| Vitest | 929 tests, 20 s | 940 tests, **15 à 17 s** | < 40 s |
| e2e (fichiers) | 64 fichiers, ≈ 35 min un par un | 64 fichiers (2 retirés ; `d2-saut` et `r15-voix-choix` ajoutés), ≈ 32 min pour `e2e:tout` | — |
| e2e jeu court (`npm run e2e`) | — (aucun e2e en CI) | 8 fichiers, 62 tests, **5 min 50** en série ; en CI : 2 morceaux en parallèle (≈ 3 min chacun) | — |
| CI (durée totale) | ≈ 4 min 45 (api, web ; aucun e2e) | **4 min 30** avec les e2e : api 2 min 08, web 1 min 13, e2e 4 min 14 et 4 min 26 en parallèle ([run 48665009084](https://github.com/redouanend/griboard/actions/runs/48665009084)) | < 8 min |
| Couverture de l'API (`pytest-cov`, lignes) | 93,2 % | 93,2 % ; **aucun module en baisse** | baisse ≤ 1 point |

## pytest

### Les 6 tests les plus lents avant (sur 233 s)

| Test | Avant | Après |
|---|---|---|
| `test_c4_depart::test_the_simulated_start_before_and_after[notion-cours-long]` | 23,0 s | 8,3 s (inclut maintenant le banc de R11) |
| `test_r11_essai_1828::test_the_simulated_start_on_the_raw_text` | 18,7 s | fusionné dans le test de C4 |
| `test_c5_depart_reel::test_the_first_word_comes_as_soon…[step / mendable / header]` | 3 × 18,2 s | 1 test, 4,9 s |
| `test_c4_depart::test_the_simulated_start_before_and_after[sans-document]` | 18,1 s | 2,5 s |
| `test_r14_depart_robuste::test_a_start_right_after_a_restart…` | 6,8 s | 3,0 s |
| `test_r14_depart_robuste::test_background_writes_take_a_few_slots…` | 2,5 s | 1,0 s |

Ces 6 tests faisaient **114 s** sur 233 : le banc de C4 dormait **8 s fixes** (`time.sleep(20 × TTS_S × K)`) à chaque passage pour laisser les voix se faire, et chaque test passait le banc 2 fois.

### Ce qui a été changé

- **Banc de C4** (`_bench`) : il attend que les étapes mesurées et les voix `_debut` / `_plan` soient là (sondage toutes les 20 ms, même plafond qu'avant) au lieu de dormir 8 s.
- **Banc de R11** (départ sur le texte brut) : il repassait le banc de C4 « après » pour sa référence ; ses 3 assertions sont maintenant dans le test de C4 (cas « notion d'un cours long »), sur la mesure « après » déjà faite.
- **Banc de C5** : la référence « sans refus » était refaite pour chacun des 3 refus ; un seul test, une seule référence, les 3 refus vérifiés avec les mêmes seuils.
- **R14** : préchauffage simulé de 0,6 s au lieu de 1,5 s (l'ordre est vérifié, pas la durée) et `QUIET_S` 0,5 s ; écritures de fond de 0,02 s avec un délai limite abaissé à 0,5 s (le test vérifie maintenant vraiment que l'attente d'une place n'est pas comptée : 1 s en tout > 0,5 s).
- **`test_scenario_errors.py`** : 5 refus d'un seul champ d'un élément (même forme) réunis en un `parametrize`.
- **Parallèle** : `pytest-xdist` (`addopts = -n auto --maxprocesses=4 --dist loadfile`, `api/pyproject.toml`) : un fichier reste dans un seul processus (fixtures, bancs, Postgres de R14). `-n 0` pour un seul processus (débogueur). `pytest-cov` ajouté aux dépendances de dev ; la couverture suit les greenlets de SQLAlchemy (`[tool.coverage.run] concurrency`), sans quoi les lignes après un `await db…` étaient comptées au hasard.

### Recherche de doublons

Analyse de l'arbre syntaxique des 137 fichiers (corps de tests identiques, ou identiques aux constantes près) : **aucun doublon exact**, une seule famille de forme répétée (ci-dessus). Les listes de phrases dites (`test_s11c_voix`, `test_sn1_voix`) ne se recoupent pas. Les autres tests lents restants (`d1_circuit` ≈ 1,3 s chacun : le validateur lui-même ; `r4`, `r6`, `s11g2`, `duo` : délais simulés courts déjà mesurés contre des seuils) sont gardés tels quels.

### Couverture par paquet (lignes, avant → après, avec greenlets)

| Paquet | Avant | Après |
|---|---|---|
| `app/*.py` | 94.1 % | 94.1 % |
| `app/accounts` | 94.1 % | 94.1 % |
| `app/entree` | 91.9 % | 91.9 % |
| `app/generation` | 93.0 % | 93.1 % |
| `app/providers` | 91.7 % | 91.7 % |
| `app/routes` | 92.3 % | 92.4 % |
| `app/safety` | 97.1 % | 97.1 % |
| `app/scenario` | 94.1 % | 94.1 % |
| `app/voice` | 93.9 % | 94.1 % |

Commande : `uv run pytest --cov=app --cov-report=term`.

## Vitest

Avant : 929 tests, 107 fichiers, 20 s. Les plus lents : `scenario/types.test.ts` 2,0 s (génère les types), `lesson/r14.test.ts` 1,8 s (vraies attentes de 300 + 900 ms), `board/handmath.test.ts` 0,8 s ; tout le reste < 0,25 s. Changé : `r14.test.ts` sur de faux minuteurs (`vi.useFakeTimers`) : 0,1 s. Après : 934 tests (D2 en ajoute), 17 s.

## e2e

### Jeu court (`npm run e2e`, lancé par la CI)

`s14-accueil` (accueil → leçon), `lecon-nouvelle` (leçon au fil, question tapée pendant la leçon, erreurs, voix), `reponses` (réponses, indices, main levée, micro), `entree-photo` (documents : photo, PDF, fichier, lien), `e1-examen` et `e2-examen` (Mon cours, ex Mon examen), `b0e-legal` (compte avant la leçon, textes légaux, signalement), `b0c-stripe` (connexion et paiement simulé). En CI : job `e2e`, build de production, Chrome, en 2 morceaux (`--shard=1/2`, `2/2`), chacun avec sa propre API simulée et sa base.

Le reste : `npm run e2e:tout` (tout), ou un fichier à la fois (`CLAUDE.md` dit lequel pour quelle page).

**D3** : `npm run e2e:tout` est lancé **une fois par semaine** par la CI (workflow `.github/workflows/e2e-semaine.yml`, le dimanche à 3 h, heure de Paris ; aussi à la main : Actions > e2e-semaine > Run workflow), en build de production, en 4 morceaux (`--shard=1/4` à `4/4`). Un échec garde les traces (artefact `e2e-semaine-N`, 14 jours) et la page du run est en rouge (GitHub prévient par e-mail).

### Fichiers supprimés, fusionnés ou accélérés

| Fichier | Changement | Pourquoi |
|---|---|---|
| `comparaison.spec.ts` | **supprimé** | captures pour comparer à l'œil avec les images de référence ; sa seule vérification (« aucun débordement ni chevauchement » sur cone, pont, gradient en clair et sombre) est faite par `lecteur.spec.ts` |
| `exemples-s05c.spec.ts` | **fusionné** dans `lecteur.spec.ts` | même lecture et même vérification que `lecteur` (probas et histoire, clair et sombre) |
| `lecon-exemples.spec.ts` | 16 → 8 tests | la version « téléphone paysage sombre » de chaque exemple rejouait la même leçon ; téléphone et appareil sombre sont vérifiés par `lecon-cone` et `c3-theme` |
| `lecteur.spec.ts` | 25 → 17 tests | chaque police une fois par exemple, les thèmes en alternance (avant : 4 polices × 2 thèmes pour la même vérification des boîtes ; le thème ne change que les couleurs) |
| `c2-actions.spec.ts` | vitesse 1 → 4 | 136 s → 49 s, mêmes vérifications |
| `r10-reprise.spec.ts` | vitesse 1 → 3 | 233 s → 121 s, mêmes vérifications |
| `b0c-stripe.spec.ts` | offre `annuel` → `plus_annuel` | rouge depuis T1 (les offres ont été renommées) |
| `b0h-admin.spec.ts` | chiffre d'affaires « non nul » au lieu de « 12,99 € » | la base des e2e garde les paiements des autres fichiers (b0c) : rouge dès qu'on lançait b0c avant |
| `s13p.spec.ts` | port de l'API par `PW_API_PORT` | le port 8000 était écrit en dur |

Rouges avant T2 et inchangés (hors du jeu court, à regarder dans une autre session) : `micro` (« in a lesson, the student's voice stops the tutor », pas de réponse affichée en 30 s), `s13p` (2 cas : traits de la page annexe, phrase d'attente), `s13y` (2 cas : la leçon reste en pause). `origine` est sauté (il demande une variable d'API).

### Durée par fichier (Chrome, build de production, un fichier à la fois)

| Fichier | Avant | Résultat avant | Après |
|---|---|---|---|
| `animation.spec.ts` | 30.4 s |  7 passed (29.1s)  | inchangé |
| `b0a-comptes.spec.ts` | 1.9 s |  1 passed (1.4s)  | inchangé |
| `b0b-temps.spec.ts` | 20.7 s |  4 passed (20.1s)  | inchangé |
| `b0c-stripe.spec.ts` | 3.1 s |  1 failed  | 3 s, 1/1 (offre corrigée) |
| `b0e-legal.spec.ts` | 17.9 s |  7 passed (17.4s)  | inchangé |
| `b0g-retours.spec.ts` | 19.6 s |  4 passed (19.1s)  | inchangé |
| `b0h-admin.spec.ts` | 8.1 s |  1 failed  1 passed (7.5s)  | 8 s, 2/2 (assertion corrigée) |
| `c2-actions.spec.ts` | 136.3 s |  2 passed (2.3m)  | 49 s |
| `c3-theme.spec.ts` | 21.1 s |  4 passed (20.5s)  | inchangé |
| `chiffres.spec.ts` | 1.8 s |  1 passed (1.3s)  | inchangé |
| `comparaison.spec.ts` | 16.1 s |  3 passed (15.6s)  | supprimé |
| `depart-seul.spec.ts` | 20.1 s |  2 passed (19.5s)  | inchangé |
| `e1-examen.spec.ts` | 4.0 s |  2 passed (3.4s)  | inchangé |
| `e2-examen.spec.ts` | 5.0 s |  2 passed (4.5s)  | inchangé |
| `entourage.spec.ts` | 6.4 s |  2 passed (5.9s)  | inchangé |
| `entree-photo.spec.ts` | 13.7 s |  8 passed (13.2s)  | inchangé |
| `exemples-s05c.spec.ts` | 39.0 s |  4 passed (38.4s)  | fusionné dans `lecteur` |
| `g2-depart.spec.ts` | 13.9 s |  2 passed (13.3s)  | inchangé |
| `lecon-cahier.spec.ts` | 160.7 s |  17 passed (2.7m)  | inchangé |
| `lecon-cone.spec.ts` | 18.7 s |  4 passed (18.1s)  | inchangé |
| `lecon-exemples.spec.ts` | 88.1 s |  16 passed (1.5m)  | 44 s (8 tests) |
| `lecon-nouvelle.spec.ts` | 128.3 s |  21 passed (2.1m)  | inchangé |
| `lecon-pont.spec.ts` | 7.5 s |  2 passed (6.9s)  | inchangé |
| `lecteur.spec.ts` | 136.3 s |  25 passed (2.3m)  | 108 s (17 tests, avec probas et histoire) |
| `micro.spec.ts` | 35.4 s |  1 failed  1 passed (34.8s)  | inchangé |
| `moteurs.spec.ts` | 4.4 s |  2 passed (3.8s)  | inchangé |
| `origine.spec.ts` | 1.6 s |  1 skipped  | inchangé |
| `r10-reprise.spec.ts` | 233.3 s |  11 passed (3.9m)  | 121 s |
| `r11-accueil.spec.ts` | 13.8 s |  4 passed (13.2s)  | inchangé |
| `r6.spec.ts` | 4.6 s |  2 passed (3.9s)  | inchangé |
| `r9.spec.ts` | 17.2 s |  1 passed (16.7s)  | inchangé |
| `recette.spec.ts` | 7.3 s |  2 passed (6.8s)  | inchangé |
| `reponses.spec.ts` | 148.4 s |  13 passed (2.5m)  | inchangé |
| `s13k.spec.ts` | 3.7 s |  2 passed (3.2s)  | inchangé |
| `s13k2.spec.ts` | 14.3 s |  2 passed (13.8s)  | inchangé |
| `s13n.spec.ts` | 16.6 s |  3 passed (16.0s)  | inchangé |
| `s13p.spec.ts` | 49.2 s |  2 failed  1 passed (48.8s)  | inchangé |
| `s13q-ecoute.spec.ts` | 9.8 s |  1 passed (9.3s)  | inchangé |
| `s13q.spec.ts` | 23.4 s |  2 passed (22.9s)  | inchangé |
| `s13r.spec.ts` | 10.3 s |  1 passed (9.8s)  | inchangé |
| `s13t.spec.ts` | 3.1 s |  1 passed (2.6s)  | inchangé |
| `s13u.spec.ts` | 19.1 s |  1 passed (18.5s)  | inchangé |
| `s13v.spec.ts` | 8.9 s |  1 passed (8.3s)  | inchangé |
| `s13w.spec.ts` | 27.5 s |  1 passed (27.0s)  | inchangé |
| `s13y.spec.ts` | 70.3 s |  2 failed  1 passed (1.2m)  | inchangé |
| `s13z-lancement.spec.ts` | 27.9 s |  1 passed (27.3s)  | inchangé |
| `s13zc.spec.ts` | 97.8 s |  3 passed (1.6m)  | inchangé |
| `s13zd.spec.ts` | 17.9 s |  1 passed (17.4s)  | inchangé |
| `s13ze.spec.ts` | 36.7 s |  1 passed (36.1s)  | inchangé |
| `s13zf.spec.ts` | 51.2 s |  2 passed (50.7s)  | inchangé |
| `s13zg.spec.ts` | 41.1 s |  3 passed (40.5s)  | inchangé |
| `s14-accueil.spec.ts` | 29.9 s |  8 passed (29.4s)  | inchangé |
| `s14d.spec.ts` | 19.2 s |  8 passed (18.7s)  | inchangé |
| `s14e.spec.ts` | 6.9 s |  5 passed (6.4s)  | inchangé |
| `s14f.spec.ts` | 13.4 s |  4 passed (12.8s)  | inchangé |
| `seo1.spec.ts` | 8.4 s |  4 passed (7.8s)  | inchangé |
| `sg1-gribou.spec.ts` | 55.4 s |  4 passed (54.9s)  | inchangé |
| `sg2-visite.spec.ts` | 28.8 s |  3 passed (28.3s)  | inchangé |
| `sn2-gestes.spec.ts` | 8.1 s |  4 passed (7.6s)  | inchangé |
| `stt1-flux.spec.ts` | 17 s | 1 passed (STT1, 12/12) | nouveau : reconnaissance en flux (Soniox simulé), micro factice |
| `sn3-rythme.spec.ts` | 4.8 s |  2 passed (4.3s)  | inchangé |
| `sn4-eleve.spec.ts` | 8.0 s |  3 passed (7.4s)  | inchangé |
| `symboles.spec.ts` | 3.1 s |  1 passed (2.6s)  | inchangé |
| `voix.spec.ts` | 2.1 s |  1 passed (1.5s)  | inchangé |
| `zones.spec.ts` | 14.5 s |  1 passed (13.9s)  | inchangé |
