# Backend-Master System Architecture

This document provides a comprehensive architectural overview of **`Backend-Master`**, explaining how the orchestrator processes user intent, manages memory, routes skills, enforces quality gates, and executes code.

---

## 🏛️ End-to-End System Pipeline

```mermaid
flowchart TD
    A["User Request / Terminal Context"] --> B["1. Prompt Intent Classification"]
    B --> C{"Intent Type"}
    
    C -- "Stack Mutator" --> D1["Update LTM Invariants (Slow/High Inertia)"]
    C -- "Actionable Task" --> D2["Inherit LTM + Spawn STM Micro-Window"]
    C -- "Dual Intent" --> D3["Pin LTM Stack + Initialize STM Task"]
    C -- "First Turn / Blank" --> D4["Auto-Inspect Manifests (package.json, etc.)"]
    
    D1 --> E["Status Banner Confirmation (No Premature Code)"]
    D2 --> F["2. JIT Skill Router (Rule of ≤ 3)"]
    D3 --> F
    D4 --> F
    
    F --> G["3. Phase 1: Explore & Brainstorm (/brainstorming)"]
    G --> H{"Codebase Exploration Needed?"}
    H -- "Yes" --> I["Check Graft MCP Tools"]
    I --> J{"Graft Present or Approved?"}
    J -- "No / Not Installed" --> K["Standard File/Grep Tools (Ask Before Download)"]
    J -- "Yes / Pre-existing" --> L["Token-Optimized Graft Queries"]
    H -- "No" --> M["Synthesize In-Chat Design / 2-3 Trade-offs"]
    K --> M
    L --> M
    
    M --> N["4. Phase 2: STRICT USER VERIFICATION GATE\n⚠️ HARD STOP (Wait for Human Sign-off)\n❌ Zero Code Generation Allowed"]
    N -- "User Rejects / Requests Revision" --> G
    N -- "User Confirms & Approves" --> O["5. Phase 3: Execution Engine"]
    
    O --> P{"Task Classification"}
    P -- "Bounded / Single Service" --> Q1["Inline Mode + /test-driven-development (RED-GREEN)"]
    P -- "Architectural / Multi-Service" --> Q2["Sub-Agent Mode (/invoke_subagent) + /writing-plans"]
    
    Q1 --> R["Apply Ponytail YAGNI (full vs. ultra)"]
    Q2 --> R
    
    R --> S{"Stall, Loop, or Unlazy Directive?"}
    S -- "No (Clean Pass)" --> T["Run /verification-before-completion"]
    S -- "Yes" --> U["Escalate to /unlazy (Strict GATES.md & Depth Tree)"]
    U --> T
    
    T --> V["Verified Final Output + Updated Session Banner"]
```

---

## 🧩 Architectural Subsystems

### 1. In-Session Memory Engine (ADR-002)
Maintained purely in conversational memory with zero disk writes.
- **Long-Term Memory (LTM)**: Holds project-level invariants (e.g. Node.js + Fastify, PostgreSQL with Prisma, Redis cache, JWT auth). It resists rapid change and updates only on explicit architectural migration commands.
- **Short-Term Memory (STM)**: Holds a rolling 2–4 turn micro-window tracking immediate task progression (e.g. proposed schema $\rightarrow$ user feedback $\rightarrow$ test suite $\rightarrow$ implementation). Automatically resets upon task conclusion.

### 2. Multi-Framework Monorepo Router (ADR-003)
Enables seamless work across multi-tier, polyglot architectures.
- Dynamically maps subdirectories to framework specialists:
  - `services/api` $\rightarrow$ Fastify (`fastify-best-practices`)
  - `services/worker` $\rightarrow$ Go (`golang-pro`)
  - `services/ml` $\rightarrow$ FastAPI (`fastapi-expert`)
- Keeps framework idioms strictly isolated while coordinating inter-service protocols (gRPC, REST, Kafka).

### 3. JIT Skill Injection Engine (ADR-001, ADR-007)
Acts as a transparent proxy for the 79 curated sub-skills in [`skills/`](../skills/):
- **Rule of $\le 3$**: Never loads more than 3 domain skills simultaneously, preventing context bloat.
- **Fluid Progression**: As work advances through Database $\rightarrow$ API $\rightarrow$ Queue $\rightarrow$ Docker $\rightarrow$ Testing, the orchestrator automatically rotates active STM skills without requiring manual user commands.

### 4. Mandatory Plan-Then-Execute Gate (ADR-004)
- **Phase 1**: Context exploration, task scope classification (Spike, Bounded, Architectural), and presentation of trade-offs.
- **Phase 2 (HARD STOP)**: Explicit halt. Zero production files are written or modified until the human engineer gives direct approval.
- **Phase 3**: Execution via TDD or subagents, verified by automated test suites.

### 5. Circuit Breakers & Optimizers
- **Graft MCP Optimizer (ADR-005)**: Token-saving codebase queries. Strictly opt-in; requires explicit user permission before downloading or installing.
- **Ponytail YAGNI Optimizer (ADR-008)**: Enforces native framework and standard library solutions. Switches to ultra mode for hotfixes and bug repairs.
- **Unlazy Breakthrough Breaker (ADR-006)**: Dormant by default. Activates automatically upon stall/loop detection or explicit directive, enforcing formal `GATES.md` acceptance criteria.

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
├── skills/                      # 79 self-contained curated sub-skills
│   ├── clean-ddd-hexagonal/
│   ├── fastapi-expert/
│   ├── hono-typescript/
│   ├── postgres-pro/
│   ├── k6/
│   └── ...                      # Full catalog in REFERENCES.md
├── tests/                       # Python unittest & scenario suites
├── package.json                 # Package metadata & npm scripts
├── README.md                    # Primary repository overview
├── REFERENCES.md                # Command table & 79-skill upstream registry
├── SKILL.md                     # Root lean orchestrator router (<= 130 lines)
└── upstream-lock.json           # Pinned upstream commit SHAs & source tracking
```
