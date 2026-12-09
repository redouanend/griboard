#!/usr/bin/env bash
# B0d: restore a backup of sauvegarde.sh into the database of Griboard (replaces its content).
#   restaure.sh /srv/griboard/sauvegardes/quotidien/griboard-2026-12-09.dump [--oui]
# The api and the site are stopped during the restore, then started again. Without --oui, asks.
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

file="${1:?usage: restaure.sh <file.dump> [--oui]}"
[[ -f "$file" ]] || { echo "no such file: $file" >&2; exit 2; }
if [[ "${2:-}" != "--oui" ]]; then
  read -r -p "Replace the database of Griboard with $file ? Type « oui » : " answer
  [[ "$answer" == "oui" ]] || { echo "nothing done"; exit 1; }
fi

if [[ "${SAUVEGARDE_LOCAL:-0}" == 1 ]]; then
  pg_restore --list "$file" >/dev/null
  pg_restore --clean --if-exists --no-owner --no-privileges --single-transaction -d "${PGDATABASE:?}" "$file"
  say "restored $file"
  exit 0
fi

compose exec -T postgres pg_restore --list <"$file" >/dev/null # a broken file stops here
say "stopping api and web"
compose stop api web
trap 'say "starting api and web"; compose up -d api web' EXIT
in_pg pg_restore --clean --if-exists --no-owner --no-privileges --single-transaction <"$file"
say "restored $file"
