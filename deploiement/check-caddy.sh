#!/usr/bin/env bash
# B0d: checks the site block deploiement/caddy/griboard.caddy through a running Caddy (local
# certificates, port $1): API and webhook routes, security headers, compression, www redirect,
# watermark cache. Used by test-local.sh and smoke.sh.
set -euo pipefail
PORT="${1:?https port}"
fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { echo "ok: $*"; }
C=(curl -sS -k --resolve "griboard.fr:$PORT:127.0.0.1" --resolve "www.griboard.fr:$PORT:127.0.0.1")
B="https://griboard.fr:$PORT"
for _ in $(seq 40); do "${C[@]}" -o /dev/null "$B/" 2>/dev/null && break; sleep 1; done
"${C[@]}" "$B/api/health" | grep -q '"status":"ok"' || fail "Caddy -> api /health"
ok "https://griboard.fr/api/health through Caddy"
headers="$("${C[@]}" -D - -o /dev/null -H 'Accept-Encoding: gzip' "$B/")"
for h in "strict-transport-security: max-age=31536000" "x-content-type-options: nosniff" \
  "referrer-policy: strict-origin-when-cross-origin" "x-frame-options: DENY" \
  "content-security-policy: default-src 'self'" "content-encoding: gzip"; do
  grep -qi "^$h" <<<"$headers" || { echo "$headers"; fail "header « $h »"; }
done
if grep -qi "^server:" <<<"$headers"; then fail "the Server header is still sent"; fi
ok "security headers, compression, no Server header"
code="$("${C[@]}" -o /dev/null -w '%{http_code} %{redirect_url}' "https://www.griboard.fr:$PORT/tableaux?x=1")"
[[ "$code" == "301 https://griboard.fr/tableaux?x=1" ]] || fail "www redirect: $code"
ok "www.griboard.fr -> griboard.fr (301, path kept)"
fil="$("${C[@]}" -D - -o /tmp/b0d-cone.json "$B/filigrane/cone.json")"
grep -qi "^cache-control: public, max-age=3600" <<<"$fil" || { echo "$fil"; fail "watermark cache"; }
grep -q '"layout"' /tmp/b0d-cone.json || fail "watermark file"
ok "watermark: static file, cached one hour"
code="$("${C[@]}" -o /dev/null -w '%{http_code}' -X POST -H 'content-type: application/json' -d '{}' "$B/api/stripe/webhook")"
[[ "$code" == 400 ]] || fail "/api/stripe/webhook: $code (400 expected: no signature)"
ok "https://griboard.fr/api/stripe/webhook reaches the API (400 without a signature)"
code="$("${C[@]}" -o /dev/null -w '%{http_code}' "$B/api/auth/google/callback")"
[[ "$code" != 404 && "$code" != 502 ]] || fail "/api/auth/google/callback: $code"
ok "https://griboard.fr/api/auth/google/callback reaches the API ($code)"
