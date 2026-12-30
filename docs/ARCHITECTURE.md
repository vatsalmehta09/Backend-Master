# Backend-Master System Architecture

This document provides a comprehensive architectural overview of **`Backend-Master`**, explaining how the orchestrator processes user intent, manages memory, routes skills, enforces quality gates, and executes code.

---

## 🏛️ End-to-End System Pipeline

```mermaid
flowchart TD
    A["/backend-master [command] [target] or freeform text"] --> B{"Explicit command?"}
    B -- "No" --> C["AUTO router infers the command"]
    B -- "Yes" --> D["Phase 1: Explore (read-only)"]
    C --> D
    D --> E["Read BACKEND.md, else backend-detector.py --detect-stack"]
    E --> F["Classify scope: Spike | Bounded | Architectural"]
    F --> G["Read ≤ 3 domain sub-skills from skills/"]
    G --> H["Present fix, design, or 2-3 trade-offs"]
    H --> I{"Phase 2: HARD STOP, wait for user approval"}
    I -- "Revise" --> D
    I -- "Approved" --> J["Phase 3: TDD (failing test, minimal fix, refactor)"]
    J --> K["3-lens audit, report confidence ≥ 80 only (full mode)"]
    K --> L["Pre-completion gate: tests, lint, backend-detector.py on changed paths, contract safety"]
    L --> M["Verified output"]
```

Every turn starts with one banner: `⚡ [backend-master: <AUTO → cmd | ACTIVE>] [mode: lite|full|ultra] Loaded: [skills/<name>/SKILL.md]`. `Loaded` lists only files actually read in the session. [`SKILL.md`](../SKILL.md) is the authoritative workflow; this page explains it.

---

## 🧩 Architectural Subsystems

### 1. Project & Session Memory (ADR-002)
- **`BACKEND.md` (durable)**: Project facts kept in the user's repository. `/backend-master init` scaffolds it with `backend-detector.py --init-doc`, which never overwrites an existing file.
- **Long-Term Memory (LTM)**: Stack invariants held for the session; they change only on an explicit migration directive.
- **Short-Term Memory (STM)**: The active task window, reset when the task completes or pivots. Session state is never written to disk.

### 2. Deterministic Detector (`scripts/backend-detector.py`)
Python standard library only, no network access.
- **Anti-pattern scan**: One or more paths, or `--changed` for uncommitted work. Python uses `ast` plus patterns. Other languages use patterns over comment-stripped source, and JS/TS adds bracket matching for loops and async functions. Secret values are masked in the output.
- **Stack detection**: `--detect-stack` maps manifests, up to two directory levels deep, to recommended sub-skills.

### 3. Monorepo Router & JIT Skill Loading (ADR-001, ADR-003, ADR-007)
Routes to the 85 curated sub-skills in [`skills/`](../skills/):
- **Rule of $\le 3$**: At most three domain sub-skills per task (`test-master` is exempt during Phase 3).
- **Directory-aware**: Each service directory maps to its own framework specialist, for example `services/api` $\rightarrow$ `fastify-best-practices` and `services/worker` $\rightarrow$ `golang-pro`.
- **Scoping**: Sub-skills supply domain knowledge; the orchestrator's phases and gate win over any workflow a sub-skill prescribes. `security-audit` runs in Guidance or Diff review mode unless the user explicitly requests a full security audit.

### 4. Plan-Then-Execute Gate (ADR-004)
No production file changes before user approval. `lite` asks a one-line confirmation; `full` and `ultra` require design approval.

### 5. Operating Modes (ADR-008, ADR-010)
`lite` (rapid fixes), `full` (default), and `ultra` (YAGNI rules inlined in `SKILL.md`; no external skill needed).

### Retired from the v1 Pipeline
The Graft exploration step (ADR-005) and Unlazy escalation (ADR-006) are not part of the current workflow. Their ADRs remain as historical records.

---

## 📁 Repository Directory Structure

```text
Backend-Master/
├── .github/
│   └── workflows/
│       ├── ci.yml                     # 3-OS CI validation & test runner
│       ├── check-upstream-updates.yml # Weekly upstream drift check
│       └── update-readme.yml          # Daily IST README date update
├── assets/
│   └── banner.svg               # Repository visual banner
├── commands/
│   └── backend-master.md        # Slash-command dispatch entrypoint
├── docs/
│   ├── ARCHITECTURE.md          # This system architecture specification
│   ├── README.md                # Documentation index
│   └── decisions/               # Architecture Decision Records (ADRs)
├── scripts/
│   ├── backend-detector.py      # Deterministic BM001-BM007 & stack detector
│   ├── check-updates.ps1        # Upstream and local drift detection
│   ├── deploy_local.py          # Cross-OS local package deployer
│   ├── mirror.ps1               # Shared PowerShell directory mirror helper
│   ├── run_tests.py             # Cross-OS test runner
│   ├── sync-skills.ps1          # Deterministic skill mirror script
│   ├── test-sync.ps1            # Sync & mirror regression tests
│   └── validate_skill.py        # Cross-OS skill structure & lockfile validator
├── skills/                      # 85 self-contained curated sub-skills
│   ├── clean-ddd-hexagonal/
│   ├── fastapi-expert/
│   ├── hono-typescript/
│   ├── postgres-pro/
│   ├── k6/
│   └── ...                      # Full catalog in REFERENCES.md
├── tests/                       # Python unittest & scenario suites
├── package.json                 # Package metadata & npm scripts
├── README.md                    # Primary repository overview
├── REFERENCES.md                # Command table, BACKEND.md template & 85-skill registry
├── SKILL.md                     # Root lean orchestrator router (<= 130 lines)
└── upstream-lock.json           # Pinned upstream commit SHAs & source tracking
```
