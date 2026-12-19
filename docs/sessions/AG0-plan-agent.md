# AG0 — Audit et plan : le tuteur devient un agent

Lis d'abord `docs/DECISIONS.md`, section « 19/12 21 h 10 — Le tuteur devient un agent ». Elle fixe le but et les choix de Redouane : relis-la avant chaque partie.

**Cette session n'écrit pas de code de production.** Elle produit un plan solide que les sessions suivantes (AG1, AG2…) exécuteront.

## 1. Audit de l'existant → `docs/revue/AG0-audit.md`
Lis le code par sections (grep, pas de lecture intégrale) :
- `api/app/generation/` : `fil.py`, `fil_*`, `parole.py`, `actes.py`, `actions.py`, `orders.py`, `settle.py`, `demandes.py`, `aparte.py`, `reprise.py`, `plan.py`, `queue.py`, `judge.py`, `loop.py`…
- `api/app/routes/generation.py`
- côté navigateur : `web/src/lib/lesson/` (`fil.ts`, `live.ts`, `orders.ts`, `reprise.ts`, `LessonScreen.tsx`…).

L'audit dit :
- **Le chemin d'un message de l'élève** aujourd'hui, de la voix ou du clavier jusqu'au tableau : chaque couche, chaque modèle, chaque règle.
- **Pourquoi ça résiste** : la liste des endroits où le programme ou une règle passe avant la demande de l'élève, avec le fichier et la fonction. Le cas « passe à la division » → « je dois finir quelque chose » doit être expliqué précisément.
- **Ce qu'on garde** (moteur du tableau, rendu, voix, cadrage, minutes, sécurité, garde-fous de coût, module d'adaptation), **ce qu'on remplace**, **ce qu'on retire**. Chaque élément a sa raison.
- Les tests et les bancs qui dépendent de ce qu'on retire.

## 2. Architecture de l'agent → `docs/recherche/AG0-agent.md`
- **Boucle** : à chaque message (et quand le programme avance seul), un appel avec l'état complet : contenu du tableau en résumé, programme et où on en est, derniers échanges, réponses attendues. Il renvoie de la parole (lue au fil de l'eau) et des appels d'outils exécutés dans l'ordre. Interruption immédiate. Ce qui se passe quand l'élève reparle pendant que l'agent travaille.
- **Outils** : nom, paramètres et effet de chacun, pour les 4 familles décidées (tableau, programme, schémas et figures, exercices), plus parler, attendre la réponse, reprendre. Comment les outils réutilisent le moteur du tableau existant (scènes, actes, zones, cadrage).
- **Haiku puis Sonnet** : quand Haiku passe la main (un outil « demander à Sonnet », ou des critères décidés par le code), le coût et la latence attendus, et le plafond de coût par leçon.
- **Déroulé sans parole** : comment le programme avance seul (étapes écrites en avance, ou écrites par l'agent juste avant), sans attente entre deux étapes.
- **Reprise après parenthèse** et **changement de sujet** : comment l'agent le décide et ce qu'il dit.
- **Sécurité** : le texte de l'élève reste une donnée ; outils bornés ; contenus interdits ; pas d'`eval`.
- **Minutes et coût** : décompte, budget par leçon, ce que coûte un message.
- **Interrupteur** : `TUTEUR_AGENT` en configuration plus l'admin ; les autres comptes gardent l'ancien système.
- **Mesure** : comment juger que c'est mieux. Propose un banc de conversations scénarisées : « passe à la division », « efface tout », « une question hors sujet puis reprise », « je veux changer de cours », « un exemple », « je n'ai pas compris »… Fournisseurs simulés dans les tests ; Redouane lance le banc réel.

## 3. Découpage → `docs/sessions/AG1.md`, `AG2.md`…
Des sessions courtes (moins de 150k tokens chacune), dans l'ordre, chacune avec son but, ses fichiers et ses tests. La première doit déjà donner une leçon utilisable derrière l'interrupteur, même avec peu d'outils.

## 4. Questions pour Redouane
À la fin de `AG0-agent.md`, liste les décisions qui restent, avec une option recommandée pour chacune.

Aucun appel réel aux API payantes. Mets à jour `docs/ETAT.md`.
