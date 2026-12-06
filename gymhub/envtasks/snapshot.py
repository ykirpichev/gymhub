"""Deterministic, bounded workspace snapshots.

A snapshot is a tar of the workspace with sorted names, zeroed times and owners, and only regular
files, directories and symlinks that stay inside the workspace. The same files always give the same
bytes, so the sha256 is the snapshot's identity (Submission.snapshot) and a retried submit is
recognized. Extraction refuses anything that would leave the target folder.
"""

from __future__ import annotations

import hashlib
import io
import posixpath
import tarfile

MAX_BYTES = 64 * 1024 * 1024  # pilot default; a task may lower it
MAX_FILES = 20_000


class BadSnapshot(ValueError):
    """The participant's workspace cannot be snapshotted (a user fault, not an infrastructure error)."""


def _inside(name: str) -> bool:
    norm = posixpath.normpath(name)
    return not (norm.startswith("/") or norm == ".." or norm.startswith("../"))


def normalize(raw_tar: bytes, strip: str = "", exclude: tuple[str, ...] = ("__pycache__", ".pytest_cache")) -> bytes:
    """Re-pack a tar stream deterministically, within the limits. `strip` drops a top folder: `docker cp
    <container>:/app -` (made by the Docker daemon, not by the participant's own tar) puts everything
    under "app/"."""
    members: list[tuple[tarfile.TarInfo, bytes | None]] = []
    total = 0
    try:
        src = tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*")
    except tarfile.TarError as exc:
        raise BadSnapshot(f"not a tar archive: {exc}") from None
    with src:
        for info in src:
            name = posixpath.normpath(info.name)
            if strip and (name == strip or name.startswith(strip + "/")):
                name = posixpath.normpath(name[len(strip) + 1:] or ".")
            if name.startswith("./"):
                name = name[2:]
            if name == "." or any(part in exclude for part in name.split("/")):
                continue
            if not _inside(name):
                raise BadSnapshot(f"path leaves the workspace: {info.name!r}")
            if info.issym():
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), info.linkname))
                if info.linkname.startswith("/") or not _inside(target):
                    raise BadSnapshot(f"symlink leaves the workspace: {info.name} -> {info.linkname}")
            elif not (info.isfile() or info.isdir()):
                raise BadSnapshot(f"not a file, folder or symlink: {info.name!r}")
            data = src.extractfile(info).read() if info.isfile() else None
            total += len(data or b"")
            if total > MAX_BYTES:
                raise BadSnapshot(f"workspace is over {MAX_BYTES // (1024 * 1024)} MiB")
            if len(members) >= MAX_FILES:
                raise BadSnapshot(f"workspace has over {MAX_FILES} files")
            clean = tarfile.TarInfo(name)
            clean.type, clean.linkname = info.type, info.linkname if info.issym() else ""
            clean.mode = (0o755 if info.isdir() or info.mode & 0o111 else 0o644)
            clean.size = len(data) if data is not None else 0
            clean.mtime = clean.uid = clean.gid = 0
            clean.uname = clean.gname = ""
            members.append((clean, data))
    members.sort(key=lambda item: item[0].name)
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as dst:
        for info, data in members:
            dst.addfile(info, io.BytesIO(data) if data is not None else None)
    return out.getvalue()


def digest(snapshot: bytes) -> str:
    return "sha256:" + hashlib.sha256(snapshot).hexdigest()


def safe_members(snapshot: bytes) -> list[tarfile.TarInfo]:
    """The members of a normalized snapshot, checked again before anyone extracts it."""
    try:
        with tarfile.open(fileobj=io.BytesIO(snapshot), mode="r:") as tar:
            members = tar.getmembers()
    except tarfile.TarError as exc:
        raise BadSnapshot(f"not a tar archive: {exc}") from None
    for info in members:
        if not _inside(info.name) or not (info.isfile() or info.isdir() or info.issym()):
            raise BadSnapshot(f"unsafe member {info.name!r}")
        if info.issym():
            target = posixpath.normpath(posixpath.join(posixpath.dirname(info.name), info.linkname))
            if info.linkname.startswith("/") or not _inside(target):
                raise BadSnapshot(f"unsafe symlink {info.name!r}")
    return members
