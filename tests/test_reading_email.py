"""No external mail. Exercise consent, snapshots, delivery and cancellation against the real store."""
from datetime import datetime

import pytest

from gymhub import accounts
from gymhub.board import reading_email as mail
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401

PATH = "/api/me/reading-email"
UID = "g_1"
PROGRESS = {"week": "2026-03-02", "goal": 3, "completed": 2, "paper": "stridekv"}
BODY = {"uid": UID, "weekday": 2, "zone": "America/Los_Angeles", "progress": PROGRESS}
SENDER = "reading@example.com"


def epoch(value):
    return int(datetime.fromisoformat(value + "+00:00").timestamp())


START = epoch("2026-03-02T17:00")
DUE = epoch("2026-03-04T17:00")
NEXT = epoch("2026-03-11T16:00")  # Wednesday, same 9 AM after the spring transition


@pytest.fixture
def member(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_READING_EMAIL_URL", "https://gymhub.dev/")
    monkeypatch.setattr(mail, "now", lambda: START)
    c = client(board)
    assert sign_in(c, "owner").status_code == 200
    return c


def subscribe(c, **overrides):
    response = c.put(PATH, json={**BODY, **overrides}, headers=H)
    assert response.status_code == 200, response.text
    return response.json()["subscription"]


def test_consent_and_validation(board, member, monkeypatch):
    assert member.get("/api/me").json()["reading_email"] == {"enabled": False}
    assert client(board).put(PATH, headers=H, json=BODY).status_code == 401
    assert member.put(PATH, json=BODY).status_code == 403
    for changes in ({"email": "bob@example.com"}, {"weekday": 7}, {"zone": "../bad"},
                    {"progress": {**PROGRESS, "week": "2026-03-01"}},
                    {"progress": {**PROGRESS, "paper": "https://example.org/"}}):
        assert member.put(PATH, json={**BODY, **changes}, headers=H).status_code == 422
    assert member.put(PATH, json={**BODY, "uid": "g_2"}, headers=H).status_code == 403
    monkeypatch.delenv("GYMHUB_READING_EMAIL_URL")
    assert "reading_email" not in member.get("/api/me").json()
    assert member.put(PATH, json=BODY, headers=H).status_code == 403
    assert board.store.get(mail.COLLECTION, UID) is None


def test_scheduled_reminder_and_unsubscribe(board, member):
    store, out = board.store, []
    subscription = subscribe(member)
    prefs = member.get("/api/me").json()["reading_email"]
    assert prefs["enabled"] and prefs["progress"] == PROGRESS and "unsubscribe_key" not in prefs
    doc = store.get(mail.COLLECTION, UID)
    assert doc["due"] == DUE
    assert mail.deliver(store, DUE - 1, out.append, SENDER)["sent"] == 0
    assert mail.deliver(store, DUE, None, "")["preview"] == 1
    assert store.get(mail.COLLECTION, UID) == doc
    assert mail.deliver(store, DUE, out.append, SENDER)["sent"] == 1
    assert store.get(mail.COLLECTION, UID)["due"] == NEXT
    assert mail.deliver(store, DUE, out.append, SENDER)["sent"] == 0
    msg, = out
    assert msg["To"] == "owner@example.com" and msg["From"] == SENDER
    assert "StrideKV" in msg["Subject"]
    body = msg.get_content()
    assert "2 of 3" in body and "One more" in body and "https://gymhub.dev/#/papers/stridekv" in body
    token = doc["unsubscribe_key"]
    assert "https://gymhub.dev/reading/unsubscribe#" + token in body
    assert mail.deliver(store, NEXT, out.append, SENDER)["sent"] == 1
    assert "0 of 3" in out[-1].get_content()
    anon = client(board)
    url = "/reading/unsubscribe"
    assert anon.get(url).status_code == 200
    assert anon.post(url, data={"key": "x" * 43}).status_code == 200
    assert store.get(mail.COLLECTION, UID)["state"] == "on"
    assert anon.post(url, data={"key": token}).status_code == 200
    assert "progress" not in store.get(mail.COLLECTION, UID)
    patch = {"subscription": subscription, "progress": PROGRESS}
    assert member.patch(PATH, headers=H, json=patch).status_code == 409
    assert subscribe(member) != subscription
    assert member.patch(PATH, headers=H, json=patch).status_code == 409
    assert member.delete(PATH, headers=H).json() == {"enabled": False}
    assert mail.deliver(store, NEXT, out.append, SENDER)["sent"] == 0


@pytest.mark.parametrize("change", [{"completed": 3}, {"paper": None}, {"paper": "unlisted"}])
def test_latest_snapshot_suppresses_unneeded_email(board, member, change):
    patch = {"subscription": subscribe(member), "progress": {**PROGRESS, **change}}
    assert member.patch(PATH, headers=H, json=patch).status_code == 200
    out = []
    assert mail.deliver(board.store, DUE, out.append, SENDER)["skipped"] == 1
    assert not out
    assert board.store.get(mail.COLLECTION, UID)["due"] == NEXT


@pytest.mark.parametrize("change", [{"email": "changed@example.com"}, {"status": "disabled"}])
def test_account_no_longer_eligible(board, member, change):
    subscribe(member)
    board.store.set("users", UID, change, merge=True)
    out = []
    assert mail.deliver(board.store, DUE, out.append, SENDER)["skipped"] == 1
    assert not out and board.store.get(mail.COLLECTION, UID)["state"] == "off"


def test_delivery_failure_and_rescheduling_cannot_duplicate(board, member):
    def fail(msg):
        assert "Ready for your next paper?" in msg.get_content()
        raise OSError("lost connection")

    subscribe(member, progress={**PROGRESS, "goal": 0})
    assert mail.deliver(board.store, DUE, fail, SENDER)["failed"] == 1
    subscribe(member, weekday=3)
    assert mail.deliver(board.store, DUE + 86400, fail, SENDER)["skipped"] == 1


def test_unsubscribe_between_query_and_claim(board, member, monkeypatch):
    subscribe(member)
    query = board.store.due_page

    def race(*args, **kwargs):
        page = query(*args, **kwargs)
        member.delete(PATH, headers=H)
        return page

    monkeypatch.setattr(board.store, "due_page", race)
    out = []
    assert mail.deliver(board.store, DUE, out.append, SENDER)["skipped"] == 1
    assert not out


def test_account_export_and_deletion(board, member):
    subscribe(member)
    doc = accounts.export(board.store, UID)[mail.COLLECTION][UID]
    assert doc["progress"] == PROGRESS
    assert "unsubscribe_key" not in doc and "subscription" not in doc
    accounts.delete(board.store, UID)
    assert board.store.get(mail.COLLECTION, UID) is None


def test_worker_dry_run_and_authenticated_delivery(member, monkeypatch, capsys):
    import json
    import sys
    from unittest.mock import MagicMock

    subscribe(member)
    monkeypatch.setattr(mail, "now", lambda: DUE)
    smtp = MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", smtp)
    monkeypatch.setattr(sys, "argv", ["reading_email"])
    mail.main()
    assert json.loads(capsys.readouterr().out)["preview"] == 1
    smtp.assert_not_called()

    monkeypatch.setattr(sys, "argv", ["reading_email", "--send"])
    for name, value in dict(SMTP_HOST="smtp.example.com", SMTP_USER="reader", SMTP_PASSWORD="secret", FROM=SENDER).items():
        monkeypatch.setenv("GYMHUB_READING_" + name, value)
    mail.main()
    output = capsys.readouterr().out
    assert json.loads(output)["sent"] == 1 and "example.com" not in output and "secret" not in output
    assert smtp.call_args.args == ("smtp.example.com", 465)
    connection = smtp.return_value.__enter__.return_value
    connection.login.assert_called_once_with("reader", "secret")
    assert connection.send_message.call_args.args[0]["To"] == "owner@example.com"
    mail.main()
    connection.send_message.assert_called_once()


def test_stop_link_survives_concurrent_edit_but_not_new_consent(board, member, monkeypatch):
    subscribe(member)
    token = board.store.get(mail.COLLECTION, UID)["unsubscribe_key"]
    query = board.store.where

    def edit_after_lookup(collection, field, value):
        rows = query(collection, field, value)
        if collection == mail.COLLECTION and field == "unsubscribe_key" and rows:
            subscribe(member, weekday=4)
        return rows

    monkeypatch.setattr(board.store, "where", edit_after_lookup)
    anon = client(board)
    assert anon.post("/reading/unsubscribe", data={"key": token}).status_code == 200
    assert board.store.get(mail.COLLECTION, UID)["state"] == "off"
    subscribe(member)
    assert anon.post("/reading/unsubscribe", data={"key": token}).status_code == 200
    assert board.store.get(mail.COLLECTION, UID)["state"] == "on"
