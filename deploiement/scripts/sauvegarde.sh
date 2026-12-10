#!/usr/bin/env bash
# B0d: backup of the Postgres database of Griboard. Run every day by the systemd timer
# griboard-sauvegarde (deploiement/systemd), and by deploie.sh before the migrations.
#   sauvegarde.sh               daily: sauvegardes/quotidien/griboard-YYYY-MM-DD.dump (7 kept);
#                               on Sundays also a copy in sauvegardes/hebdo (4 kept)
#   sauvegarde.sh --avant TAG   before a deployment: sauvegardes/avant-deploiement (5 kept, and
#                               none older than 30 days: B0g, review B0 I8)
# A dump is checked (pg_restore --list) before it replaces anything. Format: pg_dump -Fc.
# B0g (DECISIONS 09/12 23 h): the daily dump is also sent, encrypted, out of the VPS (OVH Object
# Storage, S3-compatible) by hors-vps.sh when SAUVEGARDE_S3_BUCKET is set. A failure stops with
# an error: the systemd unit then runs griboard-alerte (an e-mail, alerte.sh).
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

DEST="${SAUVEGARDE_DIR:-$GRIBOARD_DIR/sauvegardes}"
GARDER_JOURS="${GARDER_JOURS:-7}"
GARDER_SEMAINES="${GARDER_SEMAINES:-4}"
GARDER_AVANT="${GARDER_AVANT:-5}"
GARDER_AVANT_JOURS="${GARDER_AVANT_JOURS:-30}"
JOUR="${SAUVEGARDE_DATE:-$(date +%F)}" # SAUVEGARDE_DATE: tests only

# keep the N newest files of a folder (names sort by date)
prune() {
  local dir="$1" keep="$2"
  find "$dir" -maxdepth 1 -name 'griboard-*.dump' -printf '%f\n' | sort | head -n "-$keep" |
    while read -r old; do rm -f -- "$dir/$old" && say "removed $dir/$old"; done
}

# B0g: the copies before a deployment older than N days leave too (a deployment can be rare)
prune_old() {
  local dir="$1" days="$2"
  find "$dir" -maxdepth 1 -name 'griboard-*.dump' -mtime "+$((days - 1))" -print |
    while read -r old; do rm -f -- "$old" && say "removed $old (older than $days days)"; done
}

dump_to() {
  local out="$1" part="$1.part"
  in_pg pg_dump -Fc --no-owner --no-privileges >"$part"
  if [[ "${SAUVEGARDE_LOCAL:-0}" == 1 ]]; then
    pg_restore --list "$part" >/dev/null
  else
    compose exec -T postgres pg_restore --list <"$part" >/dev/null
  fi
  mv -f -- "$part" "$out"
  say "backup $out ($(du -h "$out" | cut -f1))"
}

umask 077
mkdir -p "$DEST/quotidien" "$DEST/hebdo" "$DEST/avant-deploiement"

if [[ "${1:-}" == "--avant" ]]; then
  tag="${2:-manuel}"
  [[ "$tag" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad tag: $tag" >&2; exit 2; }
  dump_to "$DEST/avant-deploiement/griboard-$(date +%F-%H%M%S)-$tag.dump"
  prune "$DEST/avant-deploiement" "$GARDER_AVANT"
  prune_old "$DEST/avant-deploiement" "$GARDER_AVANT_JOURS"
  exit 0
fi

out="$DEST/quotidien/griboard-$JOUR.dump"
dump_to "$out"
if [[ "$(date -d "$JOUR" +%u)" == 7 ]]; then
  cp -f -- "$out" "$DEST/hebdo/griboard-$JOUR.dump"
  say "weekly copy $DEST/hebdo/griboard-$JOUR.dump"
fi
# B0g: the copy out of the VPS (encrypted); an error here makes the whole run fail (alert);
# sent before the local copies are pruned
if [[ -n "${SAUVEGARDE_S3_BUCKET:-}" || -n "${SAUVEGARDE_S3_LOCAL:-}" ]]; then
  "$(dirname "$(readlink -f "$0")")/hors-vps.sh" "$out"
else
  say "no copy out of the VPS (SAUVEGARDE_S3_BUCKET empty)"
fi
prune "$DEST/quotidien" "$GARDER_JOURS"
prune "$DEST/hebdo" "$GARDER_SEMAINES"
prune_old "$DEST/avant-deploiement" "$GARDER_AVANT_JOURS"
