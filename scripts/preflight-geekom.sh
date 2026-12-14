#!/usr/bin/env bash
# Read-only inventory for AI Media Factory; does not provision or deploy.
set -u
failures=0
section() { printf '\n=== %s ===\n' "$1"; }
check() {
    if ! "$@"; then
        printf 'WARNING: check failed: %s\n' "$1" >&2
        failures=$((failures+1))
    fi
}

section 'HOST AND RESOURCES'
check hostname
check id
check free -h
check df -h /srv/data
if [[ -f /var/run/reboot-required ]]; then echo 'Reboot pending'; fi

section 'DOCKER'
if command -v docker >/dev/null 2>&1 && docker info --format '{{.ServerVersion}}' 2>/dev/null; then
    check docker compose version
    check docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
    check docker network ls
    section 'SERVICE NETWORKS'
    for c in geekom-postgres geekom-n8n geekom-voicestudio geekom-shorts-assembler geekom-hermes-agent geekom-ollama; do
        check docker inspect --format '{{.Name}} {{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' "$c"
    done
    # Use existing local DB authentication; never print passwords or container env.
    # Read-only session with bounded execution time, no password prompt.
    pg_query() {
        timeout 15s docker exec geekom-postgres sh -c '
            export PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=5000"
            exec psql -X -w -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d "$1" -At -c "$2"
        ' sh "$1" "$2"
    }
    section 'DATABASES'
    check pg_query postgres 'SELECT datname FROM pg_database WHERE NOT datistemplate ORDER BY 1;'
    section 'PROYECTOS SCHEMAS'
    check pg_query proyectos "SELECT nspname FROM pg_namespace WHERE nspname NOT LIKE 'pg_%' AND nspname <> 'information_schema' ORDER BY 1;"
    section 'AI_MEDIA_FACTORY TABLES (EMPTY IF ABSENT)'
    check pg_query proyectos "SELECT tablename FROM pg_tables WHERE schemaname='ai_media_factory' ORDER BY 1;"
    section 'OLLAMA MODELS'
    check docker exec geekom-ollama ollama list
else
    echo 'WARNING: Docker unavailable or permission denied.' >&2
    failures=$((failures+1))
fi

section 'LOCAL GIT REPOSITORIES'
find "$HOME" /srv/data /opt -maxdepth 4 -type d -name .git -prune -print 2>/dev/null || echo 'Some directories unavailable.'
section 'GITHUB READ ACCESS'
if command -v git >/dev/null 2>&1 && timeout 15s env GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false GCM_INTERACTIVE=never git ls-remote --exit-code https://github.com/avarap/AI_Media_Factory.git HEAD >/dev/null 2>&1; then
    echo 'Repository reachable with current Git authentication.'
else
    echo 'Repository not reachable non-interactively; check access locally (do not share tokens).'
fi
section 'WEB PORT 8091'
if listeners=$(ss -H -ltn 'sport = :8091' 2>/dev/null); then
    if [[ -z "$listeners" ]]; then echo 'No TCP listener on 8091'; else printf '%s\n' "$listeners"; fi
else
    echo 'WARNING: unable to inspect port 8091.' >&2
    failures=$((failures+1))
fi
section 'SUMMARY'
printf 'Failed checks: %d. No deployment or database changes attempted.\n' "$failures"
if (( failures > 0 )); then exit 1; fi
