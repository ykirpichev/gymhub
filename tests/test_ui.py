"""Headless-browser checks of the board's pages (issue #24): each main page must load without a
JavaScript error, a console error or the board's "Something went wrong" panel. On phones (issue #112)
they must also fit the screen's width, and an exercise page must keep Run and Submit on screen.

Starts a real board (uvicorn, dev auth, a fresh SQLite store seeded with two packaged gyms) and opens
the pages with Playwright's Chromium through Node (tests/ui/check_pages.cjs). Skips when Node or
Playwright with its Chromium is not installed, unless GYMHUB_UI_CHECKS=required (CI, which installs
them: .github/workflows/tests.yml).
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import closing
from functools import cache
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.store import SqliteStore, now, problem_id

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "tests" / "ui" / "check_pages.cjs"


@cache
def _playwright_ready() -> str | None:
    """Why the browser check cannot run here, or None when it can."""
    if not shutil.which("node"):
        return "node is not installed"
    probe = "const {chromium} = require('playwright'); require('fs').accessSync(chromium.executablePath())"
    result = subprocess.run(["node", "-e", probe], cwd=REPO, capture_output=True, text=True, timeout=60)
    if result.returncode:
        return "Playwright for Node, or its Chromium, is not installed (npm install playwright; npx playwright install chromium)"
    return None


def _seed(store: SqliteStore, gym_id: str) -> dict:
    """What a machine publishes for a local gym (gymhub/board/workers.py publish_catalog)."""
    catalog = packages.public_catalog(packages.load(gym_id))
    for problem in catalog["problems"]:
        store.set("problems", problem_id(gym_id, problem["slug"]), {**problem, "gym": gym_id, "updated_at": now()})
    store.set("gyms", gym_id, {**catalog["gym"], "id": gym_id, "problems": len(catalog["problems"]), "updated_at": now()})
    return catalog


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _populate(store, tmp_path, request, env):
    code = _seed(store, "algo")
    questions = _seed(store, "ml-fundamentals")
    store.set("jobs", "seeded", {"gym": "algo", "slug": code["problems"][0]["slug"], "problem": problem_id("algo", code["problems"][0]["slug"]),
                                 "lang": "python", "action": "test", "status": "done", "ok": True, "output": "ok\n",
                                 "created_at": now() - 30, "started_at": now() - 20, "finished_at": now() - 10,
                                 "uid": "local-dev", "runner": "box", "host": "jetson", "via": "box", "hardware": "Orin"})
    # An online pool bridge (its heartbeat in the future keeps it online through the check), so the
    # exercise toolbar shows its "Run on" choice: the runner and its pool machines.
    pool = {"actions": ["bench", "run", "test"], "machines": 2, "gpus": [], "tools": ["g++"], "own": {"machines": 2, "gpus": []},
            "list": [{"name": "spark", "gpus": [{"name": "NVIDIA GB10"}], "own": True}, {"name": "jetson", "gpus": [{"name": "Orin"}], "own": True}]}
    store.set("runners", "box", {"name": "box", "heartbeat_at": now() + 3600, "gyms": ["algo"],
                                 "capabilities": {"arch": "x86_64", "gpus": [], "tools": ["g++"], "sandbox": True, "bundles": True, "pool": pool}})
    # Compute: one machine you added and connected, one you added that never connected, one of someone else's.
    caps = {"gpus": [{"name": "Orin (nvgpu)", "compute_capability": "8.7"}], "cuda": "12.6", "cpus": 6, "memory_gb": 7, "sandbox": True}
    for worker_id, name, seen in (("w-mine", "jetson", now()), ("w-never", "spark", None)):
        store.set("workers", worker_id, {"name": name, "owner_uid": "local-dev", "owner_email": "local-dev", "token_hash": "x",
                                         "created_at": now(), "last_seen": seen, "revoked": False})
    for worker_id, name in (("w-mine", "jetson"), ("w-other", "spark-10dc")):
        store.set("runners", worker_id, {"name": name, "worker_id": worker_id, "gpu": "GPU", "platform": "Linux aarch64",
                                         "gyms": ["algo"], "capabilities": caps, "heartbeat_at": now()})
    built_in = {"flash-week": "flash-attention", "diagnostic": "usaaio-round-1", "round2": "usaaio-round-2", "prep": "flash-attention",
                "catalog": None, "rattle": "rattle", "rattle-guest": "rattle",
                "kernels": "flash-kernels", "chip-design": "chip-design", "distributed": "distributed-gpu"}
    if getattr(request, "param", None) in built_in:
        from gymhub import courses

        gym_id = built_in[request.param]
        ids = ["flash-attention", "flash-kernels"] if request.param in ("kernels", "prep") else [gym_id]
        if request.param == "catalog":
            ids = None  # Include all uploaded courses, including the Markdown curricula.
            for gym in ("gpu", "triton", "llm"):
                _seed(store, gym)
        if request.param == "chip-design":
            ids.extend(["digital-design", "computer-architecture", "memory-systems"])
        if request.param == "distributed":
            ids.extend(["gpu-interview", "cuda", "pytorch-numpy", "llm-fundamentals"])
            store.set("user_progress", "local-dev__distributed-gpu", {
                "uid": "local-dev", "gym": "distributed-gpu", "data": {"version": 1, "exercises": {
                    "dist_gradient": {"langs": {"python": {"first_solved": "2026-12-15T12:34:56"}}}}},
            })
        for course in courses.courses(only=ids):
            package = packages.unpack(courses._pack(course), tmp_path / course.id)
            data = packages.public_catalog(package)
            for slug, key in packages.answer_keys(package).items():
                store.set("answer_keys", problem_id(package.id, slug), {"key": key})
            store.set("gyms", package.id, {**data["gym"], "source": "bundle", "visibility": "public"})
            for item in data["problems"]:
                if package.id == "flash-kernels":
                    item["benchable"] = True
                    if item["slug"] in ("fa1", "fa2", "fa3", "fa4"):
                        i = int(item["slug"][-1]) - 1
                        times = {"T4": {"ms": [8, 2, 4, 3][i], "at": 2}}
                        if i == 1:
                            times["A100"] = {"ms": 0.5, "at": 1}
                        store.set("bests", f"local-dev__flash-kernels__{item['slug']}__triton", {"by_hardware": times})
                store.set("problems", problem_id(package.id, item["slug"]), {**item, "gym": package.id})
    if getattr(request, "param", None) == "flash-week":
        store.set("invites", "flash-week", {"uses_left": 2, "uses_total": 2, "expires_at": time.time() + 3600})
        store.set("settings", "auth", {"members_can_run": True})
        env.update(GYMHUB_AUTH="local", GYMHUB_SESSION_KEY="t" * 48)
    if getattr(request, "param", None) == "rattle-guest":
        from gymhub.gymversions import version_id

        env.update(GYMHUB_AUTH="local", GYMHUB_SESSION_KEY="t" * 48, GYMHUB_OPEN_COURSES="")
        store.set("gyms", "rattle", {"version": 1, "bundle": {"sha": "a" * 64},
                                    "problems": len(data["problems"]), "updated_at": now()}, merge=True)
        store.set("gym_versions", version_id("rattle", 1), {"source": "repo", "status": "published", "sha": "a" * 64})
        for item in data["problems"]:
            store.set("problems", problem_id("rattle", item["slug"]), {"version": 1}, merge=True)
    if getattr(request, "param", None) == "kernels":
        for gym, slug, lang in [("flash-attention", "normalized_row", "python"), ("flash-kernels", "fa2", "cuda")]:
            record = {"langs": {lang: {"first_solved": "2026-11-10T12:34:56"}}}
            store.set("user_progress", f"local-dev__{gym}", {
                "uid": "local-dev", "gym": gym, "data": {"version": 1, "exercises": {slug: record}},
            })
    if getattr(request, "param", None) == "guest":
        from tests.test_guest import guest_course
        guest_course(store)
        store.set("problems", "basics__double", {"langs": ["python", "cpp"]}, merge=True)
        store.set("invites", "guest-transfer", {"uses_left": 4, "uses_total": 4, "expires_at": time.time() + 3600})
        quiz = {"gym": "basics", "slug": "pick", "kind": "choice", "version": 1}
        store.set("problems", "basics__pick", {**quiz, "title": "Check your work", "order": 10,
                  "statement": "What is twice two?", "choices": [{"id": "a", "text": "Five"}, {"id": "b", "text": "Four"}]})
        store.set("answer_keys", "basics__pick", {**quiz, "key": {"correct": ["b"]}})
        env.update(GYMHUB_AUTH="local", GYMHUB_SESSION_KEY="t" * 48)
    if getattr(request, "param", None) == "flash":
        for gym in ("triton", "gpu"):
            _seed(store, gym)
            store.set("gyms", gym, {"source": "bundle", "visibility": "public"}, merge=True)
            store.set("problems", problem_id(gym, "causal_attention"), {"benchable": True}, merge=True)
    if getattr(request, "param", None) in ("prep", "ml100", "solutions"):
        extra = ("cuda", "gpu-interview") if request.param == "prep" else ("ml-fundamentals",)
        for gym in ("ml-coding", "llm-fundamentals", "pytorch-numpy", *extra):
            _seed(store, gym)
            store.set("gyms", gym, {"source": "bundle", "visibility": "public"}, merge=True)
            for slug, key in packages.answer_keys(packages.load(gym)).items():
                store.set("answer_keys", problem_id(gym, slug), {"key": key})
    if getattr(request, "param", None) == "solutions":
        from gymhub import jobqueue
        from gymhub.board import ml_solutions

        gym, slug = "pytorch-numpy", "segment_sum"
        pid = problem_id(gym, slug)
        tests = store.get("problems", pid)["tests_hash"]
        for uid in ("local-dev", "peer"):
            job = {"gym": gym, "slug": slug, "problem": pid, "lang": "python", "action": "test",
                   "uid": uid, "tests_hash": tests, "code": f"# {uid} <script>throw 1</script>",
                   "status": "done", "ok": True, "created_at": now(), "isolated": True}
            store.set("jobs", uid, job)
            jobqueue.record_solve(store, {**job, "id": uid})
        store.set("ml_solutions", ml_solutions._key("peer", gym, slug), {
            "uid": "peer", "gym": gym, "slug": slug, "job": "peer", "published": now(),
            "feed": pid + ":" + tests, "note": "Accumulate <b>by group</b>", "publication": "a" * 32,
        })
    if getattr(request, "param", None) in ("practice", "catalog"):
        from gymhub.envtasks import catalog
        if request.param == "practice":
            _seed(store, "slo")
        for gym in (("terminal", "teams", "terminal-bench") if request.param == "catalog" else ("terminal", "teams")):
            catalog.publish(store, packages.load(gym))
        env["GYMHUB_ENV_TASKS"] = "1"
    return code, questions


@pytest.fixture()
def live_board(tmp_path, request):
    reason = _playwright_ready()
    if reason and os.environ.get("GYMHUB_UI_CHECKS") == "required":
        pytest.fail(reason)
    if reason:
        pytest.skip(reason)
    db = tmp_path / "board.sqlite"
    env = {**os.environ, "GYMHUB_STORE": f"sqlite:{db}", "GYMHUB_AUTH": "dev", "GYMHUB_TRUST_JOBS": "1"}
    # Seeding is single-threaded. Reuse one connection for the hundreds of
    # catalog entries, then close it before uvicorn opens its own store.
    store = SqliteStore(db)
    with closing(store._connect()) as connection:
        connection.execute("pragma synchronous=off")
        store._connect = lambda: connection
        code, questions = _populate(store, tmp_path, request, env)
    port = _free_port()
    for name in ("GYMHUB_STORE_PREFIX", "K_SERVICE"):
        env.pop(name, None)
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "gymhub.board.app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + 30
        while True:
            try:
                urllib.request.urlopen(f"{base}/healthz", timeout=2)
                break
            except OSError:
                if server.poll() is not None or time.time() > deadline:
                    pytest.fail(f"the board did not start:\n{server.stdout.read() if server.poll() is not None else ''}")
                time.sleep(0.2)
        code_slug = code["problems"][0]["slug"]
        # One question of each kind the gym has (answer, choice, order, match, fill, essay, lesson...).
        kinds = {}
        for problem in questions["problems"]:
            kinds.setdefault(problem["kind"], problem["slug"])
        yield base, ["#/", "#/gyms", "#/tasks", "#/gym/algo", "#/gym/ml-fundamentals", f"#/gym/algo/{code_slug}",
                     *(f"#/gym/ml-fundamentals/{slug}" for kind, slug in sorted(kinds.items()) if kind != "code"),
                     "#/compute", "#/admin", "#/new-gym"]
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()


# A desktop window, then two phones (issue #112): Safari's and Chrome's screen sizes and touch.
DEVICES = ["desktop", "iPhone 13", "Pixel 7"]


def test_main_pages_load_without_errors(live_board):
    base, pages = live_board
    result = subprocess.run(["node", str(SCRIPT), f"--devices={','.join(DEVICES)}", base, *pages],
                            cwd=REPO, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, f"the browser check could not run:\n{result.stderr}"
    report = json.loads(result.stdout.strip().splitlines()[-1])
    assert set(report) == set(DEVICES)
    problems = {}
    for device, seen in report.items():
        assert set(seen) == set(pages), device
        problems.update({f"{device} {page}": found for page, found in seen.items() if found})
    assert not problems, "pages with errors:\n" + "\n".join(f"{page}: {found}" for page, found in problems.items())


@pytest.mark.parametrize("live_board", ["distributed"], indirect=True)
def test_distributed_gpu_lab(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_distributed_gpu.cjs"), base], cwd=REPO, check=True, timeout=180)


def test_course_navigation_on_exercise_pages(live_board):
    """Prev / Next along the course and a Contents drawer (gymhub/board/static/coursenav.js)."""
    base, _ = live_board
    slugs = [problem["slug"] for problem in packages.public_catalog(packages.load("ml-fundamentals"))["problems"]][:3]
    script = REPO / "tests" / "ui" / "check_coursenav.cjs"
    result = subprocess.run(["node", str(script), base, "ml-fundamentals", *slugs], cwd=REPO, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, f"the browser check could not run:\n{result.stderr}"
    problems = json.loads(result.stdout.strip().splitlines()[-1])["problems"]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_practice_journeys_and_drafts(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_practice_journeys.cjs"), base], cwd=REPO, check=True, timeout=150)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_agent_practice_scenarios(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_scenarios.cjs"), base], cwd=REPO, check=True, timeout=150)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_practice_review(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_practice_review.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_ai_model_picker(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ai_picker.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_selection_tutor(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_selection_tutor.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_interview_prep(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_interview_prep.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["chip-design"], indirect=True)
def test_chip_design(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_chip_design.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["kernels"], indirect=True)
def test_flash_course(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_course.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["kernels"], indirect=True)
def test_flash_paper_to_exercise_reports(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_journey.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["kernels"], indirect=True)
def test_flash_compare(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_compare.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["kernels"], indirect=True)
def test_flash_kernels(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_kernels.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["flash"], indirect=True)
def test_flash_attention_editor(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_flash_attention.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
def test_ml100_curriculum(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml100.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
def test_ml100_adaptive_review(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml100_review.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
def test_ml100_weekly(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml100_weekly.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["solutions"], indirect=True)
def test_ml100_solutions(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml100_solutions.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["solutions"], indirect=True)
@pytest.mark.parametrize("width", [1200, 390])
def test_ml100_reports(live_board, width):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml100_reports.cjs"), base, str(width)],
                   cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_private_plans_never_submit(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_private_plans.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_scratchpad_runtimes(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_scratch_runtimes.cjs"), base],
                   cwd=REPO, check=True, timeout=420 if os.environ.get("GYMHUB_REAL_PYTHON") else 120)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_numpy_lab(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_numpy_lab.cjs"), base], cwd=REPO, check=True, timeout=240)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
def test_tensor_refresher(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_tensor_refresher.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
def test_quick_refresher_pilot(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_quick_refresher.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["ml100"], indirect=True)
@pytest.mark.parametrize("gym", ["ml-coding", "ml-fundamentals"])
def test_ml_refresher(live_board, gym):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_ml_refresher.cjs"), base, gym], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["rattle-guest"], indirect=True)
def test_rattle_signed_out(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_rattle_guest.cjs"), base], cwd=REPO, check=True, timeout=60)


@pytest.mark.parametrize("live_board", ["rattle"], indirect=True)
def test_rattle_lesson_editor(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_rattle_lessons.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["catalog"], indirect=True)
def test_catalog_refresher(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_catalog_refresher.cjs"), base], cwd=REPO, check=True, timeout=360)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_tensor_practice(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_tensor_practice.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_daily_recall(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_daily_recall.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_tensor_cases(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_tensor_cases.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_teams_and_leaderboards(live_board):
    base, _ = live_board
    problems = packages.public_catalog(packages.load("algo"))["problems"]
    exercise = "#/gym/algo/" + next(problem["slug"] for problem in problems if problem["kind"] == "code")
    subprocess.run(["node", str(REPO / "tests/ui/check_competition.cjs"), base, exercise],
                   cwd=REPO, check=True, timeout=150)


def _check_static_ui(script):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    subprocess.run(["node", str(REPO / "tests/ui" / script), str(REPO / "gymhub/board/static")],
                   cwd=REPO, check=True, timeout=120)


def test_home_recommendations_goals_and_search():
    _check_static_ui("check_home.cjs")


def test_research_recommendations():
    _check_static_ui("check_research.cjs")



def test_paper_path():
    _check_static_ui("check_paper_path.cjs")


def test_paper_reader():
    _check_static_ui("check_paper_reader.cjs")


def test_paper_lessons():
    _check_static_ui("check_paper_lessons.cjs")


def test_paper_study():
    _check_static_ui("check_paper_study.cjs")


def test_paper_catalog():
    _check_static_ui("check_paper_catalog.cjs")


def test_imported_paper_paths():
    _check_static_ui("check_paper_library.cjs")


def test_learner_reports():
    _check_static_ui("check_learner_reports.cjs")


def test_flash_pilot():
    _check_static_ui("check_flash_pilot.cjs")


def test_profile_and_settings():
    _check_static_ui("check_member_pages.cjs")


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_course_search(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_course_search.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["guest"], indirect=True)
def test_guest_practice(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_guest.cjs"), base], cwd=REPO, check=True, timeout=240)


@pytest.mark.parametrize("live_board", ["guest"], indirect=True)
def test_guest_sign_in(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_guest_sign_in.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["guest"], indirect=True)
def test_learner_history(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_learner_history.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_pair_chat(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_pair_chat.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_visual_labs(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_visual_labs.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_agent_benchmark_explorer(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_agent_bench.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_engineering_team_missions(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_engineering.cjs"), base], cwd=REPO, check=True, timeout=150)


def test_guided_cache_mission(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_prefix.cjs"), base], cwd=REPO, check=True, timeout=90)


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_leadership_practice(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_leadership.cjs"), base], cwd=REPO, check=True, timeout=120)


def test_sunset_mission(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_sunset.cjs"), base], cwd=REPO, check=True, timeout=120)


def test_agent_intervention(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_premiere.cjs"), base], cwd=REPO, check=True, timeout=150)


def test_workspace_resize_and_vim(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_workspace.cjs"), base], cwd=REPO, check=True, timeout=100)


def test_boxoffice_competition(live_board):
    import json

    from gymhub import boxoffice

    base, _ = live_board
    out = subprocess.run(["node", str(REPO / "tests/ui/check_boxoffice.cjs"), base], cwd=REPO,
                         check=True, timeout=120, stdout=subprocess.PIPE, text=True)
    run = json.loads(out.stdout)
    result = boxoffice.replay(run["seed"], run["mode"], run["commands"])
    assert result.done and result.snapshot()["points"] == run["points"]


@pytest.mark.parametrize("live_board", ["practice"], indirect=True)
def test_daily_practice(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_daily.cjs"), base], cwd=REPO, check=True, timeout=120)


@pytest.mark.parametrize("live_board", ["prep"], indirect=True)
def test_retention_pilot(live_board):
    base, _ = live_board
    subprocess.run(["node", str(REPO / "tests/ui/check_retention.cjs"), base], cwd=REPO, check=True, timeout=150)
