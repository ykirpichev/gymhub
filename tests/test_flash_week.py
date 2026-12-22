"""A delayed, isolated FlashAttention task with a genuine CPU grader."""

import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from gymhub import flashweek, jobqueue, reviews
from gymhub.store import SqliteStore
from tests.test_board_auth import H, board  # noqa: F401
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401
from tests.test_reviews import _iso
from tests.test_ui import REPO, live_board  # noqa: F401

GYM, SLUG = flashweek.GYM, flashweek.SLUG
CHECK = f"/api/gyms/{GYM}/problems/{SLUG}/independent-check?flash_week=true"
SOLUTION = """import math

def combine(left, right):
    a, x = left
    b, y = right
    m = max(a, b)
    u, v = math.exp(a - m), math.exp(b - m)
    return m + math.log(u + v), [(u*i + v*j)/(u+v) for i, j in zip(x, y)]
"""


def test_driver_with_real_grader(tmp_path, monkeypatch):
    from gymhub import courses, packages
    from gymhub.runner import slices
    from gymkit.gym import load_gym
    from gymkit.runner import run_functional

    [course] = courses.courses(only=[GYM])
    package = packages.unpack(courses._pack(course), tmp_path / "course")
    monkeypatch.setattr(slices, "SLICES", tmp_path / "slices")
    gym = load_gym(slices.gym_slice(package.root))
    exercise = gym.load(SLUG)
    for i, (source, ok) in enumerate([(flashweek.STARTER, False), (SOLUTION, True),
                                      ("def combine(a, b): return a", False)]):
        path = tmp_path / f"answer{i}.py"
        path.write_text(source + flashweek.DRIVER)
        assert run_functional(gym, exercise, "python", record=False, path=path) is ok


def test_week_boundary_and_grading(board, people, monkeypatch):
    eve, bob = people["eve"], people["bob"]
    store = board.store
    _gym(board, GYM, visibility="public")
    store.set("problems", f"{GYM}__{SLUG}", {"gym": GYM, "slug": SLUG, "title": "Merge", "langs": ["python"],
              "tests_hash": "v1", "order": 1, "hints": ["help"], "editorial": "guide", "examples": "old"})
    key = f"{UIDS['eve']}__{GYM}"
    record = f"{key}__{SLUG}"
    saved = {"code": "practice"}
    store.set("workspaces", record + "__python", saved)
    assert eve.post(CHECK, headers=H).status_code == 409
    assert eve.post(CHECK.replace(SLUG, "p"), headers=H).status_code == 404
    solved = 1700000000
    first = {"langs": {"python": {"first_solved": _iso(solved)}}}
    progress = {"uid": UIDS["eve"], "gym": GYM, "data": {"exercises": {SLUG: first}}}
    store.set("user_progress", key, progress)
    store.set("reviews", record, {"uid": UIDS["eve"], "gym": GYM, "slug": SLUG,
                                  "stage": 2, "due_at": solved + 50 * reviews.DAY})
    due = solved + flashweek.WEEK
    monkeypatch.setattr(board, "now", lambda: due - 1)
    assert eve.post(CHECK, headers=H).status_code == 409
    assert not eve.get(f"/api/gyms/{GYM}?view=progress").json()["flash_week"]["ready"]
    monkeypatch.setattr(board, "now", lambda: due)
    assert bob.post(CHECK, headers=H).status_code == 409
    assert eve.get("/api/home?view=home").json()["reviews"]["flash_week"]["ready"]
    ordinary_url = CHECK.split("?")[0]
    ordinary = eve.post(ordinary_url, headers=H).json()["check_id"]
    check = eve.post(CHECK, headers=H).json()
    public = check["problem"]
    assert public["starters"]["python"] == flashweek.STARTER
    assert not {"examples", "hints", "editorial", "current"}.intersection(public)
    assert not check["jobs"] and not check["gym"]["tutor"]
    token = check["check_id"]
    # A scheduled review in a second tab must not replace this scratch attempt, or vice versa.
    assert ordinary != token
    assert eve.post(ordinary_url + "?resume=" + ordinary, headers=H).json()["check_id"] == ordinary
    assert eve.post(CHECK + "&resume=" + token, headers=H).json()["check_id"] == token

    def submit(user=eve, action="test"):
        return user.post("/api/jobs", headers=H, json={"gym": GYM, "slug": SLUG, "lang": "python",
            "action": action, "code": SOLUTION, "options": {"review": True, "check_id": token}})

    assert submit(bob).status_code == 409
    for action, status, ok in [("run", "done", True), ("test", "error", False),
                               ("test", "done", False), ("test", "done", True)]:
        job_id = submit(action=action).json()["id"]
        job = store.get("jobs", job_id)
        assert job["isolated"] and job["code"] == SOLUTION + flashweek.DRIVER
        store.set("jobs", job_id, {"status": "running", "runner": "w"}, merge=True)
        assert jobqueue.complete(store, job_id, "w", {"status": status, "ok": ok}, user_progress={"exercises": {}})
        state = store.get("reviews", record)
        if action == "run" or status == "error":
            assert "week_first_ok" not in state
        else:
            assert state["week_first_ok"] is False
    assert state["week_passed_at"] and state["stage"] == 2 and state["due_at"] == solved + 50 * reviews.DAY
    assert state["check"]["id"] == ordinary
    assert submit().status_code == 409
    assert eve.post(CHECK, headers=H).status_code == 409
    assert not eve.get("/api/home?view=home").json()["reviews"]["flash_week"]["ready"]
    assert store.get("user_progress", key) == progress
    assert store.get("workspaces", record + "__python") == saved
    assert not eve.get(f"/api/gyms/{GYM}/problems/{SLUG}").json()["jobs"]


def test_guidance_ends_both_open_checks(tmp_path):
    store = SqliteStore(tmp_path / "board.sqlite")
    args = (store, "learner", GYM, {"slug": SLUG}, SLUG, False)
    reviews.begin(*args)
    reviews.begin(*args, flash_week=True)
    reviews.assisted(store, "learner", GYM, SLUG)
    record = store.get("reviews", f"learner__{GYM}__{SLUG}")
    assert record["check"] is None and record["week_check"] is None


@pytest.mark.parametrize("live_board", ["flash-week"], indirect=True)
def test_reader_to_week_check(live_board, tmp_path):
    base, _ = live_board
    store = SqliteStore(tmp_path / "board.sqlite")
    stop = threading.Event()

    def worker():
        while not stop.wait(0.05):
            for key, job in store.where("jobs", "status", "queued"):
                assert job["action"] == "test" and job["isolated"]
                assert flashweek.matches(job["gym"], job["slug"])
                # Simulate a week passing on the first solve. The real grader
                # and the early/unlocked boundary are checked separately above.
                progress = None
                if job.get("check"):
                    assert job["check"]["flash_week"] and job["code"].endswith(flashweek.DRIVER)
                else:
                    first = {"first_solved": _iso(time.time() - flashweek.WEEK)}
                    progress = {"version": 1, "exercises": {SLUG: {"langs": {"python": first}}}}
                store.set("jobs", key, {"status": "running", "runner": "test"}, merge=True)
                assert jobqueue.complete(store, key, "test", {"status": "done", "ok": True}, progress)

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(worker)
        try:
            subprocess.run(["node", str(REPO / "tests/ui/check_flash_week.cjs"), base], cwd=REPO, check=True, timeout=110)
        finally:
            stop.set()
            future.result()
