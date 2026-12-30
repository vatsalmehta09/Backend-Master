---
description: Universal backend engineering orchestrator command (auto intent routing, targeted analyze, confidence-filtered audit, and hard-gated TDD execution).
argument-hint: "[auto|analyze|active|init|audit|diagnose|profile|scaffold|schema|api|integrate|harden|pentest|test|loadtest|optimize|containerize|observe|lite|full|ultra|status|off] [target]"
---

# `/backend-master` Command Entrypoint

Follow [SKILL.md](../SKILL.md) as the authoritative workflow and consult [REFERENCES.md](../REFERENCES.md) when full command tables, `BACKEND.md` templates, or the 85-skill catalog are needed.

## Argument Dispatch (`$ARGUMENTS`)

1. **Explicit Subcommand Match** (`active`, `init`, `analyze`, `audit`, `diagnose`, `profile`, `scaffold`, `schema`, `api`, `integrate`, `harden`, `pentest`, `test`, `loadtest`, `optimize`, `containerize`, `observe`, `lite`, `full`, `ultra`, `status`, `off`):
   - Execute that command's Phase 1 → Phase 2 Gate → Phase 3 workflow directly.
2. **Freeform Text or `auto <text>`**:
   - Run the **`AUTO` Router** in `SKILL.md` §2: infer the best matching command from the wording, print `⚡ [backend-master: AUTO → <cmd>] [mode: <mode>] Loaded: [skills/<name>/SKILL.md]`, and continue seamlessly.
3. **Pointed-Part Question** (*"check this file/route — what backend work/skills do we need?"*):
   - Route to **`/backend-master analyze [target]`** using the 4-part structured output (`Backend Work Needed`, `Required Sub-Skills ≤ 3`, `Risks / Anti-Patterns`, `Proposed Plan`) before Phase 2 Hard Stop.

## Core Reminders
- Read sub-skills from `skills/<name>/SKILL.md` relative to this skill root; list only actually read skills in `Loaded: [...]`.
- Run `python scripts/backend-detector.py` for stack detection (`--detect-stack --json`) deterministic anti-pattern scans (`<path ...> --json` or `--changed`), and the `BACKEND.md` scaffold (`--init-doc`).
- Never edit or generate production code before Phase 2 user approval.
