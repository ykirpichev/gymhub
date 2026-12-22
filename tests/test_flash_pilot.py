"""Use synthetic attempts to check denominators and frozen observations."""

import pytest

from examples.compare_flash_pilot import summarize


def result(seconds, **kw):
    return dict(seconds=seconds, correct=True, help=False, external=False, **kw)


def enrollment(key, arm="guided"):
    return {"id": key, "schema": "flash-1", "arm": arm, "results": {}}


def finished(key, delay):
    return dict(enrollment(key), studySeconds=35, results={
        "diagnostic": result(5), "apply": result(47) | {"help": True},
        "transfer": result(61), "recall": result(81, delayHours=delay)})


def test_flash_comparison():
    rows = [finished("a", 168), finished("b", 192), enrollment("a"), enrollment("c")]
    rows[1]["results"]["transfer"]["correct"] = False
    rows.append(enrollment("d", "reading"))
    report = summarize(rows)
    guided = report["guided"]
    assert guided["enrollments_exported"] == 3
    assert guided["first_independent_pass"] == {"median_seconds": 61, "observed": 1, "unobserved": 2}
    assert guided["application"]["correct_assisted"] == 2
    assert guided["application"]["accuracy_without_help"] is None
    assert guided["transfer"]["accuracy_without_help"] == 0.5
    assert guided["seven_day_recall"]["without_help"] == 1
    assert guided["seven_day_recall"]["outside_window"] == 1
    assert guided["seven_day_recall"]["missing"] == 1
    assert report["reading"]["seven_day_recall"]["missing"] == 1


def test_help_and_conflicting_or_malformed_snapshots():
    row = finished("id", 169)
    row["results"]["recall"]["external"] = True
    assert summarize([row])["guided"]["seven_day_recall"]["assisted"] == 1
    for other in [finished("id", 169), enrollment("id", "reading"), finished("bad", -1),
                  dict(row, studySeconds=181), dict(row, results={"diagnostic": result(0), "transfer": result(1)})]:
        with pytest.raises(ValueError):
            summarize([row, other])


def test_exports_are_prefixes_of_one_history_in_any_order():
    final = finished("a", 168)
    partial = dict(enrollment("a"), results={"diagnostic": result(5)})
    study = dict(partial, studySeconds=35)
    retry = dict(partial, results={**partial["results"], "retry": result(15)})
    with_retry = dict(final, results={**final["results"], "retry": result(15)})
    for snapshots in ([partial, study, final], [partial, retry, with_retry]):
        expected = summarize([snapshots[-1]])
        assert summarize(snapshots) == summarize(reversed(snapshots)) == expected

    for first, second in [(study, dict(final, studySeconds=36)), (study, with_retry), (retry, final)]:
        for pair in ([first, second], [second, first]):
            with pytest.raises(ValueError, match="Conflicting snapshots"):
                summarize(pair)


def test_missing_follow_up_is_distinct_from_an_unscheduled_check():
    scheduled = finished("a", 168)
    del scheduled["results"]["recall"]
    rows = [scheduled, enrollment("b"), finished("c", 191.99), finished("d", 192)]
    recall = summarize(rows)["guided"]["seven_day_recall"]
    assert recall["missing"] == 2
    assert recall["missing_before_scheduling"] == recall["missing_after_scheduling"] == 1
    assert recall["without_help"] == recall["outside_window"] == 1


@pytest.mark.parametrize("invalid", [None, [], {"diagnostic": None}, {}])
def test_reject_invalid_study_snapshot(invalid):
    with pytest.raises(ValueError):
        summarize([dict(enrollment("a"), studySeconds=0, results=invalid)])
