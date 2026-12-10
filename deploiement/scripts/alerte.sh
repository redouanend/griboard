#!/usr/bin/env bash
# B0g (review B0, I8 e): an e-mail when a job of the VPS fails (the nightly backup, its copy out
# of the VPS). Run by systemd (griboard-alerte@.service, OnFailure= of griboard-sauvegarde), with
# the name of the failed unit. Sent through Resend with the key of the API (/srv/griboard/.env:
# RESEND_API_KEY, EMAIL_FROM, ALERTE_EMAIL or else ADMIN_EMAILS); the last lines of the journal
# of the unit are joined. Tests: ALERTE_SORTIE=<file> writes the message instead of sending it.
set -euo pipefail
source "$(dirname "$(readlink -f "$0")")/commun.sh"

unit="${1:-griboard-sauvegarde.service}"
ENV_FILE="${ENV_FILE:-$GRIBOARD_DIR/.env}"
# one variable of the .env of Docker Compose (KEY=value, quotes dropped; never sourced)
env_of() {
  [[ -f "$ENV_FILE" ]] || return 0
  sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1 | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/"
}
to="$(env_of ALERTE_EMAIL)"
[[ -n "$to" ]] || to="$(env_of ADMIN_EMAILS)"
from="$(env_of EMAIL_FROM)"
[[ -n "$from" ]] || from="Griboard <no-reply@griboard.fr>"
logs="$(journalctl -u "$unit" -n 30 --no-pager 2>/dev/null || echo "(journal non lisible)")"
subject="[Griboard] Échec : $unit ($(hostname))"
text="La tâche $unit a échoué le $(date '+%d/%m/%Y à %H:%M').

Dernières lignes du journal :
$logs

Voir docs/DEPLOIEMENT.md, « Sauvegardes »."

if [[ -n "${ALERTE_SORTIE:-}" ]]; then
  printf 'To: %s\nSubject: %s\n\n%s\n' "$to" "$subject" "$text" >"$ALERTE_SORTIE"
  say "alert written to $ALERTE_SORTIE"
  exit 0
fi
key="$(env_of RESEND_API_KEY)"
[[ -n "$key" && -n "$to" ]] || { echo "no RESEND_API_KEY or no recipient: alert not sent" >&2; exit 1; }
body="$(FROM="$from" TO="$to" SUBJECT="$subject" TEXT="$text" python3 -c '
import json, os
to = [x.strip() for x in os.environ["TO"].split(",") if x.strip()]
print(json.dumps({"from": os.environ["FROM"], "to": to, "subject": os.environ["SUBJECT"], "text": os.environ["TEXT"]}))
')"
curl -fsS --max-time 20 -X POST https://api.resend.com/emails \
  -H "Authorization: Bearer $key" -H "Content-Type: application/json" -d "$body" >/dev/null
say "alert sent to $to"
