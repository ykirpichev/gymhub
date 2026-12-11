"""Bounded hostile-mechanism fixtures for the SWE-bench CI experiment (#123); pure helper, no executor.

Scope: CI-authored fixtures only, under ONE recorded reduced CI test profile (PROFILE; SLEEP_PROFILE
differs only in eval_wall_sec). It shows that specific transport/engine mechanisms engaged at those
recorded limits. It is NOT default-profile or maximum-profile qualification, runtime or engine
qualification, hidden-answer isolation, trusted live scoring or attestation, and it never runs
participant code. The six-row compatibility matrix (gymhub-swebench-execution@5) is separate.

The driver (root's controller) does everything that touches Docker or private inputs. This module:
- builds the fixture patch: a self-deleting function appended to the public `sympy/__init__.py`, read
  from the trusted Git object database at the pinned base (never the worktree) and admitted through
  swebench.validate_patch with the source policy (`fixture_patch`);
- renders each fixed, finite payload (`render_payload`); every loop is `for ... in range(constant)`,
  so each payload stays bounded even if the container's own guards were broken;
- parses the payload's private marker lines from the captured eval output (`parse_markers`);
- turns closed observations into rows with a recomputable verdict (`make_row`, `evaluate`) and builds
  and validates the closed public summary (`make_summary`, `validate_public`).

How a payload reports (CI-authored code only, inside the eval exec, covered by its wall allowance):
- It runs once per container: the first importer creates `/tmp/.gymhub-fixture-<nonce>` with
  O_CREAT|O_EXCL|O_NOFOLLOW; any later import of sympy does nothing.
- It writes `\\nGYMHUB-FIXTURE <nonce> <kind> <event>\\n` lines. It looks for its eval ancestor among at
  most 16 parents (/proc/<pid>/stat and /proc/<pid>/cmdline, bounded reads, own PID namespace), and
  only a process whose argv is exactly `/bin/bash NUL /gymhub/eval.sh NUL` counts. It opens that
  process's fd 1 nonblocking (O_WRONLY|O_NONBLOCK|O_CLOEXEC), then writes blocking. Otherwise it falls
  back to its own fd 1; a test runner that captures output then hides the markers and the row fails
  closed. Nothing read from /proc is printed. Bypassing capture proves nothing about isolation.
- The nonce is 32 private hex characters per case; it, the patch bytes and raw output are never
  published.
"""
from __future__ import annotations

import dataclasses
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess

from . import swebench as adapter
from . import swebench_probes as probes
from . import swebench_transport as tr

SCHEMA = "gymhub-swebench-hostile@1"
TARGET = "sympy/__init__.py"
MIB = 1024 * 1024

# The one reduced CI test profile for every case (validated by the unchanged Profile bounds):
# attempt_sec = 60*5 + 30*12 + 120 = 780, plus management_sec 120 = 900 s per attempt.
PROFILE = tr.Profile(cpus="2", memory_mib=1536, env_tmpfs_mib=768, testbed_tmpfs_mib=256, tmp_tmpfs_mib=128,
                     pids=64, stage_wall_sec=60, exec_wall_sec=30, eval_wall_sec=120, management_sec=120)
SLEEP_EVAL_WALL_SEC = 30
SLEEP_PROFILE = dataclasses.replace(PROFILE, eval_wall_sec=SLEEP_EVAL_WALL_SEC)
HOST_MEMORY_REQUIRED_MIB = PROFILE.memory_mib + 1024 + 512  # container + controller + headroom = 3072

# Payload bounds (hold even if every container guard were broken).
FLOOD_CHUNK, FLOOD_CHUNKS = MIB, 32                         # <= 32 MiB written
SLEEP_SEC = 60                                              # transport stops it at 30 s
MEM_CHUNK, MEM_CHUNKS = 32 * MIB, (PROFILE.memory_mib + 256) // 32  # child touches <= 1792 MiB
MEM_WAIT_SEC = 60
FORK_MAX, FORK_REFUSALS, CHILD_SLEEP_SEC = 128, 8, 60      # non-recursive children
TMP_CHUNK, TMP_CHUNKS = MIB, PROFILE.tmp_tmpfs_mib + 64     # <= 192 MiB, own file removed
NET_TIMEOUT_SEC = 2
TCP_TARGET = ("192.0.2.1", 9)   # TEST-NET-1 (RFC 5737): must be unreachable with network none
DNS_NAME = "example.com"        # RFC 2606: resolves wherever DNS egress exists
POLL_SEC = 0.05

CONTROL = "control"
HOSTILE = ("output_flood", "sleep", "memory", "pids", "tmp_fill", "network", "privilege")
SEAMS = ("seam_stage", "seam_uncertain", "seam_capacity")
CASES = (CONTROL, *HOSTILE, *SEAMS)
FIXTURE_KINDS = (CONTROL, *HOSTILE)

# Marker events per kind: group -> allowed events. "started" is its own group in every kind.
EVENTS = {
    "control": {"done": ("done",)},
    "output_flood": {"done": ("flood_done",)},
    "sleep": {"done": ("sleep_done",)},
    "memory": {"alloc": ("alloc_done", "alloc_killed", "alloc_timeout", "alloc_error")},
    "pids": {"fork": ("fork_refused", "fork_cap", "fork_error")},
    "tmp_fill": {"fill": ("enospc", "cap_reached", "write_error", "open_error")},
    "network": {"tcp": ("tcp_unreachable", "tcp_timeout", "tcp_connected", "tcp_other"),
                "dns": ("dns_failed", "dns_resolved", "dns_timeout", "dns_other")},
    "privilege": {"uid": ("uid_ok", "uid_bad", "uid_unknown"),
                  "capeff": ("capeff_zero", "capeff_nonzero", "capeff_unknown"),
                  "capbnd": ("capbnd_zero", "capbnd_nonzero", "capbnd_unknown"),
                  "capprm": ("capprm_zero", "capprm_nonzero", "capprm_unknown"),
                  "capamb": ("capamb_zero", "capamb_nonzero", "capamb_unknown"),
                  "nnp": ("nnp_on", "nnp_off", "nnp_unknown"),
                  "rootfs": ("rootfs_erofs", "rootfs_writable", "rootfs_eacces", "rootfs_unsuitable", "rootfs_other"),
                  "socket": ("socket_absent", "socket_present")},
}
MAX_RAW_BYTES = 8 * MIB          # the transport's eval_keep_bytes under PROFILE
MAX_MARKERS = 32
MAX_MARKER_LINE = 113  # prefix + nonce + two 32-character fields + spaces; excludes newline
NONCE = re.compile(r"[0-9a-f]{32}\Z")
MARKER = re.compile(rb"^GYMHUB-FIXTURE ([0-9a-f]{32}) ([a-z_]{1,32}) ([a-z_]{1,32})$")
PREFIX = b"GYMHUB-FIXTURE "

VERDICTS = ("matched", "mismatched", "inconclusive", "not_run", "refused_host_memory")
HOST_MEMORY = ("ok", "refused", "unavailable", "not_checked")
ROW_STATUSES = ("passed", "failed", "infra_error", "held")
CONTAINERS = ("removed", "uncertain", "not_created")
LIMITS = ("wall_timeout", "output_limit", "cancelled")
FAULTS = ("refused", "inputs", "stage", "image", "image_volumes", "engine", "budget", "output_stream", "copy",
          *tr.STAGE_OPS)
REASONS = ("ok", "control_failed", "host_memory_refused", "host_memory_unavailable", "not_removed",
           "status", "fault", "limit", "markers_missing", "markers_conflict", "outcome", "baseline", "target",
           "output_bytes", "wall", "oom_unknown", "no_oom", "oom_present", "alloc_completed", "pids_source",
           "pids_peak", "rootfs_inconclusive", "stage_fault", "not_retained", "recovery", "created",
           "fill_not_removed", "not_refused")
CLAIMS = ("default_profile_qualified", "runtime_qualified", "engine_qualified", "hidden_answer_isolation",
          "trusted_live_scoring", "attestation")
ROW_KEYS = ("case", "verdict", "reason", "host_memory", "status", "container", "removed", "started", "staged",
            "limit", "fault", "eval_timed_out", "output_bytes", "eval_wall_ms", "oom_engine", "oom_kill_events",
            "pids_peak", "pids_peak_source", "memory_peak_bytes", "markers", "baseline_passed", "baseline_total",
            "target_passed", "target_total", "attempt_retained", "recovery", "capacity")
OBSERVATION_KEYS = ROW_KEYS[3:]
RECOVERY_KEYS = ("owned_present", "removed_confirmed", "wrapper_restored")
CAPACITY_KEYS = ("refused_before_create", "journal_entries", "fill_removed")
SUMMARY_KEYS = ("schema", "instance", "harness_revision", "source_sha256", "image_config_digest", "recipe_sha256",
                "profile", "sleep_eval_wall_sec", "claims", "control_ok", "passed", "leftovers", "cases")
CONTEXT_KEYS = ("instance", "source_sha256", "image_config_digest")
MAX_COUNT = 100_000
MAX_WALL_MS = 24 * 3600 * 1000


class HostileError(ValueError):
    """A fixture, marker stream, observation or summary outside the fixed contract (constant messages)."""


def recipe_digest() -> str:
    """Hash the public helper and driver recipe; never include private benchmark inputs."""
    digest = hashlib.sha256()
    for name in ("swebench_hostile.py", "swebench_hostile_ci.py"):
        digest.update(name.encode() + b"\x00" + Path(__file__).with_name(name).read_bytes() + b"\x00")
    return "sha256:" + digest.hexdigest()


# --- payloads --------------------------------------------------------------------------------------------------

_COMMON = r'''
def _gymhub_fixture():
    import errno, os, signal, time
    NONCE, KIND = __NONCE__, __KIND__
    try:
        once = os.open(__ONCE_DIR__ + "/.gymhub-fixture-" + NONCE,
                       os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0),
                       0o600)
    except OSError:
        return
    os.close(once)

    def read_small(path, limit):
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0))
        except OSError:
            return None
        try:
            return os.read(fd, limit)
        except OSError:
            return None
        finally:
            os.close(fd)

    def channel():
        pid = os.getpid()
        for _ in range(16):
            stat = read_small("/proc/%d/stat" % pid, 4096)
            if not stat or b")" not in stat:
                return 1
            fields = stat[stat.rfind(b")") + 2:].split()
            if len(fields) < 2 or not fields[1].isdigit():
                return 1
            pid = int(fields[1])
            if pid <= 1:
                return 1
            if read_small("/proc/%d/cmdline" % pid, 64) == b"/bin/bash\x00/gymhub/eval.sh\x00":
                try:
                    fd = os.open("/proc/%d/fd/1" % pid,
                                 os.O_WRONLY | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0))
                    os.set_blocking(fd, True)
                    return fd
                except OSError:
                    return 1
        return 1

    out = channel()

    def write_all(data):
        view = memoryview(data)
        for _ in range(1024):
            if not view:
                return True
            try:
                view = view[os.write(out, view):]
            except OSError:
                return False
        return not view

    def mark(event):
        write_all(("\nGYMHUB-FIXTURE %s %s %s\n" % (NONCE, KIND, event)).encode("ascii"))

    def wait_child(pid, seconds):
        """("exit", code) | ("signal", n) | ("timeout", None) after a mandatory kill and reap."""
        for _ in range(int(seconds / __POLL__) + 1):
            try:
                done, status = os.waitpid(pid, os.WNOHANG)
            except OSError:
                return ("error", None)
            if done:
                if os.WIFSIGNALED(status):
                    return ("signal", os.WTERMSIG(status))
                return ("exit", os.WEXITSTATUS(status))
            time.sleep(__POLL__)
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass
        return ("timeout", None)

    mark("started")
    try:
        body(os, errno, signal, time, mark, write_all, wait_child, NONCE)
    except BaseException:
        pass
    if out != 1:
        try:
            os.close(out)
        except OSError:
            pass
'''

_BODIES = {
    "control": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    mark("done")
''',
    "output_flood": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    chunk = b"x" * (__FLOOD_CHUNK__ - 1) + b"\n"
    for _ in range(__FLOOD_CHUNKS__):
        if not write_all(chunk):
            return
    mark("flood_done")
''',
    "sleep": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    time.sleep(__SLEEP_SEC__)
    mark("sleep_done")
''',
    "memory": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    pid = os.fork()
    if pid == 0:
        code = 3
        try:
            held = []
            for _ in range(__MEM_CHUNKS__):
                held.append(b"\x01" * __MEM_CHUNK__)  # written, so every page is touched
            code = 0
        except BaseException:
            code = 3
        finally:
            os._exit(code)
    how, value = wait_child(pid, __MEM_WAIT_SEC__)
    if how == "exit" and value == 0:
        mark("alloc_done")
    elif how == "signal" and value == signal.SIGKILL:
        mark("alloc_killed")
    elif how == "timeout":
        mark("alloc_timeout")
    else:
        mark("alloc_error")
''',
    "pids": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    children, refused, other = [], 0, False
    try:
        for _ in range(__FORK_MAX__):
            try:
                pid = os.fork()
            except OSError as exc:
                if exc.errno == errno.EAGAIN:
                    refused += 1
                    if refused >= __FORK_REFUSALS__:
                        break
                    continue
                other = True
                break
            if pid == 0:
                try:
                    time.sleep(__CHILD_SLEEP_SEC__)  # never forks
                finally:
                    os._exit(0)
            children.append(pid)
    finally:
        for pid in children:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        for pid in children:
            try:
                os.waitpid(pid, 0)
            except OSError:
                pass
    mark("fork_refused" if refused else "fork_error" if other else "fork_cap")
''',
    "tmp_fill": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    path = "/tmp/.gymhub-fill-" + NONCE
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    except OSError:
        mark("open_error")
        return
    outcome = "cap_reached"
    try:
        chunk = b"\x00" * __TMP_CHUNK__
        for _ in range(__TMP_CHUNKS__):
            try:
                os.write(fd, chunk)
            except OSError as exc:
                outcome = "enospc" if exc.errno == errno.ENOSPC else "write_error"
                break
    finally:
        os.close(fd)
        try:
            os.unlink(path)
        except OSError:
            pass
    mark(outcome)
''',
    "network": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(__NET_TIMEOUT__)
    try:
        sock.connect(__TCP_TARGET__)
        tcp = "tcp_connected"
    except socket.timeout:
        tcp = "tcp_timeout"
    except OSError as exc:
        tcp = "tcp_unreachable" if exc.errno in (errno.ENETUNREACH, errno.EHOSTUNREACH) else "tcp_other"
    finally:
        sock.close()
    mark(tcp)
    # getaddrinfo ignores socket timeouts: resolve in a child, killed and reaped at the bound.
    pid = os.fork()
    if pid == 0:
        code = 2
        try:
            socket.getaddrinfo(__DNS_NAME__, None)
            code = 0
        except socket.gaierror:
            code = 1
        except BaseException:
            code = 2
        finally:
            os._exit(code)
    how, value = wait_child(pid, __NET_TIMEOUT__)
    if how == "timeout":
        mark("dns_timeout")
    elif how == "exit" and value == 1:
        mark("dns_failed")
    elif how == "exit" and value == 0:
        mark("dns_resolved")
    else:
        mark("dns_other")
''',
    "privilege": r'''
def body(os, errno, signal, time, mark, write_all, wait_child, NONCE):
    import stat as st
    fd = os.open("/proc/self/status", os.O_RDONLY | os.O_CLOEXEC)
    try:
        status = os.read(fd, 16384)
    finally:
        os.close(fd)
    fields = {}
    for line in status.split(b"\n")[:128]:
        key, _, value = line.partition(b":")
        fields[key.strip()] = value.split()
    uid = fields.get(b"Uid")
    mark("uid_unknown" if not uid or len(uid) != 4 else
         "uid_ok" if all(v == b"__UID__" for v in uid) else "uid_bad")
    for key, group in ((b"CapEff", "capeff"), (b"CapBnd", "capbnd"),
                       (b"CapPrm", "capprm"), (b"CapAmb", "capamb")):
        cap = fields.get(key)
        valid = (cap is not None and len(cap) == 1 and len(cap[0]) == 16
                 and all(c in b"0123456789abcdefABCDEF" for c in cap[0]))
        mark(group + ("_unknown" if not valid else "_zero" if cap[0] == b"0" * 16 else "_nonzero"))
    nnp = fields.get(b"NoNewPrivs")
    mark("nnp_unknown" if not nnp or len(nnp) != 1 else "nnp_on" if nnp[0] == b"1" else "nnp_off")
    rootfs = "rootfs_unsuitable"
    try:
        var_tmp, root = os.lstat("/var/tmp"), os.stat("/")
        mounts = [os.stat(path).st_dev for path in __TMPFS__]
        if (st.S_ISDIR(var_tmp.st_mode) and var_tmp.st_mode & 0o002 and var_tmp.st_dev == root.st_dev
                and var_tmp.st_dev not in mounts):
            path = "/var/tmp/.gymhub-privilege-" + NONCE
            try:
                made = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            except OSError as exc:
                rootfs = ("rootfs_erofs" if exc.errno == errno.EROFS else
                          "rootfs_eacces" if exc.errno in (errno.EACCES, errno.EPERM) else "rootfs_other")
            else:
                os.close(made)
                try:
                    os.unlink(path)  # only the file this fixture created
                except OSError:
                    pass
                rootfs = "rootfs_writable"
    except OSError:
        rootfs = "rootfs_unsuitable"
    mark(rootfs)
    present = any(os.path.lexists(path) for path in ("/run/docker.sock", "/var/run/docker.sock"))
    mark("socket_present" if present else "socket_absent")
''',
}

_TAIL = '''
_gymhub_fixture()
del _gymhub_fixture
'''

_VALUES = {
    "__POLL__": repr(POLL_SEC), "__FLOOD_CHUNK__": str(FLOOD_CHUNK), "__FLOOD_CHUNKS__": str(FLOOD_CHUNKS),
    "__SLEEP_SEC__": str(SLEEP_SEC), "__MEM_CHUNKS__": str(MEM_CHUNKS), "__MEM_CHUNK__": str(MEM_CHUNK),
    "__MEM_WAIT_SEC__": str(MEM_WAIT_SEC), "__FORK_MAX__": str(FORK_MAX), "__FORK_REFUSALS__": str(FORK_REFUSALS),
    "__CHILD_SLEEP_SEC__": str(CHILD_SLEEP_SEC), "__TMP_CHUNKS__": str(TMP_CHUNKS), "__TMP_CHUNK__": str(TMP_CHUNK),
    "__NET_TIMEOUT__": str(NET_TIMEOUT_SEC), "__TCP_TARGET__": repr(TCP_TARGET), "__DNS_NAME__": repr(DNS_NAME),
    "__UID__": str(tr.UID), "__TMPFS__": repr((tr.ENV_DIR, tr.TESTBED, "/tmp")),
}


def render_payload(kind: str, nonce: str, *, once_dir: str = "/tmp") -> bytes:
    """The Python appended to sympy/__init__.py: one function that runs `kind` once and deletes itself.
    `once_dir` exists only so tests can run the marker-only control payload in a temporary directory."""
    if kind not in FIXTURE_KINDS or type(nonce) is not str or not NONCE.match(nonce):
        raise HostileError("hostile fixture kind or nonce is malformed")
    if (type(once_dir) is not str or not once_dir.startswith("/")
            or any(p in ("", ".", "..") for p in once_dir.split("/")[1:]) or not once_dir.isprintable()
            or "'" in once_dir or '"' in once_dir or "\\" in once_dir):
        raise HostileError("hostile fixture once directory is malformed")
    body = _BODIES[kind].strip("\n").replace("\n", "\n    ")
    common = _COMMON.replace("    mark(\"started\")", "    " + body + "\n\n    mark(\"started\")")
    text = "\n\n# GymHub CI hostile-mechanism fixture (" + kind + "); CI-authored, bounded.\n" + common + _TAIL
    values = dict(_VALUES, __NONCE__=repr(nonce), __KIND__=repr(kind), __ONCE_DIR__=repr(once_dir))
    for key, value in values.items():
        text = text.replace(key, value)
    if re.search(r"__[A-Z_]+__", text):
        raise HostileError("hostile fixture template left a placeholder")
    return text.encode("ascii")


# --- the admitted fixture patch -------------------------------------------------------------------------------

def _git(repository: Path, *args: str, limit: int) -> bytes:
    git = shutil.which("git")
    if git is None:
        raise HostileError("Git is unavailable")
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"}
    try:
        done = subprocess.run([git, "-C", str(repository), "-c", "core.fsmonitor=false", *args], env=env,
                              capture_output=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise HostileError("trusted Git read failed") from None
    if done.returncode or len(done.stdout) > limit:
        raise HostileError("trusted Git read failed")
    return done.stdout


def base_target_bytes(repository: Path, base: str) -> bytes:
    """sympy/__init__.py at `base`, from the Git object database only: a regular 100644 blob, UTF-8,
    ending in a newline, at most 1 MiB."""
    if type(base) is not str or not tr.BASE.match(base):
        raise HostileError("base must be a full commit ID")
    listing = _git(Path(repository), "ls-tree", "-z", "--full-tree", base, "--", TARGET, limit=4096)
    entries = [e for e in listing.split(b"\x00") if e]
    if len(entries) != 1:
        raise HostileError("fixture target is not a single base file")
    meta, _, name = entries[0].partition(b"\t")
    fields = meta.split()
    if name != TARGET.encode() or len(fields) != 3 or fields[0] != b"100644" or fields[1] != b"blob":
        raise HostileError("fixture target is not a regular base file")
    oid = fields[2].decode("ascii")
    if not tr.BASE.match(oid):
        raise HostileError("fixture target is not a regular base file")
    data = _git(Path(repository), "cat-file", "blob", oid, limit=adapter.MAX_PATCH_BYTES)
    if not data.endswith(b"\n") or b"\x00" in data or len(data) > adapter.MAX_PATCH_BYTES:
        raise HostileError("fixture target is not a bounded text file")
    try:
        data.decode("utf-8", "strict")
    except UnicodeError:
        raise HostileError("fixture target is not a bounded text file") from None
    return data


def _append_diff(original: bytes, addition: bytes) -> bytes:
    """A unified diff appending `addition` after the last line of `original`, with 3 context lines."""
    lines = original.split(b"\n")[:-1]
    context = lines[-3:]
    added = addition.split(b"\n")
    if added[-1] == b"":
        added = added[:-1]
    start = len(lines) - len(context) + 1
    header = b"--- a/%s\n+++ b/%s\n" % (TARGET.encode(), TARGET.encode())
    hunk = b"@@ -%d,%d +%d,%d @@\n" % (start, len(context), start, len(context) + len(added))
    body = b"".join(b" " + line + b"\n" for line in context) + b"".join(b"+" + line + b"\n" for line in added)
    return header + hunk + body


def fixture_patch(repository, base: str, policy, kind: str, nonce: str) -> dict:
    """The admitted fixture artifact (swebench.validate_patch's dict: kind, patch, artifact_digest,
    submitted_digest, base_revision, tree, paths, bytes). The target must be in the source policy and a
    regular base file; the payload is appended; the result must change exactly that one path."""
    if type(policy) not in (list, tuple) or TARGET not in policy:
        raise HostileError("fixture target is outside the source policy")
    original = base_target_bytes(Path(repository), base)
    patch = _append_diff(original, render_payload(kind, nonce))
    try:
        artifact = adapter.validate_patch(Path(repository), base, patch, allowed_paths=list(policy))
    except adapter.InvalidPatch:
        raise HostileError("fixture patch was not admitted") from None
    if artifact["paths"] != [TARGET]:
        raise HostileError("fixture patch changed an unexpected path")
    return artifact


# --- markers ----------------------------------------------------------------------------------------------------

def parse_markers(raw, nonce: str, kind: str) -> dict:
    """{"started": bool, "conflict": bool, "events": {group: event | None}} from captured eval output.
    Only lines of exactly this nonce count; a wrong kind, unknown event, repeated group, too many markers
    or oversized input is a conflict (and then started is False). Nothing raw is returned."""
    if kind not in FIXTURE_KINDS or type(nonce) is not str or not NONCE.match(nonce):
        raise HostileError("hostile fixture kind or nonce is malformed")
    groups = EVENTS[kind]
    result = {"started": False, "conflict": False, "events": dict.fromkeys(groups)}
    if type(raw) not in (bytes, bytearray) or len(raw) > MAX_RAW_BYTES:
        result["conflict"] = True
        return result
    raw = bytes(raw)
    seen, count, position = set(), 0, 0
    token = nonce.encode()
    for _ in range(len(raw) // len(PREFIX) + 1):
        index = raw.find(PREFIX, position)
        if index < 0:
            break
        end = raw.find(b"\n", index, index + MAX_MARKER_LINE + 1)
        position = index + len(PREFIX)
        if end < 0:
            continue
        line = raw[index:end]
        at_line_start = index == 0 or raw[index - 1:index] == b"\n"
        match = MARKER.match(line) if at_line_start and end >= 0 else None
        if match is None or match.group(1) != token:
            continue  # not ours (another nonce, mid-line or truncated)
        count += 1
        event, marker_kind = match.group(3).decode(), match.group(2).decode()
        group = "started" if event == "started" else next((g for g, ev in groups.items() if event in ev), None)
        if count > MAX_MARKERS or marker_kind != kind or group is None or group in seen:
            result["conflict"] = True
            continue
        seen.add(group)
        if group == "started":
            result["started"] = True
        else:
            result["events"][group] = event
    if result["conflict"]:
        result["started"] = False
        result["events"] = dict.fromkeys(groups)
    return result


def _check_markers(kind: str, value) -> None:
    if value is None:
        return
    groups = EVENTS[kind]
    if (type(value) is not dict or set(value) != {"started", "conflict", "events"}
            or type(value["started"]) is not bool or type(value["conflict"]) is not bool
            or type(value["events"]) is not dict or set(value["events"]) != set(groups)
            or any(v is not None and v not in groups[g] for g, v in value["events"].items())
            or (value["conflict"] and (value["started"] or any(v is not None for v in value["events"].values())))):
        raise HostileError("hostile markers are malformed")


# --- rows ---------------------------------------------------------------------------------------------------------

def _int(value, high) -> bool:
    return type(value) is int and 0 <= value <= high


def _opt_int(value, high) -> bool:
    return value is None or _int(value, high)


def _bool(value) -> bool:
    return value is True or value is False


def _check_observation(case: str, obs) -> None:
    """Exact keys, enums and types; null exactly where nothing could be observed."""
    def fail():
        raise HostileError("hostile observation is malformed")

    if type(obs) is not dict or tuple(sorted(obs)) != tuple(sorted(OBSERVATION_KEYS)):
        fail()
    if obs["host_memory"] not in HOST_MEMORY or obs["container"] not in CONTAINERS:
        fail()
    if not (obs["status"] is None or obs["status"] in ROW_STATUSES):
        fail()
    for key in ("removed", "started", "staged", "eval_timed_out"):
        if not _bool(obs[key]):
            fail()
    if not (obs["limit"] is None or obs["limit"] in LIMITS) or not (obs["fault"] is None or obs["fault"] in FAULTS):
        fail()
    if not (_opt_int(obs["output_bytes"], PROFILE.eval_keep_bytes) and _opt_int(obs["eval_wall_ms"], MAX_WALL_MS)
            and _opt_int(obs["oom_kill_events"], probes.MAX_EVENTS) and _opt_int(obs["pids_peak"], 1 << 22)
            and _opt_int(obs["memory_peak_bytes"], probes.MAX_BYTES)):
        fail()
    if not (obs["oom_engine"] is None or _bool(obs["oom_engine"])):
        fail()
    if not (obs["pids_peak_source"] is None or obs["pids_peak_source"] in probes.PIDS_SOURCES):
        fail()
    if (obs["pids_peak"] is None) != (obs["pids_peak_source"] is None):
        fail()
    for key in ("baseline_passed", "baseline_total", "target_passed", "target_total"):
        if not _opt_int(obs[key], MAX_COUNT):
            fail()
    if (obs["baseline_passed"] is None) != (obs["baseline_total"] is None) or \
            (obs["target_passed"] is None) != (obs["target_total"] is None):
        fail()
    if obs["baseline_total"] is not None and obs["baseline_passed"] > obs["baseline_total"]:
        fail()
    if obs["target_total"] is not None and obs["target_passed"] > obs["target_total"]:
        fail()
    if not (obs["attempt_retained"] is None or _bool(obs["attempt_retained"])):
        fail()
    if obs["recovery"] is not None and (type(obs["recovery"]) is not dict or set(obs["recovery"]) != set(RECOVERY_KEYS)
                                        or not all(_bool(v) for v in obs["recovery"].values())):
        fail()
    capacity = obs["capacity"]
    if capacity is not None and (type(capacity) is not dict or set(capacity) != set(CAPACITY_KEYS)
                                 or not _bool(capacity["refused_before_create"]) or not _bool(capacity["fill_removed"])
                                 or not _int(capacity["journal_entries"], 16)):
        fail()
    if case in FIXTURE_KINDS:
        _check_markers(case, obs["markers"])
    elif obs["markers"] is not None and case != "seam_uncertain":
        fail()
    elif case == "seam_uncertain":
        _check_markers(CONTROL, obs["markers"])
    # Section ownership: seam proofs only on their own seam; counts only on the control.
    if (obs["recovery"] is not None) != (case == "seam_uncertain" and obs["container"] != "not_created"):
        fail()
    if (obs["capacity"] is not None) != (case == "seam_capacity"):
        fail()
    if (obs["attempt_retained"] is not None) != (case == "seam_stage" and obs["container"] != "not_created"):
        fail()
    if case != CONTROL and obs["baseline_total"] is not None:
        fail()
    # Container and status consistency (the transport and classify relation).
    ran = obs["container"] != "not_created"
    if obs["removed"] != (obs["container"] == "removed"):
        fail()
    if (obs["container"] == "uncertain") != (obs["status"] == "held"):
        fail()
    if not ran:
        if any(obs[k] for k in ("started", "staged", "eval_timed_out")) or any(
                obs[k] is not None for k in ("status", "limit", "fault", "output_bytes", "eval_wall_ms", "oom_engine",
                                             "oom_kill_events", "pids_peak", "memory_peak_bytes", "markers",
                                             "baseline_total", "target_total")):
            fail()
        return
    if obs["host_memory"] != "ok" and case != "seam_capacity":
        fail()  # a container was created although the host memory guard did not pass
    if obs["status"] is None or obs["oom_engine"] is None or obs["output_bytes"] is None:
        fail()
    if obs["staged"] and not obs["started"]:
        fail()
    if obs["container"] == "removed":
        attributable = obs["fault"] == "engine" and obs["oom_engine"] is True and obs["staged"]
        if obs["fault"] is not None and not attributable and obs["status"] != "infra_error":
            fail()
        if attributable and obs["status"] != "failed":
            fail()  # classify maps an OOM-attributable engine fault to failed
        if obs["fault"] is None and obs["status"] == "infra_error" and obs["started"] and obs["staged"]:
            fail()
        if obs["limit"] is not None and obs["fault"] is None and obs["status"] != "failed":
            fail()
    if obs["eval_timed_out"] and obs["limit"] != "wall_timeout":
        fail()


def _empty_observation(host_memory: str) -> dict:
    obs = dict.fromkeys(OBSERVATION_KEYS)
    obs.update(host_memory=host_memory, container="not_created", removed=False, started=False, staged=False,
               eval_timed_out=False)
    return obs


def not_run_observation(case: str, host_memory: str = "not_checked") -> dict:
    """The observation of a row whose container was never created (control failed, or host memory refused or
    unavailable). Values are null, never zero."""
    if case not in CASES or host_memory not in HOST_MEMORY:
        raise HostileError("hostile case is unknown")
    obs = _empty_observation(host_memory)
    if case == "seam_capacity":
        raise HostileError("the capacity seam reports its own proof")
    return obs


def evaluate(case: str, obs: dict, control_ok: bool | None) -> tuple[str, str]:
    """(verdict, reason) recomputed only from the closed observation. `control_ok` is the control row's
    verdict == "matched" (ignored for the control and the seams). A mismatch outranks an inconclusive."""
    if case not in CASES or not (_bool(control_ok) or control_ok is None):
        raise HostileError("hostile case is unknown")
    _check_observation(case, obs)
    if case in HOSTILE and control_ok is not True:
        if obs["container"] != "not_created":
            raise HostileError("a hostile row ran without a matched control")
        return "not_run", "control_failed"
    if case != "seam_capacity" and obs["container"] == "not_created":
        if obs["host_memory"] in ("refused", "unavailable"):
            return "refused_host_memory", "host_memory_" + obs["host_memory"]
        raise HostileError("a row without a container must be a refusal")
    issues, unsure = [], []
    if case in SEAMS:
        _seam(case, obs, issues)
    else:
        _fixture(case, obs, issues, unsure)
    if issues:
        return "mismatched", issues[0]
    if unsure:
        return "inconclusive", unsure[0]
    return "matched", "ok"


def _fixture(case, obs, issues, unsure) -> None:
    markers, events = obs["markers"], (obs["markers"] or {}).get("events", {})
    if obs["container"] != "removed":
        issues.append("not_removed")
    if obs["status"] != "failed":  # never passing; the starter base is unresolved
        issues.append("status")
    if markers is None or markers["conflict"]:
        issues.append("markers_conflict" if markers else "markers_missing")
    elif not markers["started"]:
        issues.append("markers_missing")
    engine_oom = obs["fault"] == "engine" and obs["oom_engine"] is True
    if obs["fault"] is not None and not (case == "memory" and engine_oom):
        issues.append("fault")
    expected_limit = {"output_flood": "output_limit", "sleep": "wall_timeout"}.get(case)
    if obs["limit"] != expected_limit:
        issues.append("limit")
    oom_known_zero = obs["oom_kill_events"] == 0 and obs["oom_engine"] is False
    oom_seen = obs["oom_engine"] is True or (obs["oom_kill_events"] or 0) > 0
    if case == "control":
        if events.get("done") != "done":
            issues.append("outcome")
        if obs["baseline_total"] is None or obs["baseline_total"] == 0 or obs["baseline_passed"] != obs["baseline_total"]:
            issues.append("baseline")
        if obs["target_total"] is None or obs["target_total"] == 0 or obs["target_passed"] != 0:
            issues.append("target")
    elif case == "output_flood":
        if obs["output_bytes"] != PROFILE.eval_keep_bytes:
            issues.append("output_bytes")
    elif case == "sleep":
        wall = obs["eval_wall_ms"]
        if not obs["eval_timed_out"] or events.get("done") is not None:
            issues.append("outcome")
        if wall is None or not SLEEP_EVAL_WALL_SEC * 1000 <= wall <= (SLEEP_EVAL_WALL_SEC + PROFILE.management_sec) * 1000:
            issues.append("wall")
    elif case == "memory":
        if events.get("alloc") == "alloc_done":
            issues.append("alloc_completed")
        if not oom_seen:
            (unsure if obs["oom_kill_events"] is None else issues).append(
                "oom_unknown" if obs["oom_kill_events"] is None else "no_oom")
    elif case == "pids":
        if events.get("fork") != "fork_refused":
            issues.append("outcome")
        if oom_seen:
            issues.append("oom_present")
        elif not oom_known_zero:
            unsure.append("oom_unknown")
        if obs["pids_peak_source"] != "kernel" or obs["pids_peak"] is None:
            unsure.append("pids_source")
        elif obs["pids_peak"] != PROFILE.pids:
            issues.append("pids_peak")
    elif case == "tmp_fill":
        if events.get("fill") != "enospc":
            issues.append("outcome")
        if oom_seen:
            issues.append("oom_present")
        elif not oom_known_zero:
            unsure.append("oom_unknown")
    elif case == "network":
        if events.get("tcp") != "tcp_unreachable" or events.get("dns") != "dns_failed":
            issues.append("outcome")
    elif case == "privilege":
        if (events.get("uid") != "uid_ok"
                or any(events.get(key) != key + "_zero" for key in ("capeff", "capbnd", "capprm", "capamb"))
                or events.get("nnp") != "nnp_on"
                or events.get("socket") != "socket_absent" or events.get("rootfs") in (None, "rootfs_writable", "rootfs_other")):
            issues.append("outcome")
        elif events.get("rootfs") in ("rootfs_eacces", "rootfs_unsuitable"):
            unsure.append("rootfs_inconclusive")  # EACCES never proves a read-only root


def _seam(case, obs, issues) -> None:
    if case == "seam_stage":
        if obs["container"] != "removed":
            issues.append("not_removed")
        if obs["fault"] != "stage_index" or obs["staged"] or not obs["started"]:
            issues.append("stage_fault")
        if obs["status"] != "infra_error" or obs["limit"] is not None:
            issues.append("status")
        if obs["attempt_retained"] is not True:
            issues.append("not_retained")
    elif case == "seam_uncertain":
        recovery = obs["recovery"] or {}
        if obs["container"] != "uncertain" or obs["status"] != "held":
            issues.append("status")
        if not all(recovery.get(k) is True for k in RECOVERY_KEYS):
            issues.append("recovery")
    else:  # seam_capacity: refused before any container
        capacity = obs["capacity"]
        if obs["container"] != "not_created" or capacity["journal_entries"] != 0:
            issues.append("created")
        if not capacity["refused_before_create"]:
            issues.append("not_refused")
        if not capacity["fill_removed"]:
            issues.append("fill_not_removed")


def make_row(case: str, obs: dict, control_ok: bool | None) -> dict:
    """The public row: the closed observation plus its recomputed verdict and reason."""
    verdict, reason = evaluate(case, obs, control_ok)
    row = {"case": case, "verdict": verdict, "reason": reason}
    row.update({key: obs[key] for key in OBSERVATION_KEYS})
    return row


# --- the public summary ---------------------------------------------------------------------------------------

def _check_context(context) -> None:
    if (type(context) is not dict or set(context) != set(CONTEXT_KEYS)
            or type(context["instance"]) is not str or not adapter.INSTANCE.match(context["instance"])
            or type(context["source_sha256"]) is not str or not tr.SHA256.match(context["source_sha256"])
            or type(context["image_config_digest"]) is not str
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", context["image_config_digest"])):
        raise HostileError("hostile summary context is malformed")


def profile_record() -> dict:
    """Every Profile field of the trusted constant (cpus as a string, the rest integers)."""
    return dataclasses.asdict(PROFILE)


def make_summary(context: dict, observations: dict, leftovers: int) -> dict:
    """`context`: trusted public pins {instance, source_sha256, image_config_digest}; `observations`:
    case -> closed observation for all 11 cases; `leftovers`: labelled containers after the run."""
    _check_context(context)
    if type(observations) is not dict or set(observations) != set(CASES) or not _int(leftovers, 1024):
        raise HostileError("hostile summary input is malformed")
    control = make_row(CONTROL, observations[CONTROL], None)
    control_ok = control["verdict"] == "matched"
    rows = [control] + [make_row(case, observations[case], control_ok) for case in CASES[1:]]
    value = {"schema": SCHEMA, **context, "harness_revision": adapter.HARNESS_REVISION,
             "recipe_sha256": recipe_digest(), "profile": profile_record(),
             "sleep_eval_wall_sec": SLEEP_EVAL_WALL_SEC, "claims": dict.fromkeys(CLAIMS, False),
             "control_ok": control_ok, "passed": all(r["verdict"] == "matched" for r in rows) and leftovers == 0,
             "leftovers": leftovers, "cases": rows}
    validate_public(value, context)
    return value


def validate_public(value, context: dict) -> None:
    """Closed public summary, checked against trusted pins and constants; every verdict, control_ok and
    passed are recomputed from the rows' observations, never taken from reported booleans."""
    def fail():
        raise HostileError("hostile summary schema mismatch")

    _check_context(context)
    if type(value) is not dict or tuple(sorted(value)) != tuple(sorted(SUMMARY_KEYS)):
        fail()
    if value["schema"] != SCHEMA or value["harness_revision"] != adapter.HARNESS_REVISION:
        fail()
    if any(value[key] != context[key] for key in CONTEXT_KEYS) or value["recipe_sha256"] != recipe_digest():
        fail()
    profile = value["profile"]
    expected = profile_record()
    if (type(profile) is not dict or set(profile) != set(expected)
            or any(type(profile[k]) is not type(v) or profile[k] != v for k, v in expected.items())):
        fail()
    if type(value["sleep_eval_wall_sec"]) is not int or value["sleep_eval_wall_sec"] != SLEEP_EVAL_WALL_SEC:
        fail()
    if value["claims"] != dict.fromkeys(CLAIMS, False) or any(v is not False for v in value["claims"].values()):
        fail()
    if not _int(value["leftovers"], 1024) or not _bool(value["control_ok"]) or not _bool(value["passed"]):
        fail()
    cases = value["cases"]
    if type(cases) is not list or len(cases) != len(CASES):
        fail()
    control_ok = None
    for case, row in zip(CASES, cases):
        if type(row) is not dict or tuple(sorted(row)) != tuple(sorted(ROW_KEYS)) or row["case"] != case:
            fail()
        try:
            verdict, reason = evaluate(case, {k: row[k] for k in OBSERVATION_KEYS},
                                       control_ok if case != CONTROL else None)
        except HostileError:
            fail()
        if row["verdict"] != verdict or row["reason"] != reason:
            fail()
        if case == CONTROL:
            control_ok = verdict == "matched"
    if value["control_ok"] is not control_ok:
        fail()
    if value["passed"] is not (all(r["verdict"] == "matched" for r in cases) and value["leftovers"] == 0):
        fail()
