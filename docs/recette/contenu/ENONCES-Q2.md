# Banc de contenu Q2 : 24 énoncés

_Écrits pour Q2 (12/12/2026), contenu original (rien copié d'un manuel ni d'un site). Six domaines,
trois niveaux (collège, lycée, supérieur), notions et exercices mélangés, tapés comme un élève les
taperait : certains très courts, d'autres un exercice précis avec ses nombres. Le niveau est dit
dans l'énoncé quand un élève le dirait ; la colonne `niveau` sert à la relecture (le site n'envoie
pas de niveau : le modèle le trouve, S13i). « Sup ingé » n'a pas de collège ni de lycée._

Lu par le banc : `cd api; uv run python -m app.scenario.cli contenu --enonces docs/recette/contenu/ENONCES-Q2.md`
(une ligne de tableau = une leçon ; `--seulement maths-lycee` prend aussi `maths-lycee-exo`).

À regarder en relisant (grille de `docs/recette/ENONCES.md`) : exactitude (calculs, faits),
niveau respecté (ni trop simple ni trop dur), figures utiles et justes, questions au bon moment,
indices qui aident sans donner la réponse, solution complète, durée.

| id | domaine | niveau | mode | énoncé |
|---|---|---|---|---|
| maths-college | Maths | collège | Mon exercice | Résoudre 3(x − 2) = 5x + 4. Je suis en 4e et je comprends pas comment on fait passer les x de l'autre côté |
| maths-lycee | Maths | lycée | Une notion | la dérivée c'est quoi concrètement ? on vient de commencer en 1re |
| maths-lycee-exo | Maths | lycée | Mon exercice | Terminale. On définit la suite (u_n) par u_0 = 2 et u_{n+1} = 0,5 u_n + 3. 1) Calculer u_1 et u_2. 2) On pose v_n = u_n − 6. Montrer que (v_n) est géométrique et donner sa raison. 3) En déduire u_n en fonction de n, puis la limite de (u_n). |
| maths-sup | Maths | supérieur | Mon exercice | L2 maths : diagonaliser la matrice A = [[4, 1], [2, 3]] (valeurs propres, vecteurs propres, matrices P et D) puis en déduire A^n |
| physique-college | Physique | collège | Une notion | masse et poids c'est pareil ? (3e) |
| physique-lycee | Physique | lycée | Une notion | La deuxième loi de Newton, terminale spé physique |
| physique-lycee-exo | Physique | lycée | Mon exercice | 1re spé : une résistance R = 220 Ω est montée en série avec une LED sur un générateur de 9,0 V. La tension aux bornes de la LED vaut 2,1 V. Calculer l'intensité du courant dans le circuit, puis la puissance dissipée par la résistance. |
| physique-sup | Physique | supérieur | Mon exercice | Prépa / L1. Un oscillateur amorti obéit à m ẍ + h ẋ + k x = 0 avec m = 0,50 kg, k = 200 N/m et h = 2,0 kg/s. 1) Calculer la pulsation propre ω₀ et le facteur de qualité Q. 2) Quel est le régime ? 3) Calculer la pseudo-période. |
| chimie-college | Chimie | collège | Une notion | différence entre un atome et une molécule (4e) |
| chimie-lycee | Chimie | lycée | Une notion | le tableau d'avancement, je comprends rien à x max et au réactif limitant (1re) |
| chimie-lycee-exo | Chimie | lycée | Mon exercice | Seconde. On dissout 2,0 g de sulfate de cuivre anhydre CuSO₄ dans de l'eau pour obtenir 250 mL de solution. M(CuSO₄) = 159,6 g/mol. 1) Calculer la quantité de matière de soluté. 2) Calculer la concentration molaire de la solution. 3) Quel volume de cette solution faut-il prélever pour préparer 100 mL d'une solution à 0,010 mol/L ? |
| chimie-sup | Chimie | supérieur | Mon exercice | L1 chimie : calculer le pH d'une solution d'acide éthanoïque à 0,10 mol/L (pKa = 4,8). Justifier les approximations faites et les vérifier. |
| svt-college | SVT | collège | Une notion | la photosynthèse |
| svt-lycee | SVT | lycée | Une notion | méiose et brassage génétique, terminale spé SVT |
| svt-lycee-exo | SVT | lycée | Mon exercice | Terminale. Chez la drosophile, on croise une lignée pure aux ailes longues et yeux rouges avec une lignée pure aux ailes vestigiales et yeux pourpres. Toute la F1 a des ailes longues et des yeux rouges. On croise ensuite une femelle F1 avec un mâle double récessif et on obtient 1 000 mouches : 410 ailes longues yeux rouges, 405 ailes vestigiales yeux pourpres, 92 ailes longues yeux pourpres, 93 ailes vestigiales yeux rouges. Les deux gènes sont-ils indépendants ou liés ? Expliquer les résultats. |
| svt-sup | SVT | supérieur | Une notion | Le potentiel d'action : comment il naît et comment il se propage le long d'un axone (L2 bio) |
| info-college | Informatique | collège | Une notion | c'est quoi un algorithme ? on fait du Scratch en 5e |
| info-lycee | Informatique | lycée | Mon exercice | NSI 1re : écrire en Python une fonction maximum(liste) qui renvoie le plus grand élément d'une liste non vide sans utiliser max(). Combien de comparaisons fait-elle pour une liste de n éléments ? |
| info-sup | Informatique | supérieur | Une notion | pourquoi le tri fusion est en n log n ? (L2 info) |
| info-sup-sql | Informatique | supérieur | Mon exercice | BUT info 1re année, bases de données. Tables : Etudiant(id, nom, promo), Cours(id, intitule, credits), Inscription(id_etudiant, id_cours, note). Écrire une requête SQL qui donne, pour chaque étudiant de la promo 2026, son nom et sa moyenne, en ne gardant que ceux qui ont au moins 3 notes, du meilleur au moins bon. |
| inge-sup-proba | Sup ingé | supérieur | Mon exercice | École d'ingé 1re année, probas. Une machine produit une pièce défectueuse avec une probabilité 0,03, indépendamment des autres. On prélève 200 pièces et on note X le nombre de pièces défectueuses. 1) Quelle est la loi de X ? Donner E(X) et V(X). 2) Par quelle loi de Poisson peut-on l'approcher et pourquoi ? 3) Calculer P(X ≤ 4) avec cette approximation. |
| inge-sup-signaux | Sup ingé | supérieur | Une notion | la transformée de Fourier intuitivement, et pourquoi le spectre d'un signal carré n'a que des harmoniques impaires (école d'ingé) |
| inge-sup-elec | Sup ingé | supérieur | Mon exercice | Filtre RC passe-bas avec R = 1,0 kΩ et C = 100 nF, sortie aux bornes du condensateur. 1) Établir la fonction de transfert H(jω). 2) Calculer la fréquence de coupure. 3) Calculer le gain en dB à 10 kHz. 4) Tracer le diagramme de Bode asymptotique du gain. (école d'ingé) |
| inge-sup-auto | Sup ingé | supérieur | Mon exercice | Automatique, école d'ingé : un système du premier ordre a pour fonction de transfert H(p) = 5 / (1 + 0,2 p). On lui applique un échelon d'entrée de 2 V. Donner la valeur finale de la sortie, la constante de temps, le temps de réponse à 5 %, et tracer l'allure de s(t). |
