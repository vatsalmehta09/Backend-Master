#!/usr/bin/env python3
"""Cross-platform local deployer for Backend-Master (Windows, macOS, Linux)."""

import argparse
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

IGNORE_NAMES = {".git", "node_modules", "__pycache__", ".DS_Store", "desktop.ini", "Thumbs.db"}


def copy_tree_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*IGNORE_NAMES))


def deploy_to(repo_root: Path, target_root: Path, dry_run: bool = False) -> None:
    print(f"{'[DRY-RUN] Would deploy' if dry_run else 'Deploying'} self-contained package -> {target_root}")
    if dry_run:
        return
    target_root.mkdir(parents=True, exist_ok=True)
    for fname in ("SKILL.md", "REFERENCES.md", "README.md", "upstream-lock.json"):
        src_file = repo_root / fname
        if src_file.exists():
            shutil.copy2(src_file, target_root / fname)
    for dname in ("commands", "scripts", "skills"):
        src_dir = repo_root / dname
        if src_dir.exists():
            copy_tree_clean(src_dir, target_root / dname)


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy self-contained Backend-Master locally (Windows/macOS/Linux)")
    parser.add_argument("--dry-run", action="store_true", help="Preview target paths without copying files")
    parser.add_argument("--all-harnesses", action="store_true", help="Also deploy to ~/.claude, ~/.cursor, and ~/.codex")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    home = Path.home()
    targets = [
        home / ".gemini" / "config" / "skills" / "backend-master",
        home / ".agents" / "skills" / "backend-master",
    ]
    if args.all_harnesses:
        targets.extend([
            home / ".claude" / "skills" / "backend-master",
            home / ".cursor" / "skills" / "backend-master",
            home / ".codex" / "skills" / "backend-master",
        ])

    for t in targets:
        deploy_to(repo_root, t, dry_run=args.dry_run)
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
