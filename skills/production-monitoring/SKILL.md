---
name: production-monitoring
description: Diagnose failed jobs and verify output without confusing render success with approval.
---
Inspect state, attempts, lease and artifact hash. Bounded retries; do not reset active leases. Validate format, duration and full decode; inspect visual/audio and obtain human approval. A succeeded render is still DRAFT. Report queue latency, failures, render time and actual host measurements. Keep logs sanitized.

## Operación Hermes
- Reutilizar MIF-DRAFT y MIF_Hermes_Drafts; un consumidor, ID único, estado persistente, sin duplicar cron. Ver docs/HERMES_USER_GUIDE.md.
- DRAFT editorial no implica render: confirmar JSON local, archivar fila desactivada, pasar a Estudio/cola autorizada. FAILED: conservar estado, revisar causa y máximo de intentos; no borrar locks ni reenviar sin deduplicar. No declarar render automático de Shorts hasta comprobar adaptador/cola. No crear servicios ni publicar.
