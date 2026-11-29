# Retours sur les captures de S04 (29/11/2026)

Relevés par Claude sur les 31 captures Playwright de S04 (3 exemples × 4 polices × 2 thèmes). Points 1 à 3 et 5 à 7 traités en **S05b** ; 4 décidé (police ronde, formules simples à la main) ; 8 en S06 ; 9 en S07.

## Indispensable
1. **Cadres de debug visibles** : chaque élément a un cadre pointillé et chaque zone un contour pointillé, dans les deux thèmes. Ils ne doivent apparaître qu'en mode développeur (case à cocher sur `/dev/lecteur`), jamais dans la leçon.
2. **Zones réservées dessinées** : le coin des miniatures (tableau 2 du pont) et le coin de la fiche s'affichent comme des blocs gris pleins. Un coin réservé reste invisible tant qu'il n'y a rien dedans ; la fiche repliée n'a pas de fond gris autour.
3. **Couleurs sombres ternes** : en thème sombre, les remplissages et surlignages deviennent « boueux » (camion orange → brun, surlignage jaune → kaki, fiche jaune → olive). Règle pour les versions sombres : garder la teinte **et la saturation**, viser une luminosité moyenne (pastel lumineux sur fond sombre), ne jamais assombrir un remplissage. La fiche collée sombre : papier jaune pâle désaturé lisible, texte foncé, ou carte gris-bleu clair ; à choisir pour qu'elle reste « papier ».

## Important
4. **Écart de style des formules** : MathJax (police TeX à empattements) tranche avec l'écriture manuscrite. À trancher avec Redouane (voir `docs/DECISIONS.md`).
5. **Signe moins** : « pente J'(w) = -4,0 » utilise un tiret ; afficher le vrai signe moins « − » dans les textes et les valeurs vivantes.
6. **Indices textuels en LaTeX** : `M_{max}` s'affiche en italique ; le prompt du modèle (S07) doit imposer `\text{max}` (ou `\max`) pour les indices qui sont des mots, et le validateur peut le signaler.
7. **Pont, tableau 2** : pas d'appuis dessinés sous la poutre ni de réactions sur ce tableau ; grand vide en haut à gauche. À reprendre dans `pont.json` (S05 ou S06).

## Pour plus tard
8. Shadows Into Light Two est plus fine et plus petite à l'œil que Kalam et Caveat : vérifier la lisibilité sur téléphone (S06) ; ajuster la taille par police si besoin (facteur d'échelle par police, mesuré par le validateur).
9. Mise en page du cône : colonne des calculs étroite et zone droite peu utilisée ; à revoir quand le modèle générera (S07), pas dans le lecteur.

## Restes après S05b (comparaison avec les références)
- Pont : treillis terne en thème sombre ; une formule encore en police TeX ; annotation « moment sous le camion » absente. → S06.
- Cône : pas de cote h vivante ; « vite… / …puis lent » réduit à « vite… ». → S06.
- Titres penchés et fiche en papier ligné → S05c.
- Le repère du cône a été réduit (h jusqu'à 8,5 ft, t jusqu'à 50 min) pour une ligne de rappel horizontale : le cône n'est jamais plein dans l'exemple, accepté (la référence montre aussi un remplissage partiel).
