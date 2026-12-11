"""Bounded, deterministic source preparation for the SWE-bench CI experiment.

Input is a trusted, shallow public checkout, never a participant repository. No
repository code, hooks, filters, or tests run. Only the exact base object closure
and tracked files enter the solver bundle. Dataset access belongs to another job.
"""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
import threading
import time
import zlib

from .native_docker import _Drain

MAX_FILES = 4096
MAX_OBJECTS = 8192
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_BUNDLE_BYTES = 128 * 1024 * 1024
GIT_CONFIG = b"[core]\n\trepositoryformatversion = 0\n\tbare = false\n\tfilemode = true\n\tautocrlf = false\n\tlogallrefupdates = false\n[log]\n\tshowRoot = false\n"
COMMIT = re.compile(r"[0-9a-f]{40}\Z")


class SourceError(ValueError):
    """Public source preparation failed; raw Git output is deliberately withheld."""


def _git(repository: Path, *args: str, limit: int = 1024 * 1024) -> bytes:
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
           "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"}
    stop = threading.Event()
    gitdir = repository / ".git" if (repository / ".git").is_dir() else repository
    proc = subprocess.Popen(["git", "-C", str(repository), "--git-dir=" + str(gitdir),
                             "--work-tree=" + str(repository), "-c", "protocol.allow=never",
                             "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args], env=env,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    readers = [_Drain(proc.stdout, limit, stop.set), _Drain(proc.stderr, 65536, stop.set)]
    for reader in readers:
        reader.start()
    deadline = time.monotonic() + 30
    try:
        while proc.poll() is None:
            if time.monotonic() >= deadline or stop.wait(0.01):
                proc.kill()
                raise SourceError("source Git operation exceeded its bound")
        for reader in readers:
            reader.join(2)
        if proc.returncode or any(r.is_alive() or r.read_failed or r.overflow for r in readers):
            raise SourceError("source Git operation failed")
        return bytes(readers[0].data)
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)
        for reader in readers:
            reader.join(2)
        proc.stdout.close()
        proc.stderr.close()


def _path(raw: bytes) -> str:
    try:
        path = raw.decode("utf-8")
    except UnicodeError:
        raise SourceError("unsupported source path") from None
    parts = path.split("/")
    if (not path or len(raw) > 4095 or any(p in ("", ".", "..") or p.lower() == ".git" for p in parts)
            or "\\" in path or not path.isprintable() or path != path.strip()):
        raise SourceError("unsupported source path")
    return path


TEST_COMPONENTS = {"tests", "testing", "benchmarks", "rubi_tests", "test-examples"}
TEST_FILES = {"sympy/utilities/" + name + ".py" for name in (
    "runtests", "pytest", "randtest", "tmpfiles", "benchmarking", "quality_unicode")} | {
    "sympy/combinatorics/testutil.py", "sympy/integrals/rubi/parsetools/generate_tests.py"}


def allowed_paths(entries: list[tuple[str, str, str]]) -> list[str]:
    """Public SymPy policy; independent of the reference patch and held-out tests."""
    return sorted(path for path, mode, _ in entries
                  if mode == "100644" and path.startswith("sympy/") and path.endswith(".py")
                  and not TEST_COMPONENTS.intersection(PurePosixPath(path).parts)
                  and path not in TEST_FILES
                  and PurePosixPath(path).name != "conftest.py")


class _BoundedWriter:
    def __init__(self, stream):
        self.stream = stream

    def write(self, data):
        if self.stream.tell() + len(data) > MAX_BUNDLE_BYTES:
            raise SourceError("source bundle capacity exceeded")
        return self.stream.write(data)

    def tell(self):
        return self.stream.tell()


def prepare(repository: Path, base: str, destination: Path, *, license_sha256: str) -> dict:
    """Write source.tar plus a pristine local repository into a new directory.

    Refuse extra objects, non-shallow history, symlinks/submodules, and oversize
    source data before exporting it. The caller bounds this trusted preparation
    process and its filesystem independently; see the execution CI workflow.
    """
    repository, destination = Path(repository).resolve(), Path(destination)
    if not COMMIT.fullmatch(base) or not re.fullmatch(r"[0-9a-f]{64}", license_sha256):
        raise SourceError("invalid public source pin")
    if destination.exists():
        raise SourceError("source destination must be new")
    common = Path(_git(repository, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    shallow = common / "shallow"
    if not shallow.is_file() or shallow.read_bytes() != (base + "\n").encode():
        raise SourceError("source must contain only the shallow base")
    if (common / "info/grafts").exists():
        raise SourceError("source grafts are unsupported")
    if (common / "objects/info/alternates").exists():
        raise SourceError("source alternates are unsupported")
    if _git(repository, "rev-parse", "--verify", base + "^{commit}").decode().strip() != base:
        raise SourceError("source base mismatch")
    closure = set(_git(repository, "rev-list", "--objects", "--no-object-names", base).decode().splitlines())
    inventory = _git(repository, "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)").decode().splitlines()
    objects = {}
    total = 0
    for line in inventory:
        oid, kind, length = line.split()
        size = int(length)
        if not COMMIT.fullmatch(oid) or kind not in {"commit", "tree", "blob"} or not 0 <= size <= MAX_FILE_BYTES:
            raise SourceError("unsupported source object")
        total += size
        if len(objects) >= MAX_OBJECTS or total > MAX_SOURCE_BYTES:
            raise SourceError("source object capacity exceeded")
        objects[oid] = (kind, size)
    if set(objects) != closure:
        raise SourceError("source contains objects outside the base closure")
    entries = []
    for raw in _git(repository, "ls-tree", "-rz", base).split(b"\0"):
        if not raw:
            continue
        header, raw_path = raw.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob" or oid not in objects:
            raise SourceError("only regular source files are supported")
        entries.append((_path(raw_path), mode, oid))
        if len(entries) > MAX_FILES:
            raise SourceError("source file capacity exceeded")
    if sum(objects[oid][1] for _, _, oid in entries) > MAX_SOURCE_BYTES:
        raise SourceError("expanded source capacity exceeded")
    license_oid = next((oid for path, _, oid in entries if path == "LICENSE"), None)
    if license_oid is None or hashlib.sha256(_git(repository, "cat-file", "blob", license_oid, limit=MAX_FILE_BYTES)).hexdigest() != license_sha256:
        raise SourceError("source license mismatch")
    destination.mkdir(mode=0o700, parents=False)
    tree = destination / "repo"
    try:
        metadata = tree / ".git"
        (metadata / "objects").mkdir(parents=True)
        for name in ("refs/heads", "refs/tags", "objects/info", "objects/pack"):
            (metadata / name).mkdir(parents=True, exist_ok=True)
        (metadata / "HEAD").write_text(base + "\n")
        (metadata / "shallow").write_text(base + "\n")
        (metadata / "config").write_bytes(GIT_CONFIG)
        for oid, (kind, size) in sorted(objects.items()):
            data = _git(repository, "cat-file", kind, oid, limit=size)
            raw = f"{kind} {size}\0".encode() + data
            if len(data) != size or hashlib.sha1(raw).hexdigest() != oid:
                raise SourceError("source object integrity failure")
            target = metadata / "objects" / oid[:2] / oid[2:]
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(zlib.compress(raw))
        for path, mode, oid in entries:
            target = tree / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(_git(repository, "cat-file", "blob", oid, limit=objects[oid][1]))
            target.chmod(0o755 if mode == "100755" else 0o644)
        _git(tree, "read-tree", base)
        if _git(tree, "status", "--porcelain", "--untracked-files=all"):
            raise SourceError("exported source is not pristine")
        # read-tree's stat-free index is deterministic; Git status refreshes its
        # timestamps, so rebuild it before writing the deterministic tar.
        (metadata / "index").unlink()
        _git(tree, "read-tree", base)
        bundle = destination / "source.tar"
        size = 0
        executable = {path for path, mode, _ in entries if mode == "100755"}
        with bundle.open("wb") as output, tarfile.open(fileobj=_BoundedWriter(output), mode="w", format=tarfile.PAX_FORMAT) as archive:
            for path in sorted(tree.rglob("*")):
                if path.is_dir():
                    info = tarfile.TarInfo(path.relative_to(tree).as_posix())
                    info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, 0
                    archive.addfile(info)
                    continue
                data = path.read_bytes()
                size += 512 + ((len(data) + 511) // 512) * 512
                if size + 10240 > MAX_BUNDLE_BYTES:
                    raise SourceError("source bundle capacity exceeded")
                info = tarfile.TarInfo(path.relative_to(tree).as_posix())
                info.size, info.mode, info.mtime = len(data), (0o755 if path.relative_to(tree).as_posix() in executable else 0o644), 0
                archive.addfile(info, io.BytesIO(data))
        allowed = allowed_paths(entries)
        policy = ("\n".join(allowed) + "\n").encode()
        (destination / "allowed-paths.txt").write_bytes(policy)
        digest = hashlib.sha256()
        with bundle.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        return {"base": base, "tree": _git(tree, "rev-parse", base + "^{tree}").decode().strip(),
                "files": len(entries), "objects": len(objects), "source_bytes": total,
                "tracked_bytes": sum(objects[oid][1] for _, _, oid in entries),
                "bundle_bytes": bundle.stat().st_size,
                "bundle_sha256": digest.hexdigest(),
                "allowed_paths": len(allowed), "allowed_paths_sha256": hashlib.sha256(policy).hexdigest(),
                "git_version": _git(repository, "--version").decode().strip(), "zlib_version": zlib.ZLIB_RUNTIME_VERSION}
    except BaseException:
        shutil.rmtree(destination)
        raise
