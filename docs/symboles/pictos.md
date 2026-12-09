# Pictogrammes « imager les mots » (`pictos.json`)

Fichier : `api/app/scenario/symbols/pictos.json` (domaine `pictos`). Aperçu : `/dev/symboles`. Format : `docs/SCENARIO.md`, « Symboles ». Inventaire : `docs/recherche/symboles-par-domaine.md`, « Transverse : imager les mots ».

Règles de ce fichier :
- dessins originaux Griboard (licence « Griboard (dessin original) »), mêmes couleurs que `general.json` ; aucun emprunt à OpenMoji, Noun Project, ARASAAC ;
- gabarit d'environ 100 px ; origine = **sol, au milieu** pour ce qui est posé (bâtiments, véhicules, animaux, meubles), **centre** pour ce qui flotte ou se tient en main (lune, flocon, avion, poisson, abeille, horloge, clé, pièce, billet, pain, gâteau) ;
- pas de `path` : les courbes sont des polygones calculés, pour que `flip` marche partout ;
- `main` sur le remplissage qu'on peut changer par `use.fill` (couleur de la voiture, du pelage, de la couverture…) ;
- santé sans croix rouge ni croix verte (emblèmes protégés) : l'hôpital porte le panneau « H ».

Noms communs pris ici, à **réutiliser** par les autres domaines plutôt que redessinés : `maison`, `magasin`, `bateau`, `montagne`, `ordinateur`, `livre`, `horloge`, `piece`, `billet`. La lampe s'appelle `lampe_chevet` pour laisser `lampe` au symbole électrique (CEI).

## Lot 1 (P1, 40 pictos)

| Thème | Symboles (paramètres) |
|---|---|
| Lieux | `maison`, `ecole`, `hopital`, `magasin` |
| Transports | `velo`, `bus`, `train`, `avion`, `bateau` (la voiture et le camion sont dans `general.json`) |
| Nature et météo | `arbre` (espece : feuillu, sapin), `fleur`, `montagne`, `mer`, `lune`, `pluie`, `flocon`, `goutte`, `feu` (le soleil et le nuage sont dans `general.json`) |
| Animaux | `chien`, `chat`, `oiseau`, `poisson`, `vache`, `cheval`, `abeille` |
| Objets | `telephone`, `ordinateur`, `livre`, `horloge` (h, m), `sac`, `cle`, `lampe_chevet` (etat : eteinte, allumee), `lit`, `table`, `chaise` |
| Argent | `piece`, `billet` |
| Nourriture | `pomme`, `pain`, `gateau` (n parts, k colorées : fractions) |

## Lots suivants (prévus)

- Lot 2 (P1) : émotions en pictogrammes (visages), concepts et connecteurs (ampoule, ?, !, coche, croix, loupe, cible, engrenage, balance, cœur, cerveau, œil, sablier, globe, cadenas, lien, cycle), hasard (dé, urne et boules, cartes, roue).
- Lot 3 : famille, travail, sport, santé (sans emblème réservé), nourriture courante (suite).
- Lot 4 et suivants : corps humain, animaux (suite), plantes, ciel, objets du quotidien (suite), bâtiments et lieux (suite), véhicules (suite), outils.
- Accessoires du bonhomme dans `general.json` (stéthoscope, mallette, drapeau, micro, cartable) : avec accord préalable.
