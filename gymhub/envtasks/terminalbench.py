"""Terminal-Bench 2 tasks as GymHub environment tasks (Arena B1, gymhub#127).

Terminal-Bench 2 (github.com/laude-institute/terminal-bench-2, Apache-2.0) ships Harbor task directories,
but in a shape GymHub's own rules refuse (harbor.validate): task.toml schema 1.1, `allow_internet = true`,
the verifier runs inside the participant's container ("shared"), `artifacts = []`, and almost every
tests/test.sh installs its tools from the network (apt-get, the uv installer, uvx/pip wheels) when it runs.

GymHub runs sessions and verifiers with `--network none`, and verifies a snapshot of the workspace in a
fresh container. So this module does three things, and nothing else:

    assess(task)      static: can the task keep its meaning under GymHub's rules? reasons when not
    convert(task)     a GymHub-shaped Harbor task: same instruction, tests and solution, byte for byte;
                      task.toml rewritten (schema 1.4, no network, separate verifier, artifacts ["/app"]);
                      environment/ = FROM the upstream image + a prewarm script that runs only the
                      verifier's own install lines at build time, so test.sh runs unchanged offline
    survey(root)      assess every task of a pinned checkout: the compatibility report

`assess` is a filter, not proof: a task counts only after `python -m gymhub.envtasks check` (Docker:
starter fails, oracle passes, wrong answers fail) passes on the converted task. What we claim about
an imported task is "adapted", never "upstream_equivalent" (docs/design/arena/adr-001-benchmark-contracts.md).

Provenance fails closed: survey and import accept only the top level of a clean, full checkout at the
reviewed commit PINNED_COMMIT, and every imported file must be a regular file whose bytes equal the
blob at that commit (no modified, untracked or ignored payloads). task.toml may hold only the keys and
types of the pinned release; an unknown key, a wrong type, or a non-empty override we would not carry
(env, mcp_servers, artifacts) refuses the task instead of being dropped.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gymhub.envtasks import harbor, importer

SOURCE = "terminal-bench"
RELEASE = "2.0"
REPO = "https://github.com/laude-institute/terminal-bench-2"
LICENSE = "Apache-2.0"
PINNED_COMMIT = "2fd12b88aafdd04a52c298e3940bcb189f9766d6"  # reviewed release commit; change only by review
UPSTREAM_SCHEMAS = {"1.1"}
WORKDIR = "/app"
MAX_MEMORY_MB = 8192
PREWARM = "gymhub-prewarm.sh"
TASK_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,127}\Z")  # an upstream task folder, checked before any file access
SLUG = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")  # gymhub.packages.SLUG, bounded
IMAGE = re.compile(r"(?:[a-z0-9][a-z0-9.-]*(?::[0-9]{1,5})?/)?[a-z0-9]+(?:[._/-][a-z0-9]+)*"
                   r"(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[0-9a-f]{64})?\Z")
GIT_TIMEOUT = 60

# The task.toml shape of the pinned release (schema 1.1). Anything else is refused, never silently dropped.
ROOT_KEYS = {"schema_version", "artifacts", "task", "metadata", "verifier", "agent", "environment", "solution", "steps"}
TABLE_KEYS = {
    "task": {"name", "description", "keywords", "authors"},
    "verifier": {"timeout_sec", "env"},
    "agent": {"timeout_sec"},
    "environment": {"build_timeout_sec", "docker_image", "cpus", "memory_mb", "storage_mb", "gpus",
                    "allow_internet", "mcp_servers", "env"},
    "solution": {"env"},
}
INTEGERS = {"cpus": (1, 64), "memory_mb": (1, 1 << 20), "storage_mb": (1, 1 << 20), "gpus": (0, 16)}
MAX_TIMEOUT_SEC = 86400

PIN = r"[A-Za-z0-9_.\-\[\],]+==[A-Za-z0-9_.+\-]+"
SETUP = [  # the verifier's install lines we can run at build time instead (each line as a whole)
    re.compile(r"(DEBIAN_FRONTEND=\S+\s+)?apt(-get)?\s+update(\s+-qq?)?"),
    re.compile(r"(DEBIAN_FRONTEND=\S+\s+)?apt(-get)?\s+install(\s+-(y|qq?|-no-install-recommends))+(\s+[a-z0-9][a-z0-9.+\-]*)+"),
    re.compile(r"curl -LsSf https://astral\.sh/uv/[0-9.]+/install\.sh \| sh"),
    re.compile(r"source \$HOME/\.local/bin/env"),
    re.compile(rf"pip3? install(\s+(--break-system-packages|{PIN}))+"),
    re.compile(r"uv venv(\s+-p\s+[0-9.]+)?\s+[A-Za-z0-9_.\-]+"),
    re.compile(rf"uv pip install(\s+{PIN})+"),
]
ACTIVATE = re.compile(r"source\s+([A-Za-z0-9_.\-]+)/bin/activate")
UVX = re.compile(r"uvx\s+(.*?)\s+pytest(\s|$)")
UVX_OPTIONS = re.compile(rf"(?:(?:-p|--python) [0-9]+(?:\.[0-9]+){{1,2}}|(?:-w|--with) {PIN})(?: (?:-p|--python) [0-9]+(?:\.[0-9]+){{1,2}}| (?:-w|--with) {PIN})*")
RUNNER = re.compile(r"^(uvx\s.*\spytest|pytest|python3? -m pytest|uv run pytest)(\s|$)")
NETWORK = re.compile(r"\b(git clone|curl|wget|pip3? install|npm (install|ci)|cargo (install|fetch)|go (get|mod download)|"
                     r"uv (pip install|add|sync|tool install)|conda install|apt(-get)? install)\b|https?://")
SOLVE_NETWORK = NETWORK
SYSTEM = r"/(etc|usr|var|opt|root|home|srv|bin|sbin|lib|lib64|git|mnt|data)\b"
SOLVE_OUTSIDE = re.compile(  # the oracle writes where a /app-only snapshot can't carry it
    rf"(>>?\s*{SYSTEM})|(\b(cp|mv|install|ln|tee|mkdir|touch|rm|chmod|chown)\b[^\n;|&]*\s{SYSTEM})|"
    r"\b(systemctl|service\s+\S+\s+(start|restart)|useradd|adduser|crontab|update-alternatives|make install|ldconfig)\b")
SERVICE = re.compile(r"\b(localhost|127\.0\.0\.1|0\.0\.0\.0)\b|socket\.(create_connection|connect)|requests\.(get|post)\(\s*f?[\"']http")


class TerminalBenchError(ValueError):
    pass


def _git(root: Path, *args: str) -> bytes:
    """Read-only git, without global/system config, inherited GIT_* settings, fsmonitor or index writes."""
    git = shutil.which("git")
    if git is None:
        raise TerminalBenchError("git is not installed")
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "GIT_LITERAL_PATHSPECS": "1"}
    try:
        out = subprocess.run([git, "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
                              "-C", str(root), *args], env=env, capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TerminalBenchError(f"git {args[0]} failed in {root}: {exc}") from None
    if out.returncode != 0:
        raise TerminalBenchError(f"{root} is not a git checkout of {REPO} at the pinned commit")
    return out.stdout


def revision(root: Path) -> str:
    """The pinned commit, after checking that `root` is the top level of a clean, full checkout at it.

    Refused: another commit (a branch or tag can move, so only PINNED_COMMIT counts), a subfolder of a
    checkout, modified/staged/untracked/ignored files, sparse checkouts, and index entries marked
    assume-unchanged or skip-worktree (they hide edits from `git status`)."""
    root = Path(root)
    top = Path(_git(root, "rev-parse", "--show-toplevel").decode(errors="replace").strip())
    if top.resolve() != root.resolve():
        raise TerminalBenchError(f"{root} is not the top level of a {REPO} checkout")
    rev = _git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    if rev != PINNED_COMMIT:
        raise TerminalBenchError(f"{root} is at {rev}, not the reviewed pin {PINNED_COMMIT}")
    if _git(root, "config", "--type=bool", "--default=false", "core.sparseCheckout").strip() != b"false":
        raise TerminalBenchError(f"{root} is a sparse checkout; use a full checkout of {PINNED_COMMIT}")
    if _git(root, "status", "--porcelain=v1", "-z", "--ignored=matching", "--untracked-files=all"):
        raise TerminalBenchError(f"{root} has modified, untracked or ignored files; use a clean checkout")
    if any(entry and not entry.startswith(b"H ") for entry in _git(root, "ls-files", "-v", "-z").split(b"\0")):
        raise TerminalBenchError(f"{root} has assume-unchanged or skip-worktree entries; use a clean checkout")
    return rev


def _blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()  # git's object id (SHA-1 repository)


def _tracked(root: Path, task: str) -> dict[str, str]:
    """{path inside the task: blob id} of every file of `task` at HEAD; only regular files are accepted."""
    files: dict[str, str] = {}
    for entry in _git(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD", "--", task).split(b"\0"):
        if not entry:
            continue
        meta, _, raw = entry.partition(b"\t")
        mode, kind, blob = meta.decode().split()
        path = raw.decode("utf-8", errors="strict")
        if kind != "blob" or mode not in ("100644", "100755"):
            raise TerminalBenchError(f"{task}: {path} is not a regular file at the pinned commit")
        files[path.removeprefix(task + "/")] = blob
    if not files:
        raise TerminalBenchError(f"{task} is not a task of the pinned checkout")
    return files


def _same_files(folder: Path, expected: dict[str, str], what: str, parts: tuple[str, ...] | None = None) -> None:
    """`folder` holds exactly `expected` (restricted to `parts` when given), byte for byte."""
    def wanted(rel: str) -> bool:
        return parts is None or rel in parts or any(rel.startswith(part + "/") for part in parts)

    found: dict[str, str] = {}
    for path in sorted(Path(folder).rglob("*")):
        rel = path.relative_to(folder).as_posix()
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise TerminalBenchError(f"{what}: {rel} is not a regular file")
        if path.is_file() and wanted(rel):
            found[rel] = _blob(path.read_bytes())
    if found != {rel: blob for rel, blob in expected.items() if wanted(rel)}:
        raise TerminalBenchError(f"{what} differs from the pinned commit (modified, untracked or ignored files)")


def _check_name(task: str) -> None:
    if type(task) is not str or not TASK_NAME.match(task):
        raise TerminalBenchError(f"{task!r} is not a Terminal-Bench task name (lowercase letters, digits, -)")


def _check_slug(slug: str) -> None:
    if type(slug) is not str or not SLUG.match(slug):
        raise TerminalBenchError(f"{slug!r} is not a problem slug (a-z, then a-z, 0-9, _; up to 64)")


def _check_image(image: str) -> None:
    if type(image) is not str or len(image) > 255 or not IMAGE.match(image):
        raise TerminalBenchError(f"{image!r} is not a plain image reference")


def _number(value, low, high) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def config_errors(config: dict) -> list[str]:
    """Why a task.toml is not in the pinned release's shape: unknown keys, wrong types, out-of-range
    resources, and non-empty settings the converted task would not carry (env, mcp_servers, artifacts)."""
    errors: list[str] = []

    def bad(detail: str) -> None:
        errors.append(f"config: {detail}")

    for key in sorted(set(config) - ROOT_KEYS):
        bad(f"unknown key {key!r}")
    if not isinstance(config.get("schema_version"), str):
        bad("schema_version must be a string")
    if type(config.get("steps", [])) is not list:
        bad("steps must be a list")
    if config.get("artifacts", []) != []:
        bad("artifacts must be empty (the converted task collects /app)")
    tables = {}
    for name in [*TABLE_KEYS, "metadata"]:
        table = config.get(name, {})
        if not isinstance(table, dict):
            bad(f"[{name}] must be a table")
            table = {}
        tables[name] = table
        for key in sorted(set(table) - TABLE_KEYS.get(name, set(table))):
            bad(f"unknown key {name}.{key}")
    for name in ("verifier", "environment", "solution"):
        if tables[name].get("env", {}) != {}:
            bad(f"{name}.env must be empty: environment overrides are not carried into the converted task")
    if tables["environment"].get("mcp_servers", []) != []:
        bad("environment.mcp_servers must be empty: sessions have no MCP servers")
    env = tables["environment"]
    for key, (low, high) in INTEGERS.items():
        if key in env and not (type(env[key]) is int and low <= env[key] <= high):
            bad(f"environment.{key} must be an integer in {low}..{high}")
    if "allow_internet" in env and type(env["allow_internet"]) is not bool:
        bad("environment.allow_internet must be a boolean")
    if "docker_image" in env and (type(env["docker_image"]) is not str or len(env["docker_image"]) > 255
                                  or not IMAGE.match(env["docker_image"])):
        bad("environment.docker_image must be a plain image reference")
    for name, key in (("verifier", "timeout_sec"), ("agent", "timeout_sec"), ("environment", "build_timeout_sec")):
        value = tables[name].get(key)
        if key in tables[name] and not (_number(value, 1, MAX_TIMEOUT_SEC) and type(value) is not bool):
            bad(f"{name}.{key} must be a number of seconds in 1..{MAX_TIMEOUT_SEC}")
    task = tables["task"]
    for key in ("name", "description"):
        if key in task and type(task[key]) is not str:
            bad(f"task.{key} must be a string")
    if "keywords" in task and not (isinstance(task["keywords"], list) and all(type(k) is str for k in task["keywords"])):
        bad("task.keywords must be a list of strings")
    if "authors" in task and not (isinstance(task["authors"], list) and all(
            isinstance(a, dict) and set(a) <= {"name", "email"} and all(type(v) is str for v in a.values())
            for a in task["authors"])):
        bad("task.authors must be a list of {name, email} strings")
    for key, value in tables["metadata"].items():  # descriptive only; never shapes the converted task
        scalar = type(value) is str or (type(value) in (int, float) and math.isfinite(value))
        if not (scalar or (isinstance(value, list) and all(type(v) is str for v in value))):
            bad(f"metadata.{key} must be a string, a number or a list of strings")
    minutes = tables["metadata"].get("expert_time_estimate_min")
    if minutes is not None and not (type(minutes) in (int, float) and _number(minutes, 0, 100000)):
        bad("metadata.expert_time_estimate_min must be a number of minutes")
    return errors


def tasks(root: Path) -> list[Path]:
    return sorted(p.parent for p in Path(root).glob("*/task.toml"))


def _lines(text: str) -> list[str]:
    """Logical lines: comments dropped, backslash continuations joined, whitespace squeezed."""
    out, cur = [], ""
    for raw in text.splitlines():
        line = raw.rstrip()
        if not cur and (not line.strip() or line.lstrip().startswith("#")):
            continue
        if line.endswith("\\"):
            cur += line[:-1] + " "
            continue
        out.append(" ".join((cur + line).split()))
        cur = ""
    if cur.strip():
        out.append(" ".join(cur.split()))
    return out


def _setup(line: str) -> bool:
    parts = [p.strip() for p in line.split("&&")]
    return all(any(rx.fullmatch(p) for rx in SETUP) for p in parts)


def verifier_plan(test_sh: str) -> dict:
    """{"prewarm": [lines], "network": [lines], "runner": bool} from tests/test.sh.

    prewarm: the install lines, verbatim, plus each uvx runner turned into `uvx <same options> pytest
    --version` (installs the same pinned wheels without running a test). network: lines that would
    still need the network offline. Test logic itself is never copied anywhere public."""
    prewarm, network, runner = [], [], False
    for line in _lines(test_sh):
        if _setup(line) or ACTIVATE.fullmatch(line):
            prewarm.append(line)
            continue
        if line.startswith("uvx ") or RUNNER.match(line):
            runner = True
            match = UVX.match(line)
            if line.startswith("uvx "):
                options = match.group(1) if match else ""
                if not UVX_OPTIONS.fullmatch(options) or not re.search(r"(?:^| )(?:-w|--with) pytest==", options):
                    network.append(line)
                    continue
                prewarm.append(f"uvx {options} pytest --version")
            continue
        if NETWORK.search(line):
            network.append(line)
    return {"prewarm": prewarm, "network": network, "runner": runner}


def _workdir(dockerfile: Path) -> str:
    workdir = "/"
    if dockerfile.is_file():
        for line in dockerfile.read_text(errors="replace").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2 and parts[0].upper() == "WORKDIR":
                value = parts[1].strip()
                workdir = value if value.startswith("/") else str(Path(workdir) / value)
    return workdir


def assess(task_dir: Path) -> dict:
    """One task: {"task", "compatible", "reasons", ...}. Reasons are stable short codes + detail."""
    task_dir = Path(task_dir)
    reasons: list[str] = []

    def no(code: str, detail: str = "") -> None:
        reasons.append(f"{code}: {detail}" if detail else code)

    try:
        config = harbor.load(task_dir)
    except (OSError, ValueError) as exc:
        return {"task": task_dir.name, "compatible": False, "reasons": [f"task_toml: {exc}"]}
    shape = config_errors(config)
    reasons.extend(shape)
    env = config.get("environment") if not shape else {}
    meta = config.get("metadata") if not shape else {}
    env, meta = env or {}, meta or {}
    if str(config.get("schema_version")) not in UPSTREAM_SCHEMAS:
        no("schema", f"schema_version {config.get('schema_version')!r} (this importer knows {sorted(UPSTREAM_SCHEMAS)})")
    if config.get("steps"):
        no("multi_step")
    if not shape:
        if not env.get("docker_image"):
            no("no_image", "no prebuilt [environment] docker_image to pin")
        if env.get("gpus", 0) > 0:
            no("gpu", f"{env.get('gpus')} GPU(s)")
        if env.get("memory_mb", 0) > MAX_MEMORY_MB:
            no("memory", f"{env.get('memory_mb')} MB (limit {MAX_MEMORY_MB})")
    workdir = _workdir(task_dir / "environment" / "Dockerfile")
    if workdir != WORKDIR:
        no("workdir", f"workspace is {workdir}, not {WORKDIR}")
    if any(task_dir.glob("environment/*.enc")):
        no("encrypted_payload", "the image carries an encrypted copy of the reference solution")
    for path in task_dir.rglob("*"):
        if path.is_symlink():
            no("symlink", str(path.relative_to(task_dir)))
    test_sh = task_dir / "tests" / "test.sh"
    solve = task_dir / "solution" / "solve.sh"
    plan = {"prewarm": [], "network": [], "runner": False}
    if not test_sh.is_file():
        no("no_tests")
    else:
        plan = verifier_plan(test_sh.read_text(errors="replace"))
        for line in plan["network"]:
            no("verifier_network", line[:120])
        if not plan["runner"]:
            no("verifier_shape", "no pytest runner line in tests/test.sh")
    if not solve.is_file():
        no("no_oracle")
    elif sorted(p.name for p in (task_dir / "solution").iterdir()) != ["solve.sh"]:
        no("oracle_files", "solution/ has files besides solve.sh; GymHub runs solve.sh alone")
    else:
        text = solve.read_text(errors="replace")
        hit = SOLVE_NETWORK.search(text)
        if hit:
            no("oracle_network", f"solve.sh uses {hit.group(0)!r}: sessions have no network")
        hit = SOLVE_OUTSIDE.search(text)
        if hit:
            no("outside_workspace", f"solve.sh changes {hit.group(0).strip()[:60]!r}: the verifier sees only {WORKDIR}")
    tests_text = "\n".join(p.read_text(errors="replace") for p in sorted((task_dir / "tests").glob("*.py")))
    hit = SERVICE.search(tests_text)
    if hit:
        no("service", f"tests talk to a running service ({hit.group(0)!r}); a fresh verifier container has none")
    return {
        "task": task_dir.name,
        "compatible": not reasons,
        "reasons": reasons,
        "difficulty": meta.get("difficulty") or "",
        "category": meta.get("category") or "",
        "expert_minutes": meta.get("expert_time_estimate_min"),
        "image": env.get("docker_image") or "",
        "prewarm": plan["prewarm"],
    }


def survey(root: Path) -> dict:
    root = Path(root)
    rev = revision(root)  # provenance first: nothing is read from an unpinned or dirty checkout
    rows = [assess(t) for t in tasks(root)]
    counts: dict[str, int] = {}
    for row in rows:
        for code in sorted({r.split(":", 1)[0] for r in row["reasons"]}):
            counts[code] = counts.get(code, 0) + 1
    return {"source": SOURCE, "release": RELEASE, "repo": REPO, "revision": rev, "license": LICENSE,
            "tasks": len(rows), "compatible": sum(r["compatible"] for r in rows),
            "reasons": dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))), "rows": rows}


def _toml_str(value: str) -> str:
    return json.dumps(value)  # a TOML basic string is a JSON string for the text we write


def task_toml(config: dict, rev: str) -> str:
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    agent = config.get("agent") or {}
    name = (config.get("task") or {}).get("name") or ""
    cpus, memory = int(env.get("cpus") or 1), int(env.get("memory_mb") or 2048)
    return "\n".join([
        "# Converted by gymhub.envtasks.terminalbench from",
        f"# {REPO}/tree/{rev} ({LICENSE}). Instruction, tests and solution are unchanged.",
        'schema_version = "1.4"',
        f'artifacts = [{_toml_str(WORKDIR)}]',
        "",
        "[task]",
        f"name = {_toml_str(name)}",
        f'version = "{RELEASE}+{rev[:12]}"',
        "",
        "[environment]",
        f"cpus = {cpus}",
        f"memory_mb = {memory}",
        f"storage_mb = {int(env.get('storage_mb') or 10240)}",
        "gpus = 0",
        'network_mode = "no-network"',
        f"workdir = {_toml_str(WORKDIR)}",
        "",
        "[verifier]",
        f"timeout_sec = {float(verifier.get('timeout_sec') or 900)}",
        'environment_mode = "separate"',
        "",
        "[verifier.environment]",
        f"cpus = {cpus}",
        f"memory_mb = {memory}",
        "",
        "[agent]",
        f"timeout_sec = {float(agent.get('timeout_sec') or 900)}",
        "",
    ])


def prewarm_script(lines: list[str]) -> str:
    body = "\n".join(lines)
    return ("#!/bin/bash\n"
            "# Build time only: the verifier's own install lines from tests/test.sh, so it runs offline later.\n"
            "set -euo pipefail\n"
            "mkdir -p /tmp/gymhub-prewarm && cd /tmp/gymhub-prewarm\n"
            "export DEBIAN_FRONTEND=noninteractive\n"
            f"{body}\n"
            "cd / && rm -rf /tmp/gymhub-prewarm\n")


def dockerfile(image: str, rev: str, task: str) -> str:
    return "\n".join([
        f"# {task} from {REPO}/tree/{rev} ({LICENSE}): the upstream image, plus the verifier's",
        "# dependencies installed at build time (GymHub verifies with no network).",
        f"FROM {image}",
        f"COPY {PREWARM} /tmp/{PREWARM}",
        f"RUN bash /tmp/{PREWARM} && rm /tmp/{PREWARM}",
        "ENV UV_OFFLINE=1 PIP_NO_INDEX=1",
        f"WORKDIR {WORKDIR}",
        "",
    ])


def convert(task_dir: Path, dest: Path, rev: str, image: str | None = None) -> Path:
    """Write the GymHub-shaped Harbor task to `dest` (a new directory). `image` overrides the upstream
    tag, normally with the same image pinned by digest (repo@sha256:...)."""
    task_dir, dest = Path(task_dir), Path(dest)
    if image is not None:
        _check_image(image)
    row = assess(task_dir)
    if not row["compatible"]:
        raise TerminalBenchError(f"{task_dir.name}: " + "; ".join(row["reasons"]))
    if dest.exists():
        raise TerminalBenchError(f"{dest} already exists")
    config = harbor.load(task_dir)
    image = image or (config.get("environment") or {})["docker_image"]
    _check_image(image)
    for part in ("tests", "solution"):
        shutil.copytree(task_dir / part, dest / part, symlinks=False)
    shutil.copyfile(task_dir / "instruction.md", dest / "instruction.md")
    (dest / "environment").mkdir(parents=True)
    (dest / "environment" / "Dockerfile").write_text(dockerfile(image, rev, task_dir.name))
    (dest / "environment" / PREWARM).write_text(prewarm_script(row["prewarm"]))
    (dest / "task.toml").write_text(task_toml(config, rev))
    errors = harbor.validate(dest)
    if errors:
        shutil.rmtree(dest)
        raise TerminalBenchError(f"{task_dir.name}: converted task fails GymHub's rules: " + "; ".join(errors))
    return dest


def source_block(task: str, rev: str) -> dict:
    return {"name": SOURCE, "release": RELEASE, "task": task, "url": f"{REPO}/tree/{rev}/{task}",
            "commit": rev, "license": LICENSE, "equivalence": "adapted"}


def _title(task: str) -> str:
    return task.replace("-", " ").capitalize()


def import_task(root: Path, task: str, gym_dir: Path, slug: str | None = None, image: str | None = None,
                title: str | None = None) -> Path:
    """Convert one task of a pinned checkout and import it into `gym_dir` as problems/<slug>/.

    Names are checked before anything is read or written; the checkout must pass `revision`, and the
    task's files must equal the pinned commit's blobs. The conversion is staged in a private temporary
    folder that only this call creates and removes, so concurrent imports never touch each other's state."""
    _check_name(task)
    slug = "tb_" + task.replace("-", "_") if slug is None else slug
    _check_slug(slug)
    if image is not None:
        _check_image(image)
    root = Path(root)
    rev = revision(root)
    tracked = _tracked(root, task)
    src = root / task
    _same_files(src, tracked, task)
    row = assess(src)
    if not row["compatible"]:
        raise TerminalBenchError(f"{task}: " + "; ".join(row["reasons"]))
    with tempfile.TemporaryDirectory(prefix="gymhub-tb-import-") as scratch:
        staging = Path(scratch) / slug
        convert(src, staging, rev, image)
        # The copies we import must still be the pinned bytes (the source could change after the check).
        _same_files(staging, tracked, f"{task} (converted)", parts=("instruction.md", "tests", "solution"))
        minutes = row.get("expert_minutes")
        difficulty = row["difficulty"] if row["difficulty"] in ("easy", "medium", "hard") else "medium"
        summary = f"Terminal-Bench 2 · {row['category'] or 'task'} · adapted to run offline"
        return importer.import_task(staging, gym_dir, slug, title or _title(task), difficulty, summary,
                                    int(minutes) if minutes else None, source_block(task, rev))


def manifest(problem_dir: Path, architecture: str = "amd64") -> dict:
    """The A2 benchmark task manifest (benchmarks/contracts.task_manifest) of an imported, pinned task."""
    from gymhub.envtasks.benchmarks import contracts

    problem_dir = Path(problem_dir)
    meta = json.loads((problem_dir / "problem.json").read_text())
    env = meta.get("env") or {}
    source = env.get("source") or {}
    if source.get("name") != SOURCE:
        raise TerminalBenchError(f"{problem_dir.name} was not imported from {SOURCE}")
    image = env.get("image") or ""
    if "@sha256:" not in image:
        raise TerminalBenchError(f"{problem_dir.name}: pin the image first (python -m gymhub.envtasks pin)")
    task = problem_dir / "task"
    config = harbor.load(task)
    requires, limits = env.get("requires") or {}, env.get("limits") or {}
    return contracts.task_manifest({
        "schema": 1, "kind": "benchmark_task",
        "benchmark": {"source": SOURCE, "release": RELEASE, "instance_id": source["task"],
                      "source_revision": source["commit"], "license": LICENSE, "source_url": source["url"]},
        "task_digest": "sha256:" + _tree_digest(task),
        "artifact": {"kind": "snapshot", "max_bytes": 64 * 1024 * 1024, "max_files": 20000,
                     "paths": [WORKDIR.strip("/")], "base_revision": ""},
        "verifier": {"harness": "harbor-test-sh", "revision": harbor.PINNED, "image": image,
                     "config_digest": "sha256:" + _sha256(json.dumps(config.get("verifier") or {}, sort_keys=True).encode()),
                     "capability": "benchmark/snapshot@1"},
        "environment": {"image": image, "architecture": architecture, "network": "none",
                        "limits": {"wall_sec": int(limits.get("wall_sec") or 900), "verify_sec": int(limits.get("verify_sec") or 900)},
                        "resources": {k: int(requires.get(k) or 0) for k in ("cpus", "memory_mb", "storage_mb", "gpus")}},
        "team": {},
    })


def _sha256(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _tree_digest(folder: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(folder)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def upstream_verdict(task_dir: Path, oracle: bool, timeout: float = 1800) -> dict:
    """A compatibility comparison that imitates Harbor's semantics, for parity evidence only (CI, with
    network): the upstream image, the verifier in the same container ("shared"), test.sh fetching what it
    needs. It is GymHub's own reimplementation, not an invocation of the official pinned harness, so a
    match here is not upstream parity; the B1 parity and wrong-answer gates stay open. Not a GymHub code path."""
    from gymhub.envtasks import docker

    task_dir = Path(task_dir)
    config = harbor.load(task_dir)
    image = (config.get("environment") or {})["docker_image"]
    name = f"gymhub-tbparity-{task_dir.name[:40]}-{'oracle' if oracle else 'nop'}"
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    docker.docker("run", "-d", "--name", name, "--entrypoint", "sleep", image, "infinity", timeout=1800)
    files: dict[str, bytes] = {}
    try:
        if oracle:
            docker.docker("cp", str(task_dir / "solution"), f"{name}:/solution")
            subprocess.run(["docker", "exec", name, "bash", "/solution/solve.sh"], capture_output=True, timeout=timeout)
        docker.docker("cp", str(task_dir / "tests"), f"{name}:/tests")
        docker.docker("exec", name, "mkdir", "-p", "/logs/verifier")
        subprocess.run(["docker", "exec", name, "bash", "-c", "bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1"],
                       capture_output=True, timeout=timeout)
        import io
        import tarfile

        raw = docker.docker("cp", f"{name}:/logs/verifier", "-")
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
            for member in tar:
                if member.isfile() and member.size <= 1_000_000:
                    files[Path(member.name).name] = tar.extractfile(member).read()
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    try:
        reward, _ = harbor.parse_reward(files.get("reward.json"), files.get("reward.txt"))
    except harbor.VerifierError as exc:
        return {"status": "verifier_error", "reward": None, "error": str(exc),
                "log": files.get("test-stdout.txt", b"").decode(errors="replace")[-2000:]}
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": reward}


def parity(root: Path, task: str, work: Path) -> dict:
    """Convert + import `task`, run GymHub's check (offline, separate verifier), run the same two inputs
    the upstream way, and compare verdicts. ok: GymHub's starter fails and oracle passes, and upstream
    agrees on both."""
    dest = import_task(root, task, work)
    ours = importer.check(dest)
    by = {c["check"]: c for c in ours["checks"]}
    upstream = {"starter": upstream_verdict(Path(root) / task, oracle=False),
                "reference": upstream_verdict(Path(root) / task, oracle=True)}
    rows = []
    for check in ("starter", "reference"):
        mine = by.get(check, {})
        rows.append({"check": check, "gymhub": mine.get("status"), "gymhub_reward": mine.get("reward"),
                     "upstream": upstream[check]["status"], "upstream_reward": upstream[check].get("reward"),
                     "match": mine.get("status") == upstream[check]["status"],
                     **({"log": mine.get("log", "")} if not mine.get("ok") else {})})
    return {"task": task, "problem": str(dest), "ok": ours["ok"] and all(r["match"] for r in rows), "rows": rows,
            "verify_ms": {c["check"]: c.get("verify_ms") for c in ours["checks"]}}


def report_markdown(result: dict) -> str:
    rows = result["rows"]
    lines = [f"# Terminal-Bench {result['release']} compatibility with GymHub",
             "",
             f"Source: {result['repo']} at `{result['revision']}` ({result['license']}).",
             "Generated by `python -m gymhub.envtasks terminal-bench survey`. Static filter only: a task is",
             "usable after `python -m gymhub.envtasks check` passes on its converted form.",
             "",
             f"**{result['compatible']} of {result['tasks']} tasks pass the static filter.**",
             "",
             "| Reason | Tasks |", "|---|---|"]
    lines += [f"| `{code}` | {n} |" for code, n in result["reasons"].items()]
    lines += ["", "| Task | Difficulty | Category | Result |", "|---|---|---|---|"]
    for row in rows:
        verdict = "compatible" if row["compatible"] else "; ".join(r.replace("|", "\\|") for r in row["reasons"])
        lines.append(f"| {row['task']} | {row.get('difficulty', '')} | {row.get('category', '')} | {verdict} |")
    return "\n".join(lines) + "\n"


def cli(args) -> int:
    import sys

    try:
        if args.tb_command == "survey":
            result = survey(Path(args.root))
            if args.markdown:
                print(report_markdown(result), end="")
            else:
                print(json.dumps(result if args.json else {k: v for k, v in result.items() if k != "rows"}
                                 | {"compatible_tasks": [r["task"] for r in result["rows"] if r["compatible"]]}, indent=2))
            return 0
        if args.tb_command == "parity":
            results = [parity(Path(args.root), task, Path(args.work)) for task in args.tasks]
            print(json.dumps({"revision": revision(Path(args.root)), "ok": all(r["ok"] for r in results),
                              "tasks": results}, indent=2))
            return 0 if all(r["ok"] for r in results) else 1
        for task in args.tasks:
            dest = import_task(Path(args.root), task, Path(args.gym), image=None)
            print(f"imported {task} into {dest}")
        return 0
    except (TerminalBenchError, importer.TaskImportError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

