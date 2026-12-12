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
- sandbox_min / usd_sandbox: a browser workspace's minutes at SANDBOX_USD_PER_HOUR (Modal's CPU floor),
  plus CHECK_USD per merge check. A local workspace is the participant's own machine: 0.
- usd_declared: model spend, declared by each agent member (or for the attempt at submit). Unknown when
  a roster with agents declared nothing: cost_usd is then None, never 0, and sorts last.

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
        out[key] = float(value) if key == "usd" else int(value)
    return out


def of_session(store: Store, session: dict) -> dict:
    """The budget an attempt plays under: its competition's, else the default. (A session's own
    `budget` is RFC 001's time and resources budget, not this.)"""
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


def _agents(session: dict) -> int:
    return sum(1 for m in (session.get("entrant") or {}).get("members") or [] if m.get("kind") == "agent")


def summary(store: Store, session: dict, elapsed_ms: int, submitted_cost: float | None,
            submitter: str = "") -> dict:
    """The usage block of a result: what the attempt used, what it cost, and which caps it went over."""
    budget = of_session(store, session)
    # Keep the elapsed clock and decimal rates exact through the cap comparison.
    minutes = Fraction(max(0, int(elapsed_ms or 0)), 60000)
    agents = _agents(session)
    checks = int((session.get("team") or {}).get("checks") or 0)
    sandbox_min = minutes if (session.get("where") or "local") == "remote" else Fraction(0)
    usd_sandbox = sandbox_min / 60 * Fraction(str(SANDBOX_USD_PER_HOUR)) + checks * Fraction(str(CHECK_USD))
    declared = dict(session.get("declared") or {})
    if submitted_cost is not None:
        key = submitter or "submit"
        declared[key] = max(float(declared.get(key) or 0), float(submitted_cost))
    usd_declared = sum(Fraction(str(value)) for value in declared.values()) if declared else None
    # Unknown model spend keeps the total unknown. The known portion alone can exceed a cap.
    known = usd_sandbox + (usd_declared or 0)
    used = {"agent_minutes": minutes * agents, "merge_checks": checks, "usd": known}
    over = [key for key in FIELDS if used[key] > Fraction(str(budget[key]))]
    return {"agent_minutes": round(float(used["agent_minutes"]), 2), "sandbox_min": round(float(sandbox_min), 2),
            "merge_checks": checks, "usd_sandbox": round(float(usd_sandbox), 6),
            "usd_declared": None if usd_declared is None else round(float(usd_declared), 6),
            "cost_usd": None if agents and usd_declared is None else round(float(known), 6),
            "budget": budget, "over": over}
