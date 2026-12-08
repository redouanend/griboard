# Session SN1 — Une voix plus naturelle

Branche : `sn1-voix` (partir de `main` à jour, après S14f). **4 points, ne pas grossir.** Aucune dépense dans les tests ni pendant la session (voix et modèles simulés).

## À lire
`docs/DECISIONS.md` : « Tri des idées naturel » (08/12) et « Un peu plus d'espace entre les phrases ». Code : le lecteur de voix de la leçon et le texte envoyé à la voix (chercher `VOIX_PAUSE_S`, la normalisation des formules faite en S13z2).

## À faire
1. **Pauses selon le sens** : le silence après une phrase dépend de ce qui vient d'être dit : court entre deux idées liées (≈ 0,15–0,3 s), plus long après une définition (≈ 0,5 s), avant un résultat ou une question (≈ 0,7 s). Le type vient de ce que le lecteur sait déjà (temps suivi d'un encadré, d'un « À toi », d'un titre) ; sinon un champ facultatif du temps, sans grossir le prompt. Pauses réglables par configuration, tests.
2. **Synthèse par groupes de sens** (2 à 4 phrases d'un même temps dites en un appel, mots horodatés gardés) derrière un réglage **désactivé par défaut** ; une interruption coupe toujours au bon mot. Préparer une série d'écoute à l'aveugle sur `/dev/voix` (phrase par phrase contre groupes, 4 tuteurs, avec formules et questions) et sa commande `cli` avec un plafond de budget, **à lancer par Redouane** (ACTIONS).
3. **Formules et unités dites par le code** : compléter la conversion en français oral avant la voix (fractions, puissances, racines, unités composées, intervalles, parenthèses), sans changer le texte affiché. Tests sur les énoncés de la recette.
4. **Réactions courtes sans répétition** : les réactions en cache (tuteurs et Gribou) choisies selon le contexte, jamais la même deux fois de suite ni plus d'une fois sur les 5 dernières ; « savoir se taire » : pas de réaction quand l'élève n'a rien dit d'important. Tests.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « SN1 faite », prochaine : SN2 ; JOURNAL ; ACTIONS « Après SN1 » : écoute à l'aveugle, réglage des pauses à l'oreille, coût par minute avant / après). Playwright : un fichier à la fois, API fermée ou simulée. CI verte.
