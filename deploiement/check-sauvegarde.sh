#!/usr/bin/env bash
# B0d: checks the backup and the restore on a running database (used by test-local.sh with
# SAUVEGARDE_LOCAL=1, and by smoke.sh through docker compose). Writes a test table, makes 13
# daily backups with forged dates (retention: 7 daily, 4 weekly on Sundays), changes the data,
# restores the last backup and checks that the data and the tables of the app are back.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/deploiement/scripts/commun.sh"
export SAUVEGARDE_DIR="${SAUVEGARDE_DIR:-$GRIBOARD_DIR/sauvegardes}"
fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { echo "ok: $*"; }
q() { in_pg psql -v ON_ERROR_STOP=1 -qtA -c "$1"; }

q "create table b0d_test(v text); insert into b0d_test values ('avant');" >/dev/null
for d in 2026-11-08 2026-11-15 2026-11-22 2026-11-29 2026-12-01 2026-12-02 2026-12-03 \
  2026-12-04 2026-12-05 2026-12-06 2026-12-07 2026-12-08 2026-12-09; do
  SAUVEGARDE_DATE=$d "$ROOT/deploiement/scripts/sauvegarde.sh" >/dev/null
done
daily="$(ls "$SAUVEGARDE_DIR/quotidien" | tr '\n' ' ')"
weekly="$(ls "$SAUVEGARDE_DIR/hebdo" | tr '\n' ' ')"
want_daily=""
for d in 03 04 05 06 07 08 09; do want_daily+="griboard-2026-12-$d.dump "; done
[[ "$daily" == "$want_daily" ]] || fail "daily kept: $daily"
[[ "$weekly" == "griboard-2026-11-15.dump griboard-2026-11-22.dump griboard-2026-11-29.dump griboard-2026-12-06.dump " ]] \
  || fail "weekly kept: $weekly"
ok "retention: the 7 last days, the 4 last Sundays"
"$ROOT/deploiement/scripts/sauvegarde.sh" --avant sha-test >/dev/null
[[ "$(ls "$SAUVEGARDE_DIR/avant-deploiement" | wc -l)" == 1 ]] || fail "backup before a deployment"
ok "backup before a deployment"
q "update b0d_test set v = 'apres'; create table b0d_extra(x int);" >/dev/null
"$ROOT/deploiement/scripts/restaure.sh" "$SAUVEGARDE_DIR/quotidien/griboard-2026-12-09.dump" --oui >/dev/null
[[ "$(q 'select v from b0d_test')" == avant ]] || fail "restore: content"
ok "restore: the content of the backup is back"
n="$(q "select count(*) from information_schema.tables where table_name in ('students','stripe_events','alembic_version')")"
[[ "$n" == 3 ]] || fail "restore: tables of the app ($n of 3)"
ok "restore: the tables of the app are there"
q "drop table b0d_test;" >/dev/null
echo "broken" >"$SAUVEGARDE_DIR/casse.dump"
if "$ROOT/deploiement/scripts/restaure.sh" "$SAUVEGARDE_DIR/casse.dump" --oui >/dev/null 2>&1; then
  fail "a broken file was restored"
fi
[[ "$(q "select count(*) from information_schema.tables where table_name = 'students'")" == 1 ]] \
  || fail "a broken file damaged the database"
ok "a broken backup file is refused before anything is touched"
