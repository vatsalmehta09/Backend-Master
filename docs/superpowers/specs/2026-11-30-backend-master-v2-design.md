# Backend-Master v2 Design Specification

**Date:** 2026-11-30
**Status:** Draft for Review
**Approach:** Lean Core Router + Self-Contained Hub + Targeted Domain Expansion (Approach A)

---

## 1. Problem & Goal

`backend-master` aims to be a single, self-sufficient backend engineering skill so a user only needs `/backend-master` to handle any backend task end-to-end. Currently, four bottlenecks limit this:

1. **Broken Self-Containment:** The repository contains `scripts/backend-detector.py` and 74 bundled sub-skills under `skills/`, while the installed skill directory (`~/.gemini/config/skills/backend-master/`) only receives `SKILL.md`, `REFERENCES.md`, `.claude-plugin`, and `commands/backend-master.md`. `SKILL.md` also references unbundled external skills (`ponytail`, `writing-plans`, `elements-of-style:writing-clearly-and-concisely`) and omits explicit paths to `skills/<name>/SKILL.md` and `scripts/backend-detector.py`.
2. **Context Bloat:** `SKILL.md` is 281 lines (~24.6 KB), loading 22 command definitions, LTM/STM theory, 3 operating modes, 7 anti-patterns, and a 73-skill catalog on every trigger.
3. **Modern Backend Domain Gaps:** Missing dedicated coverage for modern TS/Edge APIs (Hono), typed TS ORMs (Drizzle, Prisma), type-safe RPC (tRPC), background job queues (BullMQ, Celery), AI/MCP backends, and payment/billing webhooks (Stripe).
4. **Missing Targeted Analysis & High-Signal Audit:** Lacks a dedicated flow where the user points to a specific file/module/feature and gets a bulleted backend gap analysis + skill list before planning, and `/backend-master audit` lacks confidence-based noise filtering.

---

## 2. Core Architecture & Self-Contained Packaging

### 2.1 File Responsibilities
- **`SKILL.md` (Lean Core Router — target ≤ 130 lines):**
  - Operating modes (`lite` | `full` | `ultra`) with inlined `ultra` YAGNI rules (delete dead code, strip speculative abstractions, stdlib-first).
  - The **7 Backend Anti-Patterns** (N+1 queries, unparameterized SQL, event-loop blocking, unbounded pagination, silent error swallowing, hardcoded secrets, table-locking migrations).
  - The **3-Phase Hard-Gated Workflow** (Phase 1 Explore & Route → Phase 2 Hard Stop → Phase 3 Execute, Audit & Verify), including inlined architectural task-breakdown rules so `writing-plans` is not required externally.
  - A compact **Task → Sub-Skill Routing Table** mapping backend intents to exact `skills/<name>/SKILL.md` paths (Rule of ≤ 3 sub-skills loaded per task).
  - **Pre-Completion Verification Gate** (tests, linter/typecheck, anti-pattern diff scan, migration safety).
- **`REFERENCES.md` & `commands/backend-master.md` (On-Demand Reference):**
  - Full 22-command palette documentation, LTM/STM session memory details, `BACKEND.md` template, Dynamic Polyglot Engine rules, and the complete categorized sub-skill catalog.
  - Loaded on demand when a user invokes `/backend-master status`, `/backend-master init`, or needs the full catalog.
- **Zero Hard External Dependencies:**
  - Inline essential YAGNI (`ultra`) and task-breakdown (`architectural`) rules directly in `SKILL.md` / `REFERENCES.md`.
  - Keep `brainstorming` and `graft` strictly optional if present in the user's environment.

### 2.2 Explicit Relative Paths & Distribution Parity
- `SKILL.md` must instruct the agent to:
  - Read sub-skills via `skills/<name>/SKILL.md` relative to the `backend-master` root.
  - Run `python scripts/backend-detector.py` during `/backend-master init` or on the first task in an unrecognized repository.
- Update packaging/sync scripts (`scripts/sync-skills.ps1` and local install instructions) so `SKILL.md`, `REFERENCES.md`, `commands/`, `scripts/`, and `skills/` are all present in the installed skill directory.

---

## 3. Workflow, Commands & Quality Gates

### 3.1 3-Phase Execution Flow
1. **Phase 1 — Context Detection & Routing:**
   - Check `BACKEND.md` if present; otherwise run `python scripts/backend-detector.py` (or inspect manifests) to anchor stack invariants.
   - Classify the task:
     - **Spike:** Feasibility probe → 2–3 sentence probe plan.
     - **Bounded:** Scoped change to existing flow → short in-chat design (approach, files touched, tests).
     - **Architectural:** New service/subsystem or breaking interface change → 2–3 approaches with trade-offs and recommendation.
   - Select and read **≤ 3** relevant `skills/<name>/SKILL.md` files from the routing table.
2. **Phase 2 — Strict User Verification Gate (HARD STOP):**
   - No code edits or production file generation before explicit approval.
   - `lite` mode: 1-line confirmation gate (*"Proposed fix: X in Y. Proceed?"*).
   - `full` / `ultra` modes: wait for explicit approval of the proposed design.
3. **Phase 3 — Execution, Audit & Verification:**
   - **Bounded:** Inline TDD (failing test → minimal code → refactor).
   - **Architectural:** Decompose approved design into verifiable file-level tasks; execute via sub-agents (for independent parallel tasks) or sequentially.
   - **Pre-Completion Verification Gate (Mandatory):** Before reporting completion, run and report actual output for:
     1. Relevant unit/integration test suite.
     2. Linter / typecheck (if configured in the repository).
     3. Diff check against the **7 Backend Anti-Patterns**.
     4. Migration safety check if DDL was modified.

### 3.2 New Feature: `/backend-master analyze [target]`
- **Trigger:** Explicit `/backend-master analyze [target]` command, or automatically when the user points to a specific file, endpoint, module, or feature and asks what backend work/skills are needed there.
- **Behavior:**
  1. Inspect `[target]` and `BACKEND.md` / repo context.
  2. Respond strictly in **bullet points**:
     - **Backend Work Needed:** Concrete gaps or requirements at `[target]` (validation, auth/RBAC, schema/indexes, N+1/caching, async queue offload, error handling, tests).
     - **Required Sub-Skills:** Up to 3 curated `skills/<name>` picks with a 1-line reason each (explicitly noting if a domain falls back to the Dynamic Polyglot Engine).
     - **Risks / Anti-Patterns Spotted:** Any existing anti-patterns in `[target]`.
  3. Present a numbered implementation plan for `[target]`, **STOP** at Phase 2 for user approval, and then execute through Phase 3.

### 3.3 Upgraded `/backend-master audit [target]` (Confidence-Filtered 3-Lens Review)
Inspired by `feature-dev`'s quality review model, `/backend-master audit [target]` (and post-implementation review in `full` / `architectural` mode) evaluates changes through **3 focused lenses**:
1. **Correctness & Security:** Logic bugs, race conditions, OWASP Top 10, and the 7 Backend Anti-Patterns.
2. **Simplicity & DRY:** Dead code, duplicate logic, unnecessary wrappers (`ultra`-aligned).
3. **Conventions & Boundaries:** Adherence to `BACKEND.md` invariants and clean module separation.

**Confidence Filtering:**
- Every candidate finding is scored `0–100`.
- **Only report findings with confidence ≥ 80** to eliminate false-positive noise.
- Group findings into **Critical** vs. **Important**, citing exact `file:line`, reason, and concrete fix, then ask the user: *fix now, fix later, or proceed as-is?*

### 3.4 `AUTO` Intent-to-Command Router (`/backend-master auto` & Default Behavior)
- **Trigger:** Default behavior whenever `/backend-master <freeform text>` or `/backend-master auto <text>` is used without an explicit sub-command (or when `backend-master` auto-activates on a natural-language backend request).
- **Behavior:**
  1. **Intent Classification:** Parse the user's wording to select the single best matching command from the palette (e.g., *"why is this endpoint slow?"* → `profile`, *"what backend do I need here?"* → `analyze`, *"check for security holes"* → `audit`, *"add a queue/worker"* → `integrate`, *"make a new endpoint"* → `api`/`scaffold`).
  2. **Transparent Banner:** Announce the resolved command in the single-line status banner (`⚡ [backend-master: AUTO → <command>] [mode: full] Loaded: [<skills>]`) so the user always sees what was chosen and can override if needed.
  3. **Seamless Continuation:** Immediately continue executing that command's workflow (loading its `≤ 3` sub-skills, following Phase 1 → Phase 2 Gate → Phase 3). If the wording implies a sequence (e.g., *"check what's wrong and fix it"*), chain the commands cleanly (`analyze` / `audit` → targeted fix).

---

## 4. Curated Sub-Skill Expansion & Detector Sync

### 4.1 New Verified Sub-Skills (via `/find-skills`)
Add 8 verified, high-install skills to `skills/` and register them in `upstream-lock.json`:

| Domain Gap | Package (`npx skills add`) | Local Skill Name |
|---|---|---|
| Modern Edge/TS API | `yusukebe/hono-skill@hono` | `hono` |
| TS ORM (Drizzle) | `giuseppe-trisciuoglio/developer-kit@drizzle-orm-patterns` | `drizzle-orm-patterns` |
| TS ORM (Prisma) | `prisma/skills@prisma-postgres-setup` | `prisma-postgres-setup` |
| Type-Safe RPC | `bobmatnyc/claude-mpm-skills@trpc-type-safety` | `trpc-type-safety` |
| Node/Redis Job Queues | `sickn33/agentic-awesome-skills@bullmq-specialist` | `bullmq-specialist` |
| Python Job Queues | `affaan-m/ecc@django-celery` | `django-celery` |
| AI / MCP Backends | `jeffallan/claude-skills@mcp-developer` | `mcp-developer` |
| Payments & Webhooks | `stripe/ai@stripe-best-practices` | `stripe-best-practices` |

### 4.2 `scripts/backend-detector.py` Updates
Extend manifest detection in `scripts/backend-detector.py` to recognize:
- JS/TS: `hono`, `drizzle-orm`, `prisma` / `@prisma/client`, `@trpc/server`, `bullmq`, `stripe`, `@modelcontextprotocol/sdk`
- Python: `celery`, `mcp`
Map each detected dependency to its corresponding sub-skill in the JSON/CLI output.

---

## 5. Verification & Quality Checks

1. **Structural Validation (`scripts/validate-skill.ps1`):**
   - Assert every `skills/<name>/SKILL.md` referenced in `SKILL.md`, `REFERENCES.md`, and `scripts/backend-detector.py` exists on disk.
   - Assert `SKILL.md` stays within the ≤ 130-line lean core budget.
   - Assert zero dangling external skill references remain in `SKILL.md`.
2. **Detector & Sync Tests:**
   - Extend `scripts/test-sync.ps1` (or add detector unit tests) to verify `backend-detector.py` detects the 8 new stacks on fixture manifests.
   - Run `npm test` (`pwsh scripts/test-sync.ps1`) and `pwsh scripts/validate-skill.ps1` after implementation.
3. **Install Parity Check:**
   - Verify the synced target directory (`~/.gemini/config/skills/backend-master/`) contains `SKILL.md`, `REFERENCES.md`, `commands/`, `scripts/`, and `skills/`.
