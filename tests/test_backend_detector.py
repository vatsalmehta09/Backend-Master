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
            req.write_text("fastapi==0.115.0\ncelery==5.4.0\nalembic==1.14.0\npytest==8.3.0\n", encoding="utf-8")
            (Path(tmp) / "uv.lock").write_text("version = 1\n", encoding="utf-8")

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
                "database-migration",
                "test-master",
                "managing-python-dependencies",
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

    def scan(self, name: str, content: str) -> list[tuple[str, int]]:
        """Scan one file and return its (BMxxx, line) findings, sorted."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / name
            target.write_text(content, encoding="utf-8")
            res = self.run_detector(str(target), "--json")
            return sorted((v["rule_id"][:5], v["line"]) for v in json.loads(res.stdout)["violations"])

    def test_typescript_handler_reports_every_violation(self):
        token = "sk_" + "live_" + "x1" * 12  # split so secret scanners ignore this fixture
        src = (
            "export async function handler(ids: string[]): Promise<void> {\n"
            "  for (const id of ids) {\n"
            "    await db.query('SELECT id FROM users WHERE id = $1', [id]);\n"
            "  }\n"
            "  await db.query(`SELECT * FROM users WHERE id = ${id}`);\n"
            "  fs.writeFileSync('a', 'b');\n"
            "  try { x(); } catch (err) {\n"
            "  }\n"
            f"  const k = '{token}';\n"
            "}\n"
        )
        expected = [("BM001", 3), ("BM002", 5), ("BM003", 6), ("BM005", 7), ("BM006", 9)]
        for name in ("h.ts", "h.mjs", "h.tsx"):
            with self.subTest(name=name):
                self.assertEqual(self.scan(name, src), expected)

    def test_secret_values_are_masked_in_output(self):
        token = "sk_" + "live_" + "x1" * 12
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "a.ts"
            bad.write_text(f"const k = '{token}';\nconst password = 'correct-horse-battery';\n", encoding="utf-8")
            res = self.run_detector(str(bad), "--json")
            self.assertEqual(json.loads(res.stdout)["total_violations"], 2)
            self.assertNotIn(token, res.stdout)
            self.assertNotIn("correct-horse", res.stdout)

    def test_js_clean_patterns_are_not_flagged(self):
        src = (
            "// for (const a of b) { await db.query(`SELECT * FROM t WHERE id = ${a}`) }\n"
            "/* try {} catch (e) {} */\n"
            "const url = 'https://example.com/a'; const label = `Update ${n} rows`;\n"
            "for (const row of await db.query('SELECT id FROM t LIMIT 5')) { use(row); }\n"
            "await prisma.$queryRaw`SELECT id FROM t WHERE id = ${id}`;\n"
            "await db.query(sql`SELECT id FROM t WHERE id = ${id}`);\n"
            "try { x(); } catch (err) {\n  log(err);\n}\n"
            "function boot() { fs.mkdirSync('logs'); }\n"
            "const names = rows.map((r) => r.name);\n"
        )
        self.assertEqual(self.scan("ok.ts", src), [])

    def test_js_loop_and_async_variants(self):
        cases = {
            "const r = await Promise.all(ids.map((id) => db.query('SELECT 1', [id])));\n": [("BM001", 1)],
            "while (more)\n  await repo.findOne({ id });\n": [("BM001", 2)],
            "for await (const j of jobs) { await prisma.user.findUnique({ where: j }); }\n": [("BM001", 1)],
            "const f = async (p: string): Promise<Map<string, number>> => { fs.statSync(p); };\n": [("BM003", 1)],
            "const f = async p => execSync(p);\n": [("BM003", 1)],
            "await prisma.$queryRawUnsafe(\n  `SELECT id FROM t WHERE id = ${id}`\n);\n": [("BM002", 1)],
            "const q = `DELETE FROM t WHERE id = ${id}`;\n": [("BM002", 1)],
            "try { x(); } catch {\n}\n": [("BM005", 1)],
        }
        for src, expected in cases.items():
            with self.subTest(src=src):
                self.assertEqual(self.scan("c.ts", src), expected)

    def test_bm004_requires_limit_across_whole_statement(self):
        sql = (
            "SELECT * FROM users u LIMIT 10;\n"
            "SELECT * FROM orders WHERE status = 'open';\n"
            "SELECT *\nFROM orders o\nWHERE status = 'open'\nLIMIT 5;\n"
            "SELECT * FROM users u WHERE u.id = $1;\n"
            "SELECT * FROM users WHERE id IN (1, 2);\n"
            "-- SELECT * FROM commented_out;\n"
            "SELECT id FROM a WHERE EXISTS (SELECT * FROM b WHERE b.a_id = a.id);\n"
            "SELECT * FROM logs ORDER BY ts;\n"
        )
        self.assertEqual(self.scan("q.sql", sql), [("BM004", 2), ("BM004", 11)])
        py = (
            "a = db.execute('SELECT * FROM t '\n               'LIMIT 5')\n"
            "b = db.execute('SELECT * FROM t WHERE x = %s', (x,))\nc = 'LIMIT 5'\n"
        )
        self.assertEqual(self.scan("q.py", py), [("BM004", 3)])

    def test_bm001_python_iterating_one_query_is_clean(self):
        self.assertEqual(self.scan("a.py", "for row in db.execute('SELECT id FROM t LIMIT 5'):\n    use(row)\n"), [])
        nested = "async def f():\n    async for a in b:\n        for c in a:\n            await db.fetch(c)\n"
        self.assertEqual(self.scan("b.py", nested), [("BM001", 4)])

    def test_multiple_paths_scanned_once_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.sql", Path(tmp) / "b.sql"
            a.write_text("SELECT * FROM t;\n", encoding="utf-8")
            b.write_text("SELECT * FROM t;\n", encoding="utf-8")
            res = self.run_detector(str(a), str(b), str(tmp), "--json")
            payload = json.loads(res.stdout)
            self.assertEqual((payload["files_scanned"], payload["total_violations"]), (2, 2))
            self.assertEqual(self.run_detector(str(a), str(Path(tmp) / "gone.sql")).returncode, 1)

    def test_changed_scans_only_uncommitted_files_under_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "api").mkdir(parents=True)
            git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com"]
            for name in ("old.sql", "api/edit.sql", "gone.sql"):
                (root / name).write_text("SELECT * FROM t;\n", encoding="utf-8")
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "."], check=True, capture_output=True)
            subprocess.run([*git, "commit", "-qm", "x"], check=True)
            (root / "api" / "edit.sql").write_text("SELECT * FROM t2;\n", encoding="utf-8")
            (root / "new file.sql").write_text("SELECT * FROM t;\n", encoding="utf-8")
            (root / "notes.md").write_text("SELECT * FROM t;\n", encoding="utf-8")
            (root / "gone.sql").unlink()

            def changed(target: Path) -> set[str]:
                res = self.run_detector(str(target), "--changed", "--json")
                return {Path(v["file_path"]).name for v in json.loads(res.stdout)["violations"]}

            self.assertEqual(changed(root), {"edit.sql", "new file.sql"})
            self.assertEqual(changed(root / "api"), {"edit.sql"})

    def test_changed_outside_git_is_an_error_not_a_clean_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = self.run_detector(tmp, "--changed")
            self.assertEqual(res.returncode, 2)
            self.assertNotIn("Clean", res.stdout)

    def test_commented_dependencies_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "requirements.txt").write_text(
                "# fastapi\nflask==3.0.0  # not celery\ngit+https://example.com/x.git#egg=stripe\n", encoding="utf-8"
            )
            (Path(tmp) / "pyproject.toml").write_text(
                '[project]\ndependencies = [\n  "redis",\n  # "django",\n]\n', encoding="utf-8"
            )
            stack = json.loads(self.run_detector(tmp, "--detect-stack", "--json").stdout)
            self.assertEqual(stack["frameworks"], ["Flask", "Redis", "Stripe"])

    def test_detect_stack_edge_and_typescript(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "package.json").write_text(
                json.dumps({"devDependencies": {"typescript": "^5"}, "dependencies": {"@vercel/functions": "^2"}}),
                encoding="utf-8",
            )
            cfg = Path(tmp) / "wrangler.jsonc"
            cfg.write_text('{\n  "name": "w"\n  // "durable_objects": {}\n}\n', encoding="utf-8")
            skills = json.loads(self.run_detector(tmp, "--detect-stack", "--json").stdout)["recommended_skills"]
            self.assertEqual(skills, ["typescript-pro", "vercel-functions", "workers-best-practices", "wrangler"])
            cfg.write_text('{ "durable_objects": { "bindings": [] } }\n', encoding="utf-8")
            skills = json.loads(self.run_detector(tmp, "--detect-stack", "--json").stdout)["recommended_skills"]
            self.assertIn("durable-objects", skills)

    def test_init_doc_writes_backend_md_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "requirements.txt").write_text("fastapi\n", encoding="utf-8")
            self.assertEqual(self.run_detector(tmp, "--init-doc").returncode, 0)
            doc = Path(tmp) / "BACKEND.md"
            self.assertIn("- **Frameworks:** FastAPI", doc.read_text(encoding="utf-8"))
            doc.write_text("mine", encoding="utf-8")
            self.assertEqual(self.run_detector(tmp, "--init-doc").returncode, 1)
            self.assertEqual(doc.read_text(encoding="utf-8"), "mine")

    def test_detector_clean_on_own_scripts_directory(self):
        res = self.run_detector(str(REPO_ROOT / "scripts"), "--json")
        self.assertEqual(res.returncode, 0, msg=res.stdout)

    def test_missing_target_exits_nonzero(self):
        res = self.run_detector("nonexistent_dir_12345")
        self.assertEqual(res.returncode, 1)


if __name__ == "__main__":
    unittest.main()
