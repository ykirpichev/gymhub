"""Medals on benchmarked exercises and track bosses (gymhub/medals.py)."""

import json
import time

from gymhub import jobqueue, medals, packages
from tests.test_board_auth import board, client, sign_in  # noqa: F401  (fixture)
from tests.test_gym_access import UIDS, _gym, people  # noqa: F401  (fixture)


def _output(mine, base, name="torch.compile"):
    verdict = f"{base / mine:.2f}x faster" if base >= mine else f"{mine / base:.2f}x slower"
    return (f"  time    {mine:.4f} ms median   min 0.1  max 0.2  15 runs on 128x4096\n"
            f"  memory  812.0 GB/s = 80% of this GPU's copy peak (1015 GB/s)   4.0 MiB moved\n"
            f"  torch   {base:.4f} ms   you are {verdict} than {name}\n")


def _bench(board, uid, mine, base, hardware="NVIDIA GB10", slug="p"):
    job_id = f"b{time.time_ns()}"
    board.store.set("jobs", job_id, {"gym": "g1", "slug": slug, "problem": f"g1__{slug}", "lang": "python", "action": "bench", "uid": uid,
                                     "created_by": "x@example.com", "isolated": True, "status": "running", "runner": "direct",
                                     "hardware": hardware, "created_at": time.time()})
    jobqueue.complete(board.store, job_id, "direct", {"status": "done", "ok": True, "output": _output(mine, base)})


def test_parse_and_grade():
    assert medals.parse(_output(2.0, 1.0)) == (2.0, 1.0, "torch.compile")
    assert medals.parse(_output(0.5, 1.0, "PyTorch")) == (0.5, 1.0, "PyTorch")
    assert medals.parse("  time    1.0 ms median") is None  # no baseline line: no medal
    t = medals.DEFAULT
    assert [medals.grade(r, t) for r in (0.3, 0.67, 0.99, 1.0, 3.0)] == ["bronze", "silver", "silver", "gold", "gold"]


def test_best_ratio_is_kept_and_shown(board, people):
    _gym(board, visibility="public", medals={"silver": 0.5, "gold": 1.0})
    eve = people["eve"]
    _bench(board, UIDS["eve"], 4.0, 1.0)                     # 0.25x: bronze
    assert eve.get("/api/gyms/g1").json()["medals"]["p"]["medal"] == "bronze"
    _bench(board, UIDS["eve"], 1.5, 1.0, hardware="NVIDIA H100")  # 0.67x: silver, on another GPU
    _bench(board, UIDS["eve"], 3.0, 1.0)                     # worse again: kept silver
    detail = eve.get("/api/gyms/g1/problems/p").json()["medals"]
    assert detail["thresholds"] == {"silver": 0.5, "gold": 1.0}
    assert detail["mine"]["medal"] == "silver" and detail["mine"]["hardware"] == "NVIDIA H100"
    assert detail["mine"]["baseline"] == "torch.compile"
    _bench(board, UIDS["eve"], 0.8, 1.0)                     # 1.25x: gold
    assert eve.get("/api/gyms/g1").json()["medals"]["p"]["medal"] == "gold"
    assert people["bob"].get("/api/gyms/g1").json()["medals"] == {}  # personal


def test_problem_thresholds_override_the_gym(board, people):
    _gym(board, visibility="public", medals={"silver": 0.5, "gold": 1.0})
    board.store.set("problems", "g1__p", {**board.store.get("problems", "g1__p"), "medals": {"silver": 1.5, "gold": 2.0}})
    _bench(board, UIDS["eve"], 1.0, 1.2)  # 1.2x: only bronze here
    assert people["eve"].get("/api/gyms/g1").json()["medals"]["p"]["medal"] == "bronze"


def test_gyms_without_medals_record_none(board, people):
    _gym(board, visibility="public")
    _bench(board, UIDS["eve"], 1.0, 2.0)
    assert board.store.get("medals", f"{UIDS['eve']}__g1") is None
    eve = people["eve"]
    assert eve.get("/api/gyms/g1").json()["medals"] == {}
    assert eve.get("/api/gyms/g1/problems/p").json()["medals"] is None


def test_account_deletion_removes_medals():
    from gymhub import accounts

    assert "medals" in accounts.OWN_BY_UID


def _package(tmp_path, tracks, medals_field=None, problem_extra=None):
    root = tmp_path / "g"
    for slug, kind in (("a", "code"), ("b", "code"), ("q", "choice")):
        d = root / "problems" / slug
        (d / "starter").mkdir(parents=True)
        meta = {"title": slug, "difficulty": "easy", "kind": kind, **((problem_extra or {}).get(slug, {}))}
        if kind == "choice":
            meta.update({"choices": [{"id": "x", "text": "x"}, {"id": "y", "text": "y"}]})
            (d / "answer.json").write_text(json.dumps({"answer": "x"}))
        (d / "problem.json").write_text(json.dumps(meta))
        (d / "PROBLEM.md").write_text(f"# {slug}\n")
        (d / "starter" / "solution.py").write_text("def solve():\n    pass\n")
    manifest = {"schema": 1, "id": "g", "title": "G", "description": "d", "runtime": "gymkit",
                "langs": [{"id": "python", "label": "Python", "editor": "python", "file": "solution.py"}], "tracks": tracks}
    if medals_field is not None:
        manifest["medals"] = medals_field
    (root / "gym.json").write_text(json.dumps(manifest))
    return packages.load(root)


def _boss_errors(errors):
    return [error for error in errors if "boss" in error or "medal" in error]


def test_package_boss_and_medals(tmp_path):
    good = _package(tmp_path / "1", [{"name": "T", "exercises": ["a", "b", "q"], "boss": "b"}], {"silver": 0.67, "gold": 1.0},
                    {"a": {"medals": {"silver": 1.0, "gold": 2.0}}})
    assert _boss_errors(packages.validate(good)) == []
    catalog = packages.public_catalog(good)
    assert catalog["gym"]["tracks"][0]["boss"] == "b" and catalog["gym"]["medals"] == {"silver": 0.67, "gold": 1.0}
    assert next(p for p in catalog["problems"] if p["slug"] == "a")["medals"] == {"silver": 1.0, "gold": 2.0}
    outside = _package(tmp_path / "2", [{"name": "T", "exercises": ["a"], "boss": "b"}, {"name": "U", "exercises": ["b", "q"]}])
    assert _boss_errors(packages.validate(outside))
    quiz = _package(tmp_path / "3", [{"name": "T", "exercises": ["a", "b", "q"], "boss": "q"}])
    assert _boss_errors(packages.validate(quiz))
    backwards = _package(tmp_path / "4", [{"name": "T", "exercises": ["a", "b", "q"]}], {"silver": 1.0, "gold": 0.5})
    assert _boss_errors(packages.validate(backwards))
    bad_problem = _package(tmp_path / "5", [{"name": "T", "exercises": ["a", "b", "q"]}], None, {"a": {"medals": {"gold": 1}}})
    assert _boss_errors(packages.validate(bad_problem))


def _bench_with_bet(board, uid, mine, base, bet):
    job_id = f"b{time.time_ns()}"
    board.store.set("jobs", job_id, {"gym": "g1", "slug": "p", "problem": "g1__p", "lang": "python", "action": "bench", "uid": uid,
                                     "created_by": "x@example.com", "isolated": True, "status": "running", "runner": "direct",
                                     "hardware": "NVIDIA GB10", "created_at": time.time(), "options": {"bet": bet}})
    jobqueue.complete(board.store, job_id, "direct", {"status": "done", "ok": True, "output": _output(mine, base)})


def test_runs_bets_and_calibration(board, people):
    _gym(board, visibility="public", medals={"silver": 0.5, "gold": 1.0})
    eve = people["eve"]
    _bench_with_bet(board, UIDS["eve"], 2.0, 1.0, 0.4)   # measured 0.5x
    _bench_with_bet(board, UIDS["eve"], 4.0, 1.0, 0.5)   # measured 0.25x, worse: best stays 0.5x
    assert eve.get("/api/gyms/g1").json()["calibration"] is None  # fewer than three bets
    _bench_with_bet(board, UIDS["eve"], 1.0, 1.0, 1.0)   # exact
    mine = eve.get("/api/gyms/g1/problems/p").json()["medals"]["mine"]
    assert [run["ratio"] for run in mine["runs"]] == [0.5, 0.25, 1.0] and [run["bet"] for run in mine["runs"]] == [0.4, 0.5, 1.0]
    assert mine["medal"] == "gold"
    gym = eve.get("/api/gyms/g1").json()
    assert gym["calibration"] == {"bets": 3, "within": 25}  # misses 25%, 100%, 0%: median 25%
    assert "runs" not in gym["medals"]["p"]  # the gym page gets the best only
    assert medals.bet_value(True) is None and medals.bet_value(0) is None and medals.bet_value(1000) is None


def test_bench_jobs_keep_a_sane_bet(board, people):
    _gym(board, visibility="public", medals={"silver": 0.5, "gold": 1.0})
    board.store.set("settings", "auth", {**board.store.get("settings", "auth"), "members_can_run": True})
    eve = people["eve"]
    for bet, kept in ((0.8, 0.8), ("fast", None), (-1, None)):
        response = eve.post("/api/jobs", json={"gym": "g1", "slug": "p", "lang": "python", "action": "bench", "code": "x",
                                               "options": {"bet": bet}}, headers={"X-Gymhub": "1"})
        assert response.status_code == 200, response.text
        job = board.store.get("jobs", response.json()["id"])
        assert job["options"].get("bet") == kept


def test_ladder_validation(tmp_path):
    rung = lambda target, title="Rung": {"title": title, "text": "Some theory.", "target": target}  # noqa: E731
    assert medals.ladder_errors([rung(0.5), rung(1.0)]) == []
    assert medals.ladder_errors([rung(0.5)])                          # one rung is not a ladder
    assert medals.ladder_errors([rung(1.0), rung(0.5)])               # targets climb
    assert medals.ladder_errors([rung(0.5), {"title": "x", "target": 1}])  # text missing
    tracks = [{"name": "T", "exercises": ["a", "b", "q"]}]
    with_medals = _package(tmp_path / "1", tracks, {"silver": 0.67, "gold": 1.0}, {"a": {"ladder": [rung(0.5), rung(1.0)]}})
    assert _boss_errors(packages.validate(with_medals)) == [] and not [e for e in packages.validate(with_medals) if "ladder" in e]
    assert next(p for p in packages.public_catalog(with_medals)["problems"] if p["slug"] == "a")["ladder"][1]["target"] == 1.0
    no_medals = _package(tmp_path / "2", tracks, None, {"a": {"ladder": [rung(0.5), rung(1.0)]}})
    assert [e for e in packages.validate(no_medals) if "ladder needs medals" in e]


def test_home_lists_medals_by_gym(board, people):
    _gym(board, visibility="public", medals={"silver": 0.5, "gold": 1.0})
    eve = people["eve"]
    assert eve.get("/api/home").json()["medals"] == {}
    _bench(board, UIDS["eve"], 1.5, 1.0)  # 0.67x: silver
    assert eve.get("/api/home").json()["medals"] == {"g1": {"p": "silver"}}
    assert people["bob"].get("/api/home").json()["medals"] == {}  # personal
