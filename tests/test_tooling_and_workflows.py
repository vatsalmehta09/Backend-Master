import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestToolingAndWorkflows(unittest.TestCase):
    def test_validate_skill_py_passes(self):
        res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "validate_skill.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_upstream_lock_commits_are_pinned_shas(self):
        import json

        lock = json.loads((REPO_ROOT / "upstream-lock.json").read_text(encoding="utf-8"))
        for source_name, entry in lock["sources"].items():
            sha = entry["tracked_commit"]
            self.assertRegex(
                sha,
                r"^[0-9a-f]{40}$",
                f"{source_name} has unpinned tracked_commit: {sha}",
            )

    def test_deploy_local_to_temp_home_parity(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import deploy_local

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "backend-master"
            deploy_local.deploy_to(REPO_ROOT, target, dry_run=False)
            self.assertTrue((target / "SKILL.md").exists())
            self.assertTrue((target / "REFERENCES.md").exists())
            self.assertTrue((target / "commands" / "backend-master.md").exists())
            self.assertTrue((target / "scripts" / "backend-detector.py").exists())
            skill_dirs = [d for d in (target / "skills").iterdir() if d.is_dir()]
            self.assertEqual(len(skill_dirs), 79)

    def test_github_workflows_valid_yaml_and_requirements(self):
        ci_text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        readme_text = (REPO_ROOT / ".github" / "workflows" / "update-readme.yml").read_text(encoding="utf-8")

        for os_name in ("ubuntu-latest", "macos-latest", "windows-latest"):
            self.assertIn(os_name, ci_text)
        self.assertRegex(readme_text, r"(?m)^\s*-\s*cron:\s*'?\d{1,2}\s+\d{1,2}\s+\*\s+\*\s+\*'?")
        self.assertIn("workflow_dispatch:", readme_text)
        self.assertIn("contents: write", readme_text)
        self.assertIn("git add README.md", readme_text)
        self.assertNotIn("--force", readme_text)

        yaml_spec = importlib.util.find_spec("yaml")
        if yaml_spec is not None:
            yaml = importlib.import_module("yaml")
            ci = yaml.safe_load(ci_text)
            matrix_os = ci["jobs"]["validate"]["strategy"]["matrix"]["os"]
            self.assertEqual(set(matrix_os), {"ubuntu-latest", "macos-latest", "windows-latest"})

            readme_wf = yaml.safe_load(readme_text)
            triggers = readme_wf.get(True) or readme_wf.get("on")
            self.assertEqual(len(triggers["schedule"]), 1)
            self.assertRegex(triggers["schedule"][0]["cron"], r"^\d{1,2} \d{1,2} \* \* \*$")
            self.assertIn("workflow_dispatch", triggers)
            self.assertEqual(readme_wf["permissions"], {"contents": "write"})

    def test_readme_date_marker_and_update_scenarios(self):
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertRegex(readme_text, r"(?m)^Last updated: \d{4}-\d{2}-\d{2}$")

        def apply_date_update(text: str, today: str) -> str:
            target = f"Last updated: {today}"
            if re.search(r"^Last updated: \d{4}-\d{2}-\d{2}$", text, re.MULTILINE):
                return re.sub(r"^Last updated: \d{4}-\d{2}-\d{2}$", target, text, count=1, flags=re.MULTILINE)
            return text.rstrip("\n") + f"\n\n{target}\n"

        # Scenario 1: missing date -> appends cleanly
        missing = "# Demo\n\nBody.\n"
        self.assertEqual(apply_date_update(missing, "2026-12-01"), "# Demo\n\nBody.\n\nLast updated: 2026-12-01\n")

        # Scenario 2: stale date -> replaces without duplicating
        stale = "# Demo\n\nLast updated: 2026-11-30\n"
        self.assertEqual(apply_date_update(stale, "2026-12-01"), "# Demo\n\nLast updated: 2026-12-01\n")

        # Scenario 3: already today -> exact no-op
        current = "# Demo\n\nLast updated: 2026-12-01\n"
        self.assertEqual(apply_date_update(current, "2026-12-01"), current)


if __name__ == "__main__":
    unittest.main()
