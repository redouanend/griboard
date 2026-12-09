# SG2 — Visite guidée par Gribou

Branche `sg2-visite`. Lire d'abord `docs/ETAT.md` (par lignes : `grep -n "^#"` puis `cut`, jamais en entier) et dans `docs/DECISIONS.md` la ligne « Visite guidée par Gribou » (09/12). S'appuyer sur les animations de SG1 (marcher et montrer). Ne pas grossir : 4 points.

1. **Proposition à la fin du premier tableau.** Sur la carte de fin du **premier** tableau terminé, Gribou dit bravo et propose de présenter les fonctionnalités : boutons « Vas-y » et « Pas la peine, t'inquiète ». Une seule fois par élève (gardé dans le navigateur ; clé prête pour le compte du bloc J). Relançable depuis le menu « ⋯ » (« Visite guidée »).
2. **La visite, étape par étape.** Gribou marche jusqu'à chaque élément, le pointe, dit une phrase courte (bulle + voix), puis passe au suivant ; boutons « Suivant » et « Arrêter », Échap arrête. Leçon : poser une question (barre du bas), main levée, « Détaille-moi ça » sur un bloc, Focus, menu « ⋯ » ; accueil : bulles des modes, Fichier, Lien ; Mes tableaux ; « Passer à Major ». Les éléments sont repérés par un attribut stable (`data-visite="…"`), jamais par leur texte. Un élément absent (écran étroit, menu fermé) est sauté ; un menu fermé est ouvert le temps de le montrer puis refermé.
3. **Phrases et voix en cache.** Une phrase par étape (complice, jamais condescendante, 15 mots au plus), dans un seul fichier de textes ; voix de Gribou pré-générée comme ses autres phrases (aucun coût récurrent ; en simulé dans les tests). Respecte « mouvements réduits » (Gribou apparaît à côté de l'élément sans marcher).
4. **Tests.** Vitest (une seule proposition, relance depuis « ⋯ », saut d'un élément absent) ; un e2e `e2e/sg2-visite.spec.ts` (fin du premier tableau simulé → « Vas-y » → 3 étapes → « Arrêter » ; second tableau : pas de proposition). Lancer seulement ce fichier et ceux des pages touchées, un à la fois.

Hors périmètre : changer les animations de SG1, les comptes. Aucun appel réel à une API payante.
