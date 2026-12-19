#!/usr/bin/env bash
# Import the private Spanish recording once from Filebrowser.
set -euo pipefail
cd "$(dirname "$0")/../.."
root=${AMF_ROOT:-/srv/projects/ai-media-factory}
name=coach-wall-3-es.wav
dest="$root/brand/audio_clips"
src="$root/filebrowser/MuscleInFrames/$name"
expected=$(python3 -c 'import json;print(json.load(open("config/shorts/wall-coach-es-v1.json"))["sha256"])')
check() {
  [[ -f "$1" && ! -L "$1" && "$(sha256sum < "$1" | cut -d " " -f 1)" == "$expected" ]]
}
if check "$dest/$name"; then echo 'Coach ya instalado'; exit 0; fi
check "$src" || { echo "Sube el WAV original a $src"; exit 1; }
mkdir -p "$dest"
temp=$(mktemp "$dest/.coach.XXXXXXXX")
trap 'rm -f -- "$temp"' EXIT
install -m 644 "$src" "$temp"
check "$temp"
ln -T "$temp" "$dest/$name"
echo 'Coach instalado'
