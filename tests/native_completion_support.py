"""CI-only integration harness: profile native-cpu-functional@2 verdicts through the schema-1 Arena chain.

This is test code. It is not a runner, a worker, an evidence writer or a dispatcher, and nothing in the
application imports it. It composes the existing board-internal helpers, in the order a reviewed
executor path would, against a private SQLite store that the harness creates and owns (no caller store):

    editions.publish_task / save_draft / freeze (schema 1)
    admission.reserve / bind / materialize
    persistence.receive (the artifact digest only; the bytes stay with the test)
    budgets.hold, completion.create / start          one grant and lease per revision, no renewal
    native_bounded.Attempt.run                       the real verifier session (Docker in CI)
    completion.accept / publish                      the outcome and the evidence digest only
    persistence.read, results.replay, ranking.standings

Before any container starts, `verify` checks that the published task, the @2 configuration, the local
image content IDs and the artifact all match the job's binding (BindingRefused otherwise). An attempt
that ends without a verdict (cancellation, cleanup uncertainty or anything unexpected) is never
accepted. Its job is cancelled into cleanup (NoOutcome). An initial start then stays unfinished,
while a failed recheck leaves the original revision in place.

Board time is the real wall clock in whole seconds. The grant and its lease cover the task's
`verify_sec` from the receipt; the attempt itself enforces the same `verify_sec` on the host's monotonic
clock. Neither is C2: no absolute deadline, stop receipt, qualified executor or provider contract exists
here, and the gates stay closed (schema 2 freeze/admission, the compatibility gate, production_gate).
The compute hold is a zero placeholder in a private CI ledger and results keep their cost unknown.
Evidence retention is a bounded private file in the test's temp tree, not a storage product; the
case-set key is whatever the test passes (the public CI key for the exemplar).
"""

from __future__ import annotations

import hashlib
import os
import platform
import time
from dataclasses import dataclass, replace
from pathlib import Path

from gymhub.envtasks.benchmarks import admission as a
from gymhub.envtasks.benchmarks import budgets as b
from gymhub.envtasks.benchmarks import completion as q
from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import editions as e
from gymhub.envtasks.benchmarks import native
from gymhub.envtasks.benchmarks import native_bounded as nb
from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import persistence as p
from gymhub.envtasks.benchmarks import ranking
from gymhub.envtasks.benchmarks import results as r
from gymhub.store import SqliteStore

EDITION = "native-completion-ci"
WORKER = "ci-native-worker"
DESTINATION = "ci-local-engine"
ARTIFACT_REF = "ci-test-memory"
COMPUTE_HOLD = 0  # a placeholder reservation in a private CI ledger; no price exists, results say unknown
MAX_EVIDENCE_BYTES = 4096


class BindingRefused(Exception):
    """The job, task, configuration, images or artifact do not match: refused before any container."""


class NoOutcome(Exception):
    """The attempt ended without a verdict; nothing was accepted and the job was cancelled into cleanup.
    The message names only the exception type. `retained` lists paths the attempt kept (to remove)."""

    def __init__(self, kind: str, retained=()):
        super().__init__(f"no outcome ({kind})")
        self.kind, self.retained = kind, list(retained)


@dataclass(frozen=True)
class Start:
    entrant: str
    ledger_id: str
    reservation_id: str
    session_id: str
    parent: str | None = None

    @property
    def job_id(self) -> str:
        return q.job_id(self.session_id, self.parent)


def board_now() -> int:
    return int(time.time())


def _private_dir(path: Path) -> Path:
    path.mkdir(mode=0o700)
    os.chmod(path, 0o700)
    return path


class NativeArena:
    """One frozen schema-1 edition holding exactly one native @2 task, in a store this harness owns."""

    def __init__(self, root: Path, *, task: dict, config: dict, candidate_image_id: str, verifier_image_id: str,
                 gym_dir: Path, key: bytes, starter: bytes, runner_factory=nb.docker_runner, journal=None,
                 attempt_limit: int = 4, wall_sec: int = 3600):
        self.root = _private_dir(Path(root))
        self.store = SqliteStore(self.root / "arena.db")
        self.evidence_dir = _private_dir(self.root / "evidence")
        self.work = _private_dir(self.root / "attempts")
        self.config, self.candidate_image_id, self.verifier_image_id = config, candidate_image_id, verifier_image_id
        self.gym_dir, self.key, self.starter = Path(gym_dir), key, starter
        self.runner_factory, self.journal = runner_factory, journal or (lambda event, name: None)
        self.task_id = e.publish_task(self.store, task)["id"]
        now = board_now()
        self.policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [self.task_id],
                       "starts_at": now - 60, "ends_at": now + 2 * wall_sec, "attempt_limit": attempt_limit,
                       "ranking_rule": "resolved-rate@1", "denominator_rule": "all-starts@1",
                       "cohort_digest": c.digest({"cohort": EDITION}),
                       "budget": {"wall_sec": wall_sec, "compute_micro_usd": 0, "model_micro_usd": 0}}
        draft = e.save_draft(self.store, EDITION, self.policy)
        e.freeze(self.store, EDITION, expected_digest=draft["policy_digest"])
        self.policy_digest = draft["policy_digest"]

    # --- the board side ---------------------------------------------------------------------------

    def manifest(self) -> dict:
        return e._task_record(self.store.get(e.TASKS, self.task_id), self.task_id)

    def admit(self, entrant: str, request_key: str) -> Start:
        ticket = a.reserve(self.store, EDITION, entrant, self.task_id, request_key, at=board_now())
        intent = a.bind(self.store, ticket["ledger_id"], ticket["reservation_id"], at=board_now())
        assert a.materialize(self.store, ticket["ledger_id"], ticket["reservation_id"]) == intent
        return Start(entrant, ticket["ledger_id"], ticket["reservation_id"], intent["session_id"])

    def submit(self, start: Start, artifact: bytes) -> dict:
        """The receipt of one artifact. Only its digest reaches the store; the test keeps the bytes."""
        if type(artifact) is not bytes or len(artifact) > self.manifest()["artifact"]["max_bytes"]:
            raise BindingRefused("not an accepted native solution artifact")
        digest = "sha256:" + hashlib.sha256(artifact).hexdigest()
        return p.receive(self.store, start.ledger_id, start.reservation_id, digest, entrant_id=start.entrant,
                         at=board_now())

    def recheck(self, start: Start) -> Start:
        """One fresh functional check for the published initial revision of this same admission."""
        job = self.job(start)
        journal = self.journal_of(start)
        if (start.parent is not None or job["status"] != "benchmark_done" or len(journal["records"]) != 1
                or journal["records"][0] != job["accepted"]["proposal"]
                or journal["records"][0]["outcome"]["status"] not in ("passed", "failed")):
            raise BindingRefused("recheck needs the original published grade at the journal head")
        try:
            original = self.evidence(job["accepted"]["report"]["evidence_digest"])
        except (OSError, ValueError, AssertionError):
            raise BindingRefused("missing or invalid initial evidence") from None
        if original["status"] != journal["records"][0]["outcome"]["status"]:
            raise BindingRefused("initial evidence differs from the published grade")
        check = replace(start, parent=journal["head"])
        self.grant(check)
        return check

    def grant(self, start: Start) -> dict:
        """One hold, one grant and one lease covering the whole verification window (no renewal)."""
        now = board_now()
        identity = start.job_id
        hold = b.hold(self.store, start.session_id, q.hold_key(identity), identity, COMPUTE_HOLD, at=now,
                      lease_sec=b.MAX_LEASE_SEC)
        receipt = self.journal_of(start)["receipt"]
        entry = self.store.get(a.LEDGERS, start.ledger_id)["entries"][start.reservation_id]
        verify_sec = self.manifest()["environment"]["limits"]["verify_sec"]
        expires = min(hold["expires_at"], receipt["submitted_at"] + verify_sec, entry["deadline"])
        authorization = {"worker_id": WORKER, "destination_id": DESTINATION,
                         "deployment_digest": c.digest({"candidate_image_id": self.candidate_image_id,
                                                        "verifier_image_id": self.verifier_image_id}),
                         "artifact_ref": ARTIFACT_REF, "hold_id": hold["hold_id"], "expires_at": expires}
        doc = q.create(self.store, start.ledger_id, start.reservation_id, expected_head=start.parent,
                       reason="reverification" if start.parent else "initial", authorization=authorization, at=now)
        return q.start(self.store, identity, worker_id=WORKER, grant_id=doc["grant"]["id"], lease_id=self.lease(start),
                       at=now, lease_sec=max(1, expires - now))

    @staticmethod
    def lease(start: Start) -> str:
        return "lease-" + start.job_id[3:19]

    def job(self, start: Start) -> dict:
        return q._job(self.store.get(q.JOBS, start.job_id), start.job_id)

    def publish(self, start: Start) -> dict:
        return q.publish(self.store, start.job_id, at=board_now())

    def journal_of(self, start: Start) -> dict:
        return p.read(self.store, start.ledger_id, start.reservation_id)

    def replay(self, start: Start) -> dict:
        records = [rec for s in self.starts_of(start) for rec in self.journal_of(s)["records"]]
        return r.replay(self.store.get(a.LEDGERS, start.ledger_id), self.policy, records, manifest=self.manifest())

    def starts_of(self, start: Start) -> list[Start]:
        """Every bound start in this start's admission ledger (one entrant, one task)."""
        ledger = self.store.get(a.LEDGERS, start.ledger_id)
        return [Start(start.entrant, start.ledger_id, key, entry["session_id"])
                for key, entry in sorted(ledger["entries"].items()) if entry["state"] == "bound"]

    def standings(self, entrants: list[str]) -> dict:
        return ranking.standings(self.store, EDITION, entrants)

    # --- the verifier side ---------------------------------------------------------------------------

    def bind(self, start: Start, artifact: bytes, *, config=None, candidate_image_id=None,
             verifier_image_id=None) -> nb.Frozen:
        """Everything that must match before a container may start; BindingRefused otherwise."""
        config = self.config if config is None else config
        candidate_image_id = self.candidate_image_id if candidate_image_id is None else candidate_image_id
        verifier_image_id = self.verifier_image_id if verifier_image_id is None else verifier_image_id
        job = self.job(start)
        binding = job["binding"]
        if job["status"] != "benchmark_running" or job["cancel"] or job["accepted"] is not None:
            raise BindingRefused("the job is not running an unanswered grant")
        try:
            q._live(job, WORKER, job["grant"]["id"], board_now(), self.lease(start))
        except e.Conflict:
            raise BindingRefused("the grant or lease is not live") from None
        if binding["task_version_id"] != self.task_id or binding["session_id"] != start.session_id:
            raise BindingRefused("the job is for another task or start")
        manifest = self.manifest()
        if binding["verifier_digest"] != c.digest(manifest["verifier"]):
            raise BindingRefused("the job's verifier is not the published task's")
        try:
            native.bounded_profile_config(manifest, config)
            frozen = nb.Frozen.from_config(config, candidate_image_id=candidate_image_id,
                                           verifier_image_id=verifier_image_id)
        except (c.ContractError, nb.BindingError):
            raise BindingRefused("the configuration or an image is not the task's") from None
        if binding["verify_sec"] != frozen.verify_sec:
            raise BindingRefused("the configuration's window is not the task's")
        if (type(artifact) is not bytes or len(artifact) > manifest["artifact"]["max_bytes"]
                or "sha256:" + hashlib.sha256(artifact).hexdigest() != binding["receipt"]["artifact_digest"]):
            raise BindingRefused("the artifact is not the receipt's")
        if hashlib.sha256(self.starter).hexdigest() != frozen.starter_sha256:
            raise BindingRefused("the starter is not the configuration's")
        return frozen

    def verify(self, start: Start, artifact: bytes, *, attempt_hook=None, **binding) -> dict:
        """Run the bound attempt and accept its outcome and evidence digest; returns the accepted job.
        Without a verdict: cancel the job into cleanup and raise NoOutcome (nothing accepted)."""
        frozen = self.bind(start, artifact, **binding)
        job = self.job(start)
        attempt = nb.Attempt(frozen, gym_dir=self.gym_dir, key=self.key, solution=artifact, starter=self.starter,
                             workdir=self.work, journal=self.journal, runner_factory=self.runner_factory)
        if attempt_hook is not None:
            attempt_hook(attempt)
        try:
            verdict = attempt.run()
        except (nb.AttemptCancelled, nd.CleanupUncertain, nb.CleanupIncomplete) as exc:
            q.cancel(self.store, start.job_id, at=board_now())
            raise NoOutcome(type(exc).__name__, getattr(exc, "retained", ())) from None
        except Exception as exc:
            q.cancel(self.store, start.job_id, at=board_now())
            raise NoOutcome(type(exc).__name__) from None
        evidence = verdict.evidence  # public-safe; diagnostics are dropped here, never retained
        retained = evidence
        if start.parent:
            # Functional comparison only. The CI host architecture is not a measured runtime.
            hardware = native.hardware({"arch": platform.machine()})
            original = self.job(replace(start, parent=None))["accepted"]
            agrees, why = native.rerun_agrees(original["proposal"]["outcome"], evidence)
            if not agrees:
                q.cancel(self.store, start.job_id, at=board_now())
                raise NoOutcome(why)
            retained = {"schema": 1, "kind": "ci_native_reverification", "parent": start.parent,
                        "initial_evidence_digest": original["report"]["evidence_digest"],
                        "ci_host": hardware, "verdict": evidence}
        digest = self._retain(retained)
        report = {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": job["grant"]["id"],
                  "outcome": {"status": evidence["status"], "reward": evidence["reward"]}, "evidence_digest": digest}
        return q.accept(self.store, start.job_id, report, worker_id=WORKER, lease_id=self.lease(start),
                        at=board_now())

    def report_of(self, start: Start) -> dict:
        return self.job(start)["accepted"]["report"]

    def _retain(self, evidence: dict) -> str:
        """One bounded private file per distinct evidence document, named by its digest."""
        data = c.canonical_json(evidence)
        if len(data) > MAX_EVIDENCE_BYTES:
            raise BindingRefused("evidence exceeds its bound")
        digest = c.digest(evidence)
        path = self.evidence_dir / (digest.removeprefix("sha256:") + ".json")
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            if path.read_bytes() != data:
                raise BindingRefused("retained evidence differs from its digest") from None
            return digest
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        return digest

    def evidence(self, digest: str) -> dict:
        import json

        path = self.evidence_dir / (digest.removeprefix("sha256:") + ".json")
        data = path.read_bytes()
        value = json.loads(data)
        assert c.digest(value) == digest and c.canonical_json(value) == data
        return value
