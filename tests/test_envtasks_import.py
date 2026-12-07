"""Environment tasks, M1 step 1: importing a Harbor task into a gym package (gymhub/envtasks/importer.py)
and how packages.py treats such a gym: validated, public parts only in the catalog, invisible to
runners and courses unless asked."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.envtasks import importer
from gymhub.envtasks.__main__ import main as cli

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")

REPO = Path(__file__).resolve().parents[1]
TASK = REPO / "examples" / "harbor-spike" / "fix-rate-limiter"


def _gym(tmp_path) -> Path:
    gym = tmp_path / "systems"
    (gym / "problems").mkdir(parents=True)
    (gym / "gym.json").write_text(json.dumps({
        "schema": 1, "id": "systems", "title": "Systems", "description": "Terminal and repository tasks.",
        "runtime": "harbor", "tracks": [{"name": "Debugging", "exercises": ["fix_rate_limiter"]}],
    }))
    return gym


def _imported(tmp_path) -> Path:
    gym = _gym(tmp_path)
    assert cli(["import", str(TASK), str(gym), "fix_rate_limiter", "--title", "Fix the rate limiter",
                "--difficulty", "easy", "--minutes", "20", "--license", "MIT"]) == 0
    return gym


def test_import_lays_out_a_valid_package(tmp_path):
    gym = _imported(tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    assert (problem / "task" / "task.toml").is_file() and (problem / "task" / "tests" / "harness.py").is_file()
    assert (problem / "PROBLEM.md").read_text() == (TASK / "instruction.md").read_text()
    meta = json.loads((problem / "problem.json").read_text())
    assert meta["kind"] == "env" and meta["minutes"] == 20
    assert meta["env"]["requires"] == {"cpus": 2, "memory_mb": 4096, "storage_mb": 10240, "gpus": 0}
    assert meta["env"]["workdir"] == "/app" and meta["env"]["source"] == {"license": "MIT"}
    assert os.access(problem / "task" / "tests" / "test.sh", os.X_OK)
    assert packages.validate(packages.load(gym)) == []


def test_catalog_has_public_parts_only(tmp_path):
    package = packages.load(_imported(tmp_path))
    catalog = packages.public_catalog(package)
    text = json.dumps(catalog)
    assert catalog["gym"]["runtime"] == "harbor"
    problem = catalog["problems"][0]
    assert problem["kind"] == "env" and problem["env"]["workdir"] == "/app"
    assert "Fix the rate limiter" in problem["statement"] or "rate limiter" in problem["statement"]
    for secret in ("reference(", "setpriv", "solve.sh", "hits[0] <= now"):
        assert secret not in text
    assert all("task" not in path.relative_to(package.problem_dir("fix_rate_limiter")).parts
               for path in package.public_files("fix_rate_limiter"))
    assert packages.answer_keys(package) == {}


def test_reference_changes_do_not_change_the_tests_hash(tmp_path):
    package = packages.load(_imported(tmp_path))
    before = package.tests_hash("fix_rate_limiter")
    (package.problem_dir("fix_rate_limiter") / "task" / "solution" / "solve.sh").write_text("#!/bin/bash\ntrue\n")
    assert package.tests_hash("fix_rate_limiter") == before
    (package.problem_dir("fix_rate_limiter") / "task" / "tests" / "harness.py").write_text("# changed\n")
    assert package.tests_hash("fix_rate_limiter") != before


def test_env_gyms_are_invisible_to_runners_and_courses_unless_asked(tmp_path, monkeypatch):
    gyms = tmp_path / "repo" / "gyms"
    gyms.mkdir(parents=True)
    _imported(gyms)
    assert packages.discover(gyms, include_uploads=True) == []
    assert [p.id for p in packages.discover(gyms, include_uploads=True, include_env=True)] == ["systems"]
    from gymhub import courses
    from gymhub.runner import adapters

    monkeypatch.setattr(adapters, "REPO", tmp_path / "repo")
    assert adapters.all_adapters() == {}
    assert courses.hosted_gyms(gyms) == [] and courses.courses(gyms) == []


@pytest.mark.parametrize("mutate,message", [
    (lambda p: (p / "task" / "solution" / "solve.sh").unlink(), "solve.sh is missing"),
    (lambda p: shutil.rmtree(p / "task"), "task/ (the Harbor task) is missing"),
    (lambda p: (p / "problem.json").write_text(json.dumps({**json.loads((p / "problem.json").read_text()),
                                                           "env": {"image": "python:3.12-slim"}})), "pinned by digest"),
    (lambda p: (p / "task" / "task.toml").write_text((p / "task" / "task.toml").read_text()
                                                    .replace('environment_mode = "separate"', 'environment_mode = "shared"')),
     "separate"),
])
def test_bad_env_exercises_are_refused(tmp_path, mutate, message):
    gym = _imported(tmp_path)
    mutate(gym / "problems" / "fix_rate_limiter")
    assert any(message in error for error in packages.validate(packages.load(gym)))


def test_import_refuses_unsafe_or_invalid_tasks(tmp_path):
    task = tmp_path / "task"
    shutil.copytree(TASK, task)
    (task / "environment" / "evil").symlink_to("/etc/passwd")
    with pytest.raises(importer.TaskImportError, match="symlinks"):
        importer.import_task(task, _gym(tmp_path), "x", "X")
    (task / "environment" / "evil").unlink()
    (task / "task.toml").write_text((task / "task.toml").read_text().replace('network_mode = "no-network"\nbuild',
                                                                             'network_mode = "public"\nbuild'))
    with pytest.raises(importer.TaskImportError, match="no-network"):
        importer.import_task(task, _gym(tmp_path / "b"), "x", "X")


@pytest.mark.skipif(os.environ.get("GYMHUB_DOCKER_TESTS") != "1" or not shutil.which("docker"),
                    reason="set GYMHUB_DOCKER_TESTS=1 with a Docker engine")
def test_check_in_docker_starter_fails_reference_passes_wrong_fails(tmp_path):
    gym = _imported(tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    (problem / "wrong").mkdir()
    (problem / "wrong" / "half_fix.sh").write_text("sed -i 's/hits\\[0\\] < now/hits[0] <= now/' /app/ratelimit/limiter.py\n")
    result = importer.check(problem)
    assert result["ok"], result
    assert [(c["check"], c["status"]) for c in result["checks"]] == [
        ("starter", "failed"), ("reference", "passed"), ("wrong/half_fix.sh", "failed")]


def test_pin_records_a_digest_image_and_catches_a_stale_one(tmp_path, capsys):
    gym = _imported(tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    assert cli(["env-digest", str(problem)]) == 0
    tag = capsys.readouterr().out.split()[-1]
    assert len(tag) == 16
    image = f"ghcr.io/example/task:env-{tag}@sha256:" + "a" * 64
    assert cli(["pin", str(problem), "ghcr.io/example/task:latest"]) == 1
    assert cli(["pin", str(problem), image]) == 0
    assert json.loads((problem / "problem.json").read_text())["env"]["image"] == image
    assert packages.validate(packages.load(gym)) == []
    # The environment changes after the image was built: validation says so.
    (problem / "task" / "environment" / "Dockerfile").write_text("FROM python:3.13-slim\n")
    assert any("rebuild and pin" in e for e in packages.validate(packages.load(gym)))
    assert cli(["pin", str(problem), image]) == 1


# --- RFC 002 team tasks: the public `team` block and parts/<id>.sh ------------------------------------

TEAM = {"parts": [{"id": "limiter", "title": "The limiter", "paths": ["ratelimit/limiter.py"], "weight": 0.4},
                  {"id": "clock", "title": "The clock", "paths": ["ratelimit/clock.py"], "weight": 0.4}],
        "system": {"title": "The whole service", "weight": 0.2}, "suggested_team": [2, 3]}


def _team_gym(tmp_path, team=TEAM, scripts=("limiter", "clock")) -> Path:
    gym = _imported(tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    meta = json.loads((problem / "problem.json").read_text())
    (problem / "problem.json").write_text(json.dumps({**meta, "team": team}))
    (problem / "parts").mkdir()
    for pid in scripts:
        (problem / "parts" / f"{pid}.sh").write_text("#!/bin/bash\ntrue\n")
    return gym


def test_team_block_is_public_and_reaches_the_task_version(tmp_path):
    from gymhub.envtasks import catalog, contracts

    package = packages.load(_team_gym(tmp_path))
    assert packages.validate(package) == []
    problem = packages.public_catalog(package)["problems"][0]
    assert problem["team"] == TEAM
    assert all("parts" not in path.relative_to(package.problem_dir("fix_rate_limiter")).parts
               for path in package.public_files("fix_rate_limiter"))  # the part fixes stay private
    version = catalog.versions(package)[0]
    pinned = {**version, "image": "ghcr.io/example/task@sha256:" + "a" * 64}
    assert version["team"] == TEAM and contracts.TaskVersion.from_dict(pinned).team == TEAM
    assert "team" in contracts.schema_summary()["TaskVersion"]


@pytest.mark.parametrize("team,scripts,message", [
    ({**TEAM, "parts": TEAM["parts"][:1]}, ("limiter",), "2 to 6 parts"),
    (TEAM, ("limiter",), "parts/clock.sh is missing"),
    ({**TEAM, "system": {"title": "x", "weight": 0.5}}, ("limiter", "clock"), "add up to 1.3"),
    ({**TEAM, "parts": [TEAM["parts"][0], {**TEAM["parts"][1], "id": "limiter"}]}, ("limiter",), "used twice"),
    ({**TEAM, "parts": [TEAM["parts"][0], {**TEAM["parts"][1], "paths": ["../etc/passwd"]}]}, ("limiter", "clock"), "paths"),
    ({**TEAM, "parts": [TEAM["parts"][0], {**TEAM["parts"][1], "id": "Clock!"}]}, ("limiter",), "lowercase"),
    ({**TEAM, "system": None}, ("limiter", "clock"), "team.system"),
    ({**TEAM, "parts": [TEAM["parts"][0], {**TEAM["parts"][1], "kind": "vibes"}]}, ("limiter", "clock"), '"judgment"'),
])
def test_bad_team_blocks_are_refused(tmp_path, team, scripts, message):
    errors = packages.validate(packages.load(_team_gym(tmp_path, team, scripts)))
    assert any(message in error for error in errors), errors


def test_a_part_the_author_marks_as_judgment_starts_as_a_judgment_card(tmp_path):
    from gymhub.envtasks import catalog, teamboard

    team = {**TEAM, "parts": [TEAM["parts"][0], {**TEAM["parts"][1], "kind": "judgment"}]}
    package = packages.load(_team_gym(tmp_path, team, ("limiter", "clock")))
    assert packages.validate(package) == []
    cards = teamboard._seed({"session_id": "s"}, catalog.versions(package)[0])["cards"]
    assert {cid: card["kind"] for cid, card in cards.items()} == {"limiter": "exact", "clock": "judgment"}


def test_check_runs_each_part_fix_and_wants_only_its_part(tmp_path, monkeypatch):
    """importer.check with a fake Docker: parts/<id>.sh must score part_<id> = 1, no other part, reward < 1."""
    from gymhub.envtasks import docker

    gym = _team_gym(tmp_path)
    problem = gym / "problems" / "fix_rate_limiter"
    (problem / "parts" / "limiter.sh").write_text("fix limiter\n")
    (problem / "parts" / "clock.sh").write_text("fix limiter\nfix clock\n")  # fixes too much: not a part on its own
    scripts = {}
    monkeypatch.setattr(docker, "build", lambda *a, **k: "img")
    monkeypatch.setattr(docker, "start", lambda image, config: f"c{len(scripts)}")
    monkeypatch.setattr(docker, "run", lambda name, script: scripts.__setitem__(name, script))
    monkeypatch.setattr(docker, "snapshot_of", lambda name, workdir: scripts.pop(name, ""))
    monkeypatch.setattr(docker, "remove", lambda name: None)

    def verify(image, tests, snap, config):
        if "solve" in snap or "rate" in snap:  # the reference (solve.sh of the spike task)
            return {"status": "passed", "reward": 1.0, "components": {"part_limiter": 1, "part_clock": 1, "system": 1}}
        comps = {"part_limiter": int("fix limiter" in snap), "part_clock": int("fix clock" in snap), "system": 0}
        reward = 0.4 * comps["part_limiter"] + 0.4 * comps["part_clock"]
        return {"status": "failed", "reward": reward, "components": comps}

    monkeypatch.setattr(docker, "verify", verify)
    result = importer.check(problem)
    by = {c["check"]: c for c in result["checks"]}
    assert by["parts/limiter.sh"]["ok"] and by["parts/limiter.sh"]["expected"] == "part limiter only"
    assert not by["parts/clock.sh"]["ok"] and not result["ok"]
