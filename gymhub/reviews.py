"""Spaced review: key exercises come back 1, 7 and 30 days later to be solved again from scratch.

Only a few exercises of each track come back: its boss, then the hardest and latest ones solved so far
(PER_TRACK), and every exercise whose review the learner has already started. Solving a new exercise that
practices the same concept, once a review is due, counts as that review. Both follow from the solves and
the catalog when the queue is read, so nothing extra is stored.

    reviews/{uid}__{gym}__{slug}   uid, gym, slug, stage (reviews done), due_at, last_reviewed

The first review is due a day after the exercise was first solved (taken from progress, so solves
made from a terminal count too). A passing "re-solve from scratch" submission (a test job with
options.review) advances the stage; after the last interval the exercise leaves the queue.
"""

import calendar
import time
from datetime import datetime

from gymhub import flashweek
from gymhub.store import new_id

INTERVALS_DAYS = [1, 7, 30]
DAY = 86400
PER_TRACK = 2
DIFFICULTY = {"easy": 0, "medium": 1, "hard": 2}
UNSPECIFIC = {"mixed practice", "review"}  # labels that name no skill


def _solved_at(entry: dict) -> float | None:
    stamps = []
    for lang in (entry.get("langs") or {}).values():
        text = lang.get("first_solved")
        if not text:
            continue
        try:
            stamps.append(calendar.timegm(datetime.fromisoformat(str(text)[:19]).timetuple()))
        except ValueError:
            continue
    return min(stamps) if stamps else None


def flash_week(entry, record, now):
    return flashweek.status(record, _solved_at(entry) or record.get("independent_at"), now)


def _concepts(problem: dict) -> set[str]:
    return {str(c).strip().lower() for c in problem.get("concepts") or []} - UNSPECIFIC


def _started(state: dict) -> bool:
    return bool(state.get("independent_at") or state.get("last_reviewed"))


def _selected(gym: dict, solved: dict[str, dict], states: dict[str, dict]) -> set[str]:
    """The solved exercises that come back. Without tracks there are no chapters to choose from: all of them."""
    bosses = {track.get("boss") for track in gym.get("tracks") or []} - {None}
    keep, tracks = {slug for slug in solved if _started(states[slug])}, {}
    for slug, problem in solved.items():
        if problem.get("track"):
            tracks.setdefault(problem["track"], []).append(slug)
        else:
            keep.add(slug)
    for slugs in tracks.values():
        slugs.sort(key=lambda s: (s in bosses, _started(states[s]), DIFFICULTY.get(solved[s].get("difficulty"), 1),
                                  solved[s].get("order") or 0), reverse=True)
        keep.update(slugs[:PER_TRACK])
    return keep


def _practiced_since(stage: int, due_at: float, solves: list[float]) -> tuple[int, float]:
    """Move past the reviews that later solves of related exercises stand for. `solves` is sorted."""
    for at in solves:
        if stage < len(INTERVALS_DAYS) and at >= due_at:
            stage += 1
            due_at = at + INTERVALS_DAYS[stage] * DAY if stage < len(INTERVALS_DAYS) else at
    return stage, due_at


def queue(store, uid: str, gyms: list[dict], now: float | None = None, limit: int = 6) -> dict:
    """gyms: [{"id", "title", "progress", "problem_list", "tracks"}] as the Home API builds them.
    Returns {"due": [...oldest first], "upcoming": n, "next_due_at": ts}."""
    now = now or time.time()
    states = {f"{doc.get('gym')}__{doc.get('slug')}": doc for _id, doc in store.where("reviews", "uid", uid)}
    due, upcoming, next_due = [], 0, None
    week = None
    for gym in gyms:
        entries = (gym.get("progress") or {}).get("exercises", {})
        solved, solved_at, own = {}, {}, {}
        for problem in gym.get("problem_list") or []:
            slug = problem.get("slug")
            if problem.get("warmup") or (problem.get("kind") or "code") != "code":
                continue
            state = states.get(f"{gym['id']}__{slug}") or {}
            at = _solved_at(entries.get(slug, {})) or state.get("independent_at")
            if at is None:
                continue
            solved[slug], solved_at[slug], own[slug] = problem, at, state
            if flashweek.matches(gym["id"], slug):
                week = flashweek.status(state, at, now)
        keep = _selected(gym, solved, own)
        for slug, problem in solved.items():
            state, concepts = own[slug], _concepts(problem)
            stage = int(state.get("stage", 0))
            if slug not in keep or stage >= len(INTERVALS_DAYS):
                continue
            due_at = state.get("due_at") or solved_at[slug] + INTERVALS_DAYS[0] * DAY
            if concepts and (state.get("mastered_at") or not state.get("independent_at")):  # a mastery check stays open
                stage, due_at = _practiced_since(stage, due_at, sorted(
                    solved_at[other] for other in solved if other != slug and concepts & _concepts(solved[other])))
                if stage >= len(INTERVALS_DAYS):
                    continue
            if due_at <= now:
                due.append({"mastery_check": ready(state, now), "gym": gym["id"], "gym_title": gym.get("title", gym["id"]), "slug": slug,
                            "title": problem.get("title", slug), "difficulty": problem.get("difficulty"),
                            "stage": stage, "of": len(INTERVALS_DAYS), "due_at": due_at, "solved_at": solved_at[slug]})
            else:
                upcoming += 1
                next_due = due_at if next_due is None else min(next_due, due_at)
    due.sort(key=lambda item: item["due_at"])
    return {"due": due[:limit], "due_count": len(due), "upcoming": upcoming, "next_due_at": next_due,
            **({"flash_week": week} if week else {})}


def advance(store, uid: str, gym: str, slug: str, now: float | None = None) -> dict:
    """A review passed: schedule the next one, or finish."""
    now = now or time.time()
    key = f"{uid}__{gym}__{slug}"
    state = store.get("reviews", key) or {}
    stage = int(state.get("stage", 0)) + 1
    due_at = now + INTERVALS_DAYS[stage] * DAY if stage < len(INTERVALS_DAYS) else None
    doc = {**state, "uid": uid, "gym": gym, "slug": slug, "stage": stage, "due_at": due_at, "last_reviewed": now}
    store.set("reviews", key, doc)
    return doc


# Only explicit, starter-only checks earn independent credit. Legacy reviews and
# ordinary submissions keep their existing completion and scheduling semantics.
def ready(state: dict, at: float) -> bool:
    return bool(state.get("independent_at") and not state.get("mastered_at") and at >= state["independent_at"] + DAY)


def summary(state: dict | None) -> dict:
    if not state or not state.get("independent_at"):
        return {}
    return {"independent_at": state["independent_at"], "mastered_at": state.get("mastered_at"),
            "challenge": state.get("challenge"), "ready": ready(state, time.time()),
            "due_at": state.get("due_at")}


def related(problem: dict, problems: list[dict]) -> dict:
    """Prefer a nearby coding problem of the same difficulty in the same track."""
    peers = [p for p in problems if p.get("track") == problem.get("track") and problem.get("track")
             and p.get("slug") != problem["slug"] and not p.get("warmup") and (p.get("kind") or "code") == "code"
             and set(p.get("langs") or []) & set(problem.get("langs") or [])]
    return min(peers, default=problem, key=lambda p: (p.get("difficulty") != problem.get("difficulty"),
               abs((p.get("order") or 0) - (problem.get("order") or 0)), p["slug"]))


def begin(store, uid: str, gym: str, problem: dict, origin: str, mastery: bool, resume: str = "", *, flash_week: bool = False) -> str:
    slug = problem["slug"]
    binding = {"origin": origin, "mastery": mastery, "tests_hash": problem.get("tests_hash")}
    slot = "week_check" if flash_week else "check"
    if flash_week:
        binding["flash_week"] = True
    new = new_id()

    def start(doc):
        if resume and (doc or {}).get(slot) == {"id": resume, **binding}:
            return doc
        return {**(doc or {}), "uid": uid, "gym": gym, "slug": slug, slot: {"id": new, **binding}}

    return store.transact("reviews", f"{uid}__{gym}__{slug}", start)[slot]["id"]


def active_check(store, uid, gym, slug, check_id):
    """Match the server-issued attempt, even when two kinds of review are open."""
    record = store.get("reviews", f"{uid}__{gym}__{slug}") or {}
    for slot in ("check", "week_check"):
        check = record.get(slot)
        if check and check["id"] == check_id:
            return check
    return None


def assisted(store, uid: str, gym: str, slug: str) -> None:
    """A learner may return to guidance at any time. Keep all earlier achievements."""
    key = f"{uid}__{gym}__{slug}"
    record = store.get("reviews", key) or {}
    for slot in ("check", "week_check"):
        if record.get(slot):
            store.claim("reviews", key, {slot: record[slot]}, {slot: None})


def finish_check(store, job: dict, at: float) -> dict:
    """Consume the check once, on a passing grade. Rapid retries never skip review intervals."""
    uid, gym, slug = job["uid"], job["gym"], job["slug"]
    key = f"{uid}__{gym}__{slug}"
    check = job["check"]

    def credit(doc):
        if not doc or doc.get("check") != check:
            return doc or {}
        result = {**doc, "check": None, "passed_check": job["id"]}
        if not doc.get("independent_at"):
            result.update(independent_at=at, stage=0, due_at=at + DAY)
        elif not check["mastery"] and doc.get("mastered_at"):
            schedule(result)
        return result

    def schedule(doc):
        if doc.get("due_at") and doc["due_at"] <= at:
            stage = min(len(INTERVALS_DAYS), int(doc.get("stage", 0)) + 1)
            doc.update(stage=stage, last_reviewed=at,
                       due_at=at + INTERVALS_DAYS[stage] * DAY if stage < len(INTERVALS_DAYS) else None)

    result = store.transact("reviews", key, credit)
    if result.get("passed_check") != job["id"]:
        return {}
    if check["mastery"]:
        def master(doc):
            if not doc or not ready(doc, at):
                return doc or {}
            result = {**doc, "mastered_at": at, "challenge": slug}
            schedule(result)
            return result

        result = store.transact("reviews", f"{uid}__{gym}__{check['origin']}", master)
    return summary(result)
