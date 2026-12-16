#!/usr/bin/env bash
# B0d: deploy a version of Griboard on the VPS (run by .github/workflows/deploy.yml over SSH, or by
# hand). VERSION: a tag of the images built by the CI (sha-<7 chars> or main).
#   deploie.sh sha-1a2b3c4
# 1. pull the images; 2. backup before the migrations; 3. alembic upgrade head;
# 4. start api and web; 5. check /health (api) and / (web); if it fails, start the previous
# images again (the migrations are not undone: they must stay additive) and exit 1.
# The version in service is the line GRIBOARD_VERSION= of .env. B0f: its images are tagged
# `precedente` before the pull, so the rollback works even when the same tag is deployed again
# (a pull of the same tag would have taken the old images away).
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

new="${1:?usage: deploie.sh <version>}"
[[ "$new" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad version: $new" >&2; exit 2; }
env_file="$GRIBOARD_DIR/.env"
[[ -f "$env_file" ]] || { echo "missing $env_file (docs/DEPLOIEMENT.md)" >&2; exit 2; }
api_port="$(grep -E '^GRIBOARD_API_PORT=' "$env_file" | tail -1 | cut -d= -f2 || true)"
web_port="$(grep -E '^GRIBOARD_WEB_PORT=' "$env_file" | tail -1 | cut -d= -f2 || true)"
api_port="${api_port:-8100}"
web_port="${web_port:-3100}"
prev="$(grep -E '^GRIBOARD_VERSION=' "$env_file" | tail -1 | cut -d= -f2 || true)"
registry="$(grep -E '^GRIBOARD_REGISTRY=' "$env_file" | tail -1 | cut -d= -f2 || true)"
registry="${registry:-ghcr.io/redouanend}"
# the address the ports are published on (172.17.0.1 when Caddy runs in Docker, DEPLOIEMENT §6)
bind="$(grep -E '^GRIBOARD_BIND=' "$env_file" | tail -1 | cut -d= -f2 || true)"
bind="${bind:-127.0.0.1}"
KEPT=precedente
HEALTH_TRIES="${HEALTH_TRIES:-45}"

set_version() {
  # the variable of the shell would win over .env for docker compose: both are set
  export GRIBOARD_VERSION="$1"
  if grep -qE '^GRIBOARD_VERSION=' "$env_file"; then
    sed -i "s/^GRIBOARD_VERSION=.*/GRIBOARD_VERSION=$1/" "$env_file"
  else
    printf '\nGRIBOARD_VERSION=%s\n' "$1" >>"$env_file"
  fi
}

healthy() {
  local i
  for ((i = 0; i < HEALTH_TRIES; i++)); do
    if curl -fsS -m 5 "http://$bind:$api_port/health" | grep -q '"status":"ok"' &&
      curl -fsS -m 5 -o /dev/null "http://$bind:$web_port/"; then
      return 0
    fi
    sleep 2
  done
  return 1
}

say "deploying $new (in service: ${prev:-none})"
if [[ -n "$prev" ]]; then # the images in service, under a tag that no pull moves
  for s in api web; do
    docker image tag "$registry/griboard-$s:$prev" "$registry/griboard-$s:$KEPT" 2>/dev/null ||
      say "no image $registry/griboard-$s:$prev to keep"
  done
fi
if [[ "${DEPLOIE_SANS_PULL:-0}" != 1 ]]; then # smoke test of the CI: images built on the spot
  GRIBOARD_VERSION="$new" compose pull api web
fi
compose up -d --wait postgres
if [[ -n "$prev" ]]; then
  "$GRIBOARD_DIR/scripts/sauvegarde.sh" --avant "$new"
fi
say "migrations"
GRIBOARD_VERSION="$new" compose run --rm --no-deps api alembic upgrade head
set_version "$new"
compose up -d api web
if healthy; then
  say "ok: $new in service"
  # disk (40 GB): keep only the images of this version and of the previous one (Griboard's only)
  for s in api web; do
    docker image ls --format '{{.Repository}}:{{.Tag}}' | grep -E "/griboard-$s:" |
      grep -vE ":($new|${prev:-$new}|$KEPT)\$" | xargs -r docker image rm >/dev/null 2>&1 || true
  done
  exit 0
fi

say "FAILED: $new does not answer; logs:"
compose logs --tail 60 api web || true
if [[ -n "$prev" ]]; then
  say "rollback to $prev"
  for s in api web; do # the kept images under their tag again (the same tag deployed twice)
    docker image tag "$registry/griboard-$s:$KEPT" "$registry/griboard-$s:$prev" 2>/dev/null || true
  done
  set_version "$prev"
  compose up -d api web
  if healthy; then say "rollback ok: $prev in service"; else say "rollback FAILED too"; fi
fi
exit 1
