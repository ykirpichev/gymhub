"""Deterministic, bounded workspace snapshots.

A snapshot is a tar of the workspace with sorted names, zeroed times and owners, and only regular
files, directories and symlinks that stay inside the workspace. The same files always give the same
bytes, so the sha256 is the snapshot's identity (Submission.snapshot) and a retried submit is
recognized. Extraction refuses anything that would leave the target folder.

Symlinks are checked as a graph, not one by one: a link target is resolved through the archive's
other links component by component (as the kernel would after extraction) before any ".." is applied,
so a chain such as `d/up -> ..` plus `f -> d/up/../x` cannot climb out. Members stored beneath a
symlink (or beneath a file) and two members with the same name are refused, so extraction never
writes through a link and the archive's order cannot decide which of two entries wins. Links that stay
inside the workspace are kept, including chains and dangling ones (`lib64 -> lib`, `node_modules/.bin/x
-> ../x/cli.js`).

The checks are bounded: names and link targets may not contain NUL and are limited to MAX_PATH_BYTES
and MAX_PATH_DEPTH before anything is split; one resolution follows at most MAX_LINK_HOPS links,
counting the link itself; and every path component queued while resolving is paid for from
MAX_LINK_STEPS before it is queued.
"""

from __future__ import annotations

import hashlib
import io
import posixpath
import tarfile

MAX_BYTES = 64 * 1024 * 1024  # pilot default; a task may lower it
MAX_FILES = 20_000
MAX_PATH_BYTES = 4095  # conservative UTF-8 byte limit for names, targets and resolved paths
MAX_PATH_DEPTH = 256  # "/"-separated components in a member name or a resolved link path
MAX_LINK_HOPS = 40  # symlinks one resolution may follow, counting the link itself (Linux's limit is 40 too)
MAX_LINK_STEPS = 1_000_000  # path components queued while resolving every link of one snapshot


class BadSnapshot(ValueError):
    """The participant's workspace cannot be snapshotted (a user fault, not an infrastructure error)."""


def _inside(name: str) -> bool:
    norm = posixpath.normpath(name)
    return not (norm.startswith("/") or norm == ".." or norm.startswith("../"))


def _check_raw(name: str, linkname: str, is_link: bool) -> None:
    """Checks on the member's name and link target as stored, before any normpath could drop a component:
    no NUL (no filesystem API can represent it) and bounded length and depth."""
    for label, value in (("name", name), ("link target", linkname if is_link else "")):
        if "\x00" in value:
            raise BadSnapshot(f"member {label} contains NUL: {name!r}")
        if len(value) > MAX_PATH_BYTES or len(value.encode("utf-8", "surrogateescape")) > MAX_PATH_BYTES:
            raise BadSnapshot(f"member {label} is over {MAX_PATH_BYTES} bytes: {name[:80]!r}")
        if value.count("/") >= MAX_PATH_DEPTH:
            raise BadSnapshot(f"member {label} is over {MAX_PATH_DEPTH} folders deep: {name[:80]!r}")


class _Unsafe(Exception):
    """Why one link's resolution failed (turned into a BadSnapshot naming the link)."""


def _charge(budget: list[int], path: str) -> None:
    """Pay for queueing every component of `path` before it is split, so the queue never outgrows the budget."""
    budget[0] -= path.count("/") + 1
    if budget[0] < 0:
        raise BadSnapshot("too many symlink steps to check")


def _resolve(start: list[str], linkname: str, links: dict[str, str], budget: list[int]) -> None:
    """Walk the target of a link in folder `start` the way path lookup does after extraction, following the
    archive's own links. Raises _Unsafe if the walk leaves the workspace, meets an absolute or empty target,
    follows more than MAX_LINK_HOPS links counting the first (a cycle), or grows past MAX_PATH_DEPTH or
    MAX_PATH_BYTES; BadSnapshot if the snapshot's whole step budget is spent."""
    # paths[i] is the joined path of the first i+1 resolved components, so a lookup never rejoins the stack.
    paths = []
    path_bytes = []
    for part in start:
        paths.append(paths[-1] + "/" + part if paths else part)
        path_bytes.append((path_bytes[-1] + 1 if path_bytes else 0) + len(part.encode("utf-8", "surrogateescape")))
    _charge(budget, linkname)
    pending = linkname.split("/")[::-1]  # components still to walk, next one last
    hops = 1  # the link being resolved
    while pending:
        part = pending.pop()
        if part in ("", "."):
            continue
        if part == "..":
            if not paths:
                raise _Unsafe("leaves the workspace")
            paths.pop()  # resolved components are never links, so ".." is a plain pop
            path_bytes.pop()
            continue
        path = paths[-1] + "/" + part if paths else part
        target = links.get(path)
        if target is None:  # a folder, a file or nothing (a dangling link stays inside)
            size = (path_bytes[-1] + 1 if path_bytes else 0) + len(part.encode("utf-8", "surrogateescape"))
            if len(paths) >= MAX_PATH_DEPTH or size > MAX_PATH_BYTES:
                raise _Unsafe("resolves to a path that is too deep or too long")
            paths.append(path)
            path_bytes.append(size)
            continue
        hops += 1
        if hops > MAX_LINK_HOPS:
            raise _Unsafe(f"loops or chains over {MAX_LINK_HOPS} links")
        if not target or target.startswith("/"):
            raise _Unsafe(f"leaves the workspace through {path} -> {target}")
        _charge(budget, target)
        pending.extend(target.split("/")[::-1])  # relative to the link's own folder: the current paths


def _check_tree(entries: list[tuple[str, str, str]]) -> None:
    """(name, kind "f"|"d"|"l", linkname) of every member: names already normalized, inside, and within
    MAX_PATH_BYTES / MAX_PATH_DEPTH (_check_raw)."""
    kinds: dict[str, str] = {}
    links: dict[str, str] = {}
    for name, kind, linkname in entries:
        if name in kinds:
            raise BadSnapshot(f"two members named {name!r}")
        kinds[name] = kind
        if kind == "l":
            links[name] = linkname
    # Nothing may be stored beneath a link or a file. Sorting with "/" as NUL (names never contain NUL) puts
    # every descendant of a member right after it, so one pass over neighbours finds them: O(n log n).
    keyed = sorted((name.replace("/", "\x00"), name) for name in kinds)
    for (key, name), (next_key, child) in zip(keyed, keyed[1:]):
        if kinds[name] != "d" and next_key.startswith(key + "\x00"):
            what = "a symlink" if kinds[name] == "l" else "a file"
            raise BadSnapshot(f"member stored beneath {what}: {child!r} under {name!r}")
    budget = [MAX_LINK_STEPS]
    for name, linkname in sorted(links.items()):
        if not linkname or linkname.startswith("/"):
            raise BadSnapshot(f"symlink leaves the workspace: {name} -> {linkname}")
        try:
            _resolve(name.split("/")[:-1], linkname, links, budget)
        except _Unsafe as exc:
            raise BadSnapshot(f"symlink {exc}: {name} -> {linkname}") from None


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
            _check_raw(info.name, info.linkname, info.issym())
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
    _check_tree([(info.name, _kind(info), info.linkname) for info, _data in members])
    members.sort(key=lambda item: item[0].name)
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as dst:
        for info, data in members:
            dst.addfile(info, io.BytesIO(data) if data is not None else None)
    return out.getvalue()


def digest(snapshot: bytes) -> str:
    return "sha256:" + hashlib.sha256(snapshot).hexdigest()


def _kind(info: tarfile.TarInfo) -> str:
    return "l" if info.issym() else "d" if info.isdir() else "f"


def safe_members(snapshot: bytes) -> list[tarfile.TarInfo]:
    """The members of a normalized snapshot, checked again before anyone extracts it: names must be in
    normalized form (what normalize writes), and the same symlink-graph rules apply."""
    try:
        with tarfile.open(fileobj=io.BytesIO(snapshot), mode="r:") as tar:
            members = tar.getmembers()
    except tarfile.TarError as exc:
        raise BadSnapshot(f"not a tar archive: {exc}") from None
    if len(members) > MAX_FILES:
        raise BadSnapshot(f"snapshot has over {MAX_FILES} members")
    for info in members:
        name = info.name
        _check_raw(name, info.linkname, info.issym())
        if (not name or name != posixpath.normpath(name) or name in (".", "..") or name.startswith("./")
                or not _inside(name) or not (info.isfile() or info.isdir() or info.issym())):
            raise BadSnapshot(f"unsafe member {name!r}")
        if info.issym() and (not info.linkname or info.linkname.startswith("/")):
            raise BadSnapshot(f"unsafe symlink {name!r}")
    try:
        _check_tree([(info.name, _kind(info), info.linkname) for info in members])
    except BadSnapshot as exc:
        raise BadSnapshot(f"unsafe snapshot: {exc}") from None
    return members
