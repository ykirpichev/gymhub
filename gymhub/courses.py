"""The repository's courses on a local board: `python -m gymhub.cli gym seed`.

Gym Markdown courses in gymhub/curricula/ and packages marked "publish": "upload" in gyms/ reach
a board as uploaded versions. A direct runner seeds them at startup on local SQLite boards.

    pack      the course folder, deterministically (the same files give the same hash)
    upload    as an ordinary new version (gymversions.upload), marked source "repo"
    validate  here, in a subprocess (gymhub/runner/validate.py), instead of waiting for a machine:
              these are the repository's own graders, as trusted as the runner's local gyms
    publish   through the same path a machine's report takes (jobqueue.complete), public on first publish

A course is seeded when the store has no gym of that id, or when the live gym was seeded from the
repository and its files changed since (after a `git pull`). A gym of that id uploaded by someone
else, or edited on the board, is left alone.

A hosted board (deploy/gcp.sh) follows the repository too, at every deploy, for every gym in it (the
machine-published ones too: algo, gpu, triton, llm). The deploy packs the built-in courses and the gyms
at the commit gyms.lock pins (`python -m gymhub.courses pack DIR`), the image carries them
(GYMHUB_COURSES_DIR), and the board uploads each one that changed when it starts (`seed_bundles`).
Those uploads are validated by a machine, like any upload: the board never runs gym code. A gym that a
machine published from its own files is taken over by the repository's bundle (so a deploy, not a new
worker image, updates it); until that bundle passes validation the machine's version stays live. A gym is
left alone there when its gym was deleted, is connected to GitHub or edited in the browser editor, or
is owned by someone who is not a board admin.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from gymhub import gymversions, jobqueue, packages
from gymhub.store import Store, now

SOURCE = "repo"
WORKER = "repo-courses"  # the job's runner and lease while it validates here
OWNER_UID = "local-dev"  # GYMHUB_AUTH=dev's user (gymhub/board/auth.py), so it can manage them
OWNER_EMAIL = "local-dev"


@dataclass(frozen=True)
class MarkdownCourse:
    path: Path

    @property
    def id(self) -> str:
        return self.path.name.removesuffix(".gym.md")


Course = packages.Package | MarkdownCourse


def _discover(gyms_dir: Path, *, uploads_only: bool) -> list[Course]:
    found = packages.discover(gyms_dir, include_uploads=True)
    # Keep custom --gyms directories self-contained. A course moved to the gyms
    # repository takes precedence over its original Markdown source.
    sources: list[Course] = []
    if gyms_dir == packages.GYMS:
        ids = {package.id for package in found}
        for path in sorted(Path(__file__).with_name("curricula").glob("*.gym.md")):
            course = MarkdownCourse(path)
            if course.id not in ids:
                sources.append(course)
    sources.extend(package for package in found if not uploads_only or package.upload_only)
    return sources


def _pack(course: Course) -> bytes:
    if isinstance(course, packages.Package):
        return packages.pack(course.root)
    from gymhub import gymmd

    with tempfile.TemporaryDirectory(prefix="course-") as tmp:
        package = gymmd.build(course.path.read_text(encoding="utf-8"), Path(tmp))
        if package.id != course.id:
            raise ValueError(f"{course.path.name} must declare id: {course.id}")
        return packages.pack(package.root)


def courses(gyms_dir: Path = packages.GYMS, only: list[str] | None = None) -> list[Course]:
    return [course for course in _discover(gyms_dir, uploads_only=True) if not only or course.id in only]


def _live_version(store: Store, gym_id: str, live: dict) -> dict | None:
    number = live.get("version")
    return store.get("gym_versions", gymversions.version_id(gym_id, number)) if number else None


def needs_seed(store: Store, package: Course, sha: str) -> str | None:
    """Why the course should be (re)seeded, or None to leave the store as it is."""
    live = store.get("gyms", package.id)
    if live is None:
        return "not on this board yet"
    if not gymversions.is_bundle_gym(live):
        return None  # a machine publishes a gym of that id from its own files
    version = _live_version(store, package.id, live) or {}
    if version.get("source") != SOURCE:
        return None  # uploaded or edited by someone: theirs now
    if live.get("bundle", {}).get("sha") == sha:
        return None
    return "its files changed"


def _validate(data: bytes, timeout: int) -> dict:
    """What a machine would report for this bundle: {"status", "ok", "output", "result"}."""
    with tempfile.TemporaryDirectory(prefix="gym-seed-") as tmp:
        root = Path(tmp) / "package"
        root.mkdir()
        packages.unpack(data, root)
        out = Path(tmp) / "result.json"
        try:
            done = subprocess.run([sys.executable, "-m", "gymhub.runner.validate", str(root), "--out", str(out)],
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"status": "error", "ok": False, "output": f"validation took over {timeout} s\n"}
        output = done.stdout + done.stderr
        result = json.loads(out.read_text()) if out.is_file() else {}
        return {"status": "done", "ok": done.returncode == 0, "exit_code": done.returncode,
                "output": output[-jobqueue.MAX_OUTPUT:], "result": result}


def seed_one(store: Store, blobs, package: Course, log: Callable[[str], None] = print,
             timeout: int = gymversions.VALIDATE_TIMEOUT) -> str:
    """Seed one course. Returns "published", "queued", "failed" or "skipped"."""
    data = _pack(package)
    reason = needs_seed(store, package, packages.bundle_hash(data))
    if reason is None:
        return "skipped"
    first = store.get("gyms", package.id) is None
    # A laptop cannot validate native Rattle with its local Python subprocess.
    # Leave the upload in the ordinary worker queue until its proofs pass.
    if package.id == "rattle":
        from gymkit import rattle

        if not rattle.available():
            version = gymversions.upload(store, blobs, data, OWNER_UID, OWNER_EMAIL,
                                         may_publish=lambda _existing, _gym: None,
                                         extra={"source": SOURCE, "initial_visibility": "public"})
            if version.get("duplicate"):
                return "skipped"
            log(f"{package.id} v{version['version']}: waiting for a native Rattle worker")
            return "queued"
    version = gymversions.upload(store, blobs, data, OWNER_UID, OWNER_EMAIL, may_publish=lambda _existing, _gym: None,
                                 extra={"source": SOURCE})
    job_id = version["job"]
    if version.get("duplicate") or not store.claim(
        "jobs", job_id, {"status": "queued"},
        # Expires like a machine's lease, as its last try: if this process dies mid-way, the sweep fails
        # the version and the next start seeds the course again.
        {"status": "running", "runner": WORKER, "lease_id": WORKER, "started_at": now(),
         "lease_expires_at": now() + timeout + 60, "tries": jobqueue.MAX_TRIES},
    ):
        return "skipped"  # a machine is validating this exact version already
    log(f"seeding course {package.id} ({reason}): validating {version['exercises']} exercises")
    final = _validate(data, timeout)
    jobqueue.complete(store, job_id, WORKER, final, blobs=blobs, lease_id=WORKER)
    doc = store.get("gym_versions", version["id"]) or {}
    if doc.get("status") != "published":
        errors = doc.get("errors") or ["validation failed"]
        log(f"course {package.id} v{version['version']} was not published: " + "; ".join(errors[:3]))
        return "failed"
    if first:  # a local board's own courses: listed for everyone who signs in to it
        store.set("gyms", package.id, {"visibility": "public"}, merge=True)
    log(f"published course {package.id} v{version['version']}: {version['exercises']} exercises")
    return "published"


def seed(store: Store, blobs, only: list[str] | None = None, log: Callable[[str], None] = print,
         gyms_dir: Path = packages.GYMS) -> dict[str, str]:
    """Seed every course (or those in `only`). Returns gym id -> outcome; one course failing does not stop the rest."""
    import importlib

    from gymhub import gymmd

    # Only local seeding probes hardware. Cloud Run ships the board without runner modules.
    capabilities = importlib.import_module("gymhub.runner.capabilities")

    outcomes = {}
    for package in courses(gyms_dir, only):
        try:
            # Automatic local seeding validates in this process's environment. Don't create
            # another failed upload on every CPU-only startup. Explicit requests still validate.
            if not only and isinstance(package, MarkdownCourse) and not capabilities.probe()["gpus"]:
                manifest = gymmd.compile_text(package.path.read_text(encoding="utf-8")).manifest
                if manifest["requires"]["gpu"]:
                    log(f"skipping {package.id}: local validation needs a GPU")
                    outcomes[package.id] = "skipped"
                    continue
            outcomes[package.id] = seed_one(store, blobs, package, log)
        except Exception as exc:  # noqa: BLE001 - reported, and the next course still gets its turn
            log(f"could not seed course {package.id}: {type(exc).__name__}: {exc}")
            outcomes[package.id] = "failed"
    return outcomes


# ---- hosted boards ------------------------------------------------------------------------------
# course_seeds/{gym}   sha, at: the bundle a board instance is uploading, so two instances starting at
#                      once upload it once

HOSTED_SOURCE = "repo"
CLAIM_SECONDS = 600
MANIFEST = "courses.json"


def hosted_gyms(gyms_dir: Path = packages.GYMS) -> list[Course]:
    """Every gym a hosted board ships: the upload-only courses and the gyms machines used to publish."""
    return _discover(gyms_dir, uploads_only=False)


def pack_all(out: Path, gyms_dir: Path = packages.GYMS, commit: dict | None = None) -> list[str]:
    """Write <id>.tar.gz for every gym into `out`, and courses.json (ids, hashes, the gyms commit)."""
    out.mkdir(parents=True, exist_ok=True)
    from gymhub import catalog

    entries = []
    browse = {}
    for package in hosted_gyms(gyms_dir):
        data = _pack(package)
        (out / f"{package.id}.tar.gz").write_bytes(data)
        sha = packages.bundle_hash(data)
        entry = {"id": package.id, "sha": sha, "file": f"{package.id}.tar.gz"}
        if isinstance(package, MarkdownCourse):
            entry["source"] = "markdown"
        entries.append(entry)
        # Build from the exact bytes that will be published. No code or answer keys in the index.
        with tempfile.TemporaryDirectory() as tmp:
            packed = packages.unpack(data, Path(tmp) / "course")
            rows = catalog.browse_rows(packages.public_catalog(packed)["problems"])
            browse[package.id] = {"sha": sha, "problems": rows}
    (out / catalog.BROWSE_FILE).write_text(json.dumps(browse, separators=(",", ":")))
    (out / MANIFEST).write_text(json.dumps({"commit": commit, "courses": entries}, indent=2) + "\n")
    # Environment-task gyms (RFC 001) go beside them, never in the manifest: no machine validates them on
    # the board, and only a board with GYMHUB_ENV_TASKS=1 publishes them (gymhub/envtasks/catalog.py).
    for package in packages.discover(gyms_dir, include_uploads=True, include_env=True):
        if package.runtime in packages.ENV_RUNTIMES:
            (out / "env").mkdir(exist_ok=True)
            (out / "env" / f"{package.id}.tar.gz").write_bytes(packages.pack(package.root))
    return [entry["id"] for entry in entries]


def _retry_failed(tried: list[dict], deploy: str) -> bool:
    """Whether to upload again a bundle whose every earlier upload failed validation: once per deploy, since
    a deploy is what follows a fix (newer grader code, or newer workers), never at every instance start."""
    return bool(deploy) and all(doc.get("status") == "failed" for doc in tried) \
        and deploy not in {doc.get("deploy") for doc in tried}


def hosted_needs_seed(store: Store, gym_id: str, sha: str, admins: set[str], deploy: str = "",
                      *, published: dict[str, str] | None = None) -> str | None:
    """Why a hosted board should upload the repository's bundle `sha` of this course, or None.
    `deploy`: this board's revision (K_REVISION on Cloud Run); a failed upload is tried again once per deploy."""
    if published is not None and published.get(gym_id) == sha:
        return None
    live = store.get("gyms", gym_id)
    if live is not None and gymversions.is_bundle_gym(live) and live.get("bundle", {}).get("sha") == sha:
        if published is not None:
            published[gym_id] = sha
        return None
    # Most courses already match. Only a prospective upload needs the ownership
    # checks, and only attempts at these exact bytes affect the retry decision.
    if store.get("gym_tombstones", gym_id) is not None:
        return None  # deleted on this board: stays deleted
    if store.get("gym_sources", gym_id) is not None:
        return None  # publishes from its own GitHub connection
    tried = [doc for _, doc in store.where_all("gym_versions", {"gym": gym_id, "sha": sha})]
    if tried and not _retry_failed(tried, deploy):
        return None  # uploaded already (validating, published, or failed under this deploy)
    again = " (it failed validation before; this deploy tries again)" if tried else ""
    if live is None:
        return "not on this board yet" + again
    if not gymversions.is_bundle_gym(live):
        # The machine's version stays live until this one passes validation.
        return "the board ships it from the repository now, instead of a machine's local files" + again
    version = _live_version(store, gym_id, live) or {}
    if version.get("source") in {"editor", "github"}:
        return None  # changed on the board since: the owner's copy now
    if version.get("source") != HOSTED_SOURCE and (live.get("owner_email") or "").lower() not in admins:
        return None  # someone else's gym of that id
    return "the repository has a newer version" + again


def _claim(store: Store, gym_id: str, sha: str) -> bool:
    """True for the one instance that uploads this bundle (others see a fresh claim of the same sha)."""
    claimed = {}

    def take(doc):
        doc = doc or {}
        if doc.get("sha") == sha and now() - doc.get("at", 0) < CLAIM_SECONDS:
            claimed["by_other"] = True
            return doc
        claimed["by_other"] = False
        return {"sha": sha, "at": now()}

    store.transact("course_seeds", gym_id, take)
    return not claimed["by_other"]


def _owner(store: Store, live: dict | None, admins: set[str]) -> tuple[str, str]:
    """Whose name the version is uploaded under: the gym's owner, else the first board admin."""
    if live and live.get("owner_uid"):
        return live["owner_uid"], live.get("owner_email") or ""
    email = sorted(admins)[0] if admins else "board"
    users = store.where("users", "email", email)
    return (users[0][0] if users else f"board:{email}"), email


def seed_bundles(store: Store, blobs, folder: Path, admins: set[str], log: Callable[[str], None] = print) -> dict[str, str]:
    """Upload each packed course in `folder` (pack_all) that this board should take. Returns id -> outcome:
    "uploaded" (a machine validates it, then it is live), "skipped" or "failed"."""
    manifest_path = Path(folder) / MANIFEST
    if not manifest_path.is_file():
        return {}
    manifest = json.loads(manifest_path.read_text())
    commit = manifest.get("commit")
    deploy = os.environ.get("K_REVISION", "")  # Cloud Run's revision: new at every deploy
    # Only a complete pass is reusable. Prefixing the store isolates staging and production.
    fingerprint = hashlib.sha256(json.dumps([deploy, manifest, sorted(admins)], sort_keys=True).encode()).hexdigest()
    prior = (store.get("settings", "seeded_courses") or {}) if deploy else {}
    if prior.get("sha") == fingerprint:
        return {entry["id"]: "skipped" for entry in manifest.get("courses", [])}
    # Staging creates several revisions per rollout. Cache only confirmed live hashes.
    # Read the marker BEFORE looking up courses: a concurrent change (including our
    # own uploads) invalidates this snapshot on the next deploy. Failed, pending and
    # owner-managed changes still go through the normal checks for each revision.
    snapshot = {"sha": fingerprint}
    if deploy and os.environ.get("GYMHUB_STORE_PREFIX") == "staging-":
        marker = (store.get("board_cache", "guest") or {}).get("rev")
        if marker:
            published = prior.get("published", {}) if prior.get("marker") == marker else {}
            snapshot.update(marker=marker, published=published)
    complete = True
    outcomes = {}
    for entry in manifest.get("courses", []):
        gym_id, sha = entry["id"], entry["sha"]
        try:
            reason = hosted_needs_seed(store, gym_id, sha, admins, deploy, published=snapshot.get("published"))
            if reason is None:
                outcomes[gym_id] = "skipped"
                continue
            if not _claim(store, gym_id, sha):
                complete = False  # another instance could fail before uploading
                outcomes[gym_id] = "skipped"
                continue
            data = (Path(folder) / entry["file"]).read_bytes()
            live = store.get("gyms", gym_id)
            uid, email = _owner(store, live, admins)
            extra = {"source": HOSTED_SOURCE, "initial_visibility": "public", "deploy": deploy}
            if commit and entry.get("source") != "markdown":
                extra["commit"] = commit
            version = gymversions.upload(store, blobs, data, uid, email, may_publish=lambda _existing, _gym: None,
                                         extra=extra, take_over=True)
            outcomes[gym_id] = "skipped" if version.get("duplicate") else "uploaded"
            if not version.get("duplicate"):
                log(f"course {gym_id} ({reason}): uploaded v{version['version']}, {version['exercises']} exercises; "
                    "a machine validates it before it goes live")
        except Exception as exc:  # noqa: BLE001 - one course failing does not stop the rest, nor the board
            log(f"could not upload course {gym_id}: {type(exc).__name__}: {exc}")
            outcomes[gym_id] = "failed"
            complete = False
    if deploy and complete:
        store.set("settings", "seeded_courses", snapshot)
    return outcomes


RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{path}"


def sync(paths: list[str], store: Store | None = None, blobs=None, admins: set[str] | None = None,
         ref: str = "", repo: str = "", log: Callable[[str], None] = print) -> dict[str, str]:
    """Upload these Gym Markdown courses to the board's store now, without a deploy: the fast path for a merge
    that only changes course text (deploy/gcp.sh sync-courses runs it as a Cloud Run job beside staging). With
    `ref`, each path is read from the public repository at that commit; else from disk. Machines validate the
    upload as after a deploy. Returns id -> outcome, as seed_bundles."""
    import urllib.request

    from gymhub.blobs import open_blobs
    from gymhub.board.auth import admin_emails
    from gymhub.store import open_store

    with tempfile.TemporaryDirectory(prefix="course-sync-") as tmp:
        out = Path(tmp)
        entries = []
        for path in paths:
            if not re.fullmatch(r"gymhub/curricula/[a-z0-9][a-z0-9_-]*\.gym\.md", path):
                raise ValueError(f"not a course of gymhub/curricula: {path}")
            source = out / "src" / Path(path).name
            source.parent.mkdir(exist_ok=True)
            if ref:
                if not re.fullmatch(r"[0-9a-f]{40}", ref) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
                    raise ValueError("ref must be a full commit sha and repo owner/name")
                with urllib.request.urlopen(RAW.format(repo=repo, ref=ref, path=path), timeout=30) as response:
                    source.write_bytes(response.read())
            else:
                source.write_bytes(Path(path).read_bytes())
            course = MarkdownCourse(source)
            data = _pack(course)
            (out / f"{course.id}.tar.gz").write_bytes(data)
            entries.append({"id": course.id, "sha": packages.bundle_hash(data), "file": f"{course.id}.tar.gz",
                            "source": "markdown"})
        (out / MANIFEST).write_text(json.dumps({"commit": None, "courses": entries}))
        store = store if store is not None else open_store()
        outcomes = seed_bundles(store, blobs if blobs is not None else open_blobs(), out,
                                admins if admins is not None else admin_emails(), log=log)
        if "uploaded" in outcomes.values():
            store.set("settings", "activity", {"at": time.time()})  # admins' machines poll fast to validate them
        return outcomes


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m gymhub.courses", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    pack = sub.add_parser("pack", help="pack every gym into DIR for a board image (deploy/gcp.sh)")
    pack.add_argument("out", type=Path)
    pack.add_argument("--gyms", type=Path, default=packages.GYMS)
    sync_cmd = sub.add_parser("sync", help="upload these gymhub/curricula courses to GYMHUB_STORE now (no deploy)")
    sync_cmd.add_argument("paths", nargs="+")
    sync_cmd.add_argument("--ref", default="", help="read each path from the public repository at this commit")
    sync_cmd.add_argument("--repo", default="ykirpichev/gymhub")
    args = parser.parse_args(argv)
    if args.command == "sync":
        outcomes = sync(args.paths, ref=args.ref, repo=args.repo)
        print("courses: " + ", ".join(f"{gym} {outcome}" for gym, outcome in sorted(outcomes.items())))
        return 1 if "failed" in outcomes.values() else 0
    commit = None
    lock = Path(__file__).resolve().parents[1] / "gyms.lock"
    if lock.is_file():
        pinned = json.loads(lock.read_text())
        commit = {"repo": pinned.get("repo"), "sha": pinned.get("ref")}
    ids = pack_all(args.out, args.gyms, commit=commit or None)
    print(f"packed {len(ids)} gyms into {args.out}: {', '.join(ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
