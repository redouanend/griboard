# Coûts des échantillons de voix

_Généré par `cli voix echantillons`. Une ligne par voix et par série ; coût réel d'après les quantités renvoyées par le fournisseur (sinon d'après le texte et la durée), prix de `api/config/voix.toml`._

| Série | Voix | Appels | Erreurs | Caractères | Parole (s) | Coût ($) | $ / min de parole | Horodatage des mots | Attente moy. (s) |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| lecon-reservoir | gemini-flash-charon | 21 | 0 | 1660 | 122.3 | 0.0278 | 0.0136 | non | 5.42 |
| lecon-reservoir | google-wavenet-g | 21 | 0 | 1660 | 95.2 | 0.0066 | 0.0042 | non | 0.33 |
| lecon-reservoir | speechify-romain | 21 | 0 | 1660 | 87.6 | 0.0249 | 0.0171 | oui | 0.77 |
| phrases | gemini-flash-charon | 6 | 0 | 763 | 51.8 | 0.0118 | 0.0137 | non | 5.36 |
| phrases | gemini-flash-zephyr | 6 | 0 | 763 | 53.1 | 0.0121 | 0.0136 | non | 10.36 |
| phrases | gemini-lite-charon | 6 | 0 | 763 | 55.0 | 0.0084 | 0.0091 | non | 4.23 |
| phrases | gemini-lite-zephyr | 6 | 0 | 763 | 58.4 | 0.0089 | 0.0091 | non | 13.96 |
| phrases | google-neural2-f | 6 | 0 | 763 | 43.4 | 0.0122 | 0.0169 | non | 0.40 |
| phrases | google-neural2-g | 6 | 0 | 763 | 40.7 | 0.0122 | 0.0180 | non | 0.50 |
| phrases | google-wavenet-f | 6 | 0 | 763 | 43.4 | 0.0031 | 0.0042 | non | 0.48 |
| phrases | google-wavenet-g | 6 | 0 | 763 | 40.7 | 0.0031 | 0.0045 | non | 0.46 |
| phrases | inworld-alain | 6 | 0 | 763 | 48.5 | 0.0114 | 0.0142 | oui | 1.03 |
| phrases | inworld-helene | 6 | 0 | 763 | 53.7 | 0.0114 | 0.0128 | oui | 1.00 |
| phrases | speechify-isabelle | 6 | 0 | 763 | 37.6 | 0.0114 | 0.0183 | oui | 1.00 |
| phrases | speechify-romain | 6 | 0 | 763 | 36.8 | 0.0114 | 0.0187 | oui | 1.40 |

**Total : 0.1768 $** (plafond 2.00 $)
