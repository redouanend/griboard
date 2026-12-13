# Essai réel du 13/12 (14 h 37 – 15 h 42), mode parole, exercice « voiture 0 → 100 km/h en 8 s »

Leçon `a7b12b0332be`. Journal de l'API : `api-1540.log` (extrait). Capture : la carte « Gribou n'a pas pu finir ce tableau » sur l'étape 8 sur 11.

Retours de Redouane :
1. Après un « je sais pas », **Gribou et le tuteur disent tous les deux** « pas de souci, on y va doucement » (ou proche) : doublon.
2. Après un 2e « je sais pas », la correction est bonne.
3. « Il n'y a plus la bulle de sous-titres (karaoké) qu'aux questions ? » (réglage `subtitles: true` dans le navigateur).
4. « J'aurais bien aimé voir la **courbe de vitesse** » (v(t), l'aire = la distance).
5. **Exercice d'entraînement : erreur** : « la suite n'est pas arrivée à temps (après s7) — délai dépassé : 45 s », carte « Gribou n'a pas pu finir ce tableau » ; l'étape s8 a pourtant été écrite (15 h 39 min 45 s) et sa voix demandée (15 h 39 min 49 s) ; le navigateur a coupé à 15 h 40 min 23 s, puis gel (`image longue 1123 ms`).

Relevé par Claude :
6. **Départ très lent** : `plan_s 45.8`, 1er mot à **59,7 s** (≈ 15 s le 12/12 après F2).
7. Parole : texte final 0,33 s, mais `premiere_phrase 3.20 s` et `decision 9.58 s` à 15 h 36 (le banc donnait ≈ 1 s).
8. Au tableau, en haut à gauche, hors de toute zone : des textes superposés (« v₀ = 8 … 27,8 m/s ») ; « vitesse moyenne » écrit deux fois près de la voiture.
9. `s8` refusé une fois : `'12 s' is not in the text` (citation d'un `mark`).
