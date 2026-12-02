# Leçons au fil, élève simulé (S08k2, S08l)

Élève : juste à la 1re question, faux puis « Je ne sais pas » à la 2e, question à la 3e étape.

| modèle | énoncé | statut | étapes | jetées | appels | reprises | escalades | $ | 1re étape (s) | délai moyen (s) | attente max (s) | durée plan (min) | durée voix (min) | visée (min) | mots dits | mots visés | format forcé |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | valide | 5 (+1 q) | 2 | 8 | 0 | 0 | 0.0097 | 23.61 | 3.19 | 0.00 | 3.1 | 2.3 | court 1.5-3 | 332 | 250-500 | non |
| haiku-fil-sans-format | 02 | valide | 6 (+1 q) | 2 | 12 | 3 | 0 | 0.0150 | 20.41 | 6.86 | 0.00 | 4.5 | 3.7 | moyen 3-4 | 552 | 500-670 | non |
| haiku-fil-sans-format | 06 | valide | 6 (+1 q) | 2 | 11 | 2 | 0 | 0.0109 | 11.92 | 4.65 | 0.00 | 4.4 | 3.3 | moyen 3-4 | 507 | 500-670 | non |
| haiku-fil-sans-format | 09 | valide | 5 (+1 q) | 1 | 14 | 6 | 1 | 0.1091 | 32.94 | 5.96 | 0.00 | 3.2 | 2.7 | moyen 3-4 | 448 | 500-670 | non |

## Leçons dites (S11c, `--voix`)

| modèle | énoncé | voix | parole (min) | caractères | $ voix | $ texte | $ total | durée dite (min) | $ / min de leçon |
|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | speechify-romain | 1.62 | 2619 | 0.0393 | 0.0097 | 0.0490 | 1.91 | 0.0256 |
| haiku-fil-sans-format | 02 | speechify-romain | 2.63 | 4256 | 0.0638 | 0.0150 | 0.0788 | 3.02 | 0.0261 |
| haiku-fil-sans-format | 06 | speechify-romain | 2.55 | 3781 | 0.0567 | 0.0109 | 0.0676 | 2.92 | 0.0231 |
| haiku-fil-sans-format | 09 | speechify-romain | 1.94 | 2875 | 0.0431 | 0.1091 | 0.1522 | 2.27 | 0.0671 |

## Avertissements de longueur

- haiku-fil-sans-format 01 : steps with fewer than 3 or more than 6 beats: ['s4']
- haiku-fil-sans-format 02 : plan of 4.2 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s5']
- haiku-fil-sans-format 06 : plan of 4.1 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s4']
- haiku-fil-sans-format 09 : lesson ≈ 2.7 min of voice (target 3 to 4 min for moyen) ; plan of 2.9 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s4']

## Erreurs les plus fréquentes (journal, nombres remplacés par #)

| fois | message |
|---|---|
| 2 | schema: steps[#].aside: Extra inputs are not permitted |
| 2 | overlap beats[#]: 'ax' and 'courbe' overlap |
| 2 | overlap beats[#]: 'courbe' and 'bille' overlap |
| 2 | schema: steps[#]{s#}.beats[#].do[#].text: 'trop petit, la bille avance lentement' is not in the text (bold marks ** left out, spaces as written) ('t_retenir') |
| 1 | out_of_figure beats[#]: 'lbl_w' goes # px outside figure 'scene' (local frame #..# x #..#) |
| 1 | schema: steps[#]{q#}.beats[#].do[#].text: 'le pont entre les deux' is not in the text (bold marks ** left out, spaces as written) ('t_q#') |
| 1 | schema: steps[#]{q#}.beats[#].do[#].text: 'pont entre les deux' is not in the text (bold marks ** left out, spaces as written) ('t_q#') |
| 1 | overlap beats[#]: 'ax#' and 'uc_curve' overlap |
| 1 | schema: steps[#]{s#}.beats[#].do[#].el{t_tau_q}: duplicate element id 't_tau_q' (first used in step 's#') |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: "f'(#) = # × (# - #) = #" is not in the text (bold marks ** left out, spaces as written) ('t_alpha') |
