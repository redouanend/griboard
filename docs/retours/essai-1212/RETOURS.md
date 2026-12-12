# Essai réel du 12/12, 0 h 45 (Redouane à l'oral, Claude au navigateur)

Leçon « Comprendre la dérivée d'une fonction en un point » (Haiku au fil, voix Google WaveNet, F1 + F2 + P3 + R23–R26). Capture de fin : `fin-derivee-double.png`.

## Mesures (`/cout`)
- Départ : non refusé ; 2 réparations par le code (unités vides) ; étape 1 prête à 5,8 s ; premier mot ≈ 15 s après le clic (≈ 28 s avant F2).
- Réaction après une intervention orale : n = 3, **p50 3,8 s, p95 8,2 s** (cibles 1,5 s et 3 s : manquées). `trace.ms` vide pour les 7 interventions : la part de la reconnaissance n'est pas mesurable.
- 7 interventions : `question_cours` ; 4 × `demande_action` (dont une avec `revenir: 6`) ; `incomprehension` → **`reponse: taire`** ; `reponse_eleve + demande_action` → `replanifier`.
- Refus : `steps[2].question.answer.unit` vide (non réparé par F2, qui ne répare que l'en-tête) ; `ask` de plus de 200 caractères.

## Retours de Redouane (ses mots, regroupés)
1. L'exemple demandé était trop léger.
2. Une fois, il a sauté sa réponse à une intervention pour revenir à la question de Gribou.
3. « Je sais pas » dit à l'oral → « c'est pas la question ».
4. « Je sais pas » 4 fois → 4 fois le même conseil, jamais la réponse.
5. « Retourne à l'étape 1 » → a effacé aussi le titre de la leçon et le programme.
6. « Retourne à l'étape 2 » → n'a pas pu.
7. Après un retour en arrière, la question revenue garde l'ancienne réponse au lieu d'attendre la nouvelle.
8. Après un retour en arrière, il remontre l'exemple demandé avant : ce qui vient d'une intervention ne doit pas être rejoué.
9. « Explique-moi la dérivée double » (il voulait la dérivée seconde) → page d'erreur noire (crash) ; au retour sur la page, le programme avait changé… pour « la fonction double » (f(x) = 2x) : contresens.
10. Une question posée, écoutée, puis pas traitée : il a continué ce qu'il faisait (lié à `taire` ci-dessus ?).
11. Programme refait trop pauvre : une seule étape puis fin.
12. Avant de clore le tableau, demander à l'élève s'il a besoin d'autre chose.

## Vu par Claude sur la capture
- Deux titres « 1. » (« 1. Une vitesse qui change », puis « 1. La dérivée de la fonction double ») : la numérotation repart à 1 après le nouveau programme.
- Page « Ta question » : presque vide, un post-it seul tout à droite (la correction R25 ne couvre pas ce cas).
