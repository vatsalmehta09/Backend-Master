import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
DETECTOR = REPO_ROOT / "scripts" / "backend-detector.py"

ALL_23_COMMANDS = (
    "auto",
    "analyze",
    "active",
    "lite",
    "full",
    "ultra",
    "init",
    "audit",
    "diagnose",
    "profile",
    "scaffold",
    "schema",
    "api",
    "integrate",
    "harden",
    "pentest",
    "test",
    "loadtest",
    "optimize",
    "containerize",
    "observe",
    "status",
    "off",
)


def _load_detector_module():
    spec = importlib.util.spec_from_file_location("backend_detector", DETECTOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestAllSubSkillsAndCommands(unittest.TestCase):
    def test_all_85_subskills_have_valid_structure_and_internal_links(self):
        skill_dirs = sorted([d for d in SKILLS_DIR.iterdir() if d.is_dir()], key=lambda p: p.name)
        self.assertEqual(len(skill_dirs), 85)

        link_pattern = re.compile(r"\[[^\]]+\]\(((?:references|concepts|troubleshooting|scripts)/[^)]+)\)")
        broken_links = []
        empty_bodies = []

        for skill_dir in skill_dirs:
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.exists(), f"Missing SKILL.md in {skill_dir.name}")
            raw = skill_md.read_text(encoding="utf-8", errors="ignore")

            fm_match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", raw, re.DOTALL)
            self.assertIsNotNone(fm_match, f"Missing YAML frontmatter in {skill_dir.name}/SKILL.md")
            fm, body = fm_match.group(1), fm_match.group(2).strip()
            self.assertRegex(fm, r"(?m)^name:\s*\S+", f"Missing name in {skill_dir.name}")
            self.assertRegex(fm, r"(?m)^description:\s*\S+", f"Missing description in {skill_dir.name}")
            if len(body) < 40:
                empty_bodies.append(skill_dir.name)

            for rel_target in link_pattern.findall(raw):
                rel_clean = rel_target.split("#", 1)[0]
                if rel_clean and not (skill_dir / rel_clean).exists():
                    broken_links.append(f"{skill_dir.name}: {rel_clean}")

        self.assertEqual(empty_bodies, [], f"Sub-skills with unexpectedly short bodies: {empty_bodies}")
        self.assertEqual(broken_links, [], f"Broken internal links in sub-skills: {broken_links}")

    def test_all_85_subskills_indexed_in_references_and_skills_readme(self):
        skill_names = sorted(d.name for d in SKILLS_DIR.iterdir() if d.is_dir())
        references_text = (REPO_ROOT / "REFERENCES.md").read_text(encoding="utf-8")
        skills_readme_text = (SKILLS_DIR / "README.md").read_text(encoding="utf-8")

        missing_in_refs = [name for name in skill_names if f"**`{name}`**" not in references_text]
        missing_in_readme = [name for name in skill_names if f"[`{name}`]({name})" not in skills_readme_text]

        self.assertEqual(missing_in_refs, [], f"Missing from REFERENCES.md: {missing_in_refs}")
        self.assertEqual(missing_in_readme, [], f"Missing from skills/README.md: {missing_in_readme}")

    def test_all_23_commands_documented_across_entrypoint_and_reference(self):
        commands_md = (REPO_ROOT / "commands" / "backend-master.md").read_text(encoding="utf-8")
        references_md = (REPO_ROOT / "REFERENCES.md").read_text(encoding="utf-8")
        skill_md = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")

        for cmd in ALL_23_COMMANDS:
            self.assertIn(cmd, commands_md, f"Command '{cmd}' missing from commands/backend-master.md")
            self.assertRegex(
                references_md,
                rf"(?m)^\| `/backend-master.*{re.escape(cmd)}",
                f"Command '{cmd}' missing from REFERENCES.md command table",
            )
            if cmd not in ("active", "status", "off"):
                self.assertIn(cmd, skill_md, f"Core workflow command '{cmd}' missing from SKILL.md")

    def test_routing_table_and_readme_have_no_drift(self):
        on_disk = {d.name for d in SKILLS_DIR.iterdir() if d.is_dir()}
        routing = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8").split("## 4.")[1].split("## 5.")[0]
        self.assertEqual({s for s in on_disk if f"`{s}`" not in routing}, set(), "Skills missing from SKILL.md routing")

        rows = re.findall(
            r"(?m)^\| `/backend-master(?: (\w+))?.*\|([^|]*)\|\s*$", (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        )
        self.assertEqual({cmd for cmd, _ in rows}, set(ALL_23_COMMANDS))
        named = {s for _, cell in rows for s in re.findall(r"`([a-z0-9-]+)`", cell)}
        self.assertEqual(named - on_disk, set(), "README command table names skills that are not bundled")

    def test_backend_md_template_matches_generator(self):
        references = (REPO_ROOT / "REFERENCES.md").read_text(encoding="utf-8")
        self.assertIn(_load_detector_module().BACKEND_DOC_TEMPLATE, references)

    def test_all_detector_mapped_skills_exist_on_disk(self):
        mod = _load_detector_module()
        mapped = set()
        for _, skill in mod.JS_DEP_TO_SKILL.values():
            mapped.add(skill)
        for _, skill in mod.PY_DEP_TO_SKILL.values():
            mapped.add(skill)
        # Manifest map skills
        mapped.update(
            {
                "golang-pro",
                "rust-engineer",
                "spring-boot-engineer",
                "laravel-specialist",
                "rails-expert",
                "docker-patterns",
                "csharp-developer",
                "python-pro",
                "managing-python-dependencies",
                "workers-best-practices",
                "wrangler",
                "durable-objects",
                "vercel-functions",
            }
        )
        missing = [s for s in sorted(mapped) if not (SKILLS_DIR / s / "SKILL.md").exists()]
        self.assertEqual(missing, [], f"Detector recommends missing skills: {missing}")

    def test_multi_stack_detection_scenarios(self):
        scenarios = [
            (
                "fastapi_celery_postgres",
                {"requirements.txt": "fastapi==0.115.0\ncelery==5.4.0\nasyncpg==0.29.0\nsentry-sdk==2.0.0\n"},
                {"fastapi-expert", "django-celery", "postgres-pro", "sentry", "python-pro"},
            ),
            (
                "hono_drizzle_bullmq_stripe",
                {
                    "package.json": json.dumps(
                        {
                            "dependencies": {
                                "hono": "^4.0.0",
                                "drizzle-orm": "^0.32.0",
                                "bullmq": "^5.0.0",
                                "stripe": "^16.0.0",
                            }
                        }
                    )
                },
                {"hono-typescript", "drizzle-orm-patterns", "bullmq-specialist", "stripe-best-practices"},
            ),
            (
                "nestjs_prisma_trpc_redis_mcp",
                {
                    "package.json": json.dumps(
                        {
                            "dependencies": {
                                "@nestjs/core": "^10.0.0",
                                "@prisma/client": "^5.0.0",
                                "@trpc/server": "^11.0.0",
                                "ioredis": "^5.0.0",
                                "@modelcontextprotocol/sdk": "^1.0.0",
                            }
                        }
                    )
                },
                {"nestjs-expert", "prisma-postgres-setup", "trpc", "redis-patterns", "mcp-developer"},
            ),
            (
                "django_flask_temporal",
                {"pyproject.toml": '[project]\ndependencies = ["django", "flask", "temporalio", "mcp"]\n'},
                {"django-expert", "flask-python", "temporal-developer", "mcp-developer", "python-pro"},
            ),
            (
                "java_php_ruby_dotnet_docker",
                {
                    "pom.xml": "<project></project>",
                    "composer.json": "{}",
                    "Gemfile": "source 'https://rubygems.org'",
                    "App.csproj": "<Project></Project>",
                    "Dockerfile": "FROM scratch",
                },
                {"spring-boot-engineer", "laravel-specialist", "rails-expert", "csharp-developer", "docker-patterns"},
            ),
        ]

        for name, files, expected_skills in scenarios:
            with self.subTest(scenario=name), tempfile.TemporaryDirectory() as tmp:
                for rel, content in files.items():
                    p = Path(tmp) / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(content, encoding="utf-8")
                res = subprocess.run(
                    [sys.executable, str(DETECTOR), tmp, "--detect-stack", "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(res.returncode, 0, msg=res.stderr)
                got = set(json.loads(res.stdout)["recommended_skills"])
                self.assertTrue(
                    expected_skills.issubset(got),
                    f"{name}: missing {expected_skills - got} from {got}",
                )


if __name__ == "__main__":
    unittest.main()
