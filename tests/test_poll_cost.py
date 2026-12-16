"""An idle machine polling for work should cost less than the daily idle read budget."""

from gymhub.store import SqliteStore
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401  (fixture)


class CountingStore:
    """Wraps a store and counts reads (documents fetched; an empty query still costs one)."""

    def __init__(self, inner: SqliteStore):
        self.inner, self.reads, self.writes = inner, 0, 0

    def get(self, *args, **kwargs):
        self.reads += 1
        return self.inner.get(*args, **kwargs)

    def where(self, *args, **kwargs):
        rows = self.inner.where(*args, **kwargs)
        self.reads += max(1, len(rows))
        return rows

    def recent(self, *args, **kwargs):
        rows = self.inner.recent(*args, **kwargs)
        self.reads += max(1, len(rows))
        return rows

    def set(self, *args, **kwargs):
        self.writes += 1
        return self.inner.set(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def test_idle_polls_cost_about_one_read(board, monkeypatch):
    import gymhub.board.workers as workers

    owner = client(board)
    sign_in(owner, "owner")
    token = owner.post("/api/workers", json={"name": "box"}, headers=H).json()["token"]
    machine = client(board)
    machine.headers.update({"Authorization": f"Bearer {token}"})
    machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": {"gpus": [], "tools": []}})
    machine.post("/v1/worker/lease", json={"gyms": ["algo"]})  # warm the caches
    counter = CountingStore(board.store)
    monkeypatch.setattr(board, "store", counter)
    for _ in range(20):
        assert machine.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()["job"] is None
    assert counter.reads / 20 <= 1.2, f"{counter.reads / 20:.1f} reads per idle poll"
    assert counter.writes == 0
    # heartbeats write the machine's status only when it changes (or every few minutes), last_seen too
    before, reads = counter.writes, counter.reads
    for _ in range(5):
        machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]})
    assert counter.writes - before == 1  # once: unlike the first heartbeat, these send no capabilities
    assert counter.reads == reads
    for _ in range(5):
        machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]})
    assert counter.writes - before == 1
    machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "busy": "job-1"})
    assert counter.writes - before == 2
    del workers


# ---- a public board: costs that must not grow with the number of members, gyms or machines ----------

import time  # noqa: E402

import pytest  # noqa: E402

from tests.test_sharing import JOB, _lease, _setup  # noqa: E402


def _counting(board, monkeypatch):
    counter = CountingStore(board.store)
    for name in ("where_all", "recent_where", "where_contains"):
        def counted(*args, _name=name, **kwargs):
            rows = getattr(counter.inner, _name)(*args, **kwargs)
            counter.reads += max(1, len(rows))
            return rows
        setattr(counter, name, counted)
    monkeypatch.setattr(board, "store", counter)
    return counter


def test_home_and_polls_read_little_however_big_the_catalog(board, monkeypatch):
    for n in range(300):  # a big catalog: the Home page used to read every exercise of every gym
        board.store.set("problems", f"algo__q{n}", {"gym": "algo", "slug": f"q{n}", "title": "Q", "langs": ["python"], "order": n})
    for n in range(150):  # and everyone's jobs
        board.store.set("jobs", f"other{n}", {"gym": "algo", "slug": "p", "problem": "algo__p", "uid": f"g_x{n}", "isolated": True,
                                            "action": "test", "status": "done", "created_at": time.time() - n})
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True, "members_can_run": True}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    first = ann.get("/api/home").json()
    assert len(first["gyms"][0]["problem_list"]) == 301
    counter = _counting(board, monkeypatch)
    for path, most in [("/api/home", 6), ("/api/overview", 6), ("/api/runners", 2), ("/api/gyms/algo", 6),
                       ("/api/gyms/algo/problems/p", 10)]:
        before = counter.reads
        assert ann.get(path).status_code == 200
        assert counter.reads - before <= most, f"{path}: {counter.reads - before} reads"


def test_the_catalog_cache_sees_this_instances_writes(board):
    owner = client(board)
    sign_in(owner, "owner")
    assert [p["slug"] for p in owner.get("/api/gyms/algo").json()["problems"]] == ["p"]
    board.store.set("problems", "algo__new", {"gym": "algo", "slug": "new", "title": "New", "langs": ["python"], "order": 1})
    assert [p["slug"] for p in owner.get("/api/gyms/algo").json()["problems"]] == ["p", "new"]


@pytest.mark.workers_only
def test_an_idle_workers_polls_read_nothing_until_its_owner_works(board, monkeypatch):
    import gymhub.board.workers as workers

    _owner, ann, bob, machine, worker_id = _setup(board)
    reply = machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]}).json()
    assert reply["poll_ms"] == workers.IDLE_POLL_MS and reply["heartbeat_ms"] == workers.IDLE_HEARTBEAT_MS
    _lease(machine)  # the first idle lease still looks at the queue (and then every IDLE_LEASE_CHECK_SECONDS)
    bob.post("/api/jobs", json=JOB, headers=H)  # someone else working does not wake Ann's machine
    counter = _counting(board, monkeypatch)
    for _ in range(10):
        assert _lease(machine) is None
    assert counter.reads == 0 and counter.writes == 0
    monkeypatch.setattr(board, "store", counter.inner)
    ann.get("/api/me")  # Ann opens the board: her machine polls fast before her first test
    assert machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]}).json()["poll_ms"] == workers.ACTIVE_POLL_MS
    own = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    assert _lease(machine)["id"] == own
    assert board.store.get("workers", worker_id)["owner_active_at"] > time.time() - 5


@pytest.mark.workers_only
def test_a_member_reads_only_their_own_machines(board, monkeypatch):
    _owner, ann, bob, _machine, _worker_id = _setup(board)
    assert [r["name"] for r in ann.get("/api/runners").json()["runners"]] == ["anns"]
    assert bob.get("/api/runners").json()["runners"] == []


@pytest.mark.workers_only
def test_empty_queue_backoff_resets_on_first_lease(board):
    _owner, ann, _bob, machine, _id = _setup(board)
    ann.get("/api/me")

    def poll():
        return machine.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()

    assert [poll()["poll_ms"] for _ in range(6)] == [2000, 2000, 4000, 6000, 8000, 8000]
    job_id = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    reply = poll()
    assert reply["job"]["id"] == job_id and reply["poll_ms"] == 2000
    assert poll()["poll_ms"] == 2000


def test_cold_navigation_reads_the_packed_catalog_and_live_user_progress(board, tmp_path, monkeypatch):
    import json

    from gymhub import catalog
    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    items = [{"slug": f"p{n}", "title": f"Question {n}", "order": n} for n in range(300)]
    packed = {gym: {"sha": gym, "problems": items} for gym in ("slo", "private", "algo")}
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps(packed))
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    for gym in packed:
        board.store.set("gyms", gym, {"title": gym, "updated_at": 10, "source": "bundle", "problems": len(items),
                                      "visibility": "private" if gym == "private" else "public", "bundle": {"sha": gym}})
    for n in range(110):
        board.store.set("jobs", f"test{n}", {"uid": "g_2", "created_at": n, "action": "test", "isolated": True})
    counter = _counting(board, monkeypatch)
    for view in ("practice", "home", "skills", "learn"):
        before = counter.reads
        response = ann.get("/api/home?view=" + view).json()
        assert counter.reads - before < 12
        assert "jobs" not in response
        assert {g["id"] for g in response["gyms"]} == ({"slo"} if view == "practice" else {"algo", "slo"})
        assert all(len(g["problem_list"]) == 300 for g in response["gyms"])
    progress = {"exercises": {"p1": {"langs": {"python": {"first_solved": "now"}}}}}
    board.store.set("user_progress", "g_2__slo", {"gym": "slo", "uid": "g_2", "data": progress})
    assert ann.get("/api/home?view=practice").json()["gyms"][0]["progress"]["exercises"] == progress["exercises"]
    assert not owner.get("/api/home?view=practice").json()["gyms"][0]["progress"]["exercises"]
    # A live version change invalidates the packed index even with the same number of exercises.
    board.store.set("gyms", "slo", {"bundle": {"sha": "updated"}}, merge=True)
    board.store.set("problems", "slo__live", {"slug": "live", "gym": "slo", "title": "Changed", "editorial": "secret"})
    rows = ann.get("/api/home?view=practice").json()["gyms"][0]["problem_list"]
    assert [p["slug"] for p in rows] == ["live"] and "editorial" not in rows[0]


@pytest.mark.workers_only
def test_a_busy_owners_polls_read_only_their_own_queued_jobs(board, monkeypatch):
    """Polls read the queued jobs this machine may take, not everyone's: a poll used to read every
    queued job on the board (stuck ones too), a Firestore read each, every few seconds."""
    _owner, ann, _bob, machine, _id = _setup(board)
    for n in range(40):  # other people's jobs that no machine of Ann's will take
        board.store.set("jobs", f"stuck{n}", {"gym": "algo", "slug": "p", "uid": f"g_x{n}", "action": "test",
                                            "status": "queued", "created_at": n})
    ann.get("/api/me")  # Ann works: her machine polls fast
    counter = _counting(board, monkeypatch)
    for _ in range(10):
        assert _lease(machine) is None
    assert counter.reads <= 12, f"{counter.reads} reads for 10 polls"
    monkeypatch.setattr(board, "store", counter.inner)
    own = ann.post("/api/jobs", json=JOB, headers=H).json()["id"]
    assert _lease(machine)["id"] == own


@pytest.mark.workers_only
@pytest.mark.parametrize("view", ["home", "learn"])
@pytest.mark.parametrize("who", ["owner", "ann"])
def test_navigation_read_budget_on_cold_and_warm_instances(board, tmp_path, monkeypatch, view, who):
    """Count metered reads for both roles, including admins who can see the full job history."""
    import json

    from gymhub import catalog

    owner = client(board)
    sign_in(owner, "owner")
    owner.put("/api/admin/settings", json={"open_signup": True}, headers=H)
    visitor = client(board)
    assert sign_in(visitor, who).status_code == 200
    uid = "g_1" if who == "owner" else "g_2"
    items = [{"slug": f"p{n}", "title": f"Problem {n}", "order": n} for n in range(80)]
    gyms = ["algo", *(f"course{n}" for n in range(19))]
    packed = {gym: {"sha": gym, "problems": items} for gym in gyms}
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps(packed))
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    for gym in gyms:
        board.store.set("gyms", gym, {"title": gym, "visibility": "public", "updated_at": 1,
                                      "source": "bundle", "bundle": {"sha": gym}, "problems": len(items)})
    for n in range(100):
        board.store.set("jobs", f"j{n}", {"uid": uid, "action": "test", "created_at": n, "isolated": True})

    # A cold instance reads the gym documents once. On both paths leave a small
    # allowance for authentication, progress, reviews, runners and tutor settings.
    for visit, budget in (("cold", len(gyms) + 8), ("warm", 8)):
        before = board.fuse.pending["reads"]
        response = visitor.get(f"/api/home?view={view}")
        reads = board.fuse.pending["reads"] - before
        assert 0 < reads <= budget, f"{visit} {view} for {who} used {reads} reads"
        assert response.status_code == 200
        data = response.json()
        assert "jobs" not in data and ("reviews" in data) == (view == "home")
        assert {g["id"] for g in data["gyms"]} == set(gyms)
        assert all(len(g["problem_list"]) == len(items) for g in data["gyms"])


def test_listing_checks_the_tutor_setting_once_per_request(board, monkeypatch):
    owner = client(board)
    sign_in(owner, "owner")
    for n in range(20):
        board.store.set("gyms", f"course{n}", {"title": "Course", "updated_at": n, "langs": []})
    checks = []

    def enabled(store):
        checks.append(store)
        return True

    monkeypatch.setattr(board.tutor, "enabled", enabled)
    for path in ("/api/home?view=home", "/api/home?view=learn", "/api/overview?view=gyms"):
        checks.clear()
        gyms = owner.get(path).json()["gyms"]
        assert len(gyms) == 21 and all(gym["tutor"] for gym in gyms)
        assert checks == [board.store]


def test_the_exercise_pages_gym_menu_reads_no_jobs(board, monkeypatch):
    for n in range(150):
        board.store.set("jobs", f"j{n}", {"gym": "algo", "uid": "g_1", "action": "test", "status": "done", "created_at": n})
    owner = client(board)
    sign_in(owner, "owner")
    counter = _counting(board, monkeypatch)
    menu = owner.get("/api/overview?view=gyms").json()
    assert [g["id"] for g in menu["gyms"]] == ["algo"] and "jobs" not in menu
    assert counter.reads <= 5  # session, gym list, progress: no jobs
    before = counter.reads
    assert len(owner.get("/api/overview").json()["jobs"]) == 15
    assert counter.reads - before <= 35  # the Compute page's 15 newest jobs, not the board's newest 100


@pytest.mark.workers_only
@pytest.mark.parametrize("with_worker", [False, True])
def test_whole_idle_day_read_budget(board, monkeypatch, with_worker):
    """One warm production instance, minute watchdog, optional always-connected admin machine."""
    from fastapi import Request

    from gymhub import guard
    from gymhub.board import workers
    from gymhub.envtasks import hosted_execution

    owner = client(board)
    sign_in(owner, "owner")
    token = owner.post("/api/workers", json={"name": "idle"}, headers=H).json()["token"]
    headers = [(b"authorization", f"Bearer {token}".encode())]
    def request(path):
        return Request({"type": "http", "path": "/v1/worker/" + path, "headers": headers})

    # Drive the real handlers and meter synchronously. Offset heartbeats from lease requests.
    monkeypatch.setattr(workers, "_activity", dict.fromkeys(("written", "read", "at"), 0))
    monkeypatch.setattr(workers, "_sweep", {"at": 0})
    monkeypatch.setattr(guard, "today", lambda: "20300101")
    elapsed = 0
    monkeypatch.setattr(time, "time", lambda: 1893456000 + elapsed)
    monkeypatch.setattr(time, "monotonic", lambda: elapsed)
    meter = guard.Fuse(lambda: board.store)
    monkeypatch.setattr(board, "fuse", meter)
    monkeypatch.setattr(board.store.inner, "fuse", meter)
    beat = 0
    for elapsed in range(86400):
        if elapsed % 60 == 0:
            meter.add("requests", 1)
            assert hosted_execution.poll() == {"runs": []}
        if with_worker and elapsed == beat:
            meter.add("requests", 1)
            worker = workers.current_worker(request("heartbeat"))
            reply = workers.heartbeat(workers.Heartbeat(gyms=["algo"]), worker)
            beat += reply["heartbeat_ms"] // 1000 + 2
        if with_worker and elapsed % 30 == 0:
            meter.add("requests", 1)
            worker = workers._lease_worker(request("lease"))
            reply = workers.lease(workers.LeaseRequest(gyms=["algo"]), worker)
            assert reply == {"job": None, "poll_ms": 30_000}
        if elapsed % 30 == 0 and meter.due():
            meter.flush()
    meter.flush()  # include the final partial batch and its metering transaction
    reads = meter.totals["reads"] + meter.pending["reads"]
    print("Idle daily reads", reads)
    assert 400 <= reads < (2000 if with_worker else 500)
    assert not meter.resting


@pytest.mark.workers_only
def test_idle_lease_still_checks_tokens_and_rechecks_owner_before_work(board):
    from gymhub.board import auth

    _owner, ann, _bob, machine, worker_id = _setup(board)
    assert _lease(machine) is None
    bad = {"Authorization": f"Bearer gw_{worker_id}_wrong"}
    assert machine.post("/v1/worker/lease", json={"gyms": []}, headers=bad).status_code == 401
    assert ann.post("/api/jobs", json=JOB, headers=H).status_code == 200
    board.store.set("users", "g_2", {"status": "disabled"}, merge=True)
    auth.forget_user("g_2")
    assert machine.post("/v1/worker/lease", json={"gyms": ["algo"]}).status_code == 403
