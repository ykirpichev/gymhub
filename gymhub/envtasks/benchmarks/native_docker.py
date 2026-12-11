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

from . import native_verifier as nv
from .native_sandbox import wire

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


def preflight(image: str) -> dict:
    """The engine's security options and the image's presence by ID. Refuses (RuntimeFailure) without
    a seccomp profile, with an unconfined default, or when the image ID is not local."""
    if not IMAGE_ID.match(image or ""):
        raise RuntimeFailure("the candidate image must be a local image ID (sha256:...)")
    try:
        info = _docker("info", "--format", "{{json .SecurityOptions}}", timeout=60)
        found = _docker("image", "inspect", "--format", "{{.Id}}", image)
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
        raise RuntimeFailure("the candidate image is not present by that ID")
    return {"security_options": sorted(o for o in options if type(o) is str)}


def _read_only_dir(root: Path, prefix: str, name: str, data: bytes) -> Path:
    """A fresh directory under `root` holding one read-only file; the directory itself read-only."""
    directory = Path(root).resolve() / f"{prefix}-{uuid.uuid4().hex}"
    if UNSAFE_PATH.search(str(directory)):
        raise RuntimeFailure("staging path cannot be mounted literally")
    os.mkdir(directory, 0o700)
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
    return directory


def _remove_dir(directory: Path) -> None:
    if directory.exists():
        os.chmod(directory, 0o700)
        for name in os.listdir(directory):
            os.unlink(directory / name)
        os.rmdir(directory)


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


class DockerSandbox:
    """invoke(request) for native_verifier.verify. `journal(event, name)` sees "planned" before creation,
    "created" once the engine acknowledged a container ID, then "removed" or "uncertain"."""

    def __init__(self, image: str, stage: Stage, limits: Limits = Limits(),
                 journal: Callable[[str, str], None] | None = None):
        if not IMAGE_ID.match(image or ""):
            raise ValueError("the candidate image must be a local image ID (sha256:...)")
        self.image, self.stage, self.limits = image, stage, limits
        self.journal = journal or (lambda event, name: None)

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
        request_dir = _read_only_dir(self.stage.dir.parent, "request", REQUEST_NAME, request)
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
        finally:
            _remove_dir(request_dir)
        out, err = run.out, run.err
        return nv.Invocation(started=started, response=None if out.overflow or not out.data else bytes(out.data),
                             timed_out=run.timed_out, response_overflow=out.overflow, oom_killed=oom,
                             diagnostics=bytes(err.data), diagnostics_truncated=err.overflow)

    def _create(self, name: str, request_dir: Path) -> str:
        """The acknowledged container ID, or CleanupUncertain: an unacknowledged create may still
        complete in the daemon later, so a 'no such container' afterwards proves nothing."""
        try:
            result = _docker(*self.argv(name, request_dir)[1:])
            container = result.stdout.decode("ascii", "replace").strip() if result.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            container = ""
        if CONTAINER_ID.match(container):
            return container
        try:
            _docker("rm", "-f", name)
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

    def _run(self, container: str, run: _Run) -> None:
        stop = threading.Event()
        try:
            run.proc = subprocess.Popen(["docker", "start", "-a", container], stdin=subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        except OSError:
            raise RuntimeFailure("docker could not be started") from None
        run.out = _Drain(run.proc.stdout, wire.MAX_MESSAGE_BYTES, stop.set)
        run.err = _Drain(run.proc.stderr, nv.MAX_CASE_DIAGNOSTICS)
        for thread in (run.out, run.err):
            thread.start()
            run.threads.append(thread)
        deadline = time.monotonic() + self.limits.wall_sec
        while run.proc.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                run.timed_out = True
                break
            if stop.wait(min(0.05, remaining)):
                break
        if run.proc.poll() is None:  # deadline or response overflow: stop the whole container
            try:
                _docker("kill", container)
            except (OSError, subprocess.SubprocessError):
                pass
        self._settle(run)
        if any(thread.is_alive() for thread in run.threads):
            raise RuntimeFailure("the container's output did not end")
        if any(thread.read_failed for thread in run.threads):
            raise RuntimeFailure("a container output stream could not be read completely")

    @staticmethod
    def _settle(run: _Run) -> bool:
        """Reap the attach client and its reader threads; True when both are done. Never raises."""
        proc = run.proc
        if proc is None:
            return True
        try:
            try:
                proc.wait(timeout=DOCKER_TIMEOUT)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=DOCKER_TIMEOUT)
        except (OSError, subprocess.SubprocessError):
            pass
        for thread in run.threads:
            thread.join(timeout=DOCKER_TIMEOUT)
        for stream in (proc.stdout, proc.stderr):
            if stream is not None and not any(t.is_alive() and t.stream is stream for t in run.threads):
                try:
                    stream.close()
                except OSError:
                    pass
        return proc.poll() is not None and not any(thread.is_alive() for thread in run.threads)

    def _state(self, container: str) -> tuple[bool | None, bool]:
        """Whether the runtime started the container, and whether it reports an OOM kill."""
        try:
            found = _docker("container", "inspect", "--format", "{{json .State}}", container)
        except (OSError, subprocess.SubprocessError):
            return None, False
        if found.returncode != 0:
            return None, False
        try:
            state = json.loads(found.stdout)
        except ValueError:
            return None, False
        started = state.get("StartedAt") if isinstance(state, dict) else None
        if not isinstance(started, str):
            return None, False
        return not started.startswith("0001-"), state.get("OOMKilled") is True

    def _remove(self, name: str, container: str, run: _Run) -> None:
        if run.proc is not None and run.proc.poll() is None:
            try:
                _docker("kill", container)
            except (OSError, subprocess.SubprocessError):
                pass
        settled = self._settle(run)
        confirmed = False
        try:
            _docker("rm", "-f", container)
            gone = _docker("container", "inspect", "--format", "{{.Id}}", container)
            confirmed = gone.returncode != 0 and b"no such" in gone.stderr.lower()
        except (OSError, subprocess.SubprocessError):
            confirmed = False
        if confirmed and settled:
            self.journal("removed", name)
            return
        self._uncertain(name)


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
    sub.add_parser("leftovers", help="print how many containers carry this adapter's label")
    args = parser.parse_args(argv)
    if args.command == "build":
        print(build_image())
    else:
        print(len(leftovers()))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
