---
name: database-management
description: Maintain PostgreSQL schema and leased queue safely.
---
Use existing database proyectos, dedicated schema ai_media_factory and least-privilege runtime. Schema-qualified SQL. Review migrations, no DDL elsewhere, no global grants changes. Check inherited privileges. Never truncate production; integration tests only disposable amf_test. Transactional claim with SKIP LOCKED, stable keys, reject stale leases. Back up before approved production changes. Report evidence.
