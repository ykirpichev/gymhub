"""Medals and track badges: how good a solution is, not only whether it passes.

A gym opts in with "medals" in gym.json ({"silver": 0.67, "gold": 1.0}); an exercise may set its own in
problem.json. The ratio is the baseline's time over yours, both measured in the same bench run on the
same machine (gpu_gym prints both), so a medal means the same on any GPU:

    bronze   solved (passes the tests)
    silver   ratio >= silver   (e.g. at most 1.5x the baseline's time)
    gold     ratio >= gold     (as fast as the baseline, or faster)

    medals/{uid}__{gym}   uid, gym, by_slug: {slug: {medal, ratio, ms, baseline_ms, baseline, hardware, at, job}}

Each exercise keeps the user's best ratio over all their machines. Medals are personal: a member's own
worker could report anything, which matters only to them. Anything public (leaderboards) keeps its own
trust rules (gymhub/leaderboard.py).

A track's badge is its "boss" exercise (gym.json tracks[].boss): solving it marks the whole track done,
so people who already know the material can test out.
"""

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


def record_bench(store: Store, job: dict, output: str) -> dict | None:
    """A passing bench: keep the user's best ratio for the exercise. Returns the entry when it improved."""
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
    current = (doc.get("by_slug") or {}).get(slug)
    if current and current.get("ratio", 0) >= ratio:
        return None
    entry = {"medal": grade(ratio, thresholds), "ratio": ratio, "ms": ms, "baseline_ms": base_ms, "baseline": baseline[:40],
             "hardware": str(job.get("hardware") or "")[:80], "at": now(), "job": job.get("id")}
    store.set("medals", key, {"uid": uid, "gym": gym, "by_slug": {**(doc.get("by_slug") or {}), slug: entry}})
    return entry


def for_gym(store: Store, uid: str, gym: str) -> dict:
    """slug -> best entry, for one user and gym (one read)."""
    return (store.get("medals", f"{uid}__{gym}") or {}).get("by_slug") or {}
