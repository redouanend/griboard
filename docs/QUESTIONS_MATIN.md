# Questions à poser à Redouane au réveil (en questionnaire)

## Bibliothèque (B4, `docs/recherche/bibliotheque.md`)
1. Leçons tirées de Sésamath publiées elles-mêmes en CC BY-SA (le payant = tuteur, voix, tableau) ?
2. 3e cours : Active Calculus traduit, ou Sésamath Terminale spécialité ?
3. Sujets du brevet de maths corrigés par nous dès la petite option (≈ 20 €) ?
4. Relecture : tout, ou 1 leçon sur 5 + bouton « signaler une erreur » ?
5. Budget : ≈ 170 € maintenant, ≈ 700 € si les vues suivent ?
6. Physique-chimie écrite d'après les programmes, sans manuel source ?
7. Écrire aux auteurs d'Exo7 pour un accord commercial ?
8. Juriste avant la mise en ligne publique, ou après la bêta ?
9. Pays francophones de côté pour l'instant ?

## D3
- Lancer une fois `e2e-semaine` à la main pour voir sa durée ?
- Leçon démarrée avec une base lente et des CGU non acceptées : ouvrir aussi la fenêtre des CGU (aujourd'hui elle s'arrête avec le code `cgu`) ?

## P1
- Seuil d'alerte des escalades (12 %) réglable dans `.env` ?
- Une ligne `tts_calls` par phrase servie par le cache (au plus une par phrase et par leçon) : d'accord ?

## R19
- « Plein écran » dit au micro : le navigateur le refuse sans geste. Retirer l'ordre oral, ou répondre « Clique sur le bouton plein écran » ?
- Relire les phrases de confirmation (`api/config/tuteurs.toml`) puis les mettre en cache (`uv run python -m app.scenario.cli voix relances --budget 0.05`).

## Tests
- `test_r6_coupure_depart` échoue quand la machine est chargée (0,7 s au lieu de 0,6 s) : élargir le seuil ou le marquer comme lent ?

## Modes
- On garde nos noms « Je participe / J'écoute » (pas « Interactif / Exposé » d'ahaboard) ?

## Illustrations (I1, `docs/recherche/illustrations.md`)
1. Style : trait noir seul ou avec des aplats pâles ? Plutôt « crayon » ou « feutre » ?
2. As-tu une carte graphique avec au moins 13 Go de mémoire ? Sinon, d'accord pour créer un compte Cloudflare gratuit (génération FLUX.2 klein 4B, 0 €) ?
3. Budget : 0 € (environ 2 jours de travail), ou environ 8 $ (Gemini Flash Lite Image) si klein déçoit ?
4. La liste des 150 scènes te va ?
5. Qui relit les 150 images et leurs ancres (environ 3 h) ?
6. D'accord pour mélanger des personnages Open Peeps (CC0) avec des images générées ?
7. Génération en direct : plus tard ?
8. Animer des parties des images (aiguille, bille) dès la première version ?
- `test_r14_depart_robuste::test_a_start_right_after_a_restart_does_not_meet_the_warm_up[sqlite]` a aussi échoué une fois sous charge (vert seul) : même traitement que le test R6 ?
