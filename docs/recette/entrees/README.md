# Fichiers d'entrée pour la recette (S09 et suivantes)

**R24 (11/12/2026)** : le dépôt devient public. Les supports de cours de l'école (TD, notes, cours de 40 pages) et la photo d'un contrôle d'une autre école ne sont **plus dans le dépôt** (retirés de tout l'historique, ignorés par git). Redouane les garde chez lui, dans `docs/recette/entrees-locales/` (dossier ignoré par git : jamais commité), pour les essais réels à la main.

Les tests n'en dépendent plus : ils utilisent des **documents d'essai fabriqués par nous** (contenu original), écrits par `api/tests/fixtures/documents/fabriquer.py` et commités dans `api/tests/fixtures/documents/` :

| Fichier d'essai (`api/tests/fixtures/documents/`) | Pages | Remplace (chez Redouane, `entrees-locales/`) | Sert à tester |
|---|---|---|---|
| `td-un-exercice-4-pages.pdf` | 4 | `td1-exercice-6.pdf` | Un exercice seul suivi de diapositives de cours (dont une avec une figure) → 1 exercice, la leçon démarre directement |
| `td-un-exercice-3-pages.pdf` | 3 | `td1-exercice-7.pdf` | Un exercice seul (perte logistique) puis du cours |
| `td-deux-exercices-7-pages.pdf` | 7 | `td1-exercices-6-et-7.pdf` | Deux exercices et trois blocs de cours → carte où l'élève choisit |
| `td-complet-24-pages.pdf` | 24 | `td1-complet-24-pages.pdf` | Un TD entier (S13k) : 8 exercices, 14 pages avec une figure ; le texte des 24 pages est lu, 10 pages au plus en image |
| `notion-5-pages.pdf` | 5 | `notion-error-analysis.pdf` | Une note de cours (biais-variance) en mode « Une notion » ; page 3 avec une figure |
| `cours-40-pages.pdf` | 40 | `examen/cm3-trees-bagging-boosting.pdf` (et `cm4-neural-networks.pdf`, 45 pages) | Long cours pour **Mon cours** (ex Mon examen) : plan, une leçon par chapitre |
| `photo-sujet-sans-figure.jpg` | 1 photo | `cc-architecture-l3-eea.jpg` | Sujet dont la Figure 1 n'est pas sur la photo (S13k2) |

Les lectures que les tests donnent au modèle simulé pour les trois extraits de TD sont dans `api/tests/fixtures/s09c-lectures.json` (écrit par le même script). Pour refaire les fichiers : `cd api; uv run python tests/fixtures/documents/fabriquer.py` (même sortie à chaque fois).

Restent ici, créés par nous pour S10 :

| Fichier | Pages | Sert à tester |
|---|---|---|
| `physique-chute-libre-projectile.docx` | 2 | Word (physique, Terminale) : cours + tableau + formules, exemple résolu, 2 exercices, correction de l'exercice 1 → classement des blocs, carte de choix |
| `economie-elasticite-prix.pptx` | 6 diapos | PowerPoint (économie, L1) : cours, exemple chiffré en tableau, 2 exercices, correction de l'exercice 1 |

Photos prises au téléphone et vrais documents de cours : dans `docs/recette/entrees-locales/` (non suivi par git), jamais ici.
