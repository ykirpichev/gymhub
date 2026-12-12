"""The open agent leaderboard: weekly-challenge results added up by harness and model.

The weekly board (competitions.py) ranks entrants by their best attempt. This one ranks the agent setups
(the harness and model each roster declares) by every scored attempt they made, so a setup's number is a
pass rate over many runs on fresh hidden tests, not one lucky submission.

    agent_stats/{competition_id}   one document per week: {configs: {key: {bracket, agents: [{harness, model}],
                                   tasks: {task_version_id: {attempts, solved, reward_sum, cost_sum, cost_n,
                                   hosted, solve_ms: [...]}}, entrants: [...]}}, counted: [submission hashes]}.
                                   A transaction records the receipt and updates counts together.
                                   Only rosters with an agent, only trusted scored results (passed or
                                   failed; errors on our side never count), and never an over-budget attempt.

How a row ranks: by the lower bound of the 95% Wilson interval of its pass rate (solved / attempts), so
three solves in three runs does not beat 45 in 50; then cheaper per solve (unknown cost last); then the
faster median solve.

Trust reports workspace location only: observed for hosted workspaces, declared for local
or unrecorded locations, mixed for both. The team declares harness, model and participation.
Rechecks (competitions.reverify, fresh hidden cases on the top results when a week closes) are read from
the weekly standings: how many of a setup's checked results held.

Anti-gaming at the start of an attempt (`check_start`, called by competitions.start):
- a roster with an agent has at most AGENT_ATTEMPTS scored attempts per task per week
  (GYMHUB_AGENT_ATTEMPTS, default 5; the week's own attempt_limit when lower), so a setup cannot fish
  for a lucky draw of the hidden tests;
- one entry per agent setup per person per task each week: a person cannot field the same harness and
  model under several agent-only teams to take more places or more draws.

Nothing here carries a uid, an email or a person's name: setups, counts and team names only.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import statistics

from gymhub.envtasks import competitions, contracts
from gymhub.store import Store, now

SOLVE_MS_KEEP = 200       # solve times kept per setup and task (for the median)
ENTRANTS_KEEP = 200       # distinct entrants counted per setup and week
Z = 1.96                  # 95% Wilson interval
BRACKETS = ("agent", "hybrid")
RULE = "wilson95-desc,cost-per-solve-asc,median-solve-asc"


class BoardError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _clean(text) -> str:
    return " ".join(str(text or "").split()).strip()[:80]


def agent_setups(entrant: dict) -> list[dict]:
    """The declared {harness, model} pairs of a roster's agents, each once, sorted."""
    pairs = {(_clean(m.get("harness")).lower(), _clean(m.get("model")).lower())
             for m in entrant.get("members") or entrant.get("agents_detail") or []
             if m.get("kind", "agent") == "agent"}
    return [{"harness": h or "unknown", "model": m or "unknown"} for h, m in sorted(pairs)]


def bracket(view: str) -> str:
    return "agent" if view in competitions.VIEW_GROUPS["agent"] else "hybrid" if view in competitions.VIEW_GROUPS["hybrid"] else ""


def setup_key(bracket_name: str, setups: list[dict]) -> str:
    # Harness and model names can themselves contain "/" or "+".
    pairs = [(s["harness"], s["model"]) for s in setups]
    encoded = json.dumps([bracket_name, pairs], separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


# ---- recording ---------------------------------------------------------------------------------------------

def record(store: Store, result: dict, session: dict) -> bool:
    """Fold the stored result once, including after lost responses or interrupted delivery."""
    competition_id = session.get("competition_id") or ""
    entrant = session.get("entrant") or {}
    roster = competitions.public_roster(entrant)
    group = bracket(roster.get("view") or "")
    if not competition_id or not group or not roster.get("agents"):
        return False
    try:
        if not contracts.Result.from_dict(result).rankable():
            return False
    except contracts.BadDocument:
        return False
    submission = result.get("submission_id")
    if (not isinstance(submission, str) or not submission or session.get("submission_id", submission) != submission
            or result.get("session_id", session.get("session_id")) != session.get("session_id")
            or result.get("competition_id", competition_id) != competition_id):
        return False
    usage = result.get("usage") or {}
    if usage.get("over") or usage.get("sandbox_pending"):
        return False
    setups = agent_setups(entrant)
    key = setup_key(group, setups)
    task = session["task_version_id"]
    reward = float(result["reward"])
    elapsed = int(result.get("elapsed_ms") or 0)
    cost = usage.get("cost_usd") if "cost_usd" in usage else result.get("agent_cost_usd")
    hosted = (session.get("where") or "local") == "remote"
    # Counted as a short hash: this document never holds an id that leads back to a person.
    entrant_id = hashlib.sha256((entrant.get("entrant_id") or f"solo_{session.get('uid')}").encode()).hexdigest()[:12]

    receipt = hashlib.sha256(submission.encode()).hexdigest()[:32]
    changed = []

    def fold(doc: dict | None) -> dict:
        changed.clear()
        doc = dict(doc or {"competition_id": competition_id, "configs": {}})
        counted = doc.get("counted") or []
        if receipt in counted:
            return doc
        doc["counted"] = [*counted, receipt]
        changed.append(True)
        configs = dict(doc.get("configs") or {})
        config = dict(configs.get(key) or {"bracket": group, "agents": setups, "tasks": {}, "entrants": []})
        tasks = dict(config.get("tasks") or {})
        row = dict(tasks.get(task) or {"attempts": 0, "solved": 0, "reward_sum": 0.0, "cost_sum": 0.0, "cost_n": 0,
                                        "hosted": 0, "solve_ms": []})
        row["attempts"] += 1
        row["reward_sum"] = round(row["reward_sum"] + reward, 6)
        row["hosted"] += int(hosted)
        if isinstance(cost, (int, float)):
            row["cost_sum"] = round(row["cost_sum"] + float(cost), 6)
            row["cost_n"] += 1
        if reward >= 1:
            row["solved"] += 1
            row["solve_ms"] = (list(row.get("solve_ms") or []) + [elapsed])[-SOLVE_MS_KEEP:]
        tasks[task] = row
        config["tasks"] = tasks
        entrants = list(config.get("entrants") or [])
        if entrant_id not in entrants and len(entrants) < ENTRANTS_KEEP:
            entrants.append(entrant_id)
        config["entrants"] = entrants
        configs[key] = config
        doc["configs"] = configs
        doc["updated_at"] = now()
        return doc

    store.transact("agent_stats", competition_id, fold)
    competitions._forget(f"agent_stats:{competition_id}")
    return bool(changed)


# ---- anti-gaming at the start ----------------------------------------------------------------------------

def agent_attempts() -> int:
    try:
        return max(1, min(50, int(os.environ.get("GYMHUB_AGENT_ATTEMPTS", "5"))))
    except ValueError:
        return 5


def attempt_limit(competition: dict) -> int:
    """The submission limit shared by every member of an entry with agents."""
    limit = agent_attempts()
    return min(limit, int(competition["attempt_limit"])) if competition.get("attempt_limit") else limit


def check_start(store: Store, uid: str, competition: dict, version: dict, entrant: dict) -> None:
    """Refuse an attempt that would game the agent board (see the module notes). Rosters without an
    agent pass untouched."""
    roster = competitions.public_roster(entrant)
    if not roster.get("agents"):
        return
    cid = competition["competition_id"]
    entrant_id = entrant.get("entrant_id") or f"solo_{uid}"
    limit = attempt_limit(competition)
    used = [doc for doc in competitions.team_attempts(store, entrant_id, cid)
            if doc.get("task_version_id") == version["id"] and doc.get("submission_id")]
    if len(used) >= limit:
        raise competitions.CompetitionError(
            429, f"A team with an agent gets {limit} scored attempt{'' if limit == 1 else 's'} per task each week, and this team "
                 "has used them. "
                 "That keeps the agent board a pass rate, not a search for a lucky draw of the hidden tests.")
    if roster.get("humans"):
        return
    mine = setup_key("agent", agent_setups(entrant))
    for doc in competitions.attempts(store, uid, cid):
        other = doc.get("entrant") or {}
        if (doc.get("task_version_id") == version["id"] and other.get("entrant_id") not in ("", None, entrant_id)
                and not competitions.public_roster(other).get("humans")
                and setup_key("agent", agent_setups(other)) == mine):
            raise competitions.CompetitionError(
                409, f"One entry per agent setup per task each week: you already entered this task with the same harness and "
                     f"model as team \"{other.get('name') or 'another team'}\". Play this task with that team, or change "
                     "the harness or model.")


# ---- reading -----------------------------------------------------------------------------------------------

def wilson_low(solved: int, attempts: int) -> float:
    if not attempts:
        return 0.0
    p = solved / attempts
    centre = p + Z * Z / (2 * attempts)
    margin = Z * math.sqrt(p * (1 - p) / attempts + Z * Z / (4 * attempts * attempts))
    return max(0.0, (centre - margin) / (1 + Z * Z / attempts))


def _stats(competition_id: str, store: Store) -> dict:
    return competitions._cached(f"agent_stats:{competition_id}", lambda: store.get("agent_stats", competition_id)) or {}


def _rechecks(store: Store, competition: dict) -> dict[str, list[int]]:
    """{setup key: [checked, held]} from the week's standings (a recheck that scored lower did not hold)."""
    cid = competition["competition_id"]
    order = {t["task_version_id"] for t in competition.get("tasks") or []}
    doc = competitions._cached(f"standings:{cid}", lambda: store.get("standings", cid)) or {}
    out: dict[str, list[int]] = {}
    for row in (doc.get("entries") or {}).values():
        group = bracket(row.get("view") or "")
        if not group or not row.get("agents"):
            continue
        key = setup_key(group, agent_setups(row))
        for tv, attempt in (row.get("tasks") or {}).items():
            if tv in order and competitions.scored_recheck(attempt.get("reverify")):
                counts = out.setdefault(key, [0, 0])
                counts[0] += 1
                counts[1] += int("original" not in attempt["reverify"])
    return out


def weeks_for(store: Store, scope: str, competition_id: str = "", weeks: int = competitions.SEASON_WEEKS) -> list[dict]:
    """The competitions a board covers: one week (`week`, this week unless `competition_id`) or the season."""
    if scope == "season":
        weeks = max(1, min(int(weeks or competitions.SEASON_WEEKS), 12))
        listed = [w for w in competitions.recent(store, 12) if (w.get("starts_at") or 0) <= now()][:weeks]
        return [c for w in listed if (c := competitions.get(store, w["competition_id"]))]
    if scope != "week":
        raise BoardError(400, "scope is week or season")
    found = competitions.get(store, competition_id) if competition_id and competition_id != "current" else competitions.current(store)
    if not found:
        raise BoardError(404, "No such challenge")
    return [found]


def board(store: Store, scope: str = "week", competition_id: str = "", task: str = "", bracket_name: str = "agent",
          weeks: int = competitions.SEASON_WEEKS) -> dict:
    """Agent setups ranked (see the module notes). `task` narrows to one task (a task_version_id or gym/slug);
    `bracket_name` is agent (agents alone), hybrid (people with agents) or all."""
    if bracket_name not in (*BRACKETS, "all"):
        raise BoardError(400, "bracket is agent, hybrid or all")
    listed = weeks_for(store, scope, competition_id, weeks)
    task_titles: dict[str, str] = {}
    for competition in listed:
        for t in competition.get("tasks") or []:
            task_titles[t["task_version_id"]] = t.get("title") or t.get("slug") or t["task_version_id"]
            task_titles.setdefault(f"{t.get('gym')}/{t.get('slug')}", t["task_version_id"])
    wanted = None
    if task:
        wanted = task_titles.get(task) if "/" in task and task in task_titles else task
        if wanted not in task_titles:
            raise BoardError(404, "That task is not in these weeks")
    merged: dict[str, dict] = {}
    for competition in listed:
        doc = _stats(competition["competition_id"], store)
        order = {t["task_version_id"] for t in competition.get("tasks") or []}
        checks = _rechecks(store, competition)
        counted_keys = set()
        for config in (doc.get("configs") or {}).values():
            if bracket_name != "all" and config.get("bracket") != bracket_name:
                continue
            # A week may have both legacy and structured keys for one setup.
            key = setup_key(config["bracket"], config["agents"])
            row = merged.setdefault(key, {"bracket": config.get("bracket"), "agents": config.get("agents") or [],
                                          "attempts": 0, "solved": 0, "reward_sum": 0.0, "cost_sum": 0.0, "cost_n": 0,
                                          "hosted": 0, "solve_ms": [], "entrants": set(), "weeks": 0, "checked": 0, "held": 0,
                                          "tasks": set()})
            counted = False
            for tv, numbers in (config.get("tasks") or {}).items():
                if tv not in order or (wanted and tv != wanted):
                    continue
                counted = True
                row["tasks"].add(tv)
                for field in ("attempts", "solved", "reward_sum", "cost_sum", "cost_n", "hosted"):
                    row[field] += numbers.get(field) or 0
                row["solve_ms"] += list(numbers.get("solve_ms") or [])
            if counted:
                row["entrants"].update(config.get("entrants") or [])
                if key in counted_keys:
                    continue
                counted_keys.add(key)
                row["weeks"] += 1
                if not wanted:
                    checked, held = checks.get(key, [0, 0])
                    row["checked"] += checked
                    row["held"] += held
    rows = []
    for row in merged.values():
        if not row["attempts"]:
            continue
        attempts, solved = row["attempts"], row["solved"]
        cost_known = row["cost_n"] == attempts
        trust = "observed" if row["hosted"] == attempts else "declared" if not row["hosted"] else "mixed"
        rows.append({
            "bracket": row["bracket"], "agents": row["agents"],
            "label": " + ".join(f"{a['harness']} · {a['model']}" for a in row["agents"]),
            "entrants": len(row["entrants"]), "weeks": row["weeks"], "tasks": len(row["tasks"]),
            "attempts": attempts, "solved": solved, "pass_rate": round(solved / attempts, 4),
            "pass_low": round(wilson_low(solved, attempts), 4), "mean_reward": round(row["reward_sum"] / attempts, 4),
            "cost_per_solve": round(row["cost_sum"] / solved, 4) if cost_known and solved else None,
            "cost_per_attempt": round(row["cost_sum"] / attempts, 4) if cost_known else None,
            "median_solve_ms": int(statistics.median(row["solve_ms"])) if row["solve_ms"] else None,
            "hosted_share": round(row["hosted"] / attempts, 4), "trust": trust,
            "rechecked": row["checked"], "recheck_held": row["held"],
        })
    rows.sort(key=lambda r: (-r["pass_low"], r["cost_per_solve"] is None, r["cost_per_solve"] or 0,
                             r["median_solve_ms"] is None, r["median_solve_ms"] or 0, -r["attempts"]))
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
    tasks = sorted({tv for c in listed for tv in (t["task_version_id"] for t in c.get("tasks") or [])})
    return {"scope": scope, "bracket": bracket_name, "rule": RULE, "task": wanted or "",
            "weeks": [{"competition_id": c["competition_id"], "title": c.get("title", "")} for c in listed],
            "tasks": [{"task_version_id": tv, "title": task_titles.get(tv, tv)} for tv in tasks],
            "rows": rows, "total": len(rows),
            "limits": {"agent_attempts": agent_attempts(), "one_entry_per_setup": True}}


CSV_FIELDS = ("rank", "bracket", "label", "pass_rate", "pass_low", "attempts", "solved", "mean_reward", "cost_per_solve",
              "cost_per_attempt", "median_solve_ms", "trust", "hosted_share", "rechecked", "recheck_held", "entrants",
              "weeks", "tasks")


def to_csv(data: dict) -> str:
    import csv
    import io

    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in data["rows"]:
        writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in CSV_FIELDS})
    return out.getvalue()


def public_enabled() -> bool:
    """GYMHUB_PUBLIC_AGENT_BOARD=1: the agent board (setups and counts only) is readable without signing in."""
    return os.environ.get("GYMHUB_PUBLIC_AGENT_BOARD", "") == "1"
