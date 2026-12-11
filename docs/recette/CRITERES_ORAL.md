# Critères de mise en ligne de l'oral (Q1)

Une intervention orale ratée vient de l'une de 4 étapes :

| Étape | Ce qui rate | Où le voir |
|---|---|---|
| **Entendre** | la transcription est fausse | `/dev/traces` (définitive loin de la provisoire, écho filtré) ; `audio_oral --reel` (TEM) |
| **Comprendre** | la décision est mauvaise | corpus oral (`corpus_oral --reel`) ; traces (décision redemandée, « remets » dans les 10 s) |
| **Exécuter** | le tableau ne fait pas ce que dit le JSON | traces (état d'après ≠ décision) ; tests `test_q1_execution.py`, `q1-execution.test.ts` |
| **Annoncer** | le tuteur dit autre chose que ce que fait le tableau | traces (refus `coherence` d'annonce) ; banc `banc_interventions --cas annonce` |

## Les 4 critères (tous obligatoires avant la mise en ligne)

| # | Critère | Cible | Mesure | Commande (depuis `api`) |
|---|---|---|---|---|
| 1 | Bonnes décisions sur le corpus **réel** | **≥ 95 %** de bon ordre | 180 phrases × 3 essais, modèle d'échange de la config | `uv run python -m app.generation.corpus_oral --reel --fois 3` |
| 2 | Actions à tort sur les **pièges** | **0** sur 55 × 3 essais | même rapport, ligne « Actions à tort sur les pièges » | idem |
| 3 | Délai de la **fin de parole à la 1re réaction** | **p95 < 2 s** | traces d'un essai réel : `temps.premiere_phrase` (modèle) et `ordre_delai_ms` (ordres directs) ; le p95 de la décision seule est dans le rapport du corpus | `/api/generation/fil/<id>/cout` → `interventions[].temps`, `ordre_delai_max_ms` |
| 4 | Écart entre l'**annonce** et le **tableau** | **0** | traces : étapes « annoncer » et « exécuter » ; banc des interventions | `/dev/traces` (compteurs du haut) ; `uv run python -m app.generation.banc_interventions --reel --cas annonce` |

Plus, pour « entendre » (indicatif, pas bloquant tant que les ordres survivent) : sur les enregistrements de Redouane (`docs/recette/audio/`), **tous les ordres directs survivent** à la transcription et **aucun piège ne devient un ordre** ; TEM moyen noté.

État au 11/12 (Q1, **simulé** : le modèle répond ce qui est attendu, seul le code autour est mesuré) : 100 % de bon ordre, 100 % de bons arguments, 0 action à tort sur 55 pièges ; e2e audio sur 40 fichiers : 12/12 ordres survivent, 0 à tort (Voxtral simulé parfait). **Les mesures réelles restent à faire** (ACTIONS « Après Q1 »).

## Bêta de 5 à 10 personnes

**Qui** : 5 à 10 élèves (lycée, prépa, licence), chacun 2 leçons d'au moins 10 min, dont au moins 5 interventions orales ; au moins 2 sans casque, 1 sous Firefox ou Brave (chemin de l'enregistrement), 1 sur téléphone.

**Avant** : `/dev/traces` marche seulement hors production : la bêta tourne sur une instance de recette (ou on lit `/cout` → `interventions[].trace` et la ligne `intervention <id> trace: …` du journal, qui ne contient jamais les mots de l'élève). Prévenir les élèves que leurs phrases sont gardées le temps de la leçon pour la bêta.

**Signaux à lire dans les traces** (calculés par `traces.classify`, comptés en haut de `/dev/traces` et dans `/cout` → `traces.signaux`) :

| Signal | Ce qu'il veut dire | Seuil d'alerte |
|---|---|---|
| **Même phrase répétée en moins de 10 s** | pas entendue ou pas comprise | > 1 intervention sur 10 |
| **« remets » juste après une action** | l'action n'était pas voulue (comprendre) | > 1 action sur 20 |
| **« non » juste après une action** | idem, dit autrement | > 1 action sur 20 |
| **Abandon en cours d'explication** | l'élève quitte ou termine pendant la réponse du tuteur ou dans les 30 s après | à lire au cas par cas (journal : `Terminer` ou fin de session juste après une trace) |
| Écho filtré | la voix du tuteur prise pour l'élève (sans casque) | > 1 par leçon |
| Raté « exécuter » ou « annoncer » | le tableau et la voix ne disent pas la même chose | **0** (critère 4) |

**Pour chaque leçon de la bêta**, noter dans `docs/retours/` : le nombre d'interventions, les ratés par étape (les 4 compteurs de `/dev/traces`), les signaux, le délai p95, et 1 phrase de l'élève sur ce qui l'a gêné. Un raté répété (même étape, même cause) chez 2 élèves devient une session de correction.

**Fin de bêta** : les 4 critères ci-dessus tenus sur l'ensemble des traces, et aucun signal au-dessus de son seuil.
