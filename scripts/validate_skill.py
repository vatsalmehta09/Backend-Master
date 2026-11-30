#!/usr/bin/env python3
"""Cross-platform validator for Backend-Master (Windows, macOS, Linux)."""

import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    skill_md = repo_root / "SKILL.md"
    references_md = repo_root / "REFERENCES.md"
    commands_md = repo_root / "commands" / "backend-master.md"
    skills_dir = repo_root / "skills"
    lock_file = repo_root / "upstream-lock.json"

    failures = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        if cond:
            print(f"  [PASS] {name}")
        else:
            msg = f"{name} ({detail})" if detail else name
            print(f"  [FAIL] {msg}")
            failures.append(msg)

    print("=" * 58)
    print("  Backend-Master Cross-OS Skill Validation")
    print("=" * 58)

    check("SKILL.md exists", skill_md.exists())
    if skill_md.exists():
        raw = skill_md.read_text(encoding="utf-8")
        lines = raw.splitlines()
        check("SKILL.md <= 130 lines", len(lines) <= 130, f"found {len(lines)} lines")

        fm_match = re.match(r"^---\r?\n(.*?)\r?\n---", raw, re.DOTALL)
        check("SKILL.md has YAML frontmatter", fm_match is not None)
        if fm_match:
            fm = fm_match.group(1)
            check(
                "Frontmatter name is backend-master",
                re.search(r"^name:\s*backend-master\s*$", fm, re.MULTILINE) is not None,
            )
            desc_match = re.search(r"description:\s*(.+)", fm, re.DOTALL)
            desc = ""
            if desc_match:
                desc = re.sub(r"\r?\n\s*", " ", re.sub(r"^>\s*", "", desc_match.group(1).strip()))
            check("Description starts with 'Use when'", desc.startswith("Use when"), f"got: {desc}")
            check("Description <= 500 chars", len(desc) <= 500, f"len: {len(desc)}")

        refs = sorted(set(re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", raw)))
        for ref in refs:
            check(f"SKILL.md ref exists: skills/{ref}/SKILL.md", (skills_dir / ref / "SKILL.md").exists())

    check("No recursive skills/backend-master directory", not (skills_dir / "backend-master").exists())
    for zoom in ("rest-api", "oauth", "websockets"):
        check(f"Zoom misroute removed: skills/{zoom}", not (skills_dir / zoom).exists())

    check("commands/backend-master.md exists", commands_md.exists())
    check("REFERENCES.md exists", references_md.exists())

    skill_dirs = sorted([d for d in skills_dir.iterdir() if d.is_dir()], key=lambda p: p.name)
    missing_md = [d.name for d in skill_dirs if not (d / "SKILL.md").exists()]
    check("All skill directories contain SKILL.md", len(missing_md) == 0, ", ".join(missing_md))

    bad_fm = []
    for d in skill_dirs:
        md = d / "SKILL.md"
        if md.exists():
            head = "\n".join(md.read_text(encoding="utf-8", errors="ignore").splitlines()[:25])
            if not (re.search(r"^name:\s*.+", head, re.MULTILINE) and re.search(r"^description:\s*.+", head, re.MULTILINE)):
                bad_fm.append(d.name)
    check("All sub-skills have name/description frontmatter", len(bad_fm) == 0, ", ".join(bad_fm))

    if lock_file.exists():
        lock = json.loads(lock_file.read_text(encoding="utf-8"))
        lock_skills = [s for src in lock.get("sources", {}).values() for s in src.get("skills", [])]
        check(
            f"upstream-lock.json total_managed_skills matches disk ({len(skill_dirs)})",
            lock.get("total_managed_skills") == len(skill_dirs),
            f"lock={lock.get('total_managed_skills')}, disk={len(skill_dirs)}",
        )
        check(
            f"upstream-lock.json skill list count matches disk ({len(skill_dirs)})",
            len(lock_skills) == len(skill_dirs),
            f"listed={len(lock_skills)}, disk={len(skill_dirs)}",
        )

    print()
    if failures:
        print(f"Validation FAILED with {len(failures)} issue(s).")
        return 1
    print("All cross-OS validation checks PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
