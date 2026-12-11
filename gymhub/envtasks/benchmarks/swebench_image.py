"""Compare the image's own /testbed with the trusted solver source, without running image code.

docs/design/arena/swe-bench-execution.md, "Image comparison". The image path is exported with
`docker cp` from a container that is never started (swebench_preparation.export_path: pinned local
image ID, no declared volumes, journaled lifecycle, confirmed removal). The tar is spooled to a
bounded file on the stage filesystem BEFORE it is parsed.

    compare_image(image, repository, base, stage, work, journal)
        export, compare, then delete the spool and the metadata scratch.
    compare_archive(archive, repository, base, work)
        the comparison of an already spooled archive.

The comparison:

- A raw header pre-scan bounds members, logical bytes and metadata headers before tarfile parses
  anything.
- Worktree file contents are streamed into Git blob hashes and compared with the trusted base tree's
  path, mode and object ID. Worktree files are never written, and their names and contents are never
  returned.
- Only allowlisted Git metadata (HEAD, shallow, refs, packed-refs, objects) is written, into a fresh
  private directory on the work filesystem. The config is replaced by the exact source config. Hooks,
  index, alternates, grafts and every other file are never written. Host Git then runs read-only
  object and ref queries there through swebench_source._git.
- Read-only diagnostics describe the image's HEAD commit separately from its worktree: HEAD's
  recursive tree is compared with the trusted base (counts only), whether HEAD's only parent is the
  pinned base, and whether the image holds an authentic copy of the base commit with the base tree.
  They explain a failure; they never change `passed`.
- The result is a closed, fixed-schema dict of counts, booleans and enums (validate_comparison).
  Failures raise PreparationError with a constant reason, never raw tar or Git output.

Memory bounds (the preparation service has 1 GiB): tarfile's member cache is cleared on every
iteration, so at most the current TarInfo is retained (each bounded by the 64 KiB extended-header
cap). Retained data is the set of member names (at most MAX_TOTAL_NAME_BYTES), the trusted base map
(at most source.MAX_FILES entries), the object inventory output (at most MAX_GIT_OBJECTS * 48 bytes)
and the HEAD tree listing (at most HEAD_LISTING_BYTES); each Git output is capped by _git's limit
before it is held, and a cap hit is a constant failure.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import tarfile

from . import native_docker as nd
from . import swebench_preparation as prep
from . import swebench_source as source

SCHEMA = "gymhub-swebench-image-source@2"
ARCHIVE_NAME = "image-testbed.tar"        # on the stage filesystem
SCRATCH_NAME = "image-git"                # on the private work filesystem
ARCHIVE_BYTES = 2 * 1024**3               # spool cap (stage)
GIT_METADATA_BYTES = 512 * 1024**2        # sanitized metadata written to work
MAX_MEMBERS = 400_000
MAX_LOGICAL_BYTES = 4 * 1024**3           # sum of member sizes, checked before parsing
MAX_NAME_BYTES = 4095
MAX_TOTAL_NAME_BYTES = 64 * 1024**2
MAX_META_HEADER = 64 * 1024               # one PAX or GNU long-name header
# Extended headers before one member: at most one each of PAX `x`, GNU `L` and GNU `K`. Longer or
# repeated chains are refused before tarfile, which would otherwise recurse once per header and could
# apply repeated records in a different order than this pre-scan.
MAX_EXTENDED_CHAIN = 3
MAX_RAW_HEADERS = MAX_MEMBERS * (MAX_EXTENDED_CHAIN + 1)
MAX_PACKED_REF_LINE = 4096
MAX_GIT_OBJECTS = 4_000_000
MAX_REFS = 1_000_000
MAX_TRACKED = source.MAX_FILES
MAX_HEAD_FILES = 1_000_000
HEAD_LISTING_BYTES = 64 * 1024**2
MAX_COMMIT_BYTES = 1024**2
BLOCK = 512
ROOT = "testbed"
OID = re.compile(r"[0-9a-f]{40}\Z")
HEX2 = re.compile(r"[0-9a-f]{2}\Z")
LOOSE = re.compile(r"[0-9a-f]{38}\Z")
PACK = re.compile(r"pack-[0-9a-f]{40}\.(?:pack|idx|rev)\Z")
# A conservative subset of Git's ref-name rules (git-check-ref-format); anything else is refused.
REF_COMPONENT = re.compile(r"[A-Za-z0-9_+@-][A-Za-z0-9._+@-]{0,254}\Z")
# Metadata that can redirect Git to other object stores, repositories or worktrees.
REFUSED_METADATA = {"commondir", "gitdir", "info/grafts", "objects/info/alternates",
                    "objects/info/http-alternates"}
KEYS = ("schema", "passed", "head_is_base", "head_tree_is_base_tree", "tracked_files", "tracked_missing",
        "content_mismatch", "mode_mismatch", "untracked_files", "untracked_bytes", "archive_bytes",
        "archive_members", "git_metadata_bytes", "ignored_git_metadata", "git_objects", "nonbase_objects",
        "holds_history_beyond_base", "refs", "head_files", "head_missing_base_paths", "head_extra_paths",
        "head_content_mismatch", "head_mode_mismatch", "head_parent_is_base", "base_commit_present",
        "base_tree_matches", "head_mode_widened", "head_mode_narrowed", "head_type_mismatch",
        "worktree_mode_widened", "worktree_mode_narrowed", "worktree_head_mode_mismatch")
BOUNDS = {"tracked_files": MAX_TRACKED, "tracked_missing": MAX_TRACKED, "content_mismatch": MAX_TRACKED,
          "mode_mismatch": MAX_TRACKED, "untracked_files": MAX_MEMBERS, "untracked_bytes": MAX_LOGICAL_BYTES,
          "archive_bytes": ARCHIVE_BYTES, "archive_members": MAX_MEMBERS,
          "git_metadata_bytes": GIT_METADATA_BYTES, "ignored_git_metadata": MAX_MEMBERS,
          "git_objects": MAX_GIT_OBJECTS, "nonbase_objects": MAX_GIT_OBJECTS, "refs": MAX_REFS,
          "head_files": MAX_HEAD_FILES, "head_missing_base_paths": MAX_TRACKED, "head_extra_paths": MAX_HEAD_FILES,
          "head_content_mismatch": MAX_TRACKED, "head_mode_mismatch": MAX_TRACKED,
          "head_mode_widened": MAX_TRACKED, "head_mode_narrowed": MAX_TRACKED,
          "head_type_mismatch": MAX_TRACKED, "worktree_mode_widened": MAX_TRACKED,
          "worktree_mode_narrowed": MAX_TRACKED, "worktree_head_mode_mismatch": MAX_TRACKED}
FLAGS = ("passed", "head_is_base", "head_tree_is_base_tree", "holds_history_beyond_base", "head_parent_is_base",
         "base_commit_present")


def _fail(reason: str):
    raise prep.PreparationError(reason)


# --- trusted base ---------------------------------------------------------------------------------------------

def trusted_base(repository: Path, base: str) -> dict:
    """The base tree's {path: (mode, oid)}, its tree ID and its object closure, from the trusted source."""
    if type(base) is not str or not OID.match(base):
        _fail("image comparison base is not a full commit ID")
    try:
        if source._git(repository, "rev-parse", "--verify", base + "^{commit}").decode().strip() != base:
            _fail("trusted source base mismatch")
        tree = source._git(repository, "rev-parse", "--verify", base + "^{tree}").decode().strip()
        listing = source._git(repository, "ls-tree", "-rz", base, limit=64 * 1024**2)
        closure = set(source._git(repository, "rev-list", "--objects", "--no-object-names", base,
                                  limit=64 * 1024**2).decode().split())
    except source.SourceError:
        _fail("trusted source could not be read")
    entries = {}
    for record in listing.split(b"\0"):
        if not record:
            continue
        header, raw = record.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        try:
            path = source._path(raw)
        except source.SourceError:
            _fail("trusted source path is unsupported")
        if mode not in ("100644", "100755") or kind != "blob" or not OID.match(oid) or path in entries:
            _fail("trusted source entry is unsupported")
        entries[path] = (mode, oid)
        if len(entries) > MAX_TRACKED:
            _fail("trusted source exceeds its bound")
    if not OID.match(tree) or not entries or not all(OID.match(oid) for oid in closure):
        _fail("trusted source is unsupported")
    return {"entries": entries, "tree": tree, "closure": closure}


# --- raw header pre-scan ----------------------------------------------------------------------------------------

def _octal(field: bytes) -> int:
    if field[:1] and field[0] & 0x80:
        if field[0] != 0x80:
            _fail("image archive header is unsupported")  # negative base-256
        return int.from_bytes(field[1:], "big")
    text = field.split(b"\0", 1)[0].strip(b" ")
    if not text:
        return 0
    if not all(48 <= c <= 55 for c in text):
        _fail("image archive header is unsupported")
    return int(text, 8)


def _pax_records(data: bytes) -> dict:
    """The records of one PAX extended header. Malformed records, duplicate keys and sparse-file
    records are refused, so the pre-scan and tarfile cannot read different member boundaries."""
    records, offset = {}, 0
    while offset < len(data):
        space = data.find(b" ", offset)
        if space <= offset or space - offset > 10 or not data[offset:space].isdigit():
            _fail("image archive header is unsupported")
        length = int(data[offset:space])
        record = data[offset:offset + length]
        if length <= space - offset + 1 or len(record) != length or not record.endswith(b"\n") or b"=" not in record:
            _fail("image archive header is unsupported")
        key, value = record[space - offset + 1:-1].split(b"=", 1)
        if key in records or key.startswith(b"GNU.sparse"):
            _fail("image archive header is unsupported")
        if key == b"size" and (not value.isdigit() or len(value) > 19):
            _fail("image archive header is unsupported")
        records[key] = value
        offset += length
    return records


def _checksum_ok(header: bytes) -> bool:
    """tarfile's own rule: the stored sum matches the unsigned or the signed byte sum."""
    stored = _octal(header[148:156])
    unsigned = 256 + sum(struct.unpack_from("148B8x356B", header))
    signed = 256 + sum(struct.unpack_from("148b8x356b", header))
    return stored in (unsigned, signed)


def prescan(archive) -> dict:
    """Walk the raw 512-byte headers before tarfile allocates anything (`archive` is a path or a
    seekable binary file). Bounds every raw header, the extended-header chain before each member, the
    member count, the logical bytes and each metadata header. Refuses bad checksums, global or unknown
    headers, repeated or dangling extended headers, and data on non-file members."""
    if isinstance(archive, (str, os.PathLike)):
        with open(archive, "rb") as stream:
            return prescan(stream)
    stream = archive
    stream.seek(0)
    end = os.fstat(stream.fileno()).st_size
    members = logical = headers = 0
    chain: set = set()
    pending = None
    while True:
        header = stream.read(BLOCK)
        if len(header) < BLOCK:
            _fail("image archive is truncated")
        if header == bytes(BLOCK):
            if chain:
                _fail("image archive extended header has no member")
            break
        headers += 1
        if headers > MAX_RAW_HEADERS:
            _fail("image archive header count exceeds its bound")
        if not _checksum_ok(header):
            _fail("image archive header is unsupported")
        kind, size = header[156:157], _octal(header[124:136])
        blocks = -(-size // BLOCK) * BLOCK
        if kind in (b"x", b"L", b"K"):
            if kind in chain or len(chain) >= MAX_EXTENDED_CHAIN:
                _fail("image archive extended header chain exceeds its bound")
            chain.add(kind)
            if size > MAX_META_HEADER:
                _fail("image archive metadata header exceeds its bound")
            data = stream.read(blocks)[:size]
            if len(data) != size:
                _fail("image archive is truncated")
            if kind == b"x":
                found = _pax_records(data).get(b"size")
                pending = int(found) if found is not None else None
            continue
        if kind not in (b"0", b"\0", b"5", b"1", b"2", b"3", b"4", b"6", b"7"):
            _fail("image archive member type is unsupported")  # global PAX, sparse, multivolume...
        chain = set()
        if pending is not None:
            size, pending = pending, None  # tarfile applies the PAX size to this member
            blocks = -(-size // BLOCK) * BLOCK
        members += 1
        if members > MAX_MEMBERS:
            _fail("image archive member count exceeds its bound")
        if kind in (b"0", b"\0", b"7"):
            logical += size
            if logical > MAX_LOGICAL_BYTES:
                _fail("image archive logical size exceeds its bound")
            if stream.tell() + blocks > end:
                _fail("image archive is truncated")
            stream.seek(blocks, os.SEEK_CUR)
        elif size:
            _fail("image archive member is unsupported")  # data on a non-file member
    if members == 0:
        _fail("image archive is empty")
    return {"members": members, "logical_bytes": logical}


# --- member checks --------------------------------------------------------------------------------------------

def _name(member: tarfile.TarInfo) -> tuple[str, ...]:
    name = member.name
    try:
        raw = name.encode("utf-8")
    except UnicodeError:
        _fail("image archive name is unsupported")
    if len(raw) > MAX_NAME_BYTES or not name.isprintable() or "\\" in name:
        _fail("image archive name is unsupported")
    parts = tuple(name.split("/"))
    if parts[0] != ROOT or any(part in ("", ".", "..") for part in parts):
        _fail("image archive name is unsupported")
    return parts[1:]


def _metadata_target(rel: tuple[str, ...]):
    """Where an allowlisted .git file goes in the scratch metadata, "ignore", or a refusal."""
    joined = "/".join(rel)
    if joined in REFUSED_METADATA or rel[-1] in ("commondir", "gitdir"):
        _fail("image Git metadata redirects outside the repository")
    if joined in ("HEAD", "shallow", "packed-refs"):
        return joined
    if rel[0] == "refs":
        if len(rel) == 1:
            return "ignore"  # the refs directory itself
        if rel[-1].endswith(".lock"):
            return "ignore"  # a stale lock is not a ref; Git ignores it too
        if not _ref_ok(rel[1:]):
            _fail("image Git ref name is unsupported")  # refused, never silently left out of the count
        return joined
    if rel[0] == "objects" and len(rel) == 3 and HEX2.match(rel[1]) and LOOSE.match(rel[2]):
        return joined
    if rel[:2] == ("objects", "pack") and len(rel) == 3 and PACK.match(rel[2]):
        return joined
    return "ignore"  # config (replaced), hooks, index, logs, info, worktrees, commit-graph...


def _ref_ok(parts) -> bool:
    return bool(parts) and all(REF_COMPONENT.match(part) and ".." not in part and not part.endswith((".", ".lock"))
                               and part != "@" for part in parts)


def _copy(stream, target: Path, size: int) -> None:
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    written = 0
    try:
        while written < size:
            chunk = stream.read(min(65536, size - written))
            if not chunk:
                break
            view = memoryview(chunk)
            while view:  # os.write may write less than asked; never treat that as done
                count = os.write(fd, view)
                if type(count) is not int or count <= 0 or count > len(view):
                    _fail("image comparison could not write its scratch")
                view = view[count:]
                written += count
    finally:
        os.close(fd)
    if written != size:
        _fail("image archive is truncated")


def _blob(stream, size: int) -> str:
    value = hashlib.sha1(b"blob %d\0" % size)
    seen = 0
    while seen < size:
        chunk = stream.read(min(65536, size - seen))
        if not chunk:
            break
        value.update(chunk)
        seen += len(chunk)
    if seen != size:
        _fail("image archive is truncated")
    return value.hexdigest()


def _walk(archive, trusted: dict, metadata: Path, members: int) -> dict:
    entries = trusted["entries"]
    counts = {"tracked_seen": 0, "content_mismatch": 0, "mode_mismatch": 0, "untracked_files": 0,
              "untracked_bytes": 0, "git_metadata_bytes": 0, "ignored_git_metadata": 0,
              "worktree_mode_widened": 0, "worktree_mode_narrowed": 0, "worktree_modes": {}}
    seen, name_bytes, root, git_root, head = set(), 0, False, False, False
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r|", errorlevel=2) as stream:
        for member in stream:
            # tarfile appends every TarInfo to `members`; nothing here needs earlier entries (links are
            # refused, so no link target lookup), so keep at most the current one.
            stream.members.clear()
            if len(seen) >= members:
                _fail("image archive members are ambiguous")
            rel = _name(member)
            name_bytes += len(member.name.encode())
            if name_bytes > MAX_TOTAL_NAME_BYTES:
                _fail("image archive names exceed their bound")
            if member.name in seen:
                _fail("image archive has duplicate members")
            seen.add(member.name)
            if not (member.isreg() or member.isdir()) or member.issparse():
                _fail("image archive has links, devices or special files")
            if member.mode & 0o7000 or member.size < 0 or (member.isdir() and member.size):
                _fail("image archive mode is unsupported")
            if not rel:
                if not member.isdir():
                    _fail("image archive root is not a directory")
                root = True
                continue
            lowered = [part.lower() for part in rel]
            if ".git" in lowered[1:]:
                _fail("image archive has nested Git metadata")
            if lowered[0] == ".git":
                if rel[0] != ".git" or (len(rel) == 1 and not member.isdir()):
                    _fail("image Git metadata is an indirection")  # a .git file points elsewhere
                if len(rel) == 1:
                    git_root = True
                    continue
                inner = rel[1:]
                target = _metadata_target(inner)
                if member.isdir():
                    continue
                if target == "ignore":
                    counts["ignored_git_metadata"] += 1
                    continue
                counts["git_metadata_bytes"] += member.size
                if counts["git_metadata_bytes"] > GIT_METADATA_BYTES:
                    _fail("image Git metadata exceeds its bound")
                path = metadata.joinpath(*target.split("/"))
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                _copy(stream.extractfile(member), path, member.size)
                head = head or target == "HEAD"
                continue
            if member.isdir():
                continue
            path = "/".join(rel)
            expected = entries.get(path)
            if expected is None:
                counts["untracked_files"] += 1
                counts["untracked_bytes"] += member.size
                continue
            counts["tracked_seen"] += 1
            if _blob(stream.extractfile(member), member.size) != expected[1]:
                counts["content_mismatch"] += 1
            actual_mode = "100755" if member.mode & 0o100 else "100644"
            counts["worktree_modes"][path] = actual_mode  # at most MAX_TRACKED base paths; private only
            if actual_mode != expected[0]:
                counts["mode_mismatch"] += 1
                counts["worktree_mode_widened" if actual_mode == "100755" else "worktree_mode_narrowed"] += 1
    if len(seen) != members:
        _fail("image archive members are ambiguous")  # tarfile stopped where the pre-scan did not
    if not root:
        _fail("image archive has no /testbed root")
    if not git_root or not head:
        _fail("image /testbed has no Git metadata")
    return counts


# --- the comparison ---------------------------------------------------------------------------------------------

def _git_or(repo: Path, reason: str, *args, limit: int = 1024 * 1024) -> bytes:
    try:
        return source._git(repo, *args, limit=limit)
    except source.SourceError:
        _fail(reason)


def _head_tree(repo: Path, trusted: dict, worktree_modes: dict) -> dict:
    """HEAD's recursive tree against the trusted base map, as counts. Every non-tree entry counts
    (symlinks and submodule links too); a path that appears twice counts as extra the second time."""
    listing = _git_or(repo, "image HEAD tree could not be read", "ls-tree", "-rz", "HEAD",
                      limit=HEAD_LISTING_BYTES)
    entries = trusted["entries"]
    matched: set = set()
    files = extra = content = mode = widened = narrowed = types = disagreement = 0
    for record in listing.split(b"\0"):
        if not record:
            continue
        header, tab, raw = record.partition(b"\t")
        fields = header.split(b" ")
        if not tab or len(fields) != 3 or not OID.match(fields[2].decode("ascii", "replace")):
            _fail("image HEAD tree could not be read")
        files += 1
        if files > MAX_HEAD_FILES:
            _fail("image HEAD tree exceeds its bound")
        try:
            path = raw.decode("utf-8")
        except UnicodeError:
            path = None
        expected = entries.get(path) if path is not None and path not in matched else None
        if expected is None:
            extra += 1
            continue
        matched.add(path)
        content += fields[2].decode() != expected[1]
        actual_mode = fields[0].decode("ascii", "replace")
        mode += actual_mode != expected[0]
        types += actual_mode not in ("100644", "100755") or fields[1] != b"blob"
        widened += expected[0] == "100644" and actual_mode == "100755"
        narrowed += expected[0] == "100755" and actual_mode == "100644"
        disagreement += path in worktree_modes and worktree_modes[path] != actual_mode
    return {"head_files": files, "head_missing_base_paths": len(entries) - len(matched),
            "head_extra_paths": extra, "head_content_mismatch": content, "head_mode_mismatch": mode,
            "head_mode_widened": widened, "head_mode_narrowed": narrowed, "head_type_mismatch": types,
            "worktree_head_mode_mismatch": disagreement}


def _base_copy(repo: Path, trusted: dict, base: str, present: bool):
    """Whether the image's copy of the base commit is authentic (its bytes hash to the base ID; Git does
    not verify on read) and names the trusted base tree. None when the image has no base commit."""
    if not present:
        return None
    data = _git_or(repo, "image base commit could not be read", "cat-file", "commit", base, limit=MAX_COMMIT_BYTES)
    if hashlib.sha1(b"commit %d\0" % len(data) + data).hexdigest() != base:
        return False
    first = data.split(b"\n", 1)[0]
    return first == b"tree " + trusted["tree"].encode()


def _query(repo: Path, trusted: dict, base: str, worktree_modes: dict) -> dict:
    head = _git_or(repo, "image Git HEAD could not be read", "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    tree = _git_or(repo, "image Git HEAD could not be read", "rev-parse", "--verify", "HEAD^{tree}").decode().strip()
    # Parents as Git sees them through the image's own shallow boundary: a shallow HEAD has none.
    parents = _git_or(repo, "image Git HEAD parents could not be read", "rev-list", "--parents", "-n", "1",
                      "HEAD", limit=64 * 1024).split()
    if not parents or parents[0].decode("ascii", "replace") != head:
        _fail("image Git HEAD parents could not be read")
    inventory = _git_or(repo, "image Git objects could not be read", "cat-file", "--batch-all-objects",
                        "--batch-check=%(objectname) %(objecttype)", limit=MAX_GIT_OBJECTS * 48)
    refs = _git_or(repo, "image Git refs could not be read", "for-each-ref", "--format=r",
                   limit=MAX_REFS * 2).count(b"\n")
    objects = nonbase = 0
    history = present = False
    closure = trusted["closure"]
    target = base.encode()
    offset = 0
    while offset < len(inventory):
        end = inventory.find(b"\n", offset)
        if end < 0:
            _fail("image Git objects could not be read")
        line = inventory[offset:end]
        offset = end + 1
        oid, _, kind = line.partition(b" ")
        objects += 1
        present = present or (oid == target and kind == b"commit")
        if oid.decode("ascii", "replace") not in closure:
            nonbase += 1
            history = history or kind == b"commit"
    if objects > MAX_GIT_OBJECTS or refs > MAX_REFS:
        _fail("image Git metadata exceeds its bound")
    del inventory  # do not retain the object inventory while allocating the HEAD listing
    return {"head_is_base": head == base, "head_tree_is_base_tree": tree == trusted["tree"],
            "git_objects": objects, "nonbase_objects": nonbase, "holds_history_beyond_base": history, "refs": refs,
            "head_parent_is_base": [p.decode("ascii", "replace") for p in parents[1:]] == [base],
            "base_commit_present": present, "base_tree_matches": _base_copy(repo, trusted, base, present),
            **_head_tree(repo, trusted, worktree_modes)}


def _check_refs(metadata: Path) -> None:
    """HEAD and packed-refs, checked like loose refs before any Git command; names are never reported."""
    head = metadata / "HEAD"
    if head.stat().st_size > MAX_PACKED_REF_LINE:
        _fail("image Git ref name is unsupported")
    text = head.read_bytes()
    if not (re.fullmatch(rb"[0-9a-f]{40}\n", text) or (text.startswith(b"ref: refs/") and text.endswith(b"\n")
            and _ascii_ref(text[5:-1]))):
        _fail("image Git ref name is unsupported")
    packed = metadata / "packed-refs"
    if not packed.exists():
        return
    lines, previous = 0, False
    with packed.open("rb") as stream:
        while line := stream.readline(MAX_PACKED_REF_LINE + 1):
            lines += 1
            if lines > MAX_REFS or len(line) > MAX_PACKED_REF_LINE or not line.endswith(b"\n"):
                _fail("image Git ref name is unsupported")
            if lines == 1 and line.startswith(b"# pack-refs with:"):
                continue
            peeled = re.fullmatch(rb"\^[0-9a-f]{40}\n", line)
            if peeled:
                if not previous:
                    _fail("image Git ref name is unsupported")
                previous = False
                continue
            match = re.fullmatch(rb"[0-9a-f]{40} (refs/[^\n]+)\n", line)
            if not match or not _ascii_ref(match.group(1)):
                _fail("image Git ref name is unsupported")
            previous = True


def _ascii_ref(raw: bytes) -> bool:
    try:
        name = raw.decode("ascii")
    except UnicodeError:
        return False
    parts = name.split("/")
    return parts[0] == "refs" and len(parts) >= 2 and _ref_ok(parts[1:])


def compare_archive(archive: Path, repository: Path, base: str, work: Path) -> dict:
    """Compare a spooled `docker cp` tar of /testbed with the trusted base. Writes only sanitized
    metadata into work/image-git (which must not exist) and always removes it.

    Spool contract: `archive` is a private regular file, not a symlink, with one link and at most
    ARCHIVE_BYTES. It is opened once without following links and checked before the trusted source is
    read or anything is parsed. The caller owns it; this function never deletes it."""
    work = Path(work)
    scratch = work / SCRATCH_NAME
    if os.path.lexists(scratch):
        _fail("image comparison scratch must be new")
    try:
        fd = os.open(archive, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        _fail("image archive is not a bounded regular file")
    try:
        info = os.fstat(fd)
        regular = stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= ARCHIVE_BYTES
    except OSError:
        regular = False
    if not regular:
        os.close(fd)
        _fail("image archive is not a bounded regular file")
    with os.fdopen(fd, "rb") as spool:
        return _compare_spool(spool, info.st_size, Path(repository), base, scratch)


def _compare_spool(spool, size: int, repository: Path, base: str, scratch: Path) -> dict:
    trusted = trusted_base(repository, base)
    shape = prescan(spool)
    scratch.mkdir(mode=0o700)  # FileExistsError if it appeared meanwhile; then nothing of ours to remove
    try:
        repo = scratch / "repo"
        metadata = repo / ".git"
        metadata.mkdir(mode=0o700, parents=True)
        try:
            counts = _walk(spool, trusted, metadata, shape["members"])
        except (tarfile.TarError, EOFError, UnicodeError, RecursionError):
            _fail("image archive is unsupported")
        except OSError:
            _fail("image comparison could not write its scratch")
        if os.fstat(spool.fileno()).st_size != size:
            _fail("image archive changed while it was compared")
        _check_refs(metadata)
        for name in ("objects", "refs"):
            (metadata / name).mkdir(mode=0o700, exist_ok=True)
        # Written before any Git command: the exact source config, no hooks directory at all.
        (metadata / "config").write_bytes(source.GIT_CONFIG)
        found = _query(repo, trusted, base, counts["worktree_modes"])
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        if os.path.lexists(scratch):
            _fail("image comparison scratch could not be removed")
    tracked = len(trusted["entries"])
    result = {"schema": SCHEMA, "tracked_files": tracked,
              "tracked_missing": tracked - counts["tracked_seen"],
              "content_mismatch": counts["content_mismatch"], "mode_mismatch": counts["mode_mismatch"],
              "worktree_mode_widened": counts["worktree_mode_widened"],
              "worktree_mode_narrowed": counts["worktree_mode_narrowed"],
              "untracked_files": counts["untracked_files"], "untracked_bytes": counts["untracked_bytes"],
              "archive_bytes": size, "archive_members": shape["members"],
              "git_metadata_bytes": counts["git_metadata_bytes"],
              "ignored_git_metadata": counts["ignored_git_metadata"], **found}
    # Object history and untracked files are informational. The comparison passes only on the
    # base commit and tree with every tracked file present and identical in content and mode.
    result["passed"] = (found["head_is_base"] and found["head_tree_is_base_tree"] and result["tracked_missing"] == 0
                        and result["content_mismatch"] == 0 and result["mode_mismatch"] == 0)
    validate_comparison(result)
    return {key: result[key] for key in KEYS}


def compare_image(image: str, repository: Path, base: str, stage: Path, work: Path, journal) -> dict:
    """Export the pinned image's /testbed (never started) to stage/image-testbed.tar, compare it, and
    delete the spool. Neither destination may pre-exist. Container removal uncertainty
    (nd.CleanupUncertain) overrides every result, the comparison's included."""
    archive = Path(stage) / ARCHIVE_NAME
    if os.path.lexists(archive):
        _fail("image archive destination must be new")
    if os.path.lexists(Path(work) / SCRATCH_NAME):
        _fail("image comparison scratch must be new")
    prep.check_pinned_image(image)
    owned = False

    def spooled(path):
        nonlocal owned
        owned = True  # export_path created it; it deletes it itself on any failure before this point
        return None
    primary = None
    try:
        prep.export_path(image, "/testbed", archive, journal, cap=ARCHIVE_BYTES, what="image source",
                         finish=spooled)
        return compare_archive(archive, repository, base, work)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        if owned:
            try:
                archive.unlink(missing_ok=True)
            except OSError:
                pass
            if os.path.lexists(archive) and not isinstance(primary, nd.CleanupUncertain):
                _fail("image archive could not be removed")


def validate_comparison(value) -> None:
    """Closed schema: exactly KEYS, booleans, bounded counts, and a `passed` that agrees with its parts."""
    if type(value) is not dict or set(value) != set(KEYS) or value["schema"] != SCHEMA:
        _fail("image comparison schema mismatch")
    if any(type(value[key]) is not bool for key in FLAGS):
        _fail("image comparison schema mismatch")
    if any(type(value[key]) is not int or not 0 <= value[key] <= high for key, high in BOUNDS.items()):
        _fail("image comparison schema mismatch")
    if not any(value["base_tree_matches"] is allowed for allowed in (True, False, None)):  # 1 == True
        _fail("image comparison schema mismatch")
    if (value["tracked_missing"] + max(value["content_mismatch"], value["mode_mismatch"]) > value["tracked_files"]
            or value["nonbase_objects"] > value["git_objects"]
            or (value["holds_history_beyond_base"] and value["nonbase_objects"] == 0)):
        _fail("image comparison schema mismatch")
    # HEAD-tree diagnostics: every base path is either missing or present exactly once.
    present = value["tracked_files"] - value["head_missing_base_paths"]
    if (present < 0 or value["head_files"] != present + value["head_extra_paths"]
            or max(value["head_content_mismatch"], value["head_mode_mismatch"]) > present):
        _fail("image comparison schema mismatch")
    if (value["head_mode_mismatch"] != value["head_mode_widened"] + value["head_mode_narrowed"] + value["head_type_mismatch"]
            or value["mode_mismatch"] != value["worktree_mode_widened"] + value["worktree_mode_narrowed"]
            or value["worktree_head_mode_mismatch"] > min(present, value["tracked_files"] - value["tracked_missing"])):
        _fail("image comparison schema mismatch")
    clean_head_tree = (value["head_missing_base_paths"] == 0 and value["head_extra_paths"] == 0
                       and value["head_content_mismatch"] == 0 and value["head_mode_mismatch"] == 0)
    if value["head_tree_is_base_tree"] and not clean_head_tree:
        _fail("image comparison schema mismatch")
    if (value["base_tree_matches"] is None) is value["base_commit_present"]:
        _fail("image comparison schema mismatch")  # null exactly when the image has no base commit
    if value["head_is_base"] and (not value["base_commit_present"] or value["head_parent_is_base"]):
        _fail("image comparison schema mismatch")  # HEAD is the base: present, and not its own parent
    if value["head_is_base"] and value["base_tree_matches"] and not value["head_tree_is_base_tree"]:
        _fail("image comparison schema mismatch")
    if value["head_parent_is_base"] and not value["base_commit_present"]:
        _fail("image comparison schema mismatch")
    expected = (value["head_is_base"] and value["head_tree_is_base_tree"] and value["tracked_missing"] == 0
                and value["content_mismatch"] == 0 and value["mode_mismatch"] == 0)
    if value["passed"] is not expected:
        _fail("image comparison schema mismatch")


USE_SCHEMA = "gymhub-swebench-image-use@1"
USE_POLICY = "pristine_bundle@1"


def evaluate_use(comparison: dict, image_pin: dict) -> dict:
    """Reviewed use of a digest-pinned image with its raw /testbed masked by a pristine bundle.

    Raw comparison facts remain unchanged. This gate does not establish environment provenance,
    trusted grading or what earlier tests imported. The controller must additionally require every
    attempt's empty-tmpfs/source staging checks, grading matrix and resource gate.
    """
    validate_comparison(comparison)
    if type(image_pin) is not dict:
        _fail("image use policy is missing")
    digest = image_pin.get("config_digest")
    policy = image_pin.get("source_use_policy")
    if (type(digest) is not str or not nd.IMAGE_ID.fullmatch(digest) or type(policy) is not dict
            or set(policy) != {"id", "config_digest", "head_relation", "mode_widenings"}
            or policy["id"] != USE_POLICY or policy["config_digest"] != digest
            or policy["head_relation"] not in ("base", "single_mode_child")
            or type(policy["mode_widenings"]) is not int
            or not 0 <= policy["mode_widenings"] <= MAX_TRACKED
            or (policy["mode_widenings"] == 0) != (policy["head_relation"] == "base")):
        _fail("image use policy is unsupported")
    count = policy["mode_widenings"]
    clean_content = all(comparison[k] == 0 for k in (
        "tracked_missing", "content_mismatch", "head_missing_base_paths", "head_extra_paths",
        "head_content_mismatch", "head_type_mismatch", "head_mode_narrowed",
        "worktree_mode_narrowed", "worktree_head_mode_mismatch"))
    expected_modes = comparison["head_mode_widened"] == comparison["worktree_mode_widened"] == count
    if policy["head_relation"] == "base":
        relation = comparison["head_is_base"] and comparison["head_tree_is_base_tree"]
    else:
        relation = (not comparison["head_is_base"] and not comparison["head_tree_is_base_tree"]
                    and comparison["head_parent_is_base"])
    passed = bool(clean_content and expected_modes and relation and comparison["tracked_files"] > 0
                  and comparison["base_commit_present"] and comparison["base_tree_matches"] is True)
    return {"schema": USE_SCHEMA, "policy": USE_POLICY, "head_relation": policy["head_relation"],
            "expected_mode_widenings": count, "passed": passed}


def validate_use(value: dict, comparison: dict, image_pin: dict) -> None:
    expected = evaluate_use(comparison, image_pin)
    if (type(value) is not dict or set(value) != set(expected)
            or any(type(value[k]) is not type(expected[k]) or value[k] != expected[k] for k in expected)):
        _fail("image use result disagrees with pinned policy")
