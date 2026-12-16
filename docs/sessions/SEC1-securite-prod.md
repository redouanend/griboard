# SEC1 — Sécurité du site en ligne : rien d'ouvert sans raison, pas d'abus possible

Branche `s-sec1-securite`. Lis `docs/ETAT.md` (en-tête), puis `docs/DEPLOIEMENT.md` (vue d'ensemble), puis `docs/revue/R2.md` si le prompt le demande (une ancienne revue). Le site est **en ligne depuis le 15/12** (https://griboard.fr, `ENV=production`) et des amis vont le tester.

## Ce que Claude a constaté en ligne (15/12, 22 h 55, requêtes sans être connecté)
- Bien : HSTS, CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy` et `Permissions-Policy` sont présents. `/api/admin/*` répond 401 sans compte.
- **`/api/docs`, `/api/redoc` et `/api/openapi.json` répondent 200** : la liste complète des routes est publique.
- **Les pages `/dev/voix`, `/dev/traces`, `/dev/banc`, `/dev/live` et `/dev/micro` répondent 200** en production.
- Des routes de développement existent dans l'API : `/scenario/recette/{num}`, `/scenario/banc`, `/scenario/banc/{dossier}/{lecon}`, `/generation/essai/redemarrage`, `/generation/fil/{id}/trace`, `/generation/fil/{id}/intervention/trace`, et d'autres. Il faut vérifier lesquelles sont joignables en production.
- L'en-tête `X-Powered-By: Next.js` est envoyé.

## À faire
1. **En production (`ENV=production`)** :
   - pas de `/docs`, `/redoc` ni `/openapi.json` dans l'API ;
   - toutes les pages `/dev/*` du site répondent 404 (en production seulement : les e2e locaux s'en servent) ;
   - toutes les routes de développement et de banc de l'API répondent 404, sauf celles dont la production a vraiment besoin. Justifie chacune de celles que tu gardes ;
   - plus d'en-tête `X-Powered-By` (`poweredByHeader: false`).

   Ajoute un test qui démarre l'application avec `ENV=production` et vérifie toutes ces réponses.
2. **Faire le tour des accès** (rapport `docs/revue/SEC1.md`, du plus grave au moins grave, avec le fichier, la ligne et un scénario d'attaque). Corrige tout ce qui est sûr et petit. Pour le reste, propose une session.
   - **Accès à ce qui appartient à un autre élève (IDOR)** : leçons (`fil/{id}`, état, traces, replay, voix de leçon), tableaux, cours (`course_spaces`), remarques, exports. Un élève connecté ne doit jamais lire ni modifier ce qui appartient à un autre, même avec l'identifiant. Les identifiants doivent être longs et aléatoires. Un replay partagé ne doit être lisible que s'il a été partagé exprès.
   - **Abus de coût** : comptes créés en boucle (`COMPTES_PAR_IP_JOUR`), e-mails jetables, liens de connexion envoyés en masse à des adresses de tiers (`MAGIC_LINKS_PER_HOUR`, par adresse et par IP), voix générées à la demande (`/voix/tuteurs/{id}/dire/{key}`, `bonjour?prenom=` : un prénom arbitraire donne-t-il un appel payant à chaque fois ?), interventions, lectures de documents, liens vidéo et texte. Vérifie que chaque chemin payant a une limite par compte **et** par IP, et qu'il reste sous `PLAFOND_JOUR_USD`.
   - **SSRF** : la fonction « Lien » (pages web, vidéos) ne doit jamais aller sur `localhost`, `127.0.0.0/8`, `10/8`, `172.16/12` (surtout `172.17.0.1`, où écoute l'API), `192.168/16`, `169.254/16` ou `::1`. Elle ne doit pas non plus suivre une redirection vers ces adresses, ni passer par une adresse DNS qui change entre la vérification et l'appel. Vérifie aussi la taille et le type des contenus.
   - **Fichiers envoyés** : taille, nombre de pages, type réel (pas seulement l'extension), PDF piégé, image énorme (bombe de décompression).
   - **Injection de consignes (prompt injection)** : le texte d'un PDF, d'une photo, d'une page web ou d'une réponse d'élève est toujours traité comme une donnée. Il ne peut ni changer le niveau, ni donner des minutes, ni sortir du cadre. Vérifie les délimiteurs.
   - **Sessions et cookies** : `Secure`, `HttpOnly`, `SameSite`, durée, déconnexion qui invalide côté serveur, et protection contre les attaques CSRF sur les routes qui écrivent.
   - **Stripe** : la signature du webhook est vérifiée, aucun événement n'est rejoué, et les minutes ne sont données qu'après un vrai paiement.
   - **Admin** : `ADMIN_EMAILS` n'est vérifié que côté serveur, et un e-mail non vérifié ne peut pas devenir admin. Un compte par lien e-mail prouve l'adresse, un compte Google aussi (claim `email_verified`) : vérifie-le.
   - **Secrets** : rien dans les journaux (clés, liens de connexion complets, jetons) ni dans les réponses d'erreur (pas de trace Python en production).
   - **En-têtes et CSP** : vérifie `connect-src` et les sources du micro. Pas de `unsafe-eval`.
3. N'ajoute **aucun** outil externe payant.

## Tests
- Un test par correction.
- pytest (`-n 2`), Vitest, build.
- Les e2e touchés, un fichier à la fois. Si les pages `/dev` sont coupées seulement en production, les e2e locaux continuent de marcher.
- CI verte. Fin de session selon CLAUDE.md, avec le rapport `docs/revue/SEC1.md`.
