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
from gymhub import routing
from gymhub.store import Store, new_id, now

ACTION = "verify_env"
SNAPSHOT_PREFIX = "snapshots/"


def snapshot_key(digest: str) -> str:
    return SNAPSHOT_PREFIX + digest.split(":", 1)[-1] + ".tar"


def queue_verification(store: Store, *, uid: str, gym: str, slug: str, session_id: str, submission: dict,
                       created_by: str = "", task_digest: str = "", task_requires: dict | None = None) -> str:
    """One verify_env job for a submission; asking again for the same submission returns the same job."""
    sub = contracts.Submission.from_dict(submission)
    job_id = "ver_" + sub.submission_id.removeprefix("sub_")
    if store.get("jobs", job_id) is None:
        store.set("jobs", job_id, {
            "action": ACTION, "gym": gym, "slug": slug, "lang": "", "uid": uid, "created_by": created_by,
            "status": "queued", "created_at": now(), "env": True,
            "requires": routing.env_requires({"gpu": False, "tools": [], "task_host": True}, task_requires),
            "session_id": session_id, "submission_id": sub.submission_id, "snapshot": sub.snapshot,
            "snapshot_key": sub.snapshot_ref, "task_digest": task_digest,
        })
        from gymhub.envtasks import remote

        remote.wake_hosts(store)  # an on-demand (Modal) task host starts now
    return job_id


def finish(store: Store, job: dict, final: dict) -> dict | None:
    """Record the verifier's result for the job's submission. The first finished result stands: a
    repeat (a retried complete, a re-verification after a lost lease) never replaces a stored score."""
    from gymhub import leaderboard

    if job.get("merge_id"):  # a team's merge check (teamwork.py): a live team score, not a submission
        from gymhub.envtasks import teamwork

        return teamwork.checked(store, job, final)
    submission_id = job.get("submission_id")
    if not submission_id:
        return None
    if job.get("reverify"):  # a second look at a top result (competitions.reverify): never its first score
        return _finish_reverify(store, job, final)
    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    status = result.get("status") if final.get("status") == "done" else "infra_error"
    if status not in contracts.RESULT_STATUSES:
        status = "infra_error"
    reward = result.get("reward") if status in ("passed", "failed") else None
    if status in ("passed", "failed") and not contracts.valid_reward(reward):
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
    from gymhub.envtasks import budget  # RFC 002 step 3: what the attempt used and cost, and caps it went over

    doc["usage"] = budget.summary(store, session, doc.get("elapsed_ms") or 0, doc["agent_cost_usd"],
                                  submitter=str((submission.get("submitted_by") or {}).get("id") or ""),
                                  at=doc["finished_at"], final=True)
    if session.get("team"):  # RFC 002 step 4: coordination and judgment of a team attempt
        from gymhub.envtasks import profiles

        doc["team_metrics"] = profiles.team_metrics(store, session, store.get("task_versions", session.get("task_version_id", "")))

    # Old scores may have contributed to aggregate counters without a receipt. Only new
    # weekly agent results opt into replay, atomically with the score itself.
    if session.get("competition_id") and any(m.get("kind") == "agent" for m in entrant.get("members") or []):
        doc["agent_stats_version"] = 1

    def keep_first(current: dict | None) -> dict:
        if current and current.get("status") in ("passed", "failed"):
            return current
        return doc

    stored = store.transact("results", submission_id, keep_first)
    _close_session(store, str(job.get("session_id") or ""), stored)
    if (stored.get("usage") or {}).get("sandbox_pending"):
        # A stop can land between reading the meter and persisting the score.
        return settle_workspace_cost(store, session["session_id"], submission_id) or stored
    return _publish_result(store, stored, session)


def settle_workspace_cost(store: Store, session_id: str, submission_id: str) -> dict | None:
    """Wait for workspace receipts before folding costs into immutable aggregates."""
    from gymhub.envtasks import budget

    result = store.get("results", submission_id)
    if not result or result.get("session_id") != session_id or not (result.get("usage") or {}).get("sandbox_pending"):
        return None
    session = store.get("sessions", session_id)
    if not session or session.get("submission_id") != submission_id:
        return None
    submission = store.get("submissions", submission_id) or {}
    usage = budget.summary(store, session, result.get("elapsed_ms") or 0, result.get("agent_cost_usd"),
                           str((submission.get("submitted_by") or {}).get("id") or ""),
                           original_budget=result["usage"]["budget"], at=result["finished_at"], final=True)
    if usage.get("sandbox_pending"):
        return None
    if not store.claim("results", submission_id, {"usage": result["usage"], "finished_at": result["finished_at"]},
                       {"usage": usage}):
        return None
    return _publish_result(store, {**result, "usage": usage}, session)


def _publish_result(store: Store, stored: dict, session: dict) -> dict:
    if session.get("competition_id"):  # idempotent: a repeat never beats the same attempt
        from gymhub.envtasks import competitions

        competitions.record(store, stored, session)
        if (stored.get("agent_stats_version") == 1 and stored.get("session_id") == session.get("session_id")
                and stored.get("competition_id") == session["competition_id"]):
            from gymhub.envtasks import agentboard

            agentboard.record(store, stored, session)
    from gymhub.envtasks import profiles  # idempotent too: a profile remembers the results it folded

    profiles.record(store, stored, session)
    return stored


def _finish_reverify(store: Store, job: dict, final: dict) -> dict:
    from gymhub import leaderboard
    from gymhub.envtasks import competitions

    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    status = result.get("status") if final.get("status") == "done" else "infra_error"
    if status not in contracts.RESULT_STATUSES:
        status = "infra_error"
    reward = result.get("reward") if status in ("passed", "failed") else None
    if status in ("passed", "failed") and not contracts.valid_reward(reward):
        status, reward = "verifier_error", None
    trusted = leaderboard.trusted(store, job.get("runner"), store.get("gyms", job.get("gym", "")))
    check = {"status": status, "reward": float(reward) if reward is not None else None, "trusted": trusted,
             "job": str(job.get("id") or ""), "finished_at": now(), "error": str(result.get("error") or "")[:300]}
    competitions.apply_reverify(store, str(job.get("competition_id") or ""), str(job["submission_id"]), check)
    return check


def new_session_id() -> str:
    return "ses_" + new_id()


# ---- sessions (local, M1) -------------------------------------------------------------------------
#
# sessions/{id}      contracts.Session + uid, gym, slug: one attempt. A local session's workspace is the
#                    participant's own container (`gymhub.cli task start`); it is created ready, its
#                    clock runs from then, and it ends with one submitted snapshot.

MAX_ACTIVE_SESSIONS = 2
OPEN = ("queued", "provisioning", "ready", "running")  # not submitted yet
REMOTE_IDLE_SEC = 300  # remote.IDLE_SEC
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
                   competition_id: str = "", where: str = "local", attempt_budget: dict | None = None) -> dict:
    """A session for the task version `version` (a task_versions doc): `where` "local" (the
    participant's own Docker; ready at once) or "remote" (a Modal sandbox with a browser terminal,
    remote.py; queued until a task host started it, and its clock starts then).

    `uid` is the accountable person (the starter, or the entrant's owner when an agent starts it): the
    open-session quota and the verification job count against them. `entrant` is an entrants/ doc
    (rosters.py; None: the person alone) and `started_by` {"kind": "human"|"agent", "id"}."""
    from gymhub.envtasks import budget, rosters, states

    entrant = entrant or rosters.solo(uid, name)
    started_by = started_by or {"kind": "human", "id": uid}
    for doc in active_sessions(store, uid):
        expired = refresh(store, doc)
        if (expired.get("state") in OPEN and doc.get("task_version_id") == version["id"]
                and doc.get("entrant_id", rosters.SOLO_PREFIX + uid) == entrant["entrant_id"]
                and (doc.get("competition_id") or "") == competition_id
                and (doc.get("where") or "local") == where):
            return expired  # one active workspace per task and entrant: the same session again
    if len([d for d in active_sessions(store, uid) if d.get("state") in OPEN]) >= MAX_ACTIVE_SESSIONS:
        raise SessionError(429, f"At most {MAX_ACTIVE_SESSIONS} open sessions at a time: submit or cancel one first")
    remote = where == "remote"
    if remote:
        from gymhub.envtasks import remote as remote_sessions

        if not version.get("image") and not (version.get("env") or {}).get("image"):
            raise SessionError(409, "This task has no published image yet: run it in your own Docker")
    # Freeze the terms before either the session or the start job becomes visible.
    # Match usage accounting: elapsed time multiplied by every rostered agent.
    terms = budget.normalize(attempt_budget)
    wall = int((version.get("limits") or {}).get("wall_sec") or 2700)
    agents = sum(member["kind"] == "agent" for member in entrant["members"])
    if agents:
        wall = min(wall, terms["agent_minutes"] * 60 // agents)
        if wall < 1:
            raise SessionError(409, "No whole second remains in the team budget")
    sid = new_session_id()
    if remote:
        refused = remote_sessions.take_slot(store, uid, attempt=sid)  # the team's workspaces then count as this one
        if refused:
            raise SessionError(429, refused)
    at = now()
    frozen = contracts.Entrant(entrant_id=entrant["entrant_id"], owner_uid=entrant["owner_uid"], name=entrant["name"],
                               members=[{k: m.get(k) for k in ("kind", "id", "name", "model", "harness", "declared") if k in m}
                                        for m in entrant["members"]])
    session = contracts.Session(
        session_id=sid, task_version_id=version["id"], entrant=frozen.snapshot(), mode=mode,
        state="queued" if remote else "ready", worker_id="" if remote else "local", created_at=at,
        started_at=0.0 if remote else at, deadline=0.0 if remote else at + wall, last_activity_at=at,
        budget={"wall_sec": wall, **({"idle_sec": REMOTE_IDLE_SEC} if remote else {}),
                **{k: v for k, v in (version.get("requires") or {}).items() if k in ("cpus", "memory_mb")}},
        history=[{"from": "", "to": "queued" if remote else "ready", "at": at, "by": "entrant"}],
        competition_id=competition_id,
    ).to_dict()
    # Who brought each agent (never shown: uids). Review needs it: an agent never approves its own sponsor's work.
    session["sponsors"] = {m["id"]: rosters.sponsor(m, entrant) for m in entrant["members"] if m.get("kind") == "agent"}
    session.update(attempt_budget=terms, uid=uid, gym=version["gym_id"], slug=version["task_id"], entrant_id=entrant["entrant_id"],
                   member_uids=list(dict.fromkeys([uid, entrant["owner_uid"]]
                                                  + [m["id"] for m in entrant["members"] if m["kind"] == "human"])),
                   started_by={"kind": started_by["kind"], "id": started_by["id"]}, where=where)
    from gymhub.envtasks import teamwork

    if teamwork.is_team(version):  # RFC 002: roles, a team main and a merge queue
        session["team"] = teamwork.init(session, version)
    store.set("sessions", session["session_id"], session)
    if remote:
        remote_sessions.queue(store, remote_sessions.START, session, wall_sec=wall, idle_sec=REMOTE_IDLE_SEC)
    return session


def may_write(session: dict, *, uid: str = "", agent=None) -> bool:
    """Who may submit or cancel a session: anyone on its frozen roster (a human member, or an agent
    token of the same entrant for an agent on that roster), and the entrant's owner. Team-scoped."""
    members = (session.get("entrant") or {}).get("members") or []
    if agent is not None:
        from gymhub.envtasks.session_identity import agent_seats

        return not agent.swarm and bool(agent_seats(session, agent))
    if not uid:
        return False
    if session.get("uid") == uid or (session.get("entrant") or {}).get("entrant_id") == f"solo_{uid}":
        return True
    owner = (session.get("entrant") or {}).get("owner_uid")
    return uid == owner or any(m.get("kind") == "human" and m.get("id") == uid for m in members)


def may_read(session: dict, *, uid: str = "", agent=None) -> bool:
    if agent is not None:
        from gymhub.envtasks.session_identity import agent_seats

        return bool(agent_seats(session, agent))
    return bool(uid) and (session.get("uid") == uid or uid in (session.get("member_uids") or []))


def refresh(store: Store, session: dict) -> dict:
    """Expire a session past its deadline (idle time is tracked only for remote sessions: by their task
    host, remote.ended). A remote session nobody started within remote.START_WAIT_SEC fails (infra)."""
    from gymhub.envtasks import remote, states

    state = session.get("state")
    if state in ("ready", "running") and session.get("deadline") and now() >= session["deadline"]:
        if session.get("submit_requested_at") and now() < session["deadline"] + 120:
            return session  # Submit was pressed in time: the host is saving the workspace
        at = now()

        def expire(current):
            if not current:
                raise SessionError(404, "No such session")
            if (current.get("state") not in ("ready", "running") or not current.get("deadline")
                    or current["deadline"] > at or (current.get("submit_requested_at") and at < current["deadline"] + 120)):
                return current
            return states.transition(current, "expired", "board", at)

        updated = store.transact("sessions", session["session_id"], expire)
        if updated.get("where") == "remote" and updated["state"] == "expired":
            remote.queue(store, remote.STOP, updated)
        return updated
    if state in ("queued", "provisioning") and now() - float(session.get("created_at") or 0) > remote.START_WAIT_SEC:
        at = now()

        def timeout(current):
            if not current:
                raise SessionError(404, "No such session")
            if current.get("state") not in ("queued", "provisioning"):
                return current
            return states.transition(current, "failed", "board", at, fault="infra",
                                     error="No machine could start the workspace in time. Try again in a few minutes.")

        updated = store.transact("sessions", session["session_id"], timeout)
        if updated.get("state") != "failed":
            return updated
        store.claim("jobs", "sst_" + session["session_id"].removeprefix("ses_"), {"status": "queued"},
                    {"status": "cancelled", "finished_at": now()})
        return updated
    if session.get("where") == "remote" or state in ("submitted", "verifying"):
        waiting_since = float(session.get("submit_requested_at") or 0) if state in ("ready", "running") else (
            float(session.get("created_at") or 0) if state in ("queued", "provisioning") else
            float(session.get("last_activity_at") or session.get("created_at") or 0) if state in ("submitted", "verifying") else 0)
        if waiting_since and now() - waiting_since > 20:
            remote.nudge(store)  # its wake may have been lost: the on-demand host has no schedule
    return session


def request_snapshot(store: Store, session: dict, idempotency_key: str, *, submitted_by: dict | None = None,
                     agent_cost_usd: float | None = None) -> dict:
    """Submit a remote session: its task host saves the workspace (remote.SNAPSHOT), which then goes
    through `submit` like an uploaded one. Pressing Submit again while it saves changes nothing."""
    from gymhub.envtasks import remote

    if not idempotency_key or len(idempotency_key) > 120:
        raise SessionError(400, "Send an Idempotency-Key header (any id, the same for retries)")
    session = refresh(store, session)
    if session.get("state") not in ("ready", "running"):
        raise SessionError(409, f"This session is {session.get('state')}: start a new one to submit again")
    if not session.get("submit_requested_at"):
        session = {**session, "submit_requested_at": now(), "submit_error": ""}
        store.set("sessions", session["session_id"], {"submit_requested_at": session["submit_requested_at"],
                                                      "submit_error": ""}, merge=True)
    remote.queue(store, remote.SNAPSHOT, session, idempotency_key=idempotency_key,
                 submitted_by=submitted_by or {"kind": "human", "id": session["uid"]}, agent_cost_usd=agent_cost_usd)
    return session


def submit(store: Store, blobs, session: dict, data: bytes, idempotency_key: str, *,
           submitted_by: dict | None = None, agent_cost_usd: float | None = None,
           submitted_at: float | None = None) -> dict:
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
    refused = verification_slot(store, session["uid"])
    if refused:
        raise SessionError(429, refused)
    digest = snapshot.digest(snap)
    key = snapshot_key(digest)
    blobs.put(key, snap)
    sub = contracts.Submission(submission_id=submission_id, session_id=session["session_id"], snapshot=digest,
                               snapshot_ref=key, idempotency_key=idempotency_key, submitted_at=submitted_at or now(),
                               size_bytes=len(snap))
    doc = {**sub.to_dict(), "uid": session["uid"], "gym": session["gym"], "slug": session["slug"],
           "entrant_id": session.get("entrant_id", ""), "submitted_by": submitted_by or {"kind": "human", "id": session["uid"]},
           "agent_cost_usd": agent_cost_usd}
    store.set("submissions", submission_id, doc)
    updated = states.transition(session, "submitted", "entrant", now())
    updated["submission_id"] = submission_id
    store.set("sessions", session["session_id"], updated)
    version = store.get("task_versions", session["task_version_id"]) or {}
    queue_verification(store, uid=session["uid"], gym=session["gym"], slug=session["slug"],
                       session_id=session["session_id"], submission=sub.to_dict(), task_digest=version.get("digest", ""),
                       task_requires=version.get("requires"))
    return doc


def verification_slot(store: Store, uid: str) -> str:
    """Every submission is one verification on our machines (or Modal): at most
    GYMHUB_VERIFICATIONS_PER_DAY a person (default 40) and GYMHUB_VERIFICATIONS_BOARD_PER_DAY a board
    (default 400) each UTC day. '' when allowed, else why not."""
    import os

    from gymhub.envtasks import remote

    per_person = int(os.environ.get("GYMHUB_VERIFICATIONS_PER_DAY", "40"))
    per_board = int(os.environ.get("GYMHUB_VERIFICATIONS_BOARD_PER_DAY", "400"))
    return remote.count_day(store, "verification_days", uid, per_person, per_board,
                            f"At most {per_person} submissions a day: try again tomorrow (UTC).",
                            "The board has checked all the submissions it can today: try again tomorrow (UTC).")


def cancel(store: Store, session: dict) -> dict:
    from gymhub.envtasks import remote, states

    at = now()

    def stop(current):
        if not current:
            raise SessionError(404, "No such session")
        if current.get("state") not in OPEN:
            return current
        return states.transition(current, "cancelled", "entrant", at)

    updated = store.transact("sessions", session["session_id"], stop)
    if updated["state"] == "cancelled" and updated.get("where") == "remote":
        # Not started yet: the start job is withdrawn (or, if a host already holds it, remote.job_done
        # ends the sandbox it reports). Started: end the sandbox now.
        store.claim("jobs", "sst_" + session["session_id"].removeprefix("ses_"), {"status": "queued"},
                    {"status": "cancelled", "finished_at": now()})
        if updated.get("sandbox_id"):
            remote.queue(store, remote.STOP, updated)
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
