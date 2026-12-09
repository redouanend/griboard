# shellcheck shell=bash
# B0d: shared by the scripts of the VPS (sourced, not run). Layout of the VPS (docs/DEPLOIEMENT.md):
#   /srv/griboard/docker-compose.prod.yml, /srv/griboard/.env, /srv/griboard/scripts/*.sh
GRIBOARD_DIR="${GRIBOARD_DIR:-/srv/griboard}"

compose() {
  docker compose --project-directory "$GRIBOARD_DIR" -f "$GRIBOARD_DIR/docker-compose.prod.yml" "$@"
}

# pg_dump / pg_restore / psql: inside the postgres container, with its own user and database.
# SAUVEGARDE_LOCAL=1 (tests without Docker): the local tools, with the PG* variables.
in_pg() {
  local tool="$1"
  shift
  if [[ "${SAUVEGARDE_LOCAL:-0}" == 1 ]]; then
    "$tool" "$@"
  else
    # shellcheck disable=SC2016 # expanded inside the container
    compose exec -T postgres sh -c "exec $tool -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" \"\$@\"" _ "$@"
  fi
}

say() { printf '[%s] %s\n' "$(date '+%F %T')" "$*"; }
