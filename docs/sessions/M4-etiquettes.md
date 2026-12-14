# M4 — Aider Haiku à placer les étiquettes au lieu de refuser trois fois

Branche `s-m4-etiquettes`. Lis `docs/ETAT.md` (en-tête et entrée M3) et `docs/DECISIONS.md` (dernières lignes du 14/12). Banc à relire : `docs/recette/contenu/archives/visuel-2026-12-14/haiku-q10/` (`visuel-derivee` et `visuel-rag`).

**Session parallèle :** Q11 tourne en même temps (règles de question, tournures, niveau, phrase coupée). Ne touche qu'au placement et aux chevauchements.

## Constat
- **Dérivée** (échec). L'étape s5 est refusée après 3 reprises : `overlap beats[0]: 't_taux_h' and 'lbl_taux' overlap -> place lbl_taux on another side of sec, or increase gap`, puis `'lbla' and 'h_lbl' overlap`. En s3, c'est `'lbla' and 'lblb'`, puis `'cv' and 'lbl_mont'`.
- **RAG** (échec). L'étape s4 accumule les chevauchements d'étiquettes (`l_c`/`b_m`, `pick_ac`/`l_m`, `q_txt`/`msg`…). La dernière reprise déclare un `overlaps` sur un id inconnu (`l_m`), ce qui fait refuser le schéma. En s2, le JSON était aussi invalide (« Expecting ',' delimiter »).
- **Cône.** s6 : `'lvl2' and 'lbl_rw' overlap`.
- Haiku sait faire la figure, mais pas **trouver une place libre** pour une étiquette : il recopie la même position à chaque reprise.

## À faire
1. **Placer par le code quand c'est sûr.** Une étiquette ou un petit texte (`label`, un texte avec `at.near`) qui chevauche est déplacé par le code vers la première place libre autour de son ancre : les côtés de l'élément, puis un écart plus grand, et une flèche courte (`points_to`) si on s'éloigne trop.
   - Ça ne vaut **que** pour les étiquettes et les textes courts. Une forme, une courbe ou un bloc écrit garde le refus.
   - Chaque déplacement est noté au journal (`label moved`).
   - Le refus reste quand aucune place libre n'existe.
   - Vérifie que l'élément animé suit toujours son ancre (une étiquette liée à un point qui bouge).
2. **Quand le refus reste, le message propose une place précise** au lieu de « autre côté ou plus d'écart », par exemple « mets `lbl_taux` en `at: {near: sec, side: below, gap: 14}` : cette place est libre ».
3. **Un `overlaps` qui nomme un élément inconnu** n'est pas une erreur de schéma bloquante : l'id inconnu est retiré de la liste, et c'est noté au journal.
4. **JSON invalide** : regarde si la réparation des virgules ou guillemets manquants, qui existe peut-être déjà, couvre « Expecting ',' delimiter ». Sinon, ajoute une réparation simple et sûre, ou note pourquoi tu ne le fais pas.

## Tests
Tous simulés.
- Les chevauchements de la dérivée et du RAG, rejoués depuis l'archive : réglés par le code ou par un message précis.
- Une forme qui chevauche reste refusée.
- Une étiquette liée à un élément animé suit toujours son ancre.
- Les exemples faits main sont inchangés.

Puis : `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc`, et les e2e `lecon-cone` et `zones`, un fichier à la fois. CI verte. Fin de session selon CLAUDE.md.
