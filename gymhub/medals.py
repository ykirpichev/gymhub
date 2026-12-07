"""Medals and track badges: how good a solution is, not only whether it passes.

A gym opts in with "medals" in gym.json ({"silver": 0.67, "gold": 1.0}); an exercise may set its own in
problem.json. The ratio is the baseline's time over yours, both measured in the same bench run on the
same machine (gpu_gym prints both), so a medal means the same on any GPU:

    bronze   solved (passes the tests)
    silver   ratio >= silver   (e.g. at most 1.5x the baseline's time)
    gold     ratio >= gold     (as fast as the baseline, or faster)

    medals/{uid}__{gym}   uid, gym, by_slug: {slug: {medal, ratio, ms, baseline_ms, baseline, hardware, at, job,
                                                   runs: [{ratio, at, bet}] (the last 30 benches)}}

Bets: before a bench the learner may guess the ratio (job options.bet). The result shows the guess beside the
measurement, and calibration() turns the misses into one number: how well they predict performance.

Ladders: an exercise's "ladder" in problem.json cuts its lesson into rungs, each with a target ratio. The board
reveals a rung's text when the learner reaches it, so the theory arrives when the measurement asks for it.

Each exercise keeps the user's best ratio over all their machines. Medals are personal: a member's own
worker could report anything, which matters only to them. Anything public (leaderboards) keeps its own
trust rules (gymhub/leaderboard.py).

A track's badge is its "boss" exercise (gym.json tracks[].boss): solving it marks the whole track done,
so people who already know the material can test out.
"""

import math
import re

from gymhub.store import Store, now

ORDER = ("bronze", "silver", "gold")
DEFAULT = {"silver": 0.67, "gold": 1.0}

_MINE = re.compile(r"time\s+([0-9.]+) ms median")
_BASE = re.compile(r"^\s*torch\s+([0-9.]+) ms\s+you are [0-9.]+x (?:faster|slower) than (.+?)\s*$", re.MULTILINE)


def threshold_errors(value) -> list[str]:
    """Problems with a "medals" object, for the package validator."""
    if not isinstance(value, dict) or set(value) != {"silver", "gold"}:
        return ['medals is {"silver": ratio, "gold": ratio}']
    silver, gold = value["silver"], value["gold"]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (silver, gold)):
        return ["medal ratios are numbers"]
    if not 0 < silver < gold <= 100:
        return ["medal ratios need 0 < silver < gold"]
    return []


def parse(output: str) -> tuple[float, float, str] | None:
    """(your ms, baseline ms, baseline name) from a gpu_gym bench's output, or None."""
    mine, base = _MINE.search(output or ""), _BASE.search(output or "")
    if not mine or not base:
        return None
    ms, base_ms = float(mine.group(1)), float(base.group(1))
    if ms <= 0 or base_ms <= 0:
        return None
    return ms, base_ms, base.group(2)


def grade(ratio: float, thresholds: dict) -> str:
    if ratio >= thresholds["gold"]:
        return "gold"
    if ratio >= thresholds["silver"]:
        return "silver"
    return "bronze"


def thresholds_for(gym_doc: dict | None, problem_doc: dict | None) -> dict | None:
    """The exercise's thresholds, or None when its gym has no medals."""
    gym_medals = (gym_doc or {}).get("medals")
    if not gym_medals:
        return None
    own = (problem_doc or {}).get("medals")
    chosen = own if own and not threshold_errors(own) else gym_medals
    return chosen if not threshold_errors(chosen) else DEFAULT


MAX_RUNS = 30  # per exercise, for the run chart and the bets


def record_bench(store: Store, job: dict, output: str) -> dict | None:
    """A passing bench: add it to the exercise's runs, and keep the user's best ratio. Returns the entry."""
    uid, gym, slug = job.get("uid"), job.get("gym"), job.get("slug")
    if not uid or not gym or not slug:
        return None
    parsed = parse(output)
    if parsed is None:
        return None
    gym_doc = store.get("gyms", gym) or {}
    if not gym_doc.get("medals"):
        return None
    thresholds = thresholds_for(gym_doc, store.get("problems", f"{gym}__{slug}"))
    ms, base_ms, baseline = parsed
    ratio = round(base_ms / ms, 3)
    key = f"{uid}__{gym}"
    doc = store.get("medals", key) or {}
    current = dict((doc.get("by_slug") or {}).get(slug) or {})
    run = {"ratio": ratio, "at": now()}
    bet = bet_value((job.get("options") or {}).get("bet"))
    if bet is not None:
        run["bet"] = bet
    runs = (current.get("runs") or []) + [run]
    if not current.get("ratio") or ratio > current["ratio"]:
        current.update({"medal": grade(ratio, thresholds), "ratio": ratio, "ms": ms, "baseline_ms": base_ms, "baseline": baseline[:40],
                        "hardware": str(job.get("hardware") or "")[:80], "at": now(), "job": job.get("id")})
    current["runs"] = runs[-MAX_RUNS:]
    store.set("medals", key, {"uid": uid, "gym": gym, "by_slug": {**(doc.get("by_slug") or {}), slug: current}})
    return current


def bet_value(value) -> float | None:
    """A learner's bet on the speedup (baseline time / theirs), or None when it is not a sane number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.01 <= value <= 100:
        return None
    return round(float(value), 3)


def calibration(by_slug: dict) -> dict | None:
    """How well the learner predicts performance: the median miss of their bets, as a percentage
    (0 = every bet exact; 25 = typically within 25%). None before three bets."""
    misses = sorted(abs(math.log(run["bet"] / run["ratio"])) for entry in by_slug.values()
                    for run in entry.get("runs") or [] if run.get("bet") and run.get("ratio"))
    if len(misses) < 3:
        return None
    middle = len(misses) // 2
    median = misses[middle] if len(misses) % 2 else (misses[middle - 1] + misses[middle]) / 2
    return {"bets": len(misses), "within": round((math.exp(median) - 1) * 100)}


LADDER_MAX = 6


def ladder_errors(value) -> list[str]:
    """A "ladder" in problem.json: the exercise's lesson cut into rungs, each one revealed with a speed target."""
    if not isinstance(value, list) or not 2 <= len(value) <= LADDER_MAX:
        return [f"ladder is a list of 2 to {LADDER_MAX} rungs"]
    errors, last = [], 0.0
    for number, rung in enumerate(value, 1):
        if not isinstance(rung, dict) or set(rung) - {"title", "text", "target"}:
            errors.append(f'ladder rung {number} is {{"title", "text", "target"}}')
            continue
        title, text, target = rung.get("title"), rung.get("text"), rung.get("target")
        if not isinstance(title, str) or not 0 < len(title.strip()) <= 80:
            errors.append(f"ladder rung {number}: title is 1-80 characters")
        if not isinstance(text, str) or not 0 < len(text.strip()) <= 3000:
            errors.append(f"ladder rung {number}: text is 1-3000 characters of Markdown")
        if isinstance(target, bool) or not isinstance(target, (int, float)) or not last < target <= 100:
            errors.append(f"ladder rung {number}: target is a ratio above the previous rung's")
        else:
            last = float(target)
    return errors


def for_gym(store: Store, uid: str, gym: str) -> dict:
    """slug -> best entry, for one user and gym (one read)."""
    return (store.get("medals", f"{uid}__{gym}") or {}).get("by_slug") or {}


def by_gym(store: Store, uid: str) -> dict:
    """gym -> slug -> medal, for the Home page (one query over the user's medal documents)."""
    return {doc.get("gym"): {slug: entry.get("medal") for slug, entry in (doc.get("by_slug") or {}).items()}
            for _id, doc in store.where("medals", "uid", uid) if doc.get("gym")}
