"""Offline Arena cost coverage for synthetic pilot fixtures.

Use one frozen USD capture. The admission projection, source totals and component
closures must be supplied independently. No provider, participant or board I/O.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction

from . import pilot_funnel

BASES = ("billed", "estimated", "declared")
COMPONENTS = ("compute", "model_tool")
OTHER = ("overhead", "excluded")


@dataclass(frozen=True)
class Line:
    # A unique, source-qualified usage reference across the whole capture.
    reference: str
    source: str
    admission: str | None
    component: str
    basis: str
    begin: int
    end: int
    # Settled amount for billing. None means unresolved, never a reservation.
    micro_usd: int | None
    # Versioned rate and rounding rule for usage-priced estimates.
    pricing_policy: str | None = None


@dataclass(frozen=True)
class Closure:
    """Independent evidence that this component has no outstanding usage."""

    admission: str
    component: str
    basis: str
    references: tuple[str, ...]


def _label(value):
    if type(value) is not str or not value.strip() or value != value.strip():
        raise ValueError("missing or malformed reference")
    return value


def _amount(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer micro-USD")
    return value


def _reconcile(admissions, lines, closures, source_totals, start, cutoff):
    seen = set()
    totals = defaultdict(int)
    direct = defaultdict(dict)
    other = defaultdict(list)
    for line in lines:
        if type(line) is not Line or _label(line.reference) in seen:
            raise ValueError("duplicate or invalid usage line")
        seen.add(line.reference)
        if line.basis not in BASES or line.component not in COMPONENTS + OTHER:
            raise ValueError("unsupported basis or component")
        if line.basis == "estimated":
            _label(line.pricing_policy)
        elif line.pricing_policy is not None:
            raise ValueError("unexpected pricing policy")
        if not start <= pilot_funnel._time(line.begin) < pilot_funnel._time(line.end) <= cutoff:
            raise ValueError("usage outside capture")
        amount = None if line.micro_usd is None else _amount(line.micro_usd)
        totals[_label(line.source), line.basis] += amount if amount is not None else 0
        if line.component in OTHER:
            if line.admission is not None:
                raise ValueError("indirect cost assigned to an attempt")
            other[line.basis, line.component].append(amount)
        else:
            attempt = admissions.get(_label(line.admission))
            if not attempt or line.begin < attempt.started_at:
                raise ValueError("invalid cost attribution")
            direct[attempt.key, line.basis, line.component][line.reference] = amount

    # Control totals include all known line amounts, even overhead and follow-up.
    for total in source_totals.values():
        _amount(total)
    if dict(totals) != source_totals:
        raise ValueError("source totals do not reconcile")

    closed = set()
    for item in closures:
        if type(item) is not Closure or type(item.references) is not tuple:
            raise ValueError("invalid closure")
        key = (_label(item.admission), item.basis, item.component)
        expected = direct.get(key)
        if (not expected or key in closed or len(expected) != len(item.references)
                or set(map(_label, item.references)) != expected.keys() or None in expected.values()):
            raise ValueError("duplicate, incomplete or misbound closure")
        closed.add(key)
    return direct, closed, other


def _subtotal(values):
    known = [v for v in values if v is not None]
    return {"known_micro_usd": sum(known) if known else None,
            "known_lines": len(known), "pending_lines": len(values) - len(known)}


def _coverage(size, complete):
    mean = str(Fraction(sum(complete), len(complete))) if complete else None
    return {"covered": len(complete), "pending_or_unknown": size - len(complete),
            "covered_subset_mean_micro_usd": mean,
            "full_mean_micro_usd": mean if len(complete) == size else None}


def _panel(rows, direct, closed):
    report = {"starts": len(rows), "submitted": sum(r.submitted_at is not None for r in rows),
              "resolved": sum(r.resolved_at is not None for r in rows)}
    for basis in BASES:
        section = report[basis] = {}
        covered = {}
        for component in COMPONENTS:
            values = []
            complete = covered[component] = {}
            for row in rows:
                key = (row.key, basis, component)
                amounts = direct.get(key, {}).values()
                values.extend(amounts)
                if key in closed:
                    complete[row.key] = sum(amounts)
            section[component] = {**_subtotal(values), **_coverage(len(rows), complete.values())}
        # Intersect by admission. Two equal coverage counts can refer to disjoint teams.
        compute, model = covered["compute"], covered["model_tool"]
        both = [compute[k] + model[k] for k in compute.keys() & model.keys()]
        section["direct"] = _coverage(len(rows), both)
    return report


def preview(participants, admissions, lines, closures, *, source_totals: dict, start: int,
            followup: int, cutoff: int) -> dict:
    """Split starts at followup, charge later verification to the original admission.

    Times are UTC seconds, windows are half-open. Source totals by (source, basis)
    are independent known subtotals in integer micro-USD. Means are exact strings.
    """
    if not pilot_funnel._time(start) < pilot_funnel._time(followup) <= pilot_funnel._time(cutoff):
        raise ValueError("invalid cost windows")
    admissions = list(admissions)
    outcomes = pilot_funnel.preview(participants, admissions, cutoff=cutoff)
    if outcomes["incomplete_sources"]:
        raise ValueError("incomplete admission coverage")
    # The funnel already checked repeated deliveries and the latest outcome projection.
    unique = {row.key: row for row in admissions}
    if any(row.started_at < start for row in unique.values()):
        raise ValueError("admission before cost scope")
    direct, closed, other = _reconcile(unique, lines, closures, source_totals, start, cutoff)
    result = {"scope": "synthetic-design-only", "start": start, "followup": followup, "cutoff": cutoff,
              "unallocated": {basis: {name: _subtotal(other[basis, name]) for name in OTHER}
                              for basis in BASES}}
    for window, begin, end in (("initial", start, followup), ("later", followup, cutoff)):
        result[window] = {
            roster: _panel([r for r in unique.values() if r.roster == roster and begin <= r.started_at < end],
                           direct, closed)
            for roster in ("human", "mixed", "agent")}
    return result
