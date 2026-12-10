"""Environment tasks, M0 (RFC 001; docs/design/stateful-tasks/): contracts, session states, snapshots,
the Harbor layout, and compatibility: nothing about today's gyms, jobs or routing changes."""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from gymhub import packages, routing
from gymhub.envtasks import adapter, contracts, enabled, snapshot, states

REPO = Path(__file__).resolve().parents[1]
SPIKE = REPO / "examples" / "harbor-spike"
TASK = SPIKE / "fix-rate-limiter"


# --- flag and compatibility -------------------------------------------------------------------------


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("GYMHUB_ENV_TASKS", raising=False)
    assert enabled() is False
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    assert enabled() is True


# Where environment tasks touch the rest of the code. Each import is lazy and reached only by an env
# exercise or a verify_env job; adding a place here is a decision, not an accident. board/workers.py: the
# worker endpoints of browser workspaces (envtasks/remote.py: saving one, and its end).
ENTRY_POINTS = {"gymhub/packages.py", "gymhub/jobqueue.py", "gymhub/runner/agent.py", "gymhub/runner/backends.py",
                "gymhub/board/app.py", "gymhub/taskcli.py", "gymhub/board/workers.py",
                "gymhub/accounts.py",  # Your data and account deletion cover task data (envtasks/accountdata.py)
                "gymhub/gpufallback.py"}  # the cloud GPU fallback prices its runs with envtasks/spend.py


def test_only_the_known_entry_points_import_envtasks():
    pattern = re.compile(r"^\s*(from|import)\s+gymhub\.envtasks|from gymhub import .*\benvtasks\b", re.M)
    users = {str(path.relative_to(REPO)) for folder in ("gymhub", "gymkit", "gpu_gym", "pool")
             for path in (REPO / folder).rglob("*.py")
             if "envtasks" not in path.parts and pattern.search(path.read_text())}
    assert users == ENTRY_POINTS
    for path in ENTRY_POINTS:  # never at import time: modules load exactly as before
        assert not re.search(r"^(from|import)\s+gymhub\.envtasks", (REPO / path).read_text(), re.M)


def test_native_runtimes_unchanged():
    assert packages.RUNTIMES == {"gymkit", "gpu_gym"}
    assert packages.UPLOAD_RUNTIMES == {"gymkit", "gpu_gym"}
    assert set(contracts.RUNTIMES_NATIVE) == packages.RUNTIMES
    for runtime in packages.RUNTIMES:
        assert adapter.capabilities(runtime) == adapter.BATCH  # no session lifecycle forced on them
    with pytest.raises(adapter.Unsupported):
        adapter.require("gymkit", "start")


def test_harbor_runtime_needs_env_exercises(tmp_path):
    """A gym.json naming the new runtime validates only with kind "env" exercises, and the reverse."""
    (tmp_path / "problems" / "x").mkdir(parents=True)
    (tmp_path / "problems" / "x" / "problem.json").write_text(json.dumps({"title": "x", "difficulty": "easy"}))
    (tmp_path / "problems" / "x" / "PROBLEM.md").write_text("x")
    (tmp_path / "gym.json").write_text(json.dumps({"schema": 1, "id": "env-demo", "title": "x", "description": "x",
                                                   "runtime": "harbor"}))
    errors = packages.validate(packages.load(tmp_path))
    assert any("goes with runtime harbor" in error for error in errors)


def _gyms():
    found = packages.discover(REPO / "gyms", include_uploads=True)
    if not found:
        pytest.skip("gyms/ is empty: run python -m gymhub.gymsfetch")
    return found


def test_every_existing_gym_maps_to_a_native_task_version_and_routes_as_before():
    for package in _gyms():
        gym_doc = {"title": package.manifest.get("title"), "runtime": package.runtime,
                   "requires": package.manifest.get("requires")}
        before = {lang: routing.requirements(package.id, gym_doc, lang) for lang in ("python", "cpp", "cuda", "triton")}
        for slug in package.slugs()[:5]:
            view = contracts.native_task_version(package.id, slug, gym_doc, "sha256:" + "0" * 64)
            again = contracts.TaskVersion.from_dict(view.to_dict())
            assert again.runtime == package.runtime in contracts.RUNTIMES_NATIVE
            assert again.requires == dict(package.manifest.get("requires") or {})
        after = {lang: routing.requirements(package.id, gym_doc, lang) for lang in before}
        assert after == before


def test_old_job_and_gym_documents_route_unchanged():
    """Documents written before RFC 001 carry none of its fields; routing reads them as it always did."""
    old_gym = {"title": "GPU", "requires": {"gpu": True}}
    assert routing.requirements("gpu", old_gym, "cuda") == {"gpu": True, "tools": ["nvcc"]}
    assert routing.requirements("gpu", None, "pytorch") == {"gpu": True, "tools": []}  # GPU_GYMS fallback
    caps = {"gpus": [], "tools": ["g++"], "arch": "x86_64", "sandbox": False, "bundles": True}
    job = {"gym": "algo", "action": "test", "isolated": False}
    assert routing.unmet(caps, routing.requirements("algo", {}, "cpp")) is None
    assert routing.for_job(caps, job) is caps
    assert routing.misses_target("w1", caps, job) is False


# --- contracts --------------------------------------------------------------------------------------


def _task_version(**overrides):
    values = dict(gym_id="systems", task_id="fix-rate-limiter", version="0.1.0", digest="sha256:" + "a" * 64,
                  runtime="harbor", image="ghcr.io/x/env@sha256:" + "b" * 64, modes=["practice", "competition"])
    values.update(overrides)
    return contracts.TaskVersion(**values)


def test_documents_round_trip_and_refuse_newer_schemas():
    tv = _task_version()
    tv.validate()
    assert contracts.TaskVersion.from_dict(tv.to_dict()) == tv
    assert tv.id == "systems__fix-rate-limiter__aaaaaaaaaaaaaaaa"
    with pytest.raises(contracts.UnknownSchema):
        contracts.TaskVersion.from_dict({**tv.to_dict(), "schema": 2})
    with pytest.raises(contracts.BadDocument):
        contracts.TaskVersion.from_dict({**tv.to_dict(), "image": "python:3.12-slim"})  # not pinned
    # Unknown extra keys (a newer additive field) are ignored, not fatal.
    assert contracts.TaskVersion.from_dict({**tv.to_dict(), "future_field": 1}) == tv


def test_schema_field_names_are_pinned():
    """Renaming or removing a field needs a schema bump: this list changes only with SCHEMA."""
    summary = contracts.schema_summary()
    assert contracts.SCHEMA == 1
    assert summary["Submission"] == ["submission_id", "session_id", "snapshot", "snapshot_ref", "idempotency_key",
                                     "submitted_at", "size_bytes"]
    assert summary["Result"][:4] == ["submission_id", "status", "reward", "components"]
    assert {"lease_id", "started_at", "deadline", "entrant", "fault"} <= set(summary["Session"])


@pytest.mark.parametrize("humans,agents,view", [
    (1, 0, "human"), (0, 1, "agent"), (1, 1, "human+agent"), (2, 0, "human-team"), (3, 0, "human-team"),
    (0, 2, "agent-team"), (2, 1, "hybrid-team"), (1, 2, "hybrid-team"),
])
def test_roster_views(humans, agents, view):
    members = [{"kind": "human", "id": f"u{i}"} for i in range(humans)] + \
              [{"kind": "agent", "id": f"a{i}", "model": "claude-sonnet-5-5"} for i in range(agents)]
    entrant = contracts.Entrant.from_dict({"entrant_id": "e1", "owner_uid": "u0", "name": "team", "members": members})
    assert entrant.view() == view
    frozen = entrant.snapshot()
    entrant.members.append({"kind": "agent", "id": "late"})
    assert len(frozen["members"]) == humans + agents  # the session keeps the roster it started with


def test_errors_are_never_scored_and_only_verified_results_rank():
    with pytest.raises(contracts.BadDocument):
        contracts.Result.from_dict({"submission_id": "s", "status": "infra_error", "reward": 0})
    error = contracts.Result.from_dict({"submission_id": "s", "status": "verifier_error"})
    assert error.reward is None and not error.rankable()
    local = contracts.Result.from_dict({"submission_id": "s", "status": "passed", "reward": 1})
    assert not local.rankable()  # self-reported by default
    trusted = contracts.Result.from_dict({"submission_id": "s", "status": "failed", "reward": 0, "tier": "trusted_worker"})
    assert trusted.rankable()


def test_submission_ids_are_idempotent():
    assert contracts.submission_id("s1", "k1") == contracts.submission_id("s1", "k1")
    assert contracts.submission_id("s1", "k1") != contracts.submission_id("s1", "k2")
    assert contracts.submission_id("s1", "k1") != contracts.submission_id("s2", "k1")


# --- session state machine --------------------------------------------------------------------------


def _session(**overrides):
    return {"session_id": "s1", "task_version_id": "t", "entrant": {}, "mode": "practice", "state": "queued",
            "lease_id": "L1", "history": [], **overrides}


def test_happy_path_and_clock_starts_once():
    s = _session()
    s = states.transition(s, "provisioning", "worker", 1, lease_id="L1")
    s = states.transition(s, "ready", "worker", 2, lease_id="L1")
    s = states.transition(s, "running", "entrant", 3)
    s = states.transition(s, "running", "entrant", 9)  # a reconnect: no-op, clock unchanged
    s = states.transition(s, "submitted", "entrant", 10)
    s = states.transition(s, "verifying", "worker", 11, lease_id="L1")
    s = states.transition(s, "completed", "worker", 12, lease_id="L1")
    assert s["started_at"] == 2
    assert [h["to"] for h in s["history"]] == ["provisioning", "ready", "running", "submitted", "verifying", "completed"]
    contracts.Session.from_dict(s)


def test_stale_lease_and_wrong_actor_are_refused():
    s = _session(state="verifying")
    with pytest.raises(states.BadTransition, match="stale lease"):
        states.transition(s, "completed", "worker", 1, lease_id="OLD")
    with pytest.raises(states.BadTransition):
        states.transition(s, "completed", "entrant", 1)
    with pytest.raises(states.BadTransition):
        states.transition(_session(state="queued"), "running", "entrant", 1)  # no skipping provisioning


def test_lost_verifier_lease_re_verifies_the_same_snapshot():
    s = _session(state="verifying", worker_id="w1", submission_id="sub_x")
    s = states.transition(s, "submitted", "board", 5)
    assert s["lease_id"] == "" and s["worker_id"] == "" and s["submission_id"] == "sub_x"


def test_terminal_states_are_final_and_failures_carry_a_fault():
    for terminal in states.TERMINAL:
        assert not states.allowed(terminal, "queued", "admin")
    with pytest.raises(states.BadTransition, match="fault"):
        states.transition(_session(state="ready"), "failed", "board", 1)
    failed = states.transition(_session(state="provisioning"), "failed", "board", 1, fault="infra", error="no image")
    assert failed["fault"] == "infra"
    assert not states.allowed("verifying", "expired", "board")  # a submitted attempt is graded, never expired
    assert states.allowed("running", "cancelled", "entrant")


def test_timeouts():
    s = _session(state="running", started_at=100, deadline=100 + 2700, budget={"idle_sec": 300}, last_activity_at=200)
    assert states.timed_out(s, 400) is None
    assert states.timed_out(s, 500) == "expired"  # idle
    assert states.timed_out({**s, "last_activity_at": 2790}, 2800) == "expired"  # wall clock
    assert states.timed_out({**s, "state": "submitted"}, 10_000) is None


# --- snapshots --------------------------------------------------------------------------------------


def _tar(entries):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, kind, payload in entries:
            info = tarfile.TarInfo(name)
            info.mtime = 12345
            if kind == "file":
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            elif kind == "dir":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif kind == "symlink":
                info.type, info.linkname = tarfile.SYMTYPE, payload
                tar.addfile(info)
            elif kind == "fifo":
                info.type = tarfile.FIFOTYPE
                tar.addfile(info)
    return out.getvalue()


def test_snapshots_are_deterministic_and_drop_caches():
    a = _tar([("app", "dir", None), ("app/b.py", "file", b"b"), ("app/a.py", "file", b"a"),
              ("app/__pycache__/a.pyc", "file", b"x")])
    b = _tar([("app", "dir", None), ("app/a.py", "file", b"a"), ("app/b.py", "file", b"b")])
    snap_a, snap_b = snapshot.normalize(a, strip="app"), snapshot.normalize(b, strip="app")
    assert snap_a == snap_b
    assert snapshot.digest(snap_a).startswith("sha256:")
    assert [m.name for m in snapshot.safe_members(snap_a)] == ["a.py", "b.py"]


@pytest.mark.parametrize("entries,message", [
    ([("../evil", "file", b"x")], "leaves the workspace"),
    ([("link", "symlink", "/etc/passwd")], "symlink leaves"),
    ([("link", "symlink", "../../etc")], "symlink leaves"),
    ([("pipe", "fifo", None)], "not a file"),
    # Names that look inside but resolve outside through another symlink (x/y -> .. is the workspace root).
    ([("x", "dir", None), ("x/y", "symlink", ".."), ("f", "symlink", "x/y/../tests/harness.py")], "symlink leaves"),
    ([("x", "dir", None), ("x/y", "symlink", ".."), ("x/y/z", "symlink", "../logs")], "beneath a symlink"),
    ([("a", "symlink", "b"), ("b", "symlink", "a")], "loops or chains"),  # a loop
    ([("d", "symlink", "."), ("d/f", "file", b"x")], "beneath a symlink"),
    ([("x", "dir", None), ("x/y", "symlink", ".."), ("t", "symlink", "x/y/../tests"), ("t/h.py", "file", b"x")],
     "symlink leaves|beneath a symlink"),
])
def test_unsafe_snapshots_are_refused(entries, message):
    with pytest.raises(snapshot.BadSnapshot, match=message):
        snapshot.normalize(_tar(entries))


def test_symlinks_that_stay_inside_are_kept():
    entries = [("lib", "dir", None), ("lib/real.py", "file", b"x"), ("lib64", "symlink", "lib"),
               ("node_modules", "dir", None), ("node_modules/.bin", "dir", None),
               ("node_modules/.bin/tool", "symlink", "../pkg/cli.js"), ("up", "symlink", "lib/.."),
               ("via", "symlink", "lib64/real.py"), ("dangling", "symlink", "nowhere/yet")]
    snap = snapshot.normalize(_tar(entries))
    assert sorted(m.name for m in snapshot.safe_members(snap) if m.issym()) == [
        "dangling", "lib64", "node_modules/.bin/tool", "up", "via"]


def test_safe_members_checks_chains_in_a_stored_snapshot():
    # A snapshot that skipped normalize (an older board, a hand-made tar) is checked again before extraction.
    raw = _tar([("x", "dir", None), ("x/y", "symlink", ".."), ("f", "symlink", "x/y/../etc/passwd")])
    with pytest.raises(snapshot.BadSnapshot, match="symlink leaves"):
        snapshot.safe_members(raw)


def test_snapshot_size_limit(monkeypatch):
    monkeypatch.setattr(snapshot, "MAX_BYTES", 10)
    with pytest.raises(snapshot.BadSnapshot, match="MiB"):
        snapshot.normalize(_tar([("big", "file", b"x" * 11)]))


# --- the Harbor layout ------------------------------------------------------------------------------


needs_tomllib = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib is Python 3.11+")


@needs_tomllib
def test_the_spike_task_is_a_valid_harbor_task():
    from gymhub.envtasks import harbor

    assert harbor.validate(TASK) == []
    assert harbor.requirements(TASK) == {"cpus": 2, "memory_mb": 4096, "storage_mb": 10240, "gpus": 0}


@needs_tomllib
def test_harbor_tasks_gymhub_refuses(tmp_path):
    from gymhub.envtasks import harbor

    task = tmp_path / "t"
    shutil.copytree(TASK, task)
    toml = (task / "task.toml").read_text()
    (task / "task.toml").write_text(toml.replace('environment_mode = "separate"', 'environment_mode = "shared"')
                                    .replace('network_mode = "no-network"\nbuild', 'network_mode = "public"\nbuild'))
    (task / "environment" / "link").symlink_to("/etc/passwd")
    errors = "\n".join(harbor.validate(task))
    assert "separate" in errors and "no-network" in errors and "symlinks" in errors


def test_reward_parsing_matches_harbor_and_errors_are_verifier_errors():
    from gymhub.envtasks import harbor

    assert harbor.parse_reward(b'{"reward": 1, "tests_passed": 4}', None) == (1.0, {"reward": 1, "tests_passed": 4})
    assert harbor.parse_reward(None, b"0.5\n") == (0.5, {"reward": 0.5})
    assert harbor.parse_reward(b'{"reward": 0}', b"1") == (0.0, {"reward": 0})  # json wins, as in harbor 0.28.0
    for bad_json, bad_txt in [(None, None), (b"", None), (b"{oops", None), (b'{"reward": NaN}', None),
                              (b'{"score": 1}', None), (b'{"reward": 2}', None), (b'{"reward": true}', None),
                              (None, b"abc"), (None, b"inf")]:
        with pytest.raises(harbor.VerifierError):
            harbor.parse_reward(bad_json, bad_txt)


# --- the whole lifecycle in Docker (opt-in: builds an image) ---------------------------------------


@pytest.mark.skipif(os.environ.get("GYMHUB_DOCKER_TESTS") != "1" or not shutil.which("docker"),
                    reason="set GYMHUB_DOCKER_TESTS=1 with a Docker engine")
@needs_tomllib
def test_spike_lifecycle_in_docker():
    result = subprocess.run([sys.executable, str(SPIKE / "spike.py"), str(TASK)], capture_output=True, text=True,
                            timeout=900)
    lines = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    assert result.returncode == 0, result.stdout + result.stderr
    assert {line["scenario"]: line["ok"] for line in lines} == {
        "starter": True, "reference": True, "plausible-wrong": True, "tamper-outside-workspace": True,
        "forge-reward-from-solution-code": True, "starter-snapshot-is-deterministic": True}
