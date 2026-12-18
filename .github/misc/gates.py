#!/usr/bin/env python3
"""Native quality gates: one implementation behind CI, pre-commit and the editor panel.

Exit codes: 0 clean, 1 gate failed, 2 setup/tool error.
"""

from __future__ import annotations

import argparse
import ast
import html
import importlib
import importlib.util
import inspect
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

MISC = Path(__file__).resolve().parent
ROOT = MISC.parents[1]
if str(MISC) not in sys.path:
    sys.path.insert(0, str(MISC))

import meta  # noqa: E402
import scaffold_gate  # noqa: E402

PYTHON_DIRS = ("src", "tests", ".github/misc")
ROOT_ALLOWED_FILES = {
    "pyproject.toml",
    "README.md",
    "LICENSE",
    "NOTICE",
    ".gitignore",
    ".editorconfig",
    "CHANGELOG.md",
}
ROOT_ALLOWED_DIRS = {".github", "src", "tests", "docs", ".vscode", ".devcontainer", ".agents", ".claude", ".codex"}

NEUTRAL_ALLOWLIST_PREFIXES = (
    "docs/",
    "src/",
    "tests/",
    ".github/project/",
    ".github/misc/contracts/",
    ".github/misc/tests/",
    ".github/skills/",
    ".agents/",
    ".claude/",
    ".codex/",
)
NEUTRAL_ALLOWLIST_FILES = {
    "pyproject.toml",
    "README.md",
    "LICENSE",
    "NOTICE",
    "CHANGELOG.md",
    ".github/CONTRIBUTING.md",
    ".github/misc/CONTRACTS.md",
    ".github/misc/THIRD_PARTY_NOTICES.md",
    ".github/misc/meta.py",
    ".github/misc/gates.py",
    ".github/misc/init.py",
    ".github/misc/pyproject.schema.json",
    ".github/misc/scaffold_gate.py",
    ".github/misc/scaffold-paths.txt",
    ".github/CODEOWNERS",
    ".github/PULL_REQUEST_TEMPLATE.md",
}
NEUTRAL_PATTERNS = (
    re.compile(r"(?<!\.)\bpyseed\b", re.IGNORECASE),
    re.compile(r"\bzc0718\b"),
    re.compile(r"/home/zc(?:\b|/)"),
)
MOVING_REFS = {"main", "master", "head", "latest", "develop", "trunk"}


class SetupError(RuntimeError):
    """Tool/configuration prerequisite missing: exit 2, never a gate verdict."""


def _rel(path: Path, root: Path = ROOT) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _repo_files(root: Path = ROOT) -> set[str]:
    return scaffold_gate.repo_files(root)


def _require_module(module: str, hint: str) -> None:
    if importlib.util.find_spec(module) is None:
        raise SetupError(f"Python module '{module}' not found; {hint}")


def _run(
    cmd: list[str],
    *,
    cwd: Path = ROOT,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    if shutil.which(cmd[0]) is None and Path(cmd[0]).name == cmd[0] and cmd[0] != sys.executable:
        raise SetupError(f"executable '{cmd[0]}' not found on PATH")
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=capture,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise SetupError(f"executable '{cmd[0]}' not found: {exc}") from exc


def _print_result(output: str) -> None:
    if output.strip():
        print(output.rstrip())


def _candidate_python_files(root: Path, explicit: list[str]) -> list[str]:
    if explicit:
        files: list[str] = []
        for item in explicit:
            path = Path(item)
            if not path.is_absolute():
                path = root / path
            if not path.exists():
                continue
            if path.is_dir():
                files.extend(
                    _rel(p, root) for p in path.rglob("*.py") if "__pycache__" not in p.parts and ".venv" not in p.parts
                )
            elif path.suffix == ".py":
                files.append(_rel(path, root))
        return sorted(set(files))
    files = []
    for rel in _repo_files(root):
        if not rel.endswith(".py"):
            continue
        if any(rel.startswith(f"{directory}/") for directory in PYTHON_DIRS):
            files.append(rel)
    return sorted(set(files))


def cmd_lint(args: argparse.Namespace) -> int:
    files = _candidate_python_files(ROOT, list(args.files))
    if not files:
        if args.files:
            print("[gates] lint: nothing to check in the given file list")
            return 0
        print(
            "[gates] lint: FAIL -- no Python file found under src/, tests/, .github/misc/",
            file=sys.stderr,
        )
        return 1
    _require_module("ruff", "install dev dependencies: python -m pip install -e '.[dev]'")
    cmd = [sys.executable, "-m", "ruff", "check", "--output-format=concise"]
    if getattr(args, "fix", False):
        cmd.append("--fix")
    cmd += files
    done = _run(cmd, capture=True)
    _print_result(done.stdout + done.stderr)
    ok = done.returncode == 0
    print(f"[gates] lint: {'OK' if ok else 'FAIL'} ({len(files)} file(s))")
    return 0 if ok else 1


def cmd_format(args: argparse.Namespace) -> int:
    files = _candidate_python_files(ROOT, list(args.files))
    if not files:
        if args.files:
            print("[gates] format: nothing to check in the given file list")
            return 0
        print("[gates] format: FAIL -- no Python file found", file=sys.stderr)
        return 1
    _require_module("ruff", "install dev dependencies: python -m pip install -e '.[dev]'")
    cmd = [sys.executable, "-m", "ruff", "format"]
    if not getattr(args, "fix", False):
        cmd.append("--check")
    cmd += files
    done = _run(cmd, capture=True)
    _print_result(done.stdout + done.stderr)
    ok = done.returncode == 0
    print(f"[gates] format: {'OK' if ok else 'FAIL'} ({len(files)} file(s))")
    return 0 if ok else 1


def cmd_types(args: argparse.Namespace) -> int:
    _require_module("mypy", "install dev dependencies: python -m pip install -e '.[dev]'")
    done = _run([sys.executable, "-m", "mypy", "src"], capture=True)
    _print_result(done.stdout + done.stderr)
    ok = done.returncode == 0
    print(f"[gates] types: {'OK' if ok else 'FAIL'}")
    return 0 if ok else 1


def _coverage_floor(config: dict[str, Any], reports: Path) -> int:
    floor = float(config["coverage"]["all"])
    coverage_json = reports / "coverage.json"
    if not coverage_json.is_file():
        print("[gates] test: FAIL -- coverage report missing", file=sys.stderr)
        return 1
    data = json.loads(coverage_json.read_text(encoding="utf-8"))
    totals = data.get("totals") or {}
    hit = int(totals.get("covered_lines", 0))
    found = int(totals.get("num_statements", 0))
    rate = (100.0 * hit / found) if found else 0.0
    verdict = "ok  " if rate + 1e-9 >= floor and found else "FAIL"
    print(f"[coverage] {verdict} all {rate:6.2f}% ({hit}/{found}) floor {floor:.2f}%")
    if verdict == "FAIL":
        print(f"[gates] test: FAIL -- coverage floor missed (floor {floor:.2f}%)", file=sys.stderr)
        return 1
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    try:
        config = meta.load_config(ROOT)
    except meta.ConfigError as exc:
        print(f"[gates] test: FAIL\n{exc}", file=sys.stderr)
        return 1
    reports = ROOT / "build" / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    if getattr(args, "verify_only", False):
        status = _coverage_floor(config, reports)
        if status == 0:
            print("[gates] test: OK (coverage floor verified from existing report)")
        return status
    _require_module("pytest", "install test dependencies: python -m pip install -e '.[test]'")
    coverage_json = reports / "coverage.json"
    coverage_xml = reports / "coverage.xml"
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        f"--cov={config['import_name']}",
        "--cov-branch",
        "--cov-report=term-missing",
        f"--cov-report=json:{coverage_json}",
        f"--cov-report=xml:{coverage_xml}",
        f"--cov-report=html:{reports / 'htmlcov'}",
        f"--junitxml={reports / 'junit.xml'}",
        "-q",
    ]
    extra = list(getattr(args, "extra", []) or [])
    cmd += extra
    done = _run(cmd, capture=False)
    if done.returncode != 0:
        print(f"[gates] test: FAIL (pytest exit {done.returncode})", file=sys.stderr)
        return 1
    if getattr(args, "prepare", False):
        print("[gates] test: prepare complete (reports written; coverage floor checked separately)")
        return 0
    status = _coverage_floor(config, reports)
    if status == 0:
        print("[gates] test: OK")
    return status


def _wheel_for_root(outdir: Path) -> list[Path]:
    _require_module("build", "install dev dependencies: python -m pip install -e '.[dev]'")
    cmd = [sys.executable, "-m", "build", "--wheel", "--outdir", str(outdir)]
    done = _run(cmd, capture=True)
    _print_result(done.stdout + done.stderr)
    if done.returncode != 0:
        return []
    return sorted(outdir.glob("*.whl"))


def _inspect_wheel(wheel: Path, config: dict[str, Any]) -> list[str]:
    import fnmatch

    problems: list[str] = []
    import_name = config["import_name"]
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata_names = [name for name in names if name.endswith(".dist-info/METADATA")]
        metadata_text = archive.read(metadata_names[0]).decode("utf-8", errors="replace") if metadata_names else ""
    if f"{import_name}/py.typed" not in names:
        problems.append(f"wheel is missing {import_name}/py.typed")
    if f"{import_name}/__init__.py" not in names:
        problems.append(f"wheel is missing {import_name}/__init__.py")
    if any(name.startswith("tests/") for name in names):
        problems.append("wheel contains tests/")
    if any(name.startswith("__pycache__/") or name.endswith(".pyc") for name in names):
        problems.append("wheel contains bytecode caches")
    if any(name.startswith(f"{import_name}/gui/") for name in names):
        problems.append("wheel contains GUI source under gui/ (GUI legs are packaged separately)")
    if not config["gui"]["desktop"] and "requires-dist: pyside6" in metadata_text.lower():
        problems.append("wheel metadata requires PySide6 while gui.desktop is false")
    if not config["gui"]["web"] and "requires-dist: streamlit" in metadata_text.lower():
        problems.append("wheel metadata requires Streamlit while gui.web is false")
    scope = list(config["cython"]["scope"])
    extensions = list(config["foreign"]["extensions"])
    if (scope or extensions) and wheel.name.endswith("-none-any.whl"):
        problems.append("native build produced a pure-Python wheel tag")
    for ext in extensions:
        module_rel = ext["module"].replace(".", "/")
        built = [name for name in names if name.startswith(module_rel) and name.endswith((".so", ".pyd", ".dylib"))]
        if not built:
            problems.append(f"wheel is missing compiled extension for {ext['module']}")
        stub_rel = (
            Path(ext["stub"]).relative_to("src").as_posix() if str(ext["stub"]).startswith("src/") else ext["stub"]
        )
        if stub_rel not in names:
            problems.append(f"wheel is missing stub {stub_rel} for {ext['module']}")
    if scope:
        source_root = ROOT / "src" / import_name
        for path in sorted(source_root.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(ROOT).as_posix()
            if any(fnmatch.fnmatchcase(rel, pattern) for pattern in scope):
                module_rel = path.relative_to(ROOT / "src").with_suffix("").as_posix()
                if f"{module_rel}.py" in names:
                    problems.append(f"Cythonized source leaked into wheel: {module_rel}.py")
                if not any(name.startswith(module_rel) and name.endswith((".so", ".pyd", ".dylib")) for name in names):
                    problems.append(f"wheel is missing Cython extension for {module_rel}")
    return problems


def cmd_build(args: argparse.Namespace) -> int:
    try:
        config = meta.load_config(ROOT)
    except meta.ConfigError as exc:
        print(f"[gates] build: FAIL\n{exc}", file=sys.stderr)
        return 1
    outdir = Path(getattr(args, "outdir", None) or (ROOT / "dist"))
    outdir.mkdir(parents=True, exist_ok=True)
    wheels = _wheel_for_root(outdir)
    if not wheels:
        print("[gates] build: FAIL -- no wheel produced", file=sys.stderr)
        return 1
    problems: list[str] = []
    for wheel in wheels:
        problems += _inspect_wheel(wheel, config)
    _require_module("twine", "install dev dependencies: python -m pip install -e '.[dev]'")
    for wheel in wheels:
        done = _run(
            [sys.executable, "-m", "twine", "check", "--strict", str(wheel)],
            capture=True,
        )
        _print_result(done.stdout + done.stderr)
        if done.returncode != 0:
            problems.append(f"twine check failed for {wheel.name}")
    if problems:
        for problem in problems:
            print(f"[gates] build: {problem}", file=sys.stderr)
        return 1
    print(f"[gates] build: OK ({wheels[0].name})")
    return 0


def _metadata_problems(root: Path, config: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    import_name = config["import_name"]
    package_dir = Path(root) / "src" / import_name
    if not (package_dir / "__init__.py").is_file():
        problems.append(f"src/{import_name}/__init__.py is missing")
    if not (package_dir / "py.typed").is_file():
        problems.append(f"src/{import_name}/py.typed is missing")
    for script, target in config["project"]["scripts"].items():
        if not isinstance(target, str) or ":" not in target:
            problems.append(f"project.scripts.{script}: expected 'module:function'")
            continue
        module_name = target.split(":", 1)[0]
        if module_name != import_name and not module_name.startswith(f"{import_name}."):
            problems.append(f"project.scripts.{script}: target module '{module_name}' must be inside '{import_name}'")
    if not (Path(root) / "README.md").is_file():
        problems.append("README.md is missing")
    classifiers = str(meta.load_pyproject(root).get("project", {}).get("classifiers", []))
    requires_python = str(config["project"].get("requires_python", ""))
    if requires_python and "Programming Language :: Python :: 3." not in classifiers:
        problems.append("project.classifiers: Python version classifiers are missing")
    if not config["is_template"]:
        if config["project"]["normalized_name"] == "pyseed" or import_name == "pyseed":
            problems.append("instance project still uses template identity 'pyseed'")
        if (Path(root) / "src" / "pyseed").exists():
            problems.append("instance project still contains src/pyseed/")
    return problems


def _load_config_for_gate(gate: str) -> dict[str, Any] | None:
    try:
        return meta.load_config(ROOT)
    except meta.ConfigError as exc:
        print(f"[gates] {gate}: FAIL\n{exc}", file=sys.stderr)
        return None


def cmd_metadata(args: argparse.Namespace) -> int:
    config = _load_config_for_gate("metadata")
    if config is None:
        return 1
    problems = _metadata_problems(ROOT, config)
    if problems:
        for problem in problems:
            print(f"[gates] metadata: {problem}", file=sys.stderr)
        print(f"[gates] metadata: FAIL ({len(problems)} problem(s))")
        return 1
    print(
        f"[gates] metadata: OK ({config['project']['name']} {config['project']['version']}, "
        f"import_name={config['import_name']})"
    )
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    config = _load_config_for_gate("config")
    if config is None:
        return 1
    if getattr(args, "print_config", False):
        print(json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True))
    print("[gates] config: OK")
    return 0


def _layout_identity_tokens(root: Path, config: dict[str, Any]) -> set[str]:
    tokens = {
        str(config.get("import_name", "")),
        str(config.get("project", {}).get("name", "")),
    }
    path = Path(root) / "pyproject.toml"
    if not path.is_file():
        return {token for token in tokens if token}
    section = ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        header = re.match(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$", line)
        if header:
            section = header.group(1).strip()
            continue
        if section != "project.urls":
            continue
        for url in re.findall(r'"(https?://[^"]+)"', line):
            base = url.rstrip("/")
            tokens.add(base)
            match = re.match(r"https?://github\.com/([^/]+)/([^/?#]+)", base)
            if match:
                tokens.add(match.group(1))
                tokens.add(match.group(2))
    return {token for token in tokens if token}


def _scrub_layout_identity(text: str, tokens: set[str]) -> str:
    for token in sorted(tokens, key=len, reverse=True):
        text = re.sub(
            rf"(?<![A-Za-z0-9_-]){re.escape(token)}(?![A-Za-z0-9_-])",
            "",
            text,
            flags=re.IGNORECASE,
        )
    return text


def _layout_problems(root: Path, config: dict[str, Any], files: set[str] | None = None) -> list[str]:
    problems: list[str] = []
    files = _repo_files(root) if files is None else files
    for rel in sorted(files):
        parts = rel.split("/")
        if len(parts) == 1:
            if rel not in ROOT_ALLOWED_FILES:
                problems.append(f"rootlayout: unregistered root file '{rel}'")
            continue
        top = parts[0]
        if top not in ROOT_ALLOWED_DIRS:
            problems.append(f"rootlayout: unregistered top-level directory '{top}/' (use .github/misc/)")

    import_name = config["import_name"]
    src_dir = Path(root) / "src"
    if not src_dir.is_dir():
        problems.append("layout: src/ directory is missing")
        return problems
    top_dirs = sorted(p.name for p in src_dir.iterdir() if p.is_dir() and p.name != "__pycache__")
    if top_dirs != [import_name]:
        problems.append(f"layout: src/ must contain exactly one package '{import_name}', found {top_dirs}")
    stray = sorted(p.name for p in src_dir.iterdir() if p.is_file())
    if stray:
        problems.append(f"layout: stray files directly under src/: {stray}")
    package_dir = src_dir / import_name
    if not (package_dir / "__init__.py").is_file():
        problems.append(f"layout: src/{import_name}/__init__.py is missing")
    if not (package_dir / "py.typed").is_file():
        problems.append(f"layout: src/{import_name}/py.typed is missing")

    # Public modules may not import the private implementation; only _private/** is private.
    import_private_patterns = (f"{import_name}._private", "._private")
    for path in sorted(package_dir.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        rel_in_pkg = path.relative_to(package_dir)
        if "_private" in rel_in_pkg.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            problems.append(f"layout: cannot parse {_rel(path, root)}: {exc}")
            continue
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.module:
                    modules = [f".{node.module}"]
                elif node.module:
                    modules = [node.module]
            for module in modules:
                if module.startswith(import_private_patterns):
                    problems.append(
                        f"layout: {_rel(path, root)} imports private module '{module}' from a public module"
                    )

    if not config.get("is_template", False):
        identity_tokens = _layout_identity_tokens(root, config)
        for rel in sorted(files):
            if not (rel == "pyproject.toml" or rel == "README.md" or rel.startswith(("src/", "tests/", "docs/"))):
                continue
            path = Path(root) / rel
            if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".whl"}:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if rel == "pyproject.toml":
                # [tool.pyseed] is the schema namespace and template_repository names the upstream
                # template used by scaffold_gate; neither is a project identity leak.
                text = "\n".join(
                    line for line in text.splitlines() if not re.match(r"^\s*template_repository\s*=", line)
                )
            # The downstream project name or repository slug may share the template
            # prefix (for example pyseed-demo); remove current identity tokens before
            # looking for leaks.
            text = _scrub_layout_identity(text, identity_tokens)
            if (
                re.search(r"(?<!\.)\bpyseed\b", text, re.IGNORECASE)
                or rel.startswith("src/pyseed/")
                or rel == "src/pyseed"
            ):
                problems.append(f"layout: instance project still references template identity 'pyseed' in {rel}")
    return problems


def cmd_layout(args: argparse.Namespace) -> int:
    config = _load_config_for_gate("layout")
    if config is None:
        return 1
    problems = _layout_problems(ROOT, config)
    if problems:
        for problem in problems:
            print(f"[gates] {problem}", file=sys.stderr)
        print(f"[gates] layout: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] layout: OK")
    return 0


def _load_neutral_exceptions(root: Path) -> list[dict[str, str]]:
    path = Path(root) / ".github/misc/neutral-exceptions.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise meta.ConfigError("neutral-exceptions.json: expected a list")
    entries: list[dict[str, str]] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, dict):
            raise meta.ConfigError(f"neutral-exceptions.json[{index}]: expected an object")
        for key in ("path", "pattern", "why"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                raise meta.ConfigError(f"neutral-exceptions.json[{index}]: '{key}' must be a non-empty string")
        entries.append({"path": entry["path"], "pattern": entry["pattern"], "why": entry["why"]})
    return entries


def _neutral_problems(
    root: Path,
    files: set[str] | None = None,
    exceptions: list[dict[str, str]] | None = None,
) -> list[str]:
    files = _repo_files(root) if files is None else files
    exceptions = _load_neutral_exceptions(root) if exceptions is None else exceptions
    problems: list[str] = []
    for rel in sorted(files):
        if rel in NEUTRAL_ALLOWLIST_FILES or any(rel.startswith(prefix) for prefix in NEUTRAL_ALLOWLIST_PREFIXES):
            continue
        if rel == "workspace" or rel.startswith("workspace/"):
            continue
        path = Path(root) / rel
        if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".whl", ".pyc"} or not path.is_file():
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, start=1):
            for pattern in NEUTRAL_PATTERNS:
                if not pattern.search(line):
                    continue
                allowed = any(entry["path"] == rel and re.search(entry["pattern"], line) for entry in exceptions)
                if not allowed:
                    problems.append(f"{rel}:{lineno}: template identity leak ({pattern.pattern})")
    return problems


def cmd_neutral(args: argparse.Namespace) -> int:
    try:
        problems = _neutral_problems(ROOT)
    except meta.ConfigError as exc:
        print(f"[gates] neutral: FAIL\n{exc}", file=sys.stderr)
        return 1
    if problems:
        for problem in problems:
            print(f"[gates] neutral: {problem}", file=sys.stderr)
        print(f"[gates] neutral: FAIL ({len(problems)} hit(s))")
        return 1
    print("[gates] neutral: OK")
    return 0


def _ci_policy_problems(root: Path) -> list[str]:
    problems: list[str] = []
    workflows_dir = Path(root) / ".github/workflows"
    files = sorted(workflows_dir.glob("*.y*ml")) if workflows_dir.is_dir() else []
    if not files:
        return ["ci-policy: no workflow found under .github/workflows, so Y1-Y3 pass vacuously"]
    uses_re = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", re.M)
    secret_dump = re.compile(r"toJSON\s*\(\s*secrets\s*\)", re.I)
    total_refs = 0
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        if secret_dump.search(text):
            problems.append(
                f"ci-policy: {rel} dumps the whole secret context (toJSON(secrets)); pass keys individually"
            )
        refs = uses_re.findall(text)
        total_refs += len(refs)
        for ref in refs:
            if not (ref.startswith("./") or "@" in ref):
                problems.append(f"ci-policy: {rel} uses '{ref}' without a ref")
                continue
            if ref.startswith("./"):
                continue
            tag = ref.rsplit("@", 1)[1]
            if tag.lower() in MOVING_REFS:
                problems.append(f"ci-policy: {rel} pins '{ref}' to moving branch '{tag}'")

    heavy_manifest = Path(root) / ".github/project/checks.json"
    if heavy_manifest.is_file():
        try:
            data = json.loads(heavy_manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"ci-policy: cannot read .github/project/checks.json: {exc}")
            return problems
        scripts: list[tuple[str, str]] = []
        for entry in data.get("heavy_checks") or []:
            for token in re.findall(r"[\w./-]+\.(?:py|sh|rb|pl)", str(entry.get("command", ""))):
                scripts.append((str(entry.get("id", "?")), token))
        runners: list[tuple[str, str]] = []
        ci_sh = Path(root) / ".github/project/ci.sh"
        if ci_sh.is_file():
            runners.append((".github/project/ci.sh", ci_sh.read_text(encoding="utf-8", errors="replace")))
        for path in files:
            runners.append(
                (
                    path.relative_to(root).as_posix(),
                    path.read_text(encoding="utf-8", errors="replace"),
                )
            )
        for check_id, script in scripts:
            for where, text in runners:
                if script in text:
                    problems.append(
                        f"ci-policy: {where} runs '{script}', declared heavy check '{check_id}'; keep it out of CI"
                    )
    return problems


def cmd_ci_policy(args: argparse.Namespace) -> int:
    problems = _ci_policy_problems(ROOT)
    if problems:
        for problem in problems:
            print(f"[gates] {problem}", file=sys.stderr)
        print(f"[gates] ci-policy: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] ci-policy: OK")
    return 0


def _docs_contract_problems(root: Path) -> list[str]:
    problems: list[str] = []
    build_py = Path(root) / "docs/build.py"
    if not build_py.is_file():
        problems.append("docs/build.py is missing")
    else:
        text = build_py.read_text(encoding="utf-8")
        if "_validate_doc_sources" not in text:
            problems.append("docs/build.py must define _validate_doc_sources (Gallery tree-sync contract)")
        if "docs/sphinx/build/html" not in text and "build/html" not in text:
            problems.append("docs/build.py must target docs/sphinx/build/html")
        for forbidden in ("sphinx.ext.autodoc", "sphinx.ext.viewcode", "sphinx.ext.linkcode"):
            if forbidden in text:
                problems.append(f"docs/build.py references forbidden extension {forbidden}")
    title_card = Path(root) / "docs/images/ALL_title_card.png"
    if not title_card.is_file():
        problems.append("docs/images/ALL_title_card.png is missing")
    conf = Path(root) / "docs/sphinx/source/conf.py"
    index = Path(root) / "docs/sphinx/source/index.rst"
    if not conf.is_file():
        problems.append("docs/sphinx/source/conf.py is missing")
    else:
        conf_text = conf.read_text(encoding="utf-8")
        for forbidden in ("sphinx.ext.autodoc", "sphinx.ext.viewcode", "sphinx.ext.linkcode"):
            if forbidden in conf_text:
                problems.append(f"conf.py enables forbidden extension {forbidden}")
        for setting in ("html_show_sourcelink", "html_copy_source"):
            if not re.search(rf"^{setting}\s*=\s*False\s*$", conf_text, re.M):
                problems.append(f"conf.py must set {setting} = False")
    if not index.is_file():
        problems.append("docs/sphinx/source/index.rst is missing")
    contract_path = Path(root) / ".github/misc/contracts/public_api.json"
    docs_dir = Path(root) / "docs/sphinx/source"
    if contract_path.is_file() and docs_dir.is_dir():
        try:
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            contract = {}
        symbols = contract.get("symbols") if isinstance(contract, dict) else None
        docs_text = "\n".join(page.read_text(encoding="utf-8", errors="replace") for page in docs_dir.rglob("*.rst"))
        if isinstance(symbols, dict):
            for symbol in symbols:
                if symbol not in docs_text:
                    problems.append(f"public symbol '{symbol}' is not documented in docs/sphinx/source")
    return problems


def cmd_docs_contract(args: argparse.Namespace) -> int:
    problems = _docs_contract_problems(ROOT)
    if problems:
        for problem in problems:
            print(f"[gates] docs-contract: {problem}", file=sys.stderr)
        print(f"[gates] docs-contract: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] docs-contract: OK")
    return 0


def _contract_path(root: Path) -> Path:
    return Path(root) / ".github/misc/contracts/public_api.json"


def _describe_symbol(obj: Any) -> tuple[str, str | None]:
    if inspect.isclass(obj):
        return "class", str(inspect.signature(obj))
    if callable(obj):
        try:
            return "function", str(inspect.signature(obj))
        except (TypeError, ValueError):
            return "callable", None
    return "attribute", None


def _inspect_public_api(root: Path, import_name: str) -> dict[str, Any]:
    src = str(Path(root) / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    importlib.invalidate_caches()
    module = importlib.import_module(import_name)
    public = list(getattr(module, "__all__", []))
    symbols: dict[str, Any] = {}
    for name in public:
        if not hasattr(module, name):
            symbols[name] = {"kind": "missing", "signature": None}
            continue
        kind, signature = _describe_symbol(getattr(module, name))
        symbols[name] = {"kind": kind, "signature": signature}
    cli_options: list[str] = []
    cli_positionals: list[str] = []
    try:
        cli_module = importlib.import_module(f"{import_name}.cli")
        parser = cli_module.build_parser() if hasattr(cli_module, "build_parser") else None
        if parser is not None:
            for action in parser._actions:
                if action.option_strings:
                    cli_options.extend(action.option_strings)
                elif action.dest not in ("help",) and action.dest:
                    cli_positionals.append(action.dest)
    except Exception as exc:
        symbols["__cli_error__"] = {"kind": "error", "signature": repr(exc)}
    return {
        "module": import_name,
        "symbols": symbols,
        "cli": {"options": sorted(set(cli_options)), "positionals": sorted(set(cli_positionals))},
    }


def _render_checklist(contract: dict[str, Any]) -> str:
    lines = [
        "# Public API checklist",
        "",
        "Generated by `.github/misc/gates.py api --emit-checklist`; do not edit by hand.",
        "",
    ]
    lines += ["## Symbols", "", "| symbol | kind | signature | why |", "|---|---|---|---|"]
    for name, entry in sorted(contract.get("symbols", {}).items()):
        lines.append(
            f"| `{name}` | {entry.get('kind', '')} | `{entry.get('signature') or ''}` | {entry.get('why', '')} |"
        )
    cli = contract.get("cli", {})
    lines += ["", "## CLI", "", f"- command: `{cli.get('command', '')}`"]
    lines.append("- options: " + ", ".join(f"`{item}`" for item in cli.get("options", [])))
    lines.append("- positionals: " + ", ".join(f"`{item}`" for item in cli.get("positionals", [])))
    lines.append(f"- why: {cli.get('why', '')}")
    lines.append("")
    return "\n".join(lines)


def _api_problems(root: Path, emit: bool = False) -> list[str]:
    try:
        config = meta.load_config(root)
    except meta.ConfigError as exc:
        return [str(exc)]
    path = _contract_path(root)
    if not path.is_file():
        return [f"missing contract: {_rel(path, root)}"]
    try:
        contract = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"cannot read {_rel(path, root)}: {exc}"]
    problems: list[str] = []
    recorded = contract.get("symbols") or {}
    cli = contract.get("cli") or {}
    if not isinstance(recorded, dict) or not isinstance(cli, dict):
        return ["contract must contain 'symbols' and 'cli' mappings"]
    for name, entry in recorded.items():
        if not isinstance(entry, dict) or not str(entry.get("why", "")).strip():
            problems.append(f"contract symbol '{name}' needs a non-empty why")
    if not str(cli.get("why", "")).strip():
        problems.append("contract cli needs a non-empty why")
    actual = _inspect_public_api(root, config["import_name"])
    actual_symbols = actual["symbols"]
    if "__cli_error__" in actual_symbols:
        problems.append(f"cannot introspect CLI: {actual_symbols['__cli_error__']['signature']}")
        actual_symbols.pop("__cli_error__")
    for name in sorted(set(recorded) - set(actual_symbols)):
        problems.append(f"public symbol '{name}' is registered but no longer exported")
    for name in sorted(set(actual_symbols) - set(recorded)):
        problems.append(f"public symbol '{name}' is exported but not registered in public_api.json")
    for name in sorted(set(recorded) & set(actual_symbols)):
        expected = recorded[name]
        got = actual_symbols[name]
        if expected.get("kind") != got["kind"]:
            problems.append(f"symbol '{name}' kind changed: {expected.get('kind')} -> {got['kind']}")
        if expected.get("signature") != got["signature"]:
            problems.append(f"symbol '{name}' signature changed: {expected.get('signature')!r} -> {got['signature']!r}")
    for key in ("options", "positionals"):
        expected_set = set(cli.get(key, []))
        actual_set = set(actual["cli"][key])
        if expected_set != actual_set:
            problems.append(f"CLI {key} changed: {sorted(expected_set)} -> {sorted(actual_set)}")

    checklist = path.parent / "CHECKLIST.md"
    rendered = _render_checklist(contract)
    if emit:
        checklist.write_text(rendered, encoding="utf-8")
    else:
        if not checklist.is_file():
            problems.append(f"missing generated checklist: {_rel(checklist, root)} (run --emit-checklist)")
        elif checklist.read_text(encoding="utf-8") != rendered:
            problems.append("public API checklist drifted (run gates.py api --emit-checklist)")
    return problems


def cmd_api(args: argparse.Namespace) -> int:
    problems = _api_problems(ROOT, emit=bool(args.emit_checklist))
    if problems:
        for problem in problems:
            print(f"[gates] api: {problem}", file=sys.stderr)
        print(f"[gates] api: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] api: OK")
    return 0


def cmd_stubs(args: argparse.Namespace) -> int:
    config = _load_config_for_gate("stubs")
    if config is None:
        return 1
    extensions = config["foreign"]["extensions"]
    if not extensions:
        print("[gates] stubs: OK (no native extensions configured)")
        return 0
    _require_module("mypy", "install dev dependencies: python -m pip install -e '.[dev]'")
    for extension in extensions:
        done = _run([sys.executable, "-m", "mypy.stubtest", extension["module"]], capture=True)
        _print_result(done.stdout + done.stderr)
        if done.returncode != 0:
            print(f"[gates] stubs: FAIL ({extension['module']})", file=sys.stderr)
            return 1
    print(f"[gates] stubs: OK ({len(extensions)} extension module(s))")
    return 0


def cmd_scaffold(args: argparse.Namespace) -> int:
    if getattr(args, "selftest", False):
        return scaffold_gate.selftest()
    return scaffold_gate.main([])


def _skills_contract_problems(root: Path = ROOT) -> list[str]:
    skillkit = Path(root) / ".github/skills/_shared/skillkit/cli.py"
    if not skillkit.is_file():
        return ["skillkit CLI is missing: .github/skills/_shared/skillkit/cli.py"]
    problems: list[str] = []
    validate = _run([sys.executable, str(skillkit), "validate", "--strict"], cwd=Path(root), capture=True)
    if validate.returncode != 0:
        problems.append("skillkit validate --strict failed: " + (validate.stdout + validate.stderr).strip())
    try:
        instance = not bool(meta.load_config(root)["is_template"])
    except meta.ConfigError as exc:
        return [*problems, str(exc)]
    sync_cmd = [sys.executable, str(skillkit), "sync", "--check"]
    if instance:
        sync_cmd.append("--require")
    sync = _run(sync_cmd, cwd=Path(root), capture=True)
    if sync.returncode != 0:
        problems.append("skillkit sync --check failed: " + (sync.stdout + sync.stderr).strip())
    return problems


def cmd_skills_contract(args: argparse.Namespace) -> int:
    problems = _skills_contract_problems(ROOT)
    if problems:
        for problem in problems:
            print(f"[gates] skills-contract: {problem}", file=sys.stderr)
        print(f"[gates] skills-contract: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] skills-contract: OK")
    return 0


def _release_policy_problems(root: Path) -> list[str]:
    problems: list[str] = []
    try:
        config = meta.load_config(root)
    except meta.ConfigError as exc:
        return [str(exc)]
    releaserc_path = Path(root) / ".github/misc/.releaserc.json"
    commitlint_path = Path(root) / ".github/misc/commitlint.config.js"
    release_wf = Path(root) / ".github/workflows/semver-release.yml"
    if not releaserc_path.is_file():
        problems.append("semantic-release config missing: .github/misc/.releaserc.json")
    if not commitlint_path.is_file():
        problems.append("commitlint config missing: .github/misc/commitlint.config.js")
    if not release_wf.is_file():
        problems.append("release workflow missing: .github/workflows/semver-release.yml")
    if releaserc_path.is_file():
        try:
            releaserc = json.loads(releaserc_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"cannot parse .releaserc.json: {exc}")
            releaserc = {}
        if isinstance(releaserc, dict):
            plugins = releaserc.get("plugins") or []
            names = [p[0] if isinstance(p, list) and p else p for p in plugins]
            for required in (
                "@semantic-release/commit-analyzer",
                "@semantic-release/changelog",
                "@semantic-release/exec",
                "@semantic-release/git",
                "@semantic-release/github",
            ):
                if required not in names:
                    problems.append(f".releaserc.json: missing plugin {required}")
            pattern = None
            for plugin in plugins:
                if isinstance(plugin, list) and plugin and plugin[0] == "@semantic-release/commit-analyzer":
                    opts = plugin[1] if len(plugin) > 1 and isinstance(plugin[1], dict) else {}
                    parser_opts = opts.get("parserOpts") if isinstance(opts, dict) else None
                    if isinstance(parser_opts, dict):
                        pattern = parser_opts.get("headerPattern")
            if commitlint_path.is_file():
                js = commitlint_path.read_text(encoding="utf-8")
                match = re.search(r"headerPattern:\s*/(.+?)/,", js, re.S)
                if not match:
                    problems.append("commitlint.config.js: headerPattern regex not found")
                elif pattern is not None and match.group(1).strip() != str(pattern).strip():
                    problems.append(
                        "headerPattern mismatch between .releaserc.json and commitlint.config.js: "
                        f"{pattern!r} vs {match.group(1).strip()!r}"
                    )
            elif pattern is None:
                problems.append(".releaserc.json commit-analyzer is missing parserOpts.headerPattern")
    init_py = Path(root) / "src" / config["import_name"] / "__init__.py"
    if init_py.is_file():
        init_text = init_py.read_text(encoding="utf-8")
        if "version(" not in init_text and "importlib.metadata" not in init_text:
            problems.append("__version__ must be derived from installed package metadata, not hand-written")
        project_version = str(config["project"]["version"])
        if re.search(rf"""__version__\s*=\s*["']{re.escape(project_version)}["']""", init_text):
            problems.append("package __version__ duplicates the literal [project].version")
    if release_wf.is_file():
        text = release_wf.read_text(encoding="utf-8")
        for needle in ("semantic-release", "release_check.py", "pypi-publish"):
            if needle not in text:
                problems.append(f"semver-release.yml: missing required release step fragment {needle!r}")
    return problems


def cmd_release_policy(args: argparse.Namespace) -> int:
    problems = _release_policy_problems(ROOT)
    if problems:
        for problem in problems:
            print(f"[gates] release-policy: {problem}", file=sys.stderr)
        print(f"[gates] release-policy: FAIL ({len(problems)} problem(s))")
        return 1
    print("[gates] release-policy: OK")
    return 0


def _entry_for(config: dict[str, Any], keyword: str) -> tuple[str, str] | None:
    for name, target in config["project"]["scripts"].items():
        if keyword in str(name).lower() or keyword in str(target).lower():
            return str(name), str(target)
    return None


def _entry_source(target: str) -> Path:
    module = target.split(":", 1)[0]
    source = ROOT / "src" / Path(*module.split(".")).with_suffix(".py")
    if not source.is_file():
        raise SetupError(f"entry point source not found: {source.relative_to(ROOT).as_posix()}")
    return source


def _min_python_version(requires_python: str) -> str:
    match = re.search(r"(\d+\.\d+)", requires_python or "")
    if match:
        return match.group(1)
    return f"{sys.version_info.major}.{sys.version_info.minor}"


def _package_web(config: dict[str, Any], engine: str) -> int:
    if shutil.which(engine) is None:
        raise SetupError(f"{engine} is required for the web packaging leg")
    entry = _entry_for(config, "web")
    if entry is None:
        raise SetupError("tool.pyseed.gui.web=true requires a web entry point in project.scripts")
    _, target = entry
    source = _entry_source(target)
    template = ROOT / ".github/misc/templates/Dockerfile"
    if not template.is_file():
        raise SetupError("web container template is missing: .github/misc/templates/Dockerfile")
    port = 8501
    source_rel = source.relative_to(ROOT).as_posix()
    command = [
        "streamlit",
        "run",
        source_rel,
        f"--server.port={port}",
        "--server.address=0.0.0.0",
    ]
    rendered = (
        template.read_text(encoding="utf-8")
        .replace("{{python_version}}", _min_python_version(config["project"]["requires_python"]))
        .replace("{{web_extra}}", "web")
        .replace("{{port}}", str(port))
        .replace("{{web_command}}", json.dumps(command))
    )
    context = ROOT / "build" / "web" / "context"
    shutil.rmtree(context.parent, ignore_errors=True)
    context.mkdir(parents=True)
    for name in ("pyproject.toml", "README.md", "LICENSE", "NOTICE"):
        if (ROOT / name).is_file():
            shutil.copy2(ROOT / name, context / name)
    shutil.copytree(
        ROOT / "src",
        context / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    shutil.copytree(
        ROOT / ".github" / "misc",
        context / ".github" / "misc",
        ignore=shutil.ignore_patterns("node_modules", "__pycache__", "*.pyc", "tests"),
    )
    dockerfile = context / "Dockerfile"
    dockerfile.write_text(rendered, encoding="utf-8")
    image_tag = re.sub(r"[^a-z0-9._-]+", "-", config["project"]["normalized_name"].lower())
    image_ref = f"{image_tag}:web-{config['project']['version']}"
    build_cmd = [engine, "build"]
    if engine == "podman":
        build_cmd += ["--format", "docker"]
    build_cmd += ["--tag", image_ref, "--file", str(dockerfile), str(context)]
    done = _run(build_cmd, capture=True)
    _print_result(done.stdout + done.stderr)
    if done.returncode != 0:
        print(f"[gates] package web: FAIL -- {engine} build failed", file=sys.stderr)
        return 1
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        host_port = int(sock.getsockname()[1])
    container = f"{image_tag}-web-smoke"
    _run([engine, "rm", "-f", container], capture=True)
    started = _run(
        [
            engine,
            "run",
            "--detach",
            "--name",
            container,
            "--publish",
            f"127.0.0.1:{host_port}:{port}",
            image_ref,
        ],
        capture=True,
    )
    _print_result(started.stdout + started.stderr)
    if started.returncode != 0:
        print(f"[gates] package web: FAIL -- {engine} run failed", file=sys.stderr)
        return 1
    healthy = False
    health_url = f"http://127.0.0.1:{host_port}/_stcore/health"
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(health_url, timeout=2) as response:
                    if response.status == 200:
                        healthy = True
                        break
            except OSError:
                time.sleep(1)
        if not healthy:
            logs = _run([engine, "logs", container], capture=True)
            _print_result(logs.stdout + logs.stderr)
            print(f"[gates] package web: FAIL -- health check did not become ready ({health_url})", file=sys.stderr)
            return 1
        dist_dir = ROOT / "dist"
        dist_dir.mkdir(exist_ok=True)
        archive = dist_dir / f"{image_tag}-{config['project']['version']}-web.tar"
        saved = _run([engine, "save", "--output", str(archive), image_ref], capture=True)
        if saved.returncode != 0:
            print(f"[gates] package web: warning: {engine} save failed; image remains local", file=sys.stderr)
        print(f"[gates] package web: OK ({engine}, {image_ref}, health 200, non-root container)")
        return 0
    finally:
        _run([engine, "stop", "-t", "5", container], capture=True)
        _run([engine, "rm", "-f", container], capture=True)


def _pyinstaller_bundle(config: dict[str, Any], source: Path, app_name: str) -> tuple[Path, Path]:
    if importlib.util.find_spec("PyInstaller") is None:
        raise SetupError(
            "desktop packaging requires PyInstaller; install the optional packaging toolchain "
            "(python -m pip install pyinstaller)"
        )
    build_dir = ROOT / "build" / "desktop"
    shutil.rmtree(build_dir, ignore_errors=True)
    dist_dir = build_dir / "dist"
    work_dir = build_dir / "work"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        app_name,
        "--paths",
        str(ROOT / "src"),
        "--collect-all",
        "PySide6",
        "--collect-all",
        "pyqtgraph",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(build_dir),
        str(source),
    ]
    done = _run(cmd, capture=True)
    _print_result(done.stdout + done.stderr)
    if done.returncode != 0:
        raise SetupError("PyInstaller failed to build the desktop bundle")
    return dist_dir / app_name, build_dir


def _package_desktop(config: dict[str, Any], platform: str) -> int:
    entry = _entry_for(config, "desktop")
    if entry is None:
        raise SetupError("tool.pyseed.gui.desktop=true requires a desktop entry point in project.scripts")
    script_name, target = entry
    source = _entry_source(target)
    app_name = re.sub(r"[^A-Za-z0-9._-]+", "-", config["project"]["name"])
    bundle, build_dir = _pyinstaller_bundle(config, source, app_name)
    if platform == "linux":
        if shutil.which("dpkg-deb") is None:
            raise SetupError("dpkg-deb is required to build the Linux desktop package")
        arch_run = _run(["dpkg", "--print-architecture"], capture=True)
        arch = arch_run.stdout.strip() or "amd64"
        stage = build_dir / "deb"
        shutil.rmtree(stage, ignore_errors=True)
        opt_dir = stage / "opt" / app_name
        opt_dir.parent.mkdir(parents=True)
        shutil.copytree(bundle, opt_dir)
        notice = ROOT / ".github/misc/THIRD_PARTY_NOTICES.md"
        if notice.is_file():
            shutil.copy2(notice, opt_dir / "THIRD_PARTY_NOTICES.md")
        bin_dir = stage / "usr" / "bin"
        bin_dir.mkdir(parents=True)
        launcher = bin_dir / script_name
        launcher.write_text(
            f'#!/bin/sh\nexec /opt/{app_name}/{app_name} "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)
        control_dir = stage / "DEBIAN"
        control_dir.mkdir(parents=True)
        (control_dir / "control").write_text(
            f"Package: {config['project']['normalized_name']}\n"
            f"Version: {config['project']['version']}\n"
            f"Architecture: {arch}\n"
            "Maintainer: project maintainers <maintainers@example.invalid>\n"
            f"Description: {config['project']['name']} desktop application\n"
            "Depends: libc6, libgl1, libxkbcommon0\n",
            encoding="utf-8",
        )
        dist_dir = ROOT / "dist"
        dist_dir.mkdir(exist_ok=True)
        deb = dist_dir / f"{config['project']['normalized_name']}_{config['project']['version']}_{arch}.deb"
        built = _run(["dpkg-deb", "--build", str(stage), str(deb)], capture=True)
        _print_result(built.stdout + built.stderr)
        if built.returncode != 0:
            print("[gates] package desktop: FAIL -- dpkg-deb build failed", file=sys.stderr)
            return 1
        contents = _run(["dpkg-deb", "--contents", str(deb)], capture=True)
        if "THIRD_PARTY_NOTICES.md" not in contents.stdout:
            print("[gates] package desktop: FAIL -- notice missing from deb", file=sys.stderr)
            return 1
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        smoke = subprocess.run(
            [str(opt_dir / app_name), "--smoke"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        if smoke.returncode != 0:
            print("[gates] package desktop: FAIL -- bundled app smoke failed", file=sys.stderr)
            print(smoke.stdout + smoke.stderr, file=sys.stderr)
            return 1
        print(f"[gates] package desktop: OK ({deb.name})")
        return 0
    if platform == "macos":
        if shutil.which("hdiutil") is None:
            raise SetupError("hdiutil is required to build the macOS desktop package")
        app_bundle = bundle if bundle.suffix == ".app" else bundle / f"{app_name}.app"
        if not app_bundle.exists():
            candidates = sorted(build_dir.rglob("*.app"))
            if not candidates:
                raise SetupError("PyInstaller did not produce a .app bundle")
            app_bundle = candidates[0]
        dist_dir = ROOT / "dist"
        dist_dir.mkdir(exist_ok=True)
        dmg = dist_dir / f"{app_name}-{config['project']['version']}.dmg"
        built = _run(
            [
                "hdiutil",
                "create",
                "-volname",
                app_name,
                "-srcfolder",
                str(app_bundle),
                "-ov",
                "-format",
                "UDZO",
                str(dmg),
            ],
            capture=True,
        )
        _print_result(built.stdout + built.stderr)
        if built.returncode != 0:
            print("[gates] package desktop: FAIL -- hdiutil failed", file=sys.stderr)
            return 1
        print(f"[gates] package desktop: OK ({dmg.name})")
        return 0
    if platform == "windows":
        candle = shutil.which("candle")
        light = shutil.which("light")
        if candle is None or light is None:
            raise SetupError("WiX toolset (candle/light) is required to build the Windows MSI package")
        wxs = build_dir / "installer.wxs"
        files_xml = []
        for path in sorted(bundle.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(bundle).as_posix()
            file_id = re.sub(r"[^A-Za-z0-9_.]+", "_", rel)
            files_xml.append(
                f'<Component Id="{html.escape(file_id)}" Guid="*" DiskId="1">'
                f'<File Id="{html.escape(file_id)}File" Source="{html.escape(str(path))}" KeyPath="yes" />'
                "</Component>"
            )
        wxs.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">\n'
            f'  <Product Id="*" Name="{html.escape(app_name)}" Language="1033" '
            f'Version="{config["project"]["version"]}" Manufacturer="Project maintainers" '
            'UpgradeCode="00000000-0000-0000-0000-000000000000">\n'
            '    <Package InstallerVersion="500" Compressed="yes" InstallScope="perMachine" />\n'
            '    <MediaTemplate EmbedCab="yes" />\n'
            '    <Directory Id="TARGETDIR" Name="SourceDir">\n'
            f'      <Directory Id="INSTALLDIR" Name="{html.escape(app_name)}">\n'
            '        <Component Id="MainExecutable" Guid="*" DiskId="1">\n'
            f'          <File Id="MainExe" Source="{html.escape(str(bundle / (app_name + ".exe")))}" KeyPath="yes" />\n'
            "        </Component>\n"
            "      </Directory>\n"
            "    </Directory>\n"
            '    <Feature Id="MainFeature" Title="Main" Level="1">\n'
            '      <ComponentRef Id="MainExecutable" />\n'
            "    </Feature>\n"
            "  </Product>\n"
            "</Wix>\n",
            encoding="utf-8",
        )
        wixobj = build_dir / "installer.wixobj"
        msi = ROOT / "dist" / f"{app_name}-{config['project']['version']}.msi"
        msi.parent.mkdir(exist_ok=True)
        compiled = _run([candle, "-arch", "x64", "-out", str(wixobj), str(wxs)], capture=True)
        if compiled.returncode != 0:
            _print_result(compiled.stdout + compiled.stderr)
            print("[gates] package desktop: FAIL -- candle failed", file=sys.stderr)
            return 1
        linked = _run([light, "-out", str(msi), str(wixobj)], capture=True)
        if linked.returncode != 0:
            _print_result(linked.stdout + linked.stderr)
            print("[gates] package desktop: FAIL -- light failed", file=sys.stderr)
            return 1
        print(f"[gates] package desktop: OK ({msi.name})")
        return 0
    raise SetupError(f"unsupported desktop platform: {platform}")


def cmd_package(args: argparse.Namespace) -> int:
    config = _load_config_for_gate("package")
    if config is None:
        return 1
    component = args.component
    if component == "cli":
        existing_wheel = getattr(args, "wheel", None)
        if existing_wheel:
            wheel = Path(existing_wheel)
            if not wheel.is_file():
                print(f"[gates] package: FAIL -- wheel not found: {wheel}", file=sys.stderr)
                return 1
        else:
            outdir = Path(tempfile.mkdtemp(prefix="pyseed-dist-"))
            wheels = _wheel_for_root(outdir)
            if not wheels:
                print("[gates] package: FAIL -- no wheel produced", file=sys.stderr)
                return 1
            wheel = wheels[0]
        problems = _inspect_wheel(wheel, config)
        if problems:
            for problem in problems:
                print(f"[gates] package: {problem}", file=sys.stderr)
            return 1
        # Clean venv smoke: install with --no-deps and run module/CLI.
        venv_dir = Path(tempfile.mkdtemp(prefix="pyseed-smoke-"))
        run = _run([sys.executable, "-m", "venv", str(venv_dir)], capture=True)
        if run.returncode != 0:
            _print_result(run.stdout + run.stderr)
            raise SetupError("could not create a smoke-test virtual environment")
        python = venv_dir / "bin" / "python"
        if not python.is_file():
            python = venv_dir / "Scripts" / "python.exe"
        install = _run(
            [str(python), "-m", "pip", "install", "--quiet", "--no-deps", "--no-index", str(wheel)],
            capture=True,
        )
        if install.returncode != 0:
            _print_result(install.stdout + install.stderr)
            print("[gates] package: FAIL -- clean venv install failed", file=sys.stderr)
            return 1
        smoke = _run([str(python), "-m", config["import_name"], "--version"], capture=True)
        _print_result(smoke.stdout + smoke.stderr)
        if smoke.returncode != 0 or config["project"]["version"] not in smoke.stdout:
            print("[gates] package: FAIL -- CLI smoke failed in clean venv", file=sys.stderr)
            return 1
        print(f"[gates] package cli: OK ({wheel.name})")
        return 0
    if component == "desktop":
        if not config["gui"]["desktop"]:
            print(
                "[gates] package: FAIL -- tool.pyseed.gui.desktop is false; desktop leg is disabled",
                file=sys.stderr,
            )
            return 1
        return _package_desktop(config, str(args.platform))
    if component == "web":
        if not config["gui"]["web"]:
            print(
                "[gates] package: FAIL -- tool.pyseed.gui.web is false; web leg is disabled",
                file=sys.stderr,
            )
            return 1
        return _package_web(config, str(args.engine))
    return 2


def _gate_summary(results: list[tuple[str, int]]) -> int:
    failed = [name for name, status in results if status != 0]
    if failed:
        print(f"[gates] FAILED gates: {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"[gates] OK: {', '.join(name for name, _ in results)}")
    return 0


def _run_selftests() -> int:
    cases: list[tuple[str, Callable[[], int]]] = [
        ("metadata", _selftest_metadata),
        ("config", _selftest_config),
        ("layout", _selftest_layout),
        ("neutral", _selftest_neutral),
        ("ci-policy", _selftest_ci_policy),
        ("docs-contract", _selftest_docs_contract),
        ("skills-contract", _selftest_skills_contract),
        ("release-policy", _selftest_release_policy),
        ("scaffold", scaffold_gate.selftest),
    ]
    failures = 0
    for name, fn in cases:
        print(f"--- selftest {name}")
        try:
            status = fn()
        except Exception as exc:
            print(f"[selftest:{name}] FAIL: {exc!r}", file=sys.stderr)
            status = 1
        if status != 0:
            failures += 1
    print(f"[gates] selftest: {'OK' if failures == 0 else 'FAIL'} ({len(cases) - failures}/{len(cases)} gate suites)")
    return 1 if failures else 0


def _selftest_metadata() -> int:
    bad = {
        "project": {
            "name": "demo",
            "version": "1.0.0",
            "dynamic": ["version"],
            "license": "Apache-2.0",
            "license-files": ["LICENSE", "NOTICE"],
        },
        "tool": {"pyseed": {"schema": 1, "scaffold": "1.0.0", "coverage": {"all": 90}}},
    }
    try:
        meta.validate_config(bad, ROOT)
        return 1
    except meta.ConfigError:
        pass
    good_pyproject = meta.load_pyproject(ROOT)
    meta.validate_config(good_pyproject, ROOT)
    print("[selftest:metadata] OK (invalid config fails, repository config passes)")
    return 0


def _selftest_config() -> int:
    bad = {
        "project": {
            "name": "demo",
            "version": "1.0.0",
            "license": "Apache-2.0",
            "license-files": ["LICENSE", "NOTICE"],
        },
        "tool": {"pyseed": {"schema": 2, "scaffold": "1.0.0", "coverage": {"all": 90}}},
    }
    try:
        meta.validate_config(bad, ROOT)
        print("[selftest:config] FAIL invalid schema was accepted", file=sys.stderr)
        return 1
    except meta.ConfigError:
        pass
    print("[selftest:config] OK (schema mismatch and missing fields fail loudly)")
    return 0


def _selftest_skills_contract() -> int:
    root = Path(tempfile.mkdtemp(prefix="skills-selftest-"))
    try:
        (root / ".github/skills").mkdir(parents=True)
        (root / "pyproject.toml").write_text(
            '[project]\nname = "demo"\nversion = "1.0.0"\nlicense = "Apache-2.0"\n'
            'license-files = ["LICENSE", "NOTICE"]\n[tool.pyseed]\nschema = 1\n',
            encoding="utf-8",
        )
        (root / "LICENSE").write_text("x", encoding="utf-8")
        (root / "NOTICE").write_text("x", encoding="utf-8")
        (root / ".github/skills/manifest.json").write_text("{}\n", encoding="utf-8")
        problems = _skills_contract_problems(root)
        if not problems:
            print("[selftest:skills-contract] FAIL broken manifest was accepted", file=sys.stderr)
            return 1
        print("[selftest:skills-contract] OK (broken skill manifest fails loudly)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest_release_policy() -> int:
    root = Path(tempfile.mkdtemp(prefix="release-policy-selftest-"))
    try:
        (root / ".github/misc").mkdir(parents=True)
        (root / ".github/workflows").mkdir(parents=True)
        (root / "src/demo").mkdir(parents=True)
        (root / "pyproject.toml").write_text(
            '[project]\nname = "demo"\nversion = "1.2.3"\nlicense = "Apache-2.0"\n'
            'license-files = ["LICENSE", "NOTICE"]\n[tool.pyseed]\nschema = 1\n'
            'scaffold = "1.0.0"\n[tool.pyseed.coverage]\nall = 90\n',
            encoding="utf-8",
        )
        (root / "LICENSE").write_text("x", encoding="utf-8")
        (root / "NOTICE").write_text("x", encoding="utf-8")
        (root / "src/demo/__init__.py").write_text(
            'from importlib.metadata import version\n__version__ = version("demo")\n', encoding="utf-8"
        )
        (root / ".github/misc/.releaserc.json").write_text(
            json.dumps(
                {
                    "plugins": [
                        ["@semantic-release/commit-analyzer", {"parserOpts": {"headerPattern": "^a$"}}],
                        "@semantic-release/changelog",
                        "@semantic-release/exec",
                        "@semantic-release/git",
                        "@semantic-release/github",
                    ]
                }
            ),
            encoding="utf-8",
        )
        (root / ".github/misc/commitlint.config.js").write_text(
            "module.exports = { parserPreset: { parserOpts: { headerPattern: /^b$/, } } };\n",
            encoding="utf-8",
        )
        (root / ".github/workflows/semver-release.yml").write_text(
            "semantic-release release_check.py pypi-publish\n", encoding="utf-8"
        )
        problems = _release_policy_problems(root)
        if not any("headerPattern mismatch" in item for item in problems):
            print(f"[selftest:release-policy] FAIL mismatch not caught: {problems}", file=sys.stderr)
            return 1
        print("[selftest:release-policy] OK (headerPattern mismatch fails loudly)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest_layout() -> int:
    root = Path(tempfile.mkdtemp(prefix="layout-selftest-"))
    try:
        (root / "src/demo_pkg").mkdir(parents=True)
        (root / "src/demo_pkg/__init__.py").write_text("", encoding="utf-8")
        (root / "src/demo_pkg/py.typed").write_text("", encoding="utf-8")
        config = {"import_name": "demo_pkg", "is_template": True}
        base = {
            "pyproject.toml",
            "README.md",
            "LICENSE",
            "NOTICE",
            "src/demo_pkg/__init__.py",
            "src/demo_pkg/py.typed",
        }
        problems = _layout_problems(root, config, files=base)
        if problems:
            print(f"[selftest:layout] FAIL clean fixture: {problems}", file=sys.stderr)
            return 1
        problems = _layout_problems(root, config, files=base | {"stray.txt"})
        if not any("unregistered root file 'stray.txt'" in item for item in problems):
            print(f"[selftest:layout] FAIL root file not detected: {problems}", file=sys.stderr)
            return 1
        (root / "src/demo_pkg/public.py").write_text("from ._private import x\n", encoding="utf-8")
        (root / "src/demo_pkg/_private").mkdir()
        (root / "src/demo_pkg/_private/__init__.py").write_text("x = 1\n", encoding="utf-8")
        problems = _layout_problems(
            root,
            config,
            files=base | {"src/demo_pkg/public.py", "src/demo_pkg/_private/__init__.py"},
        )
        if not any("imports private module" in item for item in problems):
            print(f"[selftest:layout] FAIL private import not detected: {problems}", file=sys.stderr)
            return 1
        prefix_root = root / "prefix"
        (prefix_root / "src/pyseed_demo").mkdir(parents=True)
        (prefix_root / "src/pyseed_demo/__init__.py").write_text("# pyseed_demo\n", encoding="utf-8")
        (prefix_root / "src/pyseed_demo/py.typed").write_text("", encoding="utf-8")
        (prefix_root / "pyproject.toml").write_text(
            'name = "pyseed-demo"\ntemplate_repository = "owner/pyseed"\n', encoding="utf-8"
        )
        (prefix_root / "README.md").write_text("# pyseed-demo\n\npip install pyseed-demo\n", encoding="utf-8")
        prefix_files = {
            "pyproject.toml",
            "README.md",
            "src/pyseed_demo/__init__.py",
            "src/pyseed_demo/py.typed",
        }
        prefix_config = {
            "import_name": "pyseed_demo",
            "is_template": False,
            "project": {"name": "pyseed-demo"},
        }
        problems = _layout_problems(prefix_root, prefix_config, files=prefix_files)
        if problems:
            print(f"[selftest:layout] FAIL prefix-sharing identity: {problems}", file=sys.stderr)
            return 1
        (prefix_root / "README.md").write_text("# pyseed-demo\n\nlegacy pyseed note\n", encoding="utf-8")
        problems = _layout_problems(prefix_root, prefix_config, files=prefix_files)
        if not any("still references template identity" in item for item in problems):
            print(f"[selftest:layout] FAIL prefix-sharing leak not detected: {problems}", file=sys.stderr)
            return 1
        print("[selftest:layout] OK (root/deviation/private-import/prefix-sharing fixtures behave)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest_neutral() -> int:
    root = Path(tempfile.mkdtemp(prefix="neutral-selftest-"))
    try:
        (root / "tool.py").write_text("name = 'pyseed'\n", encoding="utf-8")
        problems = _neutral_problems(root, files={"tool.py"}, exceptions=[])
        if not problems:
            print("[selftest:neutral] FAIL identity leak not detected", file=sys.stderr)
            return 1
        (root / "ok.txt").write_text("token = 'tool.pyseed'\n", encoding="utf-8")
        problems = _neutral_problems(root, files={"ok.txt"}, exceptions=[])
        if problems:
            print(f"[selftest:neutral] FAIL tool.pyseed false positive: {problems}", file=sys.stderr)
            return 1
        (root / "tool.py").write_text("name = 'pyseed'\n", encoding="utf-8")
        exceptions = [{"path": "tool.py", "pattern": "name = 'pyseed'", "why": "fixture"}]
        if _neutral_problems(root, files={"tool.py"}, exceptions=exceptions):
            print("[selftest:neutral] FAIL reasoned exception did not apply", file=sys.stderr)
            return 1
        print("[selftest:neutral] OK (leak, namespace, reasoned exception fixtures behave)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest_ci_policy() -> int:
    root = Path(tempfile.mkdtemp(prefix="ci-policy-selftest-"))
    try:
        wf = root / ".github/workflows"
        wf.mkdir(parents=True)
        (wf / "w.yml").write_text("jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v5\n", encoding="utf-8")
        if _ci_policy_problems(root):
            print("[selftest:ci-policy] FAIL clean workflow flagged", file=sys.stderr)
            return 1
        (wf / "w.yml").write_text(
            "env:\n  ALL: ${{ toJSON(secrets) }}\njobs:\n  a:\n    steps:\n      - uses: actions/checkout@main\n",
            encoding="utf-8",
        )
        problems = "\n".join(_ci_policy_problems(root))
        if "toJSON(secrets)" not in problems or "moving branch" not in problems:
            print(f"[selftest:ci-policy] FAIL unsafe workflow not caught: {problems}", file=sys.stderr)
            return 1
        empty = Path(tempfile.mkdtemp(prefix="ci-policy-empty-"))
        try:
            if _ci_policy_problems(empty) == []:
                print(
                    "[selftest:ci-policy] FAIL empty workflow tree passed vacuously",
                    file=sys.stderr,
                )
                return 1
        finally:
            shutil.rmtree(empty, ignore_errors=True)
        print("[selftest:ci-policy] OK (clean/unsafe/empty fixtures behave)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _selftest_docs_contract() -> int:
    root = Path(tempfile.mkdtemp(prefix="docs-contract-selftest-"))
    try:
        if not any("docs/build.py" in p for p in _docs_contract_problems(root)):
            print("[selftest:docs-contract] FAIL missing docs/build.py not detected", file=sys.stderr)
            return 1
        print("[selftest:docs-contract] OK (missing contract fixture fails)")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def cmd_all(args: argparse.Namespace) -> int:
    results: list[tuple[str, int]] = []
    names = [
        ("metadata", cmd_metadata),
        ("config", cmd_config),
        ("layout", cmd_layout),
        ("neutral", cmd_neutral),
        ("ci-policy", cmd_ci_policy),
        ("docs-contract", cmd_docs_contract),
        ("skills-contract", cmd_skills_contract),
        ("release-policy", cmd_release_policy),
        ("api", cmd_api),
        ("stubs", cmd_stubs),
        ("lint", cmd_lint),
        ("format", cmd_format),
        ("types", cmd_types),
        ("test", cmd_test),
        ("scaffold", cmd_scaffold),
    ]
    for name, fn in names:
        print(f"--- {name}")
        results.append(
            (
                name,
                fn(argparse.Namespace(files=[], fix=False, emit_checklist=False, extra=[], selftest=False)),
            )
        )
    return _gate_summary(results)


def cmd_selfcheck(args: argparse.Namespace) -> int:
    if getattr(args, "selftest", False):
        return _run_selftests()
    results: list[tuple[str, int]] = []
    names = [
        ("metadata", cmd_metadata),
        ("config", cmd_config),
        ("layout", cmd_layout),
        ("neutral", cmd_neutral),
        ("ci-policy", cmd_ci_policy),
        ("docs-contract", cmd_docs_contract),
        ("skills-contract", cmd_skills_contract),
        ("release-policy", cmd_release_policy),
        ("api", cmd_api),
        ("scaffold", cmd_scaffold),
    ]
    for name, fn in names:
        print(f"--- {name}")
        results.append((name, fn(argparse.Namespace(emit_checklist=False, selftest=False))))
    return _gate_summary(results)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Native pyseed quality gates (one implementation, many callers).")
    sub = parser.add_subparsers(dest="gate", required=True)

    def add(name: str, fn: Callable[[argparse.Namespace], int], help_text: str):
        leaf = sub.add_parser(name, help=help_text)
        leaf.set_defaults(func=fn)
        return leaf

    p = add("lint", cmd_lint, "ruff check over src/, tests/, .github/misc/")
    p.add_argument("files", nargs="*")
    p.add_argument("--fix", action="store_true")
    p.add_argument("--selftest", action="store_true")

    p = add("format", cmd_format, "ruff format --check (or --fix)")
    p.add_argument("files", nargs="*")
    p.add_argument("--fix", action="store_true")
    p.add_argument("--selftest", action="store_true")

    p = add("types", cmd_types, "mypy --strict over src/")
    p.add_argument("--selftest", action="store_true")

    p = add("test", cmd_test, "pytest + branch coverage floor")
    p.add_argument("extra", nargs="*")
    p.add_argument("--prepare", action="store_true", help="run pytest and write reports without checking the floor")
    p.add_argument("--verify-only", action="store_true", help="only check the floor from existing reports")
    p.add_argument("--selftest", action="store_true")

    p = add("build", cmd_build, "build wheel and validate metadata/contents")
    p.add_argument("--outdir")
    p.add_argument("--selftest", action="store_true")

    add("metadata", cmd_metadata, "validate project metadata and identity consistency").add_argument(
        "--selftest", action="store_true"
    )
    p = add("config", cmd_config, "validate [tool.pyseed] schema")
    p.add_argument("--print", dest="print_config", action="store_true")
    p.add_argument("--selftest", action="store_true")
    add("layout", cmd_layout, "root layout + src template constraints").add_argument("--selftest", action="store_true")
    add("neutral", cmd_neutral, "template identity leak check").add_argument("--selftest", action="store_true")
    add("ci-policy", cmd_ci_policy, "workflow policy gate (Y1-Y5)").add_argument("--selftest", action="store_true")
    add("docs-contract", cmd_docs_contract, "docs/Gallery contract gate").add_argument(
        "--selftest", action="store_true"
    )
    add("skills-contract", cmd_skills_contract, "canonical skills + view drift gate").add_argument(
        "--selftest", action="store_true"
    )
    add("release-policy", cmd_release_policy, "semantic-release/commitlint/version policy gate").add_argument(
        "--selftest", action="store_true"
    )
    p = add("api", cmd_api, "public API contract gate")
    p.add_argument("--emit-checklist", action="store_true")
    p.add_argument("--selftest", action="store_true")
    add("stubs", cmd_stubs, "mypy.stubtest over configured native extensions").add_argument(
        "--selftest", action="store_true"
    )
    p = add("scaffold", cmd_scaffold, "scaffold pin/fork/patch gate")
    p.add_argument("--selftest", action="store_true")
    p = add("package", cmd_package, "package cli/desktop/web legs")
    p.add_argument("component", choices=("cli", "desktop", "web"))
    p.add_argument("--platform", default="linux", choices=("linux", "windows", "macos"))
    p.add_argument("--engine", default="docker", choices=("docker", "podman"))
    p.add_argument("--wheel", help="validate an existing wheel instead of building one")
    p.add_argument("--selftest", action="store_true")
    add("all", cmd_all, "run every non-mutating gate").add_argument("--selftest", action="store_true")
    add("selfcheck", cmd_selfcheck, "aggregate template self-consistency invariants").add_argument(
        "--selftest", action="store_true"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if getattr(args, "selftest", False) and args.gate not in {"selfcheck", "scaffold"}:
            return _run_selftests()
        return args.func(args)
    except SetupError as exc:
        print(f"[gates] error: {exc}", file=sys.stderr)
        return 2
    except meta.ConfigError as exc:
        print(f"[gates] error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
