"""Other users' code runs only on the compute pool: a runner has no sandbox of its own (#132)."""

import pytest

from gymhub.runner.backends import DirectBackend
from gymhub.store import SqliteStore, now
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)


def _queue(store, job_id, **fields):
    store.set("jobs", job_id, {"gym": "algo", "slug": "merge_intervals", "lang": "python", "action": "test",
                               "status": "queued", "created_at": now(), "uid": "g_1", **fields})


def test_direct_mode_leaves_isolated_jobs_it_would_run_itself(tmp_path, monkeypatch):
    """No board in between to say whose job it is, and no pool: an isolated job stays queued for a
    machine that can isolate it; the owner's own jobs are leased as before."""
    monkeypatch.delenv("GYMHUB_TRUST_JOBS", raising=False)
    store = SqliteStore(tmp_path / "db.sqlite")
    backend = DirectBackend(store, "w")
    _queue(store, "theirs", isolated=True)
    _queue(store, "mine")
    assert backend.lease(["algo"])["id"] == "mine"
    assert backend.lease(["algo"]) is None
    assert store.get("jobs", "theirs")["status"] == "queued"
    monkeypatch.setenv("GYMHUB_TRUST_JOBS", "1")  # local development: run it here anyway
    assert backend.lease(["algo"])["id"] == "theirs"


def test_a_runner_never_reports_a_sandbox(monkeypatch):
    from gymhub.runner.agent import Runner

    monkeypatch.setenv("GYMHUB_EXECUTOR", "local")
    runner = Runner(DirectBackend(SqliteStore(":memory:"), "w"), {}, "w")
    assert runner.capabilities()["sandbox"] is False


@pytest.mark.workers_only
def test_with_workers_only_a_direct_runner_grades_nobody_elses_runs(tmp_path, monkeypatch):
    """A pool bridge on the store's own credentials once took members' runs to grade on its pool; a
    board with workers only (no GYMHUB_POOLS) has each member's own worker grade them instead."""
    monkeypatch.delenv("GYMHUB_TRUST_JOBS", raising=False)
    store = SqliteStore(tmp_path / "db.sqlite")
    backend = DirectBackend(store, "spark-10dc")
    from tests.test_run_on import POOL

    backend.pool = POOL  # it grades on its pool
    _queue(store, "theirs", isolated=True)
    assert backend.lease(["algo"]) is None
    monkeypatch.setenv("GYMHUB_POOLS", "1")  # with the pool on, as before
    assert backend.lease(["algo"])["id"] == "theirs"


@pytest.mark.workers_only
def test_with_workers_only_a_direct_runner_takes_only_admins_runs(tmp_path, monkeypatch):
    """The operator's dispatcher (spark-10dc, on the store's credentials) grades the admins' runs, an
    uploaded gym's too (isolated), and never a member's, isolated or not, whatever its pool can do."""
    monkeypatch.delenv("GYMHUB_TRUST_JOBS", raising=False)
    store = SqliteStore(tmp_path / "db.sqlite")
    store.set("users", "g_admin", {"email": "owner@example.com", "role": "admin"})
    store.set("users", "g_member", {"email": "ann@example.com", "role": "member"})
    backend = DirectBackend(store, "spark-10dc")
    from tests.test_run_on import POOL

    backend.pool = POOL
    _queue(store, "member-isolated", uid="g_member", isolated=True)
    _queue(store, "member-plain", uid="g_member")
    _queue(store, "admin-upload", uid="g_admin", isolated=True)
    assert backend.lease(["algo"])["id"] == "admin-upload"
    assert backend.lease(["algo"]) is None
    assert {store.get("jobs", j)["status"] for j in ("member-isolated", "member-plain")} == {"queued"}


@pytest.mark.workers_only
def test_with_workers_only_members_are_not_offered_a_direct_runner(board):
    import time as _time

    owner, ann = client(board), client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True, "members_can_run": True}, headers=H)
    sign_in(ann, "ann")
    board.store.set("runners", "spark-10dc", {"name": "spark-10dc", "heartbeat_at": _time.time(), "gyms": ["algo"],
                                              "capabilities": {"arch": "x86_64", "gpus": [], "tools": [], "bundles": True}})
    url = "/api/run-targets?gym=algo&slug=p&lang=python"
    assert [c["name"] for c in owner.get(url).json()["choices"]] == ["spark-10dc"]
    assert ann.get(url).json()["choices"] == []
    assert ann.get("/api/runners").json()["runners"] == []
