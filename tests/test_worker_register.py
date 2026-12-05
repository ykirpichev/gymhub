"""The worker container's first start (deploy/worker/entrypoint.sh): a one-time code from "Add a worker"
becomes a worker token in ~/.config/gymhub (gymhub/runner/register.py)."""

import io
import urllib.error

import pytest

from gymhub.runner import register
from tests.test_registration import H, _member, board, client  # noqa: F401  (fixtures)


def _through(board_client, monkeypatch):  # noqa: F811
    """register() posts to the test board instead of the network."""

    def post(api, code, host=None, timeout=30):
        reply = board_client.post("/v1/register", json={"code": code, "host": host or "box"})
        if reply.status_code != 200:
            raise urllib.error.HTTPError(api, reply.status_code, "refused", {}, io.BytesIO(reply.content))
        return reply.json()

    monkeypatch.setattr(register, "register", post)


def test_a_code_becomes_a_token_once(board, tmp_path, monkeypatch):  # noqa: F811
    _owner, ann = _member(board)
    code = ann.post("/api/my/workers/registration", json={"name": "home-4090"}, headers=H).json()["code"]
    _through(client(board), monkeypatch)
    monkeypatch.setattr(register, "CONFIG", tmp_path / "gymhub")
    assert register.main(["--api", "http://board", "--code", code]) == 0
    token_file = tmp_path / "gymhub" / "worker-token"
    token = token_file.read_text().strip()
    assert token.startswith("gw_") and token_file.stat().st_mode & 0o077 == 0
    assert (tmp_path / "gymhub" / "worker-name").read_text().strip() == "home-4090"
    worker = client(board)
    worker.headers.update({"Authorization": f"Bearer {token}"})
    assert worker.post("/v1/worker/heartbeat", json={"capabilities": {"image": "worker:cpu"}}).status_code == 200
    mine = ann.get("/api/my/workers").json()["workers"]
    assert [(w["name"], w["kind"], w["capabilities"]["image"]) for w in mine] == [("home-4090", "worker", "worker:cpu")]
    # A restart keeps the registration: the code is not used again.
    assert register.main(["--api", "http://board", "--code", code]) == 0
    # A fresh machine with a used code is refused, and says why.
    token_file.unlink()
    assert register.main(["--api", "http://board", "--code", code]) == register.EXIT_REFUSED


def test_nothing_to_register_with(tmp_path, monkeypatch):
    monkeypatch.setattr(register, "CONFIG", tmp_path)
    monkeypatch.delenv("GYMHUB_API", raising=False)
    monkeypatch.delenv("GYMHUB_CODE", raising=False)
    assert register.main([]) == register.EXIT_REFUSED


def test_a_bridge_token_is_labelled(board):  # noqa: F811
    owner, _ann = _member(board)
    created = owner.post("/api/workers", json={"name": "pool-bridge", "kind": "bridge"}, headers=H).json()
    assert created["token"].startswith("gw_") and "api_url" in created
    assert [w["kind"] for w in owner.get("/api/workers").json()["workers"]] == ["bridge"]
    assert owner.post("/api/workers", json={"name": "x", "kind": "other"}, headers=H).status_code == 422


def test_an_old_token_wins_over_a_new_code_and_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(register, "CONFIG", tmp_path)
    (tmp_path / "worker-token").write_text("old-token\n")
    monkeypatch.setattr(register, "register", lambda *a, **k: pytest.fail("must not register again"))
    assert register.main(["--api", "https://gymhub.dev", "--code", "NEW1-CODE"]) == 0
    assert (tmp_path / "worker-token").read_text() == "old-token\n"
    assert "docker volume rm gymhub-worker" in capsys.readouterr().err
