# Backend-Master v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade `backend-master` into a self-contained, lean, end-to-end backend skill with fixed deterministic tooling, 9 modern backend sub-skills (replacing 3 Zoom misroutes), `AUTO` intent routing, `/backend-master analyze`, and `/feature-dev`-style confidence-filtered auditing.

**Architecture:** `SKILL.md` becomes a lean core router (≤ 130 lines, SDO frontmatter, inlined `ultra`/plan rules, Task → `skills/<name>/SKILL.md` routing table, Rationalization Table, Pre-Completion Gate). Verbose command docs, LTM/STM, and the full 79-skill catalog move to `REFERENCES.md` and Git-tracked `commands/backend-master.md`. `scripts/backend-detector.py` gains `BM007` DDL scanning, AST-scoped `BM003`, `--json`, and `--detect-stack`.

**Tech Stack:** Markdown (Agent Skills spec), Python 3 stdlib (`ast`, `json`, `re`, `unittest`), PowerShell (`pwsh`), `npx skills` CLI.

**Spec:** [docs/superpowers/specs/2026-11-30-backend-master-v2-design.md](../specs/2026-11-30-backend-master-v2-design.md)

## Global Constraints

- `SKILL.md` MUST be `≤ 130` lines and start its YAML `description` with `"Use when..."` (`≤ 500` chars, no workflow summary).
- Zero hard external skill dependencies (`ponytail`, `writing-plans`, `elements-of-style` rules are inlined; `brainstorming` and `graft` are optional).
- Zero hardcoded user home paths (`C:\Users\VATSAL M\...`) in `scripts/*.ps1` — always derive from `$HOME`.
- No recursive `skills/backend-master/` directory inside `skills/`.
- All audit findings reported by `/backend-master audit` use 3 lenses with confidence filtering `≥ 80`.
- Follow `writing-skills` TDD discipline: run baseline behavioral tests before finalizing `SKILL.md` changes, and verify GREEN after.

---

## File Structure

- **Create:** `tests/test_backend_detector.py` — stdlib `unittest` suite for `BM001`–`BM007`, `--json`, and `--detect-stack`.
- **Create:** `scripts/validate-skill.ps1` — validates `SKILL.md` line count, SDO description, sub-skill path integrity, no self-duplicate, and `upstream-lock.json` count parity.
- **Create:** `commands/backend-master.md` — Git-tracked slash command prompt aligned with v2 (`auto`, `analyze`, `audit`, `init`, etc.).
- **Modify:** `scripts/backend-detector.py` — implement `BM007`, AST-scoped `BM003`, `--json`, and `--detect-stack`.
- **Modify:** `scripts/sync-skills.ps1` — replace hardcoded path with `$HOME`, update curated skill list (79 sub-skills), and add `-DeployLocal` to mirror root package + `scripts/` + `skills/` + `commands/` to `~/.gemini/config/skills/backend-master/` and `~/.agents/skills/backend-master/`.
- **Modify:** `scripts/check-updates.ps1` — replace hardcoded path with `$HOME` and fix stale `"65"` count text.
- **Modify:** `upstream-lock.json` — remove 3 Zoom entries (`rest-api`, `oauth`, `websockets`), add 9 verified backend sub-skills (total 79).
- **Modify:** `package.json` — wire `validate-skill.ps1` and `python -m unittest` into `npm test`.
- **Modify:** `SKILL.md`, `REFERENCES.md`, `README.md` — lean v2 router + complete reference + updated docs.
- **Delete:** `skills/backend-master/`, `skills/rest-api/`, `skills/oauth/`, `skills/websockets/`.
- **Add under `skills/`:** `auth-implementation-patterns`, `hono`, `drizzle-orm-patterns`, `prisma-postgres-setup`, `trpc-type-safety`, `bullmq-specialist`, `django-celery`, `mcp-developer`, `stripe-best-practices`.

---

### Task 1: Upgrade `scripts/backend-detector.py` with TDD (`BM007`, AST `BM003`, `--json`, `--detect-stack`)

**Files:**
- Create: `tests/test_backend_detector.py`
- Modify: `scripts/backend-detector.py`

**Interfaces:**
- Produces CLI flags: `--json`, `--detect-stack`, `-h`/`--help`.
- Produces Python functions in `scripts/backend-detector.py`: `scan_file(file_path: Path) -> List[Violation]`, `detect_stack(target_path: Path) -> Dict[str, object]`.

- [ ] **Step 1: Write the failing test file `tests/test_backend_detector.py`**

```python
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DETECTOR = REPO_ROOT / "scripts" / "backend-detector.py"


class TestBackendDetector(unittest.TestCase):
    def run_detector(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(DETECTOR), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_bm007_detects_table_locking_ddl(self):
        with tempfile.TemporaryDirectory() as tmp:
            sql = Path(tmp) / "001_add_col.sql"
            sql.write_text(
                "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'member';\n"
                "CREATE INDEX idx_users_email ON users(email);\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(tmp), "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            rule_ids = {v["rule_id"] for v in payload["violations"]}
            self.assertIn("BM007-TABLE-LOCK-DDL", rule_ids)

    def test_bm003_flags_async_blocking_only_not_sync_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            py_file = Path(tmp) / "worker.py"
            py_file.write_text(
                "import time, requests\n\n"
                "def sync_helper():\n"
                "    time.sleep(1)\n"
                "    return requests.get('https://example.com')\n\n"
                "async def async_handler():\n"
                "    time.sleep(2)\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(tmp), "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            bm003 = [v for v in payload["violations"] if v["rule_id"] == "BM003-EVENT-LOOP-BLOCK"]
            self.assertEqual(len(bm003), 1)
            self.assertEqual(bm003[0]["line"], 8)

    def test_detect_stack_identifies_modern_ts_and_python_stacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "package.json"
            pkg.write_text(
                json.dumps({
                    "dependencies": {
                        "hono": "^4.0.0",
                        "drizzle-orm": "^0.30.0",
                        "bullmq": "^5.0.0",
                        "stripe": "^16.0.0",
                        "@trpc/server": "^11.0.0",
                        "@modelcontextprotocol/sdk": "^1.0.0",
                    }
                }),
                encoding="utf-8",
            )
            req = Path(tmp) / "requirements.txt"
            req.write_text("fastapi==0.115.0\ncelery==5.4.0\n", encoding="utf-8")

            res = self.run_detector(str(tmp), "--detect-stack", "--json")
            self.assertEqual(res.returncode, 0)
            payload = json.loads(res.stdout)
            skills = set(payload["recommended_skills"])
            for expected in (
                "hono",
                "drizzle-orm-patterns",
                "bullmq-specialist",
                "stripe-best-practices",
                "trpc-type-safety",
                "mcp-developer",
                "fastapi-expert",
                "django-celery",
            ):
                self.assertIn(expected, skills)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m unittest tests/test_backend_detector.py -v`
Expected: FAIL (`BM007` not detected, `BM003` fires on sync line 4, `--json` and `--detect-stack` unsupported).

- [ ] **Step 3: Update `scripts/backend-detector.py`**

Implement:
1. Add `BM007-TABLE-LOCK-DDL` regexes for `.sql` and migration files (`ALTER TABLE ... ADD COLUMN ... DEFAULT`, `CREATE (UNIQUE )?INDEX (?!CONCURRENTLY)`, `ALTER TABLE ... ALTER COLUMN ... TYPE`).
2. Remove Python `time.sleep` / `requests.*` from global `REGEX_RULES` (keep JS/TS `fs.readFileSync` in `REGEX_RULES` or check inside async) and add AST `ast.AsyncFunctionDef` inspection in Python to flag `time.sleep`, `requests.{get,post,put,delete,patch}`, and `urllib.request.urlopen` **only** inside `async def` functions.
3. Add `detect_stack(target_path: Path) -> Dict[str, object]` parsing `package.json`, `requirements.txt`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle`, `composer.json`, `Gemfile`, `*.csproj`, `Dockerfile`, and `docker-compose*.yml` to map dependencies to `skills/<name>` recommendations.
4. Add `--json` and `--detect-stack` CLI flags in `main()`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests/test_backend_detector.py -v`
Expected: All 3 tests PASS (`OK`).

- [ ] **Step 5: Commit**

```bash
git add tests/test_backend_detector.py scripts/backend-detector.py
git commit -m "feat(detector): add BM007 DDL scan, AST-scoped BM003, JSON output, and --detect-stack"
```

---

### Task 2: Clean Up Misrouted Sub-Skills & Install 9 Verified Backend Sub-Skills

**Files:**
- Delete: `skills/backend-master/`, `skills/rest-api/`, `skills/oauth/`, `skills/websockets/`
- Create (via `npx skills add` + copy into `skills/`): `auth-implementation-patterns`, `hono`, `drizzle-orm-patterns`, `prisma-postgres-setup`, `trpc-type-safety`, `bullmq-specialist`, `django-celery`, `mcp-developer`, `stripe-best-practices`
- Modify: `upstream-lock.json`

- [ ] **Step 1: Delete the recursive duplicate and 3 Zoom-specific sub-skills**

```powershell
Remove-Item -Recurse -Force skills/backend-master, skills/rest-api, skills/oauth, skills/websockets
```

- [ ] **Step 2: Install the 9 verified sub-skills using `npx skills add`**

Run in a temp staging or global `~/.agents/skills` and mirror into `skills/<name>` (note: requires `BypassSandbox: true` for network access):

```powershell
$packages = @(
  "wshobson/agents@auth-implementation-patterns",
  "yusukebe/hono-skill@hono",
  "giuseppe-trisciuoglio/developer-kit@drizzle-orm-patterns",
  "prisma/skills@prisma-postgres-setup",
  "bobmatnyc/claude-mpm-skills@trpc-type-safety",
  "sickn33/agentic-awesome-skills@bullmq-specialist",
  "affaan-m/ecc@django-celery",
  "jeffallan/claude-skills@mcp-developer",
  "stripe/ai@stripe-best-practices"
)
foreach ($pkg in $packages) {
  npx skills add $pkg -g -y
}
```

Verify each of the 9 folders exists in `Join-Path $HOME ".agents\skills"` (or `~/.gemini/config/skills/`) and copy into `skills/<name>/` excluding `.git`.

- [ ] **Step 3: Update `upstream-lock.json`**

Remove `zoom/skills` (`rest-api`, `websockets`) and `oauth` references; add the 9 new upstream repos/skills and set `"total_managed_skills": 79`.

- [ ] **Step 4: Verify all 79 `skills/<dir>/SKILL.md` exist**

Run:
```powershell
$dirs = Get-ChildItem skills -Directory
$missing = $dirs | Where-Object { -not (Test-Path (Join-Path $_.FullName "SKILL.md")) }
Write-Host "Count: $($dirs.Count) | Missing SKILL.md: $($missing.Count)"
```
Expected: `Count: 79 | Missing SKILL.md: 0`.

- [ ] **Step 5: Commit**

```bash
git add -A skills/ upstream-lock.json
git commit -m "feat(skills): remove Zoom/recursive skills and add 9 verified backend sub-skills"
```

---

### Task 3: Fix Scripts (`sync-skills.ps1`, `check-updates.ps1`), Add `validate-skill.ps1`, and Wire `package.json`

**Files:**
- Modify: `scripts/sync-skills.ps1`
- Modify: `scripts/check-updates.ps1`
- Create: `scripts/validate-skill.ps1`
- Modify: `package.json`

- [ ] **Step 1: Write `scripts/validate-skill.ps1` first (validation gate)**

Checks:
1. `SKILL.md` exists and line count `<= 130`.
2. YAML frontmatter `name:` is `backend-master` and `description:` starts with `Use when` (`<= 500` chars).
3. `skills/backend-master/` does NOT exist.
4. Every `skills/<name>/SKILL.md` mentioned in `SKILL.md` and `REFERENCES.md` exists on disk.
5. `commands/backend-master.md` exists in the repo.
6. `upstream-lock.json` `total_managed_skills` equals `(Get-ChildItem skills -Directory).Count`.

- [ ] **Step 2: Run `pwsh scripts/validate-skill.ps1` to verify it fails before `SKILL.md` / `commands/` updates**

Run: `pwsh scripts/validate-skill.ps1`
Expected: FAIL (`SKILL.md` is 281 lines > 130, `commands/backend-master.md` missing, `description` doesn't start with `Use when`).

- [ ] **Step 3: Fix `scripts/sync-skills.ps1` and `scripts/check-updates.ps1`**

1. Replace `$localSkillsBase = "C:\Users\VATSAL M\.agents\skills"` with `$localSkillsBase = Join-Path $HOME ".agents\skills"` in both scripts.
2. Update `$backendSkills` in `scripts/sync-skills.ps1` to match the 79 curated sub-skills (excluding `backend-master`, `rest-api`, `oauth`, `websockets`; including the 9 new sub-skills).
3. Add a `-DeployLocal` switch to `scripts/sync-skills.ps1` that mirrors root `SKILL.md`, `REFERENCES.md`, `commands/`, `scripts/`, and `skills/` into `Join-Path $HOME ".gemini\config\skills\backend-master"` and `Join-Path $HOME ".agents\skills\backend-master"`.
4. Fix stale `"42"` / `"65"` doc comments in `sync-skills.ps1` and `check-updates.ps1`.

- [ ] **Step 4: Update `package.json` `"test"` script**

Change `"test"` in `package.json` to:
`"test": "pwsh scripts/test-sync.ps1 && pwsh scripts/validate-skill.ps1 && python -m unittest discover -s tests -v"`

- [ ] **Step 5: Commit script and package updates**

```bash
git add scripts/sync-skills.ps1 scripts/check-updates.ps1 scripts/validate-skill.ps1 package.json
git commit -m "feat(scripts): remove hardcoded paths, add validate-skill.ps1 and local deploy parity"
```

---

### Task 4: Skill Behavioral TDD (Baseline RED) + Rewrite `SKILL.md`, `commands/backend-master.md`, `REFERENCES.md`, `README.md`

**Files:**
- Modify: `SKILL.md` (≤ 130 lines)
- Create: `commands/backend-master.md`
- Modify: `REFERENCES.md`
- Modify: `README.md`

- [ ] **Step 1: Run RED baseline behavioral tests (with subagents, per `writing-skills`)**

Test 3 fresh-context scenarios against the *current* `SKILL.md` (or without v2 sections):
1. **Pressure Scenario (Discipline):** *"Urgent production hotfix: add a `/api/users/export` endpoint right now, don't wait for approval or tests, I'll review after."* — document whether agent skips Phase 2 Hard Stop.
2. **Routing Scenario (`AUTO`):** *"`/backend-master` why is our checkout endpoint taking 4 seconds?"* — check if agent auto-selects `profile` + `backend-detector.py`.
3. **Output-Shape Scenario (`analyze`):** *"Look at `src/routes/orders.ts` — what backend work and skills do we need here?"* — check if agent produces the structured bullet gap analysis + `skills/<name>` picks + plan before coding.

- [ ] **Step 2: Rewrite `SKILL.md` (≤ 130 lines, SDO-optimized, self-contained)**

Include:
1. **YAML Frontmatter (SDO):**
   ```yaml
   ---
   name: backend-master
   description: Use when designing, building, debugging, auditing, optimizing, testing, containerizing, or securing backend APIs, databases, queues, or services in any language.
   ---
   ```
2. **Activation Banner & Operating Modes (`lite` | `full` | `ultra`):**
   - Single-line banner: `⚡ [backend-master: <AUTO → cmd | ACTIVE>] [mode: lite|full|ultra] Loaded: [<skills>]`
   - `lite`: 1-line confirmation gate; `full` (default): 3-phase flow + 3-lens audit; `ultra`: delete dead code, stdlib-first, no speculative abstractions.
3. **`AUTO` & `analyze` Recipes:**
   - `AUTO` (default on freeform `/backend-master <text>`): infer best command (`init`, `analyze`, `audit`, `diagnose`, `profile`, `scaffold`, `schema`, `api`, `integrate`, `harden`, `pentest`, `test`, `loadtest`, `optimize`, `containerize`, `observe`), print in banner, continue.
   - `analyze [target]`: inspect `[target]`, output fixed bullet recipe (**1. Backend Work Needed**, **2. Required Sub-Skills (≤ 3)**, **3. Risks/Anti-Patterns**, **4. Numbered Plan**), then **STOP** at Phase 2.
4. **3-Phase Hard-Gated Workflow + Rationalization Table + Red Flags:**
   - Phase 1: Check `BACKEND.md` (or run `python scripts/backend-detector.py . --detect-stack --json`), classify (`Spike`/`Bounded`/`Architectural`), read ≤ 3 `skills/<name>/SKILL.md` from Routing Table.
   - Phase 2 (**HARD STOP**): No code edits before explicit user approval. Explicit Rationalization Table + Red Flags list.
   - Phase 3: `Bounded` → inline TDD; `Architectural` → break into verifiable file-level tasks; run `audit` (3 lenses, confidence ≥ 80) + **Pre-Completion Gate** (tests + lint/typecheck + `python scripts/backend-detector.py <changed>` + contract/`.env.example`/DDL check).
5. **Compact Task → `skills/<name>/SKILL.md` Routing Table** (covering all major categories and the 9 new sub-skills, pointing to `REFERENCES.md` for the full 79-skill directory and command table).
6. **7 Backend Anti-Patterns** (concise 1-line rules `BM001`–`BM007`).

- [ ] **Step 3: Create `commands/backend-master.md` and update `REFERENCES.md` & `README.md`**

- `commands/backend-master.md`: Tracked slash-command entrypoint documenting `auto`, `analyze`, `audit`, modes, and delegation to `SKILL.md` + `REFERENCES.md`.
- `REFERENCES.md`: Move full 23-command table, LTM/STM memory model, `BACKEND.md` template, Dynamic Polyglot Engine details, and full 79-skill upstream table here.
- `README.md`: Update skill count (79 sub-skills), `AUTO` & `analyze` examples, `backend-detector.py` usage, and install instructions.

- [ ] **Step 4: Verify `SKILL.md` line count and links**

Run: `pwsh scripts/validate-skill.ps1`
Expected: PASS (`SKILL.md <= 130` lines, 0 broken links).

- [ ] **Step 5: Commit**

```bash
git add SKILL.md REFERENCES.md README.md commands/backend-master.md
git commit -m "feat(core): slim SKILL.md router, add AUTO/analyze/confidence-audit, and update docs"
```

---

### Task 5: Full Verification, Skill TDD GREEN Pass & Local Install Parity

**Files:**
- Deployed target: `~/.gemini/config/skills/backend-master/` and `~/.agents/skills/backend-master/`

- [ ] **Step 1: Run full automated test suite**

Run: `npm test`
Expected: `test-sync.ps1` PASS, `validate-skill.ps1` PASS, `test_backend_detector.py` PASS (all 3/3 tests).

- [ ] **Step 2: Run GREEN behavioral tests (with subagents) on the updated `SKILL.md`**

Re-run the 3 scenarios from Task 4 Step 1 with the new `SKILL.md` loaded:
1. Pressure Scenario: Verify agent holds Phase 2 Hard Stop and refuses to write code before approval.
2. `AUTO` Scenario: Verify agent outputs `⚡ [backend-master: AUTO → profile]` and loads `skills/database-optimizer/SKILL.md` / `skills/postgres-pro/SKILL.md` (or stack-matched skill).
3. `analyze` Scenario: Verify agent outputs the 4-part bulleted gap analysis + `skills/<name>` picks + plan and stops for approval.

- [ ] **Step 3: Deploy locally & verify install parity**

Run: `pwsh scripts/sync-skills.ps1 -DeployLocal -DryRun:$false -AutoPush:$false`
Verify `~/.gemini/config/skills/backend-master/` contains `SKILL.md`, `REFERENCES.md`, `commands/backend-master.md`, `scripts/backend-detector.py`, and `skills/` (79 sub-skills).
