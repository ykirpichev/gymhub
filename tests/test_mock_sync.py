"""Only the learner who enabled sync can merge or erase a round's summaries."""
import subprocess
from pathlib import Path

import pytest

from gymhub import accounts
from gymhub.board import mocks
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401
from tests.test_ui import live_board  # noqa: F401

GYM = "usaaio-round-1"
URL = "/api/gyms/" + GYM + "/mock-plan"


def paper(name="a", started=1):
    spec = mocks.papers(GYM)[name]
    results = dict.fromkeys(spec.questions + spec.coding, "pass")
    results[spec.questions[0]] = "miss"
    results[spec.coding[0]] = "pending"
    return dict(paper=name, started=started, at=started+1, version=spec.version, results=results)


def payload(*history, who="bob", **fields):
    return {"uid": UIDS[who], "epoch": None, "history": list(history), "practice": {}, **fields}


def test_account_boundary_and_erasure(board, people):
    _gym(board, GYM, visibility="private")
    user = people["bob"]
    body = payload(paper())
    assert client(board).post(URL, headers=H, json=body).status_code == 401
    assert user.post(URL, headers=H, json=body).status_code == 404
    _gym(board, GYM, visibility="public")
    _gym(board, "usaaio-round-2", visibility="public")
    result = user.post(URL, headers=H, json=body).json()
    assert result["history"][0]["points"] == 142.5
    assert result["history"][0]["passed"] == 7
    assert user.post(URL.replace("-1/", "-2/"), headers=H, json=payload()).json()["history"] == []
    for who in ("ann", "owner"):
        other = people[who]
        assert other.post(URL, headers=H, json=body).status_code == 403
        assert other.request("DELETE", URL, headers=H, json={"uid":UIDS["bob"]}).status_code == 403
        assert other.post(URL, headers=H, json=payload(who=who)).json()["history"] == []
    assert len(accounts.export(board.store, UIDS["bob"])["mock_history"]) == 2
    assert user.request("DELETE", URL, headers=H, json={"uid":UIDS["bob"]}).status_code == 200
    body["epoch"] = result["epoch"]
    assert user.post(URL, headers=H, json=body).status_code == 409
    assert user.post(URL, headers=H, json=payload()).json()["history"] == []
    assert user.post(URL, headers=H, json=body).status_code == 409
    accounts.delete(board.store, UIDS["bob"])
    assert not board.store.where("mock_history", "uid", UIDS["bob"])


def test_validation_and_merge(board, people):
    _gym(board, GYM, visibility="public")

    def send(body):
        return people["bob"].post(URL, headers=H, json=body)

    form = mocks.papers(GYM)["a"]
    q, code = form.questions[0], form.coding[0]
    for change in [dict(results={}), dict(points=150), dict(code="print(1)"), dict(answers={}),
                   dict(version=3), dict(at=0), dict(started=50), dict(at=8_000_000_000_000_000),
                   dict(results={**paper()["results"], q:"pending"})]:
        assert send(payload({**paper(), **change})).status_code in (400, 422)
    assert send(payload(practice={"chat":{"ok":True,"at":10}})).status_code == 400
    assert send(payload(*[paper(started=i) for i in range(1,15)])).status_code == 422
    first = send(payload(paper())).json()
    epoch = first["epoch"]
    assert len(send(payload(paper("b"), epoch=epoch)).json()["history"]) == 2
    final = paper()
    final["results"][code] = "pass"
    assert send(payload(final, epoch=epoch, practice={q:dict(at=10,ok=True)})).json()["practice"][q]["ok"]
    old = send(payload(paper(), epoch=epoch, practice={q:dict(at=8,ok=False)})).json()
    assert old["practice"][q] == {"ok":True, "at":10}
    assert next(r for r in old["history"] if r["paper"]=="a")["passed"] == 8
    latest = send(payload(*[paper(started=i) for i in range(31,43)], epoch=epoch)).json()
    assert [r["started"] for r in latest["history"]] == list(range(42,30,-1))
    assert not latest["practice"]


@pytest.mark.parametrize("live_board", ["diagnostic","round2"], indirect=True)
def test_sync_browser(live_board, request):
    base, _ = live_board
    gym = "usaaio-round-2" if request.node.callspec.params["live_board"] == "round2" else GYM
    subprocess.run(["node", str(Path(__file__).parent / "ui/check_mock_sync.cjs"), base, gym], check=True, timeout=120)
