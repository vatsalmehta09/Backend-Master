# Backend-Master Reference Guide & Curated Skills Directory

This document holds on-demand reference details moved out of [SKILL.md](SKILL.md) to keep core prompt loading lean: the complete command palette, session memory model (`BACKEND.md`, LTM/STM), Dynamic Polyglot Engine rules, and the full 85-skill upstream directory.

---

## 🕹️ Complete Command Palette (`/backend-master <command> [target]`)

| Command | What it executes | Primary Sub-Skills (`skills/<name>/SKILL.md`) |
|---|---|---|
| `/backend-master auto <text>` *(or freeform)* | Infers the best command from user wording, prints `AUTO → <cmd>` in banner, and continues. | Dynamic Routing |
| `/backend-master analyze [target]` | Inspects a pointed file/module/feature; outputs bulleted needs, ≤ 3 sub-skills, risks, and plan before Phase 2 gate. | Context-driven (`≤ 3`) |
| `/backend-master` / `active` | Locks persistent active orchestrator for the session (default: `full` mode). | Core Orchestrator |
| `/backend-master lite` | Rapid turnaround mode with a 1-line confirmation gate before edits. | Core Orchestrator |
| `/backend-master full` | Default production mode: clean architecture, TDD, 3-lens audit, Pre-Completion Gate. | Core Orchestrator |
| `/backend-master ultra` | YAGNI extremist: delete dead code, strip wrappers, stdlib-first, refuse premature queues/caches. | Inlined YAGNI Rules |
| `/backend-master init` | Runs `python scripts/backend-detector.py . --init-doc` to scaffold `BACKEND.md` (never overwrites), then fills its TODOs from the repo. | Core Orchestrator |
| `/backend-master audit [target]` | Deterministic `backend-detector.py --json` + 3-lens LLM review reporting confidence ≥ 80 findings only. | `owasp-top-10-testing`, `security-audit`, `database-optimizer` |
| `/backend-master diagnose [target]` | Root-cause bugs, crashes, or failing tests via stack traces, logs, and fault isolation. | Framework specialists, `observability-and-instrumentation` |
| `/backend-master profile [target]` | Latency & query profiling (`EXPLAIN ANALYZE`), CPU hotspots, connection pool contention. | `database-optimizer`, `postgres-pro`, `performance-optimization` |
| `/backend-master scaffold [target]` | Clean service, router, handler, or module boilerplate with strict boundaries. | `clean-ddd-hexagonal`, `backend-patterns`, framework specialists |
| `/backend-master schema [target]` | Relational/NoSQL schema design, ORM models, zero-downtime expand/contract migrations. | `sql-pro`, `postgres-pro`, `drizzle-orm-patterns`, `prisma-postgres-setup`, `database-migration` |
| `/backend-master api [target]` | Contract-first APIs: OpenAPI 3.1, Protobuf, GraphQL SDL, tRPC, cursor pagination, idempotency. | `api-and-interface-design`, `public-grpc-api-design`, `graphql-architect`, `trpc` |
| `/backend-master integrate [target]` | Queues, workflows, webhooks, payments: BullMQ, Celery, Kafka, RabbitMQ, Temporal, WebSockets, Stripe. | `bullmq-specialist`, `django-celery`, `kafka-development`, `temporal-developer`, `stripe-best-practices` |
| `/backend-master harden [target]` | Rate limiting, CORS/CSRF, JWT/OIDC/RBAC auth guards, RFC 7807 errors, timeouts, RLS. | `auth-implementation-patterns`, `security-and-hardening`, `auth`, `vibesec` |
| `/backend-master pentest [target]` | Active red-team simulation (SQLi, BOLA/IDOR, SSRF, broken auth, fuzzing). | `api-security-testing`, `owasp-top-10-testing`, `security-diff-scan` |
| `/backend-master test [target]` | Unit & integration test suites, mocks, DB fixtures, coverage checks. | `test-master` |
| `/backend-master loadtest [target]` | k6 load/stress tests for throughput ceilings and p95/p99 latency budgets. | `k6`, `performance-optimization` |
| `/backend-master optimize [target]` | Composite indexes, query rewrites, Redis cache-aside, connection pool tuning. | `database-optimizer`, `redis-patterns`, `runtime-cache` |
| `/backend-master containerize [target]` | Multi-stage Dockerfiles, Docker Compose, unprivileged users, healthchecks, K8s. | `docker-patterns`, `devops-engineer`, `kubernetes-specialist` |
| `/backend-master observe [target]` | OpenTelemetry traces/spans, Prometheus RED/USE metrics, structured JSON logging. | `observability-and-instrumentation`, `monitoring-expert`, `sentry` |
| `/backend-master status` | Prints current activation state, mode, LTM stack invariants, STM task, and loaded skills. | Core Orchestrator |
| `/backend-master off` | Deactivates persistent orchestrator mode. | Core Orchestrator |

---

## 🧠 Session Memory (`BACKEND.md`, LTM & STM)

1. **Durable Project Truth (`BACKEND.md` via `/backend-master init`):**
   - Run `python scripts/backend-detector.py . --init-doc`, then inspect existing configs/migrations to replace every TODO. If `BACKEND.md` exists, update it in place. Without Python, copy the template below.
   - Record **Tech Stack Invariants** (languages, frameworks, package managers), **Data Layer** (DB engines, ORM, migration path, pool limits), **Auth Strategy** (JWT/OIDC/session/RBAC), and **Messaging/Caching** (Redis, BullMQ, Celery, Kafka, RabbitMQ).
2. **In-Session LTM & STM:**
   - **LTM (High Inertia):** Anchors stack invariants for the session; mutates only on explicit migration directives.
   - **STM (Low Inertia):** Tracks the active task window (proposal → feedback → approval → TDD → verification) and resets on task completion or pivot.

### `BACKEND.md` Template

```markdown
# BACKEND.md

Durable backend facts for this repository. Replace every TODO; delete lines that do not apply.

## Tech Stack Invariants
- **Languages:** {languages}
- **Frameworks:** {frameworks}
- **Manifests:** {manifests}
- **Commands (test / lint / run):** TODO

## Data Layer
- **Engines & ORM:** TODO
- **Migration path & tool:** TODO
- **Pool limits & timeouts:** TODO

## Auth Strategy
- **Authentication (JWT / OIDC / session):** TODO
- **Authorization (RBAC / RLS / tenancy):** TODO

## Messaging & Caching
- **Queues, workflows, webhooks:** TODO
- **Cache & invalidation:** TODO

## Conventions & Boundaries
- **Layering / module ownership:** TODO
- **Error envelope (RFC 7807) & logging:** TODO
- **Never touch without approval:** TODO
```

### Detector Modes (`scripts/backend-detector.py`)

| Invocation | Result |
|---|---|
| `<path> [<path> ...] [--json]` | Scan files/directories for `BM001`–`BM007`. Exit `0` clean, `1` findings or missing path. |
| `<project> --changed [--json]` | Scan only files that differ from `HEAD` or are untracked. Exit `2` if git cannot list them. |
| `<project> --detect-stack [--json]` | Languages, frameworks, recommended sub-skills. |
| `<project> --init-doc` | Write `BACKEND.md` from the detected stack; exit `1` if it exists. |

Findings are pattern-based leads: confirm each against the code. `SELECT *` by primary key (`id`/`uuid`) counts as bounded.

---

## 🌐 Dynamic Polyglot Engine (Unlisted Languages)

When working in stacks without a dedicated sub-skill (e.g., **Elixir/Phoenix**, **Kotlin/Ktor**, **Scala/Akka**, **C++/Crow**, **Swift/Vapor**, **Zig**, **Clojure/Ring**, **Deno/Fresh**, **Bun/Elysia**):
1. Inspect manifests (`mix.exs`, `build.gradle.kts`, `CMakeLists.txt`, `Package.swift`, `project.clj`, `deno.json`).
2. Enforce universal invariants: Hexagonal domain/transport separation, ACID transaction rollback, bounded pools/timeouts, parameterized queries, idempotency keys on `POST`/`PATCH`, and RFC 7807 error envelopes.
3. Apply native concurrency primitives (BEAM supervision trees, Kotlin coroutines, Java virtual threads, Scala actors, Swift tasks).

---

## 📚 Complete Index of All 85 Curated Sub-Skills

### 1. Core Architecture & System Design (5 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`clean-ddd-hexagonal`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/clean-ddd-hexagonal) | `npx skills add anthropics/skills@clean-ddd-hexagonal` |
| **`backend-patterns`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/backend-patterns) | `npx skills add jeffallan/claude-skills@backend-patterns` |
| **`architecture-patterns`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/architecture-patterns) | `npx skills add jeffallan/claude-skills@architecture-patterns` |
| **`microservices-architect`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/microservices-architect) | `npx skills add jeffallan/claude-skills@microservices-architect` |
| **`system-design`** | [Wondel.ai](https://github.com/wondelai) | [wondelai/skills](https://github.com/wondelai/skills/tree/main/system-design) | `npx skills add wondelai/skills@system-design` |

### 2. API Design, Web Protocols & Inter-Service IPC (7 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`api-and-interface-design`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/api-and-interface-design) | `npx skills add anthropics/skills@api-and-interface-design` |
| **`graphql-architect`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/graphql-architect) | `npx skills add jeffallan/claude-skills@graphql-architect` |
| **`api-designer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/api-designer) | `npx skills add jeffallan/claude-skills@api-designer` |
| **`trpc`** | [Mindrally](https://github.com/mindrally) | [mindrally/skills](https://github.com/mindrally/skills/tree/main/trpc) | `npx skills add mindrally/skills@trpc` |
| **`websocket-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/websocket-engineer) | `npx skills add jeffallan/claude-skills@websocket-engineer` |
| **`public-grpc-api-design`** | [Samuel Berthe (samber)](https://github.com/samber) | [samber/developer-platform-skills](https://github.com/samber/developer-platform-skills/tree/main/skills/public-grpc-api-design) | `npx skills add samber/developer-platform-skills@public-grpc-api-design` |
| **`webhook-platform-design`** | [Samuel Berthe (samber)](https://github.com/samber) | [samber/developer-platform-skills](https://github.com/samber/developer-platform-skills/tree/main/skills/webhook-platform-design) | `npx skills add samber/developer-platform-skills@webhook-platform-design` |

### 3. Databases, ORMs, Caching & Data Evolution (14 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`sql-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/sql-pro) | `npx skills add jeffallan/claude-skills@sql-pro` |
| **`postgres-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/postgres-pro) | `npx skills add jeffallan/claude-skills@postgres-pro` |
| **`drizzle-orm-patterns`** | [Giuseppe Trisciuoglio](https://github.com/giuseppe-trisciuoglio) | [giuseppe-trisciuoglio/developer-kit](https://github.com/giuseppe-trisciuoglio/developer-kit) | `npx skills add giuseppe-trisciuoglio/developer-kit@drizzle-orm-patterns` |
| **`prisma-postgres-setup`** | [Prisma](https://github.com/prisma) | [prisma/skills](https://github.com/prisma/skills) | `npx skills add prisma/skills@prisma-postgres-setup` |
| **`database-optimizer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/database-optimizer) | `npx skills add jeffallan/claude-skills@database-optimizer` |
| **`database-migration`** | [W.S. Hobson](https://github.com/wshobson) | [wshobson/agents](https://github.com/wshobson/agents/tree/main/skills/database-migration) | `npx skills add wshobson/agents@database-migration` |
| **`redis-patterns`** | [Affaan M](https://github.com/affaan-m) | [affaan-m/ecc](https://github.com/affaan-m/ecc/tree/main/skills/redis-patterns) | `npx skills add affaan-m/ecc@redis-patterns` |
| **`mongodb-connection`** | [MongoDB Inc.](https://github.com/mongodb) | [mongodb/agent-skills](https://github.com/mongodb/agent-skills/tree/main/skills/mongodb-connection) | `npx skills add mongodb/agent-skills@mongodb-connection` |
| **`mongodb-query-optimizer`** | [MongoDB Inc.](https://github.com/mongodb) | [mongodb/agent-skills](https://github.com/mongodb/agent-skills/tree/main/skills/mongodb-query-optimizer) | `npx skills add mongodb/agent-skills@mongodb-query-optimizer` |
| **`elasticsearch-index-design`** | [Elastic](https://github.com/elastic) | [elastic/agent-skills](https://github.com/elastic/agent-skills/tree/main/skills/elasticsearch-index-design) | `npx skills add elastic/agent-skills@elasticsearch-index-design` |
| **`supabase-postgres-best-practices`** | [Supabase](https://github.com/supabase) | [supabase/agent-skills](https://github.com/supabase/agent-skills/tree/main/skills/supabase-postgres-best-practices) | `npx skills add supabase/agent-skills@supabase-postgres-best-practices` |
| **`django-storages-s3`** | [Awais](https://github.com/awais786) | [awais786/skills](https://github.com/awais786/skills/tree/main/skills/django-storages-s3) | `npx skills add awais786/skills@django-storages-s3` |
| **`runtime-cache`** | [Vercel Labs](https://github.com/vercel-labs) | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/runtime-cache) | `npx skills add vercel-labs/agent-skills@runtime-cache` |
| **`vercel-storage`** | [Vercel Labs](https://github.com/vercel-labs) | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/vercel-storage) | `npx skills add vercel-labs/agent-skills@vercel-storage` |

### 4. Language & Framework Specialists (18 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`python-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/python-pro) | `npx skills add jeffallan/claude-skills@python-pro` |
| **`fastapi-expert`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/fastapi-expert) | `npx skills add jeffallan/claude-skills@fastapi-expert` |
| **`django-expert`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/django-expert) | `npx skills add jeffallan/claude-skills@django-expert` |
| **`flask-python`** | [Mindrally](https://github.com/mindrally) | [mindrally/skills](https://github.com/mindrally/skills/tree/main/flask-python) | `npx skills add mindrally/skills@flask-python` |
| **`managing-python-dependencies`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/managing-python-dependencies) | `npx skills add anthropics/skills@managing-python-dependencies` |
| **`hono-typescript`** | [Mindrally](https://github.com/mindrally) | [mindrally/skills](https://github.com/mindrally/skills/tree/main/hono-typescript) | `npx skills add mindrally/skills@hono-typescript` |
| **`nestjs-expert`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/nestjs-expert) | `npx skills add jeffallan/claude-skills@nestjs-expert` |
| **`nodejs-backend-patterns`** | [W.S. Hobson](https://github.com/wshobson) | [wshobson/agents](https://github.com/wshobson/agents/tree/main/skills/nodejs-backend-patterns) | `npx skills add wshobson/agents@nodejs-backend-patterns` |
| **`fastify-best-practices`** | [Matteo Collina](https://github.com/mcollina) | [mcollina/skills](https://github.com/mcollina/skills/tree/main/fastify-best-practices) | `npx skills add mcollina/skills@fastify-best-practices` |
| **`micro`** | [Vercel](https://github.com/vercel) | [vercel/micro](https://github.com/vercel/micro) | `npx skills add vercel-labs/agent-skills@micro` |
| **`typescript-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/plugin/skills/typescript-pro) | `npx skills add jeffallan/claude-skills@typescript-pro` |
| **`golang-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/golang-pro) | `npx skills add jeffallan/claude-skills@golang-pro` |
| **`rust-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/rust-engineer) | `npx skills add jeffallan/claude-skills@rust-engineer` |
| **`spring-boot-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/spring-boot-engineer) | `npx skills add jeffallan/claude-skills@spring-boot-engineer` |
| **`csharp-developer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/csharp-developer) | `npx skills add jeffallan/claude-skills@csharp-developer` |
| **`rails-expert`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/rails-expert) | `npx skills add jeffallan/claude-skills@rails-expert` |
| **`laravel-specialist`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/laravel-specialist) | `npx skills add jeffallan/claude-skills@laravel-specialist` |
| **`php-pro`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/php-pro) | `npx skills add jeffallan/claude-skills@php-pro` |

### 5. Workflows, Queues, AI Backends & Payments (13 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`bullmq-specialist`** | [Sickn33](https://github.com/sickn33) | [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills) | `npx skills add sickn33/agentic-awesome-skills@bullmq-specialist` |
| **`django-celery`** | [Affaan M](https://github.com/affaan-m) | [affaan-m/ecc](https://github.com/affaan-m/ecc) | `npx skills add affaan-m/ecc@django-celery` |
| **`temporal-developer`** | Temporal / Community | [temporalio/skills](https://github.com/temporalio/skills/tree/main/skills/temporal-developer) | `npx skills add temporalio/skills@temporal-developer` |
| **`temporal-cloud-setup`** | Temporal / Community | [temporalio/skills](https://github.com/temporalio/skills/tree/main/skills/temporal-cloud-setup) | `npx skills add temporalio/skills@temporal-cloud-setup` |
| **`temporal-ops`** | Temporal / Community | [temporalio/skills](https://github.com/temporalio/skills/tree/main/skills/temporal-ops) | `npx skills add temporalio/skills@temporal-ops` |
| **`temporal-serverless`** | Temporal / Community | [temporalio/skills](https://github.com/temporalio/skills/tree/main/skills/temporal-serverless) | `npx skills add temporalio/skills@temporal-serverless` |
| **`kafka-development`** | [Mindrally](https://github.com/mindrally) | [mindrally/skills](https://github.com/mindrally/skills/tree/main/skills/kafka-development) | `npx skills add mindrally/skills@kafka-development` |
| **`rabbitmq-development`** | [Mindrally](https://github.com/mindrally) | [mindrally/skills](https://github.com/mindrally/skills/tree/main/skills/rabbitmq-development) | `npx skills add mindrally/skills@rabbitmq-development` |
| **`vercel-queues`** | [Vercel Labs](https://github.com/vercel-labs) | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/vercel-queues) | `npx skills add vercel-labs/agent-skills@vercel-queues` |
| **`mcp-developer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills) | `npx skills add jeffallan/claude-skills@mcp-developer` |
| **`rag-architect`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/rag-architect) | `npx skills add jeffallan/claude-skills@rag-architect` |
| **`ai-gateway`** | [Vercel Labs](https://github.com/vercel-labs) | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/ai-gateway) | `npx skills add vercel-labs/agent-skills@ai-gateway` |
| **`stripe-best-practices`** | [Stripe](https://github.com/stripe) | [stripe/ai](https://github.com/stripe/ai) | `npx skills add stripe/ai@stripe-best-practices` |

### 6. Production Readiness, Containerization, Cloud & DevOps (17 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`devops-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/devops-engineer) | `npx skills add jeffallan/claude-skills@devops-engineer` |
| **`docker-patterns`** | [Affaan M](https://github.com/affaan-m) | [affaan-m/ecc](https://github.com/affaan-m/ecc/tree/main/skills/docker-patterns) | `npx skills add affaan-m/ecc@docker-patterns` |
| **`cloud-architect`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/cloud-architect) | `npx skills add jeffallan/claude-skills@cloud-architect` |
| **`shipping-and-launch`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/shipping-and-launch) | `npx skills add anthropics/skills@shipping-and-launch` |
| **`ci-cd-and-automation`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/ci-cd-and-automation) | `npx skills add anthropics/skills@ci-cd-and-automation` |
| **`git-workflow-and-versioning`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/git-workflow-and-versioning) | `npx skills add anthropics/skills@git-workflow-and-versioning` |
| **`deprecation-and-migration`** | [Addy Osmani](https://github.com/addyosmani) | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/main/skills/deprecation-and-migration) | `npx skills add addyosmani/agent-skills@deprecation-and-migration` |
| **`observability-and-instrumentation`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/observability-and-instrumentation) | `npx skills add anthropics/skills@observability-and-instrumentation` |
| **`monitoring-expert`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/monitoring-expert) | `npx skills add jeffallan/claude-skills@monitoring-expert` |
| **`sentry`** | Sentry / Community | [getsentry/agent-skills](https://github.com/getsentry/agent-skills/tree/main/skills/sentry) | `npx skills add getsentry/agent-skills@sentry` |
| **`kubernetes-specialist`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/kubernetes-specialist) | `npx skills add jeffallan/claude-skills@kubernetes-specialist` |
| **`terraform-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/terraform-engineer) | `npx skills add jeffallan/claude-skills@terraform-engineer` |
| **`sre-engineer`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/sre-engineer) | `npx skills add jeffallan/claude-skills@sre-engineer` |
| **`workers-best-practices`** | [Cloudflare](https://github.com/cloudflare) | [cloudflare/skills](https://github.com/cloudflare/skills/tree/main/skills/workers-best-practices) | `npx skills add cloudflare/skills@workers-best-practices` |
| **`wrangler`** | [Cloudflare](https://github.com/cloudflare) | [cloudflare/skills](https://github.com/cloudflare/skills/tree/main/skills/wrangler) | `npx skills add cloudflare/skills@wrangler` |
| **`durable-objects`** | [Cloudflare](https://github.com/cloudflare) | [cloudflare/skills](https://github.com/cloudflare/skills/tree/main/skills/durable-objects) | `npx skills add cloudflare/skills@durable-objects` |
| **`vercel-functions`** | [Vercel](https://github.com/vercel) | [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin/tree/main/skills/vercel-functions) | `npx skills add vercel/vercel-plugin@vercel-functions` |

### 7. Testing, Load Profiling & QA (3 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`test-master`** | [Jeff Allan](https://github.com/Jeffallan) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/tree/main/skills/test-master) | `npx skills add jeffallan/claude-skills@test-master` |
| **`k6`** | [Grafana Labs](https://github.com/grafana) | [grafana/skills](https://github.com/grafana/skills/tree/main/skills/k6) | `npx skills add grafana/skills@k6` |
| **`performance-optimization`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/performance-optimization) | `npx skills add anthropics/skills@performance-optimization` |

### 8. Security, Authentication & Hardening (8 Skills)
| Skill | Upstream Author | GitHub Source | Install Command |
|---|---|---|---|
| **`auth-implementation-patterns`** | [W.S. Hobson](https://github.com/wshobson) | [wshobson/agents](https://github.com/wshobson/agents/tree/main/skills/auth-implementation-patterns) | `npx skills add wshobson/agents@auth-implementation-patterns` |
| **`auth`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/auth) | `npx skills add anthropics/skills@auth` |
| **`security-and-hardening`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/security-and-hardening) | `npx skills add anthropics/skills@security-and-hardening` |
| **`security-audit`** | Cloudflare / Community | [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `npx skills add cloudflare/security-audit-skill@security-audit` |
| **`security-diff-scan`** | Anthropics / Community | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/security-diff-scan) | `npx skills add anthropics/skills@security-diff-scan` |
| **`owasp-top-10-testing`** | [Strix Security](https://github.com/usestrix) | [usestrix/strix](https://github.com/usestrix/strix/tree/main/skills/owasp-top-10-testing) | `npx skills add usestrix/strix@owasp-top-10-testing` |
| **`api-security-testing`** | [Strix Security](https://github.com/usestrix) | [usestrix/strix](https://github.com/usestrix/strix/tree/main/skills/api-security-testing) | `npx skills add usestrix/strix@api-security-testing` |
| **`vibesec`** | [BehiSecc](https://github.com/BehiSecc) | [BehiSecc/VibeSec-Skill](https://github.com/BehiSecc/VibeSec-Skill) | `npx skills add BehiSecc/VibeSec-Skill@vibesec` |

---

> [!NOTE]
> **Engineering Review Policy**: Backend-Master synthesizes open-source community skills. Always verify all architectural plans, database migrations, and generated code before applying them to production.
