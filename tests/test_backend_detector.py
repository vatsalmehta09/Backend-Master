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
            bm003 = [
                v for v in payload["violations"] if v["rule_id"] == "BM003-EVENT-LOOP-BLOCK"
            ]
            self.assertEqual(len(bm003), 1)
            self.assertEqual(bm003[0]["line"], 8)

    def test_detect_stack_identifies_modern_ts_and_python_stacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "package.json"
            pkg.write_text(
                json.dumps(
                    {
                        "dependencies": {
                            "hono": "^4.0.0",
                            "drizzle-orm": "^0.30.0",
                            "bullmq": "^5.0.0",
                            "stripe": "^16.0.0",
                            "@trpc/server": "^11.0.0",
                            "@modelcontextprotocol/sdk": "^1.0.0",
                        }
                    }
                ),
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
