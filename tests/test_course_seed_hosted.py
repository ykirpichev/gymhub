"""A hosted board follows the gyms repository: the deploy packs the courses, the board uploads the changed ones
when it starts (gymhub/courses.py pack_all, seed_bundles), and a machine validates them like any upload."""

import json
import shutil
from pathlib import Path

import pytest

from gymhub import courses, gymversions, packages
from gymhub.blobs import FileBlobs
from gymhub.store import SqliteStore

HELLO = Path(__file__).resolve().parents[1] / "examples" / "gyms" / "hello"
ADMINS = {"owner@example.com"}


def _course(gyms: Path, gym_id: str = "hello") -> Path:
    root = gyms / gym_id
    shutil.copytree(HELLO, root)
    manifest = json.loads((root / "gym.json").read_text())
    (root / "gym.json").write_text(json.dumps({**manifest, "id": gym_id, "publish": "upload"}))
    return root


def _change(root: Path, text: str = "One more line.") -> None:
    statement = root / "problems" / "sum_list" / "PROBLEM.md"
    statement.write_text(statement.read_text() + f"\n{text}\n")


@pytest.fixture
def board(tmp_path):
    store, blobs = SqliteStore(str(tmp_path / "board.db")), FileBlobs(tmp_path / "blobs")
    store.set("users", "g_1", {"email": "owner@example.com", "role": "admin", "status": "active"})
    gyms, packed = tmp_path / "gyms", tmp_path / "packed"

    def deploy() -> dict[str, str]:
        shutil.rmtree(packed, ignore_errors=True)
        courses.pack_all(packed, gyms, commit={"repo": "o/gyms", "sha": "a" * 40})
        return courses.seed_bundles(store, blobs, packed, ADMINS, log=lambda _: None)

    return store, blobs, gyms, deploy


def _validated(store, blobs, gym_id: str) -> dict:
    """What a machine reports for the gym's newest version: every check passed."""
    version = gymversions.versions(store, gym_id)[0]
    package = packages.unpack(blobs.get(gymversions.bundle_key(gym_id, version["sha"])), Path(store.path).parent / "unpacked" / str(version["version"]))
    checks = [{"slug": s, "lang": lang, "what": what, "ok": True} for s, lang, what in packages.required_checks(package)]
    gymversions.finish(store, blobs, store.get("jobs", version["job"]), {"ok": True, "result": {"ok": True, "checks": checks}})
    return store.get("gyms", gym_id)


def test_pack_all_writes_a_manifest(tmp_path):
    _course(tmp_path / "gyms")
    assert courses.pack_all(tmp_path / "out", tmp_path / "gyms") == ["hello"]
    manifest = json.loads((tmp_path / "out" / "courses.json").read_text())
    entry = manifest["courses"][0]
    from gymhub import catalog
    packed = json.loads((tmp_path / "out" / catalog.BROWSE_FILE).read_text())["hello"]
    assert packed["sha"] == entry["sha"]
    published = packages.public_catalog(packages.load(tmp_path / "gyms" / "hello"))
    assert packed["problems"] == catalog.browse_rows(published["problems"])
    assert set(packed["problems"][0]) == set(catalog.BROWSE_FIELDS)
    assert not {"statement", "editorial", "starters", "hints"}.intersection(packed["problems"][0])
    assert entry["sha"] == packages.bundle_hash((tmp_path / "out" / "hello.tar.gz").read_bytes())


def test_a_new_course_is_uploaded_for_a_machine_to_validate_and_starts_public(board):
    store, blobs, gyms, deploy = board
    _course(gyms)

    assert deploy() == {"hello": "uploaded"}
    version = gymversions.versions(store, "hello")[0]
    assert version["status"] == "validating" and version["source"] == "repo" and version["uid"] == "g_1"
    assert version["commit"]["sha"] == "a" * 40
    job = store.get("jobs", version["job"])
    assert job["action"] == "validate" and job["status"] == "queued" and job["isolated"] is True
    assert store.get("gyms", "hello") is None  # live only once a machine has validated it

    gym = _validated(store, blobs, "hello")
    assert gym["visibility"] == "public" and gym["owner_uid"] == "g_1"


def test_a_redeploy_uploads_only_what_changed_and_never_retries_the_same_files(board):
    store, blobs, gyms, deploy = board
    root = _course(gyms)
    deploy()
    _validated(store, blobs, "hello")

    assert deploy() == {"hello": "skipped"}
    _change(root)
    assert deploy() == {"hello": "uploaded"}
    assert deploy() == {"hello": "skipped"}  # still validating (or failed): one upload per set of files
    gym = _validated(store, blobs, "hello")
    assert gym["version"] == 2 and gym["visibility"] == "public"


def test_an_admins_own_upload_is_brought_up_to_date(board):
    store, blobs, gyms, deploy = board
    root = _course(gyms)
    mine = gymversions.upload(store, blobs, packages.pack(root), "g_1", "owner@example.com")
    assert mine["status"] == "validating"
    gym = _validated(store, blobs, "hello")
    store.set("gyms", "hello", {"visibility": "unlisted"}, merge=True)  # the owner's setting stays

    _change(root)
    assert deploy() == {"hello": "uploaded"}
    gym = _validated(store, blobs, "hello")
    assert gym["version"] == 2 and gym["visibility"] == "unlisted" and gym["owner_uid"] == "g_1"


@pytest.mark.parametrize("case", ["someone_elses", "editor", "github", "deleted"])
def test_left_alone(board, case):
    store, blobs, gyms, deploy = board
    root = _course(gyms)
    if case == "deleted":
        store.set("gym_tombstones", "hello", {"owner_uid": "g_1"})
    else:
        uid, email = ("u2", "someone@example.com") if case == "someone_elses" else ("g_1", "owner@example.com")
        extra = {"source": case} if case in {"editor", "github"} else None
        gymversions.upload(store, blobs, packages.pack(root), uid, email, extra=extra)
        _validated(store, blobs, "hello")
        if case == "github":
            store.set("gym_sources", "hello", {"kind": "github", "repo": "o/gyms"})
    _change(root)
    assert deploy() == {"hello": "skipped"}


def test_two_instances_starting_together_upload_once(board, tmp_path):
    store, blobs, gyms, deploy = board
    _course(gyms)
    packed = tmp_path / "packed2"
    courses.pack_all(packed, gyms)
    sha = json.loads((packed / "courses.json").read_text())["courses"][0]["sha"]
    assert courses._claim(store, "hello", sha) is True  # another instance is uploading it right now
    assert courses.seed_bundles(store, blobs, packed, ADMINS, log=lambda _: None) == {"hello": "skipped"}
    assert gymversions.versions(store, "hello") == []


def test_the_board_seeds_at_start_only_where_configured(board, tmp_path, monkeypatch):
    import importlib

    store, blobs, gyms, _deploy = board
    monkeypatch.setenv("GYMHUB_STORE", f"sqlite:{tmp_path / 'app.db'}")
    monkeypatch.setenv("GYMHUB_AUTH", "dev")
    import gymhub.board.app as board_app

    board_app = importlib.reload(board_app)
    _course(gyms)
    courses.pack_all(tmp_path / "packed", gyms)
    monkeypatch.setattr(board_app, "store", store)
    monkeypatch.setattr(board_app, "open_blobs", lambda: blobs)
    monkeypatch.setenv("GYMHUB_ADMIN_EMAILS", "owner@example.com")
    monkeypatch.delenv("GYMHUB_COURSES_DIR", raising=False)
    assert board_app.seed_courses() == {}
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path / "packed"))
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    assert board_app.seed_courses() == {}
    monkeypatch.delenv("GYMHUB_SURFACE")
    assert board_app.seed_courses() == {"hello": "uploaded"}


def test_a_gym_a_machine_published_is_shipped_by_the_board(board):
    """algo, gpu, triton and llm used to reach a board only from a worker's own files, so a deploy did not update
    them. Now the deploy ships them too: the machine's version stays live until the bundle passes validation."""
    store, blobs, gyms, deploy = board
    root = _course(gyms)
    manifest = json.loads((root / "gym.json").read_text())
    manifest.pop("publish")  # a machine-published gym, not an upload-only course
    (root / "gym.json").write_text(json.dumps(manifest))
    store.set("gyms", "hello", {"id": "hello", "title": "Old", "problems": 1, "runner": "spark", "tags": ["intro"]})
    assert deploy() == {"hello": "uploaded"}
    assert store.get("gyms", "hello")["title"] == "Old"  # still the machine's until validated
    assert deploy() == {"hello": "skipped"}  # the same files are not uploaded again
    gym = _validated(store, blobs, "hello")
    assert gym["source"] == "bundle" and gym["version"] == 1 and gym["owner_uid"] == "g_1"
    assert gym["visibility"] == "public" and gym["tags"] == ["intro"]
    _change(root)
    assert deploy() == {"hello": "uploaded"}  # and later deploys keep it up to date


def test_a_failed_upload_is_tried_again_once_per_deploy(board, monkeypatch):
    """A bundle that failed validation (say, workers with older grader code) is uploaded again by the next
    deploy, never at every start of the same deploy."""
    store, blobs, gyms, deploy = board
    _course(gyms)
    monkeypatch.setenv("K_REVISION", "board-00001")
    assert deploy() == {"hello": "uploaded"}
    version = gymversions.versions(store, "hello")[0]
    gymversions.finish(store, blobs, store.get("jobs", version["job"]), {"ok": False, "result": {"ok": False, "checks": []}})
    assert gymversions.versions(store, "hello")[0]["status"] == "failed"
    store.delete("course_seeds", "hello")
    assert deploy() == {"hello": "skipped"}  # the same deploy, another instance start
    monkeypatch.setenv("K_REVISION", "board-00002")
    store.delete("course_seeds", "hello")
    assert deploy() == {"hello": "uploaded"}
    gym = _validated(store, blobs, "hello")
    assert gym["version"] == 2


def test_a_case_template_firestore_cannot_store_is_dropped_not_the_version(board):
    """ml-fundamentals' shapley_exact has a value function keyed by coalitions, the empty one as "": Firestore
    refuses a "" field name, so publishing the whole version failed. The template is a hint; the version goes live."""
    store, blobs, gyms, deploy = board
    _course(gyms)
    assert deploy() == {"hello": "uploaded"}
    version = gymversions.versions(store, "hello")[0]
    package = packages.unpack(blobs.get(gymversions.bundle_key("hello", version["sha"])), Path(store.path).parent / "unpacked")
    checks = [{"slug": s, "lang": lang, "what": what, "ok": True} for s, lang, what in packages.required_checks(package)]
    enrich = {"sum_list": {"case_template": {"n": 1, "v": {"": 0.0, "0": 5.0}}, "benchable": False}}
    gymversions.finish(store, blobs, store.get("jobs", version["job"]),
                       {"ok": True, "result": {"ok": True, "checks": checks, "enrich": enrich}})
    assert store.get("gyms", "hello")["version"] == 1
    problem = store.get("problems", "hello__sum_list")
    assert "case_template" not in problem and problem["benchable"] is False
    assert gymversions._has_empty_key({"a": [{"b": {"": 1}}]}) and not gymversions._has_empty_key({"a": [{"b": 1}]})


def test_complete_revision_costs_one_read_and_incomplete_claims_retry(board, monkeypatch):
    from gymhub import guard

    store, blobs, gyms, deploy = board
    root = _course(gyms)
    monkeypatch.setenv("K_REVISION", "board-00010")
    claim = courses._claim
    monkeypatch.setattr(courses, "_claim", lambda *args: False)
    assert deploy() == {"hello": "skipped"}
    monkeypatch.setattr(courses, "_claim", claim)
    assert deploy() == {"hello": "uploaded"}
    _validated(store, blobs, "hello")
    meter = guard.Fuse(lambda: store)
    watched = guard.Metered(store, meter)
    assert courses.seed_bundles(watched, blobs, gyms.parent / "packed", ADMINS) == {"hello": "skipped"}
    assert meter.pending["reads"] == 1 and meter.pending["writes"] == 0
    _change(root)
    assert deploy() == {"hello": "uploaded"}


def test_redeploy_read_cost_does_not_grow_with_version_history(board):
    from gymhub import guard

    store, blobs, gyms, deploy = board
    _course(gyms)
    deploy()
    live = _validated(store, blobs, "hello")
    for i in range(2, 102):
        store.set("gym_versions", f"old{i}", {"gym": "hello", "version": i, "sha": f"{i:064x}"})
    meter = guard.Fuse(lambda: store)
    watched = guard.Metered(store, meter)
    assert courses.hosted_needs_seed(watched, "hello", live["bundle"]["sha"], ADMINS) is None
    assert meter.pending["reads"] == 1
    assert courses.hosted_needs_seed(watched, "hello", "f" * 64, ADMINS)
    assert meter.pending["reads"] == 6


@pytest.mark.parametrize("prefix", ["", "staging-"])
def test_reuses_live_hashes_until_a_course_changes(board, monkeypatch, prefix):
    from gymhub import guard

    store, blobs, gyms, deploy = board
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", prefix)
    root = _course(gyms)
    monkeypatch.setenv("K_REVISION", "first")
    deploy()
    _validated(store, blobs, "hello")
    monkeypatch.setenv("K_REVISION", "second")
    assert deploy() == {"hello": "skipped"}
    monkeypatch.setenv("K_REVISION", "third")
    meter = guard.Fuse(lambda: store)
    assert courses.seed_bundles(guard.Metered(store, meter), blobs, gyms.parent / "packed", ADMINS) == {"hello": "skipped"}
    assert meter.pending["reads"] == 2  # one fingerprint and one marker for the entire manifest
    _change(root)
    assert deploy() == {"hello": "uploaded"}
    store.set("gym_versions", "hello__v0002", {"status": "failed"}, merge=True)
    store.delete("course_seeds", "hello")
    monkeypatch.setenv("K_REVISION", "fourth")
    assert deploy() == {"hello": "uploaded"}
    _validated(store, blobs, "hello")
    monkeypatch.setenv("K_REVISION", "fifth")
    assert deploy() == {"hello": "skipped"}
    store.set("gyms", "hello", {"version": 1}, merge=True)
    monkeypatch.setenv("K_REVISION", "sixth")
    meter = guard.Fuse(lambda: store)
    courses.seed_bundles(guard.Metered(store, meter), blobs, gyms.parent / "packed", ADMINS)
    assert meter.pending["reads"] == 3  # a changed marker forces a fresh live document read


def test_sync_uploads_a_changed_course_without_a_deploy(tmp_path, monkeypatch):
    """The fast path for course-only merges (gcp.sh sync-courses): pack the named courses and upload them now."""
    store, blobs = SqliteStore(str(tmp_path / "board.db")), FileBlobs(tmp_path / "blobs")
    monkeypatch.chdir(Path(courses.__file__).resolve().parents[1])
    course = min(Path("gymhub/curricula").glob("*.gym.md"), key=lambda p: p.stat().st_size).as_posix()
    gym_id = Path(course).name.removesuffix(".gym.md")
    first = courses.sync([course], store, blobs, ADMINS, log=lambda _: None)
    assert first == {gym_id: "uploaded"}
    assert store.get("settings", "activity")["at"] > 0
    assert courses.sync([course], store, blobs, ADMINS, log=lambda _: None) == {gym_id: "skipped"}
    with pytest.raises(ValueError):
        courses.sync(["deploy/gcp.sh"], store, blobs, ADMINS)
    with pytest.raises(ValueError):
        courses.sync([course], store, blobs, ADMINS, ref="main", repo="o/r")
