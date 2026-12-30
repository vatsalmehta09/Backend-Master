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
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterator, List, NamedTuple, Set, Tuple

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


JS_EXTS = [".js", ".ts", ".mjs", ".cjs", ".mts", ".cts", ".jsx", ".tsx"]

# Rules run on whole files with comments blanked, so a match may span lines.
REGEX_RULES = [
    # Rule 2: SQL String Formatting / Interpolation
    {
        "id": "BM002-SQL-INJECTION",
        "severity": "CRITICAL",
        "pattern": re.compile(
            r"""(?i)(execute|query|raw|cursor\.execute)\s*\(\s*(f["'].*SELECT|f["'].*INSERT|f["'].*UPDATE|f["'].*DELETE|["'].*SELECT.*["']\s*(\+|\%)\s*\w+)"""
        ),
        "message": "Dynamic SQL interpolation detected. Mandate parameterized bind variables.",
        "extensions": [".py", ".go", ".rb", ".php", ".java", ".cs", *JS_EXTS],
    },
    # Rule 2 (JS/TS): untagged template literals; tagged ones (sql`...`, $queryRaw`...`) bind their values
    {
        "id": "BM002-SQL-INJECTION",
        "severity": "CRITICAL",
        "pattern": re.compile(
            r"""(?:(?i:execute|query|raw|unsafe)\s*(?:<[^()`]*>)?\s*\(\s*`\s*(?i:SELECT|INSERT|UPDATE|DELETE|WITH)|=\s*`\s*(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM|WITH))\b[^`]*\$\{"""
        ),
        "message": "SQL built with template-literal interpolation. Mandate parameterized bind variables.",
        "extensions": JS_EXTS,
    },
    # Rule 3 (JS/TS): Synchronous blocking file I/O in JS/TS handlers
    {
        "id": "BM003-EVENT-LOOP-BLOCK",
        "severity": "HIGH",
        "pattern": re.compile(r"""(?i)fs\.readFileSync\s*\("""),
        "message": "Synchronous blocking I/O call inside potential async execution path.",
        "extensions": JS_EXTS,
    },
    # Rule 5: Silent Error Swallowing (non-Python; Python handled by AST for 1-line & multi-line)
    {
        "id": "BM005-SILENT-ERROR-SWALLOW",
        "severity": "HIGH",
        "pattern": re.compile(
            r"""(?i)\bcatch\s*(?:\([^\)]*\)\s*)?\{\s*\}"""
        ),
        "message": "Empty catch/except block swallows exceptions silently. Mandate RFC 7807 error handling.",
        "extensions": [".go", ".java", ".cs", *JS_EXTS],
    },
    # Rule 6: Hardcoded Secrets
    {
        "id": "BM006-HARDCODED-SECRET",
        "severity": "CRITICAL",
        "pattern": re.compile(
            r"""(?i)(api[_-]?key|jwt[_-]?secret|password|db[_-]?pass)\s*[:=]\s*["'][a-zA-Z0-9_\-\.]{8,}["']|\b(?-i:[sr]k_live_[0-9A-Za-z]{10,}|AKIA[0-9A-Z]{16}|gh[pousr]_[0-9A-Za-z]{36})\b"""
        ),
        "message": "Hardcoded secret or credential token detected. Mandate environment variable injection.",
        "extensions": [".py", ".go", ".rb", ".php", *JS_EXTS],
    },
    # Rule 7: Table-Locking DDL Migrations
    {
        "id": "BM007-TABLE-LOCK-DDL",
        "severity": "HIGH",
        "pattern": re.compile(
            r"""(?i)(ALTER\s+TABLE\s+\S+\s+ADD\s+(?:COLUMN\s+)?\S+.*\bDEFAULT\b|CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!\s|CONCURRENTLY\b)|ALTER\s+TABLE\s+\S+\s+ALTER\s+COLUMN\s+\S+\s+TYPE\b)"""
        ),
        "message": "Potentially table-locking DDL statement detected. Use CONCURRENTLY or expand-and-contract migrations.",
        "extensions": [".sql", ".py", *JS_EXTS],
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

SCAN_EXTENSIONS = {".py", ".go", ".sql", ".rb", ".php", ".java", ".cs", *JS_EXTS}

_C_COMMENT = r"//[^\n]*|/\*.*?\*/"
COMMENT_SYNTAX = {
    **dict.fromkeys([".go", ".java", ".cs", ".json", ".jsonc", *JS_EXTS], _C_COMMENT),
    ".php": _C_COMMENT + r"|#[^\n]*",
    ".sql": r"--[^\n]*|/\*.*?\*/",
    **dict.fromkeys([".py", ".rb", ".toml"], r"#[^\n]*"),
    ".txt": r"(?<!\S)#[^\n]*",  # requirements.txt: '#egg=name' inside a URL is not a comment
}
# shortcut: regex literals holding a quote or backtick are read as strings; use a real lexer if that causes misses
_STRING = (
    r'"""(?:\\.|[^\\])*?"""|' + r"'''(?:\\.|[^\\])*?'''|"
    + r'"(?:\\.|[^"\\\n])*"|' + r"'(?:\\.|[^'\\\n])*'|" + r"`(?:\\.|[^`\\])*`"
)

_JS_LOOP = re.compile(r"\b(?:for(?:\s+await)?|while)\s*\(|\.(?:map|flatMap|forEach)\s*\(")
_JS_DB_CALL = re.compile(
    r"(?:\bawait\s+[\w$.?!\[\]()]*?|\b(?:db|pool|client|conn|connection|prisma|knex|tx|trx|repo|repository)\b[\w$.]*?)"
    r"\.(?:query|execute|findOne|findUnique|findFirst|findById|findByPk|findMany|findAll)(?:OrThrow)?\s*(?:<[^()]*>)?\s*\("
    r"|\$(?:query|execute)Raw"
)
_JS_ASYNC = re.compile(r"\basync\b\s*(?:[\w$]+\s*=>|(?:function\b\s*)?\*?\s*[\w$#]*\s*(?:<[^()]*>\s*)?(\())")
_JS_RETURN_TYPE = re.compile(r"\s*(?::(?:[^{;=<]|<(?:[^<>]|<[^<>]*>)*>)*)?(?:=>)?")
_JS_SYNC_IO = re.compile(r"\b(?:fs\.\w+|readFile|writeFile|appendFile|exec|execFile|spawn|pbkdf2|scrypt)Sync\s*\(")

_SELECT_STAR = re.compile(r"(?i)\bSELECT\s+\*\s+FROM\b")
# A LIMIT, or a lookup by primary key, bounds the result set.
_SQL_BOUND = re.compile(
    r"""(?is)\bLIMIT\b|\bFETCH\s+(?:FIRST|NEXT)\b|\bROWNUM\b|\bWHERE\b.*?\b(?:id|uuid)\b["`\]]?\s*(?:=|IN\b)"""
)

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
    "graphql": ("GraphQL", "graphql-architect"),
    "@apollo/server": ("Apollo GraphQL", "graphql-architect"),
    "ws": ("WebSockets", "websocket-engineer"),
    "socket.io": ("Socket.IO", "websocket-engineer"),
    "@elastic/elasticsearch": ("Elasticsearch", "elasticsearch-index-design"),
    "@supabase/supabase-js": ("Supabase", "supabase-postgres-best-practices"),
    "@vercel/blob": ("Vercel Storage", "vercel-storage"),
    "@vercel/kv": ("Vercel KV", "vercel-storage"),
    "@vercel/queue": ("Vercel Queues", "vercel-queues"),
    "@opentelemetry/api": ("OpenTelemetry", "observability-and-instrumentation"),
    "prom-client": ("Prometheus", "monitoring-expert"),
    "typescript": ("TypeScript", "typescript-pro"),
    "@cloudflare/workers-types": ("Cloudflare Workers", "workers-best-practices"),
    "wrangler": ("Cloudflare Workers", "wrangler"),
    "@vercel/functions": ("Vercel Functions", "vercel-functions"),
    "vitest": ("Vitest", "test-master"),
    "jest": ("Jest", "test-master"),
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
    "strawberry-graphql": ("GraphQL", "graphql-architect"),
    "websockets": ("WebSockets", "websocket-engineer"),
    "elasticsearch": ("Elasticsearch", "elasticsearch-index-design"),
    "supabase": ("Supabase", "supabase-postgres-best-practices"),
    "pymongo": ("MongoDB", "mongodb-connection"),
    "motor": ("MongoDB", "mongodb-connection"),
    "alembic": ("Alembic", "database-migration"),
    "opentelemetry-api": ("OpenTelemetry", "observability-and-instrumentation"),
    "prometheus-client": ("Prometheus", "monitoring-expert"),
    "pytest": ("Pytest", "test-master"),
}

BACKEND_DOC_TEMPLATE = """\
# BACKEND.md

Durable backend facts for this repository. Replace every TODO; delete lines that do not apply.

## Tech Stack Invariants
- **Languages:** {languages}
- **Frameworks:** {frameworks}
- **Manifests:** {manifests}
- **Commands (test / lint / run):** TODO

## Data Layer
- **Engines & ORM:** TODO
- **Migration path & tool:** TODO
- **Pool limits & timeouts:** TODO

## Auth Strategy
- **Authentication (JWT / OIDC / session):** TODO
- **Authorization (RBAC / RLS / tenancy):** TODO

## Messaging & Caching
- **Queues, workflows, webhooks:** TODO
- **Cache & invalidation:** TODO

## Conventions & Boundaries
- **Layering / module ownership:** TODO
- **Error envelope (RFC 7807) & logging:** TODO
- **Never touch without approval:** TODO
"""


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
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            # Only the body repeats: `for row in db.execute(...)` runs its query once.
            for inner in (n for stmt in node.body for n in ast.walk(stmt)):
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


def _blank(match: "re.Match[str]") -> str:
    return re.sub(r"[^\n]", " ", match.group())


def _strip_comments(content: str, ext: str) -> Tuple[str, List[Tuple[int, int]]]:
    """Blank out comments, keeping every offset, and return the string-literal spans."""
    strings: List[Tuple[int, int]] = []

    def replace(match: "re.Match[str]") -> str:
        if match.group("string") is None:
            return _blank(match)
        strings.append(match.span())
        return match.group()

    return re.sub(rf"(?s)(?P<string>{_STRING})|{COMMENT_SYNTAX[ext]}", replace, content), strings


def _close(code: str, start: int) -> int:
    """Return the offset just past the bracket that closes code[start]."""
    depth = 0
    for match in re.compile(r"[()]" if code[start] == "(" else r"[{}]").finditer(code, start):
        depth += 1 if match.group() in "({" else -1
        if depth == 0:
            return match.end()
    return len(code)


def _js_body(code: str, pos: int) -> Tuple[int, int]:
    """Return the span of the block, or the single statement, that follows pos."""
    while pos < len(code) and code[pos].isspace():
        pos += 1
    if code[pos : pos + 1] == "{":
        return pos, _close(code, pos)
    end = re.compile(r"[;\n]").search(code, pos)
    return pos, end.start() if end else len(code)


def _scan_js(code: str) -> Iterator[Tuple[int, str, str]]:
    """Yield (offset, rule_id, message) for DB calls in loops and sync I/O in async functions."""
    for loop in _JS_LOOP.finditer(code):
        head_end = _close(code, loop.end() - 1)
        span = (loop.end(), head_end) if loop.group().startswith(".") else _js_body(code, head_end)
        for call in _JS_DB_CALL.finditer(code, *span):
            yield call.start(), "BM001-N-PLUS-ONE", "Possible N+1 query: database call detected inside a loop."
    for head in _JS_ASYNC.finditer(code):
        pos = head.end()
        if head.group(1):
            pos = _JS_RETURN_TYPE.match(code, _close(code, head.start(1))).end()
        for call in _JS_SYNC_IO.finditer(code, *_js_body(code, pos)):
            yield call.start(), "BM003-EVENT-LOOP-BLOCK", "Synchronous blocking call inside an async function."


def _scan_select_star(text: str, ext: str, strings: List[Tuple[int, int]]) -> Iterator[int]:
    """Yield offsets of SELECT * statements that nothing bounds."""
    for match in _SELECT_STAR.finditer(text):
        start = match.start()
        if re.search(r"(?i)\bEXISTS\s*\(\s*$", text[max(0, start - 40) : start]):
            continue
        statement, end = "", None
        if ext != ".sql":
            for lo, hi in strings:
                if end is None and lo <= start < hi:
                    statement, end = text[start:hi], hi
                elif end is not None:
                    # Adjacent or concatenated literals continue the same statement.
                    if not re.fullmatch(r"[\s+.\\]*[fFrRbB]{0,2}", text[end:lo]):
                        break
                    statement, end = statement + text[lo:hi], hi
        if end is None:  # .sql file or heredoc
            statement = text[start:]
        if not _SQL_BOUND.search(statement.split(";", 1)[0]):
            yield start


def scan_file(file_path: Path) -> List[Violation]:
    """Scan a single backend source file for BM001-BM007 anti-patterns."""
    violations: List[Violation] = []
    ext = file_path.suffix.lower()
    if ext not in SCAN_EXTENSIONS:
        return violations

    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return violations

    lines = content.split("\n")
    text, strings = _strip_comments(content, ext)

    def add(pos: int, rule_id: str, severity: str, message: str) -> None:
        line = text.count("\n", 0, pos) + 1
        snippet = lines[line - 1].strip()[:100]
        violations.append(Violation(str(file_path), line, rule_id, severity, message, snippet))

    for rule in REGEX_RULES:
        if ext in rule["extensions"]:
            for match in rule["pattern"].finditer(text):
                add(match.start(), rule["id"], rule["severity"], rule["message"])

    if ext not in (".java", ".cs"):
        for pos in _scan_select_star(text, ext, strings):
            add(pos, "BM004-UNBOUNDED-QUERY", "MEDIUM", "Unbounded SELECT * query without a LIMIT clause.")

    if ext in JS_EXTS:
        for pos, rule_id, message in _scan_js(re.sub(rf"(?s){_STRING}", _blank, text)):
            add(pos, rule_id, "HIGH", message)

    if ext == ".py":
        violations.extend(_scan_python_ast(file_path, content, lines))

    # One finding per rule and line; never echo a secret into logs or agent context.
    unique: Dict[Tuple[str, int], Violation] = {}
    secret = next(rule["pattern"] for rule in REGEX_RULES if rule["id"] == "BM006-HARDCODED-SECRET")
    for v in violations:
        masked = secret.sub(lambda m: m.group()[:8] + "***", lines[v.line - 1].strip())[:100]
        unique.setdefault((v.rule_id, v.line), v._replace(snippet=masked))
    return list(unique.values())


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
            text, _ = _strip_comments(text, py_path.suffix)
            skills.add("python-pro")
            for dep, (fw, skill) in PY_DEP_TO_SKILL.items():
                if re.search(rf"(?<![a-z0-9_-]){re.escape(dep)}(?![a-z0-9_-])", text):
                    frameworks.add(fw)
                    skills.add(skill)

    for cfg_name in ("wrangler.toml", "wrangler.json", "wrangler.jsonc"):
        cfg = manifest_dir / cfg_name
        if cfg.exists():
            manifests.append(f"{prefix}{cfg_name}")
            frameworks.add("Cloudflare Workers")
            skills.update(("workers-best-practices", "wrangler"))
            if "durable_objects" in _strip_comments(cfg.read_text(encoding="utf-8", errors="ignore"), cfg.suffix)[0]:
                frameworks.add("Durable Objects")
                skills.add("durable-objects")

    manifest_map = {
        "go.mod": ("Go", "golang-pro"),
        "Cargo.toml": ("Rust", "rust-engineer"),
        "pom.xml": ("Java", "spring-boot-engineer"),
        "build.gradle": ("Java/Kotlin", "spring-boot-engineer"),
        "build.gradle.kts": ("Kotlin/Java", "spring-boot-engineer"),
        "composer.json": ("PHP", "laravel-specialist"),
        "Gemfile": ("Ruby", "rails-expert"),
        "Dockerfile": ("Docker", "docker-patterns"),
        "uv.lock": ("Python", "managing-python-dependencies"),
        "poetry.lock": ("Python", "managing-python-dependencies"),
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
        return [target_path] if target_path.suffix.lower() in SCAN_EXTENSIONS else []
    files_to_scan: List[Path] = []
    for root, dirs, files in os.walk(target_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for fname in files:
            if Path(fname).suffix.lower() in SCAN_EXTENSIONS:
                files_to_scan.append(Path(root) / fname)
    return files_to_scan


def changed_files(target_path: Path) -> List[Path]:
    """Collect scannable files under target_path that differ from HEAD or are untracked."""
    root, spec = (target_path, ".") if target_path.is_dir() else (target_path.parent, target_path.name)
    names: List[str] = []
    for cmd in (
        ["diff", "--name-only", "--relative", "--diff-filter=d", "-z", "HEAD"],
        ["ls-files", "--others", "--exclude-standard", "-z"],
    ):
        res = subprocess.run(["git", "-C", str(root), *cmd, "--", spec], capture_output=True, check=True)
        names.extend(os.fsdecode(res.stdout).split("\0"))
    return [f for n in names if n and not IGNORE_DIRS.intersection(Path(n).parts) for f in collect_files(root / n)]


def init_doc(target_path: Path) -> Path:
    """Write BACKEND.md from the detected stack; raises FileExistsError rather than overwrite."""
    stack = detect_stack(target_path)
    doc = Path(stack["target"]) / "BACKEND.md"
    facts = {key: ", ".join(stack[key]) or "TODO" for key in ("languages", "frameworks", "manifests")}
    with doc.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(BACKEND_DOC_TEMPLATE.format(**facts))
    return doc


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backend-Master Deterministic Anti-Pattern (BM001-BM007) & Stack Detector"
    )
    parser.add_argument("targets", nargs="*", default=["."], metavar="target", help="Target files or directories")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--changed", action="store_true", help="Scan only uncommitted and untracked files (needs git)")
    mode.add_argument(
        "--detect-stack",
        action="store_true",
        help="Detect languages, frameworks, and recommended sub-skills from manifests",
    )
    mode.add_argument(
        "--init-doc", action="store_true", help="Write a BACKEND.md scaffold from the detected stack (never overwrites)"
    )
    args = parser.parse_args()
    if (args.detect_stack or args.init_doc) and len(args.targets) > 1:
        parser.error("--detect-stack and --init-doc take a single target")

    targets = [Path(t).resolve() for t in args.targets]
    missing = [name for name, path in zip(args.targets, targets) if not path.exists()]
    for name in missing:
        print(f"Error: Target path '{name}' does not exist.", file=sys.stderr)
    if missing:
        sys.exit(1)

    if args.init_doc:
        try:
            print(f"Wrote {init_doc(targets[0])}")
        except FileExistsError as exc:
            print(f"Error: {exc.filename} already exists; not overwritten.", file=sys.stderr)
            sys.exit(1)
        sys.exit(0)

    if args.detect_stack:
        stack = detect_stack(targets[0])
        if args.json:
            print(json.dumps(stack, indent=2))
        else:
            print(f"⚡ [backend-master: STACK] {stack['target']}")
            print(f"  Manifests:  {', '.join(stack['manifests']) or 'none'}")
            print(f"  Languages:  {', '.join(stack['languages']) or 'unknown'}")
            print(f"  Frameworks: {', '.join(stack['frameworks']) or 'none'}")
            print(f"  Skills:     {', '.join(stack['recommended_skills']) or 'dynamic polyglot'}")
        sys.exit(0)

    try:
        collect = changed_files if args.changed else collect_files
        files_to_scan = list(dict.fromkeys(f for target in targets for f in collect(target)))
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = os.fsdecode(getattr(exc, "stderr", None) or b"").strip() or exc
        print(f"Error: could not list changed files: {detail}", file=sys.stderr)
        sys.exit(2)
    target_label = ", ".join(map(str, targets))
    violations = [v for fpath in files_to_scan for v in scan_file(fpath)]

    sev_counts: Dict[str, int] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for v in violations:
        sev_counts[v.severity] = sev_counts.get(v.severity, 0) + 1

    if args.json:
        payload = {
            "target": target_label,
            "files_scanned": len(files_to_scan),
            "total_violations": len(violations),
            "severity_counts": sev_counts,
            "violations": [v._asdict() for v in violations],
        }
        print(json.dumps(payload, indent=2))
        sys.exit(1 if violations else 0)

    print(f"⚡ [backend-master: DETECTOR] Scanning: {target_label}")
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
