# Orchestration foundation

Implemented: PostgreSQL schema proyectos.ai_media_factory (seven tables), leased/idempotent demo queue, worker, internal FastAPI with token auth, local web with preview, two manual n8n workflows, Compose, deploy/update scripts, four skills and parallel-agent assignments.
Pending: runtime tests, disposable DB integration, n8n import, GEEKOM deployment and schema creation, approval/licensing gates and long routine renderer. No publishing or external agent dispatch. Review PR #1 then stacked PR. The plan's earlier separate-DB proposal is superseded by this schema decision.
