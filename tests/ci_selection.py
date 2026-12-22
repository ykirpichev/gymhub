"""Plan PR test jobs from the merge commit's diff against its base. Run from the repo root."""

import ast
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import re
import subprocess


POSTGRES = {
    "pool", "pool_migrations", "pool_executions", "pool_execution_inventory",
    "pool_execution_access", "pool_execution_pool_admin", "pool_execution_tickets",
    "pool_execution_machine_guard",
}
FIRESTORE = {
    "benchmark_" + name for name in (
        "firestore", "cohort_study", "pricing_registry", "profile_controls", "launches", "launch_flow",
        "launch_stop", "launch_discovery", "launch_settlement", "integrity", "launch_retention",
    )
}
DOCKER = {"envtasks", "envtasks_import", "envtasks_sessions", "envtasks_verify"}
BOUNDED = {"native_bounded_docker", "native_completion_docker"}
ROOTS = ("gymhub", "gymkit", "gpu_gym", "pool", "tests")
SHARED = {
    "tests/conftest.py", "tests/pytest_tools.py", "tests/ci_selection.py", "tests/durations.py",
    "gymhub/store.py", "gymhub/packages.py", "gymhub/gymsfetch.py",
}
# Arena (benchmark editions, native verifiers, SWE-bench): over half of the suite's tests. A pull request runs
# them only when it changes Arena code or tests; every push to main still runs them all.
ARENA_TESTS = ("benchmark_", "native_", "arena_")
ARENA_PATHS = (
    "gymhub/envtasks/benchmarks/", "gymhub/envtasks/benchmark_routes.py", "gymhub/board/static/arena.js",
    "tests/benchmark_", "tests/native_", *(f"tests/test_{prefix}" for prefix in ARENA_TESTS),
)
# A course (gymhub/curricula/<id>.gym.md) reaches the test modules that name it, plus these checks of every course.
COURSE = re.compile(r"gymhub/curricula/([a-z0-9][a-z0-9_-]*)\.gym\.md")
EVERY_COURSE = {"course_stories", "local_board"}
DOCS = {"README.md", "CHANGELOG.md", "CONTRIBUTING.md", "CLAUDE.md", "SECURITY.md",
        # Recorded test times and counts: they only balance shards (and mark tests slow), and the tests a PR
        # adds or changes are selected by their own files.
        "tests/durations.json", "tests/test-counts.json", "tests/durations-firestore.json"}


def imports(path, tree):
    """Include imports inside fixtures and functions, relative imports and module entry points."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            parent = list(path.parts[:-node.level]) if node.level else []
            module = ".".join(parent + ([node.module] if node.module else []))
            yield module
            for alias in node.names:
                yield f"{module}.{alias.name}"
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            # e.g. the uvicorn target gymhub.board.app:app and python -m commands
            yield from re.findall(r"\b(?:gymhub|gymkit|gpu_gym|pool|tests)(?:\.\w+)+", node.value)


def affected(paths):
    """Return module stems or browser node IDs, an empty set for docs, or None for full coverage."""
    changes = set(paths) - DOCS
    changes = {p for p in changes if not (p.startswith("docs/") and p.endswith(".md"))}
    if not changes:
        return set()
    if changes & SHARED or any(not Path(p).is_file() or p.endswith("/__init__.py") for p in changes):
        return None

    modules = {}
    for root in ROOTS:
        for path in Path(root).rglob("*.py"):
            if all(part.isidentifier() for part in path.with_suffix("").parts):
                modules[".".join(path.with_suffix("").parts)] = path
    tests = {module: path.stem[5:] for module, path in modules.items()
             if re.fullmatch(r"tests\.test_[a-zA-Z0-9_]+", module)}
    consumers = defaultdict(set)
    browser = set()
    scripts = defaultdict(set)
    named = defaultdict(set)  # string constants of test modules that load courses: a course's tests name its id
    for module, path in modules.items():
        source = path.read_text()
        tree = ast.parse(source, filename=str(path))
        for dependency in imports(path, tree):
            if dependency in modules:
                consumers[dependency].add(module)
        if module in tests:
            for fn in tree.body:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test_"):
                    for node in ast.walk(fn):
                        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(".cjs"):
                            scripts[Path(node.value).name].add(f"{tests[module]}::{fn.name}")
            if any(key in source for key in ("courses", "curricula", ".gym.md")):
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        named[node.value.rpartition("/")[2].removesuffix(".gym.md")].add(tests[module])
            if any(key in source for key in (".cjs", "test_ui import", "playwright", "board/static", '"static"')):
                browser.add(tests[module])

    # Scripts referenced directly by a test can run by node ID, even if marked slow.
    selected = set()
    for change in changes:
        path = Path(change)
        course = COURSE.fullmatch(change)
        if course:
            matches = named[course.group(1)] | (EVERY_COURSE & set(tests.values()))
        elif change.startswith("tests/ui/") and path.suffix == ".cjs":
            matches = scripts[path.name]
        elif change.startswith("gymhub/board/static/"):
            # All pages share scripts, styles, and dynamically loaded components.
            matches = browser
        elif path.suffix == ".py" and change.startswith(tuple(r + "/" for r in ROOTS)):
            start = ".".join(path.with_suffix("").parts)
            if start not in modules:
                return None
            pending = [start]
            seen = set()
            while pending:
                current = pending.pop()
                if current in seen:
                    continue
                seen.add(current)
                # The board wires routes together. Services import it back for
                # app.store and app.fuse. A route change reaches board tests,
                # without making every other service depend on that route.
                if current == "gymhub.board.app" and current != start:
                    pending.extend(m for m in consumers[current] if m.startswith("tests."))
                else:
                    pending.extend(consumers[current])
            matches = {tests[m] for m in seen if m in tests}
            if "gymhub.board.app" in seen:
                matches.update(browser)
            # Native and pool executables also load code in separate processes.
            if change.startswith("gymhub/envtasks/benchmarks/native"):
                matches.update(t for t in tests.values() if t.startswith("native_"))
            if change.startswith("pool/"):
                matches.update(t for t in tests.values() if t.startswith("pool"))
        else:
            return None
        if not matches:
            return None
        selected.update(matches)
    if any("::" not in name for name in selected):
        # Avoid duplicate collection when both a wrapper and its script changed.
        return {name.partition("::")[0] for name in selected}
    return selected


def is_arena(name):
    return name.partition("::")[0].startswith(ARENA_TESTS)


def without_arena(selected):
    """Drop Arena modules; full coverage becomes every other test module."""
    if selected is None:
        selected = {path.stem[5:] for path in Path("tests").glob("test_*.py")}
    return {name for name in selected if not is_arena(name)}


def suite(names, limit, per_shard):
    if names is None:
        files, count = ["tests"], limit
    else:
        files = []
        for name in sorted(names):
            module, sep, test = name.partition("::")
            files.append(f"tests/test_{module}.py{sep}{test}")
        # Keep the matrix valid even for a job skipped by its files condition.
        count = min(limit, max(1, math.ceil(len(files) / per_shard)))
    return {"files": " ".join(files), "shards": [f"{i}/{count}" for i in range(1, count + 1)]}


def plan(selected, full=None, shards=6):
    """Keep integration suites on their existing allowlists and cap shards for small diffs. A pull request gets
    at most 6 pytest shards: several runs share the account's ~20 runners, and fewer, fuller jobs queue less."""
    def include(allowed):
        return allowed if selected is None else selected & allowed

    pytest = suite(selected, shards, 12)
    # Validating every gym package belongs with complete coverage (main, shared or uncertain changes).
    pytest["full"] = full if full is not None else selected is None
    return {
        "pytest": pytest,
        "postgres": suite(include(POSTGRES), 2, 4),
        "firestore": suite(include(FIRESTORE), 6, 2),
        "docker": bool(include(DOCKER)),
        "native": bool(include({"native_verifier_docker"})),
        "bounded": bool(include(BOUNDED)),
    }


def for_base(base):
    if not base:
        return plan(None, shards=8)
    try:
        # checkout@v4 fetches the PR merge commit and both parents at depth 2.
        # Represent renames as delete/add so a removed dependency triggers full coverage.
        raw = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--"])
        paths = [os.fsdecode(p) for p in raw.split(b"\0") if p]
        selected = affected(paths)
    except (OSError, subprocess.CalledProcessError, SyntaxError, UnicodeError, ValueError) as exc:
        print(f"Unable to determine affected tests ({type(exc).__name__}). Running all checks.")
        return plan(None)
    if not any(p.startswith(ARENA_PATHS) for p in paths):
        names = without_arena(selected)
        # The native task IDs include the gyms revision, even when both graders are unchanged.
        if "gyms.lock" in paths or "tests/fixtures/benchmarks/native-current.json" in paths:
            names.add("benchmark_native")
        return plan(names, full=selected is None)
    return plan(selected)


if __name__ == "__main__":
    result = for_base(os.environ.get("PR_BASE"))
    print(json.dumps(result, indent=2))
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("plan=" + json.dumps(result), file=output)
