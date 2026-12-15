# SV6 — Voix en flux (`VOIX_FLUX`) : jamais payée deux fois, coupure rattrapée, changement de tuteur

Branche `s-sv6-flux`. Lis `docs/ETAT.md` (entrées SV4 et SV5), puis `docs/revue/V5-relecture-1512.md` (points 3 et 7) et la preuve `docs/revue/v5-preuves/test_v5_flux.py`.

`VOIX_FLUX` est éteint par défaut. Ces deux défauts bloquent son allumage.

**Ne touche pas à `api/app/generation/fil.py`**, que N1a est en train de découper.

## À faire
1. **Point 3, phrase payée deux fois.** Un temps encore en flux est demandé une deuxième fois par le site, et un second flux payant part. Tant que le flux tourne, garder la phrase en cours dans `inflight` (ou `streaming[digest]`) : une deuxième demande se branche sur le même flux ou attend sa fin. Une phrase ne doit jamais donner plus d'un appel payant.
2. **Point 7A, flux coupé.** Si le flux casse après le premier morceau, l'adresse renvoyée au site ne doit pas mourir. Relancer la phrase entière, une fois, par le fournisseur de secours (`VOIX_SECOURS`) et la mettre en cache. Sinon, renvoyer une réponse claire, et le site joue la voix de secours ou le sous-titre seul.
3. **Point 7B, changement de tuteur.** Après un changement de tuteur (`switch`) en cours de leçon, recalculer `voice.flux` pour le nouveau tuteur.
4. Les deux tests de `test_v5_flux.py` deviennent de vrais tests, avec un fournisseur simulé (mock), et ils doivent passer.

## Tests
Lancer pytest (`-n 2`). Lancer Vitest si le site change. Tout reste simulé : aucun appel payant. CI verte. Fin de session selon CLAUDE.md.
