#!/usr/bin/env python3
"""Cross-platform test runner for Backend-Master (Windows, macOS, Linux)."""

import shutil
import subprocess
import sys
from pathlib import Path


def run_step(cmd: list[str], cwd: Path) -> None:
    print(f"> {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(cwd))
    if res.returncode != 0:
        sys.exit(res.returncode)


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    py = sys.executable

    run_step([py, str(repo_root / "scripts" / "validate_skill.py")], repo_root)
    run_step([py, "-m", "unittest", "discover", "-s", "tests", "-v"], repo_root)

    pwsh = shutil.which("pwsh")
    if pwsh:
        run_step([pwsh, str(repo_root / "scripts" / "test-sync.ps1")], repo_root)
        run_step([pwsh, str(repo_root / "scripts" / "validate-skill.ps1")], repo_root)
    else:
        print("Note: pwsh not installed on this OS; skipped PowerShell-only scripts.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
