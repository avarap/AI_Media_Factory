---
name: deployment
description: Deploy and update reviewed AMF Docker services with rollback.
---
Reuse existing PostgreSQL/n8n. Inspect GEEKOM first. Read docs/DEPLOY_FACTORY.md, separate secrets from Git, least privilege and local web only. Require approval before production role/schema/network changes and automatic update activation. Build and preflight, health check, smoke test, record SHA. Refuse unreviewed migrations; rollback documented, no destructive volume deletion. Choose Komodo OR systemd for updates. Report actual tests, no invented deployment.
