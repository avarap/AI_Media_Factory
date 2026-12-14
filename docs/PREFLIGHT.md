# Preflight before deploying AI Media Factory

Run from an up-to-date checkout of this repository on Atlantis or GEEKOM. No production service is installed, restarted, migrated or published by these diagnostic scripts.

## Atlantis (PowerShell)

```powershell
git pull --ff-only
.\infra\scripts\preflight-atlantis.ps1
```

If PowerShell policy blocks script execution, do not change the machine-wide policy. Run the Bash diagnostic over SSH directly instead:

```powershell
Get-Content -Raw .\infra\scripts\preflight-geekom.sh | ssh geekom "tr -d '\r' | bash -s"
```

The wrapper checks NVIDIA GPU availability, Git, HP SSH and the GEEKOM inventory. It uses the existing SSH aliases; no repository clone on GEEKOM is required for this method.

## GEEKOM (Linux)

From an existing clone:

```bash
git pull --ff-only
bash infra/scripts/preflight-geekom.sh
```

The diagnostic inspects host resources, Docker services and networks, PostgreSQL database/schema/table names using read-only sessions, Ollama models, existing repository locations, non-interactive GitHub access and the web port 8091. It never prints container environment variables, passwords or Git tokens.

A nonzero exit indicates failed checks; inspect the entire output. GitHub access failure is informational because a private repository may require local credential setup. A listening port is reported, not automatically changed. An empty table list is not proof of migration success. Share the output only after reviewing it for private infrastructure information.

## Validation

2026-12-14: Bash syntax checked with `bash -n`; two isolated mocked command scenarios passed (all checks successful, then PostgreSQL failures plus occupied port). Exact Bash blob tested locally. PowerShell execution and real GEEKOM checks remain pending. No changes were made to the production database, network or containers.

Use the report to select the shared Docker network and confirm `projects.ai_media_factory` before following [the deployment guide](DEPLOY_FACTORY.md). Initial provisioning and production deployment are separate actions.
