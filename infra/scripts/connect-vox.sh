#!/usr/bin/env bash
# Run as the existing GEEKOM service owner. No key in arguments or Git.
set -euo pipefail
set +x
cd "$(dirname "$0")/../.."
export AMF_ROOT="${AMF_ROOT:-/srv/projects/ai-media-factory}"
dir="$AMF_ROOT/voicestudio-client"
[[ $(id -u) == 1000 ]] || { echo "Ejecuta como el usuario de servicio UID 1000"; exit 1; }
umask 077
mkdir -p "$dir"
[[ -O "$dir" && ! -L "$dir" ]] || { echo "Revisa el propietario de $dir"; exit 1; }
chmod 700 "$dir"
if [[ ! -s "$dir/token" || ${1:-} == --rotate ]]; then
  read -rsp 'Clave API de VoiceStudio (sin Bearer): ' key
  echo
  [[ -n "$key" && "$key" != *[[:space:]]* ]] || exit 1
  temp=$(mktemp "$dir/.token.XXXXXXXX")
  trap 'rm -f -- "$temp"' EXIT
  printf '%s' "$key" > "$temp"
  unset key
  mv -T "$temp" "$dir/token"
fi
bash infra/scripts/upgrade-workouts.sh
docker exec ai-media-factory-amf-worker-1 python -m factory.vox
