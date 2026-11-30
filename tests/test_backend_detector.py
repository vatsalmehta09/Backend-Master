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

    def test_bm001_n_plus_one_detected_and_bulk_query_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad_repo.py"
            bad.write_text(
                "def load_orders(db, user_ids):\n"
                "    out = []\n"
                "    for uid in user_ids:\n"
                "        out.append(db.execute('SELECT id FROM orders WHERE user_id = %s', (uid,)))\n"
                "    return out\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any(v["rule_id"] == "BM001-N-PLUS-ONE" for v in payload["violations"]))

            good = Path(tmp) / "good_repo.py"
            good.write_text(
                "def load_orders_bulk(db, user_ids):\n"
                "    return db.execute('SELECT id FROM orders WHERE user_id = ANY(%s)', (user_ids,))\n",
                encoding="utf-8",
            )
            res_good = self.run_detector(str(good), "--json")
            self.assertEqual(res_good.returncode, 0)

    def test_bm002_sql_injection_detected_and_parameterized_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "sqli.py"
            bad.write_text(
                "def find_user(cursor, email):\n"
                "    return cursor.execute(f\"SELECT id FROM users WHERE email = '{email}'\")\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            self.assertTrue(any(v["rule_id"] == "BM002-SQL-INJECTION" for v in payload["violations"]))

            good = Path(tmp) / "safe.py"
            good.write_text(
                "def find_user(cursor, email):\n"
                "    return cursor.execute('SELECT id FROM users WHERE email = %s', (email,))\n",
                encoding="utf-8",
            )
            res_good = self.run_detector(str(good), "--json")
            self.assertEqual(res_good.returncode, 0)

    def test_bm003_flags_async_blocking_only_and_js_readfilesync(self):
        with tempfile.TemporaryDirectory() as tmp:
            py_file = Path(tmp) / "worker.py"
            py_file.write_text(
                "import time, requests\n\n"
                "def sync_helper():\n"
                "    time.sleep(1)\n"
                "    return requests.get('https://example.com')\n\n"
                "async def async_handler():\n"
                "    time.sleep(2)\n"
                "    return requests.post('https://example.com')\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(py_file), "--json")
            self.assertEqual(res.returncode, 1)
            payload = json.loads(res.stdout)
            bm003 = [v for v in payload["violations"] if v["rule_id"] == "BM003-EVENT-LOOP-BLOCK"]
            self.assertEqual([v["line"] for v in bm003], [8, 9])

            ts_file = Path(tmp) / "handler.ts"
            ts_file.write_text(
                "import fs from 'node:fs';\n"
                "// fs.readFileSync('ignored-comment.txt')\n"
                "export async function load() { return fs.readFileSync('data.json', 'utf8'); }\n",
                encoding="utf-8",
            )
            res_ts = self.run_detector(str(ts_file), "--json")
            self.assertEqual(res_ts.returncode, 1)
            ts_payload = json.loads(res_ts.stdout)
            self.assertEqual(len(ts_payload["violations"]), 1)
            self.assertEqual(ts_payload["violations"][0]["line"], 3)

    def test_bm004_unbounded_select_star_and_bounded_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "queries.sql"
            bad.write_text("SELECT * FROM audit_logs;\n", encoding="utf-8")
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(res.returncode, 1)
            self.assertTrue(
                any(v["rule_id"] == "BM004-UNBOUNDED-QUERY" for v in json.loads(res.stdout)["violations"])
            )

            good = Path(tmp) / "bounded.sql"
            good.write_text("SELECT * FROM audit_logs WHERE id > $1 LIMIT 50;\n", encoding="utf-8")
            res_good = self.run_detector(str(good), "--json")
            self.assertEqual(res_good.returncode, 0)

    def test_bm005_silent_error_swallowing_py_and_ts(self):
        with tempfile.TemporaryDirectory() as tmp:
            py_bad = Path(tmp) / "swallow.py"
            py_bad.write_text(
                "try:\n    a()\nexcept Exception:\n    pass\ntry:\n    b()\nexcept ValueError: pass\n",
                encoding="utf-8",
            )
            ts_bad = Path(tmp) / "swallow.ts"
            ts_bad.write_text("try { doWork(); } catch (err) {}\n", encoding="utf-8")
            res = self.run_detector(str(tmp), "--json")
            self.assertEqual(res.returncode, 1)
            bm005 = [
                v for v in json.loads(res.stdout)["violations"] if v["rule_id"] == "BM005-SILENT-ERROR-SWALLOW"
            ]
            self.assertEqual(len(bm005), 3)

    def test_bm006_hardcoded_secret_detected_and_env_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "config.py"
            bad.write_text('jwt_secret = "super_secret_token_12345"\n', encoding="utf-8")
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(res.returncode, 1)
            self.assertTrue(
                any(v["rule_id"] == "BM006-HARDCODED-SECRET" for v in json.loads(res.stdout)["violations"])
            )

            good = Path(tmp) / "config_ok.py"
            good.write_text('import os\njwt_secret = os.getenv("JWT_SECRET")\n', encoding="utf-8")
            res_good = self.run_detector(str(good), "--json")
            self.assertEqual(res_good.returncode, 0)

    def test_bm007_detects_table_locking_ddl_and_allows_concurrently(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "001_bad.sql"
            bad.write_text(
                "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'member';\n"
                "CREATE INDEX idx_users_email ON users(email);\n"
                "ALTER TABLE orders ALTER COLUMN total TYPE BIGINT;\n",
                encoding="utf-8",
            )
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(res.returncode, 1)
            bm007 = [v for v in json.loads(res.stdout)["violations"] if v["rule_id"] == "BM007-TABLE-LOCK-DDL"]
            self.assertEqual(len(bm007), 3)

            good = Path(tmp) / "002_safe.sql"
            good.write_text("CREATE INDEX CONCURRENTLY idx_users_email ON users(email);\n", encoding="utf-8")
            res_good = self.run_detector(str(good), "--json")
            self.assertEqual(res_good.returncode, 0)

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
                "hono-typescript",
                "drizzle-orm-patterns",
                "bullmq-specialist",
                "stripe-best-practices",
                "trpc",
                "mcp-developer",
                "fastapi-expert",
                "django-celery",
            ):
                self.assertIn(expected, skills)

    def test_detect_stack_polyglot_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "go.mod").write_text("module example.com/svc\n", encoding="utf-8")
            (Path(tmp) / "Cargo.toml").write_text("[package]\nname='svc'\n", encoding="utf-8")
            (Path(tmp) / "Dockerfile").write_text("FROM alpine:3.20\n", encoding="utf-8")
            (Path(tmp) / "mix.exs").write_text("defmodule App.MixProject do\nend\n", encoding="utf-8")
            (Path(tmp) / "deno.json").write_text("{}\n", encoding="utf-8")
            res = self.run_detector(str(tmp), "--detect-stack", "--json")
            self.assertEqual(res.returncode, 0)
            payload = json.loads(res.stdout)
            self.assertEqual(set(payload["languages"]), {"Deno", "Docker", "Elixir", "Go", "Rust"})
            self.assertTrue({"golang-pro", "rust-engineer", "docker-patterns"}.issubset(payload["recommended_skills"]))

    def test_detect_stack_monorepo_and_malformed_json_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            api_dir = Path(tmp) / "services" / "api"
            api_dir.mkdir(parents=True)
            (api_dir / "package.json").write_text(json.dumps({"dependencies": {"hono": "^4.0.0"}}), encoding="utf-8")
            (Path(tmp) / "package.json").write_text("{invalid json", encoding="utf-8")
            res = self.run_detector(str(tmp), "--detect-stack", "--json")
            self.assertEqual(res.returncode, 0)
            self.assertIn("Warning: could not parse", res.stderr)
            payload = json.loads(res.stdout)
            self.assertIn("hono-typescript", payload["recommended_skills"])

    def test_detector_clean_on_own_scripts_directory(self):
        res = self.run_detector(str(REPO_ROOT / "scripts"), "--json")
        self.assertEqual(res.returncode, 0, msg=res.stdout)

    def test_missing_target_exits_nonzero(self):
        res = self.run_detector("nonexistent_dir_12345")
        self.assertEqual(res.returncode, 1)


if __name__ == "__main__":
    unittest.main()
