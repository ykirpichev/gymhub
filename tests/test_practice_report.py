import pytest

from gymhub.envtasks.practice_report import DAY, report
from gymhub.store import SqliteStore


def test_practice_report_human_starts_first_attempts_and_mature_returners(tmp_path):
    store = SqliteStore(tmp_path / "pilot.db")
    plan = {"start": "1970-01-01T00:00:00Z", "uids": ["a", "b", "c"], "versions": ["v1", "v2"]}

    def attempt(sid, uid, day, mode="human", **updates):
        who = {"kind": "human", "id": uid}
        row = {"session_id": sid, "uid": uid, "started_by": who, "where": "remote", "mode": "practice",
               "task_version_id": "v1", "created_at": day * DAY, "entrant": {"view": mode}, **updates}
        store.set("sessions", sid, row)
        if row.get("submission_id"):
            store.set("submissions", row["submission_id"], {"session_id": sid, "submitted_by": who, "submitted_at": day * DAY + 1})
            store.set("results", row["submission_id"], {"session_id": sid, "tier": "trusted_worker",
                                                      "status": "passed", "finished_at": day * DAY + 2})

    attempt("first", "a", 1)  # abandoned
    attempt("retry", "a", 2, submission_id="later")
    attempt("pair", "a", 3, "human+agent", task_version_id="v2", agents_heard={"bot": 123}, submission_id="mixed")
    store.set("task_feedback", "pair", {"uid": "a", "at": 4 * DAY, "would_pay": "maybe", "learned": "check deadlines"})
    attempt("return", "a", 8, task_version_id="new")
    attempt("agent", "b", 1, started_by={"kind": "agent", "id": "bot"})
    attempt("recent", "b", 6, submission_id="other")
    store.set("submissions", "other", {"submitted_by": {"kind": "agent", "id": "bot"}}, merge=True)
    attempt("late", "b", 20)
    attempt("arena", "c", 1, competition_id="week")
    attempt("local", "c", 1, where="local")
    attempt("outside", "c", 1, task_version_id="other")
    attempt("stranger", "d", 1)
    result = report(store, plan, 15 * DAY)
    assert result["enrolled"] == 3 and result["started"] == 2
    assert result["first_attempts"]["human"] == {"starts": 2, "submitted_by_starter": 0, "trusted_passes": 0}
    assert result["first_attempts"]["human+agent"]["trusted_passes"] == 1
    assert result["both_rosters_on_distinct_versions"] == result["agent_contact_recorded"] == 1
    assert result["wrote_reflection"] == result["would_pay"]["maybe"] == 1
    assert result["return_window_complete"] == result["returned_days_7_to_14"] == result["awaiting_followup"] == 1
    after = report(store, plan, 21 * DAY)
    assert after["return_window_complete"] == 2 and after["returned_days_7_to_14"] == 1
    assert "deadlines" not in str(after)
    with pytest.raises(ValueError):
        report(store, {**plan, "uids": ["a", "a"]}, 20 * DAY)
