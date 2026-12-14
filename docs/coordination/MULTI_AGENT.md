# Multi-agent coordination

GitHub is the shared source of truth. No agent assumes another agent is online or has received instructions. Toni can give each agent its issue link. Logical owner is not a GitHub assignee.

| Lane | Issue | Branch prefix | Exclusive scope |
|---|---|---|---|
| Claude / Antigravity | #3 | agent/claude/ | channels/MuscleInFrames/blender/, visual tests |
| Gemini | #4 | agent/gemini/ | channels/MuscleInFrames/content/, docs/research/ |
| Hermes / Ollama | #5 | agent/hermes/ | infra/scripts/local/, docs/benchmarks/ |
| ChatGPT | #6 | agent/chatgpt/ | factory/, infra/ except scripts/local/, channels/MuscleInFrames/routines/, integration and coordination |

Proposed visual handoff for #3: review the overlay against routines/preview.html before changing the renderer. Await acceptance.

## Start and finish protocol
1. Read main AGENTS.md, BACKLOG.md, relevant skills and assigned issue; inspect open PRs and comments.
2. Before editing, comment on the issue with agent, specific scope, base SHA, branch, expected deliverable and blockers. Use a separate branch from current main. One active author per task; if a claim is ambiguous, ask coordinator to resolve, do not overwrite. Comments are a convention, not an atomic lock.
3. If an interface change is needed, propose it on the issue before implementation; ChatGPT coordinates with consumers. Avoid edits to shared paths without agreement.
4. Work on one small independently verifiable increment. Commit, run tests and open PR with issue reference, exact base, tests executed and pending, artifact path/hash and next action. No claims of actual execution without evidence. Only use Closes when all acceptance criteria are met.
5. On handoff, comment with PR URL and unresolved blockers. Do not expose secrets, publish videos, purchase services or deploy to production without separate approval.
6. Open draft PRs for review. No automatic merge.

## Integration milestones
A. Claude and Gemini agree a versioned timeline fixture; Gemini drafts scripts in parallel, Claude renders without depending on the service.
B. Hermes validates CPU render and TTS in isolation; ChatGPT validates queue and API against disposable database. Use production database projects schema ai_media_factory only with approved setup.
C. ChatGPT integrates reviewed renderer, scripts and audio into one draft package; independently verify duration, decoding, licensing, movement technique, and preview.
D. Human approval and publication remain separate from code merge; review metrics after publication.

## Copyable launch instruction
Open your assigned issue in https://github.com/avarap/AI_Media_Factory, read main and this document, claim your specific work in an issue comment, then implement the acceptance criteria on your own branch. Do not merely produce a plan. Create a PR with tests and evidence and report blockers on the issue. If you have no repository write access, provide a patch or files and explicitly state the limitation.

Do not create a second ticket for the same scope. The four lanes can proceed concurrently; dependencies A–D gate integration, not initial development. External agents need their own authorized access to the private repository; the issues do not launch them automatically.
