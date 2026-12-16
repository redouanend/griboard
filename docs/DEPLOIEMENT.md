# Mise en ligne de Griboard sur le VPS (griboard.fr)

_B0d, 09/12/2026. À suivre dans l'ordre pour le **premier déploiement** ; les sections « Au quotidien » servent ensuite. Les commandes de ton PC sont en **PowerShell** ; celles du VPS se tapent dans la session SSH (bash)._

## Vue d'ensemble

```
Navigateur ──HTTPS──> Caddy du VPS (partagé avec Carrieretudes, ports 80/443)
                       ├─ griboard.fr/api/*  ──> api  (127.0.0.1:8100, FastAPI, 1 processus)
                       └─ griboard.fr/*      ──> web  (127.0.0.1:3100, Next.js standalone)
                                                 api ──> postgres (réseau interne Docker, volume)
GitHub Actions : « images » construit les 2 images à chaque push (envoyées sur GHCR depuis main)
                 « deploy » (manuel) : SSH -> /srv/griboard/scripts/deploie.sh <version>
```

- **Rien n'est compilé sur le VPS** (4 Go) : il télécharge les images de `ghcr.io/redouanend/griboard-api` et `griboard-web`.
- Mémoire bornée : postgres 384 Mo, api 768 Mo, web 320 Mo (≈ 1,5 Go en tout) ; redémarrage automatique.
- Fichiers sur le VPS : `/srv/griboard/` = `docker-compose.prod.yml`, `.env` (secrets), `scripts/` (déploiement, sauvegarde, restauration), `sauvegardes/`. Le bloc Caddy est dans `/etc/caddy/griboard.caddy`.
- Le webhook Stripe de production est **`https://griboard.fr/api/stripe/webhook`** et le retour Google **`https://griboard.fr/api/auth/google/callback`** (Caddy retire `/api` avant l'API).

## 1. Avant de commencer

- [ ] Accès SSH au VPS (`ssh ubuntu@57.129.171.83` marche depuis ton PC).
- [ ] Domaine Resend `griboard.fr` vérifié (sinon les liens de connexion par e-mail ne partent pas).
- [ ] Ton `.env` local marche (fournisseurs, clés) : c'est la base du `.env` de production.

## 2. DNS (zone OVH de griboard.fr)

Dans l'espace client OVH → Noms de domaine → griboard.fr → Zone DNS :

| Type | Sous-domaine | Cible |
|---|---|---|
| A | _(vide)_ | `57.129.171.83` |
| A | `www` | `57.129.171.83` |
| AAAA | _(vide)_ et `www` | l'IPv6 du VPS, **seulement si elle est configurée** (sur le VPS : `ip -6 addr show scope global` ; rien d'affiché ⇒ pas d'AAAA) |

- Supprime les A/AAAA/CNAME d'OVH qui existent déjà pour `griboard.fr` et `www` (page de parking) ; **ne touche pas** aux enregistrements Resend (`resend._domainkey`, `send`, `rsend`, `_dmarc`) ni aux MX de Zimbra.
- Une AAAA fausse fait échouer le certificat HTTPS : dans le doute, pas d'AAAA.
- Vérifier depuis ton PC (quelques minutes à quelques heures) :
  ```powershell
  Resolve-DnsName griboard.fr -Type A
  Resolve-DnsName www.griboard.fr -Type A
  ```

## 3. Préparer le VPS (une fois)

Connecte-toi : `ssh ubuntu@57.129.171.83`.

**3.1 Docker.** `docker compose version` doit afficher **2.24 ou plus**. Sinon (ou si Docker manque), installe Docker depuis le dépôt officiel (https://docs.docker.com/engine/install/ubuntu/) ; ça ne touche pas aux conteneurs de Carrieretudes.

**3.2 Ce qui tourne déjà (Carrieretudes).** Note les réponses, elles disent quel cas de Caddy suivre (section 6) :
```bash
sudo ss -ltnp | grep -E ':(80|443|3100|8100)\b'
systemctl is-active caddy
docker ps --format '{{.Names}}  {{.Image}}  {{.Ports}}'
free -h; df -h /
```
Si 3100 ou 8100 sont pris, choisis d'autres ports libres (`GRIBOARD_WEB_PORT`, `GRIBOARD_API_PORT` du `.env`, section 4).

**3.3 Utilisateur de déploiement et dossier.**
```bash
sudo adduser --disabled-password --gecos "" griboard-deploy
sudo usermod -aG docker griboard-deploy
sudo install -d -o griboard-deploy -g griboard-deploy -m 750 /srv/griboard
```
(Être dans le groupe `docker` revient à être administrateur du VPS : la clé de cet utilisateur ne sert qu'au workflow de déploiement.)

**3.4 Clé SSH dédiée au déploiement** — sur ton PC :
```powershell
ssh-keygen -t ed25519 -f $HOME\.ssh\griboard_deploy -N '""' -C "github-deploy-griboard"
scp $HOME\.ssh\griboard_deploy.pub ubuntu@57.129.171.83:/tmp/griboard_deploy.pub
```
puis sur le VPS :
```bash
sudo install -d -o griboard-deploy -g griboard-deploy -m 700 /home/griboard-deploy/.ssh
sudo install -o griboard-deploy -g griboard-deploy -m 600 /tmp/griboard_deploy.pub /home/griboard-deploy/.ssh/authorized_keys
rm /tmp/griboard_deploy.pub
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub   # empreinte du VPS, pour l'étape 5
```
Essai depuis ton PC : `ssh -i $HOME\.ssh\griboard_deploy griboard-deploy@57.129.171.83 "docker ps"`.

## 4. Le `.env` de production

Écris-le sur ton PC **hors du dépôt** (ex. `$HOME\griboard-prod.env`), jamais dans git. Pars de ton `.env` local qui marche (mêmes fournisseurs, mêmes clés de modèles et de voix), puis change ou ajoute :

```ini
# Base (docker-compose.prod.yml construit DATABASE_URL : ne pas le mettre)
POSTGRES_PASSWORD=<openssl rand -hex 24, ou 48 caractères 0-9a-f>
ENV=production               # B0f : l'API refuse de démarrer si Google, Stripe ou l'e-mail sont simulés (fake)
PUBLIC_URL=https://griboard.fr
COOKIE_SECURE=true
IP_DEPUIS_PROXY=true
# Comptes
GOOGLE_OAUTH_PROVIDER=google
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
EMAIL_PROVIDER=resend
RESEND_API_KEY=re_...        # clé « griboard », envoi seulement
EMAIL_FROM=Griboard <no-reply@griboard.fr>
# Paiement (mode test jusqu'au jour J)
STRIPE_PROVIDER=stripe
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...  # celui du point de terminaison du Dashboard (section 8), PAS celui de `stripe listen`
# Garde-fous et alertes
ADMIN_EMAILS=<ton e-mail>
PLAFOND_JOUR_USD=20
ALERTE_SEUIL=20
ALERTE_FENETRE_MIN=10
ALERTE_PAUSE_MIN=60
# Images et ports (GRIBOARD_VERSION est ensuite réécrit par deploie.sh)
GRIBOARD_REGISTRY=ghcr.io/redouanend
GRIBOARD_VERSION=sha-<7 caractères>
GRIBOARD_API_PORT=8100
GRIBOARD_WEB_PORT=3100
```

À retirer s'ils y sont : `DATABASE_URL`, `DB_CREATE_ALL`, `API_INTERNAL_URL`, `DEV_ORIGINS`, `VOIX_CACHE_DIR`, `VIDEO_CACHE_DIR`, `RECETTE_DIR`, `VOIX_DIR` (l'image fixe les dossiers). Mot de passe Postgres : seulement des lettres et chiffres (il entre dans une URL). Puis :

```powershell
scp $HOME\griboard-prod.env ubuntu@57.129.171.83:/tmp/griboard.env
ssh ubuntu@57.129.171.83 "sudo install -o griboard-deploy -g griboard-deploy -m 600 /tmp/griboard.env /srv/griboard/.env; rm /tmp/griboard.env"
```

Le mot de passe Postgres ne se change plus ensuite (il est écrit dans la base au premier démarrage).

## 5. Secrets GitHub (environnement `production`)

Sur GitHub : dépôt → Settings → Environments → **New environment** `production` (tu peux cocher « Required reviewers » = toi : chaque déploiement attendra ton clic). Puis ses secrets, depuis ton PC (dans le dossier du dépôt) :

```powershell
gh secret set VPS_HOST --env production --body "57.129.171.83"
gh secret set VPS_USER --env production --body "griboard-deploy"
Get-Content -Raw $HOME\.ssh\griboard_deploy | gh secret set VPS_SSH_KEY --env production
ssh-keyscan -t ed25519 57.129.171.83 | ssh-keygen -lf -    # empreinte : la même qu'en 3.4 ?
ssh-keyscan -t ed25519 57.129.171.83 | gh secret set VPS_KNOWN_HOSTS --env production
```
Vérifie que l'empreinte de `ssh-keyscan` est celle du VPS (3.4) : c'est ce qui empêche un faux serveur de recevoir le déploiement. Aucun autre secret n'est nécessaire : le jeton qui lit les images sur GHCR est celui du workflow (il expire avec lui).

## 6. Caddy (bloc de site, sans casser Carrieretudes)

Le bloc est `deploiement/caddy/griboard.caddy` : `griboard.fr` et `www.griboard.fr` (redirection 301 vers la racine), HTTPS automatique, en-têtes de sécurité (HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy` ; la CSP vient du site, voir plus bas), compression zstd/gzip, `/api/*` vers l'API (corps jusqu'à 25 Mo, flux non bufferisé), le reste vers le site, filigrane de l'accueil gardé 1 h en cache. Il ne contient **aucune option globale** : il s'ajoute à côté du site de Carrieretudes.

Copie-le sur le VPS (depuis le dossier du dépôt) :
```powershell
scp deploiement\caddy\griboard.caddy ubuntu@57.129.171.83:/tmp/griboard.caddy
```

**Cas A — Caddy installé sur le VPS (`systemctl is-active caddy` répond `active`)** : le cas attendu.
```bash
sudo install -m 644 /tmp/griboard.caddy /etc/caddy/griboard.caddy
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.avant-griboard      # copie de secours
echo 'import /etc/caddy/griboard.caddy' | sudo tee -a /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile   # doit finir par « Valid configuration »
sudo systemctl reload caddy                                              # rechargement à chaud, Carrieretudes continue
curl -sI https://<domaine de Carrieretudes> | head -1                   # Carrieretudes répond toujours
```
Si `validate` échoue, ne recharge pas : remets la copie (`sudo cp /etc/caddy/Caddyfile.avant-griboard /etc/caddy/Caddyfile`) et colle l'erreur dans le chat. Tant que le DNS ne pointe pas sur le VPS, Caddy réessaie le certificat de griboard.fr sans gêner Carrieretudes.

**Cas B — Caddy dans un conteneur Docker (vu dans `docker ps`).** Le conteneur n'atteint pas le `127.0.0.1` du VPS. Dans le `.env` de Griboard : `GRIBOARD_BIND=172.17.0.1` (passerelle de Docker, pas exposée sur Internet). Dans le compose de Carrieretudes, service Caddy : monter le fichier (`- /etc/caddy/griboard.caddy:/etc/caddy/griboard.caddy:ro`), ajouter `GRIBOARD_API=172.17.0.1:8100` et `GRIBOARD_WEB=172.17.0.1:3100` à son `environment`, ajouter `import /etc/caddy/griboard.caddy` à son Caddyfile, puis `docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile` et `docker compose up -d caddy`. Si son réseau est `network_mode: host`, rien de tout ça : comme le cas A.

**Cas C — rien n'écoute sur 80/443.** Installer Caddy (https://caddyserver.com/docs/install#debian-ubuntu-raspbian), puis `/etc/caddy/Caddyfile` = la seule ligne `import /etc/caddy/griboard.caddy`, puis `sudo systemctl reload caddy`.

**Cas D — un autre serveur (nginx, Apache…) tient 80/443.** Arrête-toi et dis-le dans le chat : il faut décider de passer Carrieretudes sous Caddy (un seul Caddy pour les deux), à faire à part.

## 7. Premier déploiement

1. La branche B0d fusionnée dans `main`, le workflow **images** construit les images, fait l'essai de la pile de production (`deploiement/smoke.sh`) et les envoie sur GHCR (`sha-<7 caractères>` et `main`). Attendre qu'il soit vert :
   ```powershell
   gh run list --workflow images --branch main -L 1
   ```
2. Copier une fois les fichiers de sauvegarde (le workflow copie ensuite le compose et les scripts à chaque déploiement) :
   ```powershell
   scp deploiement\systemd\griboard-sauvegarde.service deploiement\systemd\griboard-sauvegarde.timer deploiement\systemd\griboard-alerte@.service ubuntu@57.129.171.83:/tmp/
   ```
3. Lancer le déploiement (manuel, jamais automatique) :
   ```powershell
   gh workflow run deploy -f version=sha-<7 caractères du commit de main>
   gh run watch
   ```
   ou GitHub → Actions → deploy → Run workflow. Il copie `docker-compose.prod.yml` et `deploiement/scripts/*.sh` dans `/srv/griboard`, puis `deploie.sh` : `docker compose pull`, sauvegarde avant migration (dès le 2e déploiement), `alembic upgrade head`, `up -d`, vérification de `/health` (API) et de `/` (site) ; **si ça échoue, il remet les images précédentes** et le workflow est rouge.
4. Sauvegarde quotidienne (sur le VPS) :
   ```bash
   sudo install -m 644 /tmp/griboard-sauvegarde.service /tmp/griboard-sauvegarde.timer /tmp/griboard-alerte@.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now griboard-sauvegarde.timer
   sudo systemctl start griboard-sauvegarde.service      # une première tout de suite
   ls -l /srv/griboard/sauvegardes/quotidien
   systemctl list-timers griboard-sauvegarde.timer
   ```
5. Voix en cache (phrases fixes des tuteurs et de Gribou) : le volume de production part vide. Soit copier le cache local (gratuit) :
   ```powershell
   scp -r api\voix-cache ubuntu@57.129.171.83:/tmp/voix-cache
   ```
   ```bash
   cd /srv/griboard && sudo docker compose -f docker-compose.prod.yml cp /tmp/voix-cache/. api:/data/voix-cache/ && rm -rf /tmp/voix-cache
   ```
   soit les régénérer (payant, quelques centimes) : `docker compose -f docker-compose.prod.yml exec api python -m app.scenario.cli voix relances --budget 0.10`.

## 8. Vérifier et brancher les services

- `https://griboard.fr` s'ouvre (cadenas), `https://www.griboard.fr/tableaux` renvoie sur `https://griboard.fr/tableaux`.
- En-têtes : `curl.exe -sI https://griboard.fr` montre `strict-transport-security`, `content-security-policy`, `x-content-type-options`, `referrer-policy`.
- `curl.exe -s https://griboard.fr/api/health` : `"status":"ok"`, `"base":"ok"` (B0f : l'API joint Postgres, sinon 503) et les vrais fournisseurs. Si l'API ne démarre pas et que son journal dit « is simulated: the public site needs the real one », une ligne `GOOGLE_OAUTH_PROVIDER`, `STRIPE_PROVIDER` ou `EMAIL_PROVIDER` manque au `.env`.
- **Google** (console, projet `griboard`, client « Griboard ») : origine JavaScript `https://griboard.fr`, URI de redirection **`https://griboard.fr/api/auth/google/callback`** (garder celle de localhost pour le dev). Puis « Continuer avec Google » sur le site. Tant que l'écran de consentement est « en test », seuls les utilisateurs test peuvent se connecter.
- **Stripe** (Dashboard, mode test d'abord) : Développeurs → Webhooks → Ajouter un point de terminaison **`https://griboard.fr/api/stripe/webhook`**, événements `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.updated` (B0h), `customer.subscription.deleted`, `charge.refunded` ; copier son secret de signature dans `STRIPE_WEBHOOK_SECRET` du `.env` du VPS, puis `cd /srv/griboard && docker compose -f docker-compose.prod.yml up -d --force-recreate api` ; « Envoyer un événement test » doit répondre 200. Le portail client garde l'URL de retour du site. Jour J : même chose avec les clés et un point de terminaison **live**.
- **E-mail** : lien de connexion par e-mail reçu (Resend vérifié).
- `/admin` avec ton e-mail : coût du jour.

## Au quotidien

**Déployer une nouvelle version** : fusionner dans `main`, attendre **images** vert, puis `gh workflow run deploy -f version=sha-<7>` (le résumé du workflow images donne la version). Le workflow n'accepte que `sha-…` (B0f : `main` est refusé, c'est une étiquette qui bouge). `deploie.sh` garde en plus les images en service sous l'étiquette `precedente` avant de tirer les nouvelles : le retour arrière marche même si l'on redéploie la même version.

**Revenir à une version précédente** : relancer **deploy** avec l'ancienne version `sha-…`. Les migrations ne sont jamais défaites : elles doivent rester **additives** (ajouter des colonnes ou tables, ne jamais en retirer dans la même version que le code qui cesse de s'en servir). En cas de migration ratée : restaurer la sauvegarde `sauvegardes/avant-deploiement/…` (ci-dessous).

**Sauvegardes** (`/srv/griboard/sauvegardes`, format `pg_dump -Fc`, vérifiées par `pg_restore --list`) : `quotidien/` garde les **7 derniers jours**, `hebdo/` les **4 derniers dimanches**, `avant-deploiement/` les 5 dernières, aucune de plus de 30 jours (B0g). Tous les jours à 3 h 40 (`systemctl status griboard-sauvegarde`).

**Copie hors du VPS** (B0g, décision du 09/12) : chaque nuit, juste après la sauvegarde, `scripts/hors-vps.sh` **chiffre** le fichier du jour sur le VPS (gpg, AES-256, phrase secrète dans un fichier) et l'envoie dans un conteneur **OVH Object Storage** (compatible S3, par l'image officielle `amazon/aws-cli` : rien à installer) ; les copies de plus de `SAUVEGARDE_S3_JOURS` jours (30) y sont effacées. Mise en place, une fois :
1. Espace client OVH → Public Cloud → Object Storage : créer un conteneur **S3** (ex. `griboard-sauvegardes`, région `GRA` ou `SBG`, **pas** à Londres comme le VPS) et un **utilisateur S3** avec une paire de clés (accès en lecture et écriture à ce conteneur).
2. Sur le VPS, la phrase secrète (à recopier aussi dans ton gestionnaire de mots de passe : **sans elle les copies sont illisibles**) :
```bash
sudo -u griboard-deploy sh -c 'umask 077; head -c 48 /dev/urandom | base64 > /srv/griboard/sauvegarde.cle'
sudo -u griboard-deploy cat /srv/griboard/sauvegarde.cle
```
3. Le fichier `/srv/griboard/sauvegarde.env` (lu seulement par la tâche de sauvegarde, jamais par les conteneurs ; `chmod 600`, propriétaire `griboard-deploy`) :
```bash
SAUVEGARDE_S3_BUCKET=griboard-sauvegardes
SAUVEGARDE_S3_ENDPOINT=https://s3.gra.io.cloud.ovh.net
SAUVEGARDE_S3_REGION=gra
AWS_ACCESS_KEY_ID=…
AWS_SECRET_ACCESS_KEY=…
SAUVEGARDE_CLE_FICHIER=/srv/griboard/sauvegarde.cle
SAUVEGARDE_S3_JOURS=30
```
4. Recopier les unités (`griboard-sauvegarde.service`, `griboard-alerte@.service`) et les scripts (`hors-vps.sh`, `alerte.sh`) comme en section 7, `sudo systemctl daemon-reload`, puis un essai : `sudo systemctl start griboard-sauvegarde && journalctl -u griboard-sauvegarde -n 20` doit finir par « copy out of the VPS s3://… ».

Sans `SAUVEGARDE_S3_BUCKET`, la sauvegarde se fait comme avant et le journal dit « no copy out of the VPS ».

**Alerte si une sauvegarde échoue** (B0g) : si la sauvegarde ou sa copie hors du VPS échoue, systemd lance `griboard-alerte@…` (`OnFailure=`) : `scripts/alerte.sh` envoie un e-mail par Resend (clé `RESEND_API_KEY` et `EMAIL_FROM` du `.env`) à `ALERTE_EMAIL` (sinon `ADMIN_EMAILS`), avec les 30 dernières lignes du journal de la tâche. Essai : `sudo systemctl start griboard-alerte@essai.service`.

**Restaurer une copie hors du VPS** : la télécharger (`docker run --rm -v /tmp:/w --env-file /srv/griboard/sauvegarde.env amazon/aws-cli:2.22.0 --endpoint-url https://s3.gra.io.cloud.ovh.net s3 cp s3://griboard-sauvegardes/quotidien/griboard-AAAA-MM-JJ.dump.gpg /w/`), puis `restaure.sh` avec le fichier `.gpg` et `SAUVEGARDE_CLE_FICHIER=/srv/griboard/sauvegarde.cle` : il le déchiffre d'abord.

Les sauvegardes locales restent sur le même disque que la base ; tu peux aussi en rapatrier une de temps en temps sur ton PC :
```powershell
scp "ubuntu@57.129.171.83:/srv/griboard/sauvegardes/hebdo/*" $HOME\griboard-sauvegardes\
```
(il faut que `ubuntu` puisse lire le dossier : `sudo -u griboard-deploy` ou `sudo cp` vers `/tmp` d'abord).

**Restaurer** (remplace tout le contenu de la base ; le site est coupé pendant l'opération) :
```bash
sudo -u griboard-deploy /srv/griboard/scripts/restaure.sh /srv/griboard/sauvegardes/quotidien/griboard-AAAA-MM-JJ.dump
```
Elle demande de taper « oui », refuse un fichier abîmé avant de toucher à la base, arrête `api` et `web`, **vide le schéma** puis restaure, le tout en une transaction (B0g : une table créée après la sauvegarde, par une migration ratée, ne reste pas), et les relance. Testée par `deploiement/check-sauvegarde.sh` (CI et `test-local.sh`).

**Erreurs.** L'API écrit chaque erreur en JSON dans `/data/journal/erreurs.jsonl` (volume `apidata`, 5 Mo × 4 fichiers) et envoie **un e-mail** (Resend) à `ALERTE_EMAIL` (ou `ADMIN_EMAILS`) quand il y en a `ALERTE_SEUIL` en `ALERTE_FENETRE_MIN` minutes, puis plus rien pendant `ALERTE_PAUSE_MIN` minutes. L'e-mail donne les premières lignes ; les traces sont dans le fichier :
```bash
cd /srv/griboard
docker compose -f docker-compose.prod.yml exec api tail -n 20 /data/journal/erreurs.jsonl
docker compose -f docker-compose.prod.yml logs --tail 100 -f api      # tout le journal (10 Mo × 3 par service)
docker stats --no-stream                                              # mémoire de chaque conteneur
```

**Changer le bloc Caddy** : recopier `griboard.caddy` dans `/etc/caddy/`, `sudo caddy validate …`, `sudo systemctl reload caddy` (section 6). Le workflow de déploiement n'y touche jamais.

**Changer le `.env`** : l'éditer (`sudo -u griboard-deploy nano /srv/griboard/.env`) puis `docker compose -f docker-compose.prod.yml up -d --force-recreate api`.

## Points techniques

- **CSP** (SEC2) : calculée par le site pour chaque page (`web/src/proxy.ts`, `web/src/lib/sec/csp.ts`), avec un **nonce par requête** : `script-src 'self' 'nonce-…' 'strict-dynamic'`, **sans `'unsafe-inline'`** pour les scripts (les styles le gardent : attributs `style=` du tableau). Next met le nonce sur ses propres scripts ; toutes les pages sont donc rendues à la demande (`app/layout.tsx` attend `connection()`, plus de `cacheComponents`). **Caddy n'en ajoute pas** (deux CSP s'appliqueraient toutes les deux). Le reste est `'self'` (Stripe et Google sont des navigations, pas des chargements), plus `wss://stt-rt.soniox.com` et `wss://api.mistral.ai` pour la reconnaissance vocale en flux.
- **HSTS** d'un an avec `includeSubDomains` (pas de `preload`) : tous les sous-domaines web de griboard.fr devront être en HTTPS.
- **Adresse du client** : Caddy remplace `X-Forwarded-For` par l'adresse réelle ; l'API lit la dernière (`IP_DEPUIS_PROXY=true`) pour ses limites par IP.
- **Un seul processus d'API** (bêta) : les limites et les leçons en cours sont en mémoire ; plusieurs processus demanderaient Redis.
- **Filigrane de l'accueil** : 4 fichiers statiques `web/public/filigrane/*.json` faits par `scripts/filigrane.py` (la CI vérifie qu'ils sont à jour ; après un changement des exemples ou de la mise en page : `cd api; uv run python ../scripts/filigrane.py`).
- **Tester sans le VPS** : la CI (workflow images) lance `deploiement/smoke.sh` avec les vraies images : les 3 services en bonne santé, les limites de mémoire, Caddy (image officielle, certificats locaux) avec tous les en-têtes et les routes `/api/stripe/webhook` et `/api/auth/google/callback`, sauvegarde et restauration, retour arrière d'une version cassée. Sous Linux sans Docker : `deploiement/test-local.sh`.
