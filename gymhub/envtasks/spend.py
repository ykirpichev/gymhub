"""What the Modal task host costs, per UTC day (browser workspaces, verifications, cloud GPU runs), and the daily fuse on browser workspaces (RFC 001 M3,
docs/design/stateful-tasks/pilot.md "Spending").

The host reports each sandbox it ran as raw usage, {"kind", "seconds", "cpu", "memory_mb"}: a verification
in its job's final, a browser workspace in the final of the job that stopped it (save or stop) or in its
"ended" report. The board prices it at Modal's sandbox rates and adds it to `modal_spend/{day}`. Each
sandbox is reported once (the host forgets a workspace once it reported it).

When today's estimate reaches GYMHUB_DAILY_MODAL_USD (default 3, so at most about $90 a month; 0: no
limit), new browser workspaces are refused until 00:00 UTC. Open ones run to their end; verifications go
on (cents a day at the submission caps). The estimate leaves out the host's own small function and
Modal's per-sandbox rounding: compare it with the Modal dashboard now and then.
"""

from __future__ import annotations

import hashlib
import math
import os
import time
from statistics import median

from gymhub.envtasks.contracts import valid_reward
from gymhub.store import Store, now

# Modal sandbox prices (modal.com/pricing, "Sandboxes", 7 Dec 2026): per physical core second, per GiB second.
CPU_USD_S = 0.00003942
GIB_USD_S = 0.00000667
# GPU per second, by Modal's name for it (modal.com/pricing, 8 Dec 2026): the cloud GPU fallback (gymhub/gpufallback.py).
GPU_USD_S = {"T4": 0.000150, "L4": 0.000206, "A10": 0.000275}
KINDS = ("session", "verify", "gpu")


def _rate(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name, "") or default))
    except ValueError:
        return default


def daily_usd() -> float:
    """The day's limit in dollars; 0 means none."""
    return _rate("GYMHUB_DAILY_MODAL_USD", 3.0)


def day(at: float | None = None) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now() if at is None else at))


def price(usage: dict) -> float | None:
    """Dollars for one sandbox's usage, or None when the report is not believable."""
    try:
        seconds, cpu, memory = float(usage["seconds"]), float(usage.get("cpu") or 1), float(usage.get("memory_mb") or 1024)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not all(math.isfinite(x) for x in (seconds, cpu, memory)):
        return None
    if not (0 <= seconds <= 86400 and 0 < cpu <= 64 and 0 < memory <= 262144):
        return None
    cpu = max(cpu, 0.125)  # Modal's floor per sandbox
    memory = max(memory, 128)
    gpu = 0.0
    if usage.get("gpu"):
        if not isinstance(usage["gpu"], str) or usage["gpu"] not in GPU_USD_S:
            return None
        gpu = GPU_USD_S[usage["gpu"]]
    return seconds * (gpu + cpu * _rate("GYMHUB_MODAL_CPU_USD_S", CPU_USD_S) + memory / 1024 * _rate("GYMHUB_MODAL_GIB_USD_S", GIB_USD_S))


def charge(store: Store, usage, gym: str = "", slug: str = "") -> float:
    """Add one sandbox's usage to today's total; returns the dollars added (0 for a bad report)."""
    if not isinstance(usage, dict):
        return 0.0
    usd = price(usage)
    kind = usage.get("kind")
    if usd is None or kind not in KINDS:
        return 0.0
    today = day()
    task = f"{gym}/{slug}" if gym and slug else ""

    def add(doc: dict | None) -> dict:
        doc = dict(doc or {"day": today, "usd": 0.0, "seconds": 0.0, "by_kind": {}, "by_task": {}})
        doc["usd"] = round(float(doc.get("usd") or 0) + usd, 6)
        doc["seconds"] = round(float(doc.get("seconds") or 0) + float(usage["seconds"]), 3)
        by_kind = dict(doc.get("by_kind") or {})
        entry = dict(by_kind.get(kind) or {"count": 0, "usd": 0.0, "seconds": 0.0})
        entry.update(count=entry["count"] + 1, usd=round(entry["usd"] + usd, 6),
                     seconds=round(entry["seconds"] + float(usage["seconds"]), 3))
        by_kind[kind] = entry
        doc["by_kind"] = by_kind
        if task:
            by_task = dict(doc.get("by_task") or {})
            by_task[task] = round(float(by_task.get(task) or 0) + usd, 6)
            doc["by_task"] = by_task
        doc["updated_at"] = now()
        return doc

    store.transact("modal_spend", today, add)
    return usd


def receipt_id(kind: str, identity: str) -> str:
    return hashlib.sha256(f"{kind}:{identity}".encode()).hexdigest()[:32]


class _AlreadyCharged(Exception):
    pass


def charge_attempt(store: Store, session_id: str, usage: dict, gym: str, slug: str, *,
                   sandbox_id: str = "", verification: str = "", submission_id: str = "") -> None:
    """One receipt per workspace or verifier job. Stop and idle reports may race.
    The final verifier can arrive on either side of the last workspace report.
    """
    kind = "verify" if verification else "session"
    identity = verification or sandbox_id
    if not isinstance(usage, dict) or usage.get("kind") != kind:
        return
    usd = price(usage)
    if usd is None or not session_id or not identity:
        return
    session = store.get("sessions", session_id)
    if not session or session.get("where") != "remote":
        # Local submissions can still use a Modal verifier. Deleted sessions
        # can have outstanding stop jobs. Neither should gain a new ledger.
        charge(store, usage, gym, slug)
        return
    key = receipt_id(kind, identity)

    def record(doc):
        doc = doc or {"receipts": {}, "seconds": 0, "checks": 0}
        if key in doc["receipts"]:
            raise _AlreadyCharged
        doc["receipts"][key] = usd
        if kind == "session":
            doc["seconds"] += float(usage["seconds"])
        elif submission_id:
            doc["submission_id"] = submission_id
        else:
            doc["checks"] += 1
        return doc

    try:
        meter = store.transact("attempt_spend", session_id, record)
    except _AlreadyCharged:
        return
    charge(store, usage, gym, slug)
    graded = meter.get("submission_id") or session.get("submission_id")
    if graded and not submission_id:
        from gymhub.envtasks import service

        service.settle_workspace_cost(store, session_id, graded)


def spent_today(store: Store) -> float:
    return float((store.get("modal_spend", day()) or {}).get("usd") or 0)


def over_limit(store: Store) -> str:
    """'' while new browser workspaces may start, else why not."""
    limit = daily_usd()
    if limit and spent_today(store) >= limit:
        return ("Browser workspaces are paused until 00:00 UTC: the board reached today's spending limit. "
                "You can still run the task in your own Docker.")
    return ""


def days(store: Store, count: int = 14) -> list[dict]:
    """The last `count` days, newest first, with zeros for days without a document."""
    out = []
    for back in range(count):
        name = day(now() - back * 86400)
        doc = store.get("modal_spend", name) or {}
        out.append({"day": name, "usd": round(float(doc.get("usd") or 0), 4), "seconds": float(doc.get("seconds") or 0),
                    "by_kind": doc.get("by_kind") or {}, "by_task": doc.get("by_task") or {}})
    return out


def _roster(session: dict) -> str:
    entrant = session.get("entrant")
    members = entrant.get("members") if isinstance(entrant, dict) else None
    if not isinstance(members, list) or any(not isinstance(m, dict) or m.get("kind") not in ("human", "agent") for m in members):
        return "unknown"
    kinds = {m["kind"] for m in members}
    if kinds == {"human", "agent"}:
        return "mixed"
    if kinds == {"agent"}:
        return "agent"
    return "human" if kinds == {"human"} else "unknown"


def _component(records: list[dict], field: str) -> dict:
    """A session-level value may be partial. Only average when every start has a value."""
    values = [record.get(field) for record in records]
    amounts = [v for v in values if type(v) in (int, float) and 0 <= v < math.inf]
    try:
        subtotal = math.fsum(amounts) if amounts else None
    except OverflowError:  # corrupt historical usage cannot produce a JSON dollar total
        subtotal = None
    return {"recorded": len(amounts), "subtotal_usd": subtotal,
            "mean_usd": subtotal / len(records) if subtotal is not None and len(amounts) == len(records) else None}


def report(store: Store, sessions_limit: int = 300) -> dict:
    """Pilot analytics for admins (RFC 001 M3): per task, from the most recent sessions and their results.
    Count submissions even without a result. Passed and best use trusted grades. Session costs come
    from saved usage, separate from the calendar-based Modal estimate per task (last 14 days)."""
    from gymhub.envtasks import budget

    spend_days = days(store)
    by_task_usd: dict[str, float] = {}
    for entry in spend_days:
        for task, usd in (entry.get("by_task") or {}).items():
            by_task_usd[task] = by_task_usd.get(task, 0.0) + float(usd or 0)
    tasks: dict[str, dict] = {}
    people: set[str] = set()
    by_roster: dict[str, list[dict]] = {}
    for sid, session in store.recent("sessions", "created_at", sessions_limit):
        task = f"{session.get('gym')}/{session.get('slug')}"
        row = tasks.setdefault(task, {"task": task, "starts": 0, "remote": 0, "people": set(), "submitted": 0, "passed": 0,
                                      "best_reward": None, "infra_failures": 0, "start_waits": [], "verify_ms": [],
                                      "competition": 0})
        row["starts"] += 1
        row["remote"] += session.get("where") == "remote"
        row["competition"] += bool(session.get("competition_id"))
        if session.get("uid"):
            row["people"].add(session["uid"])
            people.add(session["uid"])
        created, started = session.get("created_at"), session.get("started_at")
        if (session.get("where") == "remote" and type(created) in (int, float)
                and type(started) in (int, float) and 0 <= created <= started < math.inf):
            row["start_waits"].append(started - created)
        submission = session.get("submission_id")
        row["submitted"] += bool(submission)
        result = (store.get("results", submission) or {}) if submission else {}
        if result.get("session_id") != sid or result.get("submission_id") != submission:
            result = {}
        status = result.get("status")
        if ((session.get("state") == "failed" and session.get("fault") == "infra")
                or status in ("infra_error", "verifier_error")):
            row["infra_failures"] += 1
        if (result.get("tier") == "trusted_worker" and status in ("passed", "failed")
                and valid_reward(result.get("reward"))):
            row["passed"] += status == "passed"
            row["best_reward"] = max(row["best_reward"] or 0.0, result["reward"])
        duration = result.get("verify_ms")
        if type(duration) is int and duration > 0:  # zero is also the protocol default for unreported timing
            row["verify_ms"].append(duration)
        usage = result.get("usage")
        if not result:
            usage = budget.ungraded_usage(store, session)
        elif isinstance(usage, dict) and usage.get("usd_hosted") is not None:
            usage = budget.result_usage(store, session, result)
        by_roster.setdefault(_roster(session), []).append(usage if isinstance(usage, dict) else {})

    session_costs = [{"roster": kind, "starts": len(records),
                      "sandbox": _component(records, "usd_sandbox"), "declared": _component(records, "usd_declared"),
                      "hosted": _component(records, "usd_hosted"), "worker": _component(records, "usd_worker"),
                      "controller": _component(records, "usd_controller"), "total": _component(records, "cost_usd")}
                     for kind, records in sorted(by_roster.items())]

    def midpoint(values: list) -> float | None:
        return round(median(values), 2) if values else None

    rows = []
    for row in tasks.values():
        rows.append({**{k: v for k, v in row.items() if k not in ("people", "start_waits", "verify_ms")},
                     "people": len(row["people"]), "start_wait_s_median": midpoint(row["start_waits"]),
                     "start_wait_s_max": round(max(row["start_waits"]), 2) if row["start_waits"] else None,
                     "verify_ms_median": midpoint(row["verify_ms"]),
                     "modal_usd_14d": round(by_task_usd.get(row["task"], 0.0), 4)})
    rows.sort(key=lambda r: -r["starts"])
    return {"tasks": rows, "people": len(people), "session_costs": session_costs,
            "spend": spend_days, "limit_usd": daily_usd(),
            "spent_today_usd": round(spent_today(store), 4)}
