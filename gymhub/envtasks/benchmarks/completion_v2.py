"""Schema-2 completion job for rule post-submission-window@1 (Arena C2); board-internal only.

Implements the completion-job slice of docs/design/arena/verification-window.md: one initial
verdict (`expected_head = None`), exactly one grant, no reverification and no replacement. There is
no route, scheduler, dispatcher, provider or executor call here, and nothing enables schema 2:
`editions.freeze` and `admission._context` still refuse it, so a schema-2 job can exist only from
synthetic test fixtures. The schema-1 helpers in `completion` refuse these jobs and the reverse.

    create   queued job bound to the receipt window: grant start_by = S, expires_at =
             hold_expires_at = verification_deadline = VD; authorization.expires_at must be VD
    start    queued -> running, only while issued_at <= at < S; fixes run_deadline R = start + V
    renew    lease expiry max(old, min(at + lease_sec, R)), only while the lease is live
    accept   running -> finishing, at < lease.expires_at <= R; an exact delivery replay recovers
    cancel   queued -> cancelled, running -> cleanup; accepted evidence stays publishable
    expire   queued at >= S -> cancelled; running at >= lease.expires_at -> cleanup
    publish  one typed publication attempt of the immutable accepted proposal

Identities are unchanged from schema 1 and derived, never chosen: job `completion.job_id(session,
None)`, hold key `completion.hold_key(job)`, hold ID `H256({hold_key})`, provider resource ID = the
hold key (`budgets_v2.verification_identity`). Dispatch stays `action=benchmark_verify` with
`requires={benchmark: completion@2}`; legacy routing/queue guards refuse every benchmark job.

Context. `create`, `start`, `renew` and a fresh `accept` take a validated snapshot BEFORE the job
transaction: the schema-2 admission (`persistence._context_v2`), the result journal and its receipt,
the budget context (`budgets_v2._context`) and the budget ledger. The job's binding must equal what
that snapshot derives (receipt, window, terms) on every such transition, the ledger must not be
fenced, and the verification hold must be held and live. Callbacks are pure functions of that
snapshot and the job document. These are cross-document reads, NOT an atomic barrier: a fence
written after the snapshot does not stop a racing create/start/renew/accept. The frozen execution
authorization and the fence/create/start race barrier remain release gates (see the design).

`cancel`, `expire`, exact `accept` replay and `publish` never read the budget ledger: stopping or
recovering work by ID must not depend on a healthy ledger. Accepted evidence stays recoverable after
the lease, `R`, `VD`, cancellation or a fence; a fresh acceptance after any of them is refused.

Trust boundary as in `completion`: callers authenticate the worker, validate the deployment, scoped
artifact and evidence, and pass trusted board time. IDs and digests are bindings, not attestation.
"""

from __future__ import annotations

import json

from . import (admission as a, budgets_v2 as v, completion as q, contracts as c, editions as e,
               persistence as p, results as r)

JOBS = q.JOBS
SCHEMA = 2
REQUIRES = {"benchmark": "completion@2"}
JOB_KEYS = "schema kind id action requires status binding grant lease cancel accepted publication"
BINDING_KEYS = ("ledger_id reservation_id session_id task_version_id policy_digest verifier_digest "
                "receipt parent reason admitted_at deadline verify_sec window")
WINDOW_KEYS = "window_id start_by deadline queue_sec grant_micro_usd"
AUTHORIZATION_KEYS = "worker_id destination_id deployment_digest artifact_ref hold_id expires_at"
GRANT_KEYS = ("id worker_id destination_id deployment_digest artifact_ref hold_id resource_id "
              "issued_at start_by expires_at hold_expires_at verification_deadline")
LEASE_KEYS = "id started_at expires_at run_deadline"
# Job states from which execution can never resume: early verification settlement may use them.
SETTLEABLE = frozenset({"benchmark_cancelled", "benchmark_cleanup", "benchmark_finishing",
                        "benchmark_done", "benchmark_error"})


def _binding(value):
    """Validate the schema-1 binding fields plus the receipt-derived window terms."""
    c._keys(value, BINDING_KEYS, "completion binding v2")
    q._binding({key: item for key, item in value.items() if key != "window"})
    if value["parent"] is not None or value["reason"] != "initial":
        raise c.ContractError("rule post-submission-window@1 binds only the initial verdict")
    span = value["window"]
    c._keys(span, WINDOW_KEYS, "verification window binding")
    c._integer(span["queue_sec"], 1, "queue_sec")
    c._integer(span["grant_micro_usd"], 1, "grant_micro_usd")
    if (not 60 <= span["queue_sec"] <= 3600 or span["queue_sec"] + value["verify_sec"] > c.MAX_WINDOW_SEC
            or span["grant_micro_usd"] > c.MAX_MICRO_USD):
        raise c.ContractError("invalid verification window terms")
    derived = v.window(value["session_id"], {"queue_sec": span["queue_sec"], "verify_sec": value["verify_sec"]},
                       value["receipt"])
    if any(span[key] != derived[key] for key in ("window_id", "start_by", "deadline")):
        raise c.ContractError("verification window is not derived from its receipt")
    return value


def _grant_id(binding, grant):
    return c.digest({"schema": SCHEMA, "binding": binding, "grant": {k: v for k, v in grant.items() if k != "id"}})


def _job(value, identity):
    """Validate the entire bounded schema-2 record, including the accepted proposal, on every transition."""
    c._match(q.JOB_ID, identity, "job ID")
    value = json.loads(c.canonical_json(value))
    c._keys(value, JOB_KEYS, "completion job v2")
    if type(value["schema"]) is not int or value["schema"] != SCHEMA or value["kind"] != "benchmark_completion_job":
        raise c.ContractError("expected benchmark_completion_job schema 2")
    binding = _binding(value["binding"])
    ids = v.verification_identity(binding["session_id"])
    if value["id"] != identity or identity != ids["job_id"]:
        raise c.ContractError("completion job identity differs")
    if value["action"] != "benchmark_verify" or value["requires"] != REQUIRES:
        raise c.ContractError("missing completion@2 dispatch fence")
    r._choice(value["status"], q.STATES, "completion job state")
    if type(value["cancel"]) is not bool:
        raise c.ContractError("invalid cancellation flag")
    grant = value["grant"]
    c._keys(grant, GRANT_KEYS, "execution grant v2")
    for key in ("worker_id", "destination_id", "artifact_ref", "resource_id"):
        a._opaque(grant[key], key)
    c._match(c.SHA256, grant["deployment_digest"], "deployment digest")
    c._match(a.HEX, grant["hold_id"], "budget hold ID")
    if grant["hold_id"] != ids["hold_id"] or grant["resource_id"] != ids["resource"]:
        raise c.ContractError("grant is not bound to the session's verification hold and resource")
    for key in ("issued_at", "start_by", "expires_at", "hold_expires_at", "verification_deadline"):
        a._time(grant[key])
    if grant["id"] != _grant_id(binding, grant):
        raise c.ContractError("grant binding digest differs")
    span = binding["window"]
    if (grant["start_by"] != span["start_by"]
            or any(grant[key] != span["deadline"] for key in ("expires_at", "hold_expires_at", "verification_deadline"))):
        raise c.ContractError("grant is not fixed to the verification window")
    if not binding["receipt"]["submitted_at"] <= grant["issued_at"] < span["start_by"]:
        raise c.ContractError("grant issued outside the start allowance")
    lease = value["lease"]
    if lease is not None:
        c._keys(lease, LEASE_KEYS, "execution lease v2")
        a._opaque(lease["id"], "lease ID")
        for key in ("started_at", "expires_at", "run_deadline"):
            a._time(lease[key])
        if (lease["run_deadline"] != lease["started_at"] + binding["verify_sec"]
                or not grant["issued_at"] <= lease["started_at"] < span["start_by"]
                or not lease["started_at"] < lease["expires_at"] <= lease["run_deadline"]):
            raise c.ContractError("lease exceeds its start allowance or run deadline")
    return q._evidence(value, binding, grant)


def _source(store, ledger_id, reservation_id):
    """Validated cross-document snapshot (taken outside any transaction): the binding a job for this
    reservation must carry, the validated budget ledger (or None) and the journal head."""
    ledger, entry, policy, manifest = p._context_v2(store, ledger_id, reservation_id)
    session_id = entry["session_id"]
    journal = p._journal(store.get(p.JOURNALS, session_id), ledger, entry, reservation_id, policy, manifest)
    base = v._context(store, session_id)
    receipt = journal["receipt"]
    if receipt is None or base["window"] is None:
        raise e.Conflict("verification requires an accepted artifact receipt")
    terms = base["terms"]
    if (v.window(session_id, terms, receipt) != base["window"]
            or (base["admitted_at"], base["deadline"]) != (entry["bound_at"], entry["deadline"])):
        raise e.Conflict("receipt or admission changed between validated reads")
    current = store.get(v.BUDGETS, session_id)
    budget = None if current is None else v._open(current, base, create=False)
    span = base["window"]
    binding = _binding({
        "ledger_id": ledger_id, "reservation_id": reservation_id, "session_id": session_id,
        **{key: ledger["context"][key] for key in ("task_version_id", "policy_digest")},
        "verifier_digest": c.digest(manifest["verifier"]), "receipt": receipt, "parent": None, "reason": "initial",
        "admitted_at": entry["bound_at"], "deadline": entry["deadline"],
        "verify_sec": manifest["environment"]["limits"]["verify_sec"],
        "window": {"window_id": span["window_id"], "start_by": span["start_by"], "deadline": span["deadline"],
                   "queue_sec": terms["queue_sec"], "grant_micro_usd": terms["grant_micro_usd"]}})
    return {"binding": binding, "budget": budget, "head": journal["head"]}


def _source_of(store, identity):
    doc = _job(store.get(JOBS, identity), identity)
    return _source(store, doc["binding"]["ledger_id"], doc["binding"]["reservation_id"])


def _bound(doc, source):
    if doc["binding"] != source["binding"]:
        raise e.Conflict("verification context no longer matches the job binding")


def _runnable(source, at):
    """New execution authority needs: no verdict yet, an unfenced ledger and the live verification hold."""
    if source["head"] is not None:
        raise e.Conflict("the session already has a verdict")
    budget = source["budget"]
    if budget is None:
        raise e.Conflict("verification needs its budget hold")
    if budget["fence"] is not None:
        raise e.Conflict("budget ledger is fenced")
    hold = budget["holds"].get(v.verification_identity(source["binding"]["session_id"])["hold_id"])
    if hold is None or hold["state"] != "held" or not hold["held_at"] <= at < hold["expires_at"]:
        raise e.Conflict("verification needs its live budget hold")
    return hold


def create(store, ledger_id, reservation_id, *, authorization, at, expected_head=None, reason="initial"):
    """Persist the session's single board-authorized grant/job. Reserve the verification hold first
    (`budgets_v2.hold_verification`). A replay returns the original job, also after S or a fence;
    that is recovery, not launch authority. Never releases a hold and never calls a provider."""
    a._time(at)
    if expected_head is not None or reason != "initial":
        raise c.ContractError("rule post-submission-window@1 has no reverification or replacement")
    authorization = json.loads(c.canonical_json(authorization))
    c._keys(authorization, AUTHORIZATION_KEYS, "authorization")
    c._match(a.HEX, authorization["hold_id"], "budget hold ID")
    a._time(authorization["expires_at"])
    source = _source(store, ledger_id, reservation_id)
    binding = source["binding"]
    ids = v.verification_identity(binding["session_id"])
    span = binding["window"]
    if authorization["hold_id"] != ids["hold_id"]:
        raise c.ContractError("authorization names another hold")
    if authorization["expires_at"] != span["deadline"]:
        raise c.ContractError("grant authorization must expire exactly at the window deadline")
    identity = ids["job_id"]

    def same(doc):
        if doc["binding"] != binding or any(doc["grant"][key] != value for key, value in authorization.items()):
            raise e.Conflict("job already has a different authorization")
        return doc

    existing = store.get(JOBS, identity)
    if existing is not None:
        return same(_job(existing, identity))
    if not binding["receipt"]["submitted_at"] <= at < span["start_by"]:
        raise e.Conflict("verification start allowance has passed or board time precedes the receipt")
    hold = _runnable(source, at)
    grant = {**authorization, "resource_id": ids["resource"], "issued_at": at, "start_by": span["start_by"],
             "hold_expires_at": hold["expires_at"], "verification_deadline": span["deadline"]}
    grant["id"] = _grant_id(binding, grant)
    candidate = _job({"schema": SCHEMA, "kind": "benchmark_completion_job", "id": identity,
                      "action": "benchmark_verify", "requires": dict(REQUIRES), "status": "benchmark_queued",
                      "binding": binding, "grant": grant, "lease": None, "cancel": False, "accepted": None,
                      "publication": {"state": "none", "attempts": 0, "next_at": 0, "code": None,
                                      "revision_id": None}}, identity)

    def commit(current):
        return candidate if current is None else same(_job(current, identity))

    return store.transact(JOBS, identity, commit)


def start(store, identity, *, worker_id, grant_id, lease_id, at, lease_sec=30):
    """Board-only lease assignment before S; fixes R = at + V. A lost response recovers the same
    lease while it is live; it never replaces a lease or restarts stopped work."""
    a._time(at)
    a._opaque(lease_id, "lease ID")
    c._integer(lease_sec, 1, "lease duration")
    source = _source_of(store, identity)

    def commit(current):
        doc = _job(current, identity)
        _bound(doc, source)
        q._live(doc, worker_id, grant_id, at)
        if doc["status"] == "benchmark_running" and doc["lease"]["id"] == lease_id:
            q._live(doc, worker_id, grant_id, at, lease_id)
            _runnable(source, at)
            return doc
        if doc["status"] != "benchmark_queued" or doc["lease"] is not None:
            raise e.Conflict("job cannot start or replace its lease")
        if at >= doc["grant"]["start_by"]:
            raise e.Conflict("verification start allowance has passed")
        _runnable(source, at)
        deadline = v._bound(at + doc["binding"]["verify_sec"], "run deadline")
        doc["lease"] = {"id": lease_id, "started_at": at, "expires_at": min(at + lease_sec, deadline),
                        "run_deadline": deadline}
        doc["status"] = "benchmark_running"
        return _job(doc, identity)

    return store.transact(JOBS, identity, commit)


def renew(store, identity, *, worker_id, grant_id, lease_id, at, lease_sec=30):
    """Extend a live lease, clamped to R; a slower concurrent heartbeat never shortens it."""
    a._time(at)
    a._opaque(lease_id, "lease ID")
    c._integer(lease_sec, 1, "lease duration")
    source = _source_of(store, identity)

    def commit(current):
        doc = _job(current, identity)
        _bound(doc, source)
        q._live(doc, worker_id, grant_id, at, lease_id)
        if doc["status"] != "benchmark_running":
            raise e.Conflict("only running work can renew")
        _runnable(source, at)
        lease = doc["lease"]
        lease["expires_at"] = max(lease["expires_at"], min(at + lease_sec, lease["run_deadline"]))
        return _job(doc, identity)

    return store.transact(JOBS, identity, commit)


def accept(store, identity, report, *, worker_id, lease_id, at):
    """Accept a caller-validated report while the lease is live (so before R).

    An identical delivery (same digest, worker and lease) returns the saved job before any clock,
    cancellation, fence or context check: recovery never depends on the ledger. A fresh acceptance
    needs the validated context snapshot, an unfenced ledger and the live verification hold.
    """
    a._time(at)
    a._opaque(worker_id, "worker ID")
    a._opaque(lease_id, "lease ID")
    report = json.loads(c.canonical_json(report))
    digest = c.digest(report)
    existing = _job(store.get(JOBS, identity), identity)
    source, refused = None, None
    if existing["accepted"] is None:
        try:
            source = _source_of(store, identity)
        except (e.Conflict, c.ContractError) as exc:  # only a fresh acceptance needs the context
            refused = exc

    def commit(current):
        doc = _job(current, identity)
        delivery = q._report(report, doc["grant"]["id"])
        saved = doc["accepted"]
        if saved is not None:
            if saved["delivery_digest"] == digest and saved["worker_id"] == worker_id and saved["lease_id"] == lease_id:
                return doc
            raise e.Conflict("another completion is already accepted")
        if refused is not None:
            raise refused
        if source is None:
            raise e.Conflict("accepted completion disappeared before recovery")
        _bound(doc, source)
        q._live(doc, worker_id, delivery["grant_id"], at, lease_id)
        if doc["status"] != "benchmark_running":
            raise e.Conflict("only running work can complete")
        _runnable(source, at)
        proposal = q._proposal(doc["binding"], delivery, at)
        doc["accepted"] = {"delivery_digest": digest, "report": delivery, "accepted_at": at,
                           "worker_id": worker_id, "lease_id": lease_id, "proposal": proposal,
                           "revision_id": r.revision_id(proposal)}
        doc["status"] = "benchmark_finishing"
        doc["publication"].update(state="pending", next_at=at)
        return _job(doc, identity)

    return store.transact(JOBS, identity, commit)


def cancel(store, identity, *, at):
    """Cancel execution by job ID only (no ledger read); accepted evidence remains publishable."""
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
    """Queued at or after S -> cancelled; running at or after its lease (at most R) -> cleanup.
    Never back to a runnable state. By job ID only (no ledger read)."""
    a._time(at)

    def commit(current):
        doc = _job(current, identity)
        if doc["status"] == "benchmark_queued" and at >= doc["grant"]["start_by"]:
            doc["status"], doc["cancel"] = "benchmark_cancelled", True
        elif doc["status"] == "benchmark_running" and at >= doc["lease"]["expires_at"]:
            doc["status"] = "benchmark_cleanup"
        return _job(doc, identity)

    return store.transact(JOBS, identity, commit)


def publish(store, identity, *, at):
    """One bounded publication attempt of the immutable accepted proposal, with the same typed,
    bounded metadata as schema 1 (`completion.publish`) through the private schema-2 journal entry
    `persistence._append_v2`. Valid after D, ends_at, VD, cancellation or a fence. Never reruns a
    verifier, settles compute or acknowledges provider teardown."""
    return q._guarded(store, identity, at, _job, lambda *args, **kw: p._append_v2(*args, **kw))


def _snapshot(store, session_id):
    """The session's validated schema-2 job, or None. Read outside any budget transaction."""
    identity = v.verification_identity(session_id)["job_id"]
    current = store.get(JOBS, identity)
    return None if current is None else _job(current, identity)


def _settleable(job, ledger, hold_id, stop_evidence):
    """Pure check for early verification settlement (before VD) against a validated job snapshot.

    Only a job that can never execute again qualifies: cancelled, cleanup, finishing with accepted
    evidence, or terminal. No transition leaves these states for queued/running, so the snapshot
    stays true after it was read. The caller's trusted stop assertion is still required separately;
    the job state is not provider-stop proof."""
    if job is None or job["status"] not in SETTLEABLE:
        raise e.Conflict("early verification settlement needs a stopped, accepted or terminal schema-2 job")
    span = job["binding"]["window"]
    if (job["grant"]["hold_id"] != hold_id or ledger["window"] is None
            or (span["window_id"], span["deadline"]) != (ledger["window"]["window_id"], ledger["window"]["deadline"])):
        raise e.Conflict("early verification settlement job is not bound to this hold and window")
    if stop_evidence == "never_launched" and job["lease"] is not None:
        raise e.Conflict("a started verification cannot settle as never launched")
