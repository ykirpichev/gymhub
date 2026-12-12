"""D2 arithmetic for synthetic, already attributed pilot fixtures.

There is no enrollment or event writer here. Never infer these records from
account activity, a roster, or a session owner's identity.
"""

from __future__ import annotations

from dataclasses import dataclass

WEEK = 7 * 86400


@dataclass(frozen=True)
class Participant:
    label: str
    enrolled_at: int
    # Continuous source coverage from enrollment through this exclusive cutoff.
    observed_until: int
    # Union of half-open intervals with admissions open and resources available.
    available: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class Admission:
    key: str
    started_at: int
    roster: str
    humans: tuple[str, ...]
    # None denotes a nonhuman actor. Missing attribution must be handled upstream.
    initiator: str | None
    submitted_at: int | None = None
    submitter: str | None = None
    # Latest trusted outcome as of the cutoff, one projection per admission.
    resolved_at: int | None = None


def _time(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative UTC seconds")
    return value


def _index(records, kind, field):
    by_key = {}
    for row in records:
        if type(row) is not kind:
            raise ValueError("unexpected record type")
        # Validate each delivery before deduplication (True compares equal to 1).
        if kind is Participant:
            _time(row.enrolled_at)
            _time(row.observed_until)
            if type(row.available) is not tuple:
                raise ValueError("expected availability intervals")
            for left, right in row.available:
                if _time(left) >= _time(right):
                    raise ValueError("invalid availability interval")
        else:
            _time(row.started_at)
            for time in (row.submitted_at, row.resolved_at):
                if time is not None:
                    _time(time)
        key = getattr(row, field)
        if type(key) is not str or not key or row != by_key.setdefault(key, row):
            raise ValueError("missing or conflicting identity")
    return by_key


def _covers(intervals, start, end):
    for left, right in sorted(intervals):
        if left > start:
            break
        start = max(start, right)
    return start >= end


def _ratio(n, d):
    return {"numerator": n, "denominator": d, "rate": n / d if d else None}


def preview(participants, admissions, *, cutoff: int) -> dict:
    """Summarize a synthetic cohort frozen at an exclusive observation cutoff."""
    _time(cutoff)
    people = _index(participants, Participant, "label")
    for person in people.values():
        if not person.enrolled_at <= person.observed_until <= cutoff or person.enrolled_at >= cutoff:
            raise ValueError("invalid coverage interval")

    starts = {}
    submitted, resolved = set(), set()
    counts = dict.fromkeys(("human", "mixed", "agent"), 0)
    associated = {kind: set() for kind in counts}
    for row in _index(admissions, Admission, "key").values():
        if row.started_at >= cutoff:
            raise ValueError("admission outside capture")
        members = set(row.humans)
        if (row.roster not in counts or len(members) != len(row.humans)
                or bool(members) != (row.roster != "agent") or not members <= people.keys()
                or any(people[name].enrolled_at > row.started_at for name in members)):
            raise ValueError("invalid enrolled roster")
        actors = [row.initiator] if row.submitted_at is None else [row.initiator, row.submitter]
        for actor in actors:
            if (actor is None and row.roster == "human") or (actor is not None and actor not in members):
                raise ValueError("actor outside roster")
        if row.submitted_at is None:
            if row.submitter is not None or row.resolved_at is not None:
                raise ValueError("missing submission")
        elif not row.started_at <= row.submitted_at < cutoff:
            raise ValueError("invalid submission time")
        elif row.resolved_at is not None and not row.submitted_at <= row.resolved_at < cutoff:
            raise ValueError("invalid result time")

        counts[row.roster] += 1
        associated[row.roster].update(members)
        if row.initiator is None:
            continue
        starts.setdefault(row.initiator, []).append(row.started_at)
        if row.submitter == row.initiator:
            submitted.add(row.initiator)
            if row.resolved_at is not None:
                resolved.add(row.initiator)

    excluded = {"immature": 0, "incomplete": 0, "curtailed": 0}
    eligible = returned = 0
    for label, times in starts.items():
        person = people[label]
        begin = min(times) + WEEK
        end = begin + WEEK
        if end > cutoff:
            excluded["immature"] += 1
        elif person.observed_until < end:
            excluded["incomplete"] += 1
        elif not _covers(person.available, begin, end):
            excluded["curtailed"] += 1
        else:
            eligible += 1
            returned += any(begin <= t < end for t in times)

    missing = sum(p.observed_until < cutoff for p in people.values())
    return {
        "scope": "synthetic-design-only", "cutoff": cutoff, "enrolled": len(people),
        "incomplete_sources": missing,
        "funnel": None if missing else {"started": _ratio(len(starts), len(people)),
                                        "submitted": _ratio(len(submitted), len(starts)),
                                        "resolved": _ratio(len(resolved), len(submitted))},
        "observed_by_roster": {kind: {"starts": count, "associated": len(associated[kind])}
                               for kind, count in counts.items()},
        "returners": {**_ratio(returned, eligible), "excluded": excluded},
    }
