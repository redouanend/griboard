# Recette simulée (T1) : chaque défaut vu en essai devient un cas de test

Un test **sans appel payant** qui rejoue des leçons entières en direct (mode « fil ») avec un **faux modèle** (`RecetteLLM`) qui renvoie exprès les défauts vus pendant un essai. La vraie chaîne (validation, réparations par le code, refus, règles du plan) doit les corriger ou les refuser ; puis le lecteur (site) joue le scénario final.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `api/tests/recette/base.py` | `RecetteLLM` (faux modèle, répond selon **ce qui est demandé**, compte les appels), `Case` (un cas), `play` (joue la leçon entière) |
| `api/tests/recette/invariants.py` | les invariants du scénario final, un par fonction (`INVARIANTS`) |
| `api/tests/recette/chute_libre.py`, `circulation_sang.py` | les deux cas de l'essai du 15/12 |
| `api/tests/test_t1_recette.py` | le test : chaque cas × chaque invariant, plafond d'appels, modèle têtu, fichiers pour le lecteur |
| `web/src/lib/lesson/__fixtures__/t1-<cas>.json` | le scénario final de chaque cas, **écrit par pytest** |
| `web/src/lib/lesson/t1-recette.test.ts` | Vitest : les mêmes invariants côté lecteur (programme, passages, tampon, animation, étape suivante) |
| `web/e2e/t1-recette.spec.ts` | Playwright : la notion jouée dans le navigateur (tampon, cadrage, attentes) |

## Lancer (PowerShell)

```powershell
cd api; uv run pytest tests/test_t1_recette.py -q -x --tb=short      # ~20 s
cd ..\web; npx vitest run src/lib/lesson/t1-recette.test.ts          # ~1 s
npm run build; $env:PW_PROD="1"; npx playwright test e2e/t1-recette.spec.ts   # ~2 min, à la main
```

pytest et Vitest tournent dans la CI à chaque push. L'e2e ne fait pas partie du jeu court (`npm run e2e`) : il dure 2 min ; il tourne avec `npm run e2e:tout` (CI du dimanche).

## Les invariants (sur le scénario final, quel que soit ce que le modèle a écrit)

| Invariant | Correctif | Ce qu'il vérifie |
|---|---|---|
| `plan_in_order` | R43 | exercice : jamais un résultat demandé avant sa méthode ou son calcul |
| `titles_without_prefix` | R43 | pas de « 1) », « a. » de l'énoncé au tableau ni dans la voix |
| `no_double_punctuation` | R43 | jamais « ?. » |
| `a_verdict_for_each_question` | R43 | chaque question répondue est jugée (par le code, sans modèle) |
| `no_animated_double` | M5 | pas de dessin fixe à côté du dessin animé qui le reprend (deux balles) |
| `clean_figures` | M5 | pas de case vide, de trait orphelin, d'étiquette en triple, de figure à un seul objet, d'axe trop court |
| `a_question_by_step_2` | Q12 | notion en « Je participe » : une question à l'étape 2 au plus tard, puis au moins toutes les 2 étapes |
| `animations_long_enough` | R41 | un `animate` dure au moins 3 s |
| `next_step_ready_while_a_step_plays` | R42 | l'étape N+1 est écrite dès le début de N ; une bonne réponse ne la fait pas réécrire, une fausse n'ajoute que la reprise |

## Ajouter un cas à partir d'un retour d'essai

1. **Noter le défaut** dans `docs/retours/<essai>/` (ce que l'élève a vu, sur quelle leçon, à quelle étape).
2. **Copier un cas** : `api/tests/recette/circulation_sang.py` (notion) ou `chute_libre.py` (exercice) vers `api/tests/recette/<nom>.py`.
3. **Écrire les réponses du modèle** dans `replies`, par clé :
   - `START` : `{"header": …, "steps": [étape 1]}` (la première réponse) ;
   - `HEADER` : `{"header": …}` (l'en-tête redemandé seul, quand le plan est refusé) ;
   - `"s2"`, `"s3"`… : `[{"step": version avec le défaut}, {"step": version corrigée}]`, dans l'ordre où le modèle est interrogé (la 2e sert seulement si la 1re est refusée ; quand seuls des temps sont redemandés, le faux modèle les extrait tout seul) ;
   - `TAKE_UP` : `{"reprise": […]}` (après une réponse fausse).
   Le défaut s'écrit **tel que le modèle l'a produit** (le journal de l'API ou la capture d'écran aident). Astuce : une fonction `s2(dirty: bool)` donne les deux versions sans recopier.
4. **Les réponses de l'élève** : `answers` (la bonne, tapée, par étape à question) et `wrong` (une fausse tapée avant, si l'essai en avait une).
5. **Le plafond** `cap` : le nombre d'appels au modèle que la leçon doit coûter (1 départ + 1 par étape + 1 par refus attendu + 1 par reprise). Un appel de plus fait échouer le test : un refus en boucle coûterait de l'argent.
6. **Ce que la chaîne doit faire** : `refused` (les codes des refus attendus, ex. `figure_orphan`) et `final` (une fonction qui relit le scénario final : « la balle fixe est effacée », « l'axe va à 3,1 s »).
7. **Brancher** : ajouter le cas à `CASES` dans `api/tests/test_t1_recette.py`, et prouver dans `test_the_script_holds_the_defects_of_the_trial` que la version « sale » enfreint bien la règle (sinon le test ne teste rien).
8. **Un invariant nouveau ?** L'ajouter dans `invariants.py` (une fonction qui rend la liste de ce qui ne va pas) et dans `INVARIANTS` : il s'applique alors à **tous** les cas.
9. **Écrire les fichiers du lecteur** puis lancer les tests du site :
   ```powershell
   cd api; $env:T1_ECRIRE="1"; uv run pytest tests/test_t1_recette.py -q; Remove-Item Env:T1_ECRIRE
   cd ..\web; npx vitest run src/lib/lesson/t1-recette.test.ts
   ```
   Pour le voir dans le navigateur, ajouter le fichier `t1-<cas>.json` à `web/e2e/t1-recette.spec.ts`.

## Quand un invariant échoue

- Le défaut vient du **script** (une étape mal écrite, refusée pour autre chose) : `Played.summary()` (affiché dans l'échec) liste chaque appel, son résultat et ses erreurs ; corriger le script.
- Le défaut vient de **la chaîne** : le noter dans `docs/ETAT.md` (« Trouvé par T1 »). Petit et sûr : corriger. Sinon marquer le test `xfail(strict=True)` avec la raison : il repassera au rouge le jour où le correctif arrive, pour qu'on retire la marque.

## Les apartés (R49)

`api/tests/test_r49_aparte.py` rejoue la circulation du sang jusqu'à l'étape 1, puis un « Explique-moi ça » et une question avec le même faux modèle : la clé d'une mini-étape est son id (`q1`). Vérifié : rien d'écrit → refusé une fois puis phrase clé écrite par le code ; jamais de question finale ni d'arrêt `question`.

## Limites connues

- Un modèle **têtu** (qui renvoie toujours la même faute) : chaque défaut est refusé une fois puis seulement signalé ; la leçon continue avec la figure fautive. Le test vérifie que cela ne coûte **aucun appel de plus**, pas que la figure est propre.
- Les réponses `text` (jugées par le modèle) ne sont pas rejouées : les cas n'emploient que des questions jugées par le code.
- La voix n'est pas jouée (durées estimées sur le texte).
