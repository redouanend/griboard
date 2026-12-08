# Session SN2 — Les gestes du tableau

Branche : `sn2-gestes` (partir de `main` à jour, après SN1). **4 points, ne pas grossir.** Aucune dépense.

## À lire
`docs/DECISIONS.md` : « Tri des idées naturel » (08/12), « Après S07c » (surlignage par étape), règle « barrer plutôt qu'effacer » du prompt v5. Code : le lecteur du cahier (`web/src/lib/board/`) et le dessin de la pointe du feutre.

## À faire
1. **L'effaceur** : quand l'élève demande de reprendre une partie (« Autrement », « recommence ce calcul ») ou recule dans la leçon, une brosse passe sur la zone concernée (≈ 0,6–0,9 s, animation locale, réduite si l'élève a demandé moins d'animations), puis le tuteur réécrit ; ce qui est effacé reste consultable dans l'historique. Rien côté modèle.
2. **Le feutre vivant** : entre deux écritures, la pointe **se déplace** visiblement d'un endroit à l'autre (trajet court, pas de téléportation) ; quand la voix parle d'un élément déjà écrit (`montrer`, surlignage), la pointe **tapote** l'élément ; un petit bruit de **capuchon** au changement de couleur (au volume du feutre, coupé avec lui).
3. **Rature et encadrement différé** : action de format pour barrer des termes qui s'annulent puis écrire le résultat, et pour revenir encadrer ou souligner un résultat **après** l'avoir expliqué ; règle courte dans le prompt (jamais d'erreur inventée). Validateur et tests.
4. **Figures pas à pas** : une figure se construit dans l'ordre (axes, graduations, courbe, points remarquables, étiquettes) au lieu d'apparaître d'un coup, au rythme de la voix ; durée bornée, même contenu. Tests.

## Fin de session
Comme dans `CLAUDE.md` (ETAT « SN2 faite », prochaine : SN3 ; JOURNAL ; ACTIONS « Après SN2 » : regarder une leçon et dire si c'est naturel ou trop chargé). Playwright : un fichier à la fois, API fermée ou simulée. CI verte.
