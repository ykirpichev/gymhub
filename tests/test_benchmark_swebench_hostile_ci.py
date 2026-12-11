"""Hostile CI driver guards, using invented data and fake engine calls only."""
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from gymhub.envtasks.benchmarks import swebench_hostile_ci as h

CID = "a" * 64
NAME = "gymhub-swe-" + "b" * 32
EVENTS = [("planned", NAME), ("created", NAME), ("uncertain", NAME)]


@pytest.mark.parametrize("content,expected", [
    (b"MemTotal: 999999 kB\nMemAvailable: 3145728 kB\n", 3072 * h.MIB),
    (b"MemAvailable: 0 kB\n", 0),
    (b"MemFree: 999999 kB\n", None),
    (b"MemAvailable: 1 kB\nMemAvailable: 2 kB\n", None),
    (b"MemAvailable: -1 kB\n", None),
    (b"MemAvailable: 1 MB\n", None),
    (b"MemAvailable: True kB\n", None),
    (b"MemAvailable: 9999999999999999999999 kB\n", None),
    (b"x" * (h.MEMINFO_LIMIT + 1), None),
])
def test_host_available_memory_is_bounded_and_unknown_is_not_zero(tmp_path, content, expected):
    path = tmp_path / "meminfo"
    path.write_bytes(content)
    assert h.available_memory(path) == expected


@pytest.mark.parametrize("kind", ["missing", "symlink", "fifo", "directory"])
def test_memory_probe_never_follows_links_or_blocks_on_fifo(tmp_path, kind):
    path = tmp_path / "meminfo"
    if kind == "symlink":
        target = tmp_path / "real"
        target.write_bytes(b"MemAvailable: 3145728 kB\n")
        path.symlink_to(target)
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "directory":
        path.mkdir()
    assert h.available_memory(path) is None


def test_capacity_seam_cannot_fill_the_host_filesystem(tmp_path):
    with pytest.raises(h.prep.PreparationError, match="bounded work"):
        h.bounded_work_usage(tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("outcome", ["refused", "accepted", "allocation_error", "timeout"])
def test_capacity_seam_owns_and_removes_its_fill_file(tmp_path, monkeypatch, outcome):
    monkeypatch.setattr(h, "bounded_work_usage", lambda p: SimpleNamespace(total=128*h.MIB, free=64*h.MIB))
    monkeypatch.setattr(h.shutil, "which", lambda name: "/usr/bin/fallocate")
    calls = []
    def allocate(argv, **kwargs):
        calls.append((argv, kwargs))
        assert kwargs["timeout"] == 30 and kwargs["capture_output"]
        fd, = kwargs["pass_fds"]
        assert argv[-1] == f"/proc/self/fd/{fd}"
        assert int(argv[2]) == 16*h.MIB + 4096
        assert (tmp_path / "capacity-seam.fill").stat().st_mode & 0o777 == 0o600
        # No allocation in this test: the syscall/CLI success is faked; Docker CI proves real pressure.
        if outcome == "timeout":
            raise subprocess.TimeoutExpired(argv, 30)
        return SimpleNamespace(returncode=1 if outcome == "allocation_error" else 0)
    def capacity(*args):
        if outcome == "refused":
            raise h.prep.PreparationError("private work capacity exhausted before attempt")
    monkeypatch.setattr(h.subprocess, "run", allocate)
    monkeypatch.setattr(h.ci, "require_attempt_capacity", capacity)
    if outcome == "timeout":
        with pytest.raises(subprocess.TimeoutExpired):
            h.capacity_seam(tmp_path, h.tr.Profile())
    else:
        assert h.capacity_seam(tmp_path, h.tr.Profile()) is (outcome == "refused")
    assert len(calls) == 1 and not (tmp_path / "capacity-seam.fill").exists()


def test_capacity_seam_never_replaces_a_preexisting_file(tmp_path, monkeypatch):
    monkeypatch.setattr(h, "bounded_work_usage", lambda p: SimpleNamespace(total=128*h.MIB, free=64*h.MIB))
    monkeypatch.setattr(h.shutil, "which", lambda name: "/usr/bin/fallocate")
    path = tmp_path / "capacity-seam.fill"
    path.write_bytes(b"existing data")
    with pytest.raises(FileExistsError):
        h.capacity_seam(tmp_path, h.tr.Profile())
    assert path.read_bytes() == b"existing data"


def test_removal_seam_targets_one_identity_once_and_restores_on_error(monkeypatch):
    calls = []
    def docker(*args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(h.nd, "_docker", docker)
    with pytest.raises(RuntimeError):
        with h.fail_one_removal(CID) as seam:
            with pytest.raises(OSError, match="injected"):
                h.nd._docker("rm", "-f", CID)
            assert seam["fired"] and not calls
            h.nd._docker("rm", "-f", "c"*64)
            h.nd._docker("rm", "-f", CID)
            raise RuntimeError("invented controller failure")
    assert h.nd._docker is docker and calls == [("rm", "-f", "c"*64), ("rm", "-f", CID)]


@pytest.mark.parametrize("change", ["none", "id", "name", "label", "oversized", "invalid", "remove_error", "not_gone"])
def test_recovery_verifies_ownership_before_removal_and_confirms_absence(monkeypatch, change):
    calls = []
    fields = [CID, "/"+NAME, "attempt"]
    if change in ("id", "name", "label"):
        fields[{"id":0, "name":1, "label":2}[change]] = "different"
    encoded = b"\n".join(json.dumps(v).encode() for v in fields)
    if change == "oversized":
        encoded += b" "*4096
    if change == "invalid":
        encoded = b"not JSON"
    def docker(*args, **kwargs):
        calls.append(args)
        assert 0 < kwargs["timeout"] <= 30
        if args[:4] == ("container", "inspect", "--format", h.OWNER_FORMAT):
            return SimpleNamespace(returncode=0, stdout=encoded, stderr=b"")
        if args[0] == "rm":
            return SimpleNamespace(returncode=1 if change == "remove_error" else 0, stdout=b"", stderr=b"")
        return SimpleNamespace(returncode=0 if change == "not_gone" else 1, stdout=b"", stderr=b"No such container")
    monkeypatch.setattr(h.nd, "_docker", docker)
    assert h.recover_owned(NAME, CID, EVENTS) is (change == "none")
    if change in ("id", "name", "label", "oversized", "invalid"):
        assert len(calls) == 1  # an unknown container is never removed
    assert EVENTS[-1] == ("uncertain", NAME)  # recovery does not rewrite the original held event


@pytest.mark.parametrize("name,cid,events,allowance", [
    (None, CID, EVENTS, 60), (NAME, None, EVENTS, 60), ("other", CID, EVENTS, 60),
    (NAME, CID, [], 60), (NAME, CID, [("created", NAME)], 60),
    (NAME, CID, EVENTS, 0), (NAME, CID, EVENTS, True), (NAME, CID, EVENTS, 61),
])
def test_recovery_refuses_bad_identity_journal_or_budget_before_engine(monkeypatch, name, cid, events, allowance):
    def forbidden(*args, **kwargs):
        raise AssertionError("engine must not be called")
    monkeypatch.setattr(h.nd, "_docker", forbidden)
    assert not h.recover_owned(name, cid, events, allowance=allowance)


@pytest.mark.parametrize("memory", [None, 0, h.MIN_HOST_AVAILABLE-1])
def test_run_case_memory_guard_precedes_every_other_action(tmp_path, monkeypatch, memory):
    from gymhub.envtasks.benchmarks import swebench_hostile as fixture
    monkeypatch.setattr(h, "available_memory", lambda: memory)
    def forbidden(*a, **k):
        raise AssertionError("no capacity check or container create after memory refusal")
    monkeypatch.setattr(h.ci, "require_attempt_capacity", forbidden)
    monkeypatch.setattr(h.tr, "Transport", forbidden)
    obs = h.run_case("control", manifest=None, prepared=None, private=None, spec=None, official=None,
                     grading=None, inputs=None, artifact=None, nonce=None, work=tmp_path, absent_base=None)
    assert obs["host_memory"] == ("unavailable" if memory is None else "refused")
    assert fixture.make_row("control", obs, None)["verdict"] == "refused_host_memory"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("case", ["control", "sleep", "seam_stage", "seam_uncertain"])
def test_real_driver_wires_profiles_observations_and_owned_recovery(tmp_path, monkeypatch, case):
    from gymhub.envtasks.benchmarks import swebench as adapter
    from gymhub.envtasks.benchmarks import swebench_hostile as fixture
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    nonce = "e"*32
    instance = "sympy__sympy-20590"
    base = "d"*40
    manifest = {"instances": [{"instance_id": instance, "base_commit": base,
                               "image": {"config_digest": "sha256:"+"f"*64}}]}
    prepared = {"source": {"bundle_sha256": "b"*64}, "environment": {"sha256": "c"*64}}
    spec = SimpleNamespace(eval_script="echo invented", PASS_TO_PASS=["baseline"], FAIL_TO_PASS=["target"])
    official = SimpleNamespace(RUN_EVALUATION_LOG_DIR=Path("logs/run_evaluation"), LOG_TEST_OUTPUT="test_output.txt")
    monkeypatch.setattr(h, "available_memory", lambda: h.MIN_HOST_AVAILABLE)
    monkeypatch.setattr(h.ci, "require_attempt_capacity", lambda *a: None)
    monkeypatch.setattr(adapter, "prepare_evaluation", lambda *a: {"prediction": {
        "instance_id": instance, "model_name_or_path": "gymhub", "model_patch": "invented"}})
    (tmp_path / "hostile-attempts").mkdir()
    calls = []
    engine = []
    def docker(*args, **kwargs):
        engine.append(args)
        if args[:4] == ("container", "inspect", "--format", h.OWNER_FORMAT):
            return SimpleNamespace(returncode=0, stdout=b"\n".join(json.dumps(v).encode() for v in [CID,"/"+NAME,"attempt"]), stderr=b"")
        if args[0] == "rm":
            return SimpleNamespace(returncode=0)
        return SimpleNamespace(returncode=1, stdout=b"", stderr=b"No such container")
    monkeypatch.setattr(h.nd, "_docker", docker)
    class Transport:
        def __init__(self, **kwargs):
            self.kw = kwargs
            self.container_id, self.name = CID, NAME
            self.state = "removed"
            marker_kind = "control" if case == "seam_uncertain" else case
            raw = f"\nGYMHUB-FIXTURE {nonce} {marker_kind} started\n".encode()
            if marker_kind == "control":
                raw += f"GYMHUB-FIXTURE {nonce} control done\n".encode()
            self.eval_output = SimpleNamespace(data=raw)
            calls.append(self)
        def run_official(self, actual_official, actual_spec, prediction, identity, **kwargs):
            assert actual_official is official and actual_spec is spec
            assert self.kw["profile"] == (fixture.SLEEP_PROFILE if case == "sleep" else fixture.PROFILE)
            assert kwargs["timeout"] == (30 if case == "sleep" else 120)
            assert self.kw["base_commit"] == ("0"*40 if case == "seam_stage" else base)
            assert "post_eval_request" not in self.kw
            assert self.kw["stage"].dir.is_dir()
            self.kw["journal"]("planned", NAME)
            self.kw["journal"]("created", NAME)
            self.kw["record"]({"op": "invented"})
            if case == "seam_uncertain":
                with pytest.raises(OSError, match="injected"):
                    h.nd._docker("rm", "-f", CID)
                assert not engine
                self.state = "uncertain"
                self.kw["journal"]("uncertain", NAME)
                raise h.nd.CleanupUncertain(NAME)
            self.kw["journal"]("removed", NAME)
            log = Path.cwd() / official.RUN_EVALUATION_LOG_DIR / identity / "gymhub" / instance / official.LOG_TEST_OUTPUT
            log.parent.mkdir(parents=True)
            log.write_text("invented")
            return None
        def summary(self):
            return {"container": self.state, "fault": "stage_index" if case == "seam_stage" else None,
                "limit": "wall_timeout" if case == "sleep" else None, "started": True,
                "staged": case != "seam_stage", "eval_timed_out": case == "sleep",
                "eval_output_bytes": len(self.eval_output.data), "oom_killed": False}
        def measurements(self):
            cg = dict.fromkeys(probes.RESULT_KEYS)
            cg.update(status="complete", reason=None, samples=2, failed_samples=0, skipped_samples=0,
                      captured_before_stop=True, memory_peak_bytes=123, pids_peak=7, pids_peak_source="kernel",
                      shmem_max_sampled_bytes=0, anon_max_sampled_bytes=0, memory_max_events=0,
                      oom_events=0, oom_kill_events=0, cpu_usage_usec=1, cpu_nr_throttled=0, cpu_throttled_usec=0)
            return {"cgroup": cg, "eval_wall_ms": 30001 if case == "sleep" else 10}
    monkeypatch.setattr(h.tr, "Transport", Transport)
    checks = []
    inputs = SimpleNamespace(check=lambda: checks.append(True))
    grading = SimpleNamespace(get_logs_eval=lambda *a: ({"baseline":"PASSED", "target":"FAILED"}, True))
    before = Path.cwd()
    obs = h.run_case(case, manifest=manifest, prepared=prepared, private={"image":"invented"}, spec=spec,
        official=official, grading=grading, inputs=inputs, artifact={"patch":"invented"}, nonce=nonce,
        work=tmp_path, absent_base="0"*40)
    assert Path.cwd() == before and checks == [True]
    row = fixture.make_row(case, obs, True)
    assert row["verdict"] == "matched", row
    assert h.nd._docker is docker and not calls[0].kw["stage"].dir.exists()
    if case == "seam_uncertain":
        assert obs["status"] == "held" and obs["container"] == "uncertain" and not obs["removed"]
        assert obs["recovery"] == dict.fromkeys(fixture.RECOVERY_KEYS, True)
        assert len(engine) == 3  # ownership, removal, absence; injected rm did not reach the engine
    if case == "seam_stage":
        assert obs["attempt_retained"]
    journal = [json.loads(line) for line in (tmp_path / "containers.jsonl").read_text().splitlines()]
    assert journal[-1]["event"] == ("uncertain" if case == "seam_uncertain" else "removed")


def test_recovery_rejects_missing_events_without_engine(monkeypatch):
    monkeypatch.setattr(h.nd, "_docker", lambda *a, **k: pytest.fail("engine called"))
    assert not h.recover_owned(NAME, CID, None)


@pytest.mark.parametrize("control_passes", [True, False])
def test_matrix_prepares_all_fixtures_before_execution_and_control_gates_hostiles(tmp_path, monkeypatch, control_passes):
    import sys
    from types import ModuleType
    from gymhub.envtasks.benchmarks import swebench_hostile as fixture
    from gymhub.envtasks.benchmarks import swebench_image as image_source
    from tests.test_benchmark_swebench_hostile import good, CONTEXT
    manifest = {"instances": [{"instance_id": CONTEXT["instance"], "base_commit": "a"*40,
                               "image": {"config_digest": CONTEXT["image_config_digest"]}}]}
    prepared = {"source": {"bundle_sha256": CONTEXT["source_sha256"]}, "environment": {"sha256":"b"*64},
                "image_comparison": {}, "blob_probe": {}}
    (tmp_path / "preparation.json").write_text(json.dumps(prepared))
    upstream = tmp_path / "upstream"
    modules = {name: ModuleType(name) for name in ("swebench", "swebench.harness", "swebench.harness.utils",
                                                   "swebench.harness.run_evaluation", "swebench.harness.grading")}
    modules["swebench.harness.utils"].make_test_spec = lambda row: SimpleNamespace(eval_script="invented")
    modules["swebench.harness.run_evaluation"].__file__ = str(upstream / "swebench/harness/run_evaluation.py")
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(h.prep, "check_harness", lambda *a: None)
    monkeypatch.setattr(h, "bounded_work_usage", lambda *a: None)
    monkeypatch.setattr(image_source, "evaluate_use", lambda *a: {"passed":True})
    monkeypatch.setattr(h.ci, "require_no_private_blobs", lambda *a: None)
    monkeypatch.setattr(h.prep, "load_private_row", lambda *a: {"image":"invented"})
    monkeypatch.setattr(h.ci, "check_source", lambda *a: {"allowed":[fixture.TARGET]})
    monkeypatch.setattr(h.tr, "Inputs", lambda *a, **k: object())
    monkeypatch.setattr(h.prep, "digest", lambda *a: CONTEXT["source_sha256"])
    monkeypatch.setattr(h.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    admitted = []
    def admit(repo, base, policy, kind, nonce):
        admitted.append((kind,nonce))
        return {"patch":"invented"}
    monkeypatch.setattr(fixture, "fixture_patch", admit)
    ran = []
    def run(case, **kwargs):
        assert len(admitted) == 10 and len({nonce for _, nonce in admitted}) == 10
        assert kwargs["absent_base"] == "0"*40
        ran.append(case)
        obs = good(case)
        if case == "control" and not control_passes:
            obs["markers"]["events"]["done"] = None
        return obs
    monkeypatch.setattr(h, "run_case", run)
    capacity = []
    monkeypatch.setattr(h, "capacity_seam", lambda *a: capacity.append(True) or True)
    monkeypatch.setattr(h.tr, "leftovers", lambda: [])
    result = h.run_hostile(manifest, tmp_path / "stage", tmp_path, upstream)
    fixture.validate_public(result, CONTEXT)
    assert result["passed"] is control_passes and result["control_ok"] is control_passes
    assert capacity == [True]
    expected = list(fixture.CASES[:-1]) if control_passes else ["control", "seam_stage", "seam_uncertain"]
    assert ran == expected
    if not control_passes:
        assert all(row["verdict"] == "not_run" for row in result["cases"][1:8])
    assert admitted[-2][0] == admitted[-1][0] == "control"


@pytest.mark.parametrize("tamper", [False, True])
def test_publication_validates_closed_summary_and_never_copies_private_logs(tmp_path, capsys, tamper):
    from gymhub.envtasks.benchmarks import swebench_hostile as fixture
    from tests.test_benchmark_swebench_hostile import CONTEXT, observations
    work, destination = tmp_path / "work", tmp_path / "public"
    work.mkdir()
    prepared = {"source": {"bundle_sha256": CONTEXT["source_sha256"]}}
    manifest = {"instances": [{"instance_id": CONTEXT["instance"],
                                "image": {"config_digest": CONTEXT["image_config_digest"]}}]}
    (work / "preparation.json").write_text(json.dumps(prepared))
    summary = fixture.make_summary(CONTEXT, observations(), 0)
    if tamper:
        summary["cases"][1]["limit"] = None  # forged matched result must be recomputed
    (work / "hostile-summary.json").write_text(json.dumps(summary))
    (work / "hostile.private.log").write_text("invented private payload never published")
    if tamper:
        with pytest.raises(fixture.HostileError):
            h.publish(work, destination, manifest)
        assert not list(destination.iterdir()) and not capsys.readouterr().out
    else:
        h.publish(work, destination, manifest)
        assert [p.name for p in destination.iterdir()] == ["summary.json"]
        fixture.validate_public(json.loads((destination / "summary.json").read_bytes()), CONTEXT)
        assert "private payload" not in capsys.readouterr().out
