"""One fresh Docker container per case for the native CPU functional verifier. A CI harness adapter.

This is NOT a qualified runtime (docs/design/arena/native.md, "Native verifier harness"): it has no
aggregate crash-surviving budget, no authenticated stop receipts, no qualified clock, no execution
ledger and no crash recovery. It exists so the verifier's isolation and failure handling run against a
real engine in CI.

    build_image()                       the minimal candidate image from exactly three files -> local image ID
    preflight(image)                    refuse unless the engine reports seccomp and the image ID is local
    Stage(root, solution)               the accepted bytes in a private, read-only, checked directory
    DockerSandbox(image, stage, limits) invoke(request) -> native_verifier.Invocation, one container per call
    verify_in_docker(...)               stage + preflight + native_verifier.verify + unstage
    leftovers()                         containers carrying this adapter's label (CI teardown)
    build_verifier_image()              the separate @2 verifier image (worker, codec, gymkit grader modules)
    VerifierContainer(image, journal)   one @2 `qualify` or `compare` per container (native_bounded.py),
                                        same lifecycle (_Lifecycle), fixed mounts per operation, frame on
                                        stdout, diagnostics drained and only counted

Each call:
1. records the container name (journal "planned") before anything can create it;
2. writes the request into a fresh private directory as one read-only file;
3. `docker create` with fixed arguments: uid 65534, no network, no capabilities, no-new-privileges, the
   engine's default seccomp profile, a read-only root, the staged solution and the request mounted
   read-only, a small noexec tmpfs, pids/memory/swap/CPU/file limits and no log driver. Only an
   acknowledged container ID counts as created (journal "created"). If `create` times out, fails or
   answers anything else, the daemon may still create the container later: the call raises
   CleanupUncertain (journal "uncertain") after a best-effort removal by name, and no outcome exists;
4. `docker start -a`, draining stdout (the response channel, at most one message) and stderr
   (diagnostics, retained up to 64 KiB) concurrently; at the wall deadline or on response overflow it
   kills the container;
5. always reaps the attach client and its reader threads, removes the container by ID and confirms with
   `docker inspect` that it is gone (journal "removed"); otherwise CleanupUncertain. Removing the
   container ends every process in its PID namespace.

No shell, no host or socket mounts beyond the two read-only directories, no environment from the host;
the candidate's exit code and resource counters are never read.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tarfile
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import native_slice
from . import native_verifier as nv
from .native_sandbox import frames, wire

LABEL = "gymhub.native-verifier"
PYTHON = "/usr/local/bin/python3"
BRIDGE_DIR = "/opt/gymhub-native"
SUBMISSION_DIR = "/submission"
SOLUTION_NAME = "solution.py"
REQUEST_DIR = "/request"
REQUEST_NAME = "request.json"
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}\Z")
CONTAINER = re.compile(r"gymhub-nv-[0-9a-f]{32}\Z")
CONTAINER_ID = re.compile(r"[0-9a-f]{64}\Z")
CPUS = re.compile(r"(?:[1-7](?:\.[0-9]{1,2})?|8(?:\.0{1,2})?)\Z")
BASE_IMAGE = "python:3.12-slim"  # a tag: production manifests still need a digest-pinned base
NUMPY_VERSION = "2.2.6"
DOCKER_TIMEOUT = 30.0  # each management call (create, kill, rm, inspect)
UNSAFE_PATH = re.compile(r"[,=\s\"']")  # characters --mount cannot carry literally

DOCKERFILE = f"""\
FROM {BASE_IMAGE}
RUN pip install --no-cache-dir --no-compile numpy=={NUMPY_VERSION} \\
 && python -m pip uninstall -y pip setuptools wheel \\
 && rm -rf /root/.cache
COPY wire.py bridge.py {BRIDGE_DIR}/
RUN chmod 0555 {BRIDGE_DIR} && chmod 0444 {BRIDGE_DIR}/wire.py {BRIDGE_DIR}/bridge.py
USER 65534:65534
WORKDIR /tmp
"""


class RuntimeFailure(RuntimeError):
    """The engine or the staged artifact failed: infrastructure, never the candidate's fault."""


class CleanupUncertain(RuntimeError):
    """A container may exist and its removal could not be confirmed. Hold it; record no outcome."""

    def __init__(self, name: str):
        super().__init__(f"removal of {name} could not be confirmed")
        self.name = name
        self.retained: list[Path] = []  # host paths kept because a held container may still use them


def _whole(value, low, high) -> bool:
    return type(value) is int and low <= value <= high


@dataclass(frozen=True)
class Limits:
    wall_sec: float = 10.0
    cpu_sec: int = 10
    memory_mb: int = 256
    pids: int = 64
    tmpfs_mb: int = 16
    nofile: int = 64
    cpus: str = "1"

    def __post_init__(self):
        wall = self.wall_sec
        ok = (type(wall) in (int, float) and 0 < wall <= nv.MAX_CASE_WALL_SEC
              and _whole(self.cpu_sec, 1, nv.MAX_CASE_WALL_SEC) and _whole(self.memory_mb, 64, 4096)
              and _whole(self.pids, 8, 1024) and _whole(self.tmpfs_mb, 1, 256) and _whole(self.nofile, 16, 1024)
              and type(self.cpus) is str and CPUS.match(self.cpus))
        if not ok:
            raise ValueError("sandbox limits outside the profile's bounds")


def _docker(*args: str, input: bytes | None = None, timeout: float = DOCKER_TIMEOUT) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], input=input, capture_output=True, timeout=timeout)


def available() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return _docker("info", timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def context_files() -> dict[str, bytes]:
    """The whole build context: the Dockerfile and the two sandbox files. Nothing else is sent."""
    here = Path(__file__).resolve().parent / "native_sandbox"
    return {"Dockerfile": DOCKERFILE.encode(), "wire.py": (here / "wire.py").read_bytes(),
            "bridge.py": (here / "bridge.py").read_bytes()}


def build_image(timeout: float = 1800) -> str:
    """Build the candidate image from an in-memory context; return its local image ID (sha256:...)."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, data in sorted(context_files().items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o444, 0
            tar.addfile(info, io.BytesIO(data))
    result = _docker("build", "-q", "-", input=out.getvalue(), timeout=timeout)
    image = result.stdout.decode("ascii", "replace").strip()
    if result.returncode != 0 or not IMAGE_ID.match(image):
        raise RuntimeFailure("candidate image build failed")
    return image


def preflight(image: str, *, deadline: float | None = None) -> dict:
    """The engine's security options and the image's presence by ID. Refuses (RuntimeFailure) without
    a seccomp profile, with an unconfined default, or when the image ID is not local. `deadline` (a
    time.monotonic() value) bounds both management calls together; none is started once it has passed."""
    if not IMAGE_ID.match(image or ""):
        raise RuntimeFailure("the image must be a local image ID (sha256:...)")

    def timeout(default: float) -> float:
        if deadline is None:
            return default
        left = deadline - time.monotonic()
        if left <= 0:
            raise RuntimeFailure("no time left for the engine preflight")
        return min(default, left)
    try:
        info = _docker("info", "--format", "{{json .SecurityOptions}}", timeout=timeout(60))
        found = _docker("image", "inspect", "--format", "{{.Id}}", image, timeout=timeout(DOCKER_TIMEOUT))
    except (OSError, subprocess.SubprocessError):
        raise RuntimeFailure("the Docker engine did not answer") from None
    try:
        options = json.loads(info.stdout) if info.returncode == 0 else None
    except ValueError:
        options = None
    if type(options) is not list or not any(type(o) is str and o.startswith("name=seccomp") for o in options):
        raise RuntimeFailure("the engine reports no seccomp profile")
    if any(type(o) is str and o.startswith("name=seccomp") and "profile=unconfined" in o for o in options):
        raise RuntimeFailure("the engine's default seccomp profile is unconfined")
    if found.returncode != 0 or found.stdout.decode("ascii", "replace").strip() != image:
        raise RuntimeFailure("the image is not present by that ID")
    return {"security_options": sorted(o for o in options if type(o) is str)}


def _read_only_dir(root: Path, prefix: str, name: str, data: bytes) -> Path:
    """A fresh directory under `root` holding one read-only file; the directory itself read-only."""
    directory = Path(root).resolve() / f"{prefix}-{uuid.uuid4().hex}"
    if UNSAFE_PATH.search(str(directory)):
        raise RuntimeFailure("staging path cannot be mounted literally")
    os.mkdir(directory, 0o700)
    try:  # all or nothing: a failed write leaves no directory behind
        path = directory / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.chmod(path, 0o444)
        os.chmod(directory, 0o555)
    except BaseException:
        native_slice.remove_tree(directory)
        raise
    return directory


def _remove_dir(directory: Path) -> None:
    """Remove a directory this adapter created, never following a link (native_slice.remove_tree)."""
    native_slice.remove_tree(directory)


class Stage:
    """The accepted solution bytes in a fresh private directory: one regular file, read-only, digest
    checked before every case. Containers see it read-only at /submission."""

    def __init__(self, root: Path, solution: bytes):
        if type(solution) is not bytes or len(solution) > nv.MAX_SOLUTION_BYTES:
            raise ValueError("not an accepted native solution artifact")
        self.digest = hashlib.sha256(solution).hexdigest()
        self.dir = _read_only_dir(root, "stage", SOLUTION_NAME, solution)

    def check(self) -> None:
        try:
            names = os.listdir(self.dir)
            info = os.lstat(self.dir / SOLUTION_NAME)
            data = (self.dir / SOLUTION_NAME).read_bytes() if stat.S_ISREG(info.st_mode) else b""
        except OSError:
            raise RuntimeFailure("staged artifact is unreadable") from None
        if (names != [SOLUTION_NAME] or not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o444
                or hashlib.sha256(data).hexdigest() != self.digest):
            raise RuntimeFailure("staged artifact changed")

    def remove(self) -> None:
        _remove_dir(self.dir)


class _Drain(threading.Thread):
    """Read a pipe to EOF in 64 KiB chunks, retaining at most `keep` bytes; never stop reading early."""

    def __init__(self, stream, keep: int, on_overflow: Callable[[], None] | None = None):
        super().__init__(daemon=True)
        self.stream, self.keep, self.on_overflow = stream, keep, on_overflow
        self.data, self.total = bytearray(), 0
        self.read_failed = False

    def run(self):
        fd = self.stream.fileno()
        try:
            while chunk := os.read(fd, 65536):
                room = self.keep - len(self.data)
                if room > 0:
                    self.data += chunk[:room]
                before, self.total = self.total, self.total + len(chunk)
                if before <= self.keep < self.total and self.on_overflow is not None:
                    self.on_overflow()
        except OSError:
            self.read_failed = True

    @property
    def overflow(self) -> bool:
        return self.total > self.keep


class _Run:
    """Everything one attach owns, so cleanup can reach it whatever fails part way."""

    def __init__(self):
        self.proc: subprocess.Popen | None = None
        self.threads: list[_Drain] = []
        self.out: _Drain | None = None
        self.err: _Drain | None = None
        self.timed_out = False
        self.cancelled = False


class _Lifecycle:
    """One container's life, shared by every role: the name is journaled ("planned") before anything can
    create it; only an acknowledged container ID counts as created; `docker start -a` with both streams
    drained concurrently and with bounds; the attach client and readers are always reaped; removal is
    confirmed by `docker inspect`, otherwise CleanupUncertain (journal "uncertain"), even when the journal
    callback itself fails.

    `management_sec` None keeps the fixed DOCKER_TIMEOUT per management call (the @1 adapter). A number S
    gives the container one absolute operation deadline, set once by `_begin`: its wall allowance plus S.
    Every management call and reap draws on that one deadline, never a fresh allowance per call. The
    worker is started only while its FULL wall allowance plus half of S (reserved for kill, reap, remove
    and confirm) still fits before the deadline; a slow create therefore refuses the start
    (RuntimeFailure, the container then removed) instead of letting the worker run past the operation's
    window. A cleanup call made after the deadline gets a 1 ms bound, so it fails at once and the name is
    held (CleanupUncertain); nothing waits unboundedly and no late result is produced. `cancel` (a
    threading.Event) stops a running container early."""

    def __init__(self, journal: Callable[[str, str], None] | None = None, *, management_sec: float | None = None,
                 cancel: threading.Event | None = None):
        self.journal = journal or (lambda event, name: None)
        self.management_sec, self.cancel = management_sec, cancel
        self._deadline: float | None = None

    def _begin(self, wall_sec: float) -> None:
        if self.management_sec is not None:
            self._deadline = time.monotonic() + wall_sec + self.management_sec

    def _timeout(self) -> float:
        if self._deadline is None:
            return DOCKER_TIMEOUT
        return max(0.001, min(DOCKER_TIMEOUT, self._deadline - time.monotonic()))

    def _check_start(self, wall_sec: float) -> None:
        """Refuse to start the worker unless its full allowance and the cleanup reserve still fit."""
        if self._deadline is None:
            return
        if self._deadline - time.monotonic() < wall_sec + self.management_sec / 2:
            raise RuntimeFailure("the operation's window no longer fits the full allowance and cleanup")

    def _create_from(self, name: str, argv: list[str]) -> str:
        """The acknowledged container ID, or CleanupUncertain: an unacknowledged create may still
        complete in the daemon later, so a 'no such container' afterwards proves nothing."""
        try:
            result = _docker(*argv[1:], timeout=self._timeout())
            container = result.stdout.decode("ascii", "replace").strip() if result.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            container = ""
        if CONTAINER_ID.match(container):
            return container
        try:
            _docker("rm", "-f", name, timeout=self._timeout())
        except (OSError, subprocess.SubprocessError):
            pass
        self._uncertain(name)

    def _uncertain(self, name: str) -> None:
        # A failed journal write cannot turn uncertain resource ownership into an ordinary
        # infrastructure verdict. Preserve the recovery identity even when the callback fails.
        try:
            self.journal("uncertain", name)
        finally:
            raise CleanupUncertain(name)

    def _attach(self, container: str, run: _Run, wall_sec: float, out_keep: int, err_keep: int) -> None:
        stop = threading.Event()
        self._check_start(wall_sec)
        try:
            run.proc = subprocess.Popen(["docker", "start", "-a", container], stdin=subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        except OSError:
            raise RuntimeFailure("docker could not be started") from None
        run.out = _Drain(run.proc.stdout, out_keep, stop.set)
        run.err = _Drain(run.proc.stderr, err_keep)
        for thread in (run.out, run.err):
            thread.start()
            run.threads.append(thread)
        deadline = time.monotonic() + wall_sec
        while run.proc.poll() is None:
            if self.cancel is not None and self.cancel.is_set():
                run.cancelled = True
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                run.timed_out = True
                break
            if stop.wait(min(0.05, remaining)):
                break
        if run.proc.poll() is None:  # deadline, overflow or cancellation: stop the whole container
            try:
                _docker("kill", container, timeout=self._timeout())
            except (OSError, subprocess.SubprocessError):
                pass
        self._settle(run)
        if any(thread.is_alive() for thread in run.threads):
            raise RuntimeFailure("the container's output did not end")
        if any(thread.read_failed for thread in run.threads):
            raise RuntimeFailure("a container output stream could not be read completely")

    def _settle(self, run: _Run) -> bool:
        """Reap the attach client and its reader threads; True when both are done. Never raises."""
        proc = run.proc
        if proc is None:
            return True
        try:
            try:
                proc.wait(timeout=self._timeout())
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=self._timeout())
        except (OSError, subprocess.SubprocessError):
            pass
        for thread in run.threads:
            thread.join(timeout=self._timeout())
        for stream in (proc.stdout, proc.stderr):
            if stream is not None and not any(t.is_alive() and t.stream is stream for t in run.threads):
                try:
                    stream.close()
                except OSError:
                    pass
        return proc.poll() is not None and not any(thread.is_alive() for thread in run.threads)

    def _inspect(self, container: str) -> dict | None:
        """The runtime's State document, or None when the runtime could not say."""
        try:
            found = _docker("container", "inspect", "--format", "{{json .State}}", container, timeout=self._timeout())
        except (OSError, subprocess.SubprocessError):
            return None
        if found.returncode != 0:
            return None
        try:
            state = json.loads(found.stdout)
        except ValueError:
            return None
        return state if isinstance(state, dict) else None

    def _state(self, container: str) -> tuple[bool | None, bool]:
        """Whether the runtime started the container, and whether it reports an OOM kill."""
        state = self._inspect(container)
        started = state.get("StartedAt") if state is not None else None
        if not isinstance(started, str):
            return None, False
        return not started.startswith("0001-"), state.get("OOMKilled") is True

    def _remove(self, name: str, container: str, run: _Run) -> None:
        if run.proc is not None and run.proc.poll() is None:
            try:
                _docker("kill", container, timeout=self._timeout())
            except (OSError, subprocess.SubprocessError):
                pass
        settled = self._settle(run)
        confirmed = False
        try:
            _docker("rm", "-f", container, timeout=self._timeout())
            gone = _docker("container", "inspect", "--format", "{{.Id}}", container, timeout=self._timeout())
            confirmed = gone.returncode != 0 and b"no such" in gone.stderr.lower()
        except (OSError, subprocess.SubprocessError):
            confirmed = False
        if confirmed and settled:
            self.journal("removed", name)
            return
        self._uncertain(name)


class DockerSandbox(_Lifecycle):
    """invoke(request) for native_verifier.verify. `journal(event, name)` sees "planned" before creation,
    "created" once the engine acknowledged a container ID, then "removed" or "uncertain".

    `retain_on_uncertain` keeps the case's request directory when removal is uncertain (the @2 supervisor
    preserves what a held container may still reference); the @1 default removes it."""

    def __init__(self, image: str, stage: Stage, limits: Limits = Limits(),
                 journal: Callable[[str, str], None] | None = None, *, management_sec: float | None = None,
                 cancel: threading.Event | None = None, retain_on_uncertain: bool = False):
        if not IMAGE_ID.match(image or ""):
            raise ValueError("the candidate image must be a local image ID (sha256:...)")
        super().__init__(journal, management_sec=management_sec, cancel=cancel)
        self.image, self.stage, self.limits = image, stage, limits
        self.retain_on_uncertain = retain_on_uncertain

    def argv(self, name: str, request_dir: Path) -> list[str]:
        """The fixed `docker create` command for one case."""
        if not CONTAINER.match(name):
            raise ValueError("bad container name")
        lim = self.limits
        return ["docker", "create", "--name", name, "--label", f"{LABEL}=case",
                "--pull", "never", "--log-driver", "none", "--network", "none", "--ipc", "private",
                "--user", "65534:65534", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--read-only", "--tmpfs", f"/tmp:rw,nosuid,nodev,noexec,size={lim.tmpfs_mb}m,mode=1777",
                "--pids-limit", str(lim.pids), "--memory", f"{lim.memory_mb}m", "--memory-swap", f"{lim.memory_mb}m",
                "--cpus", lim.cpus, "--ulimit", f"cpu={lim.cpu_sec}:{lim.cpu_sec}",
                "--ulimit", f"nofile={lim.nofile}:{lim.nofile}", "--ulimit", "core=0:0",
                "--hostname", "sandbox", "--workdir", "/tmp",
                "--mount", f"type=bind,source={self.stage.dir},target={SUBMISSION_DIR},readonly",
                "--mount", f"type=bind,source={request_dir},target={REQUEST_DIR},readonly",
                "--entrypoint", PYTHON, self.image, "-I", "-B", f"{BRIDGE_DIR}/bridge.py",
                f"{SUBMISSION_DIR}/{SOLUTION_NAME}", f"{REQUEST_DIR}/{REQUEST_NAME}"]

    def __call__(self, request: bytes) -> nv.Invocation:
        if type(request) is not bytes or len(request) > wire.MAX_MESSAGE_BYTES:
            raise ValueError("request outside the protocol bound")
        self.stage.check()
        name = f"gymhub-nv-{uuid.uuid4().hex}"
        self._begin(self.limits.wall_sec)
        request_dir = _read_only_dir(self.stage.dir.parent, "request", REQUEST_NAME, request)
        keep = False
        try:
            self.journal("planned", name)
            container = self._create(name, request_dir)
            run = _Run()
            try:
                self.journal("created", name)
                self._run(container, run)
                started, oom = self._state(container)
            finally:
                self._remove(name, container, run)
        except CleanupUncertain as exc:
            if self.retain_on_uncertain:
                keep = True
                exc.retained = [request_dir]
            raise
        finally:
            if not keep:
                _remove_dir(request_dir)
        out, err = run.out, run.err
        return nv.Invocation(started=started, response=None if out.overflow or not out.data else bytes(out.data),
                             timed_out=run.timed_out, response_overflow=out.overflow, oom_killed=oom,
                             diagnostics=bytes(err.data), diagnostics_truncated=err.overflow)

    def _create(self, name: str, request_dir: Path) -> str:
        return self._create_from(name, self.argv(name, request_dir))

    def _run(self, container: str, run: _Run) -> None:
        self._attach(container, run, self.limits.wall_sec, wire.MAX_MESSAGE_BYTES, nv.MAX_CASE_DIAGNOSTICS)


# --- the verifier role (profile native-cpu-functional@2, native_bounded.py) ------------------------------

VERIFIER_DIR = "/opt/gymhub-verifier"
SITE_PACKAGES = "/usr/local/lib/python3.12/site-packages"
GYMKIT_FILES = ("__init__.py", "spec.py", "compare.py")  # all the pinned exemplar's grader imports
# Each operation's mounts: fixed targets, all read-only; the caller supplies only the host directories.
VERIFIER_MOUNTS = {"qualify": {"grader": "/grader", "control": "/control"},
                   "compare": {"grader": "/grader", "control": "/control", "request": "/request",
                               "response": "/response"}}
MAX_VERIFIER_WALL_SEC = 1800
VERIFIER_FRAME_CAPS = {"qualify": frames.QUALIFY_RESULT_CAP, "compare": frames.COMPARE_RESULT_CAP}

VERIFIER_DOCKERFILE = f"""\
FROM {BASE_IMAGE}
RUN pip install --no-cache-dir --no-compile numpy=={NUMPY_VERSION} \\
 && python -m pip uninstall -y pip setuptools wheel \\
 && rm -rf /root/.cache
COPY gymkit/ {SITE_PACKAGES}/gymkit/
COPY wire.py frames.py worker.py {VERIFIER_DIR}/
RUN chmod 0555 {VERIFIER_DIR} {SITE_PACKAGES}/gymkit \\
 && chmod 0444 {VERIFIER_DIR}/wire.py {VERIFIER_DIR}/frames.py {VERIFIER_DIR}/worker.py {SITE_PACKAGES}/gymkit/*.py
USER 65534:65534
WORKDIR /tmp
"""


@dataclass(frozen=True)
class VerifierLimits:
    """One verifier container: its wall allowance (Q or G), CPU seconds and fixed resource caps."""
    wall_sec: float
    cpu_sec: int
    memory_mb: int = 512
    pids: int = 32
    tmpfs_mb: int = 16
    nofile: int = 64
    cpus: str = "1"

    def __post_init__(self):
        wall = self.wall_sec
        ok = (type(wall) in (int, float) and 0 < wall <= MAX_VERIFIER_WALL_SEC
              and _whole(self.cpu_sec, 1, MAX_VERIFIER_WALL_SEC) and _whole(self.memory_mb, 64, 4096)
              and _whole(self.pids, 8, 1024) and _whole(self.tmpfs_mb, 16, 16) and _whole(self.nofile, 16, 1024)
              and type(self.cpus) is str and CPUS.match(self.cpus))
        if not ok:
            raise ValueError("verifier limits outside the profile's bounds")


@dataclass(frozen=True)
class VerifierRun:
    """What the supervisor observed of one verifier container. `frame` is the stdout bytes when they
    ended within the cap (None on overflow); diagnostics are counted, never kept."""
    started: bool | None
    frame: bytes | None
    frame_overflow: bool
    timed_out: bool
    oom_killed: bool
    exit_code: int | None
    diagnostic_bytes: int
    cancelled: bool


def verifier_context_files() -> dict[str, bytes]:
    """The verifier image's whole build context: the Dockerfile, the codec, the frames module, the worker
    and gymkit's spec/compare modules. No other repository file and no gym content."""
    here = Path(__file__).resolve().parent
    gymkit = here.parents[2] / "gymkit"
    files = {"Dockerfile": VERIFIER_DOCKERFILE.encode()}
    for name in ("wire.py", "frames.py", "worker.py"):
        files[name] = (here / "native_sandbox" / name).read_bytes()
    for name in GYMKIT_FILES:
        files[f"gymkit/{name}"] = (gymkit / name).read_bytes()
    return files


def _build(files: dict[str, bytes], timeout: float, what: str) -> str:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for directory in sorted({name.rsplit("/", 1)[0] for name in files if "/" in name}):
            info = tarfile.TarInfo(directory)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o555, 0
            tar.addfile(info)
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o444, 0
            tar.addfile(info, io.BytesIO(data))
    result = _docker("build", "-q", "-", input=out.getvalue(), timeout=timeout)
    image = result.stdout.decode("ascii", "replace").strip()
    if result.returncode != 0 or not IMAGE_ID.match(image):
        raise RuntimeFailure(f"{what} image build failed")
    return image


def build_verifier_image(timeout: float = 1800) -> str:
    """Build the verifier image from an in-memory context; return its local image ID (sha256:...)."""
    return _build(verifier_context_files(), timeout, "verifier")


class VerifierContainer(_Lifecycle):
    """One verifier operation per container, with the same lifecycle as the candidate's. The role is fixed
    here: image, user, hardening flags, the operation's mount targets, the worker entry point and the frame
    cap. The caller supplies only host directories for those targets and the operation's arguments."""

    def __init__(self, image: str, journal: Callable[[str, str], None] | None = None, *,
                 management_sec: float, cancel: threading.Event | None = None):
        if not IMAGE_ID.match(image or ""):
            raise ValueError("the verifier image must be a local image ID (sha256:...)")
        if type(management_sec) not in (int, float) or not 0 < management_sec <= 600:
            raise ValueError("management_sec outside its bounds")
        super().__init__(journal, management_sec=management_sec, cancel=cancel)
        self.image = image

    @staticmethod
    def _tail(op: str, tail: list[str]) -> list[str]:
        if op == "qualify" and tail == []:
            return []
        if (op == "compare" and len(tail) == 2 and type(tail[0]) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,2})", tail[0])
                and type(tail[1]) is str and re.fullmatch(r"[0-9a-f]{64}", tail[1])):
            return list(tail)
        raise ValueError("bad verifier operation arguments")

    def argv(self, name: str, op: str, dirs: dict[str, Path], tail: list[str], limits: VerifierLimits) -> list[str]:
        if not CONTAINER.match(name) or op not in VERIFIER_MOUNTS or set(dirs) != set(VERIFIER_MOUNTS[op]):
            raise ValueError("bad verifier container request")
        mounts = []
        for key, target in VERIFIER_MOUNTS[op].items():
            source = str(Path(dirs[key]).resolve())
            if UNSAFE_PATH.search(source) or not os.path.isdir(source):
                raise ValueError("verifier mount source cannot be mounted literally")
            mounts += ["--mount", f"type=bind,source={source},target={target},readonly"]
        lim = limits
        return ["docker", "create", "--name", name, "--label", f"{LABEL}=verifier",
                "--pull", "never", "--log-driver", "none", "--network", "none", "--ipc", "private",
                "--user", "65534:65534", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--read-only", "--tmpfs", f"/tmp:rw,nosuid,nodev,noexec,size={lim.tmpfs_mb}m,mode=1777",
                "--pids-limit", str(lim.pids), "--memory", f"{lim.memory_mb}m", "--memory-swap", f"{lim.memory_mb}m",
                "--cpus", lim.cpus, "--ulimit", f"cpu={lim.cpu_sec}:{lim.cpu_sec}",
                "--ulimit", f"nofile={lim.nofile}:{lim.nofile}", "--ulimit", "core=0:0",
                "--hostname", "verifier", "--workdir", "/tmp", *mounts,
                "--entrypoint", PYTHON, self.image, "-I", "-B", f"{VERIFIER_DIR}/worker.py", op,
                *self._tail(op, tail)]

    def __call__(self, op: str, dirs: dict[str, Path], tail: list[str], limits: VerifierLimits,
                 frame_cap: int) -> VerifierRun:
        if frame_cap != VERIFIER_FRAME_CAPS.get(op):
            raise ValueError("the frame cap is fixed per operation")
        name = f"gymhub-nv-{uuid.uuid4().hex}"
        argv = self.argv(name, op, dirs, tail, limits)
        self._begin(limits.wall_sec)
        self.journal("planned", name)
        container = self._create_from(name, argv)
        run = _Run()
        try:
            self.journal("created", name)
            self._attach(container, run, limits.wall_sec, frame_cap, 0)  # diagnostics: counted, never kept
            state = self._inspect(container)
        finally:
            self._remove(name, container, run)
        out, err = run.out, run.err
        started_at = state.get("StartedAt") if state is not None else None
        started = None if not isinstance(started_at, str) else not started_at.startswith("0001-")
        exit_code = state.get("ExitCode") if state is not None and type(state.get("ExitCode")) is int else None
        return VerifierRun(started=started, frame=None if out.overflow else bytes(out.data),
                           frame_overflow=out.overflow, timed_out=run.timed_out,
                           oom_killed=state is not None and state.get("OOMKilled") is True, exit_code=exit_code,
                           diagnostic_bytes=err.total, cancelled=run.cancelled)


def verify_in_docker(qualified: nv.Qualified, solution: bytes, *, image: str, workdir: Path,
                     budget: nv.Budget, limits: Limits = Limits(),
                     journal: Callable[[str, str], None] | None = None) -> nv.Verdict:
    """Stage the accepted bytes, check the engine, grade every case in its own container, unstage.
    RuntimeFailure before any case means no attempt ran; CleanupUncertain means record no outcome."""
    if limits.wall_sec > budget.case_wall_sec:
        raise ValueError("the sandbox wall limit exceeds the budget's case allowance")
    preflight(image)
    stage = Stage(workdir, solution)
    try:
        sandbox = DockerSandbox(image, stage, limits, journal)

        def invoke(request: bytes) -> nv.Invocation:
            try:
                return sandbox(request)
            except RuntimeFailure:
                return nv.Invocation(started=None, response=None)  # an engine failure, not the candidate's

        return nv.verify(qualified, solution, invoke, budget=budget)
    finally:
        stage.remove()


def leftovers() -> list[str]:
    result = _docker("ps", "-aq", "--filter", f"label={LABEL}", timeout=60)
    if result.returncode != 0:
        raise RuntimeFailure("cannot list containers")
    return result.stdout.decode("ascii").split()


def _cli(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m gymhub.envtasks.benchmarks.native_docker")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="build the candidate image and print its local image ID")
    sub.add_parser("build-verifier", help="build the @2 verifier image and print its local image ID")
    sub.add_parser("leftovers", help="print how many containers carry this adapter's label")
    args = parser.parse_args(argv)
    if args.command == "build":
        print(build_image())
    elif args.command == "build-verifier":
        print(build_verifier_image())
    else:
        print(len(leftovers()))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
