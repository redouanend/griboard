# Gabarit de reprise — v2 (cahier)

_Version 2 (S08h : mode cahier, plus de zones ; v1 en S07). Message envoyé au modèle quand le validateur refuse un scénario (ou une étape en génération progressive). Le modèle a déjà le prompt système (`docs/PROMPT_SCENARIO.md`) et le scénario qu'il a écrit. Utilisé à la main pendant la recette (Claude lit le détail des erreurs dans `docs/recette/RAPPORT.md`), puis par le code en S08 (`validate_scenario` / `validate_step` → ce message → fusion des étapes rendues)._

## Ce que le code envoie

Le message de reprise contient seulement :
1. le rapport compact du validateur, **erreurs seulement** (les corrections automatiques sont déjà appliquées au scénario et ne sont pas renvoyées) ;
2. la liste des étapes fautives (`step` des erreurs) ;
3. la consigne ci-dessous.

Le scénario n'est pas renvoyé en entier : le modèle l'a dans la conversation (le code renvoie la version **corrigée** par le validateur, pour que les reprises partent des bonnes couleurs et des bons côtés).

## Le message

```
Le validateur a refusé ces étapes : {liste des étapes, ex. s3, s5}.

Erreurs (type, étape.temps, éléments, message → suggestion) :
{une ligne par erreur, ex.
overlap s3.beats[1] [lbl_r, r5d]: 'lbl_r' and 'r5d' overlap -> move `r5d` 40 px down, or declare the overlap with `lbl_r` if wanted
calc s5.beats[0] [eq4]: 'eq4' says 6, computed 5 ((c - b) / a) -> 5 or {{(c - b) / a}}}

Corrige seulement ces étapes. Règles :
- Rends uniquement le JSON {"steps": [...]} avec les étapes corrigées, entières, dans l'ordre du plan, même `id` et même `kind`. Pas de texte autour.
- Ne change rien d'autre que ce qu'il faut pour corriger les erreurs : mêmes identifiants, mêmes phrases dites, mêmes éléments.
- Suis la suggestion quand elle est donnée (déplacement chiffré dans la figure, autre côté, valeur juste ou `{{…}}`).
- Le cahier range les blocs : ne donne jamais de position hors d'une figure. Un dessin qui ne tient pas : **agrandis la figure** (`w`, `h`, au plus 560 × 560, ou `"large": true` jusqu'à 904 de large, `"large": "plein"` jusqu'à 1552). Une formule trop large pour les calculs : **coupe-la** en deux `math` l'un sous l'autre.
- Une superposition voulue (étiquette sur une courbe, objet posé sur un autre) se déclare dans `overlaps` ; sinon déplace le dessin.
- Si la seule correction possible touche une autre étape (un dessin d'une étape précédente qui gêne) ou l'en-tête (variable, définition), rends aussi cette étape, ou l'en-tête entier sous la clé "header". Jamais plus de 3 étapes.
- Ne modifie pas une étape qui n'est pas dans la liste pour « améliorer » la leçon.
```

## Règles côté code (S08)

- Au plus **2 reprises** par scénario (seuil de la recette) ; à la 3e erreur, l'étape est retirée ou la leçon s'arrête proprement (à décider en S08).
- Les étapes rendues **remplacent** celles de même `id` ; l'en-tête rendu remplace l'en-tête. Puis nouvelle validation complète (une correction peut en casser une autre).
- En génération progressive, la reprise porte sur **une seule étape** (`validate_step`) : on renvoie l'erreur dès qu'elle arrive, l'élève continue sur les étapes déjà validées.
- Les erreurs `schema` sans `step` (en-tête) demandent de rendre `{"header": …}` seul.
