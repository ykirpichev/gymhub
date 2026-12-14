"""Synthetic admissions and control totals. No operational records or API calls."""

from dataclasses import replace

import pytest

from gymhub.envtasks.pilot_costs import Closure, Line, preview
from gymhub.envtasks.pilot_funnel import Admission, Participant


A = Admission("private-a", 10, "human", ("alice",), "alice", 12, "alice", 14)
B = replace(A, key="private-b", started_at=15, submitted_at=None, submitter=None, resolved_at=None)
TEAM = Admission("private-team", 19, "mixed", ("alice", "bob"), "bob")
AGENT = Admission("private-agent", 20, "agent", (), None)
PEOPLE = (Participant("alice", 0, 40, ()), Participant("bob", 1, 40, ()))
L = Line("invoice-a", "internal-source", A.key, "compute", "billed", 10, 15, 3)
M = replace(L, reference="no-model", component="model_tool", micro_usd=0)
C = Closure(A.key, "compute", "billed", (L.reference,))
D = Closure(A.key, "model_tool", "billed", (M.reference,))


def capture(rows, lines, closures, total, **kwargs):
    totals = total if isinstance(total, dict) else {(L.source, "billed"): total}
    return preview(kwargs.get("people", PEOPLE), iter(rows), iter(lines), iter(closures),
                   source_totals=totals, start=10, followup=20, cutoff=40)


def test_reverification_retries_teams_and_late_starts():
    rerun = replace(L, reference="verification", begin=20, end=40, micro_usd=4)
    closed = replace(C, references=(rerun.reference, L.reference))
    later = replace(L, reference="later", admission=AGENT.key, begin=20, end=21, micro_usd=7)
    result = capture([A, B, A, TEAM, TEAM, AGENT], [L, M, rerun, later], [D, closed], 14)
    assert result["scope"] == "synthetic-design-only"
    assert result["initial"]["mixed"]["starts"] == 1
    assert result["initial"]["agent"]["starts"] == 0
    assert result["later"]["agent"]["billed"]["compute"]["known_micro_usd"] == 7
    human = result["initial"]["human"]
    assert (human["starts"], human["submitted"], human["resolved"]) == (2, 1, 1)
    bill = human["billed"]
    assert bill["compute"]["known_micro_usd"] == 7
    assert bill["model_tool"]["known_micro_usd"] == 0
    assert bill["direct"] == {"covered": 1, "pending_or_unknown": 1,
                              "covered_subset_mean_micro_usd": "7", "full_mean_micro_usd": None}
    for sensitive in ("alice", "bob", "private-", "invoice-", L.source, "verification"):
        assert sensitive not in str(result)


def test_only_same_attempt_same_basis_complete_counts_and_exact_mean():
    compute_b = replace(L, admission=B.key, reference="b1", begin=15, end=16, micro_usd=2)
    model_b = replace(M, admission=B.key, reference="b2", begin=16, end=18)
    lines = [L, M, compute_b, model_b]
    closures = [C, replace(D, admission=B.key, references=("b2",))]
    panel = capture([A, B], lines, closures, 5)["initial"]["human"]["billed"]
    assert panel["compute"]["covered"] == panel["model_tool"]["covered"] == 1
    assert panel["direct"]["covered"] == 0
    closures.extend([D, replace(C, admission=B.key, references=("b1",))])
    panel = capture([A, B], lines, closures, 5)["initial"]["human"]["billed"]
    assert panel["direct"]["full_mean_micro_usd"] == "5/2"


def test_unknown_pending_and_separate_provenance():
    estimate = replace(L, basis="estimated", pricing_policy="v2-round-up", micro_usd=4)
    byo = replace(M, basis="declared", micro_usd=None)
    known = replace(M, reference="service", micro_usd=6)
    panel = capture([A], [estimate, byo, known], [replace(C, basis="estimated")],
                    {(L.source, "estimated"): 4, (L.source, "billed"): 6,
                     (L.source, "declared"): 0})["initial"]["human"]
    assert panel["estimated"]["compute"]["full_mean_micro_usd"] == "4"
    assert panel["declared"]["model_tool"]["known_micro_usd"] is None
    assert panel["declared"]["model_tool"]["pending_lines"] == 1
    assert panel["billed"]["model_tool"]["known_micro_usd"] == 6
    assert panel["billed"]["model_tool"]["full_mean_micro_usd"] is None
    for basis in ("estimated", "billed", "declared"):
        assert panel[basis]["direct"]["full_mean_micro_usd"] is None


def test_explicit_overhead_and_excluded_without_starts():
    overhead = replace(L, admission=None, component="overhead")
    excluded = replace(M, admission=None, component="excluded", micro_usd=8)
    report = capture([], [overhead, excluded], [], 11)
    buckets = report["unallocated"]["billed"]
    assert buckets["overhead"]["known_micro_usd"] == 3
    assert buckets["excluded"]["known_micro_usd"] == 8
    assert report["initial"]["human"]["billed"]["direct"]["full_mean_micro_usd"] is None


@pytest.mark.parametrize("lines,closures,total", [
    ([L, L], [], 6), ([L], [C, C], 3), ([L], [], 4), ([L], [], True),
    ([L, replace(L, admission=B.key)], [], 6),
    ([L], [replace(C, admission=B.key)], 3),
    ([L], [replace(C, references=(L.reference, L.reference))], 3),
    ([L, replace(L, reference="retry")], [C], 6),
    ([L], [replace(C, component="model_tool")], 3),
    ([L], [replace(C, basis="declared")], 3),
    ([replace(L, micro_usd=None)], [C], 0),
    ([replace(L, micro_usd=True)], [], 1),
    ([replace(L, micro_usd=-1)], [], 0),
    ([replace(L, admission="unknown")], [], 3),
    ([replace(L, admission=B.key)], [], 3),
    ([replace(L, component="overhead")], [], 3),
    ([replace(L, begin=9)], [], 3),
    ([replace(L, end=41)], [], 3),
    ([replace(L, basis="reserved")], [], 3),
    ([replace(L, basis="estimated")], [], {(L.source, "estimated"): 3}),
])
def test_refuse_duplicate_misbound_or_unreconciled_evidence(lines, closures, total):
    with pytest.raises(ValueError):
        capture([A, B], lines, closures, total)


def test_refuse_conflicting_outcomes_wrong_scope_and_incomplete_captures():
    for rows in ([A, replace(A, resolved_at=None)], [replace(A, started_at=9)], [replace(B, started_at=40)]):
        with pytest.raises(ValueError):
            capture(rows, [], [], {})
    with pytest.raises(ValueError, match="incomplete admission"):
        capture([A], [], [], {}, people=[replace(PEOPLE[0], observed_until=39)])


def test_new_settlement_can_complete_a_later_capture_without_rewriting_the_first():
    earlier = [replace(person, observed_until=39) for person in PEOPLE]
    original = preview(earlier, [A], [L, replace(M, micro_usd=None)], [C],
                       source_totals={(L.source, "billed"): 3}, start=10, followup=20, cutoff=39)
    final = preview(PEOPLE, [A], [L, M], [C, D], source_totals={(L.source, "billed"): 3},
                    start=10, followup=20, cutoff=40)
    assert original["initial"]["human"]["billed"]["direct"]["full_mean_micro_usd"] is None
    assert final["initial"]["human"]["billed"]["direct"]["full_mean_micro_usd"] == "3"
