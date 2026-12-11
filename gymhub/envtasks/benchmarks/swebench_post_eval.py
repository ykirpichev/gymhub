"""Post-evaluation resolution and byte-consistency observation for the SWE-bench CI experiment.

Scope: `ci_controlled_post_eval_compatibility`. This is compatibility evidence for CI-controlled
candidates only. It is NOT proof of what the official tests imported, NOT attestation and NOT live
scoring. It is for the six CI-controlled candidates only and must not be carried over to participant
code: the request is readable by any process the candidate left running, and the counts are a channel
from the container into the public artifact. This module only builds the request, holds the fixed
program and checks its output; swebench_transport (Transport(post_eval_request=...)) runs PROGRAM at
most once, after the official report is on disk and before the container is removed.

What PROGRAM observes, exactly:

- It runs as `/opt/miniconda3/envs/testbed/bin/python -c PROGRAM` from `/`, with the env's NORMAL
  startup. That startup (`site`, `.pth` lines, `sitecustomize`, import hooks they install) and the
  interpreter and stdlib themselves live on a tmpfs the candidate could write during evaluation, so
  candidate-influenced code can run before or during the program and can print anything. Its output
  is untrusted. It is not a reproduction of the eval's imports either: the eval ran with its own
  cwd, environment and process state.
- After removing `''`, `.` and `/` from sys.path, it calls importlib.util.find_spec("sympy") for the
  top-level name. The program itself never imports sympy (find_spec of a top-level name imports no
  package), though finders installed at startup may execute code.
- It classifies the reported package directory by path components: exactly `/testbed/sympy`
  (`testbed`), elsewhere under `/testbed` (`testbed_other`), or outside (`outside_testbed`). A missing
  `__init__.py` origin, a relative or non-`sympy` directory is `unsupported`.
- For each admitted path it streams `/testbed/<path>` into a Git blob hash and compares it with the
  host's expected postimage blob ID, inside the container. For an outside package it maps only
  admitted `sympy/...` paths onto the package directory (`<pkg>/<rest>`, never `sympy` twice); any
  other path is `unmapped`. A layout that cannot be mapped is `unmappable`, never guessed.
- Files are opened one component at a time from `/` with O_NOFOLLOW (and O_NONBLOCK on the final
  component, so a FIFO cannot hang it): a symlink anywhere is `refused`, a missing component is
  `missing`, a non-regular file, a file over source.MAX_FILE_BYTES or one whose size or mtime changes
  while it is read is `refused`.
- It samples os.statvfs of the env, /testbed and /tmp mounts once: a post-eval end state, never a peak
  or high-water mark.
- It prints one fixed ASCII line of enums and integers. No path, object ID, content or error text.

The host turns that line into a closed result (`parse_output`, `validate_result`) and computes
`compatible(result)` from the counts; no success boolean supplied by the container is trusted.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from . import swebench as adapter
from . import swebench_source as source

SCHEMA = "gymhub-swebench-post-eval@1"
SCOPE = "ci_controlled_post_eval_compatibility"
SAMPLE = "post_eval"
INTERPRETER = "/opt/miniconda3/envs/testbed/bin/python"
WORKDIR = "/"
PACKAGE = "sympy"
TESTBED = "/testbed"
MOUNTS = {"env": "/opt/miniconda3/envs/testbed", "testbed": "/testbed", "tmp": "/tmp"}
MOUNT_NAMES = ("env", "testbed", "tmp")

MAX_PATHS = adapter.MAX_PATCH_FILES          # 100: the adapter's own admission cap
MAX_PATH_BYTES = 4095
MAX_REQUEST_BYTES = 512 * 1024
MAX_FILE_BYTES = source.MAX_FILE_BYTES       # 16 MiB: the source preparation per-file cap
MAX_OUTPUT_BYTES = 4096
MAX_MOUNT_BYTES = 1 << 50
MIB = 1024 * 1024
# The probe exec's own allowances (swebench_transport.POST_EVAL_WALL_SEC / POST_EVAL_KEEP_BYTES). They add
# nothing to Profile.attempt_sec: the probe runs only if they fit what is left of the attempt deadline.
PROPOSED_EXEC_WALL_SEC = 30
PROPOSED_OUTPUT_KEEP_BYTES = MAX_OUTPUT_BYTES

REQUEST_MAGIC = b"GYMHUB-POST-EVAL-REQUEST/1"
OUTPUT_MAGIC = "GYMHUB-POST-EVAL/1"
OID = re.compile(r"[0-9a-f]{40}\Z")
INTEGER = re.compile(r"(?:0|[1-9][0-9]{0,18})\Z")

STATUSES = ("complete", "partial", "unavailable", "skipped")
SPEC_STATES = ("found", "not_found", "error")
ORIGINS = ("testbed", "testbed_other", "outside_testbed", "unsupported", "none", "error")
OUTSIDE_STATES = ("not_applicable", "mapped", "unmappable")
PARTIAL_REASONS = ("spec_not_found", "spec_error", "origin_unsupported", "outside_unmapped", "tmpfs_unavailable")
# unavailable: the probe was started (or its start failed) but gave no usable observation.
UNAVAILABLE_REASONS = ("no_output", "oversized", "malformed", "program_error", "request_rejected",
                       "limit_wall", "limit_output", "engine", "interpreter_missing", "cancelled", "output_stream")
# skipped: the probe never started (a precondition in swebench_transport did not hold).
SKIPPED_REASONS = ("not_requested", "no_eval", "limit", "fault", "not_running", "deadline", "cancelled",
                   "no_post_diff", "report_unbound", "report_missing", "report_invalid", "state_unknown",
                   "no_cleanup_hook")
TESTBED_COUNTS = ("testbed_matches", "testbed_mismatches", "testbed_missing", "testbed_refused")
OUTSIDE_COUNTS = ("outside_matches", "outside_mismatches", "outside_missing", "outside_refused", "outside_unmapped")
TMPFS_FIELDS = tuple(f"tmpfs_{m}_{f}" for m in MOUNT_NAMES for f in ("size_bytes", "used_bytes", "size_matches_profile"))
KEYS = ("schema", "scope", "sample", "status", "reason", "changed_files", "spec_found", "origin",
        *TESTBED_COUNTS, "outside_copy", *OUTSIDE_COUNTS, *TMPFS_FIELDS)


class PostEvalError(ValueError):
    """A request or result outside the fixed contract (constant messages only)."""


def _check_path(raw: bytes) -> str:
    """The admitted relative path for `raw` (UTF-8, at most 4095 bytes, swebench_source rules)."""
    try:
        if not raw or len(raw) > MAX_PATH_BYTES:
            raise PostEvalError("post-eval request path is unsupported")
        return source._path(raw)
    except source.SourceError:
        raise PostEvalError("post-eval request path is unsupported") from None


def _check_payload(payload, count) -> None:
    """Exact types, the byte bound, count 0..100 and header/body agreement. Never calls encode_request."""
    if type(payload) is not bytes or type(count) is not int or not 0 <= count <= MAX_PATHS:
        raise PostEvalError("post-eval request is malformed")
    if len(payload) > MAX_REQUEST_BYTES or not payload.endswith(b"\n"):
        raise PostEvalError("post-eval request is malformed")
    lines = payload[:-1].split(b"\n")
    if lines[0] != REQUEST_MAGIC + b" %d" % count or len(lines) != count + 1:
        raise PostEvalError("post-eval request is malformed")
    seen = set()
    for line in lines[1:]:
        oid, tab, raw = line.partition(b"\t")
        if not tab or not OID.match(oid.decode("latin-1")):
            raise PostEvalError("post-eval request is malformed")
        path = _check_path(raw)
        if path in seen:
            raise PostEvalError("post-eval request is malformed")
        seen.add(path)


@dataclass(frozen=True)
class Request:
    """The bounded stdin payload for PROGRAM: admitted paths with their expected private postimage
    blob IDs. Held privately by the host; never published. Construction validates the payload, so a
    Request handed to parse_output, skipped or unavailable is always consistent."""
    payload: bytes
    count: int

    def __post_init__(self):
        _check_payload(self.payload, self.count)


def validate_request(request) -> Request:
    """The trust-boundary check every consumer uses (re-checks even a constructed Request)."""
    if not isinstance(request, Request):
        raise PostEvalError("post-eval request is malformed")
    _check_payload(request.payload, request.count)
    return request


def encode_request(entries) -> Request:
    """`entries`: an iterable of (path, expected_blob_id) pairs from an already admitted artifact; at
    most 100 (at most 101 are consumed), each path a safe relative source path of at most 4095 UTF-8
    bytes, IDs 40 lowercase hex, paths unique. The starter sends none."""
    lines, seen = [], set()
    for item in entries:
        if len(lines) == MAX_PATHS:
            raise PostEvalError("post-eval request has too many paths")
        if type(item) is not tuple or len(item) != 2 or type(item[0]) is not str or type(item[1]) is not str:
            raise PostEvalError("post-eval request entry is malformed")
        path, oid = item
        try:
            raw = path.encode("utf-8", "strict")
        except UnicodeError:
            raise PostEvalError("post-eval request path is unsupported") from None
        if _check_path(raw) != path:
            raise PostEvalError("post-eval request path is unsupported")
        if not OID.match(oid):
            raise PostEvalError("post-eval request blob ID is malformed")
        if path in seen:
            raise PostEvalError("post-eval request path is duplicated")
        seen.add(path)
        lines.append(oid.encode("ascii") + b"\t" + raw)
    payload = b"\n".join([REQUEST_MAGIC + b" %d" % len(lines), *lines]) + b"\n"
    if len(payload) > MAX_REQUEST_BYTES:
        raise PostEvalError("post-eval request exceeds its bound")
    return Request(payload=payload, count=len(lines))


def caps_from_profile(profile) -> dict:
    """The reviewed tmpfs sizes (MiB) of a transport Profile, keyed by mount name."""
    caps = {"env": profile.env_tmpfs_mib, "testbed": profile.testbed_tmpfs_mib, "tmp": profile.tmp_tmpfs_mib}
    _check_caps(caps)
    return caps


def _check_caps(caps) -> None:
    if (type(caps) is not dict or set(caps) != set(MOUNT_NAMES)
            or any(type(v) is not int or not 1 <= v <= 65536 for v in caps.values())):
        raise PostEvalError("post-eval tmpfs caps are malformed")


# --- the fixed program --------------------------------------------------------------------------------------

PROGRAM_TEMPLATE = r'''
import hashlib, importlib.util, os, stat, sys
CONFIG = __CONFIG__
HEX = set("0123456789abcdef")
FLAGS_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
FLAGS_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)


def emit(fields):
    sys.stdout.write(" ".join([CONFIG["magic"]] + [str(f) for f in fields]) + "\n")
    sys.stdout.flush()


def parts_of(path):
    parts = path.split("/")
    if not path or any(p in ("", ".", "..") or "\x00" in p for p in parts):
        raise ValueError("path")
    return parts


def read_request():
    raw = sys.stdin.buffer.read(CONFIG["max_request"] + 1)
    if len(raw) > CONFIG["max_request"] or not raw.endswith(b"\n"):
        raise ValueError("request")
    lines = raw[:-1].split(b"\n")
    header = lines[0].split(b" ")
    if len(header) != 2 or header[0] != CONFIG["request_magic"] or not header[1].isdigit():
        raise ValueError("request")
    count, body = int(header[1]), lines[1:]
    if count > CONFIG["max_paths"] or len(body) != count:
        raise ValueError("request")
    entries, seen = [], set()
    for line in body:
        oid, tab, path = line.partition(b"\t")
        text = oid.decode("ascii", "replace")
        if not tab or len(text) != 40 or not set(text) <= HEX or len(path) > CONFIG["max_path"]:
            raise ValueError("request")
        name = path.decode("utf-8")
        if name in seen:
            raise ValueError("request")
        seen.add(name)
        entries.append((parts_of(name), text))
    return entries


def blob(parts):
    """Git blob ID of the regular file at /parts, or "missing" / "refused". Never follows a link."""
    fd = os.open("/", FLAGS_DIR & ~os.O_NOFOLLOW)
    handle = None
    try:
        for part in parts[:-1]:
            try:
                child = os.open(part, FLAGS_DIR, dir_fd=fd)
            except FileNotFoundError:
                return "missing"
            except OSError:
                return "refused"
            os.close(fd)
            fd = child
        try:
            handle = os.open(parts[-1], FLAGS_FILE, dir_fd=fd)
        except FileNotFoundError:
            return "missing"
        except OSError:
            return "refused"
    finally:
        os.close(fd)
    try:
        before = os.fstat(handle)
        if not stat.S_ISREG(before.st_mode) or before.st_size > CONFIG["max_file"]:
            return "refused"
        digest = hashlib.sha1(b"blob %d\x00" % before.st_size)
        total = 0
        while True:
            chunk = os.read(handle, min(65536, before.st_size + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > before.st_size:
                return "refused"
            digest.update(chunk)
        after = os.fstat(handle)
        if total != before.st_size or after.st_size != before.st_size or after.st_mtime_ns != before.st_mtime_ns:
            return "refused"
        return digest.hexdigest()
    except OSError:
        return "refused"
    finally:
        os.close(handle)


def tally(results, expected):
    counts = [0, 0, 0, 0]  # matches, mismatches, missing, refused
    for found, oid in zip(results, expected):
        counts[0 if found == oid else 2 if found == "missing" else 3 if found == "refused" else 1] += 1
    return counts


def resolve():
    try:
        spec = importlib.util.find_spec(CONFIG["package"])
    except BaseException:
        return "error", "error", None
    if spec is None:
        return "not_found", "none", None
    origin, locations = spec.origin, spec.submodule_search_locations
    if not isinstance(origin, str) or locations is None or not origin.endswith("/__init__.py"):
        return "found", "unsupported", None
    package = os.path.dirname(origin)
    parts = package.split("/")[1:]
    # No lexical normalisation: "a/link/.." is not "a" when link is a symlink, so any "", "." or ".."
    # component makes the layout unsupported rather than guessed.
    if (not package.startswith("/") or not parts or any(p in ("", ".", "..") for p in parts)
            or parts[-1] != CONFIG["package"]):
        return "found", "unsupported", None
    testbed = CONFIG["testbed"].split("/")[1:]
    if parts == testbed + [CONFIG["package"]]:
        return "found", "testbed", parts
    if parts[:len(testbed)] == testbed:
        return "found", "testbed_other", None
    return "found", "outside_testbed", parts


def sample(path):
    try:
        info = os.statvfs(path)
        values = [info.f_blocks, info.f_bfree, info.f_frsize]
    except (OSError, ValueError):
        return ["-", "-", "-"]
    if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in values):
        return ["-", "-", "-"]  # one bad field makes the whole mount unobserved, never mixed tokens
    return values


def main():
    os.chdir("/")
    sys.path[:] = [p for p in sys.path if p not in ("", ".", "/")]
    try:
        entries = read_request()
    except (ValueError, UnicodeError):
        emit(["ERROR", "request"])
        return
    state, origin, package = resolve()
    testbed = CONFIG["testbed"].split("/")[1:]
    expected = [oid for _, oid in entries]
    fields = [state, origin, len(entries)] + tally([blob(testbed + p) for p, _ in entries], expected)
    if origin == "outside_testbed":
        mapped, unmapped = [], 0
        for p, oid in entries:
            if len(p) > 1 and p[0] == CONFIG["package"]:
                mapped.append((blob(package + p[1:]), oid))  # the package dir already ends in the name
            else:
                unmapped += 1
        fields += ["mapped"] + tally([f for f, _ in mapped], [o for _, o in mapped]) + [unmapped]
    else:
        fields += ["not_applicable" if origin == "testbed" else "unmappable"] + ["-"] * 5
    for name in CONFIG["mount_names"]:
        fields += sample(CONFIG["mounts"][name])
    emit(fields)


try:
    main()
except BaseException:
    emit(["ERROR", "internal"])
'''


def render_program(*, testbed: str = TESTBED, mounts: dict | None = None, package: str = PACKAGE) -> str:
    """PROGRAM with its fixed configuration. Production uses the defaults (PROGRAM); tests render it
    against invented fixture roots. Only these absolute paths and the package name vary."""
    mounts = dict(MOUNTS if mounts is None else mounts)

    def absolute(path):
        parts = path.split("/")[1:] if type(path) is str and path.startswith("/") else []
        return bool(parts) and all(p not in ("", ".", "..") and p.isprintable() for p in parts)

    if (not absolute(testbed) or set(mounts) != set(MOUNT_NAMES) or not all(absolute(v) for v in mounts.values())
            or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", package)):
        raise PostEvalError("post-eval program configuration is malformed")
    config = {"magic": OUTPUT_MAGIC, "request_magic": REQUEST_MAGIC, "max_request": MAX_REQUEST_BYTES,
              "max_paths": MAX_PATHS, "max_path": MAX_PATH_BYTES, "max_file": MAX_FILE_BYTES,
              "package": package, "testbed": testbed, "mounts": mounts, "mount_names": list(MOUNT_NAMES)}
    return PROGRAM_TEMPLATE.replace("__CONFIG__", repr(config))


PROGRAM = render_program()


def argv() -> list[str]:
    """The exact command for the later transport exec (workdir WORKDIR, request on stdin)."""
    return [INTERPRETER, "-c", PROGRAM]


# --- results --------------------------------------------------------------------------------------------------

def _empty(status: str, reason: str, changed) -> dict:
    value = dict.fromkeys(KEYS)
    value.update(schema=SCHEMA, scope=SCOPE, sample=SAMPLE, status=status, reason=reason, changed_files=changed)
    return value


def skipped(reason: str, request: Request | None = None) -> dict:
    """The probe did not run (not requested, no eval, a limit or fault, not running, deadline).
    `changed_files` is null when no request was built."""
    if reason not in SKIPPED_REASONS:
        raise PostEvalError("post-eval skip reason is unknown")
    if request is not None:
        validate_request(request)
    value = _empty("skipped", reason, request.count if request is not None else None)
    validate_result(value)
    return value


def unavailable(reason: str, request: Request) -> dict:
    """The probe ran (or was attempted) but gave no usable observation. Values are null, never zero."""
    if reason not in UNAVAILABLE_REASONS:
        raise PostEvalError("post-eval unavailable reason is unknown")
    validate_request(request)
    value = _empty("unavailable", reason, request.count)
    validate_result(value)
    return value


def _count(token: str) -> int:
    if not INTEGER.match(token):
        raise PostEvalError("malformed")
    return int(token)


def _mount(blocks, bfree, frsize, cap_mib):
    """(size, used, matches) for one mount, or (None, None, None) when the program could not sample it.
    tmpfs rounds size= up to whole pages; an integer MiB cap is already a multiple of every accepted
    f_frsize (a power of two of at most 1 MiB), so the size matches exactly when it is cap * MiB."""
    tokens = (blocks, bfree, frsize)
    if all(t == "-" for t in tokens):
        return None, None, None
    blocks, bfree, frsize = (_count(t) for t in tokens)
    if frsize < 512 or frsize > MIB or frsize & (frsize - 1) or bfree > blocks or blocks * frsize > MAX_MOUNT_BYTES:
        raise PostEvalError("malformed")
    size, used = blocks * frsize, (blocks - bfree) * frsize
    return size, used, size == cap_mib * MIB


def parse_output(raw, request: Request, caps: dict) -> dict:
    """The closed result for PROGRAM's raw stdout (bytes). Anything outside the fixed line gives
    `unavailable`; raw output is never kept or returned."""
    validate_request(request)
    _check_caps(caps)
    if type(raw) is not bytes or not raw:
        return unavailable("no_output", request)
    if len(raw) > MAX_OUTPUT_BYTES:
        return unavailable("oversized", request)
    try:
        text = raw.decode("ascii")
    except UnicodeError:
        return unavailable("malformed", request)
    if not text.endswith("\n") or text.count("\n") != 1 or "\r" in text or "  " in text:
        return unavailable("malformed", request)
    tokens = text[:-1].split(" ")
    if tokens[0] != OUTPUT_MAGIC:
        return unavailable("malformed", request)
    if len(tokens) == 3 and tokens[1] == "ERROR":
        return unavailable({"request": "request_rejected", "internal": "program_error"}.get(tokens[2], "malformed"),
                           request)
    try:
        return _parse_fields(tokens[1:], request, caps)
    except PostEvalError:
        return unavailable("malformed", request)


def _parse_fields(tokens, request: Request, caps: dict) -> dict:
    if len(tokens) != 3 + 4 + 1 + 5 + 9:
        raise PostEvalError("malformed")
    state, origin = tokens[0], tokens[1]
    if state not in SPEC_STATES or origin not in ORIGINS:
        raise PostEvalError("malformed")
    if (state == "not_found") != (origin == "none") or (state == "error") != (origin == "error"):
        raise PostEvalError("malformed")
    if _count(tokens[2]) != request.count:
        raise PostEvalError("malformed")
    testbed = [_count(t) for t in tokens[3:7]]
    if sum(testbed) != request.count:
        raise PostEvalError("malformed")
    outside_state, outside = tokens[7], tokens[8:13]
    expected_state = ("mapped" if origin == "outside_testbed" else "not_applicable" if origin == "testbed"
                      else "unmappable")
    if outside_state != expected_state:
        raise PostEvalError("malformed")
    if outside_state == "mapped":
        outside = [_count(t) for t in outside]
        if sum(outside) != request.count:
            raise PostEvalError("malformed")
    elif any(t != "-" for t in outside):
        raise PostEvalError("malformed")
    else:
        outside = [None] * 5
    value = _empty("complete", None, request.count)
    value.update(spec_found=None if state == "error" else state == "found",
                 origin=None if origin == "error" else origin, outside_copy=outside_state)
    value.update(zip(TESTBED_COUNTS, testbed))
    value.update(zip(OUTSIDE_COUNTS, outside))
    mounts = tokens[13:]
    for index, name in enumerate(MOUNT_NAMES):
        size, used, matches = _mount(*mounts[3 * index:3 * index + 3], caps[name])
        value.update({f"tmpfs_{name}_size_bytes": size, f"tmpfs_{name}_used_bytes": used,
                      f"tmpfs_{name}_size_matches_profile": matches})
    reason = (("spec_error" if state == "error" else "spec_not_found") if state != "found"
              else "origin_unsupported" if origin in ("testbed_other", "unsupported")
              else "outside_unmapped" if outside_state == "mapped" and outside[4]
              else "tmpfs_unavailable" if any(value[f"tmpfs_{m}_size_bytes"] is None for m in MOUNT_NAMES)
              else None)
    if reason is not None:
        value.update(status="partial", reason=reason)
    validate_result(value, caps)
    return value


def validate_result(value, caps: dict | None = None) -> None:
    """Closed schema: exact keys, enums, bools that are bools, bounded ints that are not bools, and
    nulls exactly where the status, origin and mapping say data is missing.

    Without `caps` this is structural only: a size_matches_profile boolean is merely a bool. With the
    reviewed caps (caps_from_profile) each one must equal `size_bytes == cap * MiB`. Anything that
    accepts or publishes a result must use validate_published or compatible, which require caps."""
    def fail():
        raise PostEvalError("post-eval result schema mismatch")

    def count(v, high=MAX_PATHS):
        return type(v) is int and 0 <= v <= high

    if type(value) is not dict or tuple(sorted(value)) != tuple(sorted(KEYS)):
        fail()
    if value["schema"] != SCHEMA or value["scope"] != SCOPE or value["sample"] != SAMPLE:
        fail()
    status, reason, changed = value["status"], value["reason"], value["changed_files"]
    if status not in STATUSES:
        fail()
    if not (changed is None or count(changed)):
        fail()
    observed = [k for k in KEYS if k not in ("schema", "scope", "sample", "status", "reason", "changed_files")]
    if status in ("skipped", "unavailable"):
        allowed = SKIPPED_REASONS if status == "skipped" else UNAVAILABLE_REASONS
        if reason not in allowed or any(value[k] is not None for k in observed):
            fail()
        if status == "unavailable" and changed is None:
            fail()
        return
    if changed is None or (status == "complete") != (reason is None) or (status == "partial" and reason not in PARTIAL_REASONS):
        fail()
    origin, outside_copy, found = value["origin"], value["outside_copy"], value["spec_found"]
    if not any(found is v for v in (True, False, None)) or not (origin is None or origin in ORIGINS[:-1]):
        fail()
    if (found is None) != (origin is None) or (found is False) != (origin == "none"):
        fail()
    testbed = [value[k] for k in TESTBED_COUNTS]
    if not all(count(v) for v in testbed) or sum(testbed) != changed:
        fail()
    expected_copy = ("mapped" if origin == "outside_testbed" else "not_applicable" if origin == "testbed"
                     else "unmappable")
    if outside_copy != expected_copy:
        fail()
    outside = [value[k] for k in OUTSIDE_COUNTS]
    if outside_copy == "mapped":
        if not all(count(v) for v in outside) or sum(outside) != changed:
            fail()
    elif any(v is not None for v in outside):
        fail()
    if caps is not None:
        _check_caps(caps)
    mounts_missing = False
    for name in MOUNT_NAMES:
        size, used, matches = (value[f"tmpfs_{name}_{f}"] for f in ("size_bytes", "used_bytes", "size_matches_profile"))
        if size is None:
            if used is not None or matches is not None:
                fail()
            mounts_missing = True
            continue
        if not (count(size, MAX_MOUNT_BYTES) and count(used, size) and any(matches is v for v in (True, False))):
            fail()
        if caps is not None and matches is not (size == caps[name] * MIB):
            fail()
    derived = (("spec_error" if found is None else "spec_not_found") if found is not True
               else "origin_unsupported" if origin in ("testbed_other", "unsupported")
               else "outside_unmapped" if outside_copy == "mapped" and value["outside_unmapped"]
               else "tmpfs_unavailable" if mounts_missing else None)
    if reason != derived:
        fail()


def validate_published(result: dict, caps: dict) -> dict:
    """The acceptance/publication check: the closed schema plus every size claim recomputed against
    the trusted caps (caps_from_profile). Returns the result unchanged."""
    _check_caps(caps)  # always, even for skipped/unavailable results that carry no sizes
    validate_result(result, caps)
    return result


def compatible(result: dict, caps: dict) -> bool:
    """Computed only from counts and sizes against the trusted caps, never from a stored boolean: a
    complete observation in which every admitted file in /testbed matches its expected postimage, an
    outside package (if that is what resolved) matches too, and every mount's size is exactly its cap.
    Compatibility evidence only; root decides the acceptance gate."""
    validate_published(result, caps)
    if result["status"] != "complete":
        return False
    changed = result["changed_files"]
    if result["testbed_matches"] != changed:
        return False
    if result["origin"] == "outside_testbed" and result["outside_matches"] != changed:
        return False
    return all(result[f"tmpfs_{m}_size_bytes"] == caps[m] * MIB for m in MOUNT_NAMES)
