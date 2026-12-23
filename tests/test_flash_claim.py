"""The program behind "Rerun a claim yourself" in the FlashAttention reader (static/flash_claim.py)."""

import json
import os
import platform
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

PROGRAM = Path(__file__).parents[1] / "gymhub/board/static/flash_claim.py"


@pytest.fixture(scope="module")
def lab():
    return runpy.run_path(str(PROGRAM))


@pytest.mark.parametrize("seed", [0, 1])
@pytest.mark.parametrize("n", [256, 300, 1024])  # 300 leaves a short last tile
def test_tiled_matches_dense(lab, n, seed):
    q, k, v = lab["inputs"](n, seed=seed)
    np.testing.assert_allclose(lab["tiled"](q, k, v), lab["dense"](q, k, v), atol=lab["TOLERANCE"])


@pytest.mark.parametrize("merge", ["average", "no_rescale", "skip_last"])
def test_faulty_merges_are_caught(lab, merge):
    report = lab["run"]("output", merge=merge)
    assert report["verdict"][0] == "caught"
    assert "says nothing against the paper" in report["verdict"][2]


def test_a_weak_input_is_inconclusive(lab):
    assert lab["run"]("output")["verdict"][0] == "agrees"
    for merge in ("correct", "average"):
        status, _, why = lab["run"]("output", merge=merge, scores="equal")["verdict"]
        assert status == "inconclusive"
        assert "average the tile outputs" in why and "last tile" not in why


def test_short_last_tile_exposes_averaging_even_when_scores_match(lab):
    report = lab["run"]("output", n=300, scores="equal", merge="average")
    assert report["verdict"][0] == "caught"
    assert "44 tokens" in report["verdict"][2]
    assert dict(report["environment"])["Merge"] == "average the tile outputs"
    assert "--n 300" in report["command"]


def test_memory_growth(lab):
    report = lab["run"]("memory", n=512)
    assert report["verdict"][0] == "agrees", report["rows"]
    # A tiled version that keeps the full table must not pass as linear.
    lab["check_memory"].__globals__["tiled"], tiled = lab["dense"], lab["tiled"]
    try:
        assert lab["run"]("memory", n=512)["verdict"][0] == "differs"
    finally:
        lab["check_memory"].__globals__["tiled"] = tiled


@pytest.mark.parametrize("dense_ms, tiled_ms, status", [(5, 2, "agrees"), (2, 5, "differs"), (3, 3, "inconclusive"), (30, 31, "inconclusive")])
def test_speed_verdicts(lab, monkeypatch, dense_ms, tiled_ms, status):
    scope = lab["check_speed"].__globals__
    now = [0.0]
    monkeypatch.setattr(scope["time"], "perf_counter", lambda: now[0])
    monkeypatch.setitem(scope, "clock_step", lambda: 1e-6)
    noise = iter([0, .4, .2, .1, .3] * 10)

    def work(ms):
        def call(*_):
            now[0] += (ms + next(noise)) / 1000
            return np.zeros((1, 1))
        return call

    monkeypatch.setitem(scope, "dense", work(dense_ms))
    monkeypatch.setitem(scope, "tiled", work(tiled_ms))
    rows, verdict, trials = lab["check_speed"](256, 0)
    assert len(trials["Dense"]) == len(trials["Tiled"]) == 9
    assert verdict[0] == status, rows
    # A CPU timing never settles the paper's GPU number, whichever way it goes.
    assert "can’t confirm or refute" in verdict[2]


@pytest.mark.parametrize("fault", [1.0, np.nan])
def test_speed_requires_matching_outputs(lab, monkeypatch, fault):
    monkeypatch.setitem(lab["check_speed"].__globals__, "tiled", lambda q, k, v: np.full_like(q, fault))
    report = lab["run"]("speed", n=256)
    assert report["verdict"][0] == "inconclusive" and "Timing skipped" in report["verdict"][1]
    assert report["trials_ms"] == {}
    assert "median" not in lab["as_text"](report)


def test_speed_recipe_includes_individual_trials(lab):
    report = lab["run"]("speed", n=256)
    text = lab["as_text"](report)
    assert "GPU: Not measured" in text and "after 2 warm-up runs" in text
    for name in ("Dense", "Tiled"):
        values = report["trials_ms"][name]
        assert len(values) == 9
        assert ", ".join(f"{value:.6g}" for value in values) in text


def test_speed_needs_a_fine_enough_clock(lab, monkeypatch):
    monkeypatch.setitem(lab["check_speed"].__globals__, "clock_step", lambda: 1.0)
    assert lab["check_speed"](256, 0)[1][0] == "inconclusive"


def test_recipe_reruns_and_stays_anonymous(lab, tmp_path):
    command = [sys.executable, str(PROGRAM), "--claim", "output", "--merge", "average", "--seed", "3", "--n", "256"]
    text = subprocess.check_output(command, cwd=tmp_path, text=True, encoding="utf-8", env={"PYTHONUTF8": "1"})
    assert "Rerun: python flash_claim.py --claim output --merge average --scores random --n 256 --seed 3" in text
    assert "GPU: Not measured" in text
    assert "flash_claim.py " + lab["revision"](PROGRAM.read_text(encoding="utf-8")) in text
    assert str(Path.home()) not in text and str(PROGRAM.parent) not in text
    assert platform.node() not in text


def test_bad_settings(lab):
    for settings in ({"claim": "gpu"}, {"merge": "x"}, {"n": 10**6}):
        with pytest.raises(ValueError):
            lab["run"](**settings)


def test_reader_shows_the_programs_report(lab):
    from tests.test_ui import _playwright_ready

    if reason := _playwright_ready():
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    reports = {}
    for settings in ({"claim": "output", "merge": "correct", "scores": "random"}, {"claim": "output", "merge": "average", "scores": "random"},
                     {"claim": "output", "merge": "average", "scores": "equal"},
                     {"claim": "output", "merge": "average", "scores": "equal", "n": 300}, {"claim": "memory"}, {"claim": "speed", "n": 256}):
        report = lab["run"](**settings)
        if settings["claim"] == "speed":
            report["verdict"][0] = "differs"  # the timing itself depends on this machine
        reports["-".join(str(value) for key, value in settings.items() if key != "n" or settings["claim"] == "output")] = {
            "report": report, "text": lab["as_text"](report)}
    subprocess.run(["node", str(PROGRAM.parents[3] / "tests/ui/check_claim_lab.cjs"), str(PROGRAM.parent), json.dumps(reports)],
                   check=True, timeout=120)
