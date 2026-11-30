#!/usr/bin/env python3
"""
Backend-Master Deterministic Anti-Pattern & Stack Detector
Scans backend codebases for the 7 deadly backend anti-patterns (BM001-BM007)
and detects project stacks/recommended sub-skills using Python stdlib only.
"""

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Set

# Ensure UTF-8 stdout encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


class Violation(NamedTuple):
    file_path: str
    line: int
    rule_id: str
    severity: str
    message: str
    snippet: str


REGEX_RULES = [
    # Rule 2: SQL String Formatting / Interpolation
    {
        "id": "BM002-SQL-INJECTION",
        "severity": "CRITICAL",
        "pattern": re.compile(
            r"""(?i)(execute|query|raw|cursor\.execute)\s*\(\s*(f["'].*SELECT|f["'].*INSERT|f["'].*UPDATE|f["'].*DELETE|["'].*SELECT.*["']\s*(\+|\%)\s*\w+)"""
        ),
        "message": "Dynamic SQL interpolation detected. Mandate parameterized bind variables.",
        "extensions": [".py", ".js", ".ts", ".go", ".rb", ".php", ".java", ".cs"],
    },
    # Rule 3 (JS/TS): Synchronous blocking file I/O in JS/TS handlers
    {
        "id": "BM003-EVENT-LOOP-BLOCK",
        "severity": "HIGH",
        "pattern": re.compile(r"""(?i)fs\.readFileSync\s*\("""),
        "message": "Synchronous blocking I/O call inside potential async execution path.",
        "extensions": [".js", ".ts"],
    },
    # Rule 4: Unbounded Queries
    {
        "id": "BM004-UNBOUNDED-QUERY",
        "severity": "MEDIUM",
        "pattern": re.compile(
            r"""(?i)SELECT\s+\*\s+FROM\s+[a-zA-Z0-9_]+\b(?!\s+(?:WHERE|LIMIT|ORDER)\b)"""
        ),
        "message": "Unbounded SELECT * query without WHERE or LIMIT clause.",
        "extensions": [".py", ".js", ".ts", ".go", ".sql", ".rb", ".php"],
    },
    # Rule 5: Silent Error Swallowing (non-Python; Python handled by AST for 1-line & multi-line)
    {
        "id": "BM005-SILENT-ERROR-SWALLOW",
        "severity": "HIGH",
        "pattern": re.compile(
            r"""(?i)catch\s*\([^\)]*\)\s*\{\s*\}"""
        ),
        "message": "Empty catch/except block swallows exceptions silently. Mandate RFC 7807 error handling.",
        "extensions": [".js", ".ts", ".go", ".java", ".cs"],
    },
    # Rule 6: Hardcoded Secrets
    {
        "id": "BM006-HARDCODED-SECRET",
        "severity": "CRITICAL",
        "pattern": re.compile(
            r"""(?i)(api[_-]?key|jwt[_-]?secret|password|db[_-]?pass)\s*[:=]\s*["'][a-zA-Z0-9_\-\.]{8,}["']"""
        ),
        "message": "Hardcoded secret or credential token detected. Mandate environment variable injection.",
        "extensions": [".py", ".js", ".ts", ".go", ".rb", ".php", ".env.example"],
    },
    # Rule 7: Table-Locking DDL Migrations
    {
        "id": "BM007-TABLE-LOCK-DDL",
        "severity": "HIGH",
        "pattern": re.compile(
            r"""(?i)(ALTER\s+TABLE\s+\S+\s+ADD\s+(?:COLUMN\s+)?\S+.*\bDEFAULT\b|CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)|ALTER\s+TABLE\s+\S+\s+ALTER\s+COLUMN\s+\S+\s+TYPE\b)"""
        ),
        "message": "Potentially table-locking DDL statement detected. Use CONCURRENTLY or expand-and-contract migrations.",
        "extensions": [".sql", ".py", ".ts", ".js"],
    },
]

IGNORE_DIRS = {
    ".git",
    "node_modules",
    "vendor",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".cache",
    "coverage",
    ".pytest_cache",
}

SCAN_EXTENSIONS = {".py", ".js", ".ts", ".go", ".sql", ".rb", ".php", ".java", ".cs"}

JS_DEP_TO_SKILL = {
    "hono": ("Hono", "hono-typescript"),
    "fastify": ("Fastify", "fastify-best-practices"),
    "@nestjs/core": ("NestJS", "nestjs-expert"),
    "express": ("Express", "nodejs-backend-patterns"),
    "micro": ("Micro", "micro"),
    "@trpc/server": ("tRPC", "trpc"),
    "drizzle-orm": ("Drizzle ORM", "drizzle-orm-patterns"),
    "prisma": ("Prisma", "prisma-postgres-setup"),
    "@prisma/client": ("Prisma", "prisma-postgres-setup"),
    "bullmq": ("BullMQ", "bullmq-specialist"),
    "stripe": ("Stripe", "stripe-best-practices"),
    "@modelcontextprotocol/sdk": ("MCP SDK", "mcp-developer"),
    "ioredis": ("Redis", "redis-patterns"),
    "redis": ("Redis", "redis-patterns"),
    "mongoose": ("MongoDB", "mongodb-connection"),
    "mongodb": ("MongoDB", "mongodb-connection"),
    "pg": ("PostgreSQL", "postgres-pro"),
    "kafkajs": ("Kafka", "kafka-development"),
    "amqplib": ("RabbitMQ", "rabbitmq-development"),
    "@temporalio/worker": ("Temporal", "temporal-developer"),
    "@sentry/node": ("Sentry", "sentry"),
}

PY_DEP_TO_SKILL = {
    "fastapi": ("FastAPI", "fastapi-expert"),
    "django": ("Django", "django-expert"),
    "flask": ("Flask", "flask-python"),
    "celery": ("Celery", "django-celery"),
    "sqlalchemy": ("SQLAlchemy", "python-pro"),
    "asyncpg": ("PostgreSQL", "postgres-pro"),
    "redis": ("Redis", "redis-patterns"),
    "temporalio": ("Temporal", "temporal-developer"),
    "stripe": ("Stripe", "stripe-best-practices"),
    "mcp": ("MCP SDK", "mcp-developer"),
    "sentry-sdk": ("Sentry", "sentry"),
}


def _call_name(node: ast.Call) -> str:
    """Return dotted attribute name for an AST Call target (e.g. 'time.sleep')."""
    if isinstance(node.func, ast.Attribute):
        if isinstance(node.func.value, ast.Name):
            return f"{node.func.value.id}.{node.func.attr}"
        return node.func.attr
    if isinstance(node.func, ast.Name):
        return node.func.id
    return ""


def _scan_python_ast(file_path: Path, content: str, lines: List[str]) -> List[Violation]:
    """Run AST checks on Python files for N+1 queries and async blocking I/O."""
    violations: List[Violation] = []
    try:
        tree = ast.parse(content, filename=str(file_path))
    except SyntaxError:
        return violations

    blocking_calls = {
        "time.sleep",
        "requests.get",
        "requests.post",
        "requests.put",
        "requests.delete",
        "requests.patch",
        "urllib.request.urlopen",
    }

    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While)):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute):
                    attr_name = inner.func.attr.lower()
                    if attr_name in ("execute", "query", "filter", "find_one", "fetch"):
                        violations.append(
                            Violation(
                                file_path=str(file_path),
                                line=inner.lineno,
                                rule_id="BM001-N-PLUS-ONE",
                                severity="HIGH",
                                message=f"Possible N+1 query: database call '{attr_name}' detected inside a loop.",
                                snippet=lines[inner.lineno - 1].strip()[:100]
                                if inner.lineno <= len(lines)
                                else "",
                            )
                        )
        if isinstance(node, ast.AsyncFunctionDef):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Call):
                    cname = _call_name(inner)
                    if cname in blocking_calls:
                        violations.append(
                            Violation(
                                file_path=str(file_path),
                                line=inner.lineno,
                                rule_id="BM003-EVENT-LOOP-BLOCK",
                                severity="HIGH",
                                message=f"Blocking call '{cname}' inside async function '{node.name}'.",
                                snippet=lines[inner.lineno - 1].strip()[:100]
                                if inner.lineno <= len(lines)
                                else "",
                            )
                        )
        if isinstance(node, ast.ExceptHandler):
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                violations.append(
                    Violation(
                        file_path=str(file_path),
                        line=node.lineno,
                        rule_id="BM005-SILENT-ERROR-SWALLOW",
                        severity="HIGH",
                        message="Empty except/pass block swallows exceptions silently. Mandate RFC 7807 error handling.",
                        snippet=lines[node.lineno - 1].strip()[:100]
                        if node.lineno <= len(lines)
                        else "",
                    )
                )
    return violations


def scan_file(file_path: Path) -> List[Violation]:
    """Scan a single backend source file for BM001-BM007 anti-patterns."""
    violations: List[Violation] = []
    ext = file_path.suffix.lower()

    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return violations

    lines = content.splitlines()

    for rule in REGEX_RULES:
        if ext not in rule["extensions"]:
            continue
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith(("#", "//", "/*", "*")):
                continue
            if rule["pattern"].search(line):
                violations.append(
                    Violation(
                        file_path=str(file_path),
                        line=idx,
                        rule_id=rule["id"],
                        severity=rule["severity"],
                        message=rule["message"],
                        snippet=stripped[:100],
                    )
                )

    if ext == ".py":
        violations.extend(_scan_python_ast(file_path, content, lines))

    return violations


def _scan_manifest_dir(
    manifest_dir: Path,
    manifests: List[str],
    languages: Set[str],
    frameworks: Set[str],
    skills: Set[str],
    prefix: str = "",
) -> None:
    """Inspect manifests inside a single directory (root or monorepo subdir)."""
    pkg_json = manifest_dir / "package.json"
    if pkg_json.exists():
        manifests.append(f"{prefix}package.json")
        languages.add("Node.js/TypeScript")
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            deps = {}
            for section in ("dependencies", "devDependencies", "peerDependencies"):
                if isinstance(data.get(section), dict):
                    deps.update(data[section])
            for dep, (fw, skill) in JS_DEP_TO_SKILL.items():
                if dep in deps:
                    frameworks.add(fw)
                    skills.add(skill)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Warning: could not parse {pkg_json}: {exc}", file=sys.stderr)

    for py_manifest in ("requirements.txt", "pyproject.toml"):
        py_path = manifest_dir / py_manifest
        if py_path.exists():
            manifests.append(f"{prefix}{py_manifest}")
            languages.add("Python")
            text = py_path.read_text(encoding="utf-8", errors="ignore").lower()
            skills.add("python-pro")
            for dep, (fw, skill) in PY_DEP_TO_SKILL.items():
                if re.search(rf"(?<![a-z0-9_-]){re.escape(dep)}(?![a-z0-9_-])", text):
                    frameworks.add(fw)
                    skills.add(skill)

    manifest_map = {
        "go.mod": ("Go", "golang-pro"),
        "Cargo.toml": ("Rust", "rust-engineer"),
        "pom.xml": ("Java", "spring-boot-engineer"),
        "build.gradle": ("Java/Kotlin", "spring-boot-engineer"),
        "build.gradle.kts": ("Kotlin/Java", "spring-boot-engineer"),
        "composer.json": ("PHP", "laravel-specialist"),
        "Gemfile": ("Ruby", "rails-expert"),
        "Dockerfile": ("Docker", "docker-patterns"),
        "mix.exs": ("Elixir", None),
        "deno.json": ("Deno", None),
        "deno.jsonc": ("Deno", None),
        "bun.lock": ("Bun", None),
        "bun.lockb": ("Bun", None),
        "Package.swift": ("Swift", None),
        "build.sbt": ("Scala", None),
        "CMakeLists.txt": ("C++", None),
    }
    for fname, (lang, skill) in manifest_map.items():
        if (manifest_dir / fname).exists():
            manifests.append(f"{prefix}{fname}")
            languages.add(lang)
            if skill:
                skills.add(skill)

    if list(manifest_dir.glob("*.csproj")):
        manifests.append(f"{prefix}*.csproj")
        languages.add("C#/.NET")
        skills.add("csharp-developer")


def detect_stack(target_path: Path) -> Dict[str, Any]:
    """Inspect manifests in target_path (and up to 2 levels of monorepo subdirs)."""
    root = target_path if target_path.is_dir() else target_path.parent
    languages: Set[str] = set()
    frameworks: Set[str] = set()
    skills: Set[str] = set()
    manifests: List[str] = []

    _scan_manifest_dir(root, manifests, languages, frameworks, skills)
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if child.is_dir() and child.name not in IGNORE_DIRS and not child.name.startswith("."):
            _scan_manifest_dir(child, manifests, languages, frameworks, skills, prefix=f"{child.name}/")
            for grandchild in sorted(child.iterdir(), key=lambda p: p.name):
                if grandchild.is_dir() and grandchild.name not in IGNORE_DIRS and not grandchild.name.startswith("."):
                    _scan_manifest_dir(
                        grandchild,
                        manifests,
                        languages,
                        frameworks,
                        skills,
                        prefix=f"{child.name}/{grandchild.name}/",
                    )

    return {
        "target": str(root),
        "manifests": sorted(manifests),
        "languages": sorted(languages),
        "frameworks": sorted(frameworks),
        "recommended_skills": sorted(skills),
    }


def collect_files(target_path: Path) -> List[Path]:
    """Collect scannable backend files under target_path."""
    if target_path.is_file():
        return [target_path]
    files_to_scan: List[Path] = []
    for root, dirs, files in os.walk(target_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for fname in files:
            if Path(fname).suffix.lower() in SCAN_EXTENSIONS:
                files_to_scan.append(Path(root) / fname)
    return files_to_scan


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backend-Master Deterministic Anti-Pattern (BM001-BM007) & Stack Detector"
    )
    parser.add_argument("target", nargs="?", default=".", help="Target file or directory")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument(
        "--detect-stack",
        action="store_true",
        help="Detect languages, frameworks, and recommended sub-skills from manifests",
    )
    args = parser.parse_args()

    target_path = Path(args.target).resolve()
    if not target_path.exists():
        print(f"Error: Target path '{args.target}' does not exist.", file=sys.stderr)
        sys.exit(1)

    if args.detect_stack:
        stack = detect_stack(target_path)
        if args.json:
            print(json.dumps(stack, indent=2))
        else:
            print(f"⚡ [backend-master: STACK] {stack['target']}")
            print(f"  Manifests:  {', '.join(stack['manifests']) or 'none'}")
            print(f"  Languages:  {', '.join(stack['languages']) or 'unknown'}")
            print(f"  Frameworks: {', '.join(stack['frameworks']) or 'none'}")
            print(f"  Skills:     {', '.join(stack['recommended_skills']) or 'dynamic polyglot'}")
        sys.exit(0)

    files_to_scan = collect_files(target_path)
    violations: List[Violation] = []
    for fpath in files_to_scan:
        violations.extend(scan_file(fpath))

    sev_counts: Dict[str, int] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for v in violations:
        sev_counts[v.severity] = sev_counts.get(v.severity, 0) + 1

    if args.json:
        payload = {
            "target": str(target_path),
            "files_scanned": len(files_to_scan),
            "total_violations": len(violations),
            "severity_counts": sev_counts,
            "violations": [v._asdict() for v in violations],
        }
        print(json.dumps(payload, indent=2))
        sys.exit(1 if violations else 0)

    print(f"⚡ [backend-master: DETECTOR] Scanning: {target_path}")
    for v in violations:
        print(f"[{v.severity}] {v.rule_id} at {v.file_path}:{v.line}")
        print(f"  Message: {v.message}")
        if v.snippet:
            print(f"  Code:    {v.snippet}")
        print()

    print("=" * 60)
    print(f"Scanned {len(files_to_scan)} backend files.")
    print(
        f"Violations Found: {len(violations)} "
        f"(Critical: {sev_counts['CRITICAL']}, High: {sev_counts['HIGH']}, Medium: {sev_counts['MEDIUM']})"
    )

    if violations:
        print(
            "❌ Backend Anti-Patterns Detected. Run '/backend-master audit' or '/backend-master harden' to remediate."
        )
        sys.exit(1)

    print("✅ Clean: Zero Backend Anti-Patterns detected.")
    sys.exit(0)


if __name__ == "__main__":
    main()
