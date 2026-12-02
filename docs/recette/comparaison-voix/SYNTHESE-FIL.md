# Leçons au fil, élève simulé (S08k2, S08l)

Élève : juste à la 1re question, faux puis « Je ne sais pas » à la 2e, question à la 3e étape.

| modèle | énoncé | statut | étapes | jetées | appels | reprises | escalades | $ | 1re étape (s) | délai moyen (s) | attente max (s) | durée plan (min) | durée voix (min) | format forcé |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | valide | 7 (+1 q) | 2 | 13 | 3 | 0 | 0.0126 | 32.22 | 3.25 | 0.00 | 5.1 | 2.1 | non |
| haiku-fil-sans-format | 02 | valide | 7 (+1 q) | 2 | 17 | 7 | 0 | 0.0196 | 30.48 | 7.13 | 0.00 | 5.0 | 2.7 | non |
| haiku-fil-sans-format | 06 | valide | 8 (+1 q) | 2 | 19 | 7 | 1 | 0.1322 | 40.44 | 4.88 | 0.00 | 5.8 | 3.3 | non |

## Leçons dites (S11c, `--voix`)

| modèle | énoncé | voix | parole (min) | caractères | $ voix | $ texte | $ total | durée dite (min) | $ / min de leçon |
|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | speechify-romain | 1.68 | 2404 | 0.0361 | 0.0126 | 0.0486 | 1.80 | 0.0270 |
| haiku-fil-sans-format | 02 | speechify-romain | 2.07 | 3254 | 0.0488 | 0.0196 | 0.0684 | 2.19 | 0.0312 |
| haiku-fil-sans-format | 06 | speechify-romain | 2.64 | 3886 | 0.0583 | 0.1322 | 0.1905 | 2.81 | 0.0678 |

## Avertissements de longueur

- haiku-fil-sans-format 01 : lesson ≈ 2.1 min of voice (target 4 to 6 min for exercise) ; steps with fewer than 3 or more than 6 beats: ['s3', 's5']
- haiku-fil-sans-format 02 : lesson ≈ 2.7 min of voice (target 4 to 6 min for exercise) ; steps with fewer than 3 or more than 6 beats: ['s3', 's6']
- haiku-fil-sans-format 06 : lesson ≈ 3.3 min of voice (target 4 to 6 min for exercise)

## Erreurs les plus fréquentes (journal, nombres remplacés par #)

| fois | message |
|---|---|
| 5 | length: step `s#` has # beat(s), solution included: a step of the plan has at least # (one idea said in # to # sentences of # to # words, each beat showing something) |
| 2 | schema: steps[#]{q#}.beats[#].do[#].text: 'la vitesse de montée sera fausse' is not in the text (bold marks ** left out, spaces as written) ('q#_t') |
| 2 | overlap beats[#]: 'w_top' and 'w_right' overlap |
| 2 | overlap beats[#]: 'w_top' and 'w_left' overlap |
| 2 | overlap beats[#]: 'w_right' and 'w_bot' overlap |
| 2 | overlap beats[#]: 'w_bot' and 'w_left' overlap |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: '#x + # = #' cuts a formula $...$ or a live value {{...}}: take it whole ('t_enonce') |
| 1 | schema: steps[#]{q#}.beats[#].do[#].text: 'il ne reste que le terme en x' is not in the text (bold marks ** left out, spaces as written) ('t_pourquoi') |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: '{{w:#}}' cuts a formula $...$ or a live value {{...}}: take it whole ('t_wval') |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: '{{dhdt:#}} m/min' is not in the text (bold marks ** left out, spaces as written) ('t_val#') |
