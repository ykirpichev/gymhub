"""The session state machine (RFC 001 §3; docs/design/stateful-tasks/adr.md, "Session lifecycle").

    queued ──▶ provisioning ──▶ ready ──▶ running ──▶ submitted ──▶ verifying ──▶ completed
       │            │             │          │            │             │
       └────────────┴─────────────┴──────────┴────────────┴─────────────┴──▶ failed | expired | cancelled

- A local session (the participant's own Docker, ADR D1) is created in ready: the board provisions
  nothing. A remote one (M2) goes through queued and provisioning on a task host.
- ready: the workspace exists and the clock has started (Session.started_at). running: someone
  connected or ran a command. A reconnect is not a transition and never restarts the clock.
- submitted: the workspace is frozen (no more writes) and its snapshot stored. A submission is the
  only way to verifying; verification runs on the snapshot in a fresh container, never in the
  live workspace.
- verifying ──▶ submitted is the one way back: the verifier's worker lost its lease (infrastructure),
  so another worker verifies the same snapshot. The snapshot never changes.
- failed carries `fault`: "user" (bad snapshot, over the size limit) or "infra" (provisioning failed,
  worker gone). An infra failure is never ranked as a zero (contracts.Result.rankable).
- expired: wall clock or idle timeout before a submission. cancelled: the entrant or an admin.
- Every transition is idempotent (asking for the state it is already in is a no-op, not an error),
  authorized by `who` (see ALLOWED_BY) and, for a worker, fenced by the session's lease_id.
"""

from __future__ import annotations

ACTIVE = ("queued", "provisioning", "ready", "running", "submitted", "verifying")
TERMINAL = ("completed", "failed", "expired", "cancelled")
STATES = ACTIVE + TERMINAL

FORWARD = {
    "queued": {"provisioning"},
    "provisioning": {"ready"},
    "ready": {"running", "submitted"},
    "running": {"submitted"},
    "submitted": {"verifying"},
    "verifying": {"completed", "submitted"},  # submitted again: lease lost, re-verify the same snapshot
}

# Who may cause each transition. "entrant": the session's owner (or a member's scoped token);
# "worker": the worker holding the lease; "board": the board's own sweeps (timeouts, lease expiry);
# "admin": a board admin.
ALLOWED_BY = {
    # "board" here too: recording a task host's fenced session_start job (remote.job_done).
    ("queued", "provisioning"): {"worker", "board"},
    ("provisioning", "ready"): {"worker", "board"},
    ("ready", "running"): {"worker", "entrant"},
    ("ready", "submitted"): {"entrant"},
    ("running", "submitted"): {"entrant"},
    # "board": recording a task host's fenced job (jobqueue.complete holds the job's lease check).
    ("submitted", "verifying"): {"worker", "board"},
    ("verifying", "completed"): {"worker", "board"},
    ("verifying", "submitted"): {"board"},
}
TO_TERMINAL_BY = {
    "failed": {"worker", "board"},
    "expired": {"board"},
    "cancelled": {"entrant", "admin", "board"},
}


class BadTransition(ValueError):
    pass


def allowed(current: str, target: str, who: str) -> bool:
    if current == target:
        return True
    if current in TERMINAL or current not in STATES or target not in STATES:
        return False
    if target in TO_TERMINAL_BY:
        if target == "expired" and current in ("submitted", "verifying"):
            return False  # a submitted attempt is graded, never expired
        return who in TO_TERMINAL_BY[target]
    return target in FORWARD.get(current, set()) and who in ALLOWED_BY.get((current, target), set())


def transition(session: dict, target: str, who: str, at: float, lease_id: str | None = None,
               fault: str = "", error: str = "") -> dict:
    """The session document after the transition (a new dict); raises BadTransition. Idempotent: the
    same target again returns the session unchanged. A worker must present the current lease."""
    current = session["state"]
    if current == target:
        return session
    if not allowed(current, target, who):
        raise BadTransition(f"{current} -> {target} is not allowed for {who}")
    if who == "worker" and (not lease_id or lease_id != session.get("lease_id")):
        raise BadTransition("stale lease: this worker no longer holds the session")
    if target == "failed" and fault not in ("user", "infra"):
        raise BadTransition("failed needs fault=user or fault=infra")
    out = dict(session)
    out["state"] = target
    out["history"] = list(session.get("history") or []) + [{"from": current, "to": target, "at": at, "by": who}]
    if target == "ready" and not session.get("started_at"):
        out["started_at"] = at
    if target == "failed":
        out["fault"], out["error"] = fault, error
    if target == "submitted" and current == "verifying":
        out["lease_id"], out["worker_id"] = "", ""  # the next verifier leases afresh
    return out


def timed_out(session: dict, now: float) -> str | None:
    """'expired' when a session that has not been submitted passed its deadline or idle limit."""
    if session["state"] not in ("queued", "provisioning", "ready", "running"):
        return None
    if session.get("deadline") and now >= session["deadline"]:
        return "expired"
    idle = (session.get("budget") or {}).get("idle_sec")
    last = session.get("last_activity_at") or session.get("started_at")
    if idle and last and session["state"] in ("ready", "running") and now - last >= idle:
        return "expired"
    return None
