# SEC2 — Un compte par adresse réelle, `/scenario/preparer` limitée, CSP sans `unsafe-inline`

Branche `s-sec2`. Lis `docs/ETAT.md` (en-tête), puis `docs/revue/SEC1.md` (points 6, 16 et 17).

## Décision de Redouane (16/12, 9 h 30)
**Un compte par adresse réelle.** L'adresse e-mail est normalisée avant de chercher ou de créer un compte :
- pour `gmail.com` et `googlemail.com` (qui deviennent `gmail.com`), on retire ce qui suit le `+` et tous les points de la partie locale ;
- pour les autres domaines, on retire seulement ce qui suit le `+`.

Cette adresse normalisée est stockée et unique (migration avec une seule tête : la dernière de main est 0024). L'adresse affichée et utilisée pour envoyer les e-mails reste celle que l'élève a tapée.

Les comptes déjà créés en double ne sont jamais fusionnés automatiquement. Liste-les dans `/admin` ou dans un rapport.

Vérifie aussi la limite de comptes créés par IP (`COMPTES_PAR_IP_JOUR`) et applique-la à la connexion Google comme au lien par e-mail.

## Aussi
- **Point 16** : `POST /scenario/preparer` est public et sans limite. Ajoute une limite par IP et par compte, ou coupe la route en production si le site ne s'en sert pas.
- **Point 17** : retire `script-src 'unsafe-inline'` de la CSP. Mets un nonce par requête : Next sait le faire avec un middleware et l'en-tête CSP calculé dans Next, et Caddy ne doit pas en ajouter un second. Vérifie qu'aucune page ne casse : MathJax, le micro, Stripe Checkout (redirection) et Google Sign-In.

## Tests
- La normalisation, avec des cas Gmail et non Gmail.
- La création en double refusée : la connexion se fait sur le compte existant.
- Les limites.
- L'en-tête CSP sans `unsafe-inline`, plus l'e2e `s14-accueil` et `lecon-nouvelle` en build de production.

Lance pytest (`-n 2`), Vitest et build. La CI doit être verte. Fin de session selon CLAUDE.md.
