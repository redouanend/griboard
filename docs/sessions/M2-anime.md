# M2 — Les variables déclarées doivent animer la scène (écriture au fil)

Branche `s-m2-anime`. Lis `docs/ETAT.md` (en-tête seulement) et, dans `docs/PROMPT_SCENARIO.md`, les sections 5 et 6 et l'exemple « Réservoir conique ». Utilise `grep -n "^#"` pour les repérer.

## Constat (banc visuel du 14/12, PC de Redouane, copies dans `docs/recette/contenu/archives/visuel-2026-12-14/`)
- **Cône, Opus.** L'en-tête déclare `vars: t` (0 à 56,5 min) et `defs: h, dhdt`, donc l'animation était prévue. Mais aucune étape n'en a tiré parti :
  - l'eau `tri_eau` est un polygone à coordonnées fixes ;
  - il n'y a pas de courbe h(t) ;
  - aucun `animate` ni `clock`.
- **Voiture, Opus.** 2 `animate` et 2 courbes liées : la seule réussite. Opus a aussi coûté **1,27 $ par leçon**, ce qui l'exclut.
- **Haiku.** 1 figure animée sur 6, aucune courbe liée.
- **Exemples faits main** (`cone-cahier.json`, `reservoir.json`). Ils passent les mêmes contrôles sans rien perdre. Le format et le lecteur savent donc faire : c'est l'écriture qui ne le fait pas.

**Hypothèse** : en écriture au fil (`generation/fil.py`), chaque étape est écrite seule. Le modèle qui écrit une étape ne voit pas assez, ou n'est pas assez poussé à utiliser les `vars`/`defs` déclarés dans l'en-tête. Rien ne vérifie qu'une variable déclarée sert vraiment.

## À faire
1. **Comprendre.** Trace ce que reçoit le modèle pour écrire une étape au fil :
   - l'en-tête (vars, defs) y est-il ?
   - l'exemple « Réservoir conique » et la règle « Scènes vivantes » y sont-ils ?
   - y a-t-il une consigne qui les contredit (par exemple « dessin court », un budget de dessins ou des positions en nombres) ?
   Note ce que tu trouves dans ETAT.
2. **Corriger par le code et le prompt, sans scène toute faite** (décision : le modèle doit animer seul).
   - Quand l'en-tête déclare une variable, l'étape qui dessine la scène doit lier au moins deux dessins à cette variable ou à ses `defs` (par exemple le niveau d'eau et un point ou une courbe `domain: [0, "t"]`), et une étape doit l'animer (`animate` ou `clock`).
   - Une variable déclarée qui n'est jamais liée ni animée à la fin de son étape de scène est un **refus à réparer**, avec un message qui dit quoi faire.
   - Rappelle au modèle de chaque étape les variables disponibles et ce qui leur est déjà lié.
   - Ne retire aucun mécanisme existant. Vérifie que les exemples faits main passent toujours sans perte (`banc_contenu` le mesure déjà).
3. Si l'en-tête ne déclare aucune variable alors que l'énoncé décrit une grandeur qui change (temps, remplissage, vitesse, position), le modèle du plan doit en déclarer une. Ajoute-le au prompt du plan (en-tête), sans détecteur de mots-clés fragile.
4. **Mesure.** Le coût par leçon ne doit pas monter de plus de 15 % environ. Estime-le avec les faux appels (tokens du prompt).

## Tests (simulés, aucun appel réel)
- Une étape de scène qui ignore une variable déclarée est refusée, avec un message clair.
- Une étape qui lie l'eau et la courbe à `t` et l'anime passe.
- Le prompt d'étape contient les variables et les liaisons existantes.
- Les exemples faits main sont inchangés.

Puis `pytest -q -x -n 4`, `ruff`, `tsc`, et les e2e `m1-banc` et `lecon-cone` (un fichier à la fois). CI verte. Fin de session selon CLAUDE.md, avec dans le résumé la commande Haiku du banc visuel à relancer.
