#!/usr/bin/env bash
# Existing GEEKOM installation only. No database changes.
set -euo pipefail
cd "$(dirname "$0")/../.."
export AMF_ROOT="${AMF_ROOT:-/srv/projects/ai-media-factory}"
manifest="$AMF_ROOT/manifests/active-release"
exec 9>"$AMF_ROOT/manifests/upgrade.lock"
flock -n 9 || { echo 'Otro despliegue está en curso'; exit 1; }
old=$(cat "$manifest")
new=$(git rev-parse --short=12 HEAD)
[[ "$old" =~ ^[0-9a-f]{12}$ && "$new" =~ ^[0-9a-f]{12}$ ]]
[[ -d "$AMF_ROOT/filebrowser/MuscleInFrames" ]]
compose() {
  AMF_RELEASE="$1" docker compose -f "$AMF_ROOT/code/$1/infra/docker/compose.workouts.yml" "${@:2}"
}
check_images() {
  for service in api worker; do
    [[ "$(docker inspect -f '{{.Config.Image}} {{.State.Running}}' "ai-media-factory-amf-$service-1")" == "amf-workouts:$1 true" ]] || return 1
  done
}
check_images "$old" || { echo 'Revisar manifiesto y contenedores'; exit 1; }
compose "$old" config --quiet
if [[ "$new" == "$old" ]]; then echo "Ya activo: $new"; exit 0; fi
stage=$(mktemp -d "$AMF_ROOT/code/.release.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
git archive HEAD | tar -x -C "$stage"
dest="$AMF_ROOT/code/$new"
if [[ -e "$dest" ]]; then
  diff -qr "$stage" "$dest"
else
  mv -T "$stage" "$dest"
fi
compose "$new" config --quiet
docker build -f "$dest/infra/docker/Dockerfile.workouts" -t "amf-workouts:$new" "$dest"
docker exec -i ai-media-factory-amf-api-1 python - <<'PY'
from factory.db import connection
with connection() as conn:
    if conn.execute("SELECT 1 FROM ai_media_factory.jobs WHERE state IN ('queued','running') LIMIT 1").fetchone():
        raise SystemExit("Cola ocupada. Reintenta al terminar.")
PY
if compose "$new" up -d --wait --wait-timeout 120 amf-api amf-worker &&
   check_images "$new" && curl -fsS http://127.0.0.1:8091/ready &&
   curl -fsS http://127.0.0.1:8091/catalog >/dev/null &&
   docker exec ai-media-factory-amf-api-1 python -c 'from factory.filebrowser import ROOT; import os; next(os.scandir(ROOT), None)' &&
   printf '%s\n' "$new" > "$manifest.next" && mv "$manifest.next" "$manifest"; then
  echo " Activa: $new"
else
  echo "Error. Restaurando $old"
  compose "$old" up -d --wait --wait-timeout 120 amf-api amf-worker
  exit 1
fi
