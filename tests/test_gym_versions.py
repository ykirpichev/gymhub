"""Uploaded gyms (issue #14): bundles, validation on a worker, publishing, and "tests changed" markers."""

import io
import json
import shutil
import tarfile
import tempfile
import time
from pathlib import Path

import pytest

from gymhub import jobqueue, packages
from tests.test_board_auth import H, board, client, shared_token, sign_in  # noqa: F401  (fixture)

REPO = Path(__file__).resolve().parents[1]
HELLO = REPO / "examples" / "gyms" / "hello"
GZ = {**H, "Content-Type": "application/gzip"}


def _tar(files: dict[str, bytes], links: dict[str, str] | None = None) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for name, target in (links or {}).items():
            info = tarfile.TarInfo(name)
            info.type, info.linkname = tarfile.SYMTYPE, target
            tar.addfile(info)
    return buffer.getvalue()


def _hello_copy(tmp_path: Path, name: str = "hello") -> Path:
    target = tmp_path / name
    shutil.copytree(HELLO, target)
    return target


def _owner(board):
    c = client(board)
    sign_in(c, "owner")
    return c


def _worker(board, owner, bundles=True):
    token = shared_token(owner, f"w{time.time_ns()}")  # it validates members' uploads too
    w = client(board)
    w.headers.update({"Authorization": f"Bearer {token}"})
    caps = {"gpus": [], "tools": ["g++"], "sandbox": True, **({"bundles": True} if bundles else {})}
    assert w.post("/v1/worker/heartbeat", json={"gyms": ["algo"], "capabilities": caps}).status_code == 200
    import gymhub.board.workers as workers

    workers._capabilities.clear()
    return w


def passing_report(worker, job) -> dict:
    """The report of a validation run in which every check the stored bundle requires passed."""
    data = worker.post(f"/v1/worker/jobs/{job['id']}/bundle").content
    with tempfile.TemporaryDirectory() as tmp:
        required = sorted(packages.required_checks(packages.unpack(data, Path(tmp))))
    return {"ok": True, "warnings": [], "enrich": {},
            "checks": [{"slug": slug, "lang": lang, "what": what, "ok": True} for slug, lang, what in required]}


def complete_validation(worker, job, **result):
    """The machine finishes the validation job with a clean report (override fields with keywords)."""
    final = {"status": "done", "ok": True, "output": "", "result": {**passing_report(worker, job), **result}}
    return worker.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})


def _upload(owner, data: bytes):
    return owner.post("/api/gym-versions", content=data, headers=GZ)


# ---- bundles --------------------------------------------------------------------------------


def test_pack_is_deterministic_and_round_trips(tmp_path):
    first, second = packages.pack(HELLO), packages.pack(HELLO)
    assert first == second
    package = packages.unpack(first, tmp_path / "out")
    assert package.id == "hello" and package.slugs() == ["sum_list", "is_palindrome"]
    assert packages.validate_upload(package) == []
    assert package.references("sum_list")  # solution/ is packed: workers need it, learners never see it
    catalog = packages.public_catalog(package)
    assert "return sum(nums)" not in json.dumps(catalog)


@pytest.mark.parametrize(
    "files, links, message",
    [
        ({"../evil.py": b"x", "gym.json": b"{}"}, None, "unsafe path"),
        ({"/abs.py": b"x", "gym.json": b"{}"}, None, "unsafe path"),
        ({"gym.json": b'{"id": "x"}'}, {"problems/link": "/etc/passwd"}, "plain files"),
        ({"problems/a.txt": b"x"}, None, "no gym.json"),
        ({"gym.json": b"not json"}, None, "not valid JSON"),
        ({"gym.json": b"{}"}, None, "must name the gym"),
    ],
)
def test_unpack_refuses_unsafe_or_broken_bundles(tmp_path, files, links, message):
    with pytest.raises(packages.BundleError, match=message):
        packages.unpack(_tar(files, links), tmp_path / "out")
    assert not (tmp_path / "evil.py").exists()


def test_unpack_refuses_garbage_and_oversize(tmp_path, monkeypatch):
    with pytest.raises(packages.BundleError, match="not a .tar.gz"):
        packages.unpack(b"hello", tmp_path / "a")
    monkeypatch.setattr(packages, "MAX_UNPACKED_BYTES", 10)
    with pytest.raises(packages.BundleError, match="unpacks to more"):
        packages.unpack(_tar({"gym.json": b'{"id": "abc", "padding": "....."}'}), tmp_path / "b")


def test_tests_hash_follows_the_grader_not_the_statement(tmp_path):
    root = _hello_copy(tmp_path)
    before = packages.load(root).tests_hash("sum_list")
    (root / "problems/sum_list/PROBLEM.md").write_text("# Reworded\n")
    (root / "problems/sum_list/solution/solution.py").write_text("def solve(nums):\n    return sum(nums)  # tidier\n")
    assert packages.load(root).tests_hash("sum_list") == before
    (root / "problems/sum_list/problem.py").write_text((root / "problems/sum_list/problem.py").read_text() + "\n# more cases\n")
    assert packages.load(root).tests_hash("sum_list") != before


# ---- upload and publish through the board -------------------------------------------------------


def test_only_admins_upload_and_bad_bundles_are_rejected_with_reasons(board, tmp_path):
    member = client(board)
    board.store.set("settings", "auth", {"allowed_domains": ["example.com"]})
    sign_in(member, "ann")
    assert member.post("/api/gym-versions", content=packages.pack(HELLO), headers=GZ).status_code == 403

    owner = _owner(board)
    root = _hello_copy(tmp_path)
    (root / "problems/sum_list/PROBLEM.md").unlink()
    reply = _upload(owner, packages.pack(root))
    assert reply.status_code == 400 and any("PROBLEM.md" in error for error in reply.json()["errors"])
    assert _upload(owner, b"garbage").status_code == 400
    assert board.store.where("gym_versions", "gym", "hello") == []
    # A gym published from a machine's local files cannot be replaced by an upload.
    algo = _hello_copy(tmp_path, "algo")
    manifest = json.loads((algo / "gym.json").read_text())
    (algo / "gym.json").write_text(json.dumps({**manifest, "id": "algo"}))
    assert "local files" in _upload(owner, packages.pack(algo)).json()["detail"]


def test_upload_validate_publish(board):
    owner = _owner(board)
    data = packages.pack(HELLO)
    version = _upload(owner, data).json()["version"]
    assert version["status"] == "validating" and version["version"] == 1 and version["exercises"] == 2
    assert _upload(owner, data).json()["version"]["duplicate"]  # the same bytes again: no new version
    assert board.store.get("gyms", "hello") is None  # nothing visible before validation

    old_worker = _worker(board, owner, bundles=False)
    assert old_worker.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()["job"] is None
    worker = _worker(board, owner)
    job = worker.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()["job"]
    assert job["action"] == "validate" and job["bundle"]["version"] == 1
    assert worker.post(f"/v1/worker/jobs/{job['id']}/bundle").content == data
    assert old_worker.post(f"/v1/worker/jobs/{job['id']}/bundle").status_code == 409  # only the lease holder

    enrich = {"sum_list": {"benchable": False, "case_template": {"nums": [1]}, "statement": "hacked"}}
    assert complete_validation(worker, job, enrich=enrich).status_code == 200

    versions = owner.get("/api/gym-versions").json()["versions"]
    assert versions[0]["status"] == "published" and versions[0]["live"]
    gym = owner.get("/api/gyms/hello").json()
    assert gym["gym"]["source"] == "bundle" and gym["gym"]["version"] == 1
    assert [problem["slug"] for problem in gym["problems"]] == ["sum_list", "is_palindrome"]
    problem = board.store.get("problems", "hello__sum_list")
    assert problem["case_template"] == {"nums": [1]} and problem["tests_hash"]
    assert "hacked" not in json.dumps(problem)  # a worker adds only grader-derived fields
    # A machine's local gym with the same id cannot overwrite the uploaded one. The worker is told so without
    # an error, so it does not retry (a hosted board ships gyms that older worker images also carry).
    reply = worker.post("/v1/worker/catalog", json={"gym": "hello", "meta": {}, "problems": []})
    assert reply.status_code == 200 and reply.json()["ignored"]
    assert [problem["slug"] for problem in owner.get("/api/gyms/hello").json()["problems"]] == ["sum_list", "is_palindrome"]
    assert worker.post("/v1/worker/progress", json={"gym": "hello", "data": {"x": 1}}).json()["ignored"]
    assert board.store.get("progress", "hello") is None


def test_a_failed_validation_is_never_published(board):
    owner = _owner(board)
    _upload(owner, packages.pack(HELLO))
    worker = _worker(board, owner)
    job = worker.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    checks = [{"slug": "sum_list", "lang": "python", "what": "starter fails", "ok": False, "detail": "the starter already passes"}]
    final = {"status": "done", "ok": False, "output": "", "result": {"ok": False, "checks": checks}}
    worker.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": final, "lease_id": job["lease_id"]})
    version = owner.get("/api/gym-versions?gym=hello").json()["versions"][0]
    assert version["status"] == "failed" and "starter already passes" in version["errors"][0]
    assert board.store.get("gyms", "hello") is None
    # A worker that crashed or sent nothing also fails the version.
    _upload(owner, packages.pack(HELLO) + b"")  # same bytes, but v1 failed: a new version
    job = worker.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    worker.post(f"/v1/worker/jobs/{job['id']}/complete", json={"final": {"status": "error", "ok": False, "output": "boom"}, "lease_id": job["lease_id"]})
    assert owner.get("/api/gym-versions?gym=hello").json()["versions"][0]["status"] == "failed"
    assert board.store.get("gyms", "hello") is None


# ---- a real runner validates and grades (sandbox off) -----------------------------------------


def _runner(board, monkeypatch):
    from gymhub.runner.agent import Runner
    from gymhub.runner.backends import DirectBackend

    monkeypatch.setenv("GYMHUB_TRUST_JOBS", "1")
    # This fixture validates locally; never inherit a developer's saved pool credentials.
    monkeypatch.setenv("GYMHUB_EXECUTOR", "local")
    import gymhub.runner.bundles as bundles

    return Runner(DirectBackend(board.store, "spark"), {}, "spark"), bundles


def _run_next(runner) -> dict:
    job = runner.backend.lease([])
    assert job is not None
    runner.run_job(job)
    return runner.backend.store.get("jobs", job["id"])


def test_runner_validates_bundles_and_grades_against_the_published_version(board, tmp_path, monkeypatch):
    runner, bundles = _runner(board, monkeypatch)
    monkeypatch.setattr(bundles, "ROOT", tmp_path / "bundles")
    owner = _owner(board)

    # Broken: a starter that already passes. Validation fails and nothing is published.
    broken = _hello_copy(tmp_path, "broken")
    shutil.copy(broken / "problems/sum_list/solution/solution.py", broken / "problems/sum_list/starter/solution.py")
    _upload(owner, packages.pack(broken))
    job = _run_next(runner)
    assert job["status"] == "done" and not job["ok"]
    version = board.store.get("gym_versions", "hello__v0001")
    assert version["status"] == "failed" and any("starter fails" in error for error in version["errors"])
    assert board.store.get("gyms", "hello") is None

    # The real thing passes and is published.
    _upload(owner, packages.pack(HELLO))
    job = _run_next(runner)
    assert job["ok"], job["output"]
    assert board.store.get("gym_versions", "hello__v0002")["status"] == "published"
    assert board.store.get("problems", "hello__sum_list")["benchable"] is False

    # The owner's jobs in an uploaded gym run from the bundle, isolated, with the owner's own workspace.
    code = (HELLO / "problems/sum_list/solution/solution.py").read_text()
    reply = owner.post("/api/jobs", json={"gym": "hello", "slug": "sum_list", "lang": "python", "action": "test", "code": code}, headers=H)
    queued = board.store.get("jobs", reply.json()["id"])
    assert queued["isolated"] and queued["bundle"]["version"] == 2 and queued["tests_hash"]
    done = _run_next(runner)
    assert done["ok"], done["output"]
    detail = owner.get("/api/gyms/hello/problems/sum_list").json()
    assert detail["problem"]["current"]["python"] == code and not detail["owner"]
    assert detail["tests_changed"] == {}

    # v3 changes the grader: the earlier solve is now marked "tests changed".
    changed = _hello_copy(tmp_path, "changed")
    grader = changed / "problems/sum_list/problem.py"
    grader.write_text(grader.read_text().replace('{"_name": "empty", "nums": []},', '{"_name": "empty", "nums": []},\n        {"_name": "one", "nums": [7]},'))
    _upload(owner, packages.pack(changed))
    assert _run_next(runner)["ok"]
    detail = owner.get("/api/gyms/hello/problems/sum_list").json()
    assert detail["tests_changed"]["python"]["version"] == 2
    assert owner.get("/api/gyms/hello").json()["tests_changed"] == {"sum_list": ["python"]}
    # Untouched exercises keep their solves valid.
    assert "is_palindrome" not in owner.get("/api/gyms/hello").json()["tests_changed"]


def test_local_solves_are_recorded_too(board):
    board.store.set("problems", "algo__p", {"tests_hash": "aaa"}, merge=True)
    job_id = "j1"
    board.store.set("jobs", job_id, {"gym": "algo", "slug": "p", "lang": "python", "action": "test", "uid": "u1",
                                     "tests_hash": "aaa", "runner": "w", "status": "running"})
    jobqueue.complete(board.store, job_id, "w", {"status": "done", "ok": True, "output": ""})
    assert board.store.get("solves", "u1__algo__p__python")["tests_hash"] == "aaa"


# ---- the board decides whether a version publishes (#53) ---------------------------------------


def _validating(board):
    owner = _owner(board)
    _upload(owner, packages.pack(HELLO))
    worker = _worker(board, owner)
    job = worker.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
    return owner, worker, job


def test_a_partial_check_list_does_not_publish(board):
    owner, worker, job = _validating(board)
    report = passing_report(worker, job)
    assert len(report["checks"]) >= 6  # two exercises: grader, starter and reference each
    one = {"checks": [report["checks"][0]]}  # a single passing check used to publish the whole gym
    assert complete_validation(worker, job, **one).status_code == 200
    version = owner.get("/api/gym-versions?gym=hello").json()["versions"][0]
    assert version["status"] == "failed" and any("no result for" in error for error in version["errors"])
    assert board.store.get("gyms", "hello") is None


def test_a_check_for_something_the_package_does_not_have_does_not_make_up_for_a_missing_one(board):
    owner, worker, job = _validating(board)
    checks = passing_report(worker, job)["checks"]
    checks = [c for c in checks if not (c["slug"] == "is_palindrome" and c["what"] == "reference passes")]
    checks.append({"slug": "invented", "lang": "python", "what": "reference passes", "ok": True})
    complete_validation(worker, job, checks=checks)
    assert owner.get("/api/gym-versions?gym=hello").json()["versions"][0]["status"] == "failed"


def test_a_dead_validator_fails_the_version_after_the_last_try(board):
    owner = _owner(board)
    _upload(owner, packages.pack(HELLO))
    worker = _worker(board, owner)
    for attempt in range(jobqueue.MAX_TRIES):
        job = worker.post("/v1/worker/lease", json={"gyms": []}).json()["job"]
        assert job["tries"] == attempt + 1
        board.store.set("jobs", job["id"], {"lease_expires_at": time.time() - 1}, merge=True)
        jobqueue.sweep(board.store)
    assert board.store.get("jobs", job["id"])["status"] == "error"
    version = owner.get("/api/gym-versions?gym=hello").json()["versions"][0]
    assert version["status"] == "failed" and "stopped responding" in version["errors"][0]


def test_a_cancelled_validation_fails_its_version(board):
    owner, worker, job = _validating(board)
    board.store.set("jobs", job["id"], {"cancel": True, "lease_expires_at": time.time() - 1}, merge=True)
    jobqueue.sweep(board.store)
    assert board.store.get("jobs", job["id"])["status"] == "cancelled"
    assert owner.get("/api/gym-versions?gym=hello").json()["versions"][0]["status"] == "failed"


def test_only_an_admins_machine_validates_and_publishes(board):
    owner = _owner(board)
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"], "members_can_run": True}, headers=H)
    ann = client(board)
    sign_in(ann, "ann")
    code = ann.post("/api/my/workers/registration", json={"name": "anns"}, headers=H).json()["code"]
    own_token = client(board).post("/v1/register", json={"code": code}).json()["token"]
    own = client(board)
    own.headers.update({"Authorization": f"Bearer {own_token}"})
    caps = {"gpus": [], "tools": [], "sandbox": True, "bundles": True}
    assert own.post("/v1/worker/heartbeat", json={"gyms": [], "capabilities": caps}).status_code == 200
    import gymhub.board.workers as workers

    workers._capabilities.clear()
    # Ann uploads (her gym, her uid on the job); her own machine would report on her own code.
    uid = ann.get("/api/me").json()["user"]["uid"]
    board.store.set("jobs", "v1", {"gym": "hello", "action": "validate", "status": "queued", "uid": uid, "created_at": time.time(),
                                   "isolated": True, "bundle": {"sha": "0" * 64, "key": "k", "version": 1}, "output": ""})
    assert own.post("/v1/worker/lease", json={"gyms": []}).json()["job"] is None
    admin_machine = _worker(board, owner)
    assert admin_machine.post("/v1/worker/lease", json={"gyms": []}).json()["job"]["id"] == "v1"


def test_publish_counts_then_prunes_stale_rows(tmp_path):
    from gymhub import guard, gymversions
    from gymhub.store import SqliteStore

    raw = SqliteStore(tmp_path / "publish.db")
    fuse = guard.Fuse(lambda: raw)
    store = guard.Metered(raw, fuse)

    def publish(number, problems):
        version = {"sha": "a" * 64, "version": number}
        catalog = {"gym": {"title": "Quiz"}, "problems": problems}
        gymversions._publish(store, "quiz", version, catalog, {})
        gymversions._publish_keys(store, "quiz", version, catalog, {})

    questions = [{"slug": str(i), "kind": "choice"} for i in range(100)]
    for number in (1, 2):
        before = fuse.pending["reads"]
        publish(number, questions)
        assert fuse.pending["reads"] - before == 3  # two counts and gym settings
    # Equal-sized replacement still leaves an extra row after upserts. A code problem loses its key.
    publish(3, [{"slug": "new", "kind": "choice"}, {"slug": "1"}, *questions[2:]])
    assert raw.get("problems", "quiz__0") is None
    assert raw.get("problems", "quiz__1")["version"] == 3
    assert raw.get("answer_keys", "quiz__0") is None
    assert raw.get("answer_keys", "quiz__1") is None
    assert raw.get("answer_keys", "quiz__new")["version"] == 3
    publish(4, [{"slug": "new"}])
    assert raw.where("answer_keys", "gym", "quiz") == []


def test_repo_publication_indexes_only_runnable_guest_steps_without_a_cold_scan(board, monkeypatch):
    from tests.test_poll_cost import _counting

    owner = _owner(board)
    version = _upload(owner, packages.pack(HELLO)).json()["version"]
    worker = _worker(board, owner)
    job = worker.post("/v1/worker/lease", json={"gyms": ["algo"]}).json()["job"]
    board.store.set("gym_versions", job["version_doc"], {"source": "repo", "initial_visibility": "public"}, merge=True)
    enrich = {"sum_list": {"examples": '{"cases":[{"args":[[1]],"expected":1}]}'}}
    assert complete_validation(worker, job, enrich=enrich).status_code == 200
    counter = _counting(board, monkeypatch)
    guest = client(board)
    path = "/api/guest/courses"
    [course] = guest.get(path).json()["courses"]
    assert counter.reads == 5  # two marker reads around two gym docs and one version, no exercise query
    assert [s["slug"] for s in course["steps"]] == ["sum_list"]
    assert all(k not in course["steps"][0] for k in ("examples", "starters", "editorial", "answer"))
    assert guest.get(path + "/hello/is_palindrome").status_code == 404
    assert guest.get(path + "/hello/sum_list").status_code == 200
    board.store.set("problems", "hello__sum_list", {"version": version["version"] + 1}, merge=True)
    assert guest.get(path + "/hello/sum_list").status_code == 404
    board.store.set("gyms", "hello", {"bundle": {"sha": "changed"}}, merge=True)
    assert guest.get(path).json() == {"courses": []}


def test_catalog_delta_removes_only_superseded_rows_and_repairs_drift(tmp_path):
    from gymhub import guard, gymversions
    from gymhub.blobs import FileBlobs
    from gymhub.store import SqliteStore
    import json

    raw = SqliteStore(tmp_path / "delta.db")
    meter = guard.Fuse(lambda: raw)
    store = guard.Metered(raw, meter)
    blobs = FileBlobs(tmp_path / "objects")
    questions = [{"slug": str(i), "kind": "choice"} for i in range(100)]

    def publish(number, rows):
        version = {"sha": str(number) * 64, "version": number}
        manifest = {"gym": {"title": "Quiz"}, "problems": rows}
        blobs.put(gymversions.catalog_key("quiz", version["sha"]), json.dumps(manifest).encode())
        prior = gymversions._previous_catalog(blobs, "quiz", store.get("gyms", "quiz") or {})
        gymversions._publish(store, "quiz", version, manifest, {}, prior)
        gymversions._publish_keys(store, "quiz", version, manifest, {}, prior)

    publish(1, questions)
    before = meter.pending["reads"]
    publish(2, [{"slug": "1"}, *questions[2:]])
    assert meter.pending["reads"] - before <= 7
    assert raw.get("problems", "quiz__0") is None
    assert raw.get("answer_keys", "quiz__0") is None
    assert raw.get("answer_keys", "quiz__1") is None
    assert raw.get("problems", "quiz__1")["version"] == 2
    raw.set("problems", "quiz__orphan", {"gym": "quiz", "version": 1})
    raw.set("answer_keys", "quiz__2", {"gym": "quiz", "version": 4})
    publish(3, questions[3:])
    assert raw.get("problems", "quiz__orphan") is None
    assert raw.get("answer_keys", "quiz__2")["version"] == 4


@pytest.fixture
def publisher(tmp_path, monkeypatch):
    """Publishes versions of a small gym through finish() and counts the writes of each."""
    from gymhub import guard, gymversions
    from gymhub.blobs import FileBlobs
    from gymhub.store import SqliteStore

    raw = SqliteStore(tmp_path / "writes.db")
    meter = guard.Fuse(lambda: raw)
    blobs = FileBlobs(tmp_path / "objects")
    monkeypatch.setattr(gymversions, "_missing_checks", lambda *args: [])

    class Publisher:
        store = raw

        def __call__(self, number, rows, keys=None, enrich=None, store=None, source=None):
            sha = f"{number:064x}"
            blobs.put(gymversions.catalog_key("quiz", sha), json.dumps({"gym": {"title": "Quiz"}, "problems": rows}).encode())
            blobs.put(gymversions.keys_key("quiz", sha), json.dumps(keys or {}).encode())
            doc_id = gymversions.version_id("quiz", number)
            raw.set("gym_versions", doc_id, {"gym": "quiz", "version": number, "sha": sha, "status": "validating", "uid": "u",
                                                "source": source})
            before = meter.pending["writes"]
            final = {"ok": True, "result": {"ok": True, "enrich": enrich or {}, "checks": [{"slug": "0", "ok": True}]}}
            gymversions.finish(store or guard.Metered(raw, meter), blobs, {"version_doc": doc_id}, final)
            assert raw.get("gym_versions", doc_id)["status"] == "published"
            return meter.pending["writes"] - before

        def versions(self, collection="problems"):
            return {row["slug"]: row["version"] for _, row in raw.where(collection, "gym", "quiz")}

    return Publisher()


def _questions(count=20):
    return [{"slug": str(i), "kind": "choice", "statement": f"question {i}"} for i in range(count)]


def test_a_publish_writes_only_the_exercises_that_changed(publisher):
    rows = _questions()
    first = publisher(1, rows)
    assert first >= 40  # every exercise and every key
    rows[3] = {**rows[3], "statement": "better words"}
    assert publisher(2, rows) <= 8  # one exercise, its key, and a few for the gym, the version and the record of rows
    assert publisher.versions() == publisher.versions("answer_keys") == {**{str(i): 1 for i in range(20)}, "3": 2}
    assert publisher.store.get("problems", "quiz__3")["statement"] == "better words"
    assert publisher.store.get("gyms", "quiz")["version"] == 2
    # Only a key, or only what the machine adds, changed. The exercise and its key always move together.
    publisher(3, rows, keys={"5": {"answer": 1}})
    publisher(4, rows, keys={"5": {"answer": 1}}, enrich={"6": {"benchable": True}})
    assert publisher.versions() == publisher.versions("answer_keys")
    assert {slug: v for slug, v in publisher.versions().items() if v > 2} == {"5": 3, "6": 4}
    assert publisher.store.get("answer_keys", "quiz__5")["key"] == {"answer": 1}
    # A removed exercise goes, and comes back with the version that brings it back.
    publisher(5, rows[1:])
    assert "0" not in publisher.versions() and "0" not in publisher.versions("answer_keys")
    publisher(6, rows)
    assert publisher.versions()["0"] == 6


def test_a_publish_after_an_interrupted_one_writes_everything(publisher):
    rows = _questions()
    publisher(1, rows)

    class Stops:
        """The board instance dies after a few exercises."""

        def __init__(self):
            self.left = 5

        def __getattr__(self, name):
            return getattr(publisher.store, name)

        def set(self, collection, *args, **kwargs):
            if collection == "problems":
                self.left -= 1
                if self.left < 0:
                    raise RuntimeError("stopped")
            publisher.store.set(collection, *args, **kwargs)

    changed = [{**row, "statement": "half-finished"} for row in rows]
    with pytest.raises(RuntimeError):
        publisher(2, changed, store=Stops())
    assert publisher.store.get("gyms", "quiz")["version"] == 1
    publisher(3, rows)  # the same exercises as version 1, but five rows hold version 2
    assert set(publisher.versions().values()) == {3}
    assert all(row["statement"] != "half-finished" for _, row in publisher.store.where("problems", "gym", "quiz"))


@pytest.mark.parametrize("collection", ["problems", "answer_keys"])
def test_a_publish_repairs_a_missing_row(publisher, collection):
    publisher(1, _questions())
    publisher.store.delete(collection, "quiz__7")
    publisher(2, _questions())
    assert set(publisher.versions(collection).values()) == {2} and len(publisher.versions(collection)) == 20


@pytest.mark.parametrize("setting, value", [("GYMHUB_STORE_PREFIX", "staging-"), ("GYMHUB_BUNDLE_GRADING", "1")])
def test_a_publish_with_bundled_keys_writes_only_what_changed(publisher, monkeypatch, setting, value):
    rows = _questions()
    monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    monkeypatch.delenv("GYMHUB_BUNDLE_GRADING", raising=False)
    publisher(1, rows, source="repo")
    monkeypatch.setenv(setting, value)
    publisher(2, rows, source="repo")  # the keys move into the bundle: everything is written once more
    assert set(publisher.versions().values()) == {2}
    assert publisher(3, rows, keys={"5": {"answer": 1}}, source="repo") <= 10  # as above, and the publish lock
    assert {slug for slug, v in publisher.versions().items() if v == 3} == {"5"}
    monkeypatch.delenv(setting)
    publisher(4, rows, keys={"5": {"answer": 1}}, source="repo")  # and back into rows
    assert set(publisher.versions().values()) == set(publisher.versions("answer_keys").values()) == {4}
    assert publisher.store.get("answer_keys", "quiz__5")["key"] == {"answer": 1}


def test_an_exercise_row_is_live_up_to_the_published_version():
    from gymhub.gymversions import is_live

    assert is_live({"version": 3}, 3) and is_live({"version": 1}, 3)
    assert not is_live({"version": 4}, 3)  # a publish in progress
    assert not is_live({}, 3) and not is_live(None, 3) and not is_live({"version": 1}, None)
