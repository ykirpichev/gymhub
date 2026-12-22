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
    for name in ("where_all", "where_any", "recent_where", "where_contains"):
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

    def enabled(store, *, is_admin):
        checks.append((store, is_admin))
        return True

    monkeypatch.setattr(board.tutor, "enabled", enabled)
    for path in ("/api/home?view=home", "/api/home?view=learn", "/api/overview?view=gyms"):
        checks.clear()
        gyms = owner.get(path).json()["gyms"]
        assert len(gyms) == 21 and all(gym["tutor"] for gym in gyms)
        assert checks == [(board.store, True)]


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
@pytest.mark.parametrize("worker_count", [0, 1, 2])
@pytest.mark.parametrize("staging", [False, True])
def test_whole_idle_day_read_budget(board, monkeypatch, worker_count, staging):
    """One warm instance, dispatcher watchdog and staggered idle admin machines."""
    from fastapi import Request

    from gymhub import guard
    from gymhub.board import workers
    from gymhub.envtasks import hosted_execution

    owner = client(board)
    sign_in(owner, "owner")
    tokens = [owner.post("/api/workers", json={"name": f"idle-{i}"}, headers=H).json()["token"]
              for i in range(worker_count)]

    def request(path, token):
        headers = [(b"authorization", f"Bearer {token}".encode())]
        return Request({"type": "http", "path": "/v1/worker/" + path, "headers": headers})

    if staging:
        monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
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
    beat = [90 * i for i in range(worker_count)]
    for elapsed in range(86400):
        if elapsed % (300 if staging else 60) == 0:
            meter.add("requests", 1)
            assert hosted_execution.poll() == {"runs": []}
        for i, token in enumerate(tokens):
            if elapsed == beat[i]:
                meter.add("requests", 1)
                reply = workers.report_heartbeat(workers.Heartbeat(gyms=["algo"]), request("heartbeat", token))
                beat[i] += reply["heartbeat_ms"] // 1000 + 2
            if elapsed % 30 == i * 10:
                meter.add("requests", 1)
                worker = workers._lease_worker(request("lease", token))
                reply = workers.lease(workers.LeaseRequest(gyms=["algo"]), worker)
                assert reply == {"job": None, "poll_ms": 30_000}
        if meter.due():
            meter.flush()
    meter.flush()  # include the final partial batch and its metering transaction
    reads = meter.totals["reads"] + meter.pending["reads"]
    writes = meter.totals["writes"] + meter.pending["writes"]
    print("Idle daily reads and writes", reads, writes)
    assert 384 <= reads < 500  # five-minute work checks and quarter-hour accounting
    assert writes <= 105 + 315 * worker_count  # includes hourly checkpoints and five-minute health
    if staging:
        # The second worker starts 90 seconds later and sends one fewer beat.
        assert meter.totals["requests"] == (288, 3455, 6621)[worker_count]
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


@pytest.mark.workers_only
def test_live_bundle_missing_from_image_uses_one_upload_catalog_and_fresh_progress(board, tmp_path, monkeypatch):
    import json
    from gymhub import catalog, gymversions
    from gymhub.blobs import bundle_key, open_blobs

    owner, ann, bob, _machine, _id = _setup(board)
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    monkeypatch.setenv("GYMHUB_BLOBS", f"file:{tmp_path}/blobs")
    blobs = open_blobs()
    n = 198
    rows = [{"slug": f"step{i}", "title": "Exercise", "order": i, "tests_hash": "current",
             "editorial": "hidden solution", "starters": {"python": "code"}} for i in range(n)]
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps({"algo": {"sha": "old", "problems": rows}}))

    def publish(version, sha):
        rows[0]["title"] = f"Version {version}"
        blobs.put(gymversions.catalog_key("algo", sha), json.dumps({"problems": rows[::-1]}).encode())
        board.store.set("gyms", "algo", {"title": "Algo", "source": "bundle", "visibility": "shared",
            "learners": ["g_2"], "version": version, "updated_at": version, "problems": n,
            "bundle": {"key": bundle_key("algo", sha), "version": version, "sha": sha}})

    publish(1, "a" * 64)
    fetched = []
    get = blobs.get
    def counted(key, **kwargs):
        fetched.append(key)
        return get(key, **kwargs)
    monkeypatch.setattr(blobs, "get", counted)
    assert bob.get("/api/gyms/algo?view=progress").status_code == 404
    assert bob.get("/api/home?view=learn").json()["gyms"] == []
    assert not fetched

    counter = _counting(board, monkeypatch)
    for view in ["home", "learn"]:
        before = counter.reads
        res = ann.get("/api/home?view=" + view)
        [gym] = res.json()["gyms"]
        assert len(gym["problem_list"]) == n and gym["problem_list"][0]["title"] == "Version 1"
        assert "hidden solution" not in res.text and "starters" not in res.text
        assert counter.reads - before <= 9
    for view in ["course", "progress"]:
        res = ann.get("/api/gyms/algo?view=" + view)
        assert res.json()["problems"] == gym["problem_list"]
        assert "hidden solution" not in res.text
    assert fetched == [gymversions.catalog_key("algo", "a" * 64)]
    marks = {"exercises": {"step1": {"langs": {"python": {"first_solved": 123}}}}}
    board.store.set("user_progress", "g_2__algo", {"uid": "g_2", "gym": "algo", "data": marks})
    assert ann.get("/api/gyms/algo?view=progress").json()["progress"]["exercises"] == marks["exercises"]
    assert not owner.get("/api/gyms/algo?view=progress").json()["progress"]["exercises"]
    publish(2, "b" * 64)
    assert ann.get("/api/gyms/algo?view=course").json()["problems"][0]["title"] == "Version 2"
    board.store.set("gyms", "algo", {"visibility": "private"}, merge=True)
    for view in ("course", "progress"):
        assert ann.get("/api/gyms/algo?view=" + view).status_code == 404


@pytest.mark.parametrize("bad", [None, b"not JSON", b'{"problems":[]}',
                                 b'{"problems":[{"slug":"dup"},{"slug":"dup"}]}'])
def test_unusable_upload_catalog_falls_back_to_live_once(board, monkeypatch, bad):
    from gymhub import gymversions
    from gymhub.blobs import bundle_key, open_blobs

    owner = client(board)
    sign_in(owner, "owner")
    sha = "c" * 64
    board.store.set("gyms", "algo", {"source": "bundle", "problems": 2, "version": 1,
        "bundle": {"key": bundle_key("algo", sha), "version": 1, "sha": sha}}, merge=True)
    board.store.set("problems", "algo__q", {"gym": "algo", "slug": "q", "order": 1})
    blobs = open_blobs()
    if bad is not None:
        blobs.put(gymversions.catalog_key("algo", sha), bad)
    fetched = []
    get = blobs.get
    def counted(key, **kw):
        fetched.append(key)
        return get(key, **kw)
    monkeypatch.setattr(blobs, "get", counted)
    for _ in range(2):
        data = owner.get("/api/gyms/algo?view=progress").json()
        assert [row["slug"] for row in data["problems"]] == ["p", "q"]
    assert len(fetched) == 1


@pytest.mark.workers_only
def test_course_reads_ignore_unrelated_solves_and_use_packed_rows(board, monkeypatch, tmp_path):
    import json
    from gymhub import catalog

    owner = client(board)
    sign_in(owner, "owner")
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    items = [{"slug": f"p{i}", "title": "Exercise", "order": i, "tests_hash": "new"} for i in range(80)]
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps({"algo": {"sha": "v1", "problems": items}}))
    board.store.set("gyms", "algo", {"source": "bundle", "bundle": {"sha": "v1"}, "problems": len(items)}, merge=True)
    board.store.delete("problems", "algo__p")
    for item in items:
        board.store.set("problems", "algo__" + item["slug"], {**item, "gym": "algo", "benchable": True})
    for i in range(100):
        board.store.set("solves", str(i), {"uid": "g_1", "gym": "elsewhere", "slug": "p0", "lang": "cpp"})
    board.store.set("solves", "mine", {"uid": "g_1", "gym": "algo", "slug": "p0", "lang": "python", "tests_hash": "old"})
    board.store.set("solves", "theirs", {"uid": "g_2", "gym": "algo", "slug": "p0", "lang": "cpp"})
    board.store.set("reviews", "check", {"uid": "g_1", "gym": "algo", "slug": "p1", "independent_at": 1})
    counter = _counting(board, monkeypatch)
    data = owner.get("/api/gyms/algo?view=course").json()
    assert counter.reads <= 7 and len(data["problems"]) == 80
    assert data["tests_changed"] == {"p0": ["python"]} and "p1" in data["mastery"]
    before = counter.reads
    progress = owner.get("/api/gyms/algo?view=progress").json()
    assert counter.reads - before == 2
    assert set(progress) == {"gym", "problems", "progress"} and progress["problems"] == data["problems"]
    board.store.set("solves", "mine", {"tests_hash": "new"}, merge=True)
    assert owner.get("/api/gyms/algo?view=course").json()["tests_changed"] == {}
    full = owner.get("/api/gyms/algo").json()
    assert full["problems"][0]["benchable"] and full["tests_changed"] == {}


@pytest.mark.workers_only
def test_home_with_online_member_worker_does_not_reread_every_gym(board, monkeypatch, tmp_path):
    import json
    from gymhub import catalog

    _owner, ann, _bob, machine, worker_id = _setup(board)
    machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": {"bundles": True}})
    gyms = ["algo"] + [f"course{i}" for i in range(20)]
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    packed = {g: {"sha": g, "problems": [{"slug": "p", "order": 1}]} for g in gyms}
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps(packed))
    for gym in gyms:
        board.store.set("gyms", gym, {"source": "bundle", "title": gym, "updated_at": 1,
                         "visibility": "public", "bundle": {"sha": gym}, "problems": 1})
    counter = _counting(board, monkeypatch)
    for budget in (len(gyms) + 8, 8):
        before = counter.reads
        response = ann.get("/api/home?view=home").json()
        assert len(response["gyms"]) == len(gyms)
        assert counter.reads - before <= budget

    # The display hint cannot grant a lease after access changes on a different instance.
    from gymhub.board import workers

    doc = board.store.get("gyms", "algo")
    board.store.set("gyms", "algo", {"visibility": "private", "owner_uid": "g_1"}, merge=True)
    worker = workers.worker_from_doc(worker_id, workers.worker_doc(worker_id))
    job = {"uid": worker.owner_uid, "gym": "algo", "bundle": doc["bundle"], "action": "test"}
    skip = workers._lease_rules(board.store, worker, {"bundles": True}, listing=("algo", doc))
    assert skip(job)


@pytest.mark.workers_only
@pytest.mark.parametrize("change", ["disabled", "revoked", "job"])
def test_idle_worker_sees_remote_changes_within_five_minutes(board, monkeypatch, change):
    from gymhub import catalog
    from gymhub.board import workers

    tick = 0
    monkeypatch.setattr(time, "monotonic", lambda: tick)
    _owner, ann, _bob, machine, wid = _setup(board)
    assert _lease(machine) is None
    assert wid in workers._empty_queues
    remote = catalog.Watched(board.store.inner)
    if change == "disabled":
        remote.set("users", "g_2", {"status": "disabled"}, merge=True)
    elif change == "revoked":
        remote.set("workers", wid, {"revoked": True}, merge=True)
    else:
        remote.set("workers", wid, {"owner_active_at": time.time()}, merge=True)
        remote.set("jobs", "remote", {**JOB, "uid": "g_2", "status": "queued", "created_at": time.time()})
    tick = 300
    if change == "job":
        assert _lease(machine)["id"] == "remote"
    else:
        response = machine.post("/v1/worker/lease", json={"gyms": ["algo"]})
        assert response.status_code == (401 if change == "revoked" else 403)
        assert machine.post("/v1/worker/heartbeat", json={"gyms": ["algo"]}).status_code == response.status_code


@pytest.mark.workers_only
def test_fallback_poll_ignores_cpu_validation_backlog(board, monkeypatch):
    from tests.test_gpu_fallback import WAKE, _machine

    owner = client(board)
    sign_in(owner, "owner")
    machine = _machine(board, owner, "modal", {"wake_url": WAKE, "task_host": True, "rattle_fallback": True})
    for i in range(100):
        board.store.set("jobs", f"cpu{i}", {**JOB, "action": "validate", "uid": "g_1", "status": "queued"})
    assert _lease(machine) is None
    counter = _counting(board, monkeypatch)
    assert _lease(machine) is None
    assert counter.reads == 1
    board.store.set("jobs", "env", {**JOB, "action": "verify_env", "uid": "g_1", "status": "queued"})
    assert _lease(machine)["id"] == "env"


@pytest.mark.workers_only
def test_staging_busy_host_skips_unchanged_backlog_but_sees_new_work(board, monkeypatch):
    from gymhub import catalog
    from gymhub.board import workers
    from tests.test_gpu_fallback import WAKE, _machine

    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    owner = client(board)
    sign_in(owner, "owner")
    machine = _machine(board, owner, "modal", {"wake_url": WAKE, "task_host": True, "rattle_fallback": True})
    remote = catalog.Watched(board.store.inner)
    for i in range(16):
        remote.set("jobs", f"cpu{i}", {**JOB, "action": "validate", "uid": "g_1", "status": "queued"})
    counter = _counting(board, monkeypatch)
    assert _lease(machine) is None
    before = counter.reads
    for _ in range(20):
        assert _lease(machine) is None
    assert counter.reads - before <= 22

    # Another instance can enqueue several jobs. Leasing one must not hide the next.
    remote.set("jobs", "first", {**JOB, "action": "verify_env", "uid": "g_1", "status": "queued", "created_at": 1})
    remote.set("jobs", "second", {**JOB, "action": "verify_env", "uid": "g_1", "status": "queued", "created_at": 2})
    assert _lease(machine)["id"] == "first"
    assert _lease(machine)["id"] == "second"
    assert _lease(machine) is None
    # A requeue on another instance must wake the host immediately.
    remote.set("jobs", "env", {**JOB, "action": "verify_env", "uid": "g_1", "status": "running"})
    assert remote.claim("jobs", "env", {"status": "running"}, {"status": "queued"})
    assert _lease(machine)["id"] == "env"
    assert _lease(machine) is None
    # Time-sensitive routing changes must also be seen without a new enqueue.
    before = counter.reads
    stamp = time.monotonic() + workers.STAGING_RESCAN_SECONDS + 1
    monkeypatch.setattr(time, "monotonic", lambda: stamp)
    assert _lease(machine) is None
    # One marker read and one union query, independent of the validation backlog.
    assert counter.reads - before == 2


@pytest.mark.workers_only
def test_staging_marker_listener_bounds_poll_cost_and_recovers_missed_notifications(board, monkeypatch):
    from gymhub.board import workers
    from tests.test_gpu_fallback import WAKE, _machine

    owner = client(board)
    sign_in(owner, "owner")
    machine = _machine(board, owner, "modal", {"wake_url": WAKE, "task_host": True, "rattle_fallback": True})
    for i in range(100):
        board.store.set("jobs", f"old{i}", {**JOB, "action": "validate", "uid": "g_1", "status": "queued"})
    subscriptions = []

    def watch(collection, key, callback):
        assert (collection, key) == ("board_cache", "work")
        subscriptions.append(callback)
        return subscriptions.clear

    monkeypatch.setattr(board.store.inner.inner, "watch_doc", watch)
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    workers.watch_staging_work()
    assert not subscriptions  # production
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    workers.watch_staging_work()
    workers.watch_staging_work()
    try:
        notify, = subscriptions
        before = board.fuse.pending["reads"]
        notify({"rev": "initial"})
        assert board.fuse.pending["reads"] == before + 1
        counter = _counting(board, monkeypatch)
        assert _lease(machine) is None
        assert counter.reads < 16
        before = counter.reads
        for _ in range(20):
            assert _lease(machine) is None
        assert counter.reads == before

        for key in ("announced", "missed"):
            board.store.set("jobs", key, {**JOB, "action": "verify_env", "uid": "g_1", "status": "queued"})
            if key == "announced":
                notify({"rev": "next"})
            else:
                stamp = time.monotonic() + workers.STAGING_MARKER_SECONDS + 1
                monkeypatch.setattr(time, "monotonic", lambda: stamp)
            assert _lease(machine)["id"] == key
            assert _lease(machine) is None
    finally:
        workers.stop_staging_watch()
    assert not subscriptions


@pytest.mark.workers_only
@pytest.mark.parametrize("prefix", ["", "staging-"])
def test_uploads_poll_checks_one_marker_then_reloads_on_change(board, monkeypatch, prefix):
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", prefix)
    owner = client(board)
    sign_in(owner, "owner")
    assert owner.get("/api/me").json()["runner_poll_ms"] == 120_000
    for i in range(50):
        board.store.set("gym_versions", str(i), {"gym": "algo", "created_at": i, "version": i, "status": "validating"})
    counter = _counting(board, monkeypatch)
    page = owner.get("/api/gym-versions").json()
    assert len(page["versions"]) == 50
    query = {"since": page["revision"]}
    before = counter.reads
    assert owner.get("/api/gym-versions", params=query).json() == {"unchanged": True}
    assert counter.reads == before + 1
    board.store.set("gym_versions", "49", {"status": "published"}, merge=True)
    updated = owner.get("/api/gym-versions", params=query).json()
    assert updated["versions"][0]["status"] == "published"
    assert updated["revision"] != page["revision"]
    board.store.set("gyms", "algo", {"version": 49}, merge=True)
    assert owner.get("/api/gym-versions", params={"since": updated["revision"]}).json()["versions"][0]["live"]


@pytest.mark.parametrize("prefix", ["", "staging-"])
def test_task_list_reuses_public_rows_until_publish_or_expiry(board, monkeypatch, prefix):
    from gymhub import catalog
    from gymhub.envtasks.catalog import PUBLISHED_DOC
    from gymhub.envtasks.routes import TASK_LIST_SECONDS, _task_list

    monkeypatch.setenv("GYMHUB_STORE_PREFIX", prefix)
    store = board.store
    remote = catalog.Watched(store.inner)
    for n in range(50):
        store.set("env_tasks", str(n), {"gym": "lab", "slug": str(n), "order": n})
    remote.set("settings", PUBLISHED_DOC, {"sha": "one"})
    reads = board.fuse.pending["reads"]
    rows = _task_list(store)
    assert [r["order"] for r in rows] == list(range(50))
    assert board.fuse.pending["reads"] - reads == 51
    rows[0]["passed"] = True
    for _ in range(10):
        assert "passed" not in _task_list(store)[0]
    assert board.fuse.pending["reads"] - reads == 61

    store.delete("env_tasks", "49")
    assert len(_task_list(store)) == 49
    remote.delete("env_tasks", "48")
    remote.set("settings", PUBLISHED_DOC, {"sha": "two"})
    assert len(_task_list(store)) == 48
    remote.delete("env_tasks", "47")  # interrupted publish without a new marker
    stamp = time.monotonic() + TASK_LIST_SECONDS + 1
    monkeypatch.setattr(time, "monotonic", lambda: stamp)
    assert len(_task_list(store)) == 47
    remote.delete("settings", PUBLISHED_DOC)
    remote.delete("env_tasks", "46")
    assert len(_task_list(store)) == 46
    remote.delete("env_tasks", "45")
    assert len(_task_list(store)) == 45


def test_work_and_guest_markers_are_scoped_and_heartbeats_do_not_wake(tmp_path):
    from gymhub.store import PrefixedStore
    raw = SqliteStore(tmp_path / "markers.db")
    staging = PrefixedStore(raw, "staging-")
    staging.set("gyms", "gym", {"visibility": "public"})
    rev = staging.get("board_cache", "guest")
    assert rev and raw.get("board_cache", "guest") is None
    assert staging.claim("gyms", "gym", {"visibility": "public"}, {"hidden": True})
    assert staging.get("board_cache", "guest") != rev
    staging.set("workers", "w", {"revoked": False})
    rev = staging.get("board_cache", "work")
    staging.set("workers", "w", {"last_seen": 1}, merge=True)
    assert rev and staging.get("board_cache", "work") == rev
    staging.transact("users", "u", lambda _: {"status": "disabled"})
    assert staging.get("board_cache", "work") != rev and raw.get("board_cache", "work") is None
