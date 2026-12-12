"""Versioned documents for environment tasks (RFC 001 §3; decisions in docs/design/stateful-tasks/adr.md).

Every document carries `"schema": 1`. A reader accepts the versions it knows and refuses newer ones
(`UnknownSchema`), so an old worker never misreads a new document. Changes are additive: a new optional
field keeps the version; a renamed, removed or re-typed field bumps it, with a reader for the old one.

Store collections (one document per id, same shape in SQLite and Firestore):

    task_versions/{task_version_id}   TaskVersion: immutable once published
    entrants/{entrant_id}             Entrant: a roster of humans and agents
    sessions/{session_id}             Session: one attempt's workspace and its state (states.py)
    submissions/{submission_id}       Submission: an immutable snapshot hash, idempotent per key
    results/{submission_id}           Result: what the verifier said; one per submission
    competitions/{competition_id}     Competition: task versions, window, rules

Existing gyms keep their own documents (gyms/, problems/, jobs/, progress/, leaderboard/). A native
exercise has a TaskVersion only as a view (`native_task_version`), never stored, so nothing about them
changes.

Standard library only: the runner in the worker image imports this too.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
from dataclasses import dataclass, field

SCHEMA = 1

RUNTIMES_NATIVE = ("gymkit", "gpu_gym")  # gymhub/packages.py RUNTIMES, unchanged
RUNTIME_HARBOR = "harbor"  # environment tasks in Harbor's layout (docs/design/stateful-tasks/harbor-spike.md)
MODES = ("practice", "competition", "assessment")
MEMBER_KINDS = ("human", "agent")
RESULT_STATUSES = ("passed", "failed", "verifier_error", "infra_error", "cancelled")
VERIFICATION_TIERS = ("self_reported", "trusted_worker")  # later: "supervised"
SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")


class UnknownSchema(ValueError):
    """A document from a newer (or unknown) schema version."""


class BadDocument(ValueError):
    pass


def _check(cond: bool, message: str) -> None:
    if not cond:
        raise BadDocument(message)


class _Doc:
    """to_dict/from_dict for the dataclasses below: unknown keys are kept out, missing optional ones defaulted."""

    def to_dict(self) -> dict:
        out = dataclasses.asdict(self)
        out["schema"] = SCHEMA
        return out

    @classmethod
    def from_dict(cls, data: dict):
        if not isinstance(data, dict):
            raise BadDocument(f"{cls.__name__}: not an object")
        version = data.get("schema", SCHEMA)
        if version != SCHEMA:
            raise UnknownSchema(f"{cls.__name__}: schema {version!r}, this reader knows {SCHEMA}")
        names = {f.name for f in dataclasses.fields(cls)}
        values = {key: value for key, value in data.items() if key in names}
        try:
            doc = cls(**values)
        except TypeError as exc:  # a required field is missing
            raise BadDocument(f"{cls.__name__}: {exc}") from None
        doc.validate()
        return doc

    def validate(self) -> None:  # overridden
        pass


@dataclass
class TaskVersion(_Doc):
    """One immutable version of a task. Practice, sessions, submissions and standings all name this id."""

    gym_id: str
    task_id: str
    version: str  # the author's version ("0.1.0") or, for native exercises, the gym package digest
    digest: str  # sha256:<hex> of the task's files (public + private): the identity that matters
    runtime: str  # "gymkit" | "gpu_gym" | "harbor"
    title: str = ""
    source_url: str = ""
    source_commit: str = ""
    license: str = ""
    image: str = ""  # environment image by digest (repo@sha256:...); empty for native runtimes
    verifier_image: str = ""  # separate verifier image by digest, if any
    instructions_ref: str = ""  # public: blob key of instruction.md + environment
    verifier_ref: str = ""  # private: blob key of tests/ and solution/; never sent to browsers or sessions
    requires: dict = field(default_factory=dict)  # {"cpus", "memory_mb", "storage_mb", "gpus", "gpu_types", "arch"}
    limits: dict = field(default_factory=dict)  # {"wall_sec", "idle_sec", "verify_sec"}
    network: str = "none"  # "none" | "allowlist" (public egress is never granted to sessions)
    rubric_version: str = "1"
    modes: list = field(default_factory=lambda: ["practice"])
    team: dict = field(default_factory=dict)  # RFC 002: {"parts": [{id, title, paths, weight}], "system": {...}}; {} = solo task

    @property
    def id(self) -> str:
        return task_version_id(self.gym_id, self.task_id, self.digest)

    def validate(self) -> None:
        _check(bool(self.gym_id) and bool(self.task_id), "TaskVersion: gym_id and task_id are required")
        _check(bool(SHA256.match(self.digest)), f"TaskVersion: digest must be sha256:<64 hex>, got {self.digest!r}")
        _check(self.runtime in RUNTIMES_NATIVE + (RUNTIME_HARBOR,), f"TaskVersion: unknown runtime {self.runtime!r}")
        _check(all(mode in MODES for mode in self.modes), f"TaskVersion: modes must be within {MODES}")
        _check(self.network in ("none", "allowlist"), "TaskVersion: network must be none or allowlist")
        if self.runtime == RUNTIME_HARBOR:
            _check("@sha256:" in self.image, "TaskVersion: a harbor task's image must be pinned by digest")


def task_version_id(gym_id: str, task_id: str, digest: str) -> str:
    return f"{gym_id}__{task_id}__{digest.split(':', 1)[-1][:16]}"


@dataclass
class Member(_Doc):
    kind: str  # "human" | "agent"
    id: str  # human: the board uid; agent: an id the owner chose ("my-claude-harness")
    name: str = ""
    model: str = ""  # agents: model id where known
    harness: str = ""  # agents: harness/version where known
    declared: bool = True  # self-declared (not observed)

    def validate(self) -> None:
        _check(self.kind in MEMBER_KINDS, f"Member: kind must be one of {MEMBER_KINDS}")
        _check(bool(self.id), "Member: id is required")


@dataclass
class Entrant(_Doc):
    """Who competes: one human, one agent, or a team of any mix. Owned by one board user (the captain)."""

    entrant_id: str
    owner_uid: str
    name: str
    members: list = field(default_factory=list)  # [Member as dict]

    def validate(self) -> None:
        _check(bool(self.entrant_id) and bool(self.owner_uid), "Entrant: entrant_id and owner_uid are required")
        _check(bool(self.members), "Entrant: at least one member")
        for member in self.members:
            Member.from_dict(member)

    def counts(self) -> tuple[int, int]:
        humans = sum(1 for m in self.members if m["kind"] == "human")
        return humans, len(self.members) - humans

    def view(self) -> str:
        """The leaderboard view (RFC 001 §5), derived from the roster, never stored separately."""
        return roster_view(*self.counts())

    def snapshot(self) -> dict:
        """The roster as frozen into a session at start: later roster edits never change an attempt."""
        return {"entrant_id": self.entrant_id, "name": self.name, "members": [dict(m) for m in self.members],
                "view": self.view()}


def roster_view(humans: int, agents: int) -> str:
    if humans == 1 and agents == 0:
        return "human"
    if humans == 0 and agents == 1:
        return "agent"
    if humans == 1 and agents == 1:
        return "human+agent"
    if humans >= 2 and agents == 0:
        return "human-team"
    if humans == 0 and agents >= 2:
        return "agent-team"
    if humans >= 1 and agents >= 1:
        return "hybrid-team"
    raise BadDocument("an entrant needs at least one member")


@dataclass
class Session(_Doc):
    session_id: str
    task_version_id: str
    entrant: dict  # Entrant.snapshot() at start: immutable
    mode: str
    state: str = "queued"  # states.py
    worker_id: str = ""  # the worker that holds the lease ("local" for a learner's own machine)
    lease_id: str = ""  # fencing token: a write from any other lease is refused (as jobs/ do)
    lease_expires_at: float = 0.0
    created_at: float = 0.0
    started_at: float = 0.0  # when it became ready: the wall clock runs from here, reconnects do not reset it
    deadline: float = 0.0
    last_activity_at: float = 0.0
    workspace_ref: str = ""  # where the live workspace is (worker-local container name)
    budget: dict = field(default_factory=dict)  # {"cpus", "memory_mb", "storage_mb", "wall_sec", "idle_sec"}
    submission_id: str = ""
    error: str = ""  # for failed: what went wrong, and whose fault (`fault`)
    fault: str = ""  # "user" | "infra" | ""
    history: list = field(default_factory=list)  # [{"from", "to", "at", "by"}]
    competition_id: str = ""  # competitions/{id} when the attempt is part of one (mode "competition")

    def validate(self) -> None:
        from gymhub.envtasks import states

        _check(bool(self.session_id) and bool(self.task_version_id), "Session: session_id and task_version_id are required")
        _check(self.mode in MODES, f"Session: mode must be one of {MODES}")
        _check(self.state in states.STATES, f"Session: unknown state {self.state!r}")
        _check(self.fault in ("", "user", "infra"), "Session: fault must be user, infra or empty")


@dataclass
class Submission(_Doc):
    submission_id: str
    session_id: str
    snapshot: str  # sha256:<hex> of the normalized workspace tar (snapshot.py)
    snapshot_ref: str  # blob key; immutable
    idempotency_key: str  # the client's key: the same key never makes a second submission
    submitted_at: float
    size_bytes: int = 0

    def validate(self) -> None:
        _check(bool(SHA256.match(self.snapshot)), "Submission: snapshot must be sha256:<64 hex>")
        _check(bool(self.idempotency_key), "Submission: idempotency_key is required")


def submission_id(session_id: str, idempotency_key: str) -> str:
    """Deterministic, so a retried submit lands on the same document instead of a second score."""
    return "sub_" + hashlib.sha256(f"{session_id}\n{idempotency_key}".encode()).hexdigest()[:24]


def valid_reward(value) -> bool:
    """The normalized task reward. Boolean, non-finite and out-of-range values cannot rank."""
    return type(value) in (int, float) and 0 <= value <= 1


@dataclass
class Result(_Doc):
    submission_id: str
    status: str  # passed | failed | verifier_error | infra_error | cancelled
    reward: float | None = None  # 0..1; None unless the verifier produced one
    components: dict = field(default_factory=dict)  # every numeric key of reward.json, as given
    elapsed_ms: int = 0  # from session ready to submit
    verify_ms: int = 0
    resources: dict = field(default_factory=dict)  # {"cpu_sec", "max_rss_mb"} where measured
    hardware: str = ""  # routing.hardware() of the verifying worker
    agent_cost_usd: float | None = None  # unknown is None, never 0
    verifier_version: str = ""  # the task version's digest + rubric version
    tier: str = "self_reported"  # VERIFICATION_TIERS
    worker_id: str = ""
    provenance: dict = field(default_factory=dict)  # {"harbor": "0.28.0", "image": ..., "snapshot": ...}
    artifacts: list = field(default_factory=list)  # blob keys (verifier stdout, ctrf.json)

    def validate(self) -> None:
        _check(self.status in RESULT_STATUSES, f"Result: status must be one of {RESULT_STATUSES}")
        _check(self.tier in VERIFICATION_TIERS, f"Result: tier must be one of {VERIFICATION_TIERS}")
        if self.status in ("passed", "failed"):
            _check(valid_reward(self.reward), "Result: passed/failed need a numeric reward in 0..1")
        if self.status in ("verifier_error", "infra_error", "cancelled"):
            _check(self.reward is None, "Result: an error is never scored (reward must be None, not 0)")

    def rankable(self) -> bool:
        """Only verified scores of finished verifications rank; errors and self-reported runs do not."""
        return self.status in ("passed", "failed") and self.tier == "trusted_worker" and valid_reward(self.reward)


@dataclass
class Competition(_Doc):
    competition_id: str
    title: str
    task_versions: list  # [task_version_id]
    starts_at: float  # UTC epoch seconds
    ends_at: float
    eligibility: dict = field(default_factory=dict)  # {"views": [...], "invite_only": bool}
    attempt_limit: int = 0  # submissions per entrant per task; 0 = unlimited
    budget_class: str = "cpu-small"  # resource cohort: 2 vCPU / 4 GiB / 45 min by default
    ranking_rule: str = "reward-desc,elapsed-asc,submission-asc@1"
    tier: str = "trusted_worker"

    def validate(self) -> None:
        _check(self.ends_at > self.starts_at, "Competition: ends_at must be after starts_at")
        _check(bool(self.task_versions), "Competition: at least one task version")
        _check(self.tier in VERIFICATION_TIERS, "Competition: unknown tier")


def native_task_version(gym_id: str, slug: str, gym_doc: dict | None, digest: str) -> TaskVersion:
    """How an existing exercise appears in the new contract: a read-only view, never stored.
    Its runtime, requirements and grading stay exactly what gymhub/packages.py and routing.py say."""
    gym_doc = gym_doc or {}
    runtime = gym_doc.get("runtime") or "gymkit"
    return TaskVersion(gym_id=gym_id, task_id=slug, version=digest.split(":", 1)[-1][:12], digest=digest,
                       runtime=runtime, title=gym_doc.get("title", ""), requires=dict(gym_doc.get("requires") or {}),
                       modes=["practice"])


def canonical_json(doc: dict) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()


def schema_summary() -> dict[str, list[str]]:
    """Field names per document (docs and the compatibility test pin these)."""
    return {cls.__name__: [f.name for f in dataclasses.fields(cls)]
            for cls in (TaskVersion, Member, Entrant, Session, Submission, Result, Competition)}

