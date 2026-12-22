"""Publish environment tasks to a board: public parts only, one immutable TaskVersion per task digest.

    task_versions/{gym}__{slug}__{digest16}   contracts.TaskVersion + the public page: statement,
                                              hints, editorial, env (requirements, limits, image, source)
    env_tasks/{gym}__{slug}                   the current version id, title, difficulty, order: the list

The board never stores `task/` (tests, solution, environment build files): a task host verifies with
its own copy of the gym and refuses a job whose task digest differs from its copy (taskhost.py).

Env gyms come from the repository, checked in CI (starter fails, reference passes, wrong answers fail),
so they are published from the deploy's packed bundles (`<GYMHUB_COURSES_DIR>/env/*.tar.gz`) without
a machine validating them on the board. Uploading env gyms through the board is not supported.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from gymhub import packages
from gymhub.envtasks import contracts
from gymhub.store import Store, now

ENV_FOLDER = "env"
PUBLISHED_DOC = "env_tasks_published"  # settings/{this}: the sha of the bundles last published


def task_digest(problem_dir: Path) -> str:
    """sha256 of everything that decides the verdict: task/ except the reference solution."""
    task = Path(problem_dir) / "task"
    digest = hashlib.sha256()
    for path in sorted(task.rglob("*")):
        rel = path.relative_to(task)
        if not path.is_file() or rel.parts[:1] == ("solution",) or "__pycache__" in rel.parts:
            continue
        digest.update(str(rel).encode() + b"\0" + path.read_bytes() + b"\0")
    return "sha256:" + digest.hexdigest()


def versions(package: packages.Package) -> list[dict]:
    """The task versions of an env gym, with their public page. Nothing from task/."""
    out = []
    catalog = packages.public_catalog(package)
    for problem in catalog["problems"]:
        if problem.get("kind") != packages.ENV_KIND:
            continue
        slug = problem["slug"]
        env = problem.get("env") or {}
        source = env.get("source") or {}
        tv = contracts.TaskVersion(
            gym_id=package.id, task_id=slug, version=problem["tests_hash"], digest=task_digest(package.problem_dir(slug)),
            runtime=package.runtime, title=problem["title"], source_url=str(source.get("url") or ""),
            source_commit=str(source.get("commit") or ""), license=str(source.get("license") or ""),
            image=str(env.get("image") or ""), requires=dict(env.get("requires") or {}),
            limits=dict(env.get("limits") or {}), modes=["practice"], team=dict(problem.get("team") or {}),
        )
        page = {"statement": problem["statement"], "hints": problem["hints"], "editorial": problem["editorial"],
                "difficulty": problem["difficulty"], "summary": problem.get("summary", ""), "track": problem["track"],
                "order": problem["order"], "minutes": problem.get("minutes"), "concepts": problem.get("concepts") or [],
                "env": env, "gym_title": catalog["gym"].get("title") or package.id}
        out.append({**tv.to_dict(), **page, "id": tv.id})
    return out


def publish(store: Store, package: packages.Package) -> list[str]:
    """Write the gym's task versions (immutable: an existing id is left as it is) and point the list at
    them. Returns the version ids."""
    ids = []
    for doc in versions(package):
        version_id = doc["id"]
        if store.get("task_versions", version_id) is None:
            store.set("task_versions", version_id, {**doc, "published_at": now()})
        store.set("env_tasks", f"{doc['gym_id']}__{doc['task_id']}", {
            "gym": doc["gym_id"], "slug": doc["task_id"], "version": version_id, "title": doc["title"],
            "difficulty": doc["difficulty"], "summary": doc["summary"], "minutes": doc["minutes"],
            "order": doc["order"], "track": doc["track"], "gym_title": doc["gym_title"], "updated_at": now(),
            "team": bool((doc.get("team") or {}).get("parts")),
        })
        ids.append(version_id)
    return ids


def publish_bundles(store: Store, folder: Path) -> dict[str, list[str]]:
    """Every packed env gym in <folder>/env/ (deploy/gcp.sh, `python -m gymhub.courses pack`)."""
    out = {}
    env_dir = Path(folder) / ENV_FOLDER
    if not env_dir.is_dir():
        return out
    bundles = sorted(env_dir.glob("*.tar.gz"))
    # Every board instance runs this when it starts (Cloud Run starts them often): an unchanged set of
    # bundles costs one read. On staging, revisions change several times per deploy.
    # Keep the list across revisions until either the bundles or publisher change.
    if os.environ.get("GYMHUB_STORE_PREFIX") == "staging-":
        digest = hashlib.sha256(Path(__file__).read_bytes())
    else:
        digest = hashlib.sha256(os.environ.get("K_REVISION", "").encode())
    complete = True
    for bundle in bundles:
        digest.update(bundle.name.encode() + b"\0" + hashlib.sha256(bundle.read_bytes()).digest())
    sha = digest.hexdigest()
    if (store.get("settings", PUBLISHED_DOC) or {}).get("sha") == sha:
        return out
    for bundle in bundles:
        with tempfile.TemporaryDirectory() as tmp:
            package = packages.unpack(bundle.read_bytes(), Path(tmp) / "gym")
            if package.runtime not in packages.ENV_RUNTIMES or packages.validate(package):
                continue
            out[package.id] = publish(store, package)
            from gymhub.blobs import open_blobs
            from gymhub.envtasks import teamwork

            try:
                teamwork.publish_bases(open_blobs(), package)  # team tasks' merge base (RFC 002)
            except (Exception, SystemExit) as exc:  # no blob store: team merges say so, the rest works
                print(f"team task bases of {package.id} not stored: {exc}", flush=True)
                complete = False
    if complete:
        store.set("settings", PUBLISHED_DOC, {"sha": sha, "at": now()})
    return out
