# MOB2 — Où part le temps entre l'étape 1 et l'étape 2 (« Je prépare la suite… »)

Essai de Redouane du 19/12 vers 19 h 18 (leçon « gradient descent », iPhone) : longue attente sur « Je prépare la suite… » entre l'étape 1 (« Les prérequis », courte : deux lignes et une courbe) et l'étape 2.

## Le chemin de la suite (avant MOB2)

1. **Départ** (`POST /generation/fil`) : en-tête (plan), puis l'étape 1 lue dans le flux ; son 1er temps part seul (C4) pendant que le reste de l'étape s'écrit, puis l'étape 1 entière (contrôles compris).
2. **Ouverture** sur le site : « Bonjour », puis le programme lu à voix haute. Rien n'est demandé à l'API pendant l'ouverture (S11g2).
3. **Étape 1 commence à se jouer** : le site demande l'étape 2 tout de suite (R42, `askNextAtStart`), **non attendue** (`attendu: false`, R47) : l'API l'écrit sans envoyer ses temps ni demander leur voix ; elle arrive entière, sa voix est demandée à ce moment-là.
4. **15 dernières secondes de l'étape 1** (`onStepNearEnd`) : l'étape 2 est redemandée **attendue** ; l'API rejoint l'écriture en cours et envoie ses temps au fil de l'eau, avec leur voix (F1).
5. Côté API, l'écriture de l'étape 2 **attend que l'étape 1 soit entière** (`_settle`) : le modèle doit la connaître.
6. Étape 2 écrite : contrôles (P3, M5…), éventuellement une réparation (un appel de plus), puis voix.

## Mesure locale (fournisseurs simulés, délais réalistes, aucun appel payant)

Outil : `uv run python -m app.scenario.mesure_suite --api http://localhost:8181` (client qui fait ce que fait le site), API lancée avec `LLM_PROVIDER=simule TTS_PROVIDER=fake SIMULE_TTFT_S=1.5 SIMULE_TOKENS_S=60 SIMULE_TTS_S=2` (1er mot du modèle 1,5 s, 60 jetons/s, 2 s par synthèse de voix ; `SIMULE_TTS_S` est nouveau, pour la mesure seulement). Leçon simulée : « réservoir ».

| Moment (s depuis le clic) | avant MOB2 | après MOB2 |
|---|---|---|
| plan affiché | 6,0 | 5,9 |
| 1er temps de l'étape 1 | 10,2 | 10,1 |
| étape 1 entière (API) | 18,6 | 18,5 |
| ouverture dite, l'étape 1 commence | 21,7 | 21,5 |
| **l'écriture de l'étape 2 commence** | **21,7** (demandée par le site) | **18,5** (dès l'étape 1 entière) |
| étape 2 écrite, entière | 44,1 | 40,9 |
| sa voix prête | 44,1 | 40,9 |
| étape 1 finie de jouer (27 s de voix) | 49,0 | 48,8 |

**Où part le temps** :
- **L'écriture de l'étape 2 elle-même : ≈ 22 s** à 60 jetons/s (≈ 1 300 jetons de JSON pour une étape avec figure). C'est le gros poste. Avec le vrai modèle (plus lent sur une étape longue, contrôles, parfois une réparation), compter 20 à 35 s.
- **Le temps perdu avant de commencer** : l'étape 2 n'était demandée qu'au début de l'étape 1, après l'ouverture (≈ 3 s ici ; plus quand le programme est long ou que le « Bonjour » est dit en entier).
- **L'étape 1 doit être entière avant que l'étape 2 commence** (`_settle`) : ≈ 8 s après son 1er temps.
- La voix : petite ici (2 s par temps, demandées en parallèle), mais demandée seulement quand l'étape arrive entière (R47) ; si le site n'est pas encore dans les 15 dernières secondes, l'étape attendue ne profite pas du flux temps par temps.

**Pourquoi Redouane a attendu** : l'étape 2 est prête vers 40-45 s après le clic quoi qu'il arrive ; l'étape 1 de « gradient descent » était **courte** (≈ 10-15 s de voix) et commençait vers 20-25 s : elle finissait donc vers 35 s, et l'étape 2 n'était pas là. Avec une étape 1 de 27 s (la leçon simulée), il n'y a pas d'attente.

## Ce que MOB2 change

- **L'étape 2 s'écrit dès que l'étape 1 est entière**, pendant l'ouverture, sans attendre que l'étape 1 commence à se jouer (`routes/generation.py`, `_write_ahead`, réglage `SUITE_DES_ETAPE1`, vrai par défaut). L'appel du site au début de l'étape 1 rejoint cette écriture (mêmes événements : **aucun appel au modèle en plus**, vérifié par `tests/test_mob2_suite.py`). Sa voix est demandée dès qu'elle est entière. Gain mesuré : ≈ 3 s ici ; autant que dure l'ouverture en vrai.
- Les garde-fous restent : contrôles et réparation (même chemin `next_step`), coût (une étape écrite d'avance puis jetée est comptée avec sa cause, R47), re-plan (une nouvelle révision du plan jette l'étape écrite d'avance), limite d'appels du module d'adaptation.

## Ce qui reste (pistes, non faites)

- Le gros poste est l'écriture d'une étape (20-35 s). Pistes : demander au modèle des étapes plus courtes au début (une étape 1 courte suivie d'une étape 2 longue est le pire cas), ou écrire les étapes 1 et 2 dans le même appel (le flux continue sans 2e attente du 1er mot), ou un modèle plus rapide pour l'étape 2.
- Faire jouer l'étape 2 temps par temps dès son 1er temps même quand l'étape 1 est courte : aujourd'hui seulement si le site redemande l'étape « attendue » (15 dernières secondes) ; dans la simulation l'étape 2 est arrivée entière même attendue (le simulateur n'envoie pas ses temps un par un) : à mesurer sur un vrai essai avec l'export O1 (« attentes Je prépare la suite de plus de 1 s »).
- Le vrai essai du 19/12 n'a pas été exporté ici (pas d'accès à la production) : l'export O1 de cette leçon (`exporter --lecon …`) donnerait les durées réelles.
