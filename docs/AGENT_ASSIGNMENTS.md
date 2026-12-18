# Four-agent parallel plan

Only ChatGPT may merge ready PRs under Toni's authorization and the checks in AGENTS.md. Each agent reads AGENTS.md, BACKLOG.md, relevant skills, and open PRs; works on separate branch and exclusive paths. Assignments below are handoff prompts, not evidence that agents have been contacted.

| Agent | Exclusive scope | Deliverable |
|---|---|---|
| ChatGPT | factory/, infra/ except infra/scripts/local/, channels/MuscleInFrames/routines/ | integration, schema, queue, API, n8n, web, deployment; next QA/license approvals |
| Claude/Antigravity | channels/MuscleInFrames/blender/ | original improved characters, six movements, configurable 30s and 10–15min renderer |
| Gemini | channels/MuscleInFrames/content/, docs/research/ | 3 long scripts and 9 original Shorts with hooks, cues, title/thumbnail briefs and dated sources |
| Hermes local | infra/scripts/local/, docs/benchmarks/ | GEEKOM read-only inventory, isolated Docker render, test DB, TTS, integration and performance evidence |
| Toni | approvals | channel, Suno rights, deployment, professional movement review, manual publication |

## Copyable agent instructions

### Claude
Read visual-production and fitness-content skills. First propose a timer overlay based on channels/MuscleInFrames/routines/week.js (seconds, start inclusive, end exclusive). Coordinate JSON export with Codex. Then review 9:16 and 16:9 profiles, original consistent poses and improved camera. Six beginner movements; test 30s and 10min renders and report measured time and RAM. Preserve render.py CLI compatibility; coordinate new job types before changing API contract. Do not edit factory/ or infra/. No professional approval claim. Draft PR with tests and pending review.

### Gemini
Research original Spanish beginner home fitness content. Produce 3 complete 10–15 minute scripts and 9 independently useful Shorts, timelines, narration, exercise cues, alternatives, safety notes, thumbnail briefs and official policy sources (verify YPP/date). Do not reproduce competitors or invent metrics. Professional review required. Only channels/MuscleInFrames/content/ and docs/research/. Draft PR.

### Hermes
Inspect docker ps, networks, free -h, df -h and existing PostgreSQL database projects read-only if authorized. Confirm schema name ai_media_factory, actual connection/network and least privilege; never use other project schemas. Build and render isolated checkout, ffprobe and full decode, record wall time/RSS. Test service on dedicated disposable amf_test DB, not projects; n8n workflow import and manual run only after approval. Verify local Spanish TTS licensing and quality. Prepare deployment checklist; execute production deployment only with Toni's explicit approval. Never expose ports or secrets. Draft PR with sanitized evidence.

### ChatGPT
Own integration contract and review. Schema-qualified SQL, bounded leased queue, no arbitrary commands, auth and preview. Add approval/license gates before extending production. Verify PRs and CI; merge only under the authorization and safeguards in AGENTS.md. Update backlog; keep scripts compatible with GEEKOM and existing n8n/Komodo.

## Checkpoints
Day 1: independent rendering, scripts, infra inventory and integration foundations.
Day 2: timeline fixture handoff; long routine draft, voice sample, isolated DB/queue tests.
Day 3: integrated draft package (MP4, thumbnail brief, SRT, manifest); technique and licensing review.
Days 4–7: first approved publications only if ready; metrics baseline.
Each PR records agent, base SHA, backlog ID, executed tests, artifacts, blockers and next action. GitHub is shared source of truth. No claim that agents started until their work is observed.

## Fase de arranque vigente
ChatGPT es el único agente con acceso al repo comprobado desde esta conversación. Codex y Hermes deben completar H01–H05 antes de recibir trabajo regular; ver [guía](AGENT_BOOTSTRAP.md). Codex comparte ámbito de integración con ChatGPT por tarea/ruta exclusiva acordada, no por edición simultánea. Claude/Gemini/Antigravity se incorporan después según H12. n8n no puede invocar sesiones externas sin contrato real y autorizado; usar handoff manual mientras tanto.

## Reparto operativo 18/12
No añadir agentes persistentes por ahora. Hermes es el único operador local existente: borradores acotados, revisión inicial de métricas facilitadas, detección de bloqueos y handoff; conservar un solo consumidor. ChatGPT/Codex integración, QA, analítica y PR; Claude rig V5 y visuales cuando reciba tarea; Gemini investigación y guiones bajo handoff manual; Toni decisión editorial, técnica, derechos y publicación. No delegar publicación, compras, SQL de producción ni shell libre al modelo. Cargar solo skills relevantes; reforzadas audience-analytics y production-monitoring. Ver [paso a paso](HERMES_USER_GUIDE.md). No se ha contactado ni activado agentes nuevos.
