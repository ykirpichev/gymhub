"""What a public board can cost under attack (gymhub/guard.py, deploy/killswitch)."""

import base64
import importlib.util
import json
from pathlib import Path

import pytest

from gymhub import guard
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)
from tests.test_poll_cost import CountingStore

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.request_limits
def test_each_caller_gets_a_request_limit(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_REQUESTS_PER_MINUTE", "5")
    ann = client(board)
    sign_in(ann, "owner")
    codes = [ann.get("/api/me").status_code for _ in range(6)]
    assert codes[:4] == [200] * 4 and codes[-1] == 429  # the sign-in was the first request
    stranger = client(board)
    assert stranger.get("/api/auth/config").status_code == 200  # another caller has its own allowance


@pytest.mark.request_limits
def test_junk_writes_from_strangers_read_nothing(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_ANON_WRITES_PER_MINUTE", "3")
    counter = CountingStore(board.store)
    monkeypatch.setattr(board, "store", counter)
    stranger = client(board)
    codes = [stranger.post("/api/jobs", json={}, headers=H).status_code for _ in range(50)]
    assert codes[:3] == [401] * 3 and set(codes[3:]) == {429}
    assert counter.reads == 0 and counter.writes == 0


def test_the_store_counts_what_it_costs(tmp_path):
    from gymhub.store import SqliteStore

    fuse = guard.Fuse(lambda: None)
    store = guard.Metered(SqliteStore(tmp_path / "db.sqlite"), fuse)
    store.set("a", "1", {"x": 1})
    store.set("a", "2", {"x": 1})
    store.get("a", "1")
    assert len(store.where("a", "x", 1)) == 2
    store.where("a", "x", 9)  # an empty query is still a read
    store.transact("a", "3", lambda doc: {"x": 2})
    assert fuse.pending["reads"] == 1 + 2 + 1 + 1 and fuse.pending["writes"] == 3


def _member(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True}, headers=H)
    ann = client(board)
    assert sign_in(ann, "ann").status_code == 200
    return owner, ann


def test_the_board_rests_after_a_daily_limit_but_admins_keep_working(board, monkeypatch):
    owner, ann = _member(board)
    monkeypatch.setenv("GYMHUB_DAILY_READS", "5")
    board.fuse.flush()
    assert board.fuse.resting and "Firestore reads" in board.fuse.reason
    reply = ann.get("/api/me")
    assert reply.status_code == 503 and reply.json()["resting"]
    assert ann.get("/").status_code == 503 and "resting" in ann.get("/").text
    assert client(board).get("/api/auth/config").status_code == 200  # the sign-in page still knows what it is
    assert owner.get("/api/me").status_code == 200
    report = owner.get("/api/admin/users").json()["guard"]
    assert report["resting"] and report["used"]["reads"] > 5
    # another instance learns it from the shared document at its next flush
    other = guard.Fuse(lambda: board.store)
    other.add("requests", 1)
    other.flush()
    assert other.resting

    monkeypatch.setenv("GYMHUB_DAILY_READS", str(report["used"]["reads"] + 1000))
    assert owner.post("/api/admin/guard/resume", headers=H).json()["resting"] is False
    assert ann.get("/api/me").status_code == 200


def test_a_members_machine_waits_while_the_board_rests(board, monkeypatch):
    owner, ann = _member(board)
    owner.put("/api/admin/settings", json={"open_signup": True, "members_can_run": True}, headers=H)
    tokens = {}
    for who, c in (("owner", owner), ("ann", ann)):
        code = c.post("/api/my/workers/registration", json={"name": who}, headers=H)
        assert code.status_code == 200, code.text
        tokens[who] = client(board).post("/v1/register", json={"code": code.json()["code"], "name": who}).json()["token"]
    monkeypatch.setenv("GYMHUB_DAILY_WRITES", "1")
    board.fuse.flush()
    assert board.fuse.resting
    assert client(board).post("/v1/worker/lease", json={"gyms": []}).status_code == 401
    for who in tokens:
        machine = client(board)
        machine.headers.update({"Authorization": f"Bearer {tokens[who]}"})
        for action in ("heartbeat", "lease"):
            response = machine.post("/v1/worker/" + action, json={"gyms": ["algo"]})
            assert response.status_code == 200
            reply = response.json()
            if who == "owner":
                assert not reply.get("resting")
            else:
                assert reply["resting"] and reply["job"] is None and not reply["can_publish"]
                assert min(reply["poll_ms"], reply["heartbeat_ms"]) >= 300_000
                assert "worker" not in reply
        if who == "ann":
            assert machine.post("/v1/worker/progress", json={"gym": "algo", "data": {}}).status_code == 503


@pytest.mark.workers_only
def test_production_paused_polls_leave_queued_work_untouched_until_reset(board, monkeypatch):
    from tests.test_sharing import JOB, _lease, _setup

    _, ann, _, machine, _ = _setup(board)
    job_id = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    monkeypatch.setenv("GYMHUB_DAILY_READS", "100000")
    board.store.set(guard.USAGE, guard.today(), {"reads": 100001})
    board.fuse.flush()
    assert board.fuse.resting
    before = board.fuse.pending.copy()
    for _ in range(5):
        for route in ("heartbeat", "lease"):
            reply = machine.post("/v1/worker/" + route, json={"gyms": ["algo"]})
            assert reply.status_code == 200  # a 503 would trigger five attempts per poll
            assert reply.json()["resting"] and reply.json()["job"] is None
    # Authentication is already warm. No new queue scans or heartbeat writes.
    for kind in ("reads", "writes"):
        assert board.fuse.pending[kind] == before[kind]
    assert board.store.get("jobs", job_id)["status"] == "queued"
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    assert _lease(machine)["id"] == job_id
    assert not board.fuse.resting


def test_too_many_requests_asks_the_kill_switch_once(board, monkeypatch):
    closed = []
    monkeypatch.setattr(guard, "close", lambda reason: closed.append(reason) or True)
    monkeypatch.setenv("GYMHUB_DAILY_REQUESTS", "3")
    c = client(board)
    for _ in range(5):
        c.get("/api/auth/config")
    board.fuse.flush()
    board.fuse.add("requests", 10)
    board.fuse.flush()
    assert board.fuse.resting and len(closed) == 1 and "requests" in closed[0]


def test_close_needs_a_topic_and_names_the_board_and_its_workers(monkeypatch):
    monkeypatch.delenv("GYMHUB_GUARD_TOPIC", raising=False)
    assert guard.close("test") is False
    sent = []

    class Session:
        def __init__(self, _credentials):
            pass

        def post(self, url, json, timeout):
            sent.append((url, json))

            class Reply:
                def raise_for_status(self):
                    pass
            return Reply()

    import google.auth
    import google.auth.transport.requests as transport

    monkeypatch.setattr(google.auth, "default", lambda scopes: (None, "p"))
    monkeypatch.setattr(transport, "AuthorizedSession", Session)
    monkeypatch.setenv("GYMHUB_GUARD_TOPIC", "projects/p/topics/gymhub-guard")
    monkeypatch.setenv("K_SERVICE", "gymhub-board-workers")
    assert guard.close("too many") is True
    url, body = sent[0]
    assert url == "https://pubsub.googleapis.com/v1/projects/p/topics/gymhub-guard:publish"
    message = json.loads(base64.b64decode(body["messages"][0]["data"]))
    assert message["close"] == ["gymhub-board", "gymhub-board-workers"]


def test_open_signup_has_a_daily_limit_then_a_waitlist(board, monkeypatch):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True, "signups_per_day": 1}, headers=H)
    ann, eve = client(board), client(board)
    assert sign_in(ann, "ann").status_code == 200
    waiting = sign_in(eve, "eve")
    assert waiting.status_code == 403 and "waitlist" in waiting.json()["detail"]
    assert eve.get("/api/me").status_code == 401
    assert sign_in(eve, "eve").status_code == 403  # still waiting today
    users = {user["email"]: user for user in owner.get("/api/admin/users").json()["users"]}
    assert users["eve@example.com"]["status"] == "waiting"
    assert owner.get("/api/admin/users").json()["guard"]["signups"] == 1
    # a later day with room lets them in by themselves
    monkeypatch.setattr(guard, "today", lambda: "29991231")
    assert sign_in(eve, "eve").status_code == 200
    assert eve.get("/api/me").status_code == 200


def test_admins_can_approve_every_new_account(board):
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True, "approve_signups": True}, headers=H)
    ann = client(board)
    assert sign_in(ann, "ann").status_code == 403
    uid = next(user["uid"] for user in owner.get("/api/admin/users").json()["users"] if user["email"] == "ann@example.com")
    assert owner.post(f"/api/admin/users/{uid}", json={"status": "active"}, headers=H).status_code == 200
    assert sign_in(ann, "ann").status_code == 200
    # invited people skip the waitlist
    code = owner.post("/api/admin/invites", json={"email": "bob@school.edu"}, headers=H).json()["code"]
    assert sign_in(client(board), "bob", invite=code).status_code == 200


# ---- the kill switch (deploy/killswitch/main.py) --------------------------------------------------------


def _killswitch():
    spec = importlib.util.spec_from_file_location("killswitch_main", REPO / "deploy" / "killswitch" / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENV = {"GUARD_SERVICES": "gymhub-board,gymhub-board-workers", "GUARD_PROJECT": "p", "GUARD_REGION": "r", "GUARD_AT": "1"}


def test_the_kill_switch_closes_at_the_budget_and_on_a_boards_request():
    ks = _killswitch()
    assert ks.decide({"costAmount": 4.9, "budgetAmount": 5}, ENV) == []
    assert ks.decide({"costAmount": 5.0, "budgetAmount": 5}, ENV) == ["gymhub-board", "gymhub-board-workers"]
    assert ks.decide({"close": ["gymhub-board", "something-else"]}, ENV) == ["gymhub-board"]
    assert ks.decide({"budgetAmount": 5}, ENV) == []

    calls = []

    class Reply:
        def __init__(self, status=200, body=None):
            self.status_code, self._body = status, body or {}

        def raise_for_status(self):
            assert self.status_code < 400

        def json(self):
            return self._body

    class Session:
        def get(self, url, timeout):
            calls.append(("get", url))
            return Reply(404) if url.endswith("-workers") else Reply(body={"ingress": "INGRESS_TRAFFIC_ALL"})

        def patch(self, url, params, json, timeout):
            calls.append(("patch", url, params, json))
            return Reply()

    message = {"data": base64.b64encode(json.dumps({"costAmount": 6, "budgetAmount": 5}).encode()).decode()}
    assert ks.handle(message, ENV, Session()) == ["gymhub-board: closed", "gymhub-board-workers: no such service"]
    assert calls[1] == ("patch", "https://run.googleapis.com/v2/projects/p/locations/r/services/gymhub-board",
                        {"updateMask": "ingress"}, {"ingress": "INGRESS_TRAFFIC_INTERNAL_ONLY"})
    assert ks.handle({"data": base64.b64encode(b'{"costAmount": 1, "budgetAmount": 5}').decode()}, ENV, Session()) == []


def test_open_signup_lets_in_the_first_n_accounts_then_a_waitlist(board, monkeypatch):
    owner = client(board)
    sign_in(owner, "owner")  # admins never count
    assert owner.get("/api/admin/users").json()["settings"]["signups_total"] == 50  # the default
    owner.put("/api/admin/settings", json={"open_signup": True, "signups_total": 1}, headers=H)
    ann, eve = client(board), client(board)
    assert sign_in(ann, "ann").status_code == 200
    waiting = sign_in(eve, "eve")
    assert waiting.status_code == 403 and "waitlist" in waiting.json()["detail"]
    reply = owner.get("/api/admin/users").json()
    assert reply["settings"]["signups_so_far"] == 1
    assert reply["guard"]["signups"] == 1  # the day's count is not spent by a refused account
    # unlike the daily limit, a later day does not make room
    monkeypatch.setattr(guard, "today", lambda: "29991231")
    assert sign_in(eve, "eve").status_code == 403
    # raising the limit does
    owner.put("/api/admin/settings", json={"open_signup": True, "signups_total": 2}, headers=H)
    monkeypatch.setattr(guard, "today", lambda: "29991230")
    assert sign_in(eve, "eve").status_code == 200
    # an admin can always let someone in, and invites skip the waitlist
    code = owner.post("/api/admin/invites", json={"email": "bob@school.edu"}, headers=H).json()["code"]
    assert sign_in(client(board), "bob", invite=code).status_code == 200


def test_bounded_pages_count_documents_and_empty_queries(tmp_path):
    from gymhub.store import SqliteStore

    fuse = guard.Fuse(lambda: None)
    store = guard.Metered(SqliteStore(tmp_path / "pages.db"), fuse)
    for n in range(3):
        store.set("items", str(n), {"due": n, "kind": "item"})
    first = store.id_page("items", limit=2)
    second = store.id_page("items", limit=2, after=first["next"])
    assert len(second["items"]) == 1 and fuse.pending["reads"] == 3
    store.id_page("empty", limit=2)
    store.due_page("items", {"kind": "item"}, "due", 2, limit=3)
    store.due_page("items", {"kind": "absent"}, "due", 2, limit=3)
    assert fuse.pending["reads"] == 3 + 1 + 3 + 1 and fuse.pending["writes"] == 3


def test_daily_report_groups_reads_by_route_without_ids_or_queries(board):
    owner = client(board)
    sign_in(owner, "owner")
    for name in ["private-job-123", "private-job-456"]:
        assert owner.get(f"/api/jobs/{name}?token=never-save-this").status_code == 404
    board.fuse.flush()
    report = board.fuse.report()
    routes = report["by_route"]
    assert routes["GET /api/jobs/{job_id}"]["reads"] >= 2, routes
    row = routes["GET /api/jobs/{job_id}"]
    assert row["requests"] == 2 and row["reads_per_request"] == row["reads"] / 2
    assert routes["POST /api/auth/google"]["writes"] > 0
    assert "private-job" not in json.dumps(routes) and "never-save" not in json.dumps(routes)
    for kind in ("reads", "writes"):
        assert sum(row[kind] for row in routes.values()) == report["used"][kind]


def test_route_counts_merge_between_instances_and_reset_at_midnight(board, monkeypatch):
    first, second = board.fuse, guard.Fuse(lambda: board.store)
    owner = client(board)
    sign_in(owner, "owner")
    owner.get("/api/runners")
    first.flush()
    counts = first.report()["by_route"]["GET /api/runners"]
    second.add("reads", 7)
    second.flush()
    assert second.report()["by_route"]["GET /api/runners"] == counts
    assert second.report()["by_route"]["Background"]["reads"] >= 7
    second.add("reads", 100)
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    second.flush()
    assert second.report()["by_route"] == {}


def test_cold_instance_honors_existing_stop_and_recovers_on_first_member_request_at_midnight(board, monkeypatch):
    _, ann = _member(board)
    monkeypatch.setenv("GYMHUB_DAILY_READS", "1000")
    day = guard.today()
    board.store.set(guard.USAGE, day, {"extra": 1, "reads": 20162, "resting": True})
    monkeypatch.setattr(board, "fuse", guard.Fuse(lambda: board.store))
    board._restore_daily_limits()
    assert ann.get("/api/home?view=practice").status_code == 503
    assert board.store.get(guard.USAGE, day)["extra"] == 1
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    assert ann.get("/api/home?view=practice").status_code == 200
    assert not board.fuse.resting and board.fuse.report()["extra"] == 0
    assert board.store.get(guard.USAGE, day)["resting"]


@pytest.mark.parametrize("matches, reads", [(0, 1), (1, 1), (1000, 1), (1001, 2)])
def test_metered_count_query(matches, reads):
    from unittest.mock import Mock

    inner = Mock()
    inner.count_where.return_value = matches
    fuse = guard.Fuse(lambda: inner)
    assert guard.Metered(inner, fuse).count_where("problems", "gym", "algo") == matches
    assert fuse.pending["reads"] == reads


def _pause_staging(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    board.store.set(guard.USAGE, guard.today(), {"reads": 25332, "extra": 1, "resting": True})
    board._restore_daily_limits()
    assert board.fuse.staging_paused()


def test_staging_paused_polls_and_navigation_do_no_store_work(board, monkeypatch):
    owner, ann = _member(board)
    token = owner.post("/api/workers", json={"name": "box"}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    _pause_staging(board, monkeypatch)
    board.fuse.flushed_at -= 600
    before = board.fuse.pending.copy()
    for _ in range(20):
        lease = machine.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()
        assert lease["resting"] and lease["job"] is None and lease["poll_ms"] >= 30000
        beat = machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]}).json()
        assert beat["resting"] and not beat["can_publish"] and "worker" not in beat
    for who in (owner, ann):
        assert who.get("/api/home").status_code == 503
        assert who.get("/healthz").status_code == 200
        assert who.post("/api/jobs", json={}, headers=H).status_code == 503
    for path in ("/v1/register", "/v1/worker/catalog", "/api/auth/google",
                 "/api/env/hosted-worker/poll", "/api/env/hosted/s/r/v1/chat/completions"):
        assert machine.post(path, json={}).status_code == 503
    for kind in ("reads", "writes"):
        assert board.fuse.pending[kind] == before[kind]
    assert board.fuse.pending["requests"] >= before["requests"] + 40
    assert board.fuse.totals["extra"] == 1
    assert not board.fuse.due()
    board.fuse.flushed_at -= 301
    assert board.fuse.due()
    assert machine.post("/v1/worker/lease", json={}).json()["resting"]
    assert board.fuse.totals["extra"] == 1 and not board.fuse.due()


def test_staging_defers_catalog_until_first_request_on_new_day(board, monkeypatch):
    _pause_staging(board, monkeypatch)
    calls = []
    for name in ("_seed_courses_at_start", "publish_env_tasks", "_prune_runners_at_start"):
        monkeypatch.setattr(board, name, lambda name=name: calls.append(name))
    board._start_catalog()
    assert client(board).get("/").status_code == 503 and not calls
    monkeypatch.setattr(guard, "today", lambda: "29990101")
    for _ in range(2):
        assert client(board).get("/healthz").status_code == 200
    assert calls == ["_seed_courses_at_start", "publish_env_tasks", "_prune_runners_at_start"]
    assert not board.fuse.resting and board.fuse.report()["extra"] == 0


def test_staging_paused_lease_can_finish_but_cannot_be_stolen(board, monkeypatch):
    from tests.test_sharing import JOB, _lease, _setup

    owner, ann, _, machine, _ = _setup(board)
    ann.post("/api/jobs", json=JOB, headers=H)
    job = _lease(machine)
    _pause_staging(board, monkeypatch)
    path = f"/v1/worker/jobs/{job['id']}/complete"
    body = {"lease_id": job["lease_id"], "final": {"status": "done", "ok": True}}
    assert client(board).post(path, json=body).status_code == 401
    assert machine.post(path, json={**body, "lease_id": "wrong"}).status_code == 409
    assert machine.post(path, json=body).status_code == 200
    assert ann.post("/api/admin/guard/resume", headers=H).status_code == 403
    assert board.fuse.totals["extra"] == 1
    assert owner.post("/api/admin/guard/resume", headers=H).json()["resting"] is False
    assert owner.get("/api/me").status_code == 200


def test_staging_flushes_read_bursts_and_keeps_request_protection(monkeypatch):
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    fuse = guard.Fuse(lambda: None)
    fuse.add("reads", 100)
    assert fuse.due()
    fuse = guard.Fuse(lambda: None)
    fuse.resting = True
    fuse.add("requests", 500)
    assert fuse.due()


@pytest.mark.parametrize("staging", [False, True])
def test_batches_only_quiet_traffic_away_from_daily_limits(monkeypatch, staging):
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-" if staging else "")
    monkeypatch.setenv("GYMHUB_DAILY_READS", "100000")
    fuse = guard.Fuse(lambda: None)
    fuse.flushed_at -= 61
    fuse.add("requests", 2)
    assert not fuse.due()
    assert fuse.due(active=True) is staging
    fuse.totals = {"reads": 99998}
    assert fuse.due()
    fuse.totals = {}
    fuse.resting = True
    assert fuse.due() == (not staging)  # paused staging already waits 15 minutes
    fuse.resting = False
    fuse.day = "yesterday"
    assert fuse.due()
    fuse.day = guard.today()
    for kind, threshold in guard.IDLE_BATCH.items():
        fuse.add(kind, threshold)
        assert fuse.due()
        fuse.add(kind, -threshold)
    assert not fuse.due()
    fuse.flushed_at -= 540
    assert not fuse.due()
    fuse.flushed_at -= 300
    assert fuse.due()


@pytest.mark.parametrize("route", ["member", "lease", "heartbeat"])
def test_staging_rechecks_remote_stop_before_leaving_idle(board, monkeypatch, route):
    from tests.test_sharing import JOB, _setup

    _, ann, _, machine, _ = _setup(board)
    job_id = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    board.fuse.flush()
    other = guard.Fuse(lambda: board.store)
    other.add("writes", 5001)
    other.flush()
    assert other.resting and not board.fuse.resting
    board.fuse.flushed_at -= 61
    assert not board.fuse.due()
    if route == "member":
        assert ann.get("/api/home").status_code == 503
    else:
        reply = machine.post("/v1/worker/" + route, json={"gyms": ["algo"]})
        assert reply.status_code == 200 and reply.json()["resting"]
    assert board.fuse.staging_paused()
    assert board.store.get("jobs", job_id)["status"] == "queued"


def test_staging_shutdown_persists_quiet_batch_once(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    board.fuse.flush()
    before = board.fuse.totals["requests"]
    board.fuse.add("requests", 7)
    assert not board.fuse.due()
    board._flush_metrics_at_exit()
    saved = board.store.inner.inner.get(guard.USAGE, guard.today())
    assert saved["requests"] == before + 7
    board._flush_metrics_at_exit()
    assert board.store.inner.inner.get(guard.USAGE, guard.today()) == saved


def test_route_average_includes_zero_read_requests_and_excludes_legacy_traffic(board):
    key = "GET /api/version"
    board.store.set(guard.USAGE, guard.today(), {"by_route": {key: {"reads": 100, "writes": 0}}})
    c = client(board)
    for _ in range(2):
        assert c.get("/api/version").status_code == 200
        board.fuse.flush()
    row = board.fuse.report()["by_route"][key]
    assert row["reads"] == 100 and row["requests"] == 2 and row["reads_per_request"] == 0
