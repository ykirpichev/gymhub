"""D2 funnel arithmetic on synthetic fixtures only."""

from dataclasses import replace

import pytest

from gymhub.envtasks.pilot_funnel import WEEK, Admission, Participant, preview

END = 4 * WEEK


def person(name):
    return Participant(name, 0, END, ((0, END),))


def start(key, at, who="alice"):
    return Admission(key, at, "human", (who,), who)


def test_team_and_agent_activity_cannot_supply_another_persons_funnel():
    enrollment = [person(name) for name in ("alice", "bob", "carol", "dave")]
    mixed = Admission("one", 10, "mixed", ("alice", "bob"), "alice", 20, "bob", 30)
    records = [mixed, mixed, replace(mixed, key="two", submitter=None),
               replace(mixed, key="three", initiator=None),
               replace(start("four", 0, "carol"), submitted_at=1, submitter="carol", resolved_at=5),
               replace(start("five", 0, "dave"), submitted_at=1, submitter="dave"),
               Admission("six", 0, "agent", (), None, 1, None, 2)]
    report = preview(enrollment + enrollment, records, cutoff=END)
    assert report["scope"] == "synthetic-design-only"
    assert report["enrolled"] == 4
    assert report["observed_by_roster"] == {"mixed": {"starts": 3, "associated": 2},
                                             "human": {"starts": 2, "associated": 2},
                                             "agent": {"starts": 1, "associated": 0}}
    funnel = report["funnel"]
    assert funnel["started"]["rate"] == 3 / 4
    assert funnel["submitted"]["rate"] == 2 / 3
    assert funnel["resolved"]["rate"] == 1 / 2
    assert all(p.label not in str(report) for p in enrollment)


@pytest.mark.parametrize("elapsed,returned", [(0, 0), (WEEK - 1, 0), (WEEK, 1), (2 * WEEK - 1, 1), (2 * WEEK, 0)])
def test_elapsed_window_anchored_on_first_distinct_start(elapsed, returned):
    a = start("first", 1234)
    b = start("next", 1234 + elapsed)
    report = preview([person("alice")], [b, a, b, a], cutoff=END)
    assert report["returners"]["denominator"] == 1
    assert report["returners"]["numerator"] == returned
    assert report["observed_by_roster"]["human"]["starts"] == 2


def test_maturity_source_and_capacity_cover_the_entire_window():
    enrollment = [
        replace(person("alice"), available=((3 * WEEK, END), (2 * WEEK, 3 * WEEK))),
        replace(person("bob"), observed_until=2 * WEEK - 1),
        replace(person("carol"), available=((0, WEEK), (WEEK + 1, END))),
        person("dave"), person("eve")]
    records = [start("one", WEEK), start("two", 2 * WEEK),
               start("three", 0, "bob"), start("four", 0, "carol"),
               start("five", 2 * WEEK + 1, "dave"), start("six", 2 * WEEK, "eve")]
    report = preview(enrollment, records, cutoff=END)
    assert report["funnel"] is None and report["incomplete_sources"] == 1
    assert report["returners"] == {"numerator": 1, "denominator": 2, "rate": 0.5,
                                   "excluded": {"immature": 1, "incomplete": 1, "curtailed": 1}}


def test_empty_and_immature_cohorts_cannot_produce_zero_retention():
    assert preview([], [], cutoff=END)["funnel"]["started"]["rate"] is None
    report = preview([person("alice")], [start("one", END - 1)], cutoff=END)
    assert report["returners"]["rate"] is None


@pytest.mark.parametrize("change", [
    {"initiator": None}, {"submitter": "alice"}, {"submitted_at": 0}, {"resolved_at": 1},
    {"initiator": "bob"}, {"humans": ("alice", "alice")}, {"roster": "agent"},
    {"started_at": END}, {"started_at": True}, {"started_at": -1},
    {"submitted_at": 3, "submitter": "alice", "resolved_at": 2},
])
def test_invalid_attribution_or_order_refused(change):
    with pytest.raises(ValueError):
        preview([person("alice")], [replace(start("one", 1), **change)], cutoff=END)


def test_conflicting_retries_are_rejected():
    with pytest.raises(ValueError):
        preview([person("alice")], [start("one", 1), start("one", 2)], cutoff=END)
    with pytest.raises(ValueError):
        preview([person("alice")], [start("one", 1), start("one", True)], cutoff=END)
