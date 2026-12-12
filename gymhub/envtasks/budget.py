"""Swarm budgets and cost (RFC 002 §4, step 3): a team may bring up to 8 agents, but agent-minutes,
dollars and merge checks are capped per attempt and become part of the result.

    competitions/{id}.budget   {agent_minutes, usd, merge_checks}: published with the challenge
                               (DEFAULT when absent; an admin can set it with the week's tasks).
    sessions/{id}.declared     {member_id: usd}: what each member says it has spent on models so far
                               (X-Agent-Cost-Usd on a merge or a submit; the highest value counts, so
                               a retry never double-counts).
    results/{id}.usage         filled in when the result lands (service.finish -> summary):
                               {agent_minutes, sandbox_min, merge_checks, usd_sandbox, usd_declared,
                               cost_usd, budget, over}

What is observed and what is declared:
- agent_minutes: the attempt's wall time times the agents on its roster (observed clock; an upper
  bound, since an agent may idle). Per-member sandboxes will make it exact.
- sandbox_min / usd_sandbox: reported workspace seconds and task-host charges, including
  verification. Live and historical attempts without receipts use a single workspace
  estimate plus CHECK_USD per merge check. A local workspace costs the board nothing.
- usd_hosted: observed inference from the attempt ledger, across all runs and retries.
- usd_worker / usd_controller: estimated OpenCode sandbox and per-run supervisor compute.
- usd_declared: self-run model spend only. An undeclared self-run portion or unresolved hosted
  request keeps cost_usd unknown. Reservations are never treated as charges.

An attempt over any cap stays on the leaderboard, marked, but is not ranked (RFC 002: "shown, not
scored", never silently capped). Merge checks are also enforced as they happen (teamwork.advance).
"""

from __future__ import annotations

from fractions import Fraction

from gymhub.store import Store

DEFAULT = {"agent_minutes": 120, "usd": 10.0, "merge_checks": 20}
FIELDS = tuple(DEFAULT)
LIMITS = {"agent_minutes": 24 * 60, "usd": 1000.0, "merge_checks": 100}
SANDBOX_USD_PER_HOUR = 0.06  # 0.25 core + 1 GiB on Modal (m2-modal.md)
CHECK_USD = 0.002            # one merge check (verifier, a few seconds)


class BudgetError(ValueError):
    pass


def normalize(budget: dict | None) -> dict:
    """A budget from an admin (or a stored one): known fields only, within LIMITS; the rest default."""
    out = dict(DEFAULT)
    for key, value in (budget or {}).items():
        if key not in DEFAULT:
            raise BudgetError(f"Unknown budget field {key!r}: use {', '.join(FIELDS)}")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= LIMITS[key]:
            raise BudgetError(f"budget.{key} must be a number above 0 and at most {LIMITS[key]}")
        if key != "usd" and value != int(value):
            raise BudgetError(f"budget.{key} must be a whole number")
        out[key] = float(value) if key == "usd" else int(value)
    return out


def of_session(store: Store, session: dict) -> dict:
    """The budget an attempt plays under: its competition's, else the default. (A session's own
    `budget` is RFC 001's time and resources budget, not this.)"""
    if "attempt_budget" in session:
        return normalize(session["attempt_budget"])
    # Sessions created before budget snapshots still follow their weekly policy.
    competition_id = session.get("competition_id") or ""
    if competition_id:
        from gymhub.envtasks import competitions

        competition = competitions.get(store, competition_id) or {}
        try:
            return normalize(competition.get("budget"))
        except BudgetError:
            return dict(DEFAULT)
    return dict(DEFAULT)


def declare(store: Store, session_id: str, member: str, usd: float | None) -> None:
    """A member's running model spend (cumulative: the highest value counts)."""
    if usd is None:
        return

    def add(doc):
        declared = dict(doc.get("declared") or {})
        declared[member] = max(float(declared.get(member) or 0), float(usd))
        return {**doc, "declared": declared}

    store.transact("sessions", session_id, add)


def summary(store: Store, session: dict, elapsed_ms: int, submitted_cost: float | None,
            submitter: str = "", *, original_budget: dict | None = None, ledger: dict | None = None,
            at: float | None = None, final: bool = False) -> dict:
    """The usage block of a result: what the attempt used, what it cost, and which caps it went over."""
    from gymhub.envtasks import hosted_runs

    budget = original_budget or of_session(store, session)
    # Keep the elapsed clock and decimal rates exact through the cap comparison.
    minutes = Fraction(max(0, int(elapsed_ms or 0)), 60000)
    agents = [m for m in (session.get("entrant") or {}).get("members") or [] if m.get("kind") == "agent"]
    checks = int((session.get("team") or {}).get("checks") or 0)
    sandbox_min = minutes if (session.get("where") or "local") == "remote" else Fraction(0)
    usd_sandbox = sandbox_min / 60 * Fraction(str(SANDBOX_USD_PER_HOUR)) + checks * Fraction(str(CHECK_USD))
    # Do not add a read to ongoing team refreshes. The final verifier and each
    # workspace can finish in any order, including after submission.
    meter = None
    sandbox_pending = False
    if final and session.get("where") == "remote" and session.get("session_id"):
        from gymhub.envtasks import spend

        meter = store.get("attempt_spend", session["session_id"])
        if meter and not meter["receipts"]:
            meter = None
        if meter:
            receipts = meter["receipts"]
            sandbox_min = Fraction(str(meter["seconds"])) / 60
            usd_sandbox = sum((Fraction(str(v)) for v in receipts.values()), Fraction(0))
            members = (session.get("team") or {}).get("workspaces") or {}
            # Non-Modal verifiers have no charge report. Their completed checks
            # keep the original estimate and cannot block settlement forever.
            usd_sandbox += max(0, checks - meter["checks"]) * Fraction(str(CHECK_USD))
            sandbox_pending = any(spend.receipt_id("session", ws["sandbox_id"]) not in receipts
                                  for ws in (session, *members.values()) if ws.get("sandbox_id"))
    declared = dict(session.get("declared") or {})
    if submitted_cost is not None:
        key = submitter or "submit"
        declared[key] = max(float(declared.get(key) or 0), float(submitted_cost))
    usd_declared = sum(Fraction(str(value)) for value in declared.values()) if declared else None
    if ledger is None and agents and session.get("session_id") and session.get("where") == "remote" and session.get("team"):
        ledger = store.get(hosted_runs.COLLECTION, session["session_id"])
    seats = {run["seat"] for run in (ledger or {}).get("runs", {}).values()}
    hosted = Fraction(ledger["spent_nano"], hosted_runs.NANO) if ledger else None
    worker, controller = hosted_runs.compute(ledger, hosted_runs.now() if at is None else at) if ledger else (0, 0)
    pending = bool(ledger and ledger["reserved_nano"])
    missing = any(m.get("id") not in seats for m in agents) and usd_declared is None
    # Compare the known portion against the cap before rounding, even when the total is unknown.
    known = usd_sandbox + (usd_declared or 0) + (hosted or 0) + worker + controller
    used = {"agent_minutes": minutes * len(agents), "merge_checks": checks, "usd": known}
    over = [key for key in FIELDS if used[key] > Fraction(str(budget[key]))]
    return {"agent_minutes": round(float(used["agent_minutes"]), 2), "sandbox_min": round(float(sandbox_min), 2),
            "merge_checks": checks, "usd_sandbox": round(float(usd_sandbox), 6),
            "usd_declared": None if usd_declared is None else round(float(usd_declared), 6),
            "usd_hosted": None if hosted is None else float(hosted), "hosted_pending": pending,
            **({"usd_worker": round(float(worker), 9), "usd_controller": round(float(controller), 9)} if ledger else {}),
            **({"sandbox_pending": sandbox_pending, "sandbox_metered": True} if meter else {}),
            **({"known_usd": round(float(known), 6)} if ledger or meter else {}),
            "cost_usd": None if pending or missing or sandbox_pending else round(float(known), 6),
            "budget": budget, "over": over}


def result_usage(store: Store, session: dict, result: dict) -> dict:
    """Refresh unsettled results and pre-metering history without changing an accepted score."""
    usage = result["usage"]
    if not session.get("team") or session.get("where") != "remote":
        return usage
    if "usd_hosted" in usage and usage["usd_hosted"] is None:
        return usage
    if "usd_worker" in usage and "usd_controller" in usage and not usage.get("hosted_pending"):
        return usage
    # The pilot corrected declarations that mirrored the inference ledger. Do not
    # reintroduce them from the original submission when enriching old estimates.
    declared = result.get("agent_cost_usd")
    if usage.get("usd_hosted") is not None and usage.get("usd_declared") is None:
        declared = None
    submission = (store.get("submissions", session["submission_id"]) or {}) if declared is not None else {}
    current = summary(store, session, result.get("elapsed_ms") or 0, declared,
                      str((submission.get("submitted_by") or {}).get("id") or ""), original_budget=usage.get("budget"),
                      at=result.get("finished_at"), final=True)
    return current if current["usd_hosted"] is not None else usage


def hosted_usage(store: Store, session: dict, ledger: dict) -> dict:
    """Live and ungraded attempts use the same cost calculation as graded results."""
    from gymhub.envtasks import hosted_runs, states

    at = hosted_runs.now()
    end = session.get("submit_requested_at") or at
    if session.get("state") in states.TERMINAL and session.get("history"):
        end = min(end, session["history"][-1]["at"])
    elapsed_ms = int((end - (session.get("started_at") or end)) * 1000)
    return summary(store, session, elapsed_ms, None, ledger=ledger, at=at, final=session.get("state") in states.TERMINAL)


def ungraded_usage(store: Store, session: dict) -> dict | None:
    """A cancelled or failed hosted attempt can incur costs without producing a result."""
    from gymhub.envtasks import hosted_runs, states

    if session.get("team") and session.get("where") == "remote" and session.get("state") in states.TERMINAL:
        ledger = store.get(hosted_runs.COLLECTION, session["session_id"])
        if ledger:
            return hosted_usage(store, session, ledger)
    return None
