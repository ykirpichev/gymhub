"""The private grader slice of profile `native-cpu-functional@2` (native-verifier-isolation.md, amendment).

    snapshot(gym_dir, slug, params, key, workdir, dependencies=())   -> Slice, read once from the pinned gym
    Slice.check()                                                     before every operation: exact tree,
                                                                      no links, read-only, re-hashed
    Slice.remove()
    private_dir(parent, prefix) / remove_tree(path)                   owned private directories

The file list is fixed here, never read from task data: gym.json, problems/<slug>/problem.py, the reviewed
per-exercise dependency files (bare `name.py` beside problem.py, frozen in the configuration; empty for the
pinned Bellman-Ford exemplar), role.json (profile, slug, caller-frozen params; never the root or a
configuration digest) and case_set.key. Ceilings: 32 regular files, 1 MiB in total, relative paths of at
most 255 bytes and 4 components. Source files are opened one path component at a time without following
symlinks (the gym directory's own last component included), must have one link, and are read with a byte
bound; the host never imports or executes them. The slice digest (frames.slice_digest) covers every file,
the key and role.json included.

Layout on the host: `<workdir>/slice-<id>/` (0700, owned by this process) holds `grader/` (directories 0555,
files 0444), the only directory a verifier container mounts. Other host users cannot reach the key or the
grader files through the private parent, whatever the caller's workdir mode. A failed snapshot removes
everything it created. Removal never follows a link: a link found in the tree is unlinked, never chmodded
or entered, and nothing outside the owned directory is touched; a tree that cannot be removed raises
OSError and is left in place for the caller to retain.

This is local, non-authoritative staging: the checks cannot interrupt an uninterruptible filesystem
operation and do not survive a supervisor crash.
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import uuid
from pathlib import Path

from .native_sandbox import frames

MAX_FILES = 32
MAX_TOTAL_BYTES = 1 << 20
MAX_PATH_BYTES = 255
MAX_PARTS = 4
DEPENDENCY = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\.py\Z")
UNSAFE_PATH = re.compile(r"[,=\s\"']")  # what a --mount source cannot carry literally
GRADER = "grader"
MAX_REMOVE_ENTRIES = 4096  # removal of a (possibly tampered) owned tree is bounded too
MAX_REMOVE_DEPTH = 8
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_DIRECTORY = getattr(os, "O_DIRECTORY", 0)


class SliceError(RuntimeError):
    """The slice or its source is not exactly what the profile allows."""


def layout(slug: str, dependencies=()) -> list[str]:
    """The slice's relative file paths, fixed by profile code."""
    if type(slug) is not str or not frames.SLUG.match(slug):
        raise SliceError("bad exercise slug")
    deps = list(dependencies)
    if (any(type(d) is not str or not DEPENDENCY.match(d) or d == "problem.py" for d in deps)
            or len(set(deps)) != len(deps)):
        raise SliceError("bad dependency allowlist")
    paths = ["case_set.key", "gym.json", "role.json", f"problems/{slug}/problem.py",
             *(f"problems/{slug}/{d}" for d in deps)]
    if len(paths) > MAX_FILES:
        raise SliceError("too many slice files")
    for path in paths:
        if len(path.encode()) > MAX_PATH_BYTES or len(path.split("/")) > MAX_PARTS:
            raise SliceError("slice path over its ceiling")
    return sorted(paths)


# --- owned private directories ------------------------------------------------------------------------

def private_dir(parent: Path | str, prefix: str) -> Path:
    """A fresh 0700 directory `<parent>/<prefix>-<id>` created by this process (never an existing one)."""
    directory = Path(parent).resolve() / f"{prefix}-{uuid.uuid4().hex}"
    if UNSAFE_PATH.search(str(directory)):
        raise SliceError("staging path cannot be mounted literally")
    os.mkdir(directory, 0o700)
    try:
        os.chmod(directory, 0o700)  # whatever the umask
    except BaseException:
        os.rmdir(directory)
        raise
    return directory


def remove_tree(path: Path | str) -> None:
    """Remove an owned directory tree without following any link. A symlink in the tree (or in place of
    the tree) is unlinked; directories are opened with O_NOFOLLOW relative to their parent's descriptor
    and made writable only through that descriptor. OSError when the tree cannot be removed within
    MAX_REMOVE_ENTRIES / MAX_REMOVE_DEPTH or at all; whatever remains is left for the caller."""
    path = Path(path)
    try:
        parent = os.open(path.parent, os.O_RDONLY | _DIRECTORY)
    except FileNotFoundError:
        return  # The owned tree is already absent, including its parent.
    try:
        try:
            info = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return
        if not stat.S_ISDIR(info.st_mode):
            os.unlink(path.name, dir_fd=parent)  # a link (or file) put in its place: only the entry goes
            return
        fd = os.open(path.name, os.O_RDONLY | _DIRECTORY | _NOFOLLOW, dir_fd=parent)
        try:
            _clear(fd, 0, [MAX_REMOVE_ENTRIES])
        finally:
            os.close(fd)
        os.rmdir(path.name, dir_fd=parent)
    finally:
        os.close(parent)


def _clear(fd: int, depth: int, budget: list[int]) -> None:
    os.fchmod(fd, 0o700)
    for name in os.listdir(fd):
        budget[0] -= 1
        if budget[0] < 0:
            raise OSError("owned tree over its removal bound")
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if stat.S_ISDIR(info.st_mode):
            if depth >= MAX_REMOVE_DEPTH:
                raise OSError("owned tree over its removal depth")
            sub = os.open(name, os.O_RDONLY | _DIRECTORY | _NOFOLLOW, dir_fd=fd)
            try:
                _clear(sub, depth + 1, budget)
            finally:
                os.close(sub)
            os.rmdir(name, dir_fd=fd)
        else:
            os.unlink(name, dir_fd=fd)


# --- reading the source and checking the staged tree ----------------------------------------------------

def _open_path(root: Path, relative: str) -> tuple[list[int], int]:
    """Descriptors for every component of `root/relative`, none followed through a link."""
    fds = [os.open(root, os.O_RDONLY | _DIRECTORY | _NOFOLLOW)]
    try:
        parts = relative.split("/")
        for part in parts[:-1]:
            fds.append(os.open(part, os.O_RDONLY | _DIRECTORY | _NOFOLLOW, dir_fd=fds[-1]))
        return fds, os.open(parts[-1], os.O_RDONLY | _NOFOLLOW, dir_fd=fds[-1])
    except BaseException:
        for fd in reversed(fds):
            os.close(fd)
        raise


def _read_source(root: Path, relative: str, limit: int) -> bytes:
    """One regular, singly linked file under `root`, every component opened without following symlinks,
    at most `limit` bytes."""
    try:
        fds, fd = _open_path(root, relative)
    except OSError:
        raise SliceError(f"{relative} cannot be read without following a link") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise SliceError(f"{relative} is not a singly linked regular file")
        return _bounded(fd, limit, relative)
    except OSError:
        raise SliceError(f"{relative} unreadable") from None
    finally:
        os.close(fd)
        for parent in reversed(fds):
            os.close(parent)


def _bounded(fd: int, limit: int, name: str) -> bytes:
    chunks, total = [], 0
    while chunk := os.read(fd, 65536):
        total += len(chunk)
        if total > limit:
            raise SliceError(f"{name} over the slice's byte ceiling")
        chunks.append(chunk)
    return b"".join(chunks)


class Slice:
    """A staged slice: `owner` (0700, private) holds `dir` (the grader tree, mounted read-only)."""

    def __init__(self, owner: Path, files: dict[str, tuple[str, int]]):
        self.owner, self.dir, self.files = owner, owner / GRADER, dict(files)
        self.digest = "sha256:" + frames.slice_digest(self.files)
        self.bytes = sum(size for _, size in self.files.values())

    def _directories(self) -> set[str]:
        out = {""}
        for path in self.files:
            parts = path.split("/")
            out.update("/".join(parts[:i]) for i in range(1, len(parts)))
        return out

    def check(self) -> None:
        """Exactly the staged tree, walked by descriptor without following links: no symlinks, hard
        links, extra or missing entries; read-only; every file re-hashed with a byte bound."""
        directories, seen, budget = self._directories(), set(), [MAX_FILES + len(self._directories())]
        try:
            owner = os.open(self.owner, os.O_RDONLY | _DIRECTORY | _NOFOLLOW)
            try:
                info = os.fstat(owner)
                if stat.S_IMODE(info.st_mode) != 0o700 or os.listdir(owner) != [GRADER]:
                    raise SliceError("slice owner directory changed")
                fd = os.open(GRADER, os.O_RDONLY | _DIRECTORY | _NOFOLLOW, dir_fd=owner)
                try:
                    self._walk(fd, "", directories, seen, budget)
                finally:
                    os.close(fd)
            finally:
                os.close(owner)
        except OSError:
            raise SliceError("slice unreadable") from None
        if seen != set(self.files):
            raise SliceError("slice file missing")

    def _walk(self, fd: int, relative: str, directories: set, seen: set, budget: list[int]) -> None:
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o222:
            raise SliceError("slice directory changed")
        for name in os.listdir(fd):
            budget[0] -= 1
            if budget[0] < 0:
                raise SliceError("too many slice entries")
            path = f"{relative}/{name}" if relative else name
            entry = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(entry.st_mode) and path in directories:
                sub = os.open(name, os.O_RDONLY | _DIRECTORY | _NOFOLLOW, dir_fd=fd)
                try:
                    self._walk(sub, path, directories, seen, budget)
                finally:
                    os.close(sub)
                continue
            expected = self.files.get(path)
            if expected is None or not stat.S_ISREG(entry.st_mode):
                raise SliceError("slice entry changed")
            file_fd = os.open(name, os.O_RDONLY | _NOFOLLOW, dir_fd=fd)
            try:
                opened = os.fstat(file_fd)
                if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or opened.st_mode & 0o222
                        or opened.st_size != expected[1]):
                    raise SliceError("slice entry changed")
                data = _bounded(file_fd, expected[1], path)
            finally:
                os.close(file_fd)
            if hashlib.sha256(data).hexdigest() != expected[0]:
                raise SliceError("slice file changed")
            seen.add(path)

    def remove(self) -> None:
        """Remove the owned tree without following links; OSError (the tree left in place) otherwise."""
        remove_tree(self.owner)


def snapshot(gym_dir: Path | str, slug: str, params, key: bytes, workdir: Path | str,
             dependencies=()) -> Slice:
    """Read the pinned exercise's slice files once and stage them with role.json and the key. All or
    nothing: a failure removes whatever was created."""
    if type(key) is not bytes or len(key) != frames.KEY_BYTES:
        raise SliceError("the case-set key is 32 bytes")
    try:
        role = frames.role_document(slug, params)
    except frames.FrameError as exc:
        raise SliceError(str(exc)) from None
    paths = layout(slug, dependencies)
    contents, total = {"case_set.key": key, "role.json": role}, len(key) + len(role)
    for path in paths:
        if path in contents:
            continue
        data = _read_source(Path(gym_dir), path, MAX_TOTAL_BYTES - total)
        contents[path] = data
        total += len(data)
    owner = private_dir(workdir, "slice")
    try:
        directory = owner / GRADER
        os.mkdir(directory, 0o700)
        for path in paths:
            parent = directory.joinpath(*path.split("/")[:-1])
            os.makedirs(parent, 0o700, exist_ok=True)
            fd = os.open(directory / path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o600)
            try:
                view = memoryview(contents[path])
                while view:
                    view = view[os.write(fd, view):]
                os.fsync(fd)
                os.fchmod(fd, 0o444)
            finally:
                os.close(fd)
        staged = Slice(owner, {path: (hashlib.sha256(data).hexdigest(), len(data)) for path, data in contents.items()})
        for relative in sorted(staged._directories(), key=len, reverse=True):
            os.chmod(directory / relative if relative else directory, 0o555)
        staged.check()
        return staged
    except BaseException:
        remove_tree(owner)
        raise
