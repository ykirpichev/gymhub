"""Sharing a sanitized team replay by consent (#291, gymhub/envtasks/replay_share.py)."""

import json
import sys

import pytest

from gymhub.envtasks import replay_share
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_envtasks_teamboard import Team
from tests.test_envtasks_teamwork import _env_tasks_on  # noqa: F401  (fixture)

pytestmark = [pytest.mark.workers_only, pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")]


def _played(board, tmp_path):
    t = Team(board, tmp_path)
    post = lambda who, to, text: who.post(f"{t.url}/messages", json={"to": to, "text": text}, headers=H)  # noqa: E731
    assert post(t.eve, "team", "TEAM-SECRET-TEXT").status_code == 200
    assert post(t.ann, "claude", "ANN-TO-CLAUDE-SECRET").status_code == 200
    assert t.claude.post(f"{t.url}/cards/limiter/claim").status_code == 200
    assert t.eve.post(f"{t.url}/record", json={"kind": "decision", "text": "DECISION-SECRET"}, headers=H).status_code == 200
    return t


def _end(board, t):
    board.store.set("sessions", t.sid, {"state": "completed"}, merge=True)


def test_preview_is_the_exact_sanitized_copy_and_sharing_needs_consent_to_it(board, tmp_path):
    t = _played(board, tmp_path)
    share = f"{t.url}/replay/share"
    assert t.eve.get(share, headers=H).status_code == 409  # still running: nothing to share yet
    _end(board, t)

    got = t.eve.get(share, headers=H)
    assert got.status_code == 200, got.text
    body = got.json()
    copy = body["preview"]
    assert body["shared"] is None and body["digest"] == replay_share.digest(copy)
    assert [(e["kind"], e["actor"]["ref"]) for e in copy["events"]] == [
        ("autonomous", "human-1"), ("message", "sharer"), ("decision", "sharer")]
    assert copy["task"]["gym"] == "systems" and copy["task"]["slug"] == "pair"
    text = json.dumps(copy)
    for secret in (t.ann_id, t.eve_id, t.sid, "claude", "limiter", "SECRET", "Mixed", "example.com", "\"you\""):
        assert secret not in text, secret

    # No consent, a stale or missing digest: refused, nothing stored.
    assert t.eve.post(share, json={"digest": body["digest"]}, headers=H).status_code == 400
    assert t.eve.post(share, json={"consent": True}, headers=H).status_code == 409
    assert t.eve.post(share, json={"consent": True, "digest": "0" * 64}, headers=H).status_code == 409
    assert not board.store.where(replay_share.COLLECTION, "owner_uid", t.eve_id)

    made = t.eve.post(share, json={"consent": True, "digest": body["digest"]}, headers=H)
    assert made.status_code == 200, made.text
    link = made.json()["shared"]
    assert link["url"] == f"#/replay/{link['share_id']}" and link["events"] == 3
    again = t.eve.post(share, json={"consent": True, "digest": body["digest"]}, headers=H).json()["shared"]
    assert again["share_id"] == link["share_id"]  # one link per attempt
    assert t.eve.get(share, headers=H).json()["shared"]["share_id"] == link["share_id"]
    assert [s["share_id"] for s in t.eve.get("/api/env/replay-shares", headers=H).json()["shares"]] == [link["share_id"]]
    stored = board.store.get(replay_share.COLLECTION, link["share_id"])
    assert stored["copy"] == copy  # exactly what was previewed


def test_the_board_changing_after_the_preview_voids_the_consent(board, tmp_path):
    t = _played(board, tmp_path)
    _end(board, t)
    digest = t.eve.get(f"{t.url}/replay/share", headers=H).json()["digest"]
    doc = board.store.get("team_boards", t.sid)
    seq = doc["seq"] + 1
    doc["events"].append({"seq": seq, "at": doc["events"][-1]["at"] + 1, "kind": "card_added", "to": ["*"],
                          "by": t.ann_id, "card": "late"})
    board.store.set("team_boards", t.sid, {**doc, "seq": seq})
    assert t.eve.post(f"{t.url}/replay/share", json={"consent": True, "digest": digest}, headers=H).status_code == 409


def test_who_may_share_and_who_may_read_and_revoking_erases_the_copy(board, tmp_path):
    t = _played(board, tmp_path)
    _end(board, t)
    share = f"{t.url}/replay/share"
    # Not people on the roster: an agent, an outsider, an admin off the roster.
    assert t.claude.get(share).status_code == 403
    assert t.outsider.get(share, headers=H).status_code == 404
    admin = client(board)
    sign_in(admin, "owner")
    assert admin.get(share, headers=H).status_code == 403

    digest = t.eve.get(share, headers=H).json()["digest"]
    sid = t.eve.post(share, json={"consent": True, "digest": digest}, headers=H).json()["shared"]["share_id"]
    url = f"/api/env/replay-shares/{sid}"

    # Readers: signed-in people on the board, never agents or anonymous visitors.
    seen = t.outsider.get(url, headers=H)
    assert seen.status_code == 200 and seen.json()["yours"] is False
    assert "TEAM-SECRET-TEXT" not in seen.text and t.sid not in seen.text and t.eve_id not in seen.text
    assert t.eve.get(url, headers=H).json()["yours"] is True
    assert t.claude.get(url).status_code == 403
    assert client(board).get(url, headers=H).status_code in (401, 403)
    assert t.outsider.get("/api/env/replay-shares/rs_nope", headers=H).status_code == 404

    # Only the sharer revokes; others learn nothing about whose it is.
    assert t.ann.delete(url, headers=H).status_code == 404
    assert t.eve.delete(url, headers=H).json() == {"revoked": True}
    assert t.outsider.get(url, headers=H).status_code == 410
    assert board.store.get(replay_share.COLLECTION, sid)["copy"] is None
    assert t.eve.get("/api/env/replay-shares", headers=H).json()["shares"] == []
    assert t.eve.get(share, headers=H).json()["shared"] is None


def test_deleting_the_attempt_owner_removes_shares_of_that_attempt(board, tmp_path):
    from gymhub.envtasks import accountdata

    t = _played(board, tmp_path)
    _end(board, t)
    digest = t.eve.get(f"{t.url}/replay/share", headers=H).json()["digest"]
    sid = t.eve.post(f"{t.url}/replay/share", json={"consent": True, "digest": digest}, headers=H).json()["shared"]["share_id"]
    assert sid in accountdata.export(board.store, t.eve_id)["replay_shares"]
    assert board.store.get("sessions", t.sid) is not None
    accountdata.delete(board.store, t.ann_id, lambda c, i: board.store.delete(c, i))
    assert board.store.get("sessions", t.sid) is None  # Ann's team attempt went with her account
    assert board.store.get(replay_share.COLLECTION, sid) is None
