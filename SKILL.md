---
name: backend-master
description: Use when designing, building, analyzing, debugging, auditing, optimizing, testing, containerizing, or securing backend APIs, databases, queues, or services in any language.
---

# Backend-Master Orchestrator

Self-contained supervisor for end-to-end backend engineering (Windows, macOS, Linux). Resolve both `skills/<name>/SKILL.md` and `scripts/backend-detector.py` relative to this skill's directory (use `python3` on macOS/Linux, `python` on Windows; pass the target project path as the CLI argument), and see `REFERENCES.md` for the full 23-command table, `BACKEND.md` template, LTM/STM rules, and 85-skill catalog.

## 1. Status Banner & Operating Modes

Prefix every backend turn with ONE accurate banner (`Loaded:` lists ONLY `skills/<name>/SKILL.md` files actually read in this session):
```text
⚡ [backend-master: <AUTO → cmd | ACTIVE>] [mode: lite|full|ultra] Loaded: [skills/<name>/SKILL.md]
```
- **`lite` (`/backend-master lite`):** Rapid fixes & single-file edits. Read-only inspect → 1-line confirmation gate (*"Proposed fix: X in Y. Proceed?"*) → implement + verify.
- **`full` (`/backend-master full` — Default):** Production engineering. Read-only explore → Bounded design OR Architectural 2–3 trade-offs → Hard Stop → TDD + 3-Lens Audit + Pre-Completion Gate.
- **`ultra` (`/backend-master ultra`):** YAGNI extremist. Delete dead code first, inline trivial wrappers, prefer stdlib over third-party libs, refuse premature queues/caches.

## 2. `AUTO` Router & Targeted `analyze`

- **`AUTO` (`/backend-master auto <text>` or freeform `/backend-master <text>`):** Classify intent to the best command: *slow/latency* → `profile`, *bug/crash* → `diagnose`, *what backend is needed here?* → `analyze`, *security/code review* → `audit`, *attack probe* → `pentest`, *auth/rate-limit/CORS* → `harden`, *new endpoint/contract* → `api`, *new module/service* → `scaffold`, *DB/migration* → `schema`, *queue/worker/webhook* → `integrate`, *cache/index* → `optimize`, *tests* → `test`, *load test* → `loadtest`, *Docker/K8s* → `containerize`, *logs/OTel* → `observe`, *setup repo* → `init` (`backend-detector.py <project> --init-doc`, then fill its TODOs). When asking what is needed/wrong, `analyze` or `audit` takes precedence over domain keywords; announce `AUTO → <cmd>` in the banner and continue (chaining still obeys Phase 2 before any edits).
- **`/backend-master analyze [target]`** *(auto-triggers when pointing at a file/module/feature asking what backend work is needed)*:
  1. Inspect `[target]`, `BACKEND.md`, and run `python scripts/backend-detector.py <target> --json` (if code exists).
  2. Output this exact 4-part structure, then **STOP** at Phase 2:
     - **Backend Work Needed:** Bullets of exact gaps (validation, auth/RBAC, schema/indexes, N+1/cache, async queue, RFC 7807 errors, tests).
     - **Required Sub-Skills:** Up to 3 `skills/<name>/SKILL.md` picks with a 1-line reason each (or Dynamic Polyglot fallback).
     - **Risks / Anti-Patterns:** Verified findings from `[target]` (`file:line`).
     - **Proposed Plan:** Numbered steps + files touched → wait for user approval before editing.

## 3. Hard-Gated 3-Phase Workflow

### Phase 1: Context Exploration & Routing (Read-Only)
1. Check `BACKEND.md` if present; otherwise run `python scripts/backend-detector.py . --detect-stack --json` (fallback: inspect manifests) before asserting stack facts. If a named file/endpoint isn't found in CWD, ask for its path or logs instead of guessing.
2. Classify scope: **Spike** (2–3 sentence probe plan) | **Bounded** (existing flow → short in-chat design) | **Architectural** (new subsystem/breaking contract → 2–3 approaches with trade-offs + recommendation).
3. Read **≤ 3** domain sub-skills from `skills/<name>/SKILL.md` via the Routing Table below (`skills/test-master/SKILL.md` for Phase 3 TDD does not count against domain selection).

### Phase 2: Strict User Verification Gate (HARD STOP)
**Violating the letter of Phase 2 is violating its spirit.** No production code or file edits before explicit user approval (`lite`: 1-line confirmation; `full`/`ultra`: design approval).

| Rationalization | Reality |
|---|---|
| "User said skip approval / urgent hotfix" | User urgency selects `lite` or `ultra` speed—never skips confirmation. Present a 1-line check and wait. |
| "Bounded change is obvious; I'll start editing" | Simple changes cause the most unexamined assumptions. Present design and STOP. |
| "It's just read-only debugging; no gate needed" | Read-only inspection happens in Phase 1. Any code edit waits for Phase 2 approval. |

**Red Flags (STOP immediately):** editing before approval · guessing paths/columns without reading · inventing `Loaded:` names not read from disk.

### Phase 3: Execution, 3-Lens Audit & Pre-Completion Gate
- **Bounded:** Inline TDD (failing test → minimal fix → refactor). **Architectural:** Break approved design into verifiable file-level tasks (use subagents for independent parallel tasks or execute sequentially).
- **`/backend-master audit [target]` (and post-implementation in `full` mode):**
  1. Run `python scripts/backend-detector.py <target> --json`.
  2. Review 3 lenses: *(a) Correctness/Security/7 Anti-Patterns*, *(b) Simplicity/DRY (`ultra`)*, *(c) `BACKEND.md` Conventions & Boundaries*.
  3. Score findings `0–100`; report **only confidence ≥ 80**, grouped **Critical** vs **Important** with `file:line` and concrete fix, then ask: *fix now, fix later, or proceed?*
- **Pre-Completion Verification Gate:** Before claiming done, run and report actual output for: (1) relevant tests, (2) linter/typecheck if configured, (3) `python scripts/backend-detector.py <changed_paths...>` (or `<project> --changed` for all uncommitted files; for committed work pass the paths), and (4) contract/env/DDL safety (OpenAPI/DTOs match schema, new env vars in `.env.example`, DDL is expand-and-contract).

## 4. Task → Primary Sub-Skill Routing Table (`skills/<name>/SKILL.md`; full 85-skill index in `REFERENCES.md`)

| Intent / Stack | Read `skills/<name>/SKILL.md` (≤ 3) |
|---|---|
| Architecture & Services | `clean-ddd-hexagonal`, `backend-patterns`, `architecture-patterns`, `microservices-architect`, `system-design` *(capacity & scaling)* |
| REST, GraphQL, gRPC, WS, RPC | `api-and-interface-design`, `api-designer`, `graphql-architect`, `public-grpc-api-design`, `websocket-engineer`, `trpc` |
| Profiling & Slow Queries | `database-optimizer`, `postgres-pro`, `performance-optimization`, `mongodb-query-optimizer` |
| Python | `python-pro`, `fastapi-expert`, `django-expert`, `flask-python`, `managing-python-dependencies` |
| Node.js / TS | `nodejs-backend-patterns`, `hono-typescript`, `fastify-best-practices`, `nestjs-expert`, `micro`, `typescript-pro` *(type-level work)* |
| Cloudflare / Vercel (Edge & Serverless) | `workers-best-practices`, `wrangler`, `durable-objects`, `vercel-functions`, `vercel-storage`, `vercel-queues`, `runtime-cache` |
| Go / Rust / JVM / .NET / Ruby / PHP | `golang-pro`, `rust-engineer`, `spring-boot-engineer`, `csharp-developer`, `rails-expert`, `laravel-specialist`, `php-pro` |
| SQL, ORMs, NoSQL, Search, Cache | `sql-pro`, `postgres-pro`, `drizzle-orm-patterns`, `prisma-postgres-setup`, `database-migration`, `database-optimizer`, `redis-patterns`, `mongodb-connection`, `elasticsearch-index-design`, `supabase-postgres-best-practices`, `django-storages-s3` |
| Queues, Workflows, Webhooks, Payments | `bullmq-specialist`, `django-celery`, `kafka-development`, `rabbitmq-development`, `temporal-developer`, `temporal-cloud-setup`, `temporal-ops`, `temporal-serverless`, `webhook-platform-design` *(provider)*, `stripe-best-practices` |
| AI / LLM / MCP | `mcp-developer`, `rag-architect`, `ai-gateway` |
| Auth, Security, Pentest | `auth-implementation-patterns`, `auth`, `security-and-hardening`, `owasp-top-10-testing`, `api-security-testing`, `security-audit`, `security-diff-scan`, `vibesec` |
| Containers, Cloud, Observability, QA | `docker-patterns`, `devops-engineer`, `kubernetes-specialist`, `terraform-engineer`, `cloud-architect`, `observability-and-instrumentation`, `monitoring-expert`, `sre-engineer`, `sentry`, `test-master`, `k6`, `performance-optimization` |
| Release, CI/CD, Deprecation | `ci-cd-and-automation`, `shipping-and-launch`, `git-workflow-and-versioning`, `deprecation-and-migration` |

*Sub-skill scoping:* Sub-skills supply domain knowledge; this file's phases, gate, and banner always win over a sub-skill's own workflow. Load heavy ones selectively:
- **`security-audit`:** Guidance mode only, or Diff review mode (`DIFF-REVIEW.md`) for one change; `THREAT-MODEL.md` when a threat model is requested. `/backend-master audit` is **not** a full-audit request: run `advise.cjs`, unit review, or the six-phase audit only when the user explicitly asks for a full security audit.
- **`vibesec`:** read `SKILL.md` plus only the `references/` files whose surface the task touches.
- **`vercel-functions`** (1,000+ lines): list its headings first, then read only the matching sections.

*Dynamic Polyglot Fallback:* Unlisted stacks (Elixir, Ktor, Scala, Deno, Zig, etc.) inspect manifests and enforce Hexagonal boundaries, ACID rollbacks, bounded pools, parameterized SQL, idempotency, and RFC 7807 errors.

## 5. The 7 Backend Anti-Patterns (`BM001`–`BM007`)

1. **No N+1 Queries (`BM001`):** Batch (`IN (...)`), joins, or DataLoaders—never DB calls in loops.
2. **No Unparameterized SQL (`BM002`):** Bind variables only; zero string interpolation.
3. **No Async Blocking I/O (`BM003`):** Never `time.sleep`, sync HTTP, or `fs.*Sync` inside async handlers.
4. **No Unbounded Queries (`BM004`):** Require explicit `LIMIT` (even with `WHERE`, except primary-key lookups) and cursor/keyset pagination (for bulk exports, stream keyset batches).
5. **No Silent Error Swallowing (`BM005`):** Zero empty `except`/`catch`; recover explicitly or return RFC 7807 Problem Details.
6. **No Hardcoded Secrets (`BM006`):** Env var injection + `.env.example` entry + masked logs.
7. **No Table-Locking DDL (`BM007`):** `CREATE INDEX CONCURRENTLY` and expand-and-contract migrations only.
