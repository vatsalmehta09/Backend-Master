# Backend-Master v2 Design Specification

**Date:** 2026-11-30
**Status:** Ready for Implementation Plan
**Approach:** Lean Core Router + Self-Contained Hub + Targeted Domain Expansion (Approach A + Audit Fixes)

---

## 1. Problem & Goal

`backend-master` aims to be a single, self-sufficient backend engineering skill so a user only needs `/backend-master` to handle any backend task end-to-end. Deep audit of the repository and installed copy uncovered six core gaps:

1. **Broken Self-Containment & Packaging Drift:** `skills/backend-master/SKILL.md` is a byte-for-byte duplicate of root `SKILL.md` (inflating `skills/` to 74 folders), while `~/.gemini/config/skills/backend-master/` lacks `scripts/` and `skills/`, holds an outdated untracked `commands/backend-master.md` (not in Git), and `SKILL.md` references unbundled external skills (`ponytail`, `writing-plans`, `elements-of-style`).
2. **Context Bloat & SDO Friction:** `SKILL.md` is 281 lines (~24.6 KB), loading 22 command definitions, LTM/STM prose, 3 modes, 7 anti-patterns, and a 73-skill catalog every trigger. Its YAML `description` summarizes role/scope instead of following Skill Discovery Optimization ("Use when...").
3. **Zoom-Specific Misrouting in `skills/`:** `skills/rest-api` (`build-zoom-rest-api-app`), `skills/oauth` (`zoom-oauth`), and `skills/websockets` (`setup-zoom-websockets`) are Zoom SDK skills rather than general backend skills, and `skills/auth` is Next.js-only.
4. **Detector & Script Bugs (`scripts/`):**
   - `scripts/backend-detector.py` advertises `BM007` (table-locking DDL) in `--help`, but `BM007` is not implemented in `REGEX_RULES` or `scan_file()`.
   - `BM003` fires `time.sleep(` / `requests.get(` across all `.py` files instead of scoping Python async blocking checks inside `ast.AsyncFunctionDef`.
   - No deterministic stack/manifest detector exists for `/backend-master init` or `AUTO` routing.
   - `scripts/sync-skills.ps1` and `scripts/check-updates.ps1` hardcode `C:\Users\VATSAL M\.agents\skills` instead of `$HOME`, and `scripts/test-sync.ps1` duplicates helper code instead of testing real scripts.
5. **Modern Backend Domain Gaps:** Missing dedicated coverage for Hono, Drizzle ORM, Prisma, tRPC, BullMQ, Celery, MCP servers, Stripe payments/webhooks, and general backend JWT/OAuth2/RBAC auth.
6. **Missing Guided Intent Flows:** Lacks `AUTO` (freeform intent → best command), `analyze [target]` (bulleted backend needs + skill list → plan → execute for a pointed-out part), and `/feature-dev`-style confidence-filtered (≥ 80) 3-lens auditing.

---

## 2. Core Architecture & Self-Contained Packaging

### 2.1 File Responsibilities & SDO
- **`SKILL.md` (Lean Core Router — target ≤ 130 lines):**
  - **SDO YAML Frontmatter:** `name: backend-master` and `description` starting with `"Use when..."` describing triggering symptoms/situations only (≤ 500 chars, no workflow summary).
  - Operating modes (`lite` | `full` | `ultra`) with inlined `ultra` YAGNI rules (delete dead code, strip speculative abstractions, stdlib-first).
  - The **7 Backend Anti-Patterns** + **Red Flags / Rationalization Table** (per `writing-skills` discipline bulletproofing).
  - The **3-Phase Hard-Gated Workflow** (Phase 1 Explore & Route → Phase 2 Hard Stop → Phase 3 Execute, Audit & Verify), including inlined architectural task-breakdown rules.
  - Compact **Task → Sub-Skill Routing Table** mapping intents to exact `skills/<name>/SKILL.md` paths (Rule of ≤ 3 sub-skills loaded per task).
  - **Pre-Completion Verification Gate** (tests, linter/typecheck, `python scripts/backend-detector.py`, cross-layer contract & `.env.example` check).
- **`REFERENCES.md` & `commands/backend-master.md` (On-Demand Reference, Tracked in Git):**
  - Full command palette (`auto`, `analyze`, `init`, `audit`, `diagnose`, `profile`, `scaffold`, `schema`, `api`, `integrate`, `harden`, `pentest`, `test`, `loadtest`, `optimize`, `containerize`, `observe`, `status`, `off`, `lite`, `full`, `ultra`, `unlazy`).
  - LTM/STM session memory model, `BACKEND.md` template, and Dynamic Polyglot Engine rules.
  - Full categorized sub-skill catalog + upstream links.
- **Zero Hard External Dependencies:**
  - Inline essential `ultra` (YAGNI) and `architectural` (task breakdown) rules directly. Keep `brainstorming` and `graft` strictly optional.

### 2.2 Clean Repo Structure & Distribution Parity
- Remove recursive duplicate `skills/backend-master/`.
- Track `commands/backend-master.md` inside the repository root (`commands/backend-master.md`).
- Replace hardcoded `C:\Users\VATSAL M\.agents\skills` in `scripts/sync-skills.ps1` and `scripts/check-updates.ps1` with `Join-Path $HOME ".agents\skills"` (and add `-InstallTarget` / deploy support to sync `SKILL.md`, `REFERENCES.md`, `commands/`, `scripts/`, and `skills/` into `~/.gemini/config/skills/backend-master/` and `~/.agents/skills/backend-master/`).

---

## 3. Workflow, Commands & Quality Gates

### 3.1 `AUTO` Intent-to-Command Router (`/backend-master auto` & Default Behavior)
- **Trigger:** Default whenever `/backend-master <freeform text>` or `/backend-master auto <text>` is used without an explicit sub-command, or on automatic activation.
- **Behavior:**
  1. Parse the user's wording and map to the best matching command (`profile`, `analyze`, `audit`, `diagnose`, `scaffold`, `schema`, `api`, `integrate`, `harden`, `pentest`, `test`, `loadtest`, `optimize`, `containerize`, `observe`, `init`).
  2. Print the resolved command in the single-line banner: `⚡ [backend-master: AUTO → <command>] [mode: full] Loaded: [<skills>]`.
  3. Immediately continue into that command's workflow (chaining cleanly if the request implies a sequence such as *"audit and fix"*).

### 3.2 `/backend-master analyze [target]` (Pointed-Part Gap Analysis)
- **Trigger:** Explicit `/backend-master analyze [target]` or whenever the user points at a specific file, endpoint, module, or feature and asks what backend work/skills are needed there.
- **Output Recipe (Fixed Structure):**
  1. **Context & Gaps Needed** — concise bullet points of exact backend requirements at `[target]` (validation, auth/RBAC, schema/indexes, N+1/caching, async queue offload, error handling, tests).
  2. **Backend Skills Required** — up to 3 curated `skills/<name>/SKILL.md` picks with a 1-line reason each (noting Dynamic Polyglot fallback if applicable).
  3. **Risks / Anti-Patterns Spotted** — findings from inspecting `[target]` (and running `backend-detector.py` if code exists).
  4. **Proposed Plan** — numbered implementation steps + files touched → **HARD STOP** at Phase 2 for user approval → Phase 3 Execution & Verification.

### 3.3 Upgraded `/backend-master audit [target]` (Deterministic + 3-Lens Confidence ≥ 80)
1. **Deterministic Pass:** Run `python scripts/backend-detector.py <target> --json` first to catch `BM001`–`BM007` zero-cost.
2. **3-Lens LLM Review:**
   - **Correctness & Security:** Bugs, race conditions, OWASP Top 10, 7 Anti-Patterns.
   - **Simplicity & DRY:** Dead code, duplicate logic, speculative abstractions (`ultra`-aligned).
   - **Conventions & Boundaries:** `BACKEND.md` invariants, cross-layer contract & `.env.example` consistency.
3. **Confidence Filtering (`≥ 80`):** Score each candidate `0–100`; report **only ≥ 80** grouped as **Critical** vs. **Important** with `file:line`, reason, and concrete fix, then ask: *fix now, fix later, or proceed as-is?*

### 3.4 Pre-Completion Verification Gate (Phase 3 Exit)
Before claiming any backend task is complete, the agent must run and report actual output for:
1. Relevant test suite (`pytest`, `npm test`, `go test`, `cargo test`, etc.).
2. Linter / typecheck (if configured).
3. `python scripts/backend-detector.py <changed_paths>` (exit code 0).
4. Cross-layer & safety check: OpenAPI/DTO types match schema changes, new env vars exist in `.env.example`, and any DDL uses expand-and-contract.

---

## 4. Sub-Skill Cleanup, Expansion & Detector Upgrades

### 4.1 Remove Zoom-Proprietary Misroutes (3 Skills)
Remove `skills/rest-api` (`build-zoom-rest-api-app`), `skills/oauth` (`zoom-oauth`), and `skills/websockets` (`setup-zoom-websockets`), plus the recursive `skills/backend-master/`. `api-and-interface-design` / `api-designer` and `websocket-engineer` already cover REST and WebSockets cleanly.

### 4.2 Add 9 Verified Backend Sub-Skills (via `/find-skills`)
Install into `skills/` and register in `upstream-lock.json` + `scripts/sync-skills.ps1`:

| Domain | Package (`npx skills add`) | Local Folder |
|---|---|---|
| General Backend Auth (JWT/OAuth2/RBAC) | `wshobson/agents@auth-implementation-patterns` | `auth-implementation-patterns` |
| Modern Edge/TS API | `yusukebe/hono-skill@hono` | `hono` |
| TS ORM (Drizzle) | `giuseppe-trisciuoglio/developer-kit@drizzle-orm-patterns` | `drizzle-orm-patterns` |
| TS ORM (Prisma) | `prisma/skills@prisma-postgres-setup` | `prisma-postgres-setup` |
| Type-Safe RPC | `bobmatnyc/claude-mpm-skills@trpc-type-safety` | `trpc-type-safety` |
| Node/Redis Job Queues | `sickn33/agentic-awesome-skills@bullmq-specialist` | `bullmq-specialist` |
| Python Job Queues | `affaan-m/ecc@django-celery` | `django-celery` |
| AI / MCP Backends | `jeffallan/claude-skills@mcp-developer` | `mcp-developer` |
| Payments & Webhooks | `stripe/ai@stripe-best-practices` | `stripe-best-practices` |

### 4.3 `scripts/backend-detector.py` Upgrades
1. **Implement `BM007`:** Detect table-locking DDL (`ALTER TABLE ... ADD COLUMN ... DEFAULT ...` without `CONCURRENTLY` / nullable two-step, `CREATE INDEX` without `CONCURRENTLY`, `DROP COLUMN` / `ALTER COLUMN TYPE` in `.sql` and migration files).
2. **Fix `BM003` False Positives:** Move Python blocking I/O detection (`time.sleep`, `requests.*`, `urllib.request.urlopen`) into the Python AST walker restricted strictly to `ast.AsyncFunctionDef` bodies.
3. **Add `--json` Output:** Structured JSON violations for programmatic consumption in `/backend-master audit` and `analyze`.
4. **Add `--detect-stack` Mode:** Inspect workspace manifests (`package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle*`, `composer.json`, `Gemfile`, `*.csproj`, `Dockerfile`, `docker-compose*`) and emit detected languages, frameworks, ORMs, DBs, queues, and recommended `skills/<name>` matches for `/backend-master init` and `AUTO`.

---

## 5. Verification & Skill TDD Plan (`writing-skills`)

1. **Automated Code & Structural Tests:**
   - Python unit tests (`tests/test_backend_detector.py` via `unittest` — stdlib only) covering `BM001`–`BM007` (including async-only `BM003` and `BM007` DDL), `--json`, and `--detect-stack` on fixture manifests.
   - `scripts/validate-skill.ps1` verifying: `SKILL.md` ≤ 130 lines, SDO description starts with `"Use when..."`, zero broken `skills/<name>/SKILL.md` references, zero `skills/backend-master/` self-duplicate, and valid `upstream-lock.json` counts.
   - `npm test` runs `test-sync.ps1`, `validate-skill.ps1`, and `python -m unittest discover tests`.
2. **Skill Behavioral TDD (Pressure Scenarios per `writing-skills`):**
   - Run fresh-context subagent scenarios testing: (a) Phase 2 Hard Stop under "just implement it quickly" time pressure, (b) `AUTO` command selection from natural-language prompts, and (c) `analyze` bulleted output + `skills/<name>` selection.
3. **Install Parity Verification:**
   - Sync updated package to `~/.gemini/config/skills/backend-master/` and `~/.agents/skills/backend-master/` and verify `SKILL.md`, `REFERENCES.md`, `commands/`, `scripts/`, and `skills/` are all present.
