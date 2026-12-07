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
    for path in problem_dir.rglob("*"):
        if path.is_symlink():
            out.append(f"{path.relative_to(problem_dir)}: symlinks are not allowed")
    return out


def check(problem_dir: Path, image: str | None = None, verify_on: str = "docker") -> dict:
    """In Docker: the starter fails, the reference passes, every wrong/*.sh fails. Builds the image
    from task/environment when `image` is not given (development; task hosts pull by digest).
    `verify_on="modal"`: the workspaces still run here, the checks run in Modal sandboxes from the
    task's pinned image (problem.json env.image), as the Modal task host runs them."""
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
    checks = []
    for label, script, expected in runs:
        name = docker.start(image, config)
        try:
            if script:
                docker.run(name, script)
            snap = docker.snapshot_of(name, workdir)
        finally:
            docker.remove(name)
        result = verifier(image, task / "tests", snap, config)
        checks.append({"check": label, "expected": expected, "status": result["status"], "reward": result["reward"],
                       "ok": result["status"] == expected, "error": result.get("error", ""),
                       "verify_ms": result.get("verify_ms")})
        if not checks[-1]["ok"]:  # the author's own check: the verifier's output says why
            checks[-1]["log"] = (result.get("log") or "")[-2000:]
    return {"ok": all(c["ok"] for c in checks), "checks": checks, "image": image,
            "warnings": [] if (problem_dir / "wrong").is_dir() else ["no wrong/*.sh: add a plausible wrong answer"]}
