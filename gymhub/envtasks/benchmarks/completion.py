"""Board-internal benchmark completion storage; no routes, dispatch or provider operations.

Callers authorize the frozen cohort, approved executor/deployment and scoped artifact, validate
executor evidence and supply trusted board time. IDs/digests are bindings, NOT authentication or
attestation. Only one grant is supported: replacement grants and automatic verifier retries are
intentionally absent. Deployment, retention, bounded reconciliation and provider cleanup gates
in docs/design/arena/completion-protocol.md still block enabling execution.
"""
from __future__ import annotations

import json
import re

from . import admission as a, budgets as b, contracts as c, editions as e, persistence as p, results as r

JOBS = "jobs"
JOB_ID = re.compile(r"bj_[0-9a-f]{64}\Z")
MAX_PUBLICATION_ATTEMPTS = 32
STATES = {"benchmark_queued", "benchmark_running", "benchmark_cleanup", "benchmark_cancelled",
          "benchmark_finishing", "benchmark_done", "benchmark_error"}


def job_id(session_id, expected_head):
    c._match(r.SESSION_ID, session_id, "session ID")
    if expected_head is not None:
        c._match(r.REVISION_ID, expected_head, "expected head")
    return "bj_" + a._hash({"session_id": session_id, "expected_head": expected_head})


def hold_key(identity):
    """Stable first-grant reservation key; never allocate another hold on request replay."""
    c._match(JOB_ID, identity, "job ID")
    return identity + "_grant_0"


def _binding(value):
    c._keys(value, "ledger_id reservation_id session_id task_version_id policy_digest verifier_digest "
            "receipt parent reason admitted_at deadline verify_sec", "completion binding")
    for key in ("ledger_id", "reservation_id"):
        c._match(a.HEX, value[key], key)
    c._match(r.SESSION_ID, value["session_id"], "session ID")
    c._match(c.TASK_ID, value["task_version_id"], "task version")
    for key in ("policy_digest", "verifier_digest"):
        c._match(c.SHA256, value[key], key)
    receipt = value["receipt"]
    c._keys(receipt, "artifact_digest submitted_at", "receipt")
    c._match(c.SHA256, receipt["artifact_digest"], "artifact digest")
    for at in (value["admitted_at"], value["deadline"], receipt["submitted_at"]):
        a._time(at)
    c._integer(value["verify_sec"], 1, "verification limit")
    if not value["admitted_at"] <= receipt["submitted_at"] < value["deadline"]:
        raise c.ContractError("receipt outside admitted attempt")
    parent = value["parent"]
    if parent is None:
        if value["reason"] != "initial":
            raise c.ContractError("initial job needs initial purpose")
    else:
        c._keys(parent, "id revision status recorded_at", "parent")
        c._match(r.REVISION_ID, parent["id"], "parent revision")
        c._integer(parent["revision"], 1, "parent revision")
        a._time(parent["recorded_at"])
        if parent["revision"] >= r.MAX_REVISIONS or parent["recorded_at"] < receipt["submitted_at"]:
            raise c.ContractError("invalid parent bounds")
        allowed = {"reverification": {"passed", "failed"}, "infrastructure_correction": {"infra_error"}}
        if value["reason"] not in allowed or parent["status"] not in allowed[value["reason"]]:
            raise c.ContractError("purpose does not match parent outcome")
    return value


def _parent(binding):
    return binding["parent"]["id"] if binding["parent"] is not None else None


def _grant_id(binding, grant):
    return c.digest({"schema": 1, "binding": binding, "grant": {k: v for k, v in grant.items() if k != "id"}})


def _report(value, grant_id):
    value = json.loads(c.canonical_json(value))
    c._keys(value, "schema kind grant_id outcome evidence_digest", "completion delivery")
    c._header(value, "benchmark_completion_delivery")
    if value["grant_id"] != grant_id:
        raise e.Conflict("completion grant differs")
    c._match(c.SHA256, value["evidence_digest"], "executor evidence digest")
    c._keys(value["outcome"], "status reward", "outcome")
    r._choice(value["outcome"]["status"], {"passed", "failed", "infra_error"}, "completion outcome")
    return value


def _proposal(binding, report, at):
    parent = binding["parent"]
    if parent is not None:
        if at < parent["recorded_at"]:
            raise e.Conflict("acceptance clock predates parent")
        if binding["reason"] == "reverification" and report["outcome"]["status"] == "infra_error":
            raise e.Conflict("reverification must produce a graded outcome")
    return r.result_revision({"schema": 1, "kind": "benchmark_result_revision",
        **{k: binding[k] for k in ("session_id", "task_version_id", "policy_digest", "verifier_digest")},
        **binding["receipt"], "revision": parent["revision"] + 1 if parent else 1,
        "previous": _parent(binding), "reason": binding["reason"], "recorded_at": at,
        "outcome": report["outcome"], "verification": "trusted_worker",
        "participation": {"declared_mode": "unknown", "evidence_level": "declared", "evidence_digest": None},
        "cost": {"model_micro_usd": None, "model_source": "unknown",
                 "compute_micro_usd": None, "compute_source": "unknown"}})


def _job(value, identity):
    """Validate the entire bounded record, including the accepted proposal, on every transition."""
    value = json.loads(c.canonical_json(value))
    c._keys(value, "schema kind id action requires status binding grant lease cancel accepted publication", "completion job")
    c._header(value, "benchmark_completion_job")
    binding = _binding(value["binding"])
    if value["id"] != identity or identity != job_id(binding["session_id"], _parent(binding)):
        raise c.ContractError("completion job identity differs")
    if value["action"] != "benchmark_verify" or value["requires"] != {"benchmark": "completion@1"}:
        raise c.ContractError("missing legacy dispatch fence")
    r._choice(value["status"], STATES, "completion job state")
    if type(value["cancel"]) is not bool:
        raise c.ContractError("invalid cancellation flag")
    grant = value["grant"]
    c._keys(grant, "id worker_id destination_id deployment_digest artifact_ref hold_id resource_id "
            "issued_at expires_at hold_expires_at verification_deadline", "execution grant")
    for key in ("worker_id", "destination_id", "artifact_ref", "resource_id"):
        a._opaque(grant[key], key)
    c._match(c.SHA256, grant["deployment_digest"], "deployment digest")
    c._match(a.HEX, grant["hold_id"], "budget hold ID")
    if grant["hold_id"] != a._hash({"hold_key": hold_key(identity)}):
        raise c.ContractError("hold is not bound to this job's first grant")
    if grant["id"] != _grant_id(binding, grant):
        raise c.ContractError("grant binding digest differs")
    for key in ("issued_at", "expires_at", "hold_expires_at", "verification_deadline"):
        a._time(grant[key])
    deadline = min(binding["deadline"], binding["receipt"]["submitted_at"] + binding["verify_sec"])
    if (grant["verification_deadline"] != deadline or not binding["receipt"]["submitted_at"] <= grant["issued_at"]
            < grant["expires_at"] <= min(grant["hold_expires_at"], deadline)
            or grant["hold_expires_at"] > binding["deadline"]):
        raise c.ContractError("grant exceeds verification or hold window")
    if binding["parent"] is not None and grant["issued_at"] < binding["parent"]["recorded_at"]:
        raise c.ContractError("grant predates its authorized parent")
    lease = value["lease"]
    if lease is not None:
        c._keys(lease, "id started_at expires_at", "execution lease")
        a._opaque(lease["id"], "lease ID")
        a._time(lease["started_at"])
        a._time(lease["expires_at"])
        if not grant["issued_at"] <= lease["started_at"] < lease["expires_at"] <= grant["expires_at"]:
            raise c.ContractError("lease exceeds grant")
    return _evidence(value, binding, grant)


def _evidence(value, binding, grant):
    """Status, lease, accepted proposal and publication consistency of an otherwise validated job.

    Shared by the schema-1 reader and the schema-2 reader (completion_v2); each validates its own
    binding, grant and lease shape first. Pure: raises or returns `value`.
    """
    lease = value["lease"]
    if value["status"] == "benchmark_running" and lease is None:
        raise c.ContractError("running job needs a lease")
    publication = value["publication"]
    c._keys(publication, "state attempts next_at code revision_id", "publication metadata")
    r._choice(publication["state"], {"none", "pending", "published", "conflict", "invalid"}, "publication state")
    c._integer(publication["attempts"], 0, "publication attempts")
    a._time(publication["next_at"])
    if publication["attempts"] > MAX_PUBLICATION_ATTEMPTS:
        raise c.ContractError("publication retry bound exceeded")
    if publication["code"] not in (None, "clock_ahead", "head_conflict", "invalid_publication", "storage_unavailable", "retry_limit"):
        raise c.ContractError("unknown publication error code")
    accepted = value["accepted"]
    if accepted is None:
        if value["status"] in {"benchmark_finishing", "benchmark_done", "benchmark_error"}:
            raise c.ContractError("completion state needs accepted evidence")
        if (value["status"] == "benchmark_queued" and (lease is not None or value["cancel"])
                or value["status"] == "benchmark_cancelled" and (lease is not None or not value["cancel"])
                or value["status"] == "benchmark_cleanup" and lease is None):
            raise c.ContractError("execution state does not match its lease")
        if publication != {"state": "none", "attempts": 0, "next_at": 0, "code": None, "revision_id": None}:
            raise c.ContractError("unaccepted job cannot have publication metadata")
    else:
        c._keys(accepted, "delivery_digest report accepted_at worker_id lease_id proposal revision_id", "accepted completion")
        report = _report(accepted["report"], grant["id"])
        a._time(accepted["accepted_at"])
        if (lease is None or accepted["worker_id"] != grant["worker_id"] or accepted["lease_id"] != lease["id"]
                or not lease["started_at"] <= accepted["accepted_at"] < lease["expires_at"]):
            raise c.ContractError("accepted completion lease differs")
        if accepted["delivery_digest"] != c.digest(report):
            raise c.ContractError("accepted delivery digest differs")
        proposal = _proposal(binding, report, accepted["accepted_at"])
        if accepted["proposal"] != proposal or accepted["revision_id"] != r.revision_id(proposal):
            raise c.ContractError("accepted proposal differs")
        if publication["state"] == "published":
            if publication["revision_id"] != accepted["revision_id"] or value["status"] != _terminal(proposal):
                raise c.ContractError("publication acknowledgement differs")
        elif (publication["state"] == "none" or value["status"] != "benchmark_finishing"
              or publication["revision_id"] is not None):
            raise c.ContractError("accepted completion has invalid publication state")
        state, count, code, due = (publication[k] for k in ("state", "attempts", "code", "next_at"))
        if state == "pending":
            valid = ((count == 0 and code is None and due == accepted["accepted_at"])
                     or (0 < count < MAX_PUBLICATION_ATTEMPTS and code in {"clock_ahead", "storage_unavailable"}
                         and due > accepted["accepted_at"]))
        elif state == "published":
            valid = code is None and due == 0
        elif state == "conflict":
            valid = count > 0 and code == "head_conflict" and due == 0
        else:
            valid = (count > 0 and due == 0 and (code == "invalid_publication"
                     or (code == "retry_limit" and count == MAX_PUBLICATION_ATTEMPTS)))
        if not valid:
            raise c.ContractError("publication metadata is inconsistent")
    return value


def _terminal(proposal):
    return "benchmark_error" if proposal["outcome"]["status"] == "infra_error" else "benchmark_done"


def create(store, ledger_id, reservation_id, *, expected_head, reason, authorization, at):
    """Persist one board-authorized grant/job. Caller validates deployment, cohort and artifact access.

    Reserve the deterministic hold before calling. This helper never releases a hold on a losing
    race: it could belong to the winning grant. No reissue or provider operation is performed.
    """
    a._time(at)
    authorization = json.loads(c.canonical_json(authorization))
    c._keys(authorization, "worker_id destination_id deployment_digest artifact_ref hold_id expires_at", "authorization")
    c._match(a.HEX, authorization["hold_id"], "budget hold ID")
    ledger, entry, policy, manifest = p._context(store, ledger_id, reservation_id)
    journal = p._journal(store.get(p.JOURNALS, entry["session_id"]), ledger, entry, reservation_id, policy, manifest)
    if journal["receipt"] is None:
        raise e.Conflict("verification requires an accepted artifact receipt")
    parent = next((record for record in journal["records"] if r.revision_id(record) == expected_head), None)
    if expected_head is not None and parent is None:
        raise e.Conflict("authorized parent is absent")
    binding = _binding({"ledger_id": ledger_id, "reservation_id": reservation_id, "session_id": entry["session_id"],
        **{k: ledger["context"][k] for k in ("task_version_id", "policy_digest")},
        "verifier_digest": c.digest(manifest["verifier"]), "receipt": journal["receipt"], "reason": reason,
        "parent": {"id": expected_head, "revision": parent["revision"], "status": parent["outcome"]["status"],
                   "recorded_at": parent["recorded_at"]} if parent else None,
        "admitted_at": entry["bound_at"], "deadline": entry["deadline"],
        "verify_sec": manifest["environment"]["limits"]["verify_sec"]})
    identity = job_id(entry["session_id"], expected_head)
    # Retrying issuance after acceptance/expiry returns the original grant without allocating or
    # refreshing anything. Source context must still validate, but its latest head may have advanced.
    existing = store.get(JOBS, identity)
    if existing is not None:
        doc = _job(existing, identity)
        if doc["binding"] != binding or any(doc["grant"][k] != v for k, v in authorization.items()):
            raise e.Conflict("job already has a different authorization")
        return doc
    if journal["head"] != expected_head:
        raise e.Conflict("authorized parent is no longer the head")
    budget = b._open(store.get(b.BUDGETS, entry["session_id"]), b._intent(store, entry["session_id"]), create=False)
    hold = budget["holds"].get(authorization["hold_id"])
    if hold is None or hold["state"] != "held" or not hold["held_at"] <= at < hold["expires_at"]:
        raise e.Conflict("verification needs a live compute hold")
    grant = {**authorization, "issued_at": at, "hold_expires_at": hold["expires_at"], "resource_id": hold["resource"],
             "verification_deadline": min(entry["deadline"], journal["receipt"]["submitted_at"] + binding["verify_sec"])}
    grant["id"] = _grant_id(binding, grant)
    candidate = _job({"schema": 1, "kind": "benchmark_completion_job", "id": identity,
        "action": "benchmark_verify", "requires": {"benchmark": "completion@1"}, "status": "benchmark_queued",
        "binding": binding, "grant": grant, "lease": None, "cancel": False, "accepted": None,
        "publication": {"state": "none", "attempts": 0, "next_at": 0, "code": None, "revision_id": None}}, identity)
    def commit(current):
        if current is None:
            return candidate
        doc = _job(current, identity)
        if doc["binding"] != binding or any(doc["grant"][k] != v for k, v in authorization.items()):
            raise e.Conflict("job already has a different authorization")
        return doc
    return store.transact(JOBS, identity, commit)


def _live(doc, worker_id, grant_id, at, lease_id=None):
    grant = doc["grant"]
    if worker_id != grant["worker_id"] or grant_id != grant["id"] or doc["cancel"]:
        raise e.Conflict("worker or execution grant refused")
    if not grant["issued_at"] <= at < grant["expires_at"]:
        raise e.Conflict("execution grant is not live")
    if lease_id is not None and (doc["lease"] is None or doc["lease"]["id"] != lease_id or not doc["lease"]["started_at"] <= at < doc["lease"]["expires_at"]):
        raise e.Conflict("execution lease is not live")


def start(store, identity, *, worker_id, grant_id, lease_id, at, lease_sec=30):
    """Board-only lease assignment. A lost response recovers this lease; never replaces it."""
    a._time(at)
    a._opaque(lease_id, "lease ID")
    c._integer(lease_sec, 1, "lease duration")
    def commit(current):
        doc = _job(current, identity)
        _live(doc, worker_id, grant_id, at)
        if doc["status"] == "benchmark_running" and doc["lease"]["id"] == lease_id:
            _live(doc, worker_id, grant_id, at, lease_id)
            return doc
        if doc["status"] != "benchmark_queued" or doc["lease"] is not None:
            raise e.Conflict("job cannot start or replace its lease")
        doc["lease"] = {"id": lease_id, "started_at": at, "expires_at": min(at + lease_sec, doc["grant"]["expires_at"])}
        doc["status"] = "benchmark_running"
        return _job(doc, identity)
    return store.transact(JOBS, identity, commit)


def renew(store, identity, *, worker_id, grant_id, lease_id, at, lease_sec=30):
    a._time(at)
    a._opaque(lease_id, "lease ID")
    c._integer(lease_sec, 1, "lease duration")
    def commit(current):
        doc = _job(current, identity)
        _live(doc, worker_id, grant_id, at, lease_id)
        if doc["status"] != "benchmark_running":
            raise e.Conflict("only running work can renew")
        # A slower concurrent heartbeat must not shorten an existing live lease.
        doc["lease"]["expires_at"] = max(doc["lease"]["expires_at"], min(at + lease_sec, doc["grant"]["expires_at"]))
        return _job(doc, identity)
    return store.transact(JOBS, identity, commit)


def accept(store, identity, report, *, worker_id, lease_id, at):
    """Accept only a report whose evidence the trusted caller has already authenticated/validated.

    Outcome and evidence digest are the only report inputs. Scope, identity, revision, receipt,
    participation/cost labels and timestamp come from board state, never from a worker proposal.
    """
    a._time(at)
    a._opaque(worker_id, "worker ID")
    a._opaque(lease_id, "lease ID")
    report = json.loads(c.canonical_json(report))
    digest = c.digest(report)
    def commit(current):
        doc = _job(current, identity)
        delivery = _report(report, doc["grant"]["id"])
        saved = doc["accepted"]
        if saved is not None:
            if saved["delivery_digest"] == digest and saved["worker_id"] == worker_id and saved["lease_id"] == lease_id:
                return doc  # Lost response: recover BEFORE clock, cancellation and live-expiry checks.
            raise e.Conflict("another completion is already accepted")
        _live(doc, worker_id, delivery["grant_id"], at, lease_id)
        if doc["status"] != "benchmark_running":
            raise e.Conflict("only running work can complete")
        proposal = _proposal(doc["binding"], delivery, at)
        doc["accepted"] = {"delivery_digest": digest, "report": delivery, "accepted_at": at,
            "worker_id": worker_id, "lease_id": lease_id, "proposal": proposal, "revision_id": r.revision_id(proposal)}
        doc["status"] = "benchmark_finishing"
        doc["publication"].update(state="pending", next_at=at)
        return _job(doc, identity)
    return store.transact(JOBS, identity, commit)


def cancel(store, identity, *, at):
    """Cancel execution atomically; accepted evidence always remains publishable."""
    a._time(at)
    def commit(current):
        doc = _job(current, identity)
        if at < doc["grant"]["issued_at"]:
            raise e.Conflict("cancellation clock predates grant")
        if doc["status"] in {"benchmark_done", "benchmark_error", "benchmark_cancelled"}:
            return doc
        doc["cancel"] = True
        if doc["status"] == "benchmark_queued":
            doc["status"] = "benchmark_cancelled"
        elif doc["status"] == "benchmark_running":
            doc["status"] = "benchmark_cleanup"
        return _job(doc, identity)
    return store.transact(JOBS, identity, commit)


def expire(store, identity, *, at):
    """Move expired running work to cleanup, never back to a runnable state."""
    a._time(at)
    def commit(current):
        doc = _job(current, identity)
        if doc["status"] == "benchmark_queued" and at >= doc["grant"]["expires_at"]:
            doc["status"], doc["cancel"] = "benchmark_cancelled", True
        elif doc["status"] == "benchmark_running" and at >= doc["lease"]["expires_at"]:
            doc["status"] = "benchmark_cleanup"
        return _job(doc, identity)
    return store.transact(JOBS, identity, commit)


def publish(store, identity, *, at):
    """One bounded publication attempt by ID. Caller schedules pending/due jobs with bounded queries.

    Never reruns a verifier, changes a proposal, settles compute or acknowledges provider teardown.
    Unknown errors propagate; do not schedule unbounded retries for them.
    """
    return _guarded(store, identity, at, _job, lambda *args, **kw: p.append(*args, **kw))


def _guarded(store, identity, at, reader, append):
    """Typed transient classification around one publication attempt (shared with completion_v2)."""
    try:
        return _publish(store, identity, at=at, reader=reader, append=append)
    except Exception as exc:
        if p._transient(exc):
            # A failed read/ack cannot reliably persist backoff. The caller must retry this ID
            # with bounded service-level backoff; never fabricate a successful acknowledgement.
            raise p.TransientPublicationError("completion publication storage interrupted") from exc
        raise


def _publish(store, identity, *, at, reader=None, append=None):
    # Defaults resolve at call time: schema 1 reads with `_job` and appends with `persistence.append`.
    reader = reader or _job
    append = append or p.append
    a._time(at)
    doc = reader(store.get(JOBS, identity), identity)
    saved, meta = doc["accepted"], doc["publication"]
    if saved is None or meta["state"] != "pending" or at < meta["next_at"]:
        return doc
    failure = None
    try:
        append(store, doc["binding"]["ledger_id"], doc["binding"]["reservation_id"], saved["proposal"],
               expected_head=_parent(doc["binding"]), at=at)
    except (p.ClockAhead, p.HeadConflict, p.InvalidPublication, p.TransientPublicationError) as exc:
        failure = exc
    def acknowledge(current):
        latest = reader(current, identity)
        if latest["accepted"] != saved:
            raise e.Conflict("accepted completion changed before acknowledgement")
        if latest["publication"]["state"] == "published":
            return latest
        if failure is None:
            latest["status"] = _terminal(saved["proposal"])
            latest["publication"].update(state="published", code=None, next_at=0, revision_id=saved["revision_id"])
        elif latest["publication"] == meta:
            attempts = meta["attempts"] + 1
            state = "conflict" if isinstance(failure, p.HeadConflict) else "invalid" if isinstance(failure, p.InvalidPublication) else "pending"
            code = failure.code
            if attempts >= MAX_PUBLICATION_ATTEMPTS and state == "pending":
                state, code = "invalid", "retry_limit"
            latest["publication"].update(state=state, attempts=attempts, code=code,
                next_at=max(at + min(2 ** attempts, 3600), saved["accepted_at"]) if state == "pending" else 0)
        return reader(latest, identity)
    return store.transact(JOBS, identity, acknowledge)
