# V2b — Banc réel V2 : 3 échecs à corriger (branche `v2b-parole`)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres, puis « Reste de V2 »), `docs/recherche/parler-d-abord.md` (§ 2 et 4). Banc réel de Redouane, 12/12 à 7 h 05, `banc_interventions --reel --mode parole --cas r2` (Haiku, escalade Sonnet), **6/9 tenus, 0 redemandé, 0,011 $** ; 1re phrase en 0,77 à 1,24 s (contre 1,4 à 2 s en mode décision) :

```
OK    sais_pas  r28-sais-pas              1.24/1.52 s (réparée : question finale retirée (la mini-étape écrite prend la parole)) | 'Pas de souci. Le taux se calcule en faisant f(3) moins f(1), le tout divisé par 3 moins 1.'
OK    taire     r28-jamais-taire          0.84/1.06 s | "Diviser par h, c'est calculer la pente : on regarde combien la courbe monte, f(a+h) moins "
ÉCHEC deux_sens r28-derivee-double        0.94/4.05 s (réparée : retour à l'étape 0 retiré (hors du plan); question « X ou Y ? » : nouveau programme, écriture mis de côté, attendre) | "Tu veux dire la dérivée seconde, c'est-à-dire la dérivée de la dérivée, ou tu parles d'une" | redemandée (2 appels pour les actions)
ÉCHEC replan    r28-autre-notion          0.78/1.02 s (réparée : question « X ou Y ? » : nouveau programme mis de côté, attendre) (escalade) | "Tu veux dire la dérivée seconde, ou la dérivée d'une fonction en un point, qu'on voit là m" | reprise attendre
ÉCHEC deux_sens r29-derivee-double-reel   0.00/0.92 s | '' | ne parle pas de seconde
OK    sais_pas  r29-sais-pas-indice-auto  0.81/0.95 s | 'Pas de souci.'
OK    taire     r29-attends-on-attend     0.77/0.89 s | …
OK    taire     r29-attends-pause-muette  1.03/1.22 s | …
OK    taire     r29-compris-reformule     1.06/0.69 s | …
```

1. **`r29-derivee-double-reel` : parole vide** (`''`, 0,00 s) : trouver pourquoi rien n'est dit (filtre qui retire tout ? réponse du modèle vide ? exception avalée ?) ; jamais de parole vide pour une vraie phrase (« souci technique » ne doit pas arriver non plus ici).
2. **`r28-autre-notion` : demande claire d'une autre notion** (« explique-moi la dérivée seconde ») transformée en question « X ou Y ? » : une demande sans ambiguïté doit replanifier (escalade Sonnet) ; « X ou Y ? » seulement si la demande a vraiment deux sens. Ajuster le prompt de la parole et la règle du code qui met le programme de côté.
3. **`r28-derivee-double` : 2 appels pour les actions et 4,05 s** : comprendre pourquoi (b) a été appelé deux fois (nouvel essai réseau ? escalade ?) et « retour à l'étape 0 » proposé ; le corriger pour 1 seul appel ; la parole « X ou Y ? » était bonne.
4. **`r29-sais-pas-indice-auto` : seulement « Pas de souci. »** : passe, mais vérifier que l'indice est bien écrit au tableau (mini-étape) et dit ; sinon, la parole doit porter l'indice.

Rejouer les 9 cas en simulé avec ces réponses réelles (fixtures) : 9/9. Aucun appel réel ; donne la commande du banc réel (≈ 0,01 $). API seulement (R32 tourne sur le site). CI au vert. Fin : ETAT, JOURNAL, résumé au format de `CLAUDE.md`.
