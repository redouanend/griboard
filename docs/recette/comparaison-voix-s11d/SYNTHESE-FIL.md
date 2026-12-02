# Leçons au fil, élève simulé (S08k2, S08l)

Élève : juste à la 1re question, faux puis « Je ne sais pas » à la 2e, question à la 3e étape.

| modèle | énoncé | statut | étapes | jetées | appels | reprises | escalades | $ | 1re étape (s) | délai moyen (s) | attente max (s) | durée plan (min) | durée voix (min) | visée (min) | format forcé |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | valide | 5 (+1 q) | 2 | 9 | 1 | 0 | 0.0095 | 28.30 | 4.54 | 0.00 | 3.6 | 1.4 | court 1.5-3 | non |
| haiku-fil-sans-format | 02 | valide | 7 (+1 q) | 3 | 14 | 3 | 0 | 0.0166 | 24.45 | 5.83 | 0.00 | 5.1 | 2.5 | long 4-6 | non |
| haiku-fil-sans-format | 06 | valide | 6 (+1 q) | 1 | 10 | 2 | 0 | 0.0121 | 22.62 | 5.17 | 0.00 | 4.6 | 2.5 | moyen 3-4 | non |
| haiku-fil-sans-format | 09 | valide | 6 (+1 q) | 1 | 12 | 4 | 0 | 0.0128 | 12.03 | 6.12 | 0.00 | 4.2 | 2.5 | moyen 3-4 | non |

## Leçons dites (S11c, `--voix`)

| modèle | énoncé | voix | parole (min) | caractères | $ voix | $ texte | $ total | durée dite (min) | $ / min de leçon |
|---|---|---|---|---|---|---|---|---|---|
| haiku-fil-sans-format | 01 | speechify-romain | 1.22 | 1819 | 0.0273 | 0.0095 | 0.0368 | 1.31 | 0.0281 |
| haiku-fil-sans-format | 02 | speechify-romain | 1.97 | 3291 | 0.0494 | 0.0166 | 0.0660 | 2.10 | 0.0314 |
| haiku-fil-sans-format | 06 | speechify-romain | 1.82 | 2792 | 0.0419 | 0.0121 | 0.0540 | 1.94 | 0.0278 |
| haiku-fil-sans-format | 09 | speechify-romain | 1.81 | 2404 | 0.0361 | 0.0128 | 0.0489 | 1.92 | 0.0255 |

## Avertissements de longueur

- haiku-fil-sans-format 01 : lesson ≈ 1.4 min of voice (target 1.5 to 3 min for court) ; plan of 3.2 min (target 1.5 to 3 min) ; steps with fewer than 3 or more than 6 beats: ['s4']
- haiku-fil-sans-format 02 : lesson ≈ 2.5 min of voice (target 4 to 6 min for long) ; steps with fewer than 3 or more than 6 beats: ['s3']
- haiku-fil-sans-format 06 : lesson ≈ 2.5 min of voice (target 3 to 4 min for moyen) ; plan of 4.2 min (target 3 to 4 min) ; steps with fewer than 3 or more than 6 beats: ['s5']
- haiku-fil-sans-format 09 : lesson ≈ 2.5 min of voice (target 3 to 4 min for moyen) ; steps with fewer than 3 or more than 6 beats: ['s4']

## Erreurs les plus fréquentes (journal, nombres remplacés par #)

| fois | message |
|---|---|
| 1 | schema: steps[#]{q#}.beats[#].do[#].text: "garde l'égalité vraie" is not in the text (bold marks ** left out, spaces as written) ('t_q#') |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_l}.near: Extra inputs are not permitted |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_l}.side: Extra inputs are not permitted |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_l}.gap: Extra inputs are not permitted |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: 'la vitesse la plus lente' is not in the text (bold marks ** left out, spaces as written) ('t_ralent') |
| 1 | schema: steps[#]{s#}.beats[#].do[#].text: 'vitesse la plus lente' is not in the text (bold marks ** left out, spaces as written) ('t_ralent') |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_r}.near: Extra inputs are not permitted |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_r}.side: Extra inputs are not permitted |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_r}.gap: Extra inputs are not permitted |
| 1 | schema: steps[#].beats[#].do[#].el{lbl_c}.near: Extra inputs are not permitted |
