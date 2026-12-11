"""Bounded Docker transport for the pinned SWE-bench `run_instance` (B2). A CI harness adapter.

docs/design/arena/swe-bench-execution.md, "Execution: pinned run_instance with bounded transport".
This is NOT a qualified runtime: it has no aggregate crash-surviving budget, stop receipts, qualified
clock or crash recovery. It runs no repository or candidate code on the host. The host only stages
files, hashes them, and drives the Docker CLI.

    Profile(...)                       container/exec ceilings (swebench-cpu@1, proposed, not frozen)
    Inputs(directory, env_sha256=, source_sha256=)
                                       the trusted env.tar + source.tar, hashed and scanned once, identity
                                       re-checked before every create; mounted read-only at /gymhub-inputs
    AttemptStage(root, eval_script)    per attempt: the official eval script, one read-only file at
                                       /gymhub/eval.sh
    Transport(image_id=, image_name=, instance_id=, base_commit=, inputs=, stage=, profile=,
              journal=, record=, cancel=)
        .run_official(run_evaluation, test_spec, pred, run_id, timeout=, skip_patch=)
                                       the actual pinned run_instance with the four hooks installed
        .installed(run_evaluation)     the context manager that swaps exactly those four globals
        .summary()                     enums/ints/bools only; no output text, paths or patch bytes

Archive layouts:
- env.tar comes from `docker cp <c>:/opt/miniconda3/envs/testbed -`. Every entry is under `testbed/`.
  It is extracted into the env tmpfs with `--strip-components=1`. Allowed entries are regular files,
  directories and symlinks. No entry may have a symlink ancestor, including a symlink declared later
  in the archive. A symlink target must be relative, resolve lexically inside the env, and never
  pass through another symlink. Hardlinks are refused until image evidence says otherwise.
- source.tar is rooted directly at /testbed (`.git/HEAD`, `sympy/...`, `LICENSE`, directories). It is
  extracted with `-C /testbed` and no stripping. Allowed entries are regular files and directories
  only.
- Duplicate entries are refused in both archives.

One Transport is one attempt and one container. Every container:
- runs as uid 10001;
- has no network, all capabilities dropped and no-new-privileges;
- has a read-only root with three sized tmpfs mounts and no Docker socket;
- runs the local image ID only, with `--pull never`;
- runs only an image whose Config.Volumes is empty, checked before every create.

Lifecycle (native_docker._Lifecycle, reused unchanged):
1. The name is journaled ("planned") before create. Only an acknowledged ID counts as created.
2. Every management call draws on one absolute attempt deadline.
3. Removal is confirmed by `inspect`. Otherwise CleanupUncertain ("uncertain"), which overrides
   every result, including results that upstream's broad `except Exception` swallowed.

Each exec is a `docker exec` CLI client:
- Its stdout is drained with a byte bound.
- Its stdin, if any, is bounded.
- It has a wall allowance that must fit whole inside the attempt deadline.
- On timeout, output overflow or cancellation, the WHOLE container is killed. Killing the CLI client
  alone would leave the process running in the container.

Deltas from upstream (also in the design doc):
- CLI instead of SDK streaming.
- Every exec runs as uid 10001, even where run_instance asks for root.
- Stdout and stderr are merged inside the container with `exec 2>&1`, so there is one ordered stream
  instead of Docker's framed multiplex.
- `/eval.sh` is served from the read-only stage once its bytes match.
- `/tmp/patch.diff` is written through `docker exec -i`.
- A post-eval `git diff` larger than the exec bound ends the attempt as `output_limit`, although
  upstream would still have graded it.
"""

from __future__ import annotations

import hashlib
import os
import re
import shlex
import stat
import subprocess
import tarfile
import threading
import time
import uuid
from collections import namedtuple
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable

from . import native_docker as nd
from . import swebench as sb

LABEL = "gymhub.swebench"
UID = 10001
USER = f"{UID}:{UID}"
ENV_DIR = "/opt/miniconda3/envs/testbed"
TESTBED = "/testbed"
STAGE_DIR = "/gymhub"
INPUTS_DIR = "/gymhub-inputs"
EVAL_NAME = "eval.sh"
ENV_ARCHIVE = "env.tar"
SOURCE_ARCHIVE = "source.tar"
STAGED_EVAL = f"{STAGE_DIR}/{EVAL_NAME}"
HOME = "/tmp"
CONTAINER = re.compile(r"gymhub-swe-[0-9a-f]{32}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
BASE = re.compile(r"[0-9a-f]{40}\Z")
IMAGE_NAME = re.compile(r"[a-z0-9][a-z0-9._/-]{0,254}(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?\Z")
MAX_EVAL_SCRIPT_BYTES = 256 * 1024
MAX_EXECS = 12          # upstream issues at most 4 applies + 3 resets + 1 reverse check + 2 diffs, plus 1 copy
ERR_KEEP = 64 * 1024    # the docker CLI's own stderr: drained, counted, never returned
STAGE_KEEP = 64 * 1024  # staging output: drained and discarded
COPY_KEEP = 4 * 1024
MERGE = 'exec 2>&1; exec "$@"'  # bash -c MERGE name argv...: one ordered stream, argv not reinterpreted

# Pinned v5.0.1 (87ab1f6) run_evaluation/run_instance interface. installed() refuses a module that differs.
GIT_APPLY_CMDS = ("git apply --verbose", "git apply --verbose --3way", "git apply --verbose --reject",
                  "patch --batch --forward --fuzz=5 -p1 -i")
PATCH_DEST = "/tmp/patch.diff"
EVAL_DEST = "/eval.sh"
EVAL_CMD = "/bin/bash /eval.sh"
UPSTREAM_WORKDIR = "/testbed"
UPSTREAM_USER = "root"
HOOKS = ("create_container", "copy_to_container", "exec_run_with_timeout", "cleanup_container")
# (command as passed, workdir, user) -> op name. Strings are split like docker-py's split_command.
PROXY_COMMANDS = {
    **{(f"{cmd} {PATCH_DEST}", UPSTREAM_WORKDIR, UPSTREAM_USER): f"apply{i}" for i, cmd in enumerate(GIT_APPLY_CMDS)},
    (("/bin/bash", "-c", "git checkout -- . ; git clean -fd"), UPSTREAM_WORKDIR, UPSTREAM_USER): "reset",
    (f"git apply --check --reverse {PATCH_DEST}", UPSTREAM_WORKDIR, UPSTREAM_USER): "reverse_check",
    ("git -c core.fileMode=false diff", UPSTREAM_WORKDIR, None): "diff",
}
STAGE_OPS = ("stage_env", "stage_source", "stage_index", "stage_head", "stage_clean")
# Inside the existing source-staging allowance: verify the raw image worktree is masked before
# extracting anything. Assignment preserves find's failure exit status, even with empty stdout.
STAGE_SOURCE = ('test "$(stat -f -c %T .)" = tmpfs && '
                'entries="$(find . -mindepth 1 -maxdepth 1 -print -quit)" && test -z "$entries" && '
                'exec tar -xf "$1" -C . --no-same-owner')

ExecResult = namedtuple("ExecResult", ["exit_code", "output"])  # docker-py's field names, as run_instance reads

_INSTALL_LOCK = threading.Lock()


class TransportFault(RuntimeError):
    """An observed engine, input or preparation fault (infrastructure, never inferred from output text)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class TransportRefused(TransportFault):
    """The harness asked for a command, copy or call outside the pinned interface: fail closed."""

    def __init__(self, what: str):
        super().__init__("refused")
        self.what = what


class LimitExceeded(RuntimeError):
    """The container was killed by a transport bound: `wall_timeout`, `output_limit` or `cancelled`."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _whole(value, low, high) -> bool:
    return type(value) is int and low <= value <= high


@dataclass(frozen=True)
class Profile:
    cpus: str = "2"
    memory_mib: int = 6144
    pids: int = 512
    nofile: int = 1024
    env_tmpfs_mib: int = 1536
    testbed_tmpfs_mib: int = 256
    tmp_tmpfs_mib: int = 512
    eval_wall_sec: int = 1800
    exec_wall_sec: int = 120
    stage_wall_sec: int = 300
    management_sec: int = 120
    exec_keep_bytes: int = 1024 * 1024
    eval_keep_bytes: int = 8 * 1024 * 1024

    def __post_init__(self):
        ok = (type(self.cpus) is str and nd.CPUS.match(self.cpus)
              and _whole(self.memory_mib, 512, 16384) and _whole(self.pids, 64, 4096)
              and _whole(self.nofile, 64, 65536) and _whole(self.env_tmpfs_mib, 64, 8192)
              and _whole(self.testbed_tmpfs_mib, 16, 4096) and _whole(self.tmp_tmpfs_mib, 16, 4096)
              and self.env_tmpfs_mib + self.testbed_tmpfs_mib + self.tmp_tmpfs_mib < self.memory_mib
              and _whole(self.eval_wall_sec, 1, 3600) and _whole(self.exec_wall_sec, 1, 600)
              and _whole(self.stage_wall_sec, 1, 1800) and _whole(self.management_sec, 4, 600)
              and _whole(self.exec_keep_bytes, 4096, 16 * 1024 * 1024)
              and _whole(self.eval_keep_bytes, 4096, 64 * 1024 * 1024))
        if not ok:
            raise ValueError("transport profile outside its bounds")

    @property
    def attempt_sec(self) -> int:
        """Wall allowances of everything one attempt may run (management time is added by _Lifecycle)."""
        return self.stage_wall_sec * len(STAGE_OPS) + self.exec_wall_sec * MAX_EXECS + self.eval_wall_sec


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        while chunk := os.read(fd, 1 << 20):
            digest.update(chunk)
    finally:
        os.close(fd)
    return digest.hexdigest()


def _parts(name: str) -> tuple[str, ...]:
    """A member name as relative path components. One trailing '/' (a directory) is accepted. Absolute
    names, empty, '.' and '..' components, backslashes and NUL are refused."""
    if type(name) is not str or not name or "\x00" in name or "\\" in name or name.startswith("/"):
        raise ValueError("archive member with an unsafe path")
    parts = tuple((name[:-1] if name.endswith("/") else name).split("/"))
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("archive member with an unsafe path")
    return parts


def _check_link(where: tuple[str, ...], target: str, links: set) -> None:
    """A symlink at `where` (relative to the extraction root) must have a relative target that resolves
    lexically inside the root and traverses no other symlink. Only its final component may itself be a
    symlink, and that one is checked on its own."""
    if type(target) is not str or not target or "\x00" in target or target.startswith("/"):
        raise ValueError("symlink target must be relative")
    stack = list(where[:-1])
    comps = [c for c in target.split("/") if c not in ("", ".")]
    for index, comp in enumerate(comps):
        if comp == "..":
            if not stack:
                raise ValueError("symlink target escapes its root")
            stack.pop()
            continue
        stack.append(comp)
        if tuple(stack) in links and index != len(comps) - 1:
            raise ValueError("symlink target passes through another symlink")


def _scan(path: Path, *, prefix: str | None, links: bool, max_members: int, max_bytes: int, required=()) -> int:
    """Check every member before anything is extracted; return the member count.

    With `prefix`, every member must be the prefix directory itself or lie under it (the env's
    `testbed/` from docker cp). Without `prefix`, members are rooted at the extraction directory
    (source.tar). Duplicate members and hardlinks are refused. Symlinks are refused unless `links` is
    true. A member under a symlink is refused, wherever that symlink appears in the archive."""
    count, total, entries = 0, 0, {}
    try:
        with tarfile.open(path, mode="r:") as tar:
            for member in tar:
                count += 1
                if count > max_members:
                    raise ValueError("archive has too many members")
                parts = _parts(member.name)
                if prefix is not None:
                    if parts[0] != prefix:
                        raise ValueError("archive member outside its root")
                    parts = parts[1:]
                    if not parts:  # the prefix directory itself
                        if not member.isdir():
                            raise ValueError("archive root must be a directory")
                        continue
                if member.isreg():
                    kind = "file"
                    total += member.size
                elif member.isdir():
                    kind = "dir"
                elif member.issym():
                    if not links:
                        raise ValueError("links are not allowed in this archive")
                    kind = "link"
                elif member.islnk():
                    raise ValueError("hardlinks are refused")
                else:
                    raise ValueError("unsupported archive member type")
                if total > max_bytes:
                    raise ValueError("archive does not fit its tmpfs")
                if parts in entries:
                    raise ValueError("duplicate archive member")
                entries[parts] = (kind, member.linkname if kind == "link" else None)
    except (OSError, tarfile.TarError) as exc:
        raise ValueError("unreadable archive") from exc
    symlinks = {parts for parts, (kind, _) in entries.items() if kind == "link"}
    if symlinks:
        for parts in entries:
            if any(parts[:i] in symlinks for i in range(1, len(parts))):
                raise ValueError("archive member below a symlink")
        for parts in symlinks:
            _check_link(parts, entries[parts][1], symlinks)
    for item in required:
        if entries.get(tuple(item.split("/")), (None,))[0] != "file":
            raise ValueError("archive lacks a required member")
    return count


class Inputs:
    """The trusted env/source archives: exactly two read-only regular files in a read-only directory.

    The archives are hashed and their members scanned once, at construction. Before every create,
    check() re-verifies the listing and each file's lstat identity (device, inode, size, mtime, mode),
    so a 2 GiB archive is not re-hashed per attempt. The controller keeps the directory on its
    read-only stage filesystem."""

    def __init__(self, directory: Path, *, env_sha256: str, source_sha256: str, profile: Profile,
                 max_env_members: int = 200_000, max_source_members: int = 50_000):
        if not (SHA256.match(env_sha256 or "") and SHA256.match(source_sha256 or "")):
            raise ValueError("archive digests must be sha256 hex")
        if not (_whole(max_env_members, 1, 1_000_000) and _whole(max_source_members, 1, 1_000_000)):
            raise ValueError("member limits outside their bounds")
        self.dir = Path(directory).resolve(strict=True)
        if nd.UNSAFE_PATH.search(str(self.dir)):
            raise ValueError("inputs path cannot be mounted literally")
        self.expected = {ENV_ARCHIVE: env_sha256, SOURCE_ARCHIVE: source_sha256}
        self._identity = self._listing()
        for name, digest in self.expected.items():
            if _sha256_file(self.dir / name) != digest:
                raise ValueError("archive digest mismatch")
        mib = 1024 * 1024
        self.env_members = _scan(self.dir / ENV_ARCHIVE, prefix="testbed", links=True, max_members=max_env_members,
                                 max_bytes=profile.env_tmpfs_mib * mib)
        self.source_members = _scan(self.dir / SOURCE_ARCHIVE, prefix=None, links=False,
                                    max_members=max_source_members, max_bytes=profile.testbed_tmpfs_mib * mib,
                                    required=(".git/HEAD", ".git/index"))
        if self._listing() != self._identity:
            raise ValueError("inputs changed while they were checked")

    def _listing(self) -> dict:
        info = os.lstat(self.dir)
        if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o222:
            raise ValueError("inputs directory must be a read-only directory")
        if sorted(os.listdir(self.dir)) != sorted(self.expected):
            raise ValueError("inputs directory must hold exactly env.tar and source.tar")
        identity = {}
        for name in self.expected:
            entry = os.lstat(self.dir / name)
            if not stat.S_ISREG(entry.st_mode) or entry.st_mode & 0o222 or entry.st_nlink != 1:
                raise ValueError("archives must be read-only regular files with one link")
            identity[name] = (entry.st_dev, entry.st_ino, entry.st_size, entry.st_mtime_ns, entry.st_mode)
        return identity

    def check(self) -> None:
        try:
            same = self._listing() == self._identity
        except (OSError, ValueError):
            same = False
        if not same:
            raise TransportFault("inputs")


class AttemptStage:
    """The official eval script for one attempt: one read-only file in a fresh private read-only directory."""

    def __init__(self, root: Path, eval_script: bytes):
        if type(eval_script) is not bytes or not eval_script or len(eval_script) > MAX_EVAL_SCRIPT_BYTES \
                or b"\x00" in eval_script:
            raise ValueError("eval script outside its bounds")
        try:
            eval_script.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise ValueError("eval script must be UTF-8") from exc
        self.digest = hashlib.sha256(eval_script).hexdigest()
        self.size = len(eval_script)
        self.dir = nd._read_only_dir(Path(root), "swe-attempt", EVAL_NAME, eval_script)

    def check(self) -> None:
        try:
            names = os.listdir(self.dir)
            info = os.lstat(self.dir / EVAL_NAME)
            ok = (names == [EVAL_NAME] and stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o444
                  and info.st_size == self.size and _sha256_file(self.dir / EVAL_NAME) == self.digest)
        except OSError:
            ok = False
        if not ok:
            raise TransportFault("stage")

    def remove(self) -> None:
        nd._remove_dir(self.dir)


class RefusingClient:
    """Passed to run_instance as `client`. The hooks never use it, so any use fails closed (e.g. a pull)."""

    def __getattr__(self, name):
        raise TransportRefused("client")


class ContainerProxy:
    """What run_instance sees as its container: `id`, `name`, `start()`, `exec_run(...)`; nothing else."""

    def __init__(self, transport: "Transport"):
        self._transport = transport
        self.id = transport.container_id
        self.name = transport.name

    def start(self):
        self._transport._start()

    def exec_run(self, cmd, workdir=None, user=None, **kwargs):
        return self._transport._proxy_exec(cmd, workdir, user, kwargs)

    def __getattr__(self, name):
        transport = self.__dict__.get("_transport")
        if transport is None or name.startswith("__"):
            raise AttributeError(name)
        transport._fault("refused", TransportRefused("container." + name))


class Transport(nd._Lifecycle):
    """One attempt: at most one container, through the pinned run_instance (both lanes).

    `journal(event, name)` sees native lifecycle events: "planned", "created", "removed" or
    "uncertain". `record(entry)` sees each operation's outcome as a small dict of enums and integers,
    before the next operation starts. Both are trusted host callbacks; if either raises, the attempt
    stops. `cancel` is a threading.Event."""

    def __init__(self, *, image_id: str, image_name: str, instance_id: str, base_commit: str, inputs: Inputs,
                 stage: AttemptStage, profile: Profile = Profile(),
                 journal: Callable[[str, str], None] | None = None,
                 record: Callable[[dict], None] | None = None, cancel: threading.Event | None = None,
                 sampler=None):
        if not nd.IMAGE_ID.match(image_id or ""):
            raise ValueError("the image must be a local image ID (sha256:...)")
        if type(image_name) is not str or not IMAGE_NAME.match(image_name):
            raise ValueError("bad image name")
        if type(instance_id) is not str or not sb.INSTANCE.match(instance_id):
            raise ValueError("bad instance ID")
        if type(base_commit) is not str or not BASE.match(base_commit):
            raise ValueError("base must be a full commit ID")
        if not isinstance(inputs, Inputs) or not isinstance(stage, AttemptStage) or not isinstance(profile, Profile):
            raise ValueError("inputs, stage and profile are required")
        self._user_journal = journal or (lambda event, name: None)
        super().__init__(self._journal, management_sec=profile.management_sec, cancel=cancel)
        self.image, self.image_name, self.instance_id, self.base = image_id, image_name, instance_id, base_commit
        self.inputs, self.stage, self.profile = inputs, stage, profile
        self._record_cb = record or (lambda entry: None)
        self.name = f"gymhub-swe-{uuid.uuid4().hex}"
        self.container_id: str | None = None
        self.proxy: ContainerProxy | None = None
        self.ops: list[dict] = []
        self.state = "not_created"      # not_created | created | removed | uncertain
        self.fault: str | None = None   # first observed fault reason
        self.limit: str | None = None   # wall_timeout | output_limit | cancelled
        self.started = self.staged = self.eval_mapped = self.oom_killed = False
        self.execs = 0
        self.eval_output = None
        self.eval_output_bytes = 0
        self._current = nd._Run()
        self._used = False
        # Optional host measurement (swebench_probes.CgroupSampler). Measurements never feed summary(),
        # classification or cleanup: every sampler call is contained in _sample/_measure.
        self.sampler = sampler
        self.eval_wall_ms: int | None = None

    # --- journal and records -------------------------------------------------------------------------------

    def _journal(self, event: str, name: str) -> None:
        if event == "uncertain":
            self.state = "uncertain"
        elif event == "removed" and self.state != "uncertain":
            self.state = "removed"
        self._user_journal(event, name)

    def _record(self, entry: dict) -> None:
        self.ops.append(entry)
        self._record_cb(dict(entry))

    def _fault(self, reason: str, error: TransportFault | None = None):
        """Record the first observed fault (upstream may swallow the exception), then raise."""
        if self.fault is None:
            self.fault = reason
        raise error if error is not None else TransportFault(reason)

    def summary(self) -> dict:
        """Enums, integers and booleans only; never output text, paths, commands or patch bytes."""
        def exits(prefix):
            return [op["exit"] for op in self.ops if op["op"].startswith(prefix) and "exit" in op]
        eval_ops = [op for op in self.ops if op["op"] == "eval"]
        return {"container": self.state, "fault": self.fault, "limit": self.limit,
                "started": self.started, "staged": self.staged, "eval_mapped": self.eval_mapped,
                "apply_exits": exits("apply"), "reverse_check_exits": exits("reverse_check"),
                "eval_exit": eval_ops[-1].get("exit") if eval_ops else None,
                "eval_timed_out": bool(eval_ops and eval_ops[-1].get("limit") == "wall_timeout"),
                "eval_output_bytes": self.eval_output_bytes, "oom_killed": self.oom_killed, "execs": self.execs}

    def measurements(self) -> dict:
        """Host measurements, kept apart from summary(): the sampler's fixed result (None without a
        sampler) and the eval's host wall time in milliseconds (None if eval never ran)."""
        cgroup = None
        if self.sampler is not None:
            try:
                cgroup = self.sampler.result()
            except Exception:
                cgroup = None
        return {"cgroup": cgroup, "eval_wall_ms": self.eval_wall_ms}

    # --- host measurement ----------------------------------------------------------------------------------

    def _measure(self, call, *args) -> None:
        """Run one sampler call; a measurement failure never changes the attempt."""
        if self.sampler is None:
            return
        try:
            call(*args)
        except Exception:
            pass

    def _expired(self) -> bool:
        """True once the attempt's absolute deadline has passed. Telemetry never spends what is left
        for cleanup: past the deadline a sample is recorded as skipped, with no kernel read."""
        return self._deadline is not None and time.monotonic() >= self._deadline

    def _sample(self, point: str) -> None:
        if self.sampler is not None:
            self._measure(self.sampler.skip if self._expired() else self.sampler.sample, point)

    # --- container lifecycle -------------------------------------------------------------------------------

    def argv(self) -> list[str]:
        """The fixed `docker create` command. Only the two staged directories are mounted, read-only."""
        if not CONTAINER.match(self.name):
            raise ValueError("bad container name")
        p = self.profile
        return ["docker", "create", "--name", self.name, "--label", f"{LABEL}=attempt",
                "--pull", "never", "--log-driver", "none", "--network", "none", "--ipc", "private",
                "--user", USER, "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
                "--tmpfs", f"{ENV_DIR}:rw,exec,nosuid,nodev,size={p.env_tmpfs_mib}m,uid={UID},gid={UID},mode=0755",
                "--tmpfs", f"{TESTBED}:rw,exec,nosuid,nodev,size={p.testbed_tmpfs_mib}m,uid={UID},gid={UID},mode=0755",
                "--tmpfs", f"/tmp:rw,exec,nosuid,nodev,size={p.tmp_tmpfs_mib}m,mode=1777",
                "--pids-limit", str(p.pids), "--memory", f"{p.memory_mib}m", "--memory-swap", f"{p.memory_mib}m",
                "--cpus", p.cpus, "--ulimit", f"nofile={p.nofile}:{p.nofile}", "--ulimit", "core=0:0",
                "--workdir", TESTBED, "--env", f"HOME={HOME}",
                "--mount", f"type=bind,source={self.stage.dir},target={STAGE_DIR},readonly",
                "--mount", f"type=bind,source={self.inputs.dir},target={INPUTS_DIR},readonly",
                "--entrypoint", "tail", self.image, "-f", "/dev/null"]

    def _open(self) -> ContainerProxy:
        if self._used:
            self._fault("refused", TransportRefused("second container"))
        self._used = True
        self._begin(self.profile.attempt_sec)
        try:
            self.inputs.check()
            self.stage.check()
        except TransportFault as exc:
            self._fault(exc.reason)
        try:
            nd.preflight(self.image, deadline=self._deadline)
        except nd.RuntimeFailure:
            self._fault("image")
        if not self._no_image_volumes():
            self._fault("image_volumes")
        argv = self.argv()
        self.journal("planned", self.name)
        self.container_id = self._create_from(self.name, argv)  # CleanupUncertain if unacknowledged
        self.state = "created"
        self.journal("created", self.name)
        self.proxy = ContainerProxy(self)
        return self.proxy

    def _start(self) -> None:
        """Start the container and stage it before run_instance copies or applies anything. The stage
        status comes only from exit codes; staging output is drained, bounded and discarded."""
        if self.container_id is None or self.started:
            raise TransportRefused("start")
        try:
            result = nd._docker("start", self.container_id, timeout=self._timeout())
            ok = result.returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        state = self._inspect(self.container_id) if ok else None
        if state is None or state.get("Running") is not True:
            self._fault("engine")
        self.started = True
        if self.sampler is not None:
            # The host PID comes from the same trusted State document; the cgroup is resolved once
            # while the container runs, because its scope disappears when the container stops.
            if self._expired():
                self._measure(self.sampler.skip)
            else:
                self._measure(self.sampler.attach, self.container_id, state.get("Pid"))
            self._sample("start")
        steps = {
            "stage_env": (["tar", "-xf", f"{INPUTS_DIR}/{ENV_ARCHIVE}", "-C", ENV_DIR, "--strip-components=1",
                           "--no-same-owner"], None),
            "stage_source": (["/bin/bash", "-c", STAGE_SOURCE, "gymhub-stage",
                              f"{INPUTS_DIR}/{SOURCE_ARCHIVE}"], TESTBED),
            "stage_index": (["/bin/bash", "-c", 'rm -f .git/index && git read-tree "$1"',
                             "gymhub-stage", self.base], TESTBED),
            "stage_head": (["/bin/bash", "-c", 'test "$(git rev-parse --verify --quiet "HEAD^{commit}")" = "$1"',
                            "gymhub-stage", self.base], TESTBED),
            "stage_clean": (["/bin/bash", "-c", 's="$(git status --porcelain=v1 --untracked-files=all '
                             '--ignored=matching)" && test -z "$s"'], TESTBED),
        }
        for op in STAGE_OPS:
            argv, workdir = steps[op]
            try:
                code, _ = self._exec(op, argv, wall=self.profile.stage_wall_sec, keep=STAGE_KEEP, workdir=workdir,
                                     count=False)
            except LimitExceeded as exc:
                if exc.reason == "cancelled":
                    raise
                self._fault(op)  # a trusted staging step that overran is a preparation fault
            if code != 0:
                self._fault(op)
        self.staged = True

    def _no_image_volumes(self) -> bool:
        """True only if the engine positively reports that the image declares no volumes. Declared volumes
        would give the container implicit anonymous volumes on host storage, outside every tmpfs bound."""
        try:
            found = nd._docker("image", "inspect", "--format", "{{json .Config.Volumes}}", self.image,
                               timeout=self._timeout())
        except (OSError, subprocess.SubprocessError):
            return False
        if found.returncode != 0:
            return False
        return found.stdout.strip() in (b"null", b"{}")

    def _running(self) -> bool:
        state = self._inspect(self.container_id)
        return state is not None and state.get("Running") is True

    def _kill(self, reason: str) -> None:
        if self.limit is None:
            self.limit = reason
        self._sample("before_kill")  # the container's cgroup is gone once it is killed
        try:
            nd._docker("kill", self.container_id, timeout=self._timeout())
        except (OSError, subprocess.SubprocessError):
            pass

    def _close(self) -> None:
        """Remove and confirm; CleanupUncertain (journal "uncertain") otherwise. Idempotent once removed."""
        if self.container_id is None or self.state in ("removed", "uncertain"):
            if self.state == "uncertain":
                raise nd.CleanupUncertain(self.name)
            return
        if self.sampler is not None:
            try:
                if self.started and self.limit is None:
                    self._sample("before_close")  # still running: removal stops it and its cgroup
            finally:
                self._measure(self.sampler.release)
        if self.started and not self.oom_killed:
            _started, self.oom_killed = self._state(self.container_id)
        self._remove(self.name, self.container_id, self._current)

    def _ensure_closed(self) -> None:
        if self.state == "uncertain":
            raise nd.CleanupUncertain(self.name)
        self._close()

    # --- bounded exec -----------------------------------------------------------------------------------------

    def _exec(self, op: str, argv: list[str], *, wall: float, keep: int, workdir: str | None = None,
              stdin: bytes | None = None, count: bool = True) -> tuple[int, bytes]:
        """One `docker exec` as uid 10001 with stdout+stderr merged in the container. Returns (exit, output).
        Kills the whole container and raises LimitExceeded on timeout, overflow or cancellation."""
        if self.limit is not None:
            raise LimitExceeded(self.limit)
        if self.container_id is None or not self.started:
            raise TransportRefused("exec before start")
        if count:
            if self.execs >= MAX_EXECS:
                raise TransportRefused("too many execs")
            self.execs += 1
        if self._deadline is not None and self._deadline - time.monotonic() < wall + self.management_sec / 2:
            self._fault("budget")  # never shorten an allowance: that would turn our shortfall into a verdict
        cmd = ["docker", "exec"] + (["-i"] if stdin is not None else []) + ["--user", USER]
        if workdir is not None:
            cmd += ["--workdir", workdir]
        cmd += [self.container_id, "/bin/bash", "-c", MERGE, "gymhub", *argv]
        run = self._current = nd._Run()
        stop = threading.Event()
        writer = None
        try:
            run.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        except OSError:
            self._fault("engine")
        run.out = nd._Drain(run.proc.stdout, keep, stop.set)
        if op == "eval":
            self.eval_output = run.out
        run.err = nd._Drain(run.proc.stderr, ERR_KEEP)
        for thread in (run.out, run.err):
            thread.start()
            run.threads.append(thread)
        if stdin is not None:
            writer = threading.Thread(target=self._feed, args=(run.proc.stdin, stdin), daemon=True)
            writer.start()
        deadline = time.monotonic() + wall
        reason = None
        while run.proc.poll() is None:
            if self.cancel is not None and self.cancel.is_set():
                reason = "cancelled"
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                reason = "wall_timeout"
                break
            if stop.wait(min(0.05, remaining)):
                reason = "output_limit"
                break
        if reason is not None:
            self._kill(reason)
        settled = self._settle(run)
        if writer is not None:
            writer.join(timeout=self._timeout())
        if reason is None and run.out.overflow:  # the client exited before its reader saw the excess
            reason = "output_limit"
            self._kill(reason)
        entry = {"op": op}
        if reason is not None:
            entry["limit"] = reason
            run.timed_out, run.cancelled = reason == "wall_timeout", reason == "cancelled"
            self._record(entry)
            raise LimitExceeded(reason)
        if not settled or (writer is not None and writer.is_alive()) or run.out.read_failed or run.err.read_failed:
            self._record({"op": op, "fault": "output_stream"})
            self._fault("output_stream")
        if not self._running():
            self._record({"op": op, "fault": "engine"})
            self._fault("engine")  # the container died under an exec we did not stop
        self._sample(op)
        entry["exit"] = run.proc.returncode
        self._record(entry)
        return run.proc.returncode, bytes(run.out.data)

    @staticmethod
    def _feed(stream, data: bytes) -> None:
        try:
            stream.write(data)
        except OSError:
            pass
        finally:
            try:
                stream.close()
            except OSError:
                pass

    # --- the hooks run_instance calls -----------------------------------------------------------------------

    def _proxy_exec(self, cmd, workdir, user, extra) -> ExecResult:
        key_cmd = tuple(cmd) if isinstance(cmd, list) else cmd
        op = PROXY_COMMANDS.get((key_cmd, workdir, user)) if not extra and isinstance(key_cmd, (str, tuple)) else None
        if op is None:
            self._fault("refused", TransportRefused("exec"))
        argv = shlex.split(cmd) if isinstance(cmd, str) else list(cmd)
        code, output = self._exec(op, argv, wall=self.profile.exec_wall_sec, keep=self.profile.exec_keep_bytes,
                                  workdir=workdir)
        return ExecResult(code, output)

    def create_container(self, test_spec, client, run_id, logger):
        if not isinstance(client, RefusingClient):
            self._fault("refused", TransportRefused("client"))
        if (getattr(test_spec, "instance_id", None) != self.instance_id
                or getattr(test_spec, "image", None) != self.image_name
                or getattr(test_spec, "image_assets", None)):
            self._fault("refused", TransportRefused("test spec"))
        return self._open()

    def copy_to_container(self, container, src, dst):
        if container is not self.proxy or self.proxy is None:
            self._fault("refused", TransportRefused("copy target"))
        dst = str(PurePosixPath(dst))
        try:
            data = self._read_host_file(Path(src))
        except (OSError, ValueError):
            self._fault("refused", TransportRefused("copy source"))
        if dst == EVAL_DEST:
            try:
                self.stage.check()
            except TransportFault:
                self._fault("stage")
            if hashlib.sha256(data).hexdigest() != self.stage.digest:
                self._fault("refused", TransportRefused("eval script differs from the staged one"))
            self.eval_mapped = True
            self._record({"op": "eval_map", "exit": 0})
            return
        if dst != PATCH_DEST:
            self._fault("refused", TransportRefused("copy destination"))
        self._copy_patch(data)

    def _copy_patch(self, data: bytes) -> None:
        if type(data) is not bytes or len(data) > sb.MAX_PATCH_BYTES:
            self._fault("refused", TransportRefused("patch size"))
        code, _ = self._exec("copy", ["/bin/bash", "-c", 'umask 022; set -C; cat > "$1"', "gymhub-copy", PATCH_DEST],
                             wall=self.profile.exec_wall_sec, keep=COPY_KEEP, stdin=data)
        if code != 0:
            self._fault("copy")

    def _read_host_file(self, path: Path) -> bytes:
        limit = max(sb.MAX_PATCH_BYTES, MAX_EVAL_SCRIPT_BYTES)
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise ValueError("copy source outside its bounds")
            data = os.read(fd, limit + 1)
        finally:
            os.close(fd)
        if len(data) > limit:
            raise ValueError("copy source outside its bounds")
        return data

    def exec_run_with_timeout(self, container, cmd, timeout=60):
        """Upstream signature and return shape: (decoded output, timed_out, runtime). A timeout returns
        timed_out=True after the whole container is killed; overflow and cancellation raise."""
        if container is not self.proxy or self.proxy is None or cmd != EVAL_CMD or not self.eval_mapped:
            self._fault("refused", TransportRefused("eval exec"))
        return self._eval(timeout)

    def _eval(self, timeout):
        wall = self.profile.eval_wall_sec
        if timeout is not None:
            if type(timeout) not in (int, float) or timeout <= 0:
                self._fault("refused", TransportRefused("timeout"))
            wall = min(wall, timeout)
        started = time.monotonic()
        try:
            code, output = self._exec("eval", ["/bin/bash", STAGED_EVAL], wall=wall,
                                      keep=self.profile.eval_keep_bytes)
        except LimitExceeded as exc:
            self.eval_output_bytes = len(self._current.out.data) if self._current.out is not None else 0
            if exc.reason != "wall_timeout":
                raise
            output = bytes(self._current.out.data) if self._current.out is not None else b""
            return output.decode(errors="replace"), True, time.monotonic() - started
        finally:
            # Host wall time of the eval exec (kill and settle included); telemetry only.
            self.eval_wall_ms = int((time.monotonic() - started) * 1000)
        self.eval_output_bytes = len(output)
        return output.decode(errors="replace"), False, time.monotonic() - started

    def cleanup_container(self, client, container, logger):
        if container is None:
            return
        if container is not self.proxy:
            self._fault("refused", TransportRefused("cleanup target"))
        self._close()

    # --- entry points ---------------------------------------------------------------------------------------

    @contextmanager
    def installed(self, run_evaluation):
        """Swap exactly the four transport globals of the pinned run_evaluation module, then restore them.
        Refuses a module whose pinned interface differs. On exit, the container is removed and confirmed,
        and cleanup uncertainty raises even if upstream swallowed every earlier exception."""
        expected = {"GIT_APPLY_CMDS": list(GIT_APPLY_CMDS), "CONTAINER_PATCH_FILE": PATCH_DEST,
                    "CONTAINER_WORKDIR": UPSTREAM_WORKDIR, "CONTAINER_USER": UPSTREAM_USER}
        for name, value in expected.items():
            if getattr(run_evaluation, name, None) != value:
                raise TransportRefused("pinned interface: " + name)
        if not all(callable(getattr(run_evaluation, name, None)) for name in HOOKS + ("run_instance",)):
            raise TransportRefused("pinned interface: hooks")
        if not _INSTALL_LOCK.acquire(blocking=False):
            raise TransportRefused("another transport is installed")
        originals = {name: getattr(run_evaluation, name) for name in HOOKS}
        try:
            for name in HOOKS:
                setattr(run_evaluation, name, getattr(self, name))
            try:
                yield self
            finally:
                for name, value in originals.items():
                    setattr(run_evaluation, name, value)
                self._ensure_closed()
        finally:
            _INSTALL_LOCK.release()

    def run_official(self, run_evaluation, test_spec, pred, run_id, *, timeout, skip_patch=False):
        """The actual pinned run_instance under the bounded transport. Returns its (instance_id, report) or
        None. Faults and limits that upstream swallows are in summary(). CleanupUncertain always propagates."""
        with self.installed(run_evaluation):
            return run_evaluation.run_instance(test_spec, pred, RefusingClient(), run_id, timeout=timeout,
                                               skip_patch=skip_patch)


def leftovers() -> list[str]:
    """Containers carrying this adapter's label (CI teardown)."""
    result = nd._docker("ps", "-aq", "--filter", f"label={LABEL}")
    if result.returncode != 0:
        raise TransportFault("engine")
    return result.stdout.decode("ascii", "replace").split()
