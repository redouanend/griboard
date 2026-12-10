#!/usr/bin/env bash
# B0d: checks the backup and the restore on a running database (used by test-local.sh with
# SAUVEGARDE_LOCAL=1, and by smoke.sh through docker compose). Writes a test table, makes 13
# daily backups with forged dates (retention: 7 daily, 4 weekly on Sundays), changes the data,
# restores the last backup and checks that the data and the tables of the app are back.
# B0g (review B0 I8, DECISIONS 09/12 23 h): the copies before a deployment (5, 30 days), the
# restore that starts from an empty schema, the encrypted copy out of the VPS (a local folder
# stands for the bucket) restored from its .gpg, and the alert e-mail (written, never sent).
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
# B0g: an old copy before a deployment (40 days) leaves, and 5 are kept at most
old="$SAUVEGARDE_DIR/avant-deploiement/griboard-2026-10-01-000000-sha-old.dump"
cp -- "$(ls "$SAUVEGARDE_DIR"/avant-deploiement/*.dump | head -n 1)" "$old"
touch -d "40 days ago" "$old"
for i in 1 2 3 4 5 6; do
  "$ROOT/deploiement/scripts/sauvegarde.sh" --avant "sha-t$i" >/dev/null
  sleep 1 # the name carries the second
done
[[ ! -e "$old" ]] || fail "a copy before a deployment older than 30 days was kept"
[[ "$(ls "$SAUVEGARDE_DIR/avant-deploiement" | wc -l)" == 5 ]] || fail "copies before a deployment: not 5"
ok "copies before a deployment: 5 at most, none older than 30 days"

# B0g: the encrypted copy out of the VPS (SAUVEGARDE_S3_LOCAL stands for the bucket)
key="$(mktemp)"
head -c 32 /dev/urandom | base64 >"$key"
bucket="$SAUVEGARDE_DIR/../bucket-test"
SAUVEGARDE_CLE_FICHIER="$key" SAUVEGARDE_S3_LOCAL="$bucket" SAUVEGARDE_DATE=2026-11-01 \
  "$ROOT/deploiement/scripts/sauvegarde.sh" >/dev/null
SAUVEGARDE_CLE_FICHIER="$key" SAUVEGARDE_S3_LOCAL="$bucket" SAUVEGARDE_DATE=2026-12-10 \
  "$ROOT/deploiement/scripts/sauvegarde.sh" >/dev/null
[[ -s "$bucket/griboard-2026-12-10.dump.gpg" ]] || fail "no copy out of the VPS"
[[ ! -e "$bucket/griboard-2026-11-01.dump.gpg" ]] || fail "a copy out of the VPS older than 30 days was kept"
if pg_restore --list "$bucket/griboard-2026-12-10.dump.gpg" >/dev/null 2>&1; then
  fail "the copy out of the VPS is not encrypted"
fi
ok "copy out of the VPS: encrypted, 30 days kept"

q "update b0d_test set v = 'apres'; create table b0d_extra(x int);" >/dev/null
"$ROOT/deploiement/scripts/restaure.sh" "$SAUVEGARDE_DIR/quotidien/griboard-2026-12-09.dump" --oui >/dev/null
[[ "$(q 'select v from b0d_test')" == avant ]] || fail "restore: content"
ok "restore: the content of the backup is back"
[[ "$(q "select count(*) from information_schema.tables where table_name = 'b0d_extra'")" == 0 ]] \
  || fail "restore: a table created after the backup stayed"
ok "restore: starts from an empty schema (a table created after the backup is gone)"
q "update b0d_test set v = 'apres';" >/dev/null
SAUVEGARDE_CLE_FICHIER="$key" "$ROOT/deploiement/scripts/restaure.sh" "$bucket/griboard-2026-12-10.dump.gpg" --oui >/dev/null
[[ "$(q 'select v from b0d_test')" == avant ]] || fail "restore of the encrypted copy"
ok "restore: the encrypted copy out of the VPS"
rm -f -- "$key"

# B0g: the alert e-mail of a failed job (written to a file: nothing is sent)
mail="$(mktemp)"
printf 'ADMIN_EMAILS=admin@example.test\n' >"$SAUVEGARDE_DIR/../alerte-test.env"
ENV_FILE="$SAUVEGARDE_DIR/../alerte-test.env" ALERTE_SORTIE="$mail" \
  "$ROOT/deploiement/scripts/alerte.sh" griboard-sauvegarde.service >/dev/null
grep -q '^To: admin@example.test' "$mail" && grep -q 'griboard-sauvegarde.service' "$mail" || fail "alert e-mail"
rm -f -- "$mail"
ok "a failed job writes its alert e-mail"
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
