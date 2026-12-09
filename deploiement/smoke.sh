#!/usr/bin/env bash
# B0d: smoke test of the production stack with the real images (CI, .github/workflows/images.yml).
# Needs the images $GRIBOARD_REGISTRY/griboard-{api,web}:$GRIBOARD_VERSION on this machine (built
# just before, never pulled) and Docker. Everything simulated (fake providers), nothing paid.
# 1. deploie.sh (migrations, start, health) in a throwaway /srv/griboard; 2. the 3 services
# healthy and under their memory limits; 3. the official Caddy image with griboard.caddy;
# 4. backup and restore; 5. a broken version is rolled back by deploie.sh.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${GRIBOARD_REGISTRY:?}" "${GRIBOARD_VERSION:?}"
export GRIBOARD_DIR
GRIBOARD_DIR="$(mktemp -d)"
source "$ROOT/deploiement/scripts/commun.sh"
fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { echo "ok: $*"; }
HTTPS_PORT=18443
cleanup() {
  docker rm -f griboard-smoke-caddy >/dev/null 2>&1 || true
  compose down -v >/dev/null 2>&1 || true
}
trap cleanup EXIT

mkdir -p "$GRIBOARD_DIR/scripts"
cp "$ROOT/docker-compose.prod.yml" "$GRIBOARD_DIR/"
cp "$ROOT"/deploiement/scripts/*.sh "$GRIBOARD_DIR/scripts/"
cat >"$GRIBOARD_DIR/.env" <<V
POSTGRES_PASSWORD=$(openssl rand -hex 16)
GRIBOARD_REGISTRY=$GRIBOARD_REGISTRY
LLM_PROVIDER=simule
TTS_PROVIDER=fake
STT_PROVIDER=fake
EMAIL_PROVIDER=fake
GOOGLE_OAUTH_PROVIDER=fake
STRIPE_PROVIDER=fake
ADMIN_EMAILS=admin@exemple.fr
PUBLIC_URL=https://griboard.test
V

export DEPLOIE_SANS_PULL=1
"$GRIBOARD_DIR/scripts/deploie.sh" "$GRIBOARD_VERSION" || { compose logs; fail "first deployment"; }
ok "deploie.sh $GRIBOARD_VERSION (migrations, start, health)"

for _ in $(seq 40); do
  states="$(compose ps --format '{{.Service}}={{.Health}}' | sort | tr '\n' ' ')"
  [[ "$states" == "api=healthy postgres=healthy web=healthy " ]] && break
  sleep 3
done
[[ "$states" == "api=healthy postgres=healthy web=healthy " ]] || { compose ps; fail "health: $states"; }
ok "the 3 services are healthy: $states"
limits=0
for c in $(compose ps -q); do limits=$((limits + $(docker inspect -f '{{.HostConfig.Memory}}' "$c"))); done
(( limits > 0 && limits <= 1610612736 )) || fail "memory limits: $limits bytes"
ok "memory limits: $((limits / 1048576)) MB in all"
mapfile -t ids < <(compose ps -q)
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' "${ids[@]}"
curl -fsS "http://127.0.0.1:8100/health" | grep -q '"simulated":true' || fail "api not simulated"
curl -fsS "http://127.0.0.1:8100/health" | grep -q '"base":"ok"' || fail "api health without its database"
# B0f: on the public site (https://griboard.fr) a simulated sign-in or payment never starts
if out="$(timeout 90 docker run --rm -e PUBLIC_URL=https://griboard.fr -e GOOGLE_OAUTH_PROVIDER=fake \
  "$GRIBOARD_REGISTRY/griboard-api:$GRIBOARD_VERSION" 2>&1)"; then
  fail "the api started in production with simulated providers"
fi
grep -q "is simulated: the public site needs the real one" <<<"$out" || { echo "$out"; fail "refusal"; }
ok "the api refuses to start in production with simulated providers"
curl -fsS "http://127.0.0.1:3100/api/health" | grep -q '"status":"ok"' || fail "web -> api rewrite"
ok "site -> api inside the stack"
[[ "$(compose exec -T api id -u)" != 0 ]] || fail "the api runs as root"
[[ "$(compose exec -T web id -u)" != 0 ]] || fail "the site runs as root"
ok "api and site do not run as root"

cat >"$GRIBOARD_DIR/Caddyfile" <<C
{
	local_certs
	skip_install_trust
	https_port $HTTPS_PORT
	http_port 18080
	admin off
}
import /etc/caddy/griboard.caddy
C
docker run -d --name griboard-smoke-caddy --network host \
  -e GRIBOARD_API=127.0.0.1:8100 -e GRIBOARD_WEB=127.0.0.1:3100 \
  -v "$GRIBOARD_DIR/Caddyfile:/etc/caddy/Caddyfile:ro" \
  -v "$ROOT/deploiement/caddy/griboard.caddy:/etc/caddy/griboard.caddy:ro" caddy:2 >/dev/null
"$ROOT/deploiement/check-caddy.sh" "$HTTPS_PORT" || { docker logs griboard-smoke-caddy; fail "caddy"; }

"$ROOT/deploiement/check-sauvegarde.sh" || { compose logs --tail 40; fail "backup"; }
compose up -d --wait api web >/dev/null || fail "api and web after the restore"
ok "api and web healthy again after the restore"

# a version that does not start: deploie.sh must put the previous one back
for s in api web; do
  printf 'FROM %s\nCMD ["false"]\n' "$GRIBOARD_REGISTRY/griboard-$s:$GRIBOARD_VERSION" |
    docker build -q -t "$GRIBOARD_REGISTRY/griboard-$s:casse" - >/dev/null
done
if HEALTH_TRIES=8 "$GRIBOARD_DIR/scripts/deploie.sh" casse >"$GRIBOARD_DIR/casse.log" 2>&1; then
  fail "a broken version was deployed"
fi
grep -q "rollback ok: $GRIBOARD_VERSION" "$GRIBOARD_DIR/casse.log" || { cat "$GRIBOARD_DIR/casse.log"; fail "rollback"; }
grep -q "^GRIBOARD_VERSION=$GRIBOARD_VERSION$" "$GRIBOARD_DIR/.env" || fail "version after the rollback"
curl -fsS "http://127.0.0.1:8100/health" | grep -q '"status":"ok"' || fail "health after the rollback"
ok "a broken version is rolled back to $GRIBOARD_VERSION"
echo "SMOKE OK"
