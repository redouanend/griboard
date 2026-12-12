# V1 (étude) — « Parler d'abord, agir ensuite » (branche `v1-etude`, docs seulement)

Lis `CLAUDE.md`, `docs/ETAT.md` (titres), `docs/DECISIONS.md` section « 12/12, 6 h 30 », `docs/retours/essai-1212/RETOURS.md` et `RETOURS-6h.md`, `docs/recherche/ahaboard-1112.md` (fluidité), puis le code des interventions (`api/app/generation/judge.py`, `demandes.py`, `referent.py`, `coherence.py`, `fil.py`, routes `/intervention`, `/bloc`, `/ordre`) par grep.

Problème : chaque phrase de l'élève doit aujourd'hui produire une décision structurée (intentions, porte, reprise, revenir, actions, écrire…) contrôlée par une trentaine de règles ; un écart → refus et redemande. Résultat : lent et raide (essai : 4 redemandes sur 10, réponses prudentes).

Écris `docs/recherche/parler-d-abord.md` (court, lisible, en français) :
1. Inventaire : chaque champ de la décision et chaque contrôle qui peut refuser, avec ce qu'il protège ; lesquels sont indispensables (sécurité, cohérence du tableau) et lesquels peuvent devenir une réparation par le code ou disparaître.
2. Architecture proposée : (a) réponse orale libre en flux dès les premiers mots (petit prompt, contexte de l'étape et de l'historique) ; (b) actions décidées à part et en parallèle (petit schéma : `tableau`, `naviguer`, `replanifier`, `attendre_reponse`), exécutées après ou pendant la parole ; (c) le code répare, ne refuse plus que pour la sécurité. Montrer comment chaque retour des essais du 12/12 serait traité.
3. Modèles : Haiku pour (a) et (b) ? Sonnet pour (b) seulement ? Coût et délai estimés par intervention (sources : prix actuels déjà dans `docs/recherche/`).
4. Plan en 2 ou 3 sessions (noms, périmètre, risques, comment garder les tests et le banc).

Aucune modification du code. Aucun appel réel. Pousse la branche, résumé final au format de `CLAUDE.md`.
