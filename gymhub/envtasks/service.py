"""The board's side of verification: queue a snapshot for a task host, and record what it said.

A verification is an ordinary job (jobs/), action `verify_env`, leased only by a task host
(capabilities `task_host`, gymhub/routing.py) that its submitter owns or an admin owns
(gymhub/board/workers.py). The worker fetches the snapshot from /v1/worker/jobs/{id}/snapshot, runs
it with gymhub/envtasks/docker.py and completes the job with `final["result"]`; `finish` (called by
jobqueue.complete) turns that into results/{submission_id}, once.

    results/{submission_id}   contracts.Result: status, reward (null for errors), components, tier
                              (trusted_worker on an admin's or the gym owner's host, else self_reported)
"""

from __future__ import annotations

from gymhub.envtasks import contracts
from gymhub.store import Store, new_id, now

ACTION = "verify_env"
SNAPSHOT_PREFIX = "snapshots/"


def snapshot_key(digest: str) -> str:
    return SNAPSHOT_PREFIX + digest.split(":", 1)[-1] + ".tar"


def queue_verification(store: Store, *, uid: str, gym: str, slug: str, session_id: str, submission: dict,
                       created_by: str = "", task_digest: str = "") -> str:
    """One verify_env job for a submission; asking again for the same submission returns the same job."""
    sub = contracts.Submission.from_dict(submission)
    job_id = "ver_" + sub.submission_id.removeprefix("sub_")
    if store.get("jobs", job_id) is None:
        store.set("jobs", job_id, {
            "action": ACTION, "gym": gym, "slug": slug, "lang": "", "uid": uid, "created_by": created_by,
            "status": "queued", "created_at": now(), "env": True,
            "requires": {"gpu": False, "tools": [], "task_host": True},
            "session_id": session_id, "submission_id": sub.submission_id, "snapshot": sub.snapshot,
            "snapshot_key": sub.snapshot_ref, "task_digest": task_digest,
        })
    return job_id


def finish(store: Store, job: dict, final: dict) -> dict | None:
    """Record the verifier's result for the job's submission. The first finished result stands: a
    repeat (a retried complete, a re-verification after a lost lease) never replaces a stored score."""
    from gymhub import leaderboard

    submission_id = job.get("submission_id")
    if not submission_id:
        return None
    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    status = result.get("status") if final.get("status") == "done" else "infra_error"
    if status not in contracts.RESULT_STATUSES:
        status = "infra_error"
    reward = result.get("reward") if status in ("passed", "failed") else None
    if status in ("passed", "failed") and not isinstance(reward, (int, float)):
        status, reward = "verifier_error", None
    trusted = leaderboard.trusted(store, job.get("runner"), store.get("gyms", job.get("gym", "")))
    doc = contracts.Result(
        submission_id=submission_id, status=status, reward=reward,
        components={k: v for k, v in (result.get("components") or {}).items() if isinstance(v, (int, float))},
        verify_ms=int(result.get("verify_ms") or 0), hardware=str(job.get("hardware") or ""),
        tier="trusted_worker" if trusted else "self_reported", worker_id=str(job.get("runner") or ""),
        verifier_version=str(job.get("task_digest") or ""),
        provenance={"image": str(result.get("image") or ""), "snapshot": str(job.get("snapshot") or ""),
                    "job": str(job.get("id") or ""), "error": str(result.get("error") or "")[:500]},
    ).to_dict()
    doc.update(uid=job.get("uid"), gym=job.get("gym"), slug=job.get("slug"), session_id=job.get("session_id"),
               finished_at=now())
    session = store.get("sessions", str(job.get("session_id") or "")) or {}
    submission = store.get("submissions", submission_id) or {}
    entrant = session.get("entrant") or {}
    submitted_at = float(submission.get("submitted_at") or 0)
    if submitted_at and session.get("started_at"):
        doc["elapsed_ms"] = max(0, int((submitted_at - float(session["started_at"])) * 1000))
    cost = submission.get("agent_cost_usd")
    doc.update(competition_id=session.get("competition_id") or "", entrant_id=entrant.get("entrant_id") or "",
               view=entrant.get("view") or "", submitted_at=submitted_at,
               agent_cost_usd=float(cost) if isinstance(cost, (int, float)) else None)

    def keep_first(current: dict | None) -> dict:
        if current and current.get("status") in ("passed", "failed"):
            return current
        return doc

    stored = store.transact("results", submission_id, keep_first)
    _close_session(store, str(job.get("session_id") or ""), stored)
    if session.get("competition_id"):  # idempotent: a repeat never beats the same attempt
        from gymhub.envtasks import competitions

        competitions.record(store, stored, session)
    return stored


def new_session_id() -> str:
    return "ses_" + new_id()


# ---- sessions (local, M1) -------------------------------------------------------------------------
#
# sessions/{id}      contracts.Session + uid, gym, slug: one attempt. A local session's workspace is the
#                    participant's own container (`gymhub.cli task start`); it is created ready, its
#                    clock runs from then, and it ends with one submitted snapshot.

MAX_ACTIVE_SESSIONS = 2
MAX_SNAPSHOT_UPLOAD = 16 * 1024 * 1024  # below Cloud Run's 32 MiB request limit


class SessionError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def active_sessions(store: Store, uid: str) -> list[dict]:
    from gymhub.envtasks import states

    return [doc for _id, doc in store.where("sessions", "uid", uid) if doc.get("state") in states.ACTIVE]


def create_session(store: Store, uid: str, name: str, version: dict, mode: str = "practice", *,
                   entrant: dict | None = None, started_by: dict | None = None,
                   competition_id: str = "") -> dict:
    """A local session for the task version `version` (a task_versions doc).

    `uid` is the accountable person (the starter, or the entrant's owner when an agent starts it): the
    open-session quota and the verification job count against them. `entrant` is an entrants/ doc
    (rosters.py; None: the person alone) and `started_by` {"kind": "human"|"agent", "id"}."""
    from gymhub.envtasks import rosters, states

    entrant = entrant or rosters.solo(uid, name)
    started_by = started_by or {"kind": "human", "id": uid}
    for doc in active_sessions(store, uid):
        expired = refresh(store, doc)
        if (expired.get("state") in ("ready", "running") and doc.get("task_version_id") == version["id"]
                and doc.get("entrant_id", rosters.SOLO_PREFIX + uid) == entrant["entrant_id"]
                and (doc.get("competition_id") or "") == competition_id):
            return expired  # one active workspace per task and entrant: the same session again
    if len([d for d in active_sessions(store, uid) if d.get("state") in ("ready", "running")]) >= MAX_ACTIVE_SESSIONS:
        raise SessionError(429, f"At most {MAX_ACTIVE_SESSIONS} open sessions at a time: submit or cancel one first")
    at = now()
    wall = int((version.get("limits") or {}).get("wall_sec") or 2700)
    frozen = contracts.Entrant(entrant_id=entrant["entrant_id"], owner_uid=entrant["owner_uid"], name=entrant["name"],
                               members=[{k: m.get(k) for k in ("kind", "id", "name", "model", "harness", "declared") if k in m}
                                        for m in entrant["members"]])
    session = contracts.Session(
        session_id=new_session_id(), task_version_id=version["id"], entrant=frozen.snapshot(), mode=mode,
        state="ready", worker_id="local", created_at=at, started_at=at, deadline=at + wall, last_activity_at=at,
        budget={"wall_sec": wall, **{k: v for k, v in (version.get("requires") or {}).items() if k in ("cpus", "memory_mb")}},
        history=[{"from": "", "to": "ready", "at": at, "by": "entrant"}], competition_id=competition_id,
    ).to_dict()
    session.update(uid=uid, gym=version["gym_id"], slug=version["task_id"], entrant_id=entrant["entrant_id"],
                   member_uids=list(dict.fromkeys([uid, entrant["owner_uid"]]
                                                  + [m["id"] for m in entrant["members"] if m["kind"] == "human"])),
                   started_by={"kind": started_by["kind"], "id": started_by["id"]})
    store.set("sessions", session["session_id"], session)
    return session


def may_write(session: dict, *, uid: str = "", agent=None) -> bool:
    """Who may submit or cancel a session: anyone on its frozen roster (a human member, or an agent
    token of the same entrant for an agent on that roster), and the entrant's owner. Team-scoped."""
    members = (session.get("entrant") or {}).get("members") or []
    if agent is not None:
        return (agent.entrant_id == session.get("entrant_id")
                and any(m.get("kind") == "agent" and m.get("id") == agent.member["id"] for m in members))
    if not uid:
        return False
    if session.get("uid") == uid or (session.get("entrant") or {}).get("entrant_id") == f"solo_{uid}":
        return True
    owner = (session.get("entrant") or {}).get("owner_uid")
    return uid == owner or any(m.get("kind") == "human" and m.get("id") == uid for m in members)


def may_read(session: dict, *, uid: str = "", agent=None) -> bool:
    if agent is not None:
        return agent.entrant_id == session.get("entrant_id")
    return bool(uid) and (session.get("uid") == uid or uid in (session.get("member_uids") or []))


def refresh(store: Store, session: dict) -> dict:
    """Expire a session past its deadline (idle time is not tracked for local sessions)."""
    from gymhub.envtasks import states

    if session.get("state") in ("ready", "running") and session.get("deadline") and now() >= session["deadline"]:
        updated = states.transition(session, "expired", "board", now())
        store.set("sessions", session["session_id"], updated)
        return updated
    return session


def submit(store: Store, blobs, session: dict, data: bytes, idempotency_key: str, *,
           submitted_by: dict | None = None, agent_cost_usd: float | None = None) -> dict:
    """Store the snapshot and queue its verification. The same key again returns the same submission."""
    from gymhub.envtasks import snapshot, states

    if not idempotency_key or len(idempotency_key) > 120:
        raise SessionError(400, "Send an Idempotency-Key header (any id, the same for retries)")
    submission_id = contracts.submission_id(session["session_id"], idempotency_key)
    existing = store.get("submissions", submission_id)
    if existing:
        return existing
    session = refresh(store, session)
    if session.get("state") not in ("ready", "running"):
        raise SessionError(409, f"This session is {session.get('state')}: start a new one to submit again")
    if len(data) > MAX_SNAPSHOT_UPLOAD:
        raise SessionError(413, f"The snapshot is over {MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    try:
        snap = snapshot.normalize(data)
    except snapshot.BadSnapshot as exc:
        raise SessionError(400, f"Not a usable snapshot: {exc}") from None
    digest = snapshot.digest(snap)
    key = snapshot_key(digest)
    blobs.put(key, snap)
    sub = contracts.Submission(submission_id=submission_id, session_id=session["session_id"], snapshot=digest,
                               snapshot_ref=key, idempotency_key=idempotency_key, submitted_at=now(), size_bytes=len(snap))
    doc = {**sub.to_dict(), "uid": session["uid"], "gym": session["gym"], "slug": session["slug"],
           "entrant_id": session.get("entrant_id", ""), "submitted_by": submitted_by or {"kind": "human", "id": session["uid"]},
           "agent_cost_usd": agent_cost_usd}
    store.set("submissions", submission_id, doc)
    updated = states.transition(session, "submitted", "entrant", now())
    updated["submission_id"] = submission_id
    store.set("sessions", session["session_id"], updated)
    version = store.get("task_versions", session["task_version_id"]) or {}
    queue_verification(store, uid=session["uid"], gym=session["gym"], slug=session["slug"],
                       session_id=session["session_id"], submission=sub.to_dict(), task_digest=version.get("digest", ""))
    return doc


def cancel(store: Store, session: dict) -> dict:
    from gymhub.envtasks import states

    if session.get("state") not in ("ready", "running"):
        return session
    updated = states.transition(session, "cancelled", "entrant", now())
    store.set("sessions", session["session_id"], updated)
    return updated


def _close_session(store: Store, session_id: str, result: dict) -> None:
    from gymhub.envtasks import states

    session = store.get("sessions", session_id or "")
    if not session or session.get("state") not in ("submitted", "verifying"):
        return
    try:
        if result["status"] in ("passed", "failed", "verifier_error"):
            if session["state"] == "submitted":
                session = states.transition(session, "verifying", "board", now())
            session = states.transition(session, "completed", "board", now())
        else:  # the machine failed: the attempt is not scored, the participant may start again
            session = states.transition(session, "failed", "board", now(), fault="infra", error=result.get("provenance", {}).get("error", ""))
    except states.BadTransition:
        return
    store.set("sessions", session_id, session)
