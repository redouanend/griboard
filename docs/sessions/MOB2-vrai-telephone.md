# MOB2 — Retours de Redouane sur son vrai iPhone (19/12)

Lis `docs/ETAT.md` (sections MOB1 et « 16/12 au soir ») et `docs/revue/MOB1-audit.md`. Les captures du téléphone (iPhone récent, Safari ou Chrome iOS, 393 × 852) sont dans `/home/claude/mob2-retours/` : regarde-les, ne les commite pas.

MOB1 a été validée en émulation, mais le vrai téléphone montre autre chose. Les captures valent plus que l'émulation.

## 1. Fenêtre « Avec qui tu veux travailler ? » (`2-choix-tuteur.png`)
- Le logo « Griboard » de la page passe **par-dessus** le haut de la fenêtre.
- Le bas est coupé : le bouton « C'est parti avec Inès » est tronqué, avec une zone vide sous la fenêtre.

À faire : fenêtre au-dessus de tout, hauteur en `dvh`, défilement interne, bouton toujours visible (collé en bas), zones sûres. Vérifie toutes les fenêtres du site de la même façon.

## 2. Leçon tenue droite (`3-lecon.png`)
- Les éléments autour du tableau sont restés **grands**, alors que la retouche du 16/12 (fin de `web/src/app/lecon/lecon.css`, « After MOB1 ») les réduisait à 34 px en émulation. Trouve pourquoi : sélecteur, ordre des règles, `!important` de MOB1, cache… Corrige pour que le vrai téléphone ait la taille réduite.
- Le texte du tableau est **minuscule** et il y a une **grande zone vide** sous le tableau. Le cadrage serré de MOB1 (`narrowView`, `web/src/lib/board/cadrage.ts`) ne semble pas s'appliquer : vérifie-le.
- Les boutons − et + **cachent le programme** (la carte « Au programme »).
- **Cadrage pendant l'écriture** (retour du 19/12, 19 h 20) : sur téléphone, la caméra montre parfois mal l'endroit où le tuteur écrit. Le trait qui s'écrit doit toujours être dans l'image et lisible : figure, formule longue, retour à la ligne, colonne de droite, programme. Ajoute un test qui vérifie, à chaque temps d'une leçon de démonstration, que la zone écrite est dans l'image en portrait.
- **Zoom vers le programme sur téléphone** : vérifie le zoom de la caméra quand elle va au programme (coche, étape suivante), et le zoom à la main sur le programme. Il doit rester lisible, et l'image ne doit pas se perdre.

## 3. Barres translucides (décision de Redouane)
En leçon sur téléphone, **après 3 s sans toucher l'écran**, les barres du haut et du bas passent à environ 30 % d'opacité. Un toucher les rend nettes. Elles restent nettes tant que :
- la barre de réponse attend l'élève ;
- le clavier est ouvert ;
- un menu ou une fenêtre est ouvert ;
- la leçon est en pause.

Pas de changement sur ordinateur.

## 4. Délai entre l'étape 1 et l'étape 2 (décision : mesurer puis écrire en avance)
Redouane a attendu longtemps sur « Je prépare la suite… » entre l'étape 1 et l'étape 2 (leçon « gradient descent », 19/12 vers 19 h 18).
1. **Mesurer** :
   - Retrace le chemin de la suite : écriture en avance des étapes (R47), déclencheurs, attentes, vérifications, voix.
   - Mesure en local avec les fournisseurs simulés en ajoutant des délais réalistes.
   - Écris un rapport court, `docs/revue/MOB2-delai.md`, qui dit où part le temps.
2. **Écrire en avance** : l'étape 2 doit commencer à s'écrire pendant que l'étape 1 se joue (et ainsi de suite), pour qu'elle soit prête à la fin de l'étape 1 dans le cas normal. Garde les garde-fous existants (vérifications, coût, re-plan).

Aucun appel réel aux API payantes.

## 5. Contrôle
- Mets à jour l'e2e `mob1-mobile`.
- Fais des captures avant/après sur 390 × 844 et 393 × 852, comme MOB1.
- `p2-defilement` et `lecon-nouvelle` doivent rester verts.
- Note dans `docs/ETAT.md` ce qui est fait et ce qui reste.
