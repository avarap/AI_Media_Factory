#!/usr/bin/env bash
# Optional timer entrypoint after explicit approval. Dedicated clean checkout only.
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${AMF_ENV_FILE:?Set absolute path to runtime env}"
[[ "$(git branch --show-current)" == main ]] || { echo 'main required'; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo 'Clean checkout required'; exit 1; }
state="${AMF_ENV_FILE}.deployed-sha"
[[ -s "$state" ]] || { echo 'Initial reviewed deployment required'; exit 1; }
exec 9>"${AMF_ENV_FILE}.update.lock"
flock -n 9 || exit 0
git fetch origin main
old=$(cat "$state")
new=$(git rev-parse origin/main)
[[ "$old" != "$new" ]] || exit 0
git merge-base --is-ancestor HEAD "$new" || { echo 'Non-fast-forward update refused'; exit 1; }
git merge-base --is-ancestor "$old" "$new" || { echo 'Deployed revision not ancestor; review required'; exit 1; }
if ! git diff --quiet "$old" "$new" -- database/ infra/database/; then
  echo 'Database changes require review; deployment unchanged.'
  exit 1
fi
git merge --ff-only origin/main
bash infra/scripts/deploy.sh
