"""Private, bounded input preparation for the official-task CI experiment.

Network downloads and image pulls precede candidate execution. Public-source
preparation is a separate job; this module must never write into its artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import subprocess
import sys
import tarfile
import threading
import time
import uuid

from . import native_docker as nd

ENV_BYTES = 2 * 1024**3
ENV_MEMBERS = 200_000
ENV_EXPANDED_BYTES = 1536 * 1024**2


class PreparationError(ValueError):
    pass


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            value.update(chunk)
    return value.hexdigest()


DOWNLOAD_PROGRAM = r'''
import os, sys, urllib.request
fd, url, cap = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
with os.fdopen(fd, 'wb') as output, urllib.request.urlopen(url, timeout=15) as response:
    total = 0
    while chunk := response.read1(65536):
        total += len(chunk)
        if total > cap:
            raise SystemExit(2)
        output.write(chunk)
'''


def _download_process(url: str, fd: int, cap: int) -> None:
    # A separate trusted downloader gives the parent a real absolute deadline,
    # including redirects and slow-drip socket reads. It never sees task code.
    proc = subprocess.Popen([sys.executable, "-I", "-c", DOWNLOAD_PROGRAM, str(fd), url, str(cap)],
                            pass_fds=(fd,), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if proc.wait(timeout=120):
            raise PreparationError("dataset download failed or exceeded its bound")
    except subprocess.TimeoutExpired:
        proc.kill()
        raise PreparationError("dataset download exceeded its deadline") from None
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)


def download_dataset(manifest: dict, destination: Path) -> None:
    """The manifest is reviewed repository data, never supplied by a participant."""
    pin = manifest["dataset"]
    url = f"https://huggingface.co/datasets/{pin['repository']}/resolve/{pin['revision']}/{pin['path']}"
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        _download_process(url, fd, pin["bytes"])
        if destination.stat().st_size != pin["bytes"] or digest(destination) != pin["sha256"]:
            raise PreparationError("dataset pin mismatch")
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    finally:
        os.close(fd)

def load_private_row(manifest: dict, dataset: Path) -> dict:
    """Return verifier-only data after byte-level provenance and task pin checks."""
    pin = manifest["dataset"]
    if dataset.stat().st_size != pin["bytes"] or digest(dataset) != pin["sha256"]:
        raise PreparationError("dataset pin mismatch")
    import pyarrow.parquet as pq
    instance = manifest["instances"][0]
    matches = [row for row in pq.read_table(dataset).to_pylist() if row["instance_id"] == instance["instance_id"]]
    if len(matches) != 1:
        raise PreparationError("dataset instance is not unique")
    row = matches[0]
    for key, expected in (("repo", instance["repository"]), ("base_commit", instance["base_commit"]),
                          ("environment_setup_commit", instance["environment_setup_commit"]),
                          ("version", instance["version"]),
                          ("image", instance["image"]["repository"] + ":" + instance["image"]["dataset_tag"])):
        if row.get(key) != expected:
            raise PreparationError("dataset instance pin mismatch")
    if row.get("image_assets") not in (None, "", "{}", {}, []):
        raise PreparationError("external image assets are unsupported")
    for key in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        value = row[key]
        if isinstance(value, str):
            value = json.loads(value)
        if type(value) is not list or any(type(item) is not str for item in value):
            raise PreparationError("official test identifiers are malformed")
        row[key] = value
    counts = instance["verifier_test_counts"]
    if len(row["FAIL_TO_PASS"]) != counts["target"] or len(row["PASS_TO_PASS"]) != counts["baseline"]:
        raise PreparationError("official test counts mismatch")
    if any(type(row[key]) is not str or len(row[key].encode()) > 1024**2 for key in ("patch", "test_patch", "eval_script")):
        raise PreparationError("private input exceeds its bound")
    return row


def check_harness(manifest: dict, root: Path) -> None:
    from .swebench_source import _git
    if (_git(root, "rev-parse", "HEAD").decode().strip() != manifest["harness"]["revision"]
            or _git(root, "status", "--porcelain", "--untracked-files=all")):
        raise PreparationError("upstream harness checkout pin mismatch")
    for name, expected in manifest["harness"]["files"].items():
        if digest(root / name) != expected:
            raise PreparationError("upstream harness file pin mismatch")


def check_environment_archive(path: Path) -> dict:
    """Docker cp's testbed/ archive: reject escapes and unsupported entry types.

    This runs after a byte-bounded export onto a fixed-capacity filesystem, and
    before extraction in any container. Symlinks may refer only within the env.
    """
    if path.stat().st_size > ENV_BYTES:
        raise PreparationError("environment archive exceeds its bound")
    members = size = 0
    seen, links, targets = set(), set(), set()
    with tarfile.open(path, "r|") as archive:
        for member in archive:
            members += 1
            name = member.name.rstrip("/")
            parts = name.split("/")
            if (members > ENV_MEMBERS or name in seen or not parts or parts[0] != "testbed"
                    or any(p in ("", ".", "..") for p in parts) or "\\" in name
                    or not name.isprintable() or not (member.isfile() or member.isdir() or member.issym())):
                raise PreparationError("unsupported environment archive entry")
            if name == "testbed" and not member.isdir():
                raise PreparationError("environment root must be a directory")
            if member.mode & 0o6000:
                raise PreparationError("environment privileged modes are unsupported")
            seen.add(name)
            if member.size < 0 or member.size > ENV_EXPANDED_BYTES:
                raise PreparationError("environment archive member exceeds its bound")
            size += member.size
            if size > ENV_EXPANDED_BYTES:
                raise PreparationError("environment does not fit its tmpfs")
            if member.issym():
                links.add(name)
                target = member.linkname
                if target.startswith("/opt/miniconda3/envs/testbed/"):
                    target = "testbed/" + target.removeprefix("/opt/miniconda3/envs/testbed/")
                elif target.startswith("/"):
                    raise PreparationError("environment symlink escapes its root")
                else:
                    target = posixpath.join(posixpath.dirname(name), target)
                target = posixpath.normpath(target)
                targets.add(target)
                if not target.startswith("testbed/") or "\\" in target:
                    raise PreparationError("environment symlink escapes its root")
    for name in seen | targets:
        parts = name.split("/")
        if any("/".join(parts[:i]) in links for i in range(1, len(parts))):
            raise PreparationError("environment archive traverses a symlink ancestor")
    if not members or "testbed/bin/python" not in seen:
        raise PreparationError("environment archive has no interpreter")
    return {"bytes": path.stat().st_size, "members": members, "expanded_bytes": size, "sha256": digest(path)}


class _FileDrain(threading.Thread):
    def __init__(self, stream, output: Path, limit: int, stop: threading.Event):
        super().__init__(daemon=True)
        self.stream, self.output, self.limit, self.stop = stream, output, limit, stop
        self.total = 0
        self.failed = False
        self.created = False

    def run(self):
        try:
            with self.output.open("xb") as output:
                self.created = True
                while chunk := os.read(self.stream.fileno(), 65536):
                    self.total += len(chunk)
                    if self.total > self.limit:
                        self.stop.set()
                        continue
                    output.write(chunk)
        except (OSError, ValueError):
            self.failed = True
            self.stop.set()


def export_environment(image: str, destination: Path, journal) -> dict:
    """Export from an acknowledged container that is never started; always remove it."""
    if os.path.lexists(destination):
        raise PreparationError("environment destination must be new")
    writer = None
    if not nd.IMAGE_ID.fullmatch(image):
        raise PreparationError("a pinned local image ID is required")
    inspected = nd._docker("image", "inspect", image, "--format", "{{json .}}")
    if inspected.returncode:
        raise PreparationError("pinned image is unavailable")
    metadata = json.loads(inspected.stdout)
    if metadata.get("Id") != image or metadata.get("Config", {}).get("Volumes"):
        raise PreparationError("image identity or volume configuration is unsupported")
    life = nd._Lifecycle(journal, management_sec=60)
    life._begin(600)
    name = "gymhub-swe-export-" + uuid.uuid4().hex
    run = nd._Run()
    journal("planned", name)
    container = life._create_from(name, ["docker", "create", "--name", name, "--label", "gymhub.swebench=export",
        "--user", "10001:10001", "--read-only", "--network", "none", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "--cpus", "1", "--memory", "128m", "--memory-swap", "128m",
        "--pids-limit", "16", "--log-driver", "none", "--pull", "never", "--entrypoint", "/bin/true", image])
    try:
        journal("created", name)
        stop = threading.Event()
        proc = subprocess.Popen(["docker", "cp", container + ":/opt/miniconda3/envs/testbed", "-"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        writer = _FileDrain(proc.stdout, destination, ENV_BYTES, stop)
        error = nd._Drain(proc.stderr, 65536, stop.set)
        writer.start(); error.start()
        deadline = time.monotonic() + 600
        try:
            while proc.poll() is None:
                if stop.wait(.05) or time.monotonic() >= deadline:
                    proc.kill()
                    raise PreparationError("environment export exceeded its bound")
            writer.join(5); error.join(5)
            if proc.returncode or writer.failed or writer.total > ENV_BYTES or writer.is_alive() or error.is_alive() or error.overflow or error.read_failed:
                raise PreparationError("environment export failed")
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
            writer.join(5); error.join(5)
            proc.stdout.close(); proc.stderr.close()
        return check_environment_archive(destination)
    except BaseException:
        if writer is not None and writer.created:
            destination.unlink(missing_ok=True)
        raise
    finally:
        life._remove(name, container, run)
