"""Turn a Harbor task directory into an exercise of a GymHub package, and check it.

A gym of environment tasks is an ordinary package (gymhub/packages.py) with `"runtime": "harbor"`.
Each exercise keeps the Harbor task untouched under `task/`, so Harbor's own tools still run it:

    problems/<slug>/problem.json   public: title, difficulty, summary, kind "env", minutes, concepts,
                                   env: {requires, limits, image, source}   (image: repo@sha256, set by CI)
    problems/<slug>/PROBLEM.md     public: a copy of task/instruction.md
    problems/<slug>/HINTS.md       public, optional: "## Hint N" sections (practice only)
    problems/<slug>/EDITORIAL.md   public after an attempt, optional
    problems/<slug>/task/          private: task.toml, instruction.md, environment/, tests/, solution/
    problems/<slug>/wrong/*.sh     private: plausible wrong answers; each must fail (RFC 001 §6)
    problems/<slug>/parts/<id>.sh  private, team tasks only: the fix of one part (RFC 002); alone it must
                                   score that part's component part_<id> = 1, no other part, reward < 1

A team task (docs/design/rfc-002-teams-and-swarms.md) adds a public `team` block to problem.json:
{"parts": [{"id", "title", "paths": [...], "weight", "kind"}], "system": {"title", "weight"}, "shared": [...],
"suggested_team": [min, max]}. A part's optional "kind" is "exact" (the default) or "judgment": the part's
work card starts as that kind, and a judgment card's requests are approved by a person (RFC 003). Its verifier writes reward.json with part_<id> and system (0 or 1) and
reward = the weighted sum.

    python -m gymhub.envtasks import <harbor task dir> <gym dir> <slug> --title ... [--difficulty easy]
    python -m gymhub.envtasks check <gym dir>/problems/<slug>       # Docker: starter fails, reference passes,
                                                                     # every wrong answer fails
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

from gymhub.envtasks import harbor

SKIP = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules", "dist.tar.gz", ".DS_Store"}
MAX_TASK_BYTES = 32 * 1024 * 1024
MAX_TASK_FILES = 2000
KIND = "env"
PART_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
MAX_PARTS = 6


class TaskImportError(ValueError):
    pass


def _files(src: Path) -> list[Path]:
    out = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        if SKIP.intersection(rel.parts):
            continue
        if path.is_symlink():
            raise TaskImportError(f"{rel}: symlinks are not allowed in a task")
        if path.is_file():
            out.append(path)
    if len(out) > MAX_TASK_FILES:
        raise TaskImportError(f"task has {len(out)} files (at most {MAX_TASK_FILES})")
    if sum(p.stat().st_size for p in out) > MAX_TASK_BYTES:
        raise TaskImportError(f"task is over {MAX_TASK_BYTES // (1024 * 1024)} MiB")
    return out


def public_env(task_dir: Path, image: str = "", source: dict | None = None) -> dict:
    """The exercise's public `env` block: what a learner's machine needs. Never tests or solutions."""
    config = harbor.load(task_dir)
    agent = config.get("agent") or {}
    verifier = config.get("verifier") or {}
    return {
        "requires": harbor.requirements(task_dir),
        "limits": {"wall_sec": int(agent.get("timeout_sec") or 2700), "verify_sec": int(verifier.get("timeout_sec") or 120)},
        "workdir": (config.get("environment") or {}).get("workdir") or "/app",
        "image": image,
        "source": source or {},
        "harbor": {"task": ((config.get("task") or {}).get("name") or ""), "schema": str(config.get("schema_version"))},
    }


def import_task(src: Path, gym_dir: Path, slug: str, title: str, difficulty: str = "medium", summary: str = "",
                minutes: int | None = None, source: dict | None = None) -> Path:
    src, gym_dir = Path(src).resolve(), Path(gym_dir).resolve()
    errors = harbor.validate(src)
    if errors:
        raise TaskImportError("; ".join(errors))
    files = _files(src)
    dest = gym_dir / "problems" / slug
    if dest.exists():
        raise TaskImportError(f"{dest} already exists")
    task = dest / "task"
    for path in files:
        target = task / path.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        if path.stat().st_mode & 0o111:
            target.chmod(0o755)
    meta = {"title": title, "difficulty": difficulty, "summary": summary, "kind": KIND,
            "env": public_env(task, source=source)}
    if minutes:
        meta["minutes"] = minutes
    (dest / "problem.json").write_text(json.dumps(meta, indent=2) + "\n")
    shutil.copyfile(task / "instruction.md", dest / "PROBLEM.md")
    return dest


def env_digest(problem_dir: Path) -> str:
    """16 hex of sha256 over task/environment/: the tag (`env-<this>`) CI gives the task's image, so a
    pinned image that no longer matches the environment it was built from is caught."""
    env = Path(problem_dir) / "task" / "environment"
    digest = hashlib.sha256()
    for path in sorted(env.rglob("*")):
        rel = path.relative_to(env)
        if not path.is_file() or SKIP.intersection(rel.parts):
            continue
        digest.update(str(rel).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def pin(problem_dir: Path, image: str) -> None:
    """Record the CI-built image (repo:env-<digest>@sha256:...) in problem.json's env block."""
    if "@sha256:" not in image:
        raise TaskImportError(f"{image!r} is not pinned by digest")
    path = Path(problem_dir) / "problem.json"
    meta = json.loads(path.read_text())
    meta.setdefault("env", {})["image"] = image
    stale = _stale(problem_dir, image)
    if stale:
        raise TaskImportError(stale)
    path.write_text(json.dumps(meta, indent=2) + "\n")


def _stale(problem_dir: Path, image: str) -> str:
    match = re.search(r":env-([0-9a-f]{16})@sha256:", image)
    if match and match.group(1) != env_digest(problem_dir):
        return (f"problem.json: env.image was built from another task/environment (env-{match.group(1)}, "
                f"now env-{env_digest(problem_dir)}); rebuild and pin the image again")
    return ""


def errors(problem_dir: Path, meta: dict) -> list[str]:
    """What packages.validate checks for a kind "env" exercise (no Docker needed)."""
    problem_dir = Path(problem_dir)
    task = problem_dir / "task"
    if not task.is_dir():
        return ["task/ (the Harbor task) is missing"]
    out = [f"task/: {error}" for error in harbor.validate(task)]
    if not (task / "solution" / "solve.sh").is_file():
        out.append("task/solution/solve.sh is missing: nothing proves the task can be solved")
    env = meta.get("env")
    if not isinstance(env, dict):
        out.append('problem.json: "env" is missing (python -m gymhub.envtasks import writes it)')
    else:
        image = env.get("image") or ""
        if image and "@sha256:" not in image:
            out.append('problem.json: env.image must be pinned by digest (repo@sha256:...)')
        elif image:
            stale = _stale(problem_dir, image)
            if stale:
                out.append(stale)
    if "team" in meta:
        out.extend(team_errors(problem_dir, meta["team"]))
    for path in problem_dir.rglob("*"):
        if path.is_symlink():
            out.append(f"{path.relative_to(problem_dir)}: symlinks are not allowed")
    return out


def _weight(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= 1


def team_errors(problem_dir: Path, team) -> list[str]:
    """A team task's public `team` block (RFC 002 §1, §7)."""
    if not isinstance(team, dict):
        return ['problem.json: "team" must be an object']
    out = []
    parts = team.get("parts")
    if not isinstance(parts, list) or not 2 <= len(parts) <= MAX_PARTS:
        return [f"problem.json: team.parts must list 2 to {MAX_PARTS} parts"]
    ids, total = [], 0.0
    for i, part in enumerate(parts):
        where = f"problem.json: team.parts[{i}]"
        if not isinstance(part, dict):
            out.append(f"{where} must be an object")
            continue
        pid = part.get("id")
        if not isinstance(pid, str) or not PART_ID.match(pid):
            out.append(f"{where}.id must be lowercase letters, digits and _ (got {pid!r})")
        elif pid in ids:
            out.append(f"{where}.id {pid!r} is used twice")
        else:
            ids.append(pid)
            if not (Path(problem_dir) / "parts" / f"{pid}.sh").is_file():
                out.append(f"parts/{pid}.sh is missing: nothing proves part {pid!r} is scored on its own")
        if not str(part.get("title") or "").strip():
            out.append(f"{where}.title is missing")
        paths = part.get("paths")
        if not isinstance(paths, list) or not paths or not all(isinstance(x, str) and x and not x.startswith("/") and ".." not in x for x in paths):
            out.append(f"{where}.paths must list the part's files, relative to the workdir")
        if part.get("kind", "exact") not in ("exact", "judgment"):
            out.append(f'{where}.kind must be "exact" (well specified: fits an agent, may be reviewed by one) or "judgment" '
                       f"(a policy or trade-off call: a person approves it), got {part.get('kind')!r}")
        if not _weight(part.get("weight")):
            out.append(f"{where}.weight must be a number in (0, 1]")
        else:
            total += part["weight"]
    system = team.get("system")
    if not isinstance(system, dict) or not _weight(system.get("weight")) or not str(system.get("title") or "").strip():
        out.append("problem.json: team.system needs a title and a weight in (0, 1]")
    else:
        total += system["weight"]
    if not out and abs(total - 1.0) > 1e-6:
        out.append(f"problem.json: the part and system weights add up to {total:g}, not 1")
    from gymhub.envtasks import teamwork

    out.extend(teamwork.base_errors(problem_dir))
    out.extend(teamwork.planted_errors(problem_dir, {str(p.get("id")) for p in parts if isinstance(p, dict)}))
    return out


def check(problem_dir: Path, image: str | None = None, verify_on: str = "docker", jobs: int = 1) -> dict:
    """In Docker: the starter fails, the reference passes, every wrong/*.sh fails, and (team tasks) every
    parts/<id>.sh scores its own part and no other. Builds the image
    from task/environment when `image` is not given (development; task hosts pull by digest).
    `verify_on="modal"`: the workspaces still run here, the checks run in Modal sandboxes from the
    task's pinned image (problem.json env.image), as the Modal task host runs them. `jobs`: how many checks
    run at once, each in its own workspace container and verifier; the report keeps their order."""
    from gymhub.envtasks import docker

    problem_dir = Path(problem_dir).resolve()
    task = problem_dir / "task"
    config = harbor.load(task)
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    if verify_on == "modal" and not image:
        image = (json.loads((problem_dir / "problem.json").read_text()).get("env") or {}).get("image") or ""
        if not image:
            raise TaskImportError("verifying on Modal needs a pinned image in problem.json (env.image)")
    image = image or docker.build(task / "environment", f"gymhub-envtask/{problem_dir.name}:dev")
    if verify_on == "modal":
        from gymhub.envtasks import modalhost

        docker.docker("pull", "-q", image, timeout=1800)
        verifier = modalhost.verify
    else:
        verifier = docker.verify
    runs = [("starter", None, "failed"), ("reference", (task / "solution" / "solve.sh").read_text(), "passed")]
    runs += [(f"wrong/{p.name}", p.read_text(), "failed") for p in sorted((problem_dir / "wrong").glob("*.sh"))]
    team = (json.loads((problem_dir / "problem.json").read_text()).get("team") or {}) if (problem_dir / "problem.json").is_file() else {}
    part_ids = [part["id"] for part in team.get("parts") or []]
    runs += [(f"parts/{pid}.sh", (problem_dir / "parts" / f"{pid}.sh").read_text(), f"part {pid} only") for pid in part_ids]
    def one(label, script, expected):
        name = docker.start(image, config)
        try:
            if script:
                docker.run(name, script)
            snap = docker.snapshot_of(name, workdir)
        finally:
            docker.remove(name)
        result = verifier(image, task / "tests", snap, config)
        ok = result["status"] == expected
        if expected.startswith("part "):  # a team task's part fix: that part's component, no other, reward < 1
            pid = expected.split()[1]
            components = result.get("components") or {}
            ok = (result["status"] == "failed" and components.get(f"part_{pid}") == 1
                  and all(components.get(f"part_{other}") == 0 for other in part_ids if other != pid))
        check = {"check": label, "expected": expected, "status": result["status"], "reward": result["reward"],
                 "ok": ok, "error": result.get("error", ""), "verify_ms": result.get("verify_ms"),
                 **({"components": result.get("components") or {}} if part_ids else {})}
        if not ok:  # the author's own check: the verifier's output says why
            check["log"] = (result.get("log") or "")[-2000:]
        return check

    if jobs > 1:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            checks = list(pool.map(lambda run: one(*run), runs))
    else:
        checks = [one(*run) for run in runs]
    return {"ok": all(c["ok"] for c in checks), "checks": checks, "image": image,
            "warnings": [] if (problem_dir / "wrong").is_dir() else ["no wrong/*.sh: add a plausible wrong answer"]}
