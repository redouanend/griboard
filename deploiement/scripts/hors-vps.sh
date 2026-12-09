#!/usr/bin/env bash
# B0g (DECISIONS 09/12 23 h, review B0 I8 d): the copy of a backup out of the VPS, every night
# after sauvegarde.sh. The dump is encrypted on the VPS (gpg, AES-256, passphrase in a file only
# root and griboard-deploy read) and sent to OVH Object Storage (S3-compatible) with the AWS CLI
# image (nothing installed on the VPS). The copies older than SAUVEGARDE_S3_JOURS days leave.
#   hors-vps.sh /srv/griboard/sauvegardes/quotidien/griboard-2026-12-10.dump
# Variables (/srv/griboard/sauvegarde.env, docs/DEPLOIEMENT.md §8): SAUVEGARDE_S3_BUCKET,
# SAUVEGARDE_S3_ENDPOINT (e.g. https://s3.gra.io.cloud.ovh.net), SAUVEGARDE_S3_REGION,
# AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, SAUVEGARDE_CLE_FICHIER, SAUVEGARDE_S3_JOURS (30).
# Tests: SAUVEGARDE_S3_LOCAL=<folder> stands for the bucket (no network).
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

dump="${1:?usage: hors-vps.sh <file.dump>}"
[[ -f "$dump" ]] || { echo "no such file: $dump" >&2; exit 2; }
: "${SAUVEGARDE_CLE_FICHIER:?the passphrase file (SAUVEGARDE_CLE_FICHIER)}"
[[ -s "$SAUVEGARDE_CLE_FICHIER" ]] || { echo "empty passphrase file" >&2; exit 2; }
JOURS="${SAUVEGARDE_S3_JOURS:-30}"
name="$(basename "$dump").gpg"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT

umask 077
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$SAUVEGARDE_CLE_FICHIER" \
  --symmetric --cipher-algo AES256 --output "$work/$name" "$dump"
# checked before it leaves: it decrypts to the same bytes
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$SAUVEGARDE_CLE_FICHIER" \
  --decrypt "$work/$name" | cmp -s - "$dump" || { echo "encrypted copy unreadable" >&2; exit 1; }

if [[ -n "${SAUVEGARDE_S3_LOCAL:-}" ]]; then
  mkdir -p "$SAUVEGARDE_S3_LOCAL"
  cp -f -- "$work/$name" "$SAUVEGARDE_S3_LOCAL/$name"
  say "copy out of the VPS (local test) $SAUVEGARDE_S3_LOCAL/$name"
  find "$SAUVEGARDE_S3_LOCAL" -maxdepth 1 -name 'griboard-*.dump.gpg' -printf '%f\n' | sort |
    while read -r old; do
      day="${old#griboard-}"
      day="${day%%.dump.gpg}"
      if [[ "$(date -d "$day" +%s)" -lt "$(date -d "${SAUVEGARDE_DATE:-today} - $JOURS days" +%s)" ]]; then
        rm -f -- "$SAUVEGARDE_S3_LOCAL/$old" && say "removed out of the VPS $old"
      fi
    done
  exit 0
fi

: "${SAUVEGARDE_S3_BUCKET:?}" "${SAUVEGARDE_S3_ENDPOINT:?}" "${AWS_ACCESS_KEY_ID:?}" "${AWS_SECRET_ACCESS_KEY:?}"
s3() {
  docker run --rm -v "$work:/w" -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY \
    -e AWS_DEFAULT_REGION="${SAUVEGARDE_S3_REGION:-gra}" amazon/aws-cli:2.22.0 \
    --endpoint-url "$SAUVEGARDE_S3_ENDPOINT" s3 "$@"
}
s3 cp "/w/$name" "s3://$SAUVEGARDE_S3_BUCKET/quotidien/$name" --only-show-errors
say "copy out of the VPS s3://$SAUVEGARDE_S3_BUCKET/quotidien/$name"
limit="$(date -d "${SAUVEGARDE_DATE:-today} - $JOURS days" +%F)"
s3 ls "s3://$SAUVEGARDE_S3_BUCKET/quotidien/" | awk '{print $4}' | { grep -E '^griboard-[0-9-]+\.dump\.gpg$' || true; } |
  while read -r old; do
    day="${old#griboard-}"
    day="${day%%.dump.gpg}"
    if [[ "$day" < "$limit" ]]; then
      s3 rm "s3://$SAUVEGARDE_S3_BUCKET/quotidien/$old" --only-show-errors && say "removed out of the VPS $old"
    fi
  done
