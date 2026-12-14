#!/usr/bin/env bash
# Run only from a reviewed checkout. No git reset, external DB changes, or n8n mutations.
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${AMF_ENV_FILE:?Set absolute path to the runtime env file outside Git}"
[[ "$AMF_ENV_FILE" = /* && -f "$AMF_ENV_FILE" ]] || { echo 'Invalid env file' >&2; exit 1; }
[[ "$(stat -c '%a' "$AMF_ENV_FILE")" == 600 ]] || { echo 'Env file must be chmod 600' >&2; exit 1; }
[[ -z "$(git status --porcelain --untracked-files=no)" ]] || { echo 'Refuse modified tracked files' >&2; exit 1; }
export AMF_RELEASE="$(git rev-parse --short=12 HEAD)"
dc=(docker compose --project-name ai-media-factory --env-file "$AMF_ENV_FILE" -f infra/docker/compose.factory.yml)
"${dc[@]}" config --quiet
"${dc[@]}" build amf-api
# Standalone preflight of schema and runtime access before changing services.
"${dc[@]}" run --rm --no-deps --entrypoint python amf-api -c 'import sys; from factory.db import connection; c=connection(); conn=c.__enter__(); conn.execute("SELECT current_database() AS name").fetchone()["name"]=="projects" or sys.exit("Unexpected database"); conn.execute("SELECT id FROM ai_media_factory.jobs LIMIT 1"); c.__exit__(None,None,None)'
"${dc[@]}" up -d --wait --wait-timeout 120
umask 077
git rev-parse HEAD > "${AMF_ENV_FILE}.deployed-sha.tmp"
mv "${AMF_ENV_FILE}.deployed-sha.tmp" "${AMF_ENV_FILE}.deployed-sha"
echo "Deployed reviewed checkout $AMF_RELEASE; render smoke test still required."
