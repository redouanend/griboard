#!/usr/bin/env bash
# B0d: the production stack run WITHOUT Docker (a machine where the images cannot be pulled):
# Postgres 16 (initdb), the API as its image runs it (production dependencies only, migrations,
# uvicorn), the site from the `standalone` build, then the backup scripts and the restore.
# With CADDY=<path of an installed caddy>, also the real site block (local certificates).
# Everything simulated, nothing paid. Linux only. The same checks with the real images and the
# official Caddy image: deploiement/smoke.sh (CI, .github/workflows/images.yml).
#   (cd web && NEXT_STANDALONE=1 npm run build) && deploiement/test-local.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PGBIN="${PGBIN:-$(ls -d /usr/lib/postgresql/16/bin 2>/dev/null || dirname "$(command -v initdb)")}"
PG_PORT="${PG_PORT:-55432}" API_PORT="${API_PORT:-18100}" WEB_PORT="${WEB_PORT:-13100}"
HTTPS_PORT="${HTTPS_PORT:-18443}" HTTP_PORT="${HTTP_PORT:-18080}"
WORK="$(mktemp -d)"
PIDS=()
RUN_PG=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null || true; done
  "${RUN_PG[@]}" "$PGBIN/pg_ctl" -D "$WORK/pg" stop -m fast >/dev/null 2>&1 || true
  rm -rf "$WORK"
}
trap cleanup EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { echo "ok: $*"; }
wait_url() { for _ in $(seq 60); do curl -fsS -o /dev/null "$@" 2>/dev/null && return 0; sleep 1; done; return 1; }

# --- postgres (initdb refuses root: a throwaway user then)
if [[ "$(id -u)" == 0 ]]; then
  id gbpgtest >/dev/null 2>&1 || useradd -M gbpgtest
  chown gbpgtest "$WORK"
  RUN_PG=(runuser -u gbpgtest --)
fi
"${RUN_PG[@]}" "$PGBIN/initdb" -D "$WORK/pg" -U griboard --auth=trust -E UTF8 --locale=C.UTF-8 >/dev/null
"${RUN_PG[@]}" "$PGBIN/pg_ctl" -D "$WORK/pg" -l "$WORK/pg/log.txt" \
  -o "-p $PG_PORT -k $WORK -c listen_addresses=127.0.0.1" start >/dev/null
for _ in $(seq 30); do "$PGBIN/pg_isready" -q -h 127.0.0.1 -p "$PG_PORT" && break; sleep 1; done
"$PGBIN/createdb" -h 127.0.0.1 -p "$PG_PORT" -U griboard griboard
ok "postgres 16 on $PG_PORT"

# --- api: production dependencies only, migrations, then uvicorn as in api/Dockerfile
export UV_PROJECT_ENVIRONMENT="$WORK/venv"
(cd "$ROOT/api" && uv sync --frozen --no-dev --quiet)
"$WORK/venv/bin/python" -c "import pytest" 2>/dev/null && fail "dev tools in the production venv"
ok "no dev tools in the production dependencies"
export DATABASE_URL="postgresql+psycopg://griboard@127.0.0.1:$PG_PORT/griboard"
export LLM_PROVIDER=simule TTS_PROVIDER=fake STT_PROVIDER=fake EMAIL_PROVIDER=fake \
  GOOGLE_OAUTH_PROVIDER=fake STRIPE_PROVIDER=fake LIVE_ENABLED=false \
  PUBLIC_URL=https://griboard.test IP_DEPUIS_PROXY=true \
  ERREURS_FICHIER="$WORK/data/journal/erreurs.jsonl" \
  VOIX_CACHE_DIR="$WORK/data/voix-cache" VIDEO_CACHE_DIR="$WORK/data/video-cache"
(cd "$ROOT/api" && "$WORK/venv/bin/alembic" upgrade head >"$WORK/alembic.log" 2>&1) \
  || { cat "$WORK/alembic.log"; fail "migrations"; }
ok "migrations (alembic upgrade head)"
(cd "$ROOT/api" && exec "$WORK/venv/bin/uvicorn" app.main:app --host 127.0.0.1 \
  --port "$API_PORT" --workers 1 --no-server-header >"$WORK/api.log" 2>&1) &
PIDS+=($!)

# --- web: the standalone server, as in web/Dockerfile
SA="$ROOT/web/.next/standalone"
[[ -f "$SA/server.js" ]] || fail "no $SA/server.js (cd web; NEXT_STANDALONE=1 npm run build)"
mkdir -p "$WORK/web"
cp -r "$SA/." "$WORK/web/"
cp -r "$ROOT/web/.next/static" "$WORK/web/.next/static"
cp -r "$ROOT/web/public" "$WORK/web/public"
(cd "$WORK/web" && NODE_ENV=production HOSTNAME=127.0.0.1 PORT="$WEB_PORT" \
  NODE_OPTIONS=--max-old-space-size=192 exec node server.js >"$WORK/web.log" 2>&1) &
PIDS+=($!)

wait_url "http://127.0.0.1:$API_PORT/health" || { cat "$WORK/api.log"; fail "api health"; }
curl -fsS "http://127.0.0.1:$API_PORT/health" | grep -q '"status":"ok"' || fail "api health body"
ok "api /health"
wait_url "http://127.0.0.1:$WEB_PORT/" || { cat "$WORK/web.log"; fail "web"; }
ok "web / (standalone server)"
curl -fsS "http://127.0.0.1:$WEB_PORT/filigrane/cone.json" | grep -q '"layout"' || fail "watermark"
ok "watermark /filigrane/cone.json served by the site"

# --- caddy (optional here; always in the CI smoke test)
if [[ -n "${CADDY:-}" ]]; then
  cat >"$WORK/Caddyfile" <<C
{
	local_certs
	skip_install_trust
	http_port $HTTP_PORT
	https_port $HTTPS_PORT
	admin off
	storage file_system $WORK/caddy
}
import $ROOT/deploiement/caddy/griboard.caddy
C
  GRIBOARD_API="127.0.0.1:$API_PORT" GRIBOARD_WEB="127.0.0.1:$WEB_PORT" \
    "$CADDY" run --config "$WORK/Caddyfile" --adapter caddyfile >"$WORK/caddy.log" 2>&1 &
  PIDS+=($!)
  "$ROOT/deploiement/check-caddy.sh" "$HTTPS_PORT" \
    || { cat "$WORK/caddy.log"; fail "caddy"; }
else
  echo "skip: Caddy (CADDY not set; checked by the CI smoke test)"
fi

# --- backup and restore (the scripts of the VPS, local mode)
export SAUVEGARDE_LOCAL=1 PGHOST=127.0.0.1 PGPORT="$PG_PORT" PGUSER=griboard PGDATABASE=griboard
export GRIBOARD_DIR="$WORK/srv" SAUVEGARDE_DIR="$WORK/srv/sauvegardes"
"$ROOT/deploiement/check-sauvegarde.sh"
echo "ALL OK"
