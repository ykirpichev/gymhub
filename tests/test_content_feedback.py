"""Comments on content become GitHub issues (gymhub/board/feedback.py)."""

import json
from types import SimpleNamespace

import httpx
import pytest

from gymhub.board import feedback
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)


class FakeGitHub:
    """api.github.com for one test: issues by repo, comments by issue."""

    def __init__(self):
        self.issues: dict[str, list[dict]] = {}
        self.comments: list[tuple[str, int, str]] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        parts = request.url.path.strip("/").split("/")  # repos/{owner}/{repo}/issues[/{n}/comments]
        repo = f"{parts[1]}/{parts[2]}"
        issues = self.issues.setdefault(repo, [])
        if request.method == "GET":
            assert request.url.params["labels"] == "content-feedback"
            return httpx.Response(200, json=[i for i in issues if i["state"] == "open"])
        body = json.loads(request.content)
        if len(parts) == 4:
            issue = {"number": 100 + len(issues), "title": body["title"], "body": body["body"], "labels": body["labels"],
                     "state": "open", "html_url": f"https://github.com/{repo}/issues/{100 + len(issues)}"}
            issues.append(issue)
            return httpx.Response(201, json=issue)
        self.comments.append((repo, int(parts[4]), body["body"]))
        return httpx.Response(201, json={"id": 1})

    def hub(self):
        return feedback.GitHub("t", client=httpx.Client(base_url=feedback.API, transport=httpx.MockTransport(self.handler)))


@pytest.fixture()
def hub(monkeypatch):
    fake = FakeGitHub()
    monkeypatch.setattr(feedback, "github", fake.hub)
    monkeypatch.setattr(feedback, "triage", lambda where, body: None)  # no model unless a test sets one
    return fake


def _people(board):
    board.store.set("settings", "auth", {"allowed_domains": ["example.com"]})
    owner, ann = client(board), client(board)
    assert sign_in(owner, "owner").status_code == 200
    assert sign_in(ann, "ann").status_code == 200
    return owner, ann


def _send(c, page="#/gym/algo/p", comment="The example output is wrong: it should be 4", quote="returns 3"):
    return c.post("/api/content-feedback", json={"page": page, "comment": comment, "quote": quote, "title": "Two sum"}, headers=H)


def test_admin_comment_files_an_issue_with_the_place_quote_and_comment(board, hub):
    owner, _ann = _people(board)
    reply = _send(owner)
    assert reply.status_code == 200, reply.text
    data = reply.json()
    assert data["status"] == "filed" and data["repo"] == "ykirpichev/gymhub-gyms" and data["issue"] == 100
    issue = hub.issues["ykirpichev/gymhub-gyms"][0]
    assert issue["labels"] == ["content-feedback"]
    assert "algo/problems/p/" in issue["body"] and "> returns 3" in issue["body"] and "should be 4" in issue["body"]
    assert "#/gym/algo/p" in issue["body"]
    assert "owner@example.com" not in issue["body"] and "Owner" not in issue["body"]  # public repository


def test_second_comment_on_the_same_place_joins_the_open_issue_and_retries_are_ignored(board, hub):
    owner, _ann = _people(board)
    assert _send(owner).json()["status"] == "filed"
    again = _send(owner).json()
    assert again["status"] == "filed" and "already sent" in again["message"]
    other = _send(owner, comment="Also explain why the window shrinks").json()
    assert other["status"] == "commented" and other["issue"] == 100
    assert len(hub.issues["ykirpichev/gymhub-gyms"]) == 1
    assert hub.comments and "window shrinks" in hub.comments[0][2]


def test_markdown_courses_and_pages_go_to_the_platform_repository(board, hub):
    owner, _ann = _people(board)
    flash = _send(owner, page="#/gym/flash-attention/attention_basics").json()
    assert flash["repo"] == "ykirpichev/gymhub"
    assert "gymhub/curricula/flash-attention.gym.md" in hub.issues["ykirpichev/gymhub"][0]["body"]
    plans = _send(owner, page="#/plans/abc", comment="The plan step order is confusing").json()
    assert plans["repo"] == "ykirpichev/gymhub" and plans["location"] == "page:plans"


def test_member_comment_waits_for_an_admin_without_a_model(board, hub):
    owner, ann = _people(board)
    held = _send(ann, comment="Typo in step 2 my email is ann@example.com").json()
    assert held["status"] == "held" and not hub.issues.get("ykirpichev/gymhub-gyms")
    assert ann.get("/api/admin/content-feedback").status_code == 403
    rows = owner.get("/api/admin/content-feedback").json()["comments"]
    assert [r["status"] for r in rows] == ["held"]
    filed = owner.post(f"/api/admin/content-feedback/{rows[0]['id']}", json={"action": "file"}, headers=H).json()
    assert filed["status"] == "filed"
    body = hub.issues["ykirpichev/gymhub-gyms"][0]["body"]
    assert "ann@example.com" not in body and "[email removed]" in body and "a learner" in body
    assert owner.get("/api/admin/content-feedback").json()["comments"] == []


def test_member_comment_the_model_passes_is_filed_with_its_title_and_fix(board, hub, monkeypatch):
    _owner, ann = _people(board)
    verdict = {"file": True, "reason": "real error", "title": "Fix the expected output in Two sum", "fix": "Change 3 to 4.", "model": "claude-haiku"}
    monkeypatch.setattr(feedback, "triage", lambda where, body: verdict)
    data = _send(ann).json()
    assert data["status"] == "filed"
    issue = hub.issues["ykirpichev/gymhub-gyms"][0]
    assert issue["title"] == verdict["title"] and "Change 3 to 4." in issue["body"]


def test_member_comment_the_model_rejects_is_held_and_can_be_dismissed(board, hub, monkeypatch):
    owner, ann = _people(board)
    monkeypatch.setattr(feedback, "triage", lambda where, body: {"file": False, "reason": "a question", "title": "", "fix": "", "model": "m"})
    assert _send(ann, comment="what is a hash map?").json()["status"] == "held"
    row = owner.get("/api/admin/content-feedback").json()["comments"][0]
    assert row["reason"] == "a question"
    assert owner.post(f"/api/admin/content-feedback/{row['id']}", json={"action": "dismiss"}, headers=H).json()["status"] == "dismissed"
    assert not hub.issues.get("ykirpichev/gymhub-gyms")


def test_without_a_token_comments_queue_until_an_admin_files_them(board, hub, monkeypatch):
    owner, _ann = _people(board)
    monkeypatch.setattr(feedback, "github", lambda: None)
    assert _send(owner).json()["status"] == "queued"
    assert owner.post("/api/admin/content-feedback-queued", headers=H).status_code == 400
    fake = FakeGitHub()
    monkeypatch.setattr(feedback, "github", fake.hub)
    filed = owner.post("/api/admin/content-feedback-queued", headers=H).json()["filed"]
    assert [f["status"] for f in filed] == ["filed"] and fake.issues["ykirpichev/gymhub-gyms"]


def test_uploaded_gyms_keep_comments_on_the_board(board, hub):
    owner, _ann = _people(board)
    board.store.set("gyms", "mine", {"title": "Mine", "source": "bundle", "owner_uid": "2"})
    assert _send(owner, page="#/gym/mine/p").json()["status"] == "kept"
    assert not hub.issues


def test_members_have_a_daily_limit(board, hub, monkeypatch):
    _owner, ann = _people(board)
    monkeypatch.setattr(feedback, "MEMBER_DAILY", 2)
    assert _send(ann, comment="first one").status_code == 200
    assert _send(ann, comment="second one").status_code == 200
    assert _send(ann, comment="third one").status_code == 429


def test_triage_parses_the_model_reply_and_survives_failures():
    where = feedback.locate("#/gym/algo/p", None)
    body = feedback.Comment(page="#/gym/algo/p", comment="wrong output")
    model = SimpleNamespace(id="claude-haiku")
    good = lambda *a, **k: SimpleNamespace(text='Sure: {"file": true, "reason": "r", "title": "T", "fix": "F"}')  # noqa: E731
    assert feedback.triage(where, body, model=model, complete=good) == {"file": True, "reason": "r", "title": "T", "fix": "F", "model": "claude-haiku"}

    def broken(*a, **k):
        raise RuntimeError("down")

    assert feedback.triage(where, body, model=model, complete=broken) is None
    assert feedback.triage(where, body, model=model, complete=lambda *a, **k: SimpleNamespace(text="no json")) is None


def test_locate_sanitizes_odd_pages():
    assert feedback.locate("#/gym/x y/-->", None)["location"] == "page:gym"
    assert feedback.locate("", None)["location"] == "page:home"
    assert feedback.locate("#/gym/flash-attention/study/ch2", None)["where"] == "study reader, chapter ch2"
