"""The weekly challenge and its leaderboard (RFC 001 M2), on the M0 Competition contract.

    competitions/{week-YYYY-Www}   contracts.Competition for one ISO week (Monday 00:00 UTC to the next
                                   Monday), plus `tasks`: [{gym, slug, title, difficulty, minutes,
                                   task_version_id}] so the page needs no other read. Made the first time
                                   anyone asks for the week, from the published tasks in rotation
                                   (GYMHUB_WEEKLY_TASKS of them, default 2), unless an admin set it.
    standings/{competition_id}     every entrant's best verified result per task, in ONE document:
                                   {entries: {entrant_id: {name, view, humans, agents, agents_detail,
                                   owner_uid, tasks: {task_version_id: {reward, elapsed_ms, submitted_at,
                                   submission_id, agent_cost_usd}}}}}. Updated by transaction when a
                                   rankable result lands (service.finish), so a leaderboard is one read.

Ranking rule "reward-desc,elapsed-asc,submission-asc@1": the sum of each task's best reward, highest
first; then the sum of those attempts' elapsed time (session ready to submit), lowest first; then who
submitted their last best first. A task's best is its highest reward, then its shortest elapsed time.
Only `Result.rankable()` results count (trusted task host, passed or failed): errors never rank.

Views (RFC 001 §5): the roster's view is frozen into the session at start. `view=human|agent|hybrid`
groups them (human: human, human-team; agent: agent, agent-team; hybrid: human+agent, hybrid-team);
an exact view name filters to that one.

Reads: the current competition and each standings document are cached per board instance for a few
seconds (CACHE_SEC), so a busy leaderboard costs about one Firestore read per instance per 15 s.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone

from gymhub.envtasks import contracts
from gymhub import routing
from gymhub.store import Store, now

WEEK = 7 * 24 * 3600
CACHE_SEC = 15
VIEW_GROUPS = {
    "human": ("human", "human-team"),
    "agent": ("agent", "agent-team"),
    "hybrid": ("human+agent", "hybrid-team"),
}
VIEWS = ("human", "agent", "human+agent", "human-team", "agent-team", "hybrid-team")
RULE = "reward-desc,elapsed-asc,submission-asc@1"
COST_RULE = "reward-desc,cost-asc,elapsed-asc@2"  # RFC 002 §4: agent and human + agent views
COST_VIEWS = ("agent", "hybrid", "agent-team", "human+agent", "hybrid-team")

_cache: dict[str, tuple[float, object]] = {}
_lock = threading.Lock()


class CompetitionError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _cached(key: str, load, ttl: float = CACHE_SEC):
    with _lock:
        hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    value = load()
    with _lock:
        _cache[key] = (time.monotonic() + ttl, value)
    return value


def _forget(*keys: str) -> None:
    with _lock:
        for key in keys:
            _cache.pop(key, None)


def clear_cache() -> None:
    with _lock:
        _cache.clear()


# ---- weeks ----------------------------------------------------------------------------------------

def week_id(at: float | None = None) -> str:
    year, week, _day = datetime.fromtimestamp(now() if at is None else at, timezone.utc).isocalendar()
    return f"week-{year}-W{week:02d}"


def week_window(at: float | None = None) -> tuple[float, float]:
    day = datetime.fromtimestamp(now() if at is None else at, timezone.utc)
    monday = (day - timedelta(days=day.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return monday.timestamp(), monday.timestamp() + WEEK


def weekly_task_count() -> int:
    try:
        return max(1, min(5, int(os.environ.get("GYMHUB_WEEKLY_TASKS", "2"))))
    except ValueError:
        return 2


def weekly_team_task_count() -> int:
    """Team tasks each week next to the solo ones (RFC 002 §6 "weekly team challenge"); 0 turns them off."""
    try:
        return max(0, min(2, int(os.environ.get("GYMHUB_WEEKLY_TEAM_TASKS", "1"))))
    except ValueError:
        return 1


def _task_entry(store: Store, gym: str, slug: str) -> dict | None:
    pointer = store.get("env_tasks", f"{gym}__{slug}")
    version = store.get("task_versions", pointer["version"]) if pointer else None
    if not version:
        return None
    entry = {"gym": gym, "slug": slug, "title": version.get("title") or slug, "difficulty": version.get("difficulty", ""),
             "minutes": version.get("minutes"), "task_version_id": version["id"]}
    if (version.get("team") or {}).get("parts"):
        entry["team"] = {"parts": len(version["team"]["parts"]), "suggested": (version["team"].get("suggested_team") or [])[:2]}
    return entry


def _rotate(listed: list[dict], at: float, count: int) -> list[dict]:
    if not listed or count <= 0:
        return []
    count = min(count, len(listed))
    start = (int(week_window(at)[0] // WEEK) * count) % len(listed)
    return [listed[(start + n) % len(listed)] for n in range(count)]


def pick_tasks(store: Store, at: float, count: int) -> list[dict]:
    """The week's tasks: the published solo tasks in a fixed order, `count` at a time, moving on each
    week, then `weekly_team_task_count()` team tasks rotating the same way (people, agents and mixed
    teams play those; RFC 002)."""
    listed = sorted((doc for _id, doc in store.recent("env_tasks", "order", 500)),
                    key=lambda doc: (doc.get("gym", ""), doc.get("order", 0), doc.get("slug", "")))
    solo = [doc for doc in listed if not doc.get("team")]
    team = [doc for doc in listed if doc.get("team")]
    chosen = _rotate(solo, at, count) + _rotate(team, at, weekly_team_task_count())
    return [entry for doc in chosen if (entry := _task_entry(store, doc["gym"], doc["slug"]))]


def _competition_doc(competition_id: str, title: str, tasks: list[dict], starts_at: float, ends_at: float,
                     attempt_limit: int = 0, source: str = "rotation", budget: dict | None = None) -> dict:
    from gymhub.envtasks import budget as budgets

    doc = contracts.Competition(
        competition_id=competition_id, title=title, task_versions=[t["task_version_id"] for t in tasks],
        starts_at=starts_at, ends_at=ends_at, eligibility={"views": list(VIEWS), "invite_only": False},
        attempt_limit=attempt_limit, ranking_rule=RULE,
    ).to_dict()
    doc.update(tasks=tasks, kind="weekly", source=source, created_at=now(), budget=budgets.normalize(budget))
    return doc


def ensure_week(store: Store, at: float | None = None) -> dict | None:
    """This week's competition, made from the rotation the first time anyone asks. None when no task
    is published."""
    at = now() if at is None else at
    competition_id = week_id(at)
    existing = store.get("competitions", competition_id)
    if existing:
        return existing
    tasks = pick_tasks(store, at, weekly_task_count())
    if not tasks:
        return None
    starts_at, ends_at = week_window(at)
    _year, week, _ = datetime.fromtimestamp(at, timezone.utc).isocalendar()
    doc = _competition_doc(competition_id, f"Weekly challenge, week {week}", tasks, starts_at, ends_at)
    # Two instances may race on a new week: the first write stands.
    return store.transact("competitions", competition_id, lambda current: current or doc)


def current(store: Store) -> dict | None:
    competition_id = week_id()

    def load():
        week = ensure_week(store)
        try:  # last week's final check, once, by whichever instance gets here first after it closed
            previous = store.get("competitions", week_id(now() - WEEK))
            if previous:
                close_week(store, previous)
        except Exception:  # noqa: BLE001 - the page serves either way; the admin button is still there
            import logging

            logging.getLogger("gymhub.envtasks").exception("could not start last week's final check")
        return week

    return _cached(f"competition:{competition_id}", load)


# ---- closing a week: the final check -------------------------------------------------------------------

FINAL_TOP = 10  # entrants whose best attempts are checked again when a week closes
CLOSE_GRACE_SEC = 15 * 60  # verifications of last-minute submissions finish first


def close_week(store: Store, competition: dict, at: float | None = None) -> list[str]:
    """Once a week is over (plus a grace for verifications in flight), re-run the hidden tests on the top
    FINAL_TOP entrants' best attempts (`reverify`, threat T3), once. Returns the jobs queued."""
    at = now() if at is None else at
    if at < float(competition.get("ends_at") or 0) + CLOSE_GRACE_SEC:
        return []
    competition_id = competition["competition_id"]
    claimed = []

    def mark(doc: dict | None) -> dict:
        claimed.clear()
        doc = dict(doc or competition)
        if not doc.get("final_check_at"):
            doc["final_check_at"] = at
            claimed.append(True)
        return doc

    store.transact("competitions", competition_id, mark)
    if not claimed:
        return []
    _forget(f"competition:{competition_id}")
    return reverify(store, {**competition, "final_check_at": at}, FINAL_TOP, by="week close")


def scored_recheck(note: dict | None) -> bool:
    """Older weeks can contain inconclusive notes. Only a trusted score is a final decision."""
    return (isinstance(note, dict) and note.get("trusted") is True and note.get("status") in ("passed", "failed")
            and contracts.valid_reward(note.get("reward")))


def final_status(store: Store, competition: dict) -> dict:
    """How far the closed week's final check is: the top attempts checked again, of how many."""
    closed = float(competition.get("ends_at") or 0) <= now()
    order = [t["task_version_id"] for t in competition.get("tasks") or []]
    doc = _cached(f"standings:{competition['competition_id']}", lambda: store.get("standings", competition["competition_id"])) or {}
    attempts = [a for _eid, row in _ranked(doc, order)[:FINAL_TOP] for a in row["tasks"].values()]
    checked = sum(1 for a in attempts if scored_recheck(a.get("reverify")))
    started = bool(competition.get("final_check_at"))
    return {"closed": closed, "started": started, "checked": checked, "of": len(attempts),
            "final": closed and started and checked == len(attempts)}


def get(store: Store, competition_id: str) -> dict | None:
    return _cached(f"competition:{competition_id}", lambda: store.get("competitions", competition_id))


def recent(store: Store, limit: int = 12) -> list[dict]:
    def load():
        rows = [doc for _id, doc in store.recent("competitions", "starts_at", limit)]
        return [{key: doc.get(key) for key in ("competition_id", "title", "starts_at", "ends_at")} for doc in rows]

    return _cached("competitions:recent", load, ttl=60)


def set_week(store: Store, competition_id: str, tasks: list[tuple[str, str]], title: str = "",
             attempt_limit: int = 0, budget: dict | None = None) -> dict:
    """An admin chooses a week's tasks (before or during it). Standings already recorded stay."""
    if not competition_id.startswith("week-"):
        raise CompetitionError(400, "A weekly challenge id looks like week-2026-W50")
    try:
        year, week = competition_id.removeprefix("week-").split("-W")
        monday = datetime.fromisocalendar(int(year), int(week), 1).replace(tzinfo=timezone.utc)
    except ValueError:
        raise CompetitionError(400, "A weekly challenge id looks like week-2026-W50") from None
    entries = []
    for gym, slug in tasks:
        entry = _task_entry(store, gym, slug)
        if not entry:
            raise CompetitionError(404, f"No published task {gym}/{slug}")
        entries.append(entry)
    if not entries:
        raise CompetitionError(400, "Pick at least one task")
    from gymhub.envtasks import budget as budgets

    try:
        budgets.normalize(budget)
    except budgets.BudgetError as exc:
        raise CompetitionError(400, str(exc)) from None
    doc = _competition_doc(competition_id, title or f"Weekly challenge, week {int(week)}", entries,
                           monday.timestamp(), monday.timestamp() + WEEK, max(0, int(attempt_limit)), source="admin",
                           budget=budget)
    store.set("competitions", competition_id, doc)
    _forget(f"competition:{competition_id}", "competitions:recent")
    return doc


# ---- taking part ----------------------------------------------------------------------------------

def is_open(competition: dict, at: float | None = None) -> bool:
    at = now() if at is None else at
    return competition["starts_at"] <= at < competition["ends_at"]


def attempt_policy(competition: dict) -> dict:
    """Public weekly terms for the picker. Only changes affecting play invalidate the selection."""
    from gymhub.envtasks import agentboard, budget

    policy = {key: competition.get(key) for key in ("competition_id", "starts_at", "ends_at", "ranking_rule", "attempt_limit")}
    policy.update(agent_attempt_limit=agentboard.attempt_limit(competition), budget=budget.normalize(competition.get("budget")))
    tasks = sorted((t["gym"], t["slug"], t["task_version_id"]) for t in competition["tasks"])
    encoded = json.dumps([policy, tasks], sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {**policy, "id": hashlib.sha256(encoded.encode()).hexdigest()}


def attempts(store: Store, uid: str, competition_id: str) -> list[dict]:
    """The caller's sessions in a competition (equality filters only: no composite index needed)."""
    return [doc for _id, doc in store.where_all("sessions", {"uid": uid, "competition_id": competition_id})]


def team_attempts(store: Store, entrant_id: str, competition_id: str) -> list[dict]:
    """An entrant's sessions in a competition, whoever started them."""
    return [doc for _id, doc in store.where_all("sessions", {"entrant_id": entrant_id, "competition_id": competition_id})]


def start(store: Store, uid: str, name: str, competition: dict, gym: str, slug: str, **session_kwargs) -> dict:
    """A competition session on the task version the week pinned, its clock capped at the week's end."""
    from gymhub.envtasks import service, states

    if not is_open(competition):
        raise CompetitionError(409, "This challenge is not open")
    entry = next((t for t in competition.get("tasks") or [] if t["gym"] == gym and t["slug"] == slug), None)
    if not entry:
        raise CompetitionError(404, "That task is not part of this challenge")
    version = store.get("task_versions", entry["task_version_id"])
    if not version:
        raise CompetitionError(404, "That task version is no longer published")
    if ((version.get("team") or {}).get("parts")) and len((session_kwargs.get("entrant") or {}).get("members") or []) < 2:
        # The weekly team challenge needs a reviewer, and nobody reviews their own merge (RFC 002 §10).
        raise CompetitionError(409, "This is a team task: play it as a team of two or more, people or agents "
                                    "(one of them reviews). Add agents to a team on the Teams page.")
    limit = int(competition.get("attempt_limit") or 0)
    if limit:  # per entrant: a team's attempts count together, whoever started them
        entrant = session_kwargs.get("entrant") or {}
        entrant_id = entrant.get("entrant_id") or f"solo_{uid}"
        used = [doc for doc in team_attempts(store, entrant_id, competition["competition_id"])
                if doc.get("task_version_id") == version["id"] and doc.get("submission_id")]
        if len(used) >= limit:
            raise CompetitionError(429, f"You have used all {limit} attempts at this task this week")
    from gymhub.envtasks import agentboard  # a team with an agent: attempt cap, one entry per agent setup

    agentboard.check_start(store, uid, competition, version, session_kwargs.get("entrant") or {"entrant_id": f"solo_{uid}"})
    session = service.create_session(store, uid, name, version, mode="competition",
                                     competition_id=competition["competition_id"], attempt_budget=competition.get("budget"),
                                     **session_kwargs)
    if session.get("deadline", 0) > competition["ends_at"] and session.get("state") in states.ACTIVE:
        session["deadline"] = competition["ends_at"]
        store.set("sessions", session["session_id"], {"deadline": competition["ends_at"]}, merge=True)
    return session


# ---- standings ------------------------------------------------------------------------------------

def public_roster(snapshot: dict) -> dict:
    """Name, view and member counts of a frozen roster, with no uids or emails."""
    try:
        from gymhub.envtasks import rosters  # the rosters work (agent API) provides the canonical one

        return rosters.public_roster(snapshot)
    except (ImportError, AttributeError):
        pass
    members = snapshot.get("members") or []
    humans = [m for m in members if m.get("kind") == "human"]
    agents = [m for m in members if m.get("kind") == "agent"]
    return {"name": snapshot.get("name") or "", "view": snapshot.get("view") or contracts.roster_view(len(humans), len(agents)),
            "humans": len(humans), "agents": len(agents),
            "agents_detail": [{"name": m.get("name", ""), "model": m.get("model", ""), "harness": m.get("harness", "")} for m in agents]}


def work_split(metrics: dict | None, entrant: dict) -> dict | None:
    """Who did a team attempt's work: merges landed and reviews done by the roster's people and by its
    agents (the task's scripted teammate counts for neither). None for attempts without a merge queue."""
    members = (metrics or {}).get("members")
    if not isinstance(members, dict):
        return None
    kinds = {m.get("id"): m.get("kind") for m in entrant.get("members") or []}
    work = {"merged_by_humans": 0, "merged_by_agents": 0, "reviews_by_humans": 0, "reviews_by_agents": 0}
    for member, numbers in members.items():
        kind = {"human": "humans", "agent": "agents"}.get(kinds.get(member, ""))
        if kind:
            work[f"merged_by_{kind}"] += int(numbers.get("merged") or 0)
            work[f"reviews_by_{kind}"] += int(numbers.get("reviews") or 0)
    # RFC 003: how much of people's attention the agents used, and how much landed without a person
    for key in ("asks_to_people", "fast_lane", "lane_reviewed"):
        work[key] = int(metrics.get(key) or 0)
    return work


BRACKETS = ("human", "agent", "hybrid")


def _bracket_of(view: str) -> str:
    return next((b for b in BRACKETS if view in VIEW_GROUPS[b]), "")


def brackets(rows: list[dict], order: list[str]) -> dict:
    """Humans alone, agents alone and humans with agents on each task (RFC 001 §5 "augmentation uplift",
    RFC 002 §6 brackets): the best ranked attempt of each, and how far together is ahead of (or behind)
    the better of the other two. Over-budget rows don't count."""
    tasks = []
    for index, version_id in enumerate(order):
        best = {}
        for row in rows:
            attempt = row["tasks"][index] if index < len(row["tasks"]) else None
            bracket = _bracket_of(row["view"])
            if attempt is None or not bracket or row["over_budget"]:
                continue
            key = (-attempt["reward"], attempt["elapsed_ms"])
            if bracket not in best or key < best[bracket][0]:
                best[bracket] = (key, {"name": row["name"], "reward": attempt["reward"], "elapsed_ms": attempt["elapsed_ms"],
                                       "humans": row["humans"], "agents": row["agents"]})
        entry = {"task_version_id": version_id, **{b: best[b][1] if b in best else None for b in BRACKETS}}
        hybrid = entry["hybrid"]
        entry["uplift"] = {"over_humans": round(hybrid["reward"] - entry["human"]["reward"], 4) if hybrid and entry["human"] else None,
                           "over_agents": round(hybrid["reward"] - entry["agent"]["reward"], 4) if hybrid and entry["agent"] else None}
        tasks.append(entry)
    counts = {b: sum(1 for row in rows if _bracket_of(row["view"]) == b) for b in BRACKETS}
    return {"tasks": tasks, "entrants": counts}


def _better(new: dict, old: dict | None) -> bool:
    if old is None:
        return True
    if new["reward"] != old["reward"]:
        return new["reward"] > old["reward"]
    return new["elapsed_ms"] < old["elapsed_ms"]


def record(store: Store, result: dict, session: dict) -> bool:
    """Fold a finished result into its competition's standings. True when it changed them."""
    competition_id = session.get("competition_id") or ""
    if not competition_id:
        return False
    try:
        if not contracts.Result.from_dict(result).rankable():
            return False
    except contracts.BadDocument:
        return False
    entrant = session.get("entrant") or {}
    entrant_id = entrant.get("entrant_id") or f"solo_{session.get('uid')}"
    attempt = {"reward": float(result["reward"]), "elapsed_ms": int(result.get("elapsed_ms") or 0),
               "submitted_at": float(result.get("submitted_at") or result.get("finished_at") or now()),
               "submission_id": result["submission_id"], "agent_cost_usd": result.get("agent_cost_usd"),
               "cost_usd": (result.get("usage") or {}).get("cost_usd"), "over": list((result.get("usage") or {}).get("over") or []),
               "where": session.get("where") or "local"}
    work = work_split(result.get("team_metrics"), entrant)
    if work:
        attempt["work"] = work
    task = session["task_version_id"]
    changed = []

    def fold(doc: dict | None) -> dict:
        doc = dict(doc or {"competition_id": competition_id, "rule": RULE, "entries": {}})
        entries = dict(doc.get("entries") or {})
        row = dict(entries.get(entrant_id) or {**public_roster(entrant), "owner_uid": entrant.get("owner_uid") or session.get("uid", ""), "tasks": {}})
        tasks = dict(row.get("tasks") or {})
        changed.clear()
        previous = tasks.get(task)
        # A retry carries the original reward, even after a trusted recheck lowered it.
        # Preserve decisions for displaced winners in this same transaction.
        history = doc.get("past_rechecks") or {}
        if (previous and previous["submission_id"] == attempt["submission_id"]
                or attempt["submission_id"] in history or not _better(attempt, previous)):
            return doc
        if previous and scored_recheck(previous.get("reverify")):
            doc["past_rechecks"] = {**history, previous["submission_id"]: previous["reverify"]}
        tasks[task] = attempt
        changed.append(True)
        row["tasks"] = tasks
        entries[entrant_id] = row
        doc["entries"] = entries
        doc["updated_at"] = now()
        return doc

    store.transact("standings", competition_id, fold)
    _forget(f"standings:{competition_id}")
    return bool(changed)


def _ranked(doc: dict, order: list[str]) -> list[tuple[str, dict]]:
    """(entrant_id, row) best first, by the same rule as `standings`."""
    ranked = []
    for entrant_id, row in (doc.get("entries") or {}).items():
        tasks = {tv: a for tv, a in (row.get("tasks") or {}).items() if tv in order}
        if tasks and not any(a.get("over") for a in tasks.values()):
            key = (-sum(a["reward"] for a in tasks.values()), sum(a["elapsed_ms"] for a in tasks.values()),
                   max(a["submitted_at"] for a in tasks.values()))
            ranked.append((key, entrant_id, {**row, "tasks": tasks}))
    ranked.sort(key=lambda item: item[0])
    return [(entrant_id, row) for _key, entrant_id, row in ranked]


class _AlreadyQueued(Exception):
    """Abort the create-only transaction without rewriting an existing job."""


def reverify(store: Store, competition: dict, top: int = 10, by: str = "") -> list[str]:
    """Threat T3 (docs/design/stateful-tasks/security-review.md): run the hidden tests again on the best
    attempts of the top `top` entrants. The task harnesses draw fresh random cases each run, so a
    solution that only fitted one draw (or a lucky verifier) shows. The standings keep the lower of the
    two rewards. Returns the job ids queued (an attempt already checked or queued is skipped)."""
    from gymhub.envtasks import service

    competition_id = competition["competition_id"]
    order = [t["task_version_id"] for t in competition.get("tasks") or []]
    doc = store.get("standings", competition_id) or {}
    queued = []
    for _entrant_id, row in _ranked(doc, order)[:max(1, min(int(top), 100))]:
        for version_id, attempt in row["tasks"].items():
            if scored_recheck(attempt.get("reverify")):
                continue
            submission = store.get("submissions", attempt["submission_id"])
            if not submission:
                continue
            job_id = "rev_" + attempt["submission_id"].removeprefix("sub_")
            if store.get("jobs", job_id) is not None:
                continue
            version = store.get("task_versions", version_id) or {}
            job = {
                "action": service.ACTION, "gym": version.get("gym_id") or submission.get("gym", ""),
                "slug": version.get("task_id") or submission.get("slug", ""), "lang": "", "uid": submission.get("uid", ""),
                "created_by": by, "status": "queued", "created_at": now(), "env": True,
                "requires": routing.env_requires({"gpu": False, "tools": [], "task_host": True}, version.get("requires")),
                "reverify": True,
                "competition_id": competition_id, "session_id": submission.get("session_id", ""),
                "submission_id": attempt["submission_id"], "snapshot": submission.get("snapshot", ""),
                "snapshot_key": submission.get("snapshot_ref", ""), "task_digest": version.get("digest", ""),
            }
            # The fast read above can race another enqueue or a worker taking the lease.
            def enqueue(current):
                if current is not None:
                    raise _AlreadyQueued
                return job

            try:
                store.transact("jobs", job_id, enqueue)
            except _AlreadyQueued:
                continue
            queued.append(job_id)
    if queued:
        from gymhub.envtasks import remote

        remote.wake_hosts(store)
    return queued


def apply_reverify(store: Store, competition_id: str, submission_id: str, check: dict) -> bool:
    """Record a re-verification on the attempt it checked. A trusted, scored check lower than the
    attempt's reward replaces it (the original stays in `reverify.original`). True when the score dropped."""
    if not competition_id or not submission_id or not scored_recheck(check):
        return False
    # A new winner can land after enqueue but before this callback. Keep the prior decision
    # without changing the new winner. Never rely on an original reward supplied by a worker.
    original = store.get("results", submission_id) or {}
    changed = []
    finished = now()

    def fold(doc: dict | None) -> dict:
        changed.clear()
        doc = dict(doc or {"competition_id": competition_id, "rule": RULE, "entries": {}})
        history = doc.get("past_rechecks") or {}
        if submission_id in history:
            return doc
        note = {k: check.get(k) for k in ("status", "reward", "trusted", "finished_at")}
        entries = dict(doc.get("entries") or {})
        for entrant_id, row in entries.items():
            tasks = dict(row.get("tasks") or {})
            for version_id, attempt in tasks.items():
                if attempt.get("submission_id") != submission_id:
                    continue
                if scored_recheck(attempt.get("reverify")):
                    return doc
                attempt = dict(attempt)
                if check["reward"] < attempt["reward"]:
                    note["original"] = attempt["reward"]
                    attempt["reward"] = float(check["reward"])
                    changed.append(True)
                attempt["reverify"] = note
                tasks[version_id] = attempt
                entries[entrant_id] = {**row, "tasks": tasks}
                return {**doc, "entries": entries, "updated_at": finished}
        if (original.get("competition_id") == competition_id and original.get("submission_id") == submission_id
                and original.get("tier") == "trusted_worker" and original.get("status") in ("passed", "failed")
                and contracts.valid_reward(original.get("reward"))):
            if check["reward"] < original["reward"]:
                note["original"] = original["reward"]
            return {**doc, "past_rechecks": {**history, submission_id: note}, "updated_at": finished}
        return doc

    store.transact("standings", competition_id, fold)
    _forget(f"standings:{competition_id}")
    return bool(changed)


def _view_filter(view: str) -> tuple[str, ...] | None:
    if not view or view == "all":
        return None
    if view in VIEW_GROUPS:
        return VIEW_GROUPS[view]
    if view in VIEWS:
        return (view,)
    raise CompetitionError(400, f"view must be all, human, agent, hybrid or one of {', '.join(VIEWS)}")


def standings(store: Store, competition: dict, view: str = "", uid: str = "", limit: int = 100) -> dict:
    """Ranked rows for a competition, optionally one view group. No uids leave this function: the
    caller's own rows are marked `mine`."""
    views = _view_filter(view)
    competition_id = competition["competition_id"]
    doc = _cached(f"standings:{competition_id}", lambda: store.get("standings", competition_id)) or {}
    order = [t["task_version_id"] for t in competition.get("tasks") or []]
    rows = []
    for _entrant_id, row in (doc.get("entries") or {}).items():
        tasks = {tv: attempt for tv, attempt in (row.get("tasks") or {}).items() if tv in order}
        if not tasks:
            continue
        costs = [a.get("agent_cost_usd") for a in tasks.values()]
        # Older attempts (before budgets) have no cost_usd: their declared spend, else unknown.
        totals = [a["cost_usd"] if "cost_usd" in a else a.get("agent_cost_usd") if row.get("agents") else (a.get("agent_cost_usd") or 0.0)
                  for a in tasks.values()]
        over = sorted({key for a in tasks.values() for key in a.get("over") or []})
        reward = round(sum(a["reward"] for a in tasks.values()), 6)
        cost = None if any(c is None for c in totals) else round(sum(totals), 4)
        rows.append({
            "name": row.get("name") or "", "view": row.get("view") or "", "humans": row.get("humans", 0),
            "agents": row.get("agents", 0), "agents_detail": row.get("agents_detail") or [],
            "reward": round(sum(a["reward"] for a in tasks.values()), 6),
            "solved": sum(1 for a in tasks.values() if a["reward"] >= 1),
            "elapsed_ms": sum(a["elapsed_ms"] for a in tasks.values()),
            "last_best_at": max(a["submitted_at"] for a in tasks.values()),
            "agent_cost_usd": None if any(c is None for c in costs) else round(sum(costs), 4),
            "cost_usd": cost, "value": round(reward / cost, 2) if cost else None, "over_budget": over,
            "tasks": [{"reward": tasks[tv]["reward"], "elapsed_ms": tasks[tv]["elapsed_ms"],
                       **({"checked": True, "lowered": "original" in tasks[tv]["reverify"]} if scored_recheck(tasks[tv].get("reverify")) else {})}
                      if tv in tasks else None for tv in order],
            "mine": bool(uid) and row.get("owner_uid") == uid,
            "trust": _trust(tasks.values()) if row.get("agents") else "",
            **_work(tasks.values()),
        })
    groups = brackets(rows, order)
    rows = [row for row in rows if not views or row["view"] in views]
    # Over budget: shown, not ranked (after everyone ranked). Cost views rank cheaper first on a tie in
    # reward, unknown cost last.
    by_cost = view in COST_VIEWS
    rule = COST_RULE if by_cost else RULE
    if by_cost:
        rows.sort(key=lambda r: (bool(r["over_budget"]), -r["reward"], r["cost_usd"] is None, r["cost_usd"] or 0,
                                 r["elapsed_ms"], r["last_best_at"]))
    else:
        rows.sort(key=lambda r: (bool(r["over_budget"]), -r["reward"], r["elapsed_ms"], r["last_best_at"]))
    rank = 0
    for row in rows:
        if row["over_budget"]:
            row["rank"] = None
        else:
            rank += 1
            row["rank"] = rank
    shown = rows[:limit] + [row for row in rows[limit:] if row["mine"]]
    return {"competition_id": competition_id, "rule": rule, "view": view or "all", "total": len(rows), "rows": shown,
            "budget": competition.get("budget") or None, "brackets": groups}


def _trust(attempts) -> str:
    """observed: every best attempt ran in a hosted workspace (GymHub saw the steps); declared: on the
    entrant's own machine (who did the work is their word; the score is still ours); mixed. Attempts from
    before this was recorded count as declared."""
    hosted = [a.get("where") == "remote" for a in attempts]
    return "observed" if all(hosted) else "declared" if not any(hosted) else "mixed"


def _work(attempts) -> dict:
    """A row's work split, summed over its best attempts at team tasks; nothing for rows without one."""
    splits = [a["work"] for a in attempts if a.get("work")]
    if not splits:
        return {}
    return {"work": {key: sum(s.get(key, 0) for s in splits) for key in set().union(*splits)}}


SEASON_WEEKS = 8


def season(store: Store, view: str = "", uid: str = "", weeks: int = SEASON_WEEKS, limit: int = 100) -> dict:
    """The season: the last `weeks` weekly challenges added up per entrant (one standings read per week,
    each cached like the weekly board). Points are the sum of each week's task rewards (a week's best per
    task, as on its board); then tasks solved, then weeks entered. Results shown but not ranked on a weekly
    board (over its budget) add nothing. Entrants keep their latest name and view; no uids leave."""
    views = _view_filter(view)
    weeks = max(1, min(int(weeks or SEASON_WEEKS), 12))  # recent() keeps the last 12
    listed = [week for week in recent(store, max(12, weeks)) if (week.get("starts_at") or 0) <= now()][:weeks]
    totals: dict[str, dict] = {}
    for week in listed:
        competition = get(store, week["competition_id"]) or {}
        order = [t["task_version_id"] for t in competition.get("tasks") or []]
        doc = _cached(f"standings:{week['competition_id']}", lambda cid=week["competition_id"]: store.get("standings", cid)) or {}
        for entrant_id, row in (doc.get("entries") or {}).items():
            if views and row.get("view") not in views:
                continue
            tasks = [a for tv, a in (row.get("tasks") or {}).items() if tv in order]
            if not tasks or any(a.get("over") for a in tasks):
                continue
            total = totals.setdefault(entrant_id, {"points": 0.0, "solved": 0, "weeks": 0, "elapsed_ms": 0, "latest": -1.0})
            total["points"] += sum(a["reward"] for a in tasks)
            total["solved"] += sum(1 for a in tasks if a["reward"] >= 1)
            total["elapsed_ms"] += sum(a.get("elapsed_ms") or 0 for a in tasks)
            total["weeks"] += 1
            if week["starts_at"] > total["latest"]:
                total.update(latest=week["starts_at"], name=row.get("name") or "", view=row.get("view") or "",
                             humans=row.get("humans", 0), agents=row.get("agents", 0),
                             agents_detail=row.get("agents_detail") or [], mine=bool(uid) and row.get("owner_uid") == uid)
    rows = sorted(totals.values(), key=lambda r: (-r["points"], -r["solved"], -r["weeks"], r["elapsed_ms"]))
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
        row["points"] = round(row["points"], 4)
        del row["latest"]
    shown = rows[:limit] + [row for row in rows[limit:] if row["mine"]]
    return {"view": view or "all", "weeks": [{"competition_id": w["competition_id"], "title": w["title"]} for w in listed],
            "total": len(rows), "rows": shown, "rule": "points-desc,solved-desc,weeks-desc,elapsed-asc"}
