# FIA1 — Fiabilité : minutes rendues si la leçon casse au milieu, test « lecon-cone »

Lis `docs/ETAT.md` (section « 16/12 au soir »), puis seulement ce qui est cité ici.

## Contexte
Le 16/12, une panne a bloqué toutes les leçons en production. Depuis, un échec **au départ** ou **à la lecture** du document rend les minutes : `temps.refund_failure` (`api/app/accounts/temps.py`), `temps_routes.failed` (`api/app/routes/temps.py`), appelés dans `api/app/routes/generation.py`. Tests : `api/tests/test_echec_minutes.py`.

Règle de Redouane : **en cas d'échec, aucune minute ne doit être enlevée après le moment de l'erreur.**

## À faire
1. **Échec au milieu d'une leçon.** Repère tous les chemins où une leçon déjà lancée s'arrête par une erreur de notre côté :
   - une étape suivante qui ne s'écrit pas (flux « suite », re-plan, apartés, exercice supplémentaire, correction) ;
   - une coupure du flux ;
   - toute fin `echec` ou équivalente envoyée au navigateur.

   Pour chacun, appelle `temps_routes.failed` (ou une variante qui garde ce qui a été montré) au moment de l'erreur. Le navigateur doit aussi arrêter d'envoyer du temps pour cette leçon après l'erreur (`web/src/lib/lesson/` : rapports `/temps/lecon`). Ce qui a été vu avant l'erreur reste dû. Ne touche pas aux échecs de l'élève (une mauvaise réponse n'est pas une erreur).
2. **Tests** : un test par chemin (pytest), et un test Vitest sur l'arrêt des rapports côté navigateur.
3. **e2e `lecon-cone`** : le cas « computer › full page… played to the end » dépasse 180 s, déjà sur `main` avant MOB1. Trouve la cause (lenteur réelle, attente mal ciblée, scénario trop long) et corrige-la sans augmenter le délai si possible. Les 4 cas doivent passer, et `mob1-mobile` doit rester vert.
4. Note dans `docs/ETAT.md` ce qui est fait et ce qui reste.

## Hors périmètre
Aucun changement visible pour l'élève, sauf l'arrêt du décompte. Pas de migration sauf si c'est indispensable (dis pourquoi).
