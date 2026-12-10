#!/usr/bin/env bash
# B0d: restore a backup of sauvegarde.sh into the database of Griboard (replaces its content).
#   restaure.sh /srv/griboard/sauvegardes/quotidien/griboard-2026-12-09.dump [--oui]
# The api and the site are stopped during the restore, then started again. Without --oui, asks.
# B0g (review B0, I8): the schema is emptied first (DROP SCHEMA public CASCADE), so that a table
# created after the backup (a failed migration) does not stay behind; all in one transaction.
# An encrypted copy from out of the VPS (.dump.gpg, hors-vps.sh) is decrypted first.
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

file="${1:?usage: restaure.sh <file.dump> [--oui]}"
[[ -f "$file" ]] || { echo "no such file: $file" >&2; exit 2; }
if [[ "$file" == *.gpg ]]; then
  : "${SAUVEGARDE_CLE_FICHIER:?the passphrase file of the copies (SAUVEGARDE_CLE_FICHIER)}"
  plain="$(mktemp --suffix .dump)"
  trap 'rm -f -- "$plain"' EXIT
  gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$SAUVEGARDE_CLE_FICHIER" \
    --decrypt --output "$plain" --yes "$file"
  file="$plain"
fi
if [[ "${2:-}" != "--oui" ]]; then
  read -r -p "Replace the database of Griboard with $file ? Type « oui » : " answer
  [[ "$answer" == "oui" ]] || { echo "nothing done"; exit 1; }
fi

EMPTY="SET client_min_messages = warning; DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

if [[ "${SAUVEGARDE_LOCAL:-0}" == 1 ]]; then
  pg_restore --list "$file" >/dev/null
  { echo "BEGIN;"; echo "$EMPTY"; pg_restore --no-owner --no-privileges -f - "$file"; echo "COMMIT;"; } |
    psql -v ON_ERROR_STOP=1 -q -d "${PGDATABASE:?}" >/dev/null
  say "restored $file"
  exit 0
fi

compose exec -T postgres pg_restore --list <"$file" >/dev/null # a broken file stops here
say "stopping api and web"
compose stop api web
trap 'say "starting api and web"; compose up -d api web; [[ -n "${plain:-}" ]] && rm -f -- "$plain"' EXIT
# the SQL of the dump made by pg_restore in the container, after the schema is emptied, in one
# transaction: a failure (psql stops at the first error) leaves the database as it was
{ echo "BEGIN;"; echo "$EMPTY"; compose exec -T postgres pg_restore --no-owner --no-privileges -f - <"$file"; echo "COMMIT;"; } |
  in_pg psql -v ON_ERROR_STOP=1 -q >/dev/null
say "restored $file"
