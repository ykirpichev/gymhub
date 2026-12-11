"""Bounded native CPU functional verification, profile `native-cpu-functional@2`. A CI harness supervisor.

docs/design/arena/native-verifier-isolation.md, "Amendment: bounded verifier execution". The case generator,
reference, response parser and comparator run only in short-lived verifier containers (worker.py, a verifier
image separate from the candidate image); this host process imports and executes no task code and never
parses a candidate response. It stages a private grader slice (native_slice.py), validates bounded verifier
frames (native_sandbox/frames.py), builds requests, forwards raw response bytes and keeps the books.

    qualify_offline(gym_dir, slug=..., params=..., key=..., ...)  -> Qualification, or QualificationRefused
    Frozen.from_config(config, candidate_image_id=..., verifier_image_id=...)   the attempt's binding
    Attempt(frozen, gym_dir=..., key=..., solution=..., starter=..., workdir=...).run()  -> Verdict
    Attempt.cancel()                                     from another thread: no outcome, late frames dropped

`Frozen` validates the whole supported binding itself (a direct construction too): from_config rebuilds the
configuration with native.bounded_grading_config and refuses any difference, so no caller has to remember
an outside validator. Role caps are read-only after validation.

An attempt: the static unchanged-starter check (no container); a private 0700 attempt directory that owns
everything the attempt writes (slice, stage, every operation's files); the slice snapshot (once) and its
digest; the engine preflight (seccomp present and not unconfined, both images present by ID) bounded by
the slack before the recheck's allowance; the `qualify` recheck in a verifier container (its root must
equal the frozen root); then per case the candidate container and a `compare` verifier container that
receives the exact request, the raw response, a control built only from the validated recheck, and the
frozen root and index as separate arguments.

Outcome precedence, after every operation and again after the final cleanup: a held container name
(CleanupUncertain) > owned files that could not be removed (CleanupIncomplete) > cancellation
(AttemptCancelled, no outcome) > a verdict produced after the attempt's window (infra window_exhausted) >
the verdict.

NOT a qualified runtime: no aggregate crash-surviving budget, no qualified clock, no stop receipts, no
durable ledger or crash recovery, no evidence writer or admission integration (docs/design/arena/native.md).
Local deadlines bound a running supervisor only; they cannot interrupt an uninterruptible kernel or
filesystem operation. Nothing calls this from a route, runner, pool or dispatcher.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
from typing import Callable

from . import native_docker as nd
from . import native_slice
from . import native_verifier as nv
from .native_sandbox import frames, wire

PROFILE = frames.PROFILE
MODE = "functional"
ISOLATION_PROFILE = "linux-container-cpu@2"
DENOMINATOR_RULE = "all-starts@1"
FAILED_REASONS = nv.FAILED_REASONS
INFRA_REASONS = ("runtime_unavailable", "verifier_unavailable", "verifier_protocol", "case_set_drift",
                 "reference_fault", "parser_fault", "window_exhausted")
MAX_CASE_DIAGNOSTICS = nv.MAX_CASE_DIAGNOSTICS
MAX_ATTEMPT_DIAGNOSTICS = nv.MAX_ATTEMPT_DIAGNOSTICS
TMPFS_MB = 16
SUPERVISOR_MEMORY_MB = 256  # stated reserve for this process (frames, drains, staging)
SUPERVISOR_STORAGE_MB = 64  # stated reserve beyond the summed caps below
# Storage caps, summed (amendment, "Traffic, memory and storage"): 66.375 MiB.
STORAGE_CAPS = {"slice": native_slice.MAX_TOTAL_BYTES, "qualify_result": frames.QUALIFY_RESULT_CAP,
                "requests_and_responses": frames.MAX_ATTEMPT_BYTES,
                "compare_controls_and_results": frames.MAX_CASES * (frames.COMPARE_CONTROL_CAP + frames.COMPARE_RESULT_CAP),
                "candidate_diagnostics": MAX_ATTEMPT_DIAGNOSTICS, "tmpfs": TMPFS_MB << 20}
STORAGE_CAP_BYTES = sum(STORAGE_CAPS.values())
ALLOWANCE_RANGES = {"qualify_sec": (1, 1800), "compare_sec": (1, 300), "case_wall_sec": (1, nv.MAX_CASE_WALL_SEC),
                    "container_sec": (1, 120), "reserve_sec": (1, 600)}
ROLE_KEYS = ("memory_mb", "pids", "cpus", "nofile")
MAX_TASK_CPUS = 64


class BindingError(ValueError):
    """A configuration this profile cannot run: refused before launch, no attempt."""


class QualificationRefused(nv.QualificationError):
    """Offline qualification failed (refusal or unavailable verifier): nothing is registered."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class AttemptCancelled(Exception):
    """The supervisor cancelled the attempt: no outcome. Late frames were discarded and every container
    of the session was removed (or is held: CleanupUncertain outranks). The admitted start is not erased;
    no admission integration exists here, so nothing records one either way."""


class CleanupIncomplete(RuntimeError):
    """Owned private files could not be removed: no outcome; `retained` names what is left in place."""

    def __init__(self, retained: list[Path]):
        super().__init__("owned files could not be removed")
        self.retained = list(retained)


class _Infra(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# --- the frozen binding --------------------------------------------------------------------------------

def _int_in(value, low, high, name) -> int:
    if type(value) is not int or not low <= value <= high:
        raise BindingError(f"{name} must be an integer in [{low}, {high}]")
    return value


@dataclass(frozen=True)
class Allowances:
    """Q, G, A, S, R in whole seconds (amendment, "Budget and deadlines")."""
    qualify_sec: int
    compare_sec: int
    case_wall_sec: int
    container_sec: int
    reserve_sec: int

    def __post_init__(self):
        for name, (low, high) in ALLOWANCE_RANGES.items():
            _int_in(getattr(self, name), low, high, name)

    def total(self, n: int) -> int:
        """verify_sec must be at least Q + n(A + G) + (2n + 1)S + R."""
        return self.qualify_sec + n * (self.case_wall_sec + self.compare_sec) + (2 * n + 1) * self.container_sec \
            + self.reserve_sec

    def per_case(self) -> int:
        return self.case_wall_sec + self.compare_sec + 2 * self.container_sec

    def before_recheck(self, n: int) -> int:
        return self.qualify_sec + self.container_sec + n * self.per_case() + self.reserve_sec

    def before_case(self, n: int, i: int) -> int:
        return (n - i) * self.per_case() + self.reserve_sec

    def before_compare(self, n: int, i: int) -> int:
        return self.compare_sec + self.container_sec + (n - i - 1) * self.per_case() + self.reserve_sec

    def as_config(self) -> dict:
        return {name: getattr(self, name) for name in ALLOWANCE_RANGES}


def _role(value, name) -> MappingProxyType:
    if not isinstance(value, (dict, MappingProxyType)) or set(value) != set(ROLE_KEYS):
        raise BindingError(f"{name} role: expected exactly {' '.join(ROLE_KEYS)}")
    _int_in(value["memory_mb"], 64, 4096, f"{name} memory_mb")
    _int_in(value["pids"], 8, 1024, f"{name} pids")
    _int_in(value["nofile"], 16, 1024, f"{name} nofile")
    if type(value["cpus"]) is not str or not nd.CPUS.match(value["cpus"]):
        raise BindingError(f"{name} cpus outside the profile's bounds")
    return MappingProxyType({key: value[key] for key in ROLE_KEYS})  # a read-only copy


@dataclass(frozen=True)
class Roles:
    """Fixed per-role resource caps, read-only once validated. Mounts, image, entry point and hardening
    flags are not configurable."""
    candidate: MappingProxyType
    verifier: MappingProxyType

    def __post_init__(self):
        object.__setattr__(self, "candidate", _role(self.candidate, "candidate"))
        object.__setattr__(self, "verifier", _role(self.verifier, "verifier"))

    def candidate_limits(self, allowances: Allowances) -> nd.Limits:
        c = self.candidate
        return nd.Limits(wall_sec=allowances.case_wall_sec, cpu_sec=allowances.case_wall_sec,
                         memory_mb=c["memory_mb"], pids=c["pids"], tmpfs_mb=TMPFS_MB, nofile=c["nofile"],
                         cpus=c["cpus"])

    def verifier_limits(self, wall_sec: int) -> nd.VerifierLimits:
        v = self.verifier
        return nd.VerifierLimits(wall_sec=wall_sec, cpu_sec=wall_sec, memory_mb=v["memory_mb"], pids=v["pids"],
                                 tmpfs_mb=TMPFS_MB, nofile=v["nofile"], cpus=v["cpus"])

    def peak_memory_mb(self) -> int:
        """Containers run one at a time: the larger role plus the supervisor's reserve."""
        return max(self.candidate["memory_mb"], self.verifier["memory_mb"]) + SUPERVISOR_MEMORY_MB

    def peak_cpus(self) -> Decimal:
        return max(Decimal(self.candidate["cpus"]), Decimal(self.verifier["cpus"]))

    def as_config(self) -> dict:
        return {"candidate": dict(self.candidate), "verifier": dict(self.verifier)}


def check_budget(allowances: Allowances, roles: Roles, case_count: int, *, verify_sec: int, memory_mb: int,
                 storage_mb: int, cpus: int) -> None:
    """Refuse (BindingError), before any launch, a configuration whose full allowances, peak memory, CPU
    quota or summed storage caps do not fit the task's budget."""
    if not isinstance(allowances, Allowances) or not isinstance(roles, Roles):
        raise BindingError("allowances and roles must be validated objects")
    _int_in(case_count, 1, frames.MAX_CASES, "case_count")
    _int_in(cpus, 1, MAX_TASK_CPUS, "cpus")
    for name, value in (("verify_sec", verify_sec), ("memory_mb", memory_mb), ("storage_mb", storage_mb)):
        _int_in(value, 1, 1 << 30, name)
    if allowances.total(case_count) > verify_sec:
        raise BindingError("Q + n(A + G) + (2n + 1)S + R must fit verify_sec")
    if roles.peak_memory_mb() > memory_mb:
        raise BindingError("the larger role's memory plus the supervisor reserve must fit memory_mb")
    if roles.peak_cpus() > cpus:
        raise BindingError("a role's CPU quota exceeds the task's cpus")
    if STORAGE_CAP_BYTES + (SUPERVISOR_STORAGE_MB << 20) > storage_mb << 20:
        raise BindingError("the summed storage caps plus the supervisor reserve must fit storage_mb")


@dataclass(frozen=True)
class Frozen:
    """The attempt's immutable binding. Every invariant is checked here (BindingError), whether built by
    from_config or directly: exercise, params and dependency allowlist, case count and root, slice and
    starter digests, validated allowances and roles that fit the budget, and two distinct local image IDs."""
    slug: str
    params: tuple[str, ...]
    dependencies: tuple[str, ...]
    case_count: int
    root: str = field(repr=False)
    slice_digest: str
    starter_sha256: str
    allowances: Allowances
    roles: Roles
    verify_sec: int
    memory_mb: int
    storage_mb: int
    candidate_image_id: str
    verifier_image_id: str
    cpus: int = 1

    def __post_init__(self):
        try:
            object.__setattr__(self, "params", frames.check_params(self.params))
            if type(self.dependencies) not in (list, tuple):
                raise BindingError("bad dependency allowlist")
            object.__setattr__(self, "dependencies", tuple(self.dependencies))
            native_slice.layout(self.slug, self.dependencies)
        except (frames.FrameError, native_slice.SliceError) as exc:
            raise BindingError(str(exc)) from None
        if type(self.root) is not str or not frames.HEX64.match(self.root):
            raise BindingError("bad case-set root")
        if (type(self.slice_digest) is not str or not self.slice_digest.startswith("sha256:")
                or not frames.HEX64.match(self.slice_digest[7:])):
            raise BindingError("bad slice digest")
        if type(self.starter_sha256) is not str or not frames.HEX64.match(self.starter_sha256):
            raise BindingError("bad starter digest")
        for image in (self.candidate_image_id, self.verifier_image_id):
            if type(image) is not str or not nd.IMAGE_ID.match(image):
                raise BindingError("image IDs must be local content IDs (sha256:...)")
        if self.candidate_image_id == self.verifier_image_id:
            raise BindingError("the candidate image must not be the verifier image")
        check_budget(self.allowances, self.roles, self.case_count, verify_sec=self.verify_sec,
                     memory_mb=self.memory_mb, storage_mb=self.storage_mb, cpus=self.cpus)

    @classmethod
    def from_config(cls, config: dict, *, candidate_image_id: str, verifier_image_id: str) -> "Frozen":
        """Only an exactly supported @2 configuration: rebuilt from its own fields by
        native.bounded_grading_config and required to be identical, so a forged self-consistent
        configuration with unsupported values (another schema, isolation, rule or limits, one image for
        both roles) is refused here, not only by a validator the caller might skip."""
        from . import contracts
        from . import native

        try:
            normalized = json.loads(contracts.canonical_json(config))
            budget = normalized["budget"]
            rebuilt = native.bounded_grading_config(
                slug=normalized["slug"], lang=normalized["lang"], file=normalized["file"],
                params=normalized["params"], dependencies=normalized["dependencies"],
                gym_requires=normalized["gym_requires"], harness_revision=normalized["harness_revision"],
                candidate_image=normalized["candidate_image"], verifier_image=normalized["verifier_image"],
                case_set_digest=normalized["case_set_digest"], case_count=normalized["case_count"],
                slice_digest=normalized["slice_digest"], starter_sha256=normalized["starter_sha256"],
                allowances=normalized["allowances"], roles=normalized["roles"], verify_sec=budget["verify_sec"],
                memory_mb=budget["memory_mb"], storage_mb=budget["storage_mb"], cpus=budget["cpus"])
        except (contracts.ContractError, KeyError, TypeError, ValueError, AttributeError):
            raise BindingError("not a supported native-cpu-functional@2 configuration") from None
        if rebuilt != normalized:
            raise BindingError("not a supported native-cpu-functional@2 configuration")
        for local, pinned in ((candidate_image_id, rebuilt["candidate_image"]),
                              (verifier_image_id, rebuilt["verifier_image"])):
            if type(local) is not str or not nd.IMAGE_ID.match(local) or pinned.rsplit("@", 1)[1] != local:
                raise BindingError("a local image ID is not the configuration's pinned digest")
        return cls(slug=rebuilt["slug"], params=tuple(rebuilt["params"]), dependencies=tuple(rebuilt["dependencies"]),
                   case_count=rebuilt["case_count"], root=rebuilt["case_set_digest"].split(":", 1)[1],
                   slice_digest=rebuilt["slice_digest"], starter_sha256=rebuilt["starter_sha256"],
                   allowances=Allowances(**rebuilt["allowances"]), roles=Roles(**rebuilt["roles"]),
                   verify_sec=budget["verify_sec"], memory_mb=budget["memory_mb"], storage_mb=budget["storage_mb"],
                   cpus=budget["cpus"], candidate_image_id=candidate_image_id, verifier_image_id=verifier_image_id)


# --- runners ---------------------------------------------------------------------------------------

class DockerRunner:
    """The two roles on a real engine: the candidate sandbox (native_docker.DockerSandbox, unchanged role)
    and the verifier container, both with management calls bounded by S and the session's cancel flag."""

    def __init__(self, *, candidate_image: str | None, verifier_image: str, stage: nd.Stage | None,
                 allowances: Allowances, roles: Roles, journal: Callable[[str, str], None],
                 cancel: threading.Event):
        self.roles, self.allowances = roles, allowances
        self.sandbox = None if stage is None else nd.DockerSandbox(
            candidate_image, stage, roles.candidate_limits(allowances), journal,
            management_sec=allowances.container_sec, cancel=cancel, retain_on_uncertain=True)
        self.box = nd.VerifierContainer(verifier_image, journal, management_sec=allowances.container_sec,
                                        cancel=cancel)

    def candidate(self, request: bytes) -> nv.Invocation:
        return self.sandbox(request)

    def verifier(self, op: str, dirs: dict, tail: list, wall_sec: int, frame_cap: int) -> nd.VerifierRun:
        return self.box(op, dirs, tail, self.roles.verifier_limits(wall_sec), frame_cap)


def _preflight(image: str, deadline: float, reason: str) -> None:
    try:
        nd.preflight(image, deadline=deadline)
    except nd.RuntimeFailure:
        raise _Infra(reason) from None


def docker_runner(frozen: "Frozen", stage: nd.Stage | None, journal, cancel, setup_sec: float) -> DockerRunner:
    """The real engine, after its preflight: seccomp present and not unconfined, and both pinned images
    present by ID. The preflight's management calls together end within `setup_sec` (the attempt's slack
    before the recheck's full allowance) and at most S; no slack, no preflight call, so the attempt is
    infrastructure after its start rather than eating a later operation's allowance."""
    deadline = time.monotonic() + min(setup_sec, frozen.allowances.container_sec)
    _preflight(frozen.candidate_image_id, deadline, "runtime_unavailable")
    _preflight(frozen.verifier_image_id, deadline, "verifier_unavailable")
    return DockerRunner(candidate_image=frozen.candidate_image_id, verifier_image=frozen.verifier_image_id,
                        stage=stage, allowances=frozen.allowances, roles=frozen.roles, journal=journal,
                        cancel=cancel)


class _Owner:
    """Every container name the session planned, and whether its removal was confirmed AND journaled.
    Whatever else fails, a name not confirmed removed ends the session with CleanupUncertain."""

    def __init__(self, journal: Callable[[str, str], None] | None):
        self.user = journal or (lambda event, name: None)
        self.state: dict[str, str] = {}
        self.lock = threading.Lock()

    def __call__(self, event: str, name: str) -> None:
        with self.lock:
            if event == "planned":
                self.state[name] = "planned"
                try:
                    self.user(event, name)
                except BaseException:
                    del self.state[name]  # raised before any create: nothing can exist under this name
                    raise
                return
            if event == "removed":
                self.user(event, name)  # a failed record keeps the name held
                self.state[name] = "removed"
                return
            self.state[name] = event
            self.user(event, name)

    def held(self) -> list[str]:
        with self.lock:
            return [name for name, state in self.state.items() if state != "removed"]


def _write(root: Path, prefix: str, name: str, data: bytes) -> Path:
    return nd._read_only_dir(root, prefix, name, data)


def _frame(run: nd.VerifierRun, cap: int, validate, cancel: threading.Event) -> dict:
    """A verifier frame accepted only from a started, unkilled, cleanly exited worker. An observed OOM kill
    or timeout is infrastructure even with a complete frame; a cancellation discards the frame. Any
    malformed frame, whatever it breaks, is verifier_protocol."""
    if cancel.is_set() or run.cancelled:
        raise AttemptCancelled("cancelled")
    if run.started is not True or run.oom_killed or run.timed_out:
        raise _Infra("verifier_unavailable")
    if run.frame_overflow:
        raise _Infra("verifier_protocol")
    if run.exit_code != 0 or not run.frame:
        raise _Infra("verifier_unavailable")
    try:
        return validate(frames.load(run.frame, cap))
    except Exception:
        raise _Infra("verifier_protocol") from None


def _qualified_requests(frame: dict, params) -> list[list]:
    """The argument values of every case, exactly as the frame's trees (re-encoding must reproduce them)."""
    values = []
    try:
        for entry in frame["cases"]:
            args = [wire.decode_value(node) for node in entry["args"]]
            if [wire.encode_value(a) for a in args] != entry["args"]:
                raise _Infra("verifier_protocol")
            wire.encode_request("0" * 32, args)
            values.append(args)
        if frames.root(params, frame["cases"]) != frame["root"]:
            raise _Infra("verifier_protocol")  # the frame's own fields do not make its root
    except _Infra:
        raise
    except Exception:
        raise _Infra("verifier_protocol") from None
    return values


def _qualify_control() -> bytes:
    return frames.canonical({"schema": frames.QUALIFY_CONTROL, "profile": PROFILE})


def _remove_owned(root: Path | None) -> None:
    if root is None:
        return
    try:
        native_slice.remove_tree(root)
    except OSError:
        raise CleanupIncomplete([root]) from None


# --- offline qualification -------------------------------------------------------------------------

@dataclass(frozen=True)
class Qualification:
    count: int
    root: str  # hex; bound as case_set_digest "sha256:<root>"
    params: tuple[str, ...]
    slice_digest: str


def qualify_offline(gym_dir: Path | str, *, slug: str, params, key: bytes, workdir: Path | str,
                    verifier_image: str, allowances: Allowances, roles: Roles, dependencies=(),
                    journal: Callable[[str, str], None] | None = None, runner=None) -> Qualification:
    """Before any admission: snapshot the slice into a private directory, check the engine and the
    verifier image (when no runner is supplied), run `qualify` in a verifier container, check the frame.
    Any refusal or unavailability raises QualificationRefused; nothing is registered. A held container
    name raises CleanupUncertain, files that could not be removed CleanupIncomplete (both outrank)."""
    if not isinstance(allowances, Allowances) or not isinstance(roles, Roles):
        raise BindingError("allowances and roles must be validated objects")
    owner, cancel = _Owner(journal), threading.Event()
    root = native_slice.private_dir(workdir, "qualify")
    keep = False
    try:
        try:
            staged = native_slice.snapshot(gym_dir, slug, params, key, root, dependencies)
        except native_slice.SliceError:
            raise QualificationRefused("slice_invalid") from None
        control = _write(root, "control", "control.json", _qualify_control())
        if runner is None:
            try:
                nd.preflight(verifier_image, deadline=time.monotonic() + allowances.container_sec)
            except nd.RuntimeFailure:
                raise QualificationRefused("verifier_unavailable") from None
            runner = DockerRunner(candidate_image=None, verifier_image=verifier_image, stage=None,
                                  allowances=allowances, roles=roles, journal=owner, cancel=cancel)
        staged.check()
        run = runner.verifier("qualify", {"grader": staged.dir, "control": control}, [], allowances.qualify_sec,
                              frames.QUALIFY_RESULT_CAP)
        frame = _frame(run, frames.QUALIFY_RESULT_CAP, frames.qualify_result, cancel)
        if frame["status"] == "refused":
            raise QualificationRefused(frame["reason"])
        if list(frame["params"]) != list(params):
            raise QualificationRefused("case_shape")
        _qualified_requests(frame, params)
        held = owner.held()
        if held:
            raise nd.CleanupUncertain(held[0])
        return Qualification(count=int(frame["count"]), root=frame["root"], params=tuple(params),
                             slice_digest=staged.digest)
    except nd.CleanupUncertain as exc:
        keep = True
        exc.retained = [*exc.retained, root]
        raise
    except BaseException as exc:
        held = owner.held()
        if held:  # ownership outranks every other failure, a journal callback's included
            keep = True
            uncertain = nd.CleanupUncertain(held[0])
            uncertain.retained = [root]
            raise uncertain from exc
        if isinstance(exc, QualificationRefused) or not isinstance(exc, Exception):
            raise
        raise QualificationRefused(getattr(exc, "reason", "verifier_unavailable")) from None
    finally:
        if not keep:
            _remove_owned(root)


# --- an attempt ------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Verdict:
    evidence: dict  # public-safe: status, reward, coverage, stop reason category, the public root
    diagnostics: tuple[bytes, ...] = field(default=(), repr=False)  # candidate's, private, bounded
    diagnostics_truncated: bool = False
    accounting: dict = field(default_factory=dict)  # local, non-authoritative counters


def evidence(frozen: Frozen, status: str, *, attempted: int, passed: int, index=None, reason=None) -> dict:
    reward = None if status == "infra_error" else {"numerator": int(status == "passed"), "denominator": 1}
    return {"schema": 1, "kind": "native_functional_verdict", "profile": PROFILE, "mode": MODE,
            "case_set_digest": "sha256:" + frozen.root, "status": status, "reward": reward,
            "coverage": {"planned": frozen.case_count, "attempted": attempted, "passed": passed,
                         "unexecuted": frozen.case_count - attempted},
            "stop": None if status == "passed" else {"index": index, "reason": reason}}


class Attempt:
    """One admitted attempt (no admission integration exists: the caller holds the start)."""

    def __init__(self, frozen: Frozen, *, gym_dir: Path | str, key: bytes, solution: bytes, starter: bytes,
                 workdir: Path | str, journal: Callable[[str, str], None] | None = None,
                 runner_factory=docker_runner, clock: Callable[[], float] = time.monotonic):
        if not isinstance(frozen, Frozen):
            raise BindingError("an attempt needs a validated Frozen binding")
        if type(solution) is not bytes or len(solution) > nv.MAX_SOLUTION_BYTES:
            raise ValueError("not an accepted native solution artifact")
        if type(starter) is not bytes or hashlib.sha256(starter).hexdigest() != frozen.starter_sha256:
            raise BindingError("the starter is not the configuration's")
        self.frozen, self.gym_dir, self.key = frozen, Path(gym_dir), key
        self.solution, self.starter, self.workdir = solution, starter, Path(workdir)
        self.owner, self.cancelled = _Owner(journal), threading.Event()
        self.runner_factory, self.clock = runner_factory, clock
        self.root: Path | None = None  # the private directory owning everything this attempt writes
        self.slice: native_slice.Slice | None = None
        self.stage: nd.Stage | None = None
        self.paths: list[Path] = []
        self.deadline: float | None = None
        self.accounting = {"candidate_traffic_bytes": 0, "verifier_traffic_bytes": 0,
                           "verifier_diagnostic_bytes": 0, "stored_bytes_peak": 0, "containers": 0}
        self._diagnostics: list[bytes] = []
        self._retained, self._truncated = 0, False

    def cancel(self) -> None:
        self.cancelled.set()

    # The only test seam: production checks the staged slice before every operation.
    def check_slice(self) -> None:
        self.slice.check()

    def run(self) -> Verdict:
        outcome: BaseException | None = None
        verdict = None
        try:
            verdict = self._run()
        except BaseException as exc:
            outcome = exc
        held = self.owner.held()
        if held:  # outranks everything: keep every owned file a held container may still reference
            uncertain = outcome if isinstance(outcome, nd.CleanupUncertain) else nd.CleanupUncertain(held[0])
            uncertain.retained = [self.root] if self.root is not None else []
            raise uncertain from (None if uncertain is outcome else outcome)
        if isinstance(outcome, nd.CleanupUncertain):  # raised without a journaled name: still hold
            outcome.retained = [self.root] if self.root is not None else []
            raise outcome
        try:
            self._cleanup()
        except CleanupIncomplete as incomplete:
            raise incomplete from outcome
        if self.cancelled.is_set() or isinstance(outcome, AttemptCancelled):
            raise AttemptCancelled("cancelled") from None
        if outcome is not None:
            raise outcome
        if (self.deadline is not None and verdict.evidence["status"] != "infra_error"
                and self.clock() > self.deadline):
            verdict = self._late(verdict)  # a result after the window is never published as a verdict
        return verdict

    def _late(self, verdict: Verdict) -> Verdict:
        cov, stop = verdict.evidence["coverage"], verdict.evidence["stop"]
        late = evidence(self.frozen, "infra_error", attempted=cov["attempted"], passed=cov["passed"],
                        index=stop["index"] if stop else None, reason="window_exhausted")
        return Verdict(late, verdict.diagnostics, verdict.diagnostics_truncated, verdict.accounting)

    def _cleanup(self) -> None:
        self.paths.clear()
        root, self.root = self.root, None
        try:
            _remove_owned(root)
        except CleanupIncomplete:
            self.root = root
            raise

    def _checkpoint(self) -> None:
        if self.cancelled.is_set():
            raise AttemptCancelled("cancelled")

    def _store(self, prefix: str, name: str, data: bytes) -> Path:
        """Write one operation file inside the attempt's private directory and own it at once. A host
        write failure after the start is infrastructure (the partial directory is already gone)."""
        try:
            path = _write(self.root, prefix, name, data)
        except (OSError, nd.RuntimeFailure):
            raise _Infra("runtime_unavailable") from None
        self.paths.append(path)
        stored = (self.slice.bytes if self.slice else 0) + len(self.solution) + sum(
            f.stat().st_size for p in self.paths for f in p.iterdir())
        self.accounting["stored_bytes_peak"] = max(self.accounting["stored_bytes_peak"], stored)
        return path

    def _release(self, *paths: Path) -> None:
        for path in paths:
            nd._remove_dir(path)
            self.paths.remove(path)

    def _verifier(self, runner, op: str, dirs: dict, tail: list, wall: int, cap: int, validate) -> dict:
        self._checkpoint()
        try:
            self.check_slice()
        except native_slice.SliceError:
            raise _Infra("verifier_unavailable") from None
        self.accounting["containers"] += 1
        try:
            run = runner.verifier(op, dirs, tail, wall, cap)
        except (nd.CleanupUncertain, AttemptCancelled):
            raise
        except Exception:
            self._checkpoint()
            raise _Infra("verifier_unavailable") from None
        self.accounting["verifier_diagnostic_bytes"] += run.diagnostic_bytes
        self.accounting["verifier_traffic_bytes"] += len(run.frame or b"")
        return _frame(run, cap, validate, self.cancelled)

    def _run(self) -> Verdict:
        f, allow = self.frozen, self.frozen.allowances
        n = f.case_count
        self._checkpoint()
        check_budget(allow, f.roles, n, verify_sec=f.verify_sec, memory_mb=f.memory_mb, storage_mb=f.storage_mb,
                     cpus=f.cpus)

        def done(status, attempted=0, passed=0, index=None, reason=None):
            self._checkpoint()  # a cancellation discards whatever outcome was about to be returned
            return Verdict(evidence(f, status, attempted=attempted, passed=passed, index=index, reason=reason),
                           tuple(self._diagnostics), self._truncated, dict(self.accounting))

        if nv.is_starter(self.solution, self.starter.decode("utf-8")):
            return done("failed", reason="unchanged_starter")  # static: no container, the start counts
        self.deadline = deadline = self.clock() + f.verify_sec
        attempted, passed, position = 0, 0, None
        try:
            try:
                self.root = native_slice.private_dir(self.workdir, "attempt")
                self.slice = native_slice.snapshot(self.gym_dir, f.slug, f.params, self.key, self.root,
                                                   f.dependencies)
                if self.slice.digest != f.slice_digest:
                    raise native_slice.SliceError("the staged slice is not the configuration's")
                self.stage = nd.Stage(self.root, self.solution)
            except (native_slice.SliceError, OSError, nd.RuntimeFailure):
                raise _Infra("verifier_unavailable") from None
            self._checkpoint()
            try:
                runner = self.runner_factory(f, self.stage, self.owner, self.cancelled,
                                             setup_sec=deadline - self.clock() - allow.before_recheck(n))
            except (_Infra, nd.CleanupUncertain, AttemptCancelled):
                raise
            except Exception:
                raise _Infra("runtime_unavailable") from None
            # The recheck: the whole set again, twice, in its own verifier container.
            if deadline - self.clock() < allow.before_recheck(n):
                raise _Infra("window_exhausted")
            control = self._store("control", "control.json", _qualify_control())
            self.accounting["verifier_traffic_bytes"] += len(_qualify_control())
            frame = self._verifier(runner, "qualify", {"grader": self.slice.dir, "control": control}, [],
                                   allow.qualify_sec, frames.QUALIFY_RESULT_CAP, frames.qualify_result)
            self._release(control)
            if self.clock() > deadline:
                raise _Infra("window_exhausted")
            if frame["status"] == "refused":
                raise _Infra("reference_fault" if frame["reason"] in ("generator_fault", "reference_fault")
                             else "case_set_drift")
            values = _qualified_requests(frame, frame["params"])
            if tuple(frame["params"]) != f.params or int(frame["count"]) != n or frame["root"] != f.root:
                raise _Infra("case_set_drift")
            entries = [{"input": e["input"], "leaf": e["leaf"]} for e in frame["cases"]]
            del frame
            used = 0
            for index in range(n):
                passed, position = index, index
                self._checkpoint()
                if deadline - self.clock() < allow.before_case(n, index):
                    raise _Infra("window_exhausted")
                case_id = secrets.token_hex(16)
                request = wire.encode_request(case_id, values[index])
                if used + len(request) + wire.MAX_MESSAGE_BYTES > frames.MAX_ATTEMPT_BYTES:
                    return done("failed", attempted, index, index, "attempt_limit")
                try:
                    self.stage.check()
                except nd.RuntimeFailure:
                    raise _Infra("runtime_unavailable") from None
                self.accounting["containers"] += 1
                try:
                    result = runner.candidate(request)
                except (nd.CleanupUncertain, AttemptCancelled):
                    raise
                except Exception:
                    self._checkpoint()
                    attempted = index + 1
                    return done("infra_error", attempted, index, index, "runtime_unavailable")
                self._checkpoint()  # a cancellation discards whatever arrived
                attempted = index + 1
                keep = result.diagnostics[:min(MAX_CASE_DIAGNOSTICS, MAX_ATTEMPT_DIAGNOSTICS - self._retained)]
                self._diagnostics.append(keep)
                self._retained += len(keep)
                self._truncated = self._truncated or result.diagnostics_truncated or len(keep) < len(result.diagnostics)
                if result.started is not True:
                    return done("infra_error", attempted, index, index, "runtime_unavailable")
                if self.clock() > deadline:
                    return done("infra_error", attempted, index, index, "window_exhausted")
                if result.timed_out:
                    return done("failed", attempted, index, index, "time_limit")
                if result.oom_killed:
                    return done("failed", attempted, index, index, "memory_limit")
                if result.response_overflow:
                    return done("failed", attempted, index, index, "response_limit")
                response = result.response or b""
                used += len(request) + len(response)
                self.accounting["candidate_traffic_bytes"] = used
                if deadline - self.clock() < allow.before_compare(n, index):
                    raise _Infra("window_exhausted")
                control_bytes = frames.canonical({
                    "schema": frames.COMPARE_CONTROL, "index": str(index), "case_id": case_id, "count": str(n),
                    "root": f.root, "cases": entries, "request_sha256": hashlib.sha256(request).hexdigest(),
                    "response_sha256": hashlib.sha256(response).hexdigest()})
                dirs = {"control": self._store("control", "control.json", control_bytes),
                        "request": self._store("request", "request.json", request),
                        "response": self._store("response", "response.bin", response)}
                self.accounting["verifier_traffic_bytes"] += len(control_bytes)
                verdict = self._verifier(runner, "compare", {"grader": self.slice.dir, **dirs},
                                         [str(index), f.root], allow.compare_sec, frames.COMPARE_RESULT_CAP,
                                         frames.compare_result)
                self._release(*dirs.values())
                if verdict["index"] != str(index) or verdict["control_sha256"] != hashlib.sha256(control_bytes).hexdigest():
                    raise _Infra("verifier_protocol")
                if self.clock() > deadline:
                    return done("infra_error", attempted, index, index, "window_exhausted")
                if verdict["status"] != "passed":
                    return done(verdict["status"], attempted, index, index, verdict["reason"])
            return done("passed", n, n)
        except _Infra as infra:
            return done("infra_error", attempted, passed, position, infra.reason)
        except OSError:
            # Recoverable host I/O faults are infrastructure; final cleanup and any
            # held container still take precedence in run().
            return done("infra_error", attempted, passed, position, "runtime_unavailable")
