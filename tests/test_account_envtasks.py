"""Your data and account deletion cover environment tasks (gymhub/envtasks/accountdata.py): sessions,
submissions, results, feedback, team merges and logs, teams and agent tokens, standings rows, profiles."""

import sys

import pytest

from gymhub import accounts
from gymhub.blobs import open_blobs
from gymhub.envtasks import competitions
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_profiles import _team_attempt
from tests.test_envtasks_teamwork import _env_tasks_on  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def test_export_and_delete_cover_task_sessions_teams_standings_and_profiles(board, tmp_path):
    store = board.store
    sid, ann, eve, outsider, ann_id, eve_id = _team_attempt(board, tmp_path)  # Ann's team; Eve a member
    session = store.get("sessions", sid)
    sub_id = session["submission_id"]
    eid = session["entrant_id"]
    store.set("task_feedback", sid, {"session_id": sid, "uid": eve_id, "realistic": 4})
    store.set("interview_requests", eve_id, {"uid": eve_id, "email": "eve@example.com"})
    cid = competitions.week_id()
    store.set("competitions", cid, {"competition_id": cid, "starts_at": 1.0, "tasks": []})
    store.set("standings", cid, {"competition_id": cid, "entries": {
        eid: {"name": "Pair", "owner_uid": ann_id, "tasks": {}}, f"solo_{eve_id}": {"name": "Eve", "owner_uid": eve_id, "tasks": {}}}})
    snapshot_ref = store.get("submissions", sub_id)["snapshot_ref"]
    assert open_blobs().get(snapshot_ref)

    mine = accounts.export(store, eve_id)
    assert set(mine["task_feedback"]) == {sid} and mine["interview_request"]["uid"] == eve_id
    assert list(mine["teams_member_of"]) == [eid] and list(mine["standings_rows"][cid]) == [f"solo_{eve_id}"]
    assert eve_id in mine["profiles"] and mine["task_sessions"] == {}
    store.set("sessions", sid, {"where": "remote"}, merge=True)
    store.set("attempt_spend", sid, {"receipts": {"example": 0.07}})
    theirs = accounts.export(store, ann_id)
    assert theirs["task_host_costs"][sid]["receipts"] == {"example": 0.07}
    assert list(theirs["task_sessions"]) == [sid] and list(theirs["task_submissions"]) == [sub_id]
    assert len(theirs["task_merges"]) == 4 and theirs["task_team_logs"][sid]["events"]
    assert list(theirs["teams_owned"]) == [eid]

    # Eve leaves: off Ann's roster, "deleted account" in the team's past attempt, her rows and profile gone.
    accounts.delete(store, eve_id, open_blobs())
    team = store.get("entrants", eid)
    assert eve_id not in team["member_uids"] and all(m["id"] != eve_id for m in team["members"])
    names = {m["id"]: m.get("name") for m in store.get("sessions", sid)["entrant"]["members"]}
    assert names[eve_id] == "deleted account"
    assert store.get("task_feedback", sid) is None and store.get("interview_requests", eve_id) is None
    assert list(store.get("standings", cid)["entries"]) == [eid]
    assert store.get("profiles", eve_id) is None and store.get("sessions", sid) is not None

    # Ann goes: her session and everything under it, her team, her standings row, the snapshot blob.
    accounts.delete(store, ann_id, open_blobs())
    assert store.get("sessions", sid) is None and store.get("submissions", sub_id) is None
    assert store.get("attempt_spend", sid) is None
    assert store.get("results", sub_id) is None and store.get("session_log", sid) is None
    assert store.where("merges", "session_id", sid) == [] and store.get("entrants", eid) is None
    assert store.get("standings", cid)["entries"] == {} and store.get("profiles", ann_id) is None
    with pytest.raises(Exception):
        open_blobs().get(snapshot_ref)
