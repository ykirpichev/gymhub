"""CI artifact boundary tests using tiny invented archives, never benchmark data."""
import hashlib
import io
from pathlib import Path
import tarfile

import pytest

from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
from gymhub.envtasks.benchmarks.swebench_preparation import PreparationError


def bundle(tmp_path, name, *, kind=tarfile.REGTYPE, mode=0o644):
    path = tmp_path / "source.tar"
    with tarfile.open(path, "w") as archive:
        member = tarfile.TarInfo(name)
        member.type, member.mode = kind, mode
        member.size = 3 if kind == tarfile.REGTYPE else 0
        member.linkname = "../outside" if kind == tarfile.SYMTYPE else ""
        archive.addfile(member, io.BytesIO(b"abc") if kind == tarfile.REGTYPE else None)
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_exact_artifact_digest_required_before_extraction(tmp_path):
    path, _ = bundle(tmp_path, "source.py")
    with pytest.raises(PreparationError, match="integrity"):
        ci.extract_source(path, tmp_path / "out", "0" * 64)
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", ["../escape", "/absolute", "a/../../escape", "a\\b", "a//b"])
def test_solver_archive_never_writes_escape_paths(tmp_path, name):
    path, digest = bundle(tmp_path, name)
    with pytest.raises(PreparationError):
        ci.extract_source(path, tmp_path / "out", digest)
    assert not (tmp_path / "out").exists() and not (tmp_path / "escape").exists()


@pytest.mark.parametrize("kind,mode", [(tarfile.SYMTYPE, 0o644), (tarfile.LNKTYPE, 0o644), (tarfile.REGTYPE, 0o4755)])
def test_solver_archive_rejects_links_and_privileged_modes(tmp_path, kind, mode):
    path, digest = bundle(tmp_path, "source.py", kind=kind, mode=mode)
    with pytest.raises(PreparationError):
        ci.extract_source(path, tmp_path / "out", digest)


def test_valid_solver_archive_extracts_without_executing(tmp_path):
    path, digest = bundle(tmp_path, "bin/run", mode=0o755)
    ci.extract_source(path, tmp_path / "out", digest)
    assert (tmp_path / "out/bin/run").read_bytes() == b"abc"
    assert (tmp_path / "out/bin/run").stat().st_mode & 0o777 == 0o755


def test_journal_rejects_unknown_events(tmp_path):
    journal = ci.journal_at(tmp_path)
    journal("planned", "gymhub-swe-synthetic")
    with pytest.raises(PreparationError):
        journal("candidate-output", "private data")
    assert "private data" not in (tmp_path / "containers.jsonl").read_text()


@pytest.mark.parametrize("name", [".git/hooks/post-checkout", ".git/info/attributes", ".git/objects/info/alternates", ".git/config"])
def test_solver_git_metadata_cannot_supply_hooks_or_custom_config(tmp_path, name):
    path, digest = bundle(tmp_path, name)
    with pytest.raises(PreparationError, match="Git"):
        ci.extract_source(path, tmp_path / "out", digest)
    assert not (tmp_path / "out").exists()


def test_diagnostics_never_publish_log_text():
    import json
    secret = b"invented-hidden-test-name-and-payload"
    counts = ci.output_diagnostics(b"+ conda activate testbed\nPermission denied: " + secret + b"\n")
    ci.validate_diagnostics(counts)
    assert counts["permission_denied"] == 1 and counts["phase"] == "conda_activate"
    assert secret.decode() not in json.dumps(counts)
    counts["raw_log"] = secret.decode()
    with pytest.raises(PreparationError):
        ci.validate_diagnostics(counts)


def test_private_output_redirects_native_file_descriptors(tmp_path, capfd):
    import os
    log = tmp_path / "private.log"
    with ci.private_output(log):
        print("synthetic-python-private")
        os.write(1, b"synthetic-native-private\n")
        os.write(2, b"synthetic-stderr-private\n")
    out, err = capfd.readouterr()
    assert "private" not in out + err
    assert all(word in log.read_text() for word in ("python-private", "native-private", "stderr-private"))


@pytest.mark.parametrize("container,fault,limit,report,expected", [
    ("uncertain", "engine", "output_limit", None, "held"),
    ("removed", "engine", "output_limit", None, "infra_error"),
    ("removed", None, "output_limit", None, "failed"),
    ("removed", None, None, None, "failed"),
    ("not_created", None, None, None, "infra_error"),
])
def test_classification_preserves_cleanup_and_infrastructure_precedence(container, fault, limit, report, expected):
    summary = {"container":container,"fault":fault,"limit":limit,"started":True,"staged":True,"oom_killed":False}
    assert ci.classify(summary, report, "synthetic__grading-1") == expected


def test_publication_refuses_unknown_failure_fields(tmp_path):
    import json
    work = tmp_path / "work"; work.mkdir()
    (work / "failure.json").write_text(json.dumps({"status":"failed","phase":"run","raw":"synthetic private"}))
    with pytest.raises(PreparationError):
        ci.publish(work, tmp_path / "public", {})
    assert not list((tmp_path / "public").iterdir())


def test_observed_candidate_oom_is_not_excluded_as_an_engine_fault():
    summary = {"container":"removed","fault":"engine","limit":None,"started":True,"staged":True,"oom_killed":True}
    assert ci.classify(summary, None, "synthetic__grading-1") == "failed"
    summary["staged"] = False
    assert ci.classify(summary, None, "synthetic__grading-1") == "infra_error"


def test_oom_cannot_hide_a_transport_interface_fault():
    summary = {"container":"removed","fault":"refused","limit":None,"started":True,"staged":True,"oom_killed":True}
    assert ci.classify(summary, None, "synthetic__grading-1") == "infra_error"


@pytest.mark.parametrize("change", ["manifest", "source", "environment", "eval", "profile", "recipe",
                                    "probe_recipe", "image_recipe", "post_eval_recipe"])
def test_execution_version_changes_with_every_execution_input(monkeypatch, change):
    from dataclasses import replace
    from gymhub.envtasks.benchmarks.swebench_transport import Profile
    manifest = {"synthetic": "pinned"}
    prepared = {"source": {"bundle_sha256": "a" * 64}, "environment": {"sha256": "b" * 64}}
    script, profile = b"synthetic eval", Profile()
    before = ci.execution_version(manifest, prepared, script, profile)
    if change == "manifest":
        manifest["synthetic"] = "different"
    elif change == "source":
        prepared["source"]["bundle_sha256"] = "c" * 64
    elif change == "environment":
        prepared["environment"]["sha256"] = "c" * 64
    elif change == "eval":
        script += b" changed"
    elif change == "profile":
        profile = replace(profile, eval_wall_sec=30)
    else:
        digest = ci.prep.digest
        name = {"probe_recipe": "swebench_probes.py", "image_recipe": "swebench_image.py", "post_eval_recipe": "swebench_post_eval.py"}.get(change, "swebench_transport.py")
        monkeypatch.setattr(ci.prep, "digest", lambda path: "d" * 64 if path.name == name else digest(path))
    assert ci.execution_version(manifest, prepared, script, profile) != before


def test_execution_version_ignores_dictionary_order():
    from gymhub.envtasks.benchmarks.swebench_transport import Profile
    prepared = {"source": {"bundle_sha256": "a" * 64}, "environment": {"sha256": "b" * 64}}
    assert ci.execution_version({"a": 1, "b": 2}, prepared, b"eval", Profile()) == ci.execution_version(
        {"b": 2, "a": 1}, prepared, b"eval", Profile())


def test_capacity_guard_accounts_for_utf8_expansion(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from gymhub.envtasks.benchmarks.swebench_transport import Profile
    # A 32 MiB free-space floor allowed a worst-case 24 MiB decoded eval log plus exec logs.
    monkeypatch.setattr(ci.shutil, "disk_usage", lambda path: SimpleNamespace(free=32 * 1024**2))
    with pytest.raises(PreparationError, match="capacity"):
        ci.require_attempt_capacity(tmp_path, Profile())
    monkeypatch.setattr(ci.shutil, "disk_usage", lambda path: SimpleNamespace(free=48 * 1024**2))
    ci.require_attempt_capacity(tmp_path, Profile())


# --- the @4 public summary: measurements beside, never inside, the verdicts ---------------------------------

MANIFEST = {"instances": [{"instance_id": "synthetic__grading-1",
                           "verifier_test_counts": {"baseline": 21, "target": 1},
                           "image": {"config_digest": "sha256:" + "c" * 64,
                                     "source_use_policy": {"id": "pristine_bundle@1", "config_digest": "sha256:" + "c" * 64,
                                                           "head_relation": "base", "mode_widenings": 0}}}]}


def _cgroup(status="complete"):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    value = dict.fromkeys(probes.RESULT_KEYS)
    value.update(status=status, reason=None, samples=11, failed_samples=0, skipped_samples=0,
                 captured_before_stop=True)
    if status == "unavailable":
        value.update(reason="no_pid", samples=0, captured_before_stop=False)
        return value
    value.update(memory_peak_bytes=900 * 1024**2, pids_peak=40, pids_peak_source="kernel",
                 shmem_max_sampled_bytes=1024, anon_max_sampled_bytes=2048, memory_max_events=0, oom_events=0,
                 oom_kill_events=0, cpu_usage_usec=10**7, cpu_nr_throttled=None, cpu_throttled_usec=None)
    if status == "partial":
        value.update(reason="sample_failed", failed_samples=1)
    return value


def _controller(peak=True):
    return {"platform": "linux", "service_memory_peak_bytes": 400 * 1024**2 if peak else None,
            "service_peak_source": "kernel" if peak else "unavailable", "rss_reported_unit": "kibibytes",
            "rss_self_bytes": 90 * 1024**2, "rss_largest_child_bytes": 60 * 1024**2}


def _image_comparison():
    result = dict.fromkeys(ci.image_source.KEYS, 0)
    result.update(schema=ci.image_source.SCHEMA, passed=True, head_is_base=True,
                  head_tree_is_base_tree=True, holds_history_beyond_base=False,
                  tracked_files=4, head_files=4, head_parent_is_base=False,
                  base_commit_present=True, base_tree_matches=True,
                  archive_members=20, archive_bytes=10240,
                  git_objects=8, git_metadata_bytes=2000, refs=1)
    return result


def _post_eval(count=1):
    from gymhub.envtasks.benchmarks.swebench_transport import Profile
    pe = ci.post_eval
    caps = pe.caps_from_profile(Profile())
    request = pe.encode_request([(f"sympy/invented{i}.py", "a" * 40) for i in range(count)])
    fields = ["found", "testbed", str(count), str(count), "0", "0", "0", "not_applicable", *("-",) * 5]
    for name in pe.MOUNT_NAMES:
        fields.extend([str(caps[name] * 256), "1", "4096"])
    return pe.parse_output((pe.OUTPUT_MAGIC + " " + " ".join(fields) + "\n").encode(), request, caps)


def summary(*, statuses=("complete",) * 6, peak=True, work_samples=12, matrix_passed=True, leftovers=0):
    rows = []
    for candidate, lane in ci.ATTEMPTS:
        rows.append({"candidate": candidate, "lane": lane, "status": "passed" if candidate == "reference" else "failed",
                     "matches": True, "baseline_passed": 21, "target_passed": 1 if candidate == "reference" else 0,
                     "post_eval": _post_eval(0 if candidate == "starter" else 1),
                     "output_bytes": 5000, "removed": True, "source_staged": True, "diagnostics": ci.output_diagnostics(b""),
                     "measurements": {"cgroup": _cgroup(statuses[len(rows)]), "eval_wall_ms": 4200}})
    work = {"work_used_max_sampled_bytes": 300 * 1024**2 if work_samples else None, "work_samples": work_samples,
            "work_failed_samples": 0}
    measurements = ci.run_measurements([row["measurements"]["cgroup"] for row in rows], _controller(peak), work)
    return {"schema": ci.SCHEMA, "instance": "synthetic__grading-1", "source_sha256": "a" * 64,
            "harness_revision": ci.adapter.HARNESS_REVISION, "official_task": True, "trusted_live_scoring": False,
            "matrix_passed": matrix_passed, "post_eval_passed": True,
            "passed": matrix_passed and leftovers == 0 and measurements["gate"] == "complete",
            "attempts": rows, "leftovers": leftovers, "empty_artifact_reward": 0, "private_postimages_in_bundle": 0,
            "environment_bytes": 10**9, "measurements": measurements, "image_comparison": _image_comparison(),
            "image_use": ci.image_source.evaluate_use(_image_comparison(), MANIFEST["instances"][0]["image"])}


def test_a_complete_measured_matrix_passes():
    value = summary()
    ci.validate_public_summary(value, MANIFEST)
    assert value["passed"] and value["measurements"]["gate"] == "complete"
    assert value["measurements"]["profile_frozen"] is False
    assert value["measurements"]["scope"] == "one_linux_runner_one_instance"


@pytest.mark.parametrize("kw,gate", [
    ({"statuses": ("complete",) * 5 + ("unavailable",)}, "partial"),
    ({"statuses": ("complete",) * 5 + ("partial",)}, "partial"),
    ({"peak": False}, "partial"),
    ({"work_samples": 7}, "partial"),
    ({"statuses": ("unavailable",) * 6, "peak": False, "work_samples": 0}, "unavailable"),
])
def test_missing_measurements_fail_the_run_but_keep_every_attempt_status(kw, gate):
    value = summary(**kw)
    ci.validate_public_summary(value, MANIFEST)
    assert value["measurements"]["gate"] == gate and value["matrix_passed"] and not value["passed"]
    assert [row["status"] for row in value["attempts"]] == [row["status"] for row in summary()["attempts"]]


def _drop_row_measurements(v):
    del v["attempts"][0]["measurements"]


@pytest.mark.parametrize("change", [
    lambda v: v.pop("measurements"),
    lambda v: v.pop("matrix_passed"),
    lambda v: v.update(extra=1),
    lambda v: v.update(schema="gymhub-swebench-execution@1"),
    _drop_row_measurements,
    lambda v: v["attempts"][0]["measurements"].update(log="x"),
    lambda v: v["attempts"][0]["measurements"].update(eval_wall_ms=-1),
    lambda v: v["attempts"][0]["measurements"].update(eval_wall_ms=ci.MAX_EVAL_WALL_MS + 1),
    lambda v: v["attempts"][0]["measurements"].update(eval_wall_ms=1.5),
    lambda v: v["attempts"][0]["measurements"]["cgroup"].pop("pids_peak"),
    lambda v: v["attempts"][0]["measurements"]["cgroup"].update(path="/sys/fs/cgroup/x"),
    lambda v: v["attempts"][0]["measurements"]["cgroup"].update(memory_peak_bytes=2**40 * 1024),
    lambda v: v["attempts"][1]["measurements"].update(cgroup={**_cgroup("unavailable"), "memory_peak_bytes": 0}),
    lambda v: v["measurements"].update(gate="partial"),                  # gate disagrees with its parts
    lambda v: v["measurements"].update(profile_frozen=True),
    lambda v: v["measurements"].update(scope="all_runners"),
    lambda v: v["measurements"].update(work_samples=13),
    lambda v: v["measurements"].update(work_used_max_sampled_bytes=None),  # samples without a value
    lambda v: v["measurements"]["controller"].update(rss_reported_unit="bytes"),
    lambda v: v["measurements"]["controller"].update(service_memory_peak_bytes=None),
    lambda v: v["measurements"]["controller"].update(private="x"),
    lambda v: v.update(passed=False),                                     # verdict disagrees with its parts
    lambda v: v.update(matrix_passed=False),
    lambda v: v.update(attempts=v["attempts"][::-1]),
    lambda v: v.update(trusted_live_scoring=True),
])
def test_the_public_summary_is_strict(change):
    value = summary()
    ci.validate_public_summary(value, MANIFEST)
    change(value)
    with pytest.raises(PreparationError):
        ci.validate_public_summary(value, MANIFEST)


def test_a_partial_gate_cannot_claim_a_pass():
    value = summary(peak=False)
    value["passed"] = True
    with pytest.raises(PreparationError, match="verdict"):
        ci.validate_public_summary(value, MANIFEST)


def test_work_usage_is_a_bounded_sample_never_zero_when_missing(tmp_path, monkeypatch):
    from types import SimpleNamespace
    usage = ci.WorkUsage(tmp_path)
    values = iter([10, 30, 20])
    monkeypatch.setattr(ci.shutil, "disk_usage", lambda path: SimpleNamespace(used=next(values)))
    for _ in range(3):
        usage.sample()
    assert usage.result() == {"work_used_max_sampled_bytes": 30, "work_samples": 3, "work_failed_samples": 0}
    def broken(path):
        raise OSError("gone")
    monkeypatch.setattr(ci.shutil, "disk_usage", broken)
    failed = ci.WorkUsage(tmp_path)
    for _ in range(ci.MAX_WORK_SAMPLES + 5):
        failed.sample()
    assert failed.result() == {"work_used_max_sampled_bytes": None, "work_samples": 0,
                               "work_failed_samples": ci.MAX_WORK_SAMPLES}


def test_an_invalid_sampler_result_is_published_as_unavailable():
    from types import SimpleNamespace
    transport = SimpleNamespace(measurements=lambda: {"cgroup": {"status": "complete", "memory_peak_bytes": 0},
                                                      "eval_wall_ms": -5})
    measured = ci.attempt_measurements(transport)
    assert measured["eval_wall_ms"] is None
    assert (measured["cgroup"]["status"], measured["cgroup"]["reason"]) == ("unavailable", "result_invalid")
    assert measured["cgroup"]["memory_peak_bytes"] is None
    absent = ci.attempt_measurements(SimpleNamespace(measurements=lambda: {"cgroup": None, "eval_wall_ms": None}))
    assert absent["cgroup"]["status"] == "unavailable"


def test_publication_reports_the_gate_and_matrix_separately(tmp_path, capsys):
    import json
    work = tmp_path / "work"; work.mkdir()
    (work / "summary.json").write_text(json.dumps(summary(peak=False)))
    ci.publish(work, tmp_path / "public", MANIFEST)
    printed = json.loads(capsys.readouterr().out)
    assert printed == {"passed": False, "matrix_passed": True, "measurement_gate": "partial", "attempts": 6,
                       "leftovers": 0, "image_source_passed": True, "image_use_passed": True, "post_eval_passed": True}
    assert (tmp_path / "public" / "summary.json").stat().st_size < 65536


def _set(row, **fields):
    return lambda v: v["attempts"][row].update(fields)


@pytest.mark.parametrize("change", [
    _set(0, removed=False),                                   # a match must have been removed
    _set(0, status="failed"),                                  # reference match must pass
    _set(1, status="passed"),                                  # starter match must fail
    _set(0, baseline_passed=20),                               # a match keeps every baseline test
    _set(2, target_passed=1),                                  # a wrong patch cannot fix the target
    _set(0, target_passed=0),
    _set(3, baseline_passed=22),                               # more than the official list holds
    lambda v: v.update(empty_artifact_reward=1),
    lambda v: v.update(leftovers=1),                           # matrix_passed true with leftovers
    lambda v: v["attempts"][4].update(matches=False),          # matrix_passed true with a mismatch
])
def test_contradictory_status_claims_are_refused(change):
    value = summary()
    change(value)
    with pytest.raises(PreparationError):
        ci.validate_public_summary(value, MANIFEST)


def test_a_non_matching_row_is_kept_as_recorded():
    value = summary(matrix_passed=False)
    # Aggregate counts can agree while the per-test maps differ between lanes.
    value["attempts"][4]["matches"] = False
    ci.validate_public_summary(value, MANIFEST)
    value["attempts"][5].update(matches=False, status="infra_error", removed=False, baseline_passed=0, target_passed=0)
    ci.validate_public_summary(value, MANIFEST)
    assert not value["passed"] and not value["matrix_passed"]
    value["matrix_passed"] = True
    with pytest.raises(PreparationError, match="matrix"):
        ci.validate_public_summary(value, MANIFEST)


def test_the_manifest_must_carry_the_verifier_counts():
    with pytest.raises(PreparationError, match="manifest"):
        ci.validate_public_summary(summary(), {"instances": [{"instance_id": "synthetic__grading-1"}]})


@pytest.mark.parametrize("field", ["tracked_missing", "content_mismatch", "mode_mismatch"])
def test_image_difference_fails_run_without_changing_matrix(field):
    value = summary()
    value["image_comparison"].update({field: 1, "passed": False})
    if field == "mode_mismatch":
        value["image_comparison"]["worktree_mode_widened"] = 1
    value["image_use"] = ci.image_source.evaluate_use(value["image_comparison"], MANIFEST["instances"][0]["image"])
    value["passed"] = False
    ci.validate_public_summary(value, MANIFEST)
    assert value["matrix_passed"] and all(row["matches"] for row in value["attempts"])
    value["passed"] = True
    with pytest.raises(PreparationError, match="verdict"):
        ci.validate_public_summary(value, MANIFEST)


@pytest.mark.parametrize("mutate", [
    lambda v: v.pop("image_comparison"),
    lambda v: v["image_comparison"].update(raw="invented hidden content"),
    lambda v: v["image_comparison"].update(content_mismatch=1),
    lambda v: v.update(schema="gymhub-swebench-execution@2"),
])
def test_publication_refuses_missing_or_inconsistent_image_evidence(mutate):
    value = summary()
    mutate(value)
    with pytest.raises(PreparationError):
        ci.validate_public_summary(value, MANIFEST)


@pytest.mark.parametrize("unsafe", [False, True])
def test_image_preparation_precedes_environment_export(tmp_path, monkeypatch, unsafe):
    import json
    import sys
    from types import SimpleNamespace, ModuleType
    stage, work, public, upstream = [tmp_path / name for name in ("stage", "work", "public", "upstream")]
    for path in (stage, work, public, upstream):
        path.mkdir()
    (public / "source.tar").write_bytes(b"invented public source")
    (public / "source-info.json").write_text(json.dumps({"bundle_sha256": "a" * 64}))
    monkeypatch.setattr(ci.prep, "check_harness", lambda *args: None)
    monkeypatch.setattr(ci, "extract_source", lambda *args: None)
    monkeypatch.setattr(ci, "check_source", lambda *args: None)
    monkeypatch.setattr(ci.prep, "download_dataset", lambda *args: None)
    monkeypatch.setattr(ci.prep, "load_private_row", lambda *args: {})
    monkeypatch.setattr(ci, "private_blob_probe", lambda *args: {"private_postimages_in_bundle": 0})
    utils = ModuleType("swebench.harness.utils")
    utils.__file__ = str(upstream / "swebench/harness/utils.py")
    utils.make_test_spec = lambda row: SimpleNamespace(eval_script="invented eval")
    harness = ModuleType("swebench.harness")
    harness.utils = utils
    monkeypatch.setitem(sys.modules, "swebench.harness", harness)
    monkeypatch.setitem(sys.modules, "swebench.harness.utils", utils)
    events = []
    evidence = _image_comparison()
    # A safe mismatch is retained for the final gate, not hidden by erasing the matrix.
    evidence.update(passed=False, content_mismatch=1)
    def compare(image, repository, base, stage_arg, work_arg, journal):
        assert stage_arg == stage and work_arg == work
        assert not (stage / "inputs/env.tar").exists()
        events.append("image")
        if unsafe:
            raise PreparationError("image archive is unsupported")
        return evidence
    def export(image, destination, journal):
        assert events == ["image"]
        events.append("environment")
        destination.write_bytes(b"invented env")
        return {"bytes": 12}
    monkeypatch.setattr(ci.image_source, "compare_image", compare)
    monkeypatch.setattr(ci.prep, "export_environment", export)
    manifest = {"instances": [{"base_commit": "b" * 40, "image": MANIFEST["instances"][0]["image"]}]}
    try:
        if unsafe:
            with pytest.raises(PreparationError, match="image archive"):
                ci.prepare_private(manifest, stage, work, public, upstream)
            assert events == ["image"]
            assert not (work / "preparation.json").exists()
            return
        result = ci.prepare_private(manifest, stage, work, public, upstream)
        assert events == ["image", "environment"]
        assert result["image_comparison"] == evidence
        assert json.loads((work / "preparation.json").read_text())["image_comparison"] == evidence
    finally:
        stage.chmod(0o700)
        (stage / "inputs").chmod(0o700)


@pytest.mark.parametrize("mutate", [
    lambda v: v.pop("image_use"),
    lambda v: v["image_use"].update(passed=1),
    lambda v: v["image_use"].update(expected_mode_widenings=1),
    lambda v: v["image_use"].update(raw="private"),
    lambda v: v["attempts"][0].update(source_staged=False),
    lambda v: v["attempts"][0].update(source_staged=1),
])
def test_image_use_claim_and_source_staging_are_required(mutate):
    value = summary()
    mutate(value)
    with pytest.raises(PreparationError):
        ci.validate_public_summary(value, MANIFEST)


def test_reviewed_mode_child_keeps_raw_mismatch_visible_and_requires_pristine_staging():
    import copy
    manifest = copy.deepcopy(MANIFEST)
    manifest["instances"][0]["image"]["source_use_policy"].update(head_relation="single_mode_child", mode_widenings=1)
    value = summary()
    value["image_comparison"].update(passed=False, head_is_base=False, head_tree_is_base_tree=False,
        head_parent_is_base=True, mode_mismatch=1, head_mode_mismatch=1,
        head_mode_widened=1, worktree_mode_widened=1)
    value["image_use"] = ci.image_source.evaluate_use(value["image_comparison"], manifest["instances"][0]["image"])
    ci.validate_public_summary(value, manifest)
    assert value["passed"] and value["image_use"]["passed"] and not value["image_comparison"]["passed"]
    value["attempts"][0]["source_staged"] = False
    with pytest.raises(PreparationError, match="match claim"):
        ci.validate_public_summary(value, manifest)


@pytest.mark.parametrize("kind", ["unavailable", "mismatch", "wrong_size", "outside_mismatch"])
def test_post_eval_failure_is_separate_from_original_grading(kind):
    from gymhub.envtasks.benchmarks.swebench_transport import Profile
    value = summary()
    observation = value["attempts"][0]["post_eval"]
    if kind == "unavailable":
        observation = ci.post_eval.unavailable("limit_wall", ci.post_eval.encode_request([("sympy/example.py", "a" * 40)]))
    elif kind == "mismatch":
        observation.update(testbed_matches=0, testbed_mismatches=1)
    elif kind == "wrong_size":
        observation.update(tmpfs_env_size_bytes=0, tmpfs_env_used_bytes=0, tmpfs_env_size_matches_profile=False)
    else:
        observation.update(origin="outside_testbed", outside_copy="mapped", outside_matches=0,
                           outside_mismatches=1, outside_missing=0, outside_refused=0, outside_unmapped=0)
    value["attempts"][0]["post_eval"] = observation
    value.update(post_eval_passed=False, passed=False)
    assert not ci.post_eval_gate(value["attempts"], Profile())
    ci.validate_public_summary(value, MANIFEST)
    assert value["matrix_passed"] and all(row["matches"] for row in value["attempts"])
    assert value["attempts"][0]["status"] == "passed"
    value["passed"] = True
    with pytest.raises(PreparationError, match="verdict"):
        ci.validate_public_summary(value, MANIFEST)


@pytest.mark.parametrize("change", [
    lambda v: v.pop("post_eval_passed"),
    lambda v: v.update(post_eval_passed=1),
    lambda v: v.update(post_eval_passed=False),
    lambda v: v["attempts"][0].pop("post_eval"),
    lambda v: v["attempts"][0]["post_eval"].update(raw="invented private output"),
    lambda v: v["attempts"][0]["post_eval"].update(tmpfs_env_size_bytes=0, tmpfs_env_used_bytes=0),
    lambda v: v["attempts"][1].update(post_eval=_post_eval(1)),
    lambda v: v["attempts"][0].update(post_eval=_post_eval(0)),
    lambda v: v["attempts"][0].update(post_eval=ci.post_eval.skipped("not_requested")),
])
def test_public_post_eval_claims_are_recomputed(change):
    value = summary()
    change(value)
    with pytest.raises(PreparationError):
        ci.validate_public_summary(value, MANIFEST)


@pytest.fixture
def observation_repo(tmp_path):
    import subprocess
    repo = tmp_path / "repo"
    repo.mkdir()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)
    git("init", "--quiet", "--template=")
    (repo / "LICENSE").write_bytes(b"invented public license\n")
    (repo / "sympy").mkdir()
    (repo / "sympy/example.py").write_bytes(b"value = 1\n")
    git("add", ".")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "parent")
    parent = git("rev-parse", "HEAD").decode().strip()
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "base")
    base = git("rev-parse", "HEAD").decode().strip()
    clone = tmp_path / "shallow"
    subprocess.run(["git", "clone", "--quiet", "--depth=1", repo.as_uri(), str(clone)], check=True, capture_output=True)
    repo = clone
    assert parent.encode() not in git("cat-file", "--batch-all-objects", "--batch-check=%(objectname)")
    patch = b"--- a/sympy/example.py\n+++ b/sympy/example.py\n@@ -1 +1 @@\n-value = 1\n+value = 2\n"
    (repo / ".git/shallow").write_text(base + "\n")
    export = tmp_path / "exported"
    ci.source.prepare(repo, base, export, license_sha256=hashlib.sha256((repo / "LICENSE").read_bytes()).hexdigest())
    repo = export / "repo"
    assert (repo / ".git/config").read_bytes() == ci.source.GIT_CONFIG
    assert (repo / ".git/shallow").read_text() == base + "\n"
    return repo, base, patch


def test_expected_postimage_comes_from_executed_patch_and_leaves_source_untouched(tmp_path, observation_repo):
    repo, base, patch = observation_repo
    def state():
        return {str(p.relative_to(repo)): p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    before = state()
    request = ci.post_eval_request(repo, base, patch, ["sympy/example.py"], tmp_path)
    body = b"value = 2\n"
    oid = hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()
    assert request.count == 1
    assert request.payload == ci.post_eval.encode_request([("sympy/example.py", oid)]).payload
    assert state() == before
    assert not list(tmp_path.glob("post-eval-index-*"))
    assert ci.post_eval_request(repo, base, b"", [], tmp_path).count == 0


@pytest.mark.parametrize("kind", ["different_paths", "duplicate", "empty_with_paths", "bad_patch", "deleted", "added", "mode", "symlink", "binary", "object_path"])
def test_postimage_request_refuses_unsupported_or_inconsistent_input(tmp_path, observation_repo, kind):
    repo, base, patch = observation_repo
    paths = ["sympy/example.py"]
    if kind == "different_paths":
        paths = ["sympy/other.py"]
    elif kind == "duplicate":
        paths *= 2
    elif kind == "empty_with_paths":
        patch = b""
    elif kind == "bad_patch":
        patch = b"invented malformed diff"
    elif kind == "added":
        patch = b"--- /dev/null\n+++ b/sympy/new.py\n@@ -0,0 +1 @@\n+value = 2\n"
        paths = ["sympy/new.py"]
    elif kind == "mode":
        patch = b"diff --git a/sympy/example.py b/sympy/example.py\nold mode 100644\nnew mode 100755\n"
    elif kind == "symlink":
        patch = b"diff --git a/sympy/new.py b/sympy/new.py\nnew file mode 120000\n--- /dev/null\n+++ b/sympy/new.py\n@@ -0,0 +1 @@\n+example.py\n"
        paths = ["sympy/new.py"]
    elif kind == "binary":
        patch = b"GIT binary patch\nliteral 0\n"
    elif kind == "object_path":
        renamed = repo.with_name("repo\rpath")
        repo.rename(renamed)
        repo = renamed
    else:
        patch = b"--- a/sympy/example.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-value = 1\n"
    with pytest.raises(PreparationError):
        ci.post_eval_request(repo, base, patch, paths, tmp_path)
    assert not list(tmp_path.glob("post-eval-index-*"))


@pytest.mark.parametrize("probe_failure", [False, True])
def test_run_matrix_wires_private_requests_and_preserves_grading(tmp_path, observation_repo, monkeypatch, probe_failure):
    import copy
    import json
    import sys
    from types import ModuleType, SimpleNamespace
    from gymhub.envtasks.benchmarks import swebench_transport as tr
    # Real admission and private postimage preparation, invented source and fake engine/harness.
    repo, base, patch = observation_repo
    work, stage, checkout, upstream = [tmp_path / x for x in ("work", "stage", "checkout", "upstream")]
    for path in (work, stage, checkout, upstream):
        path.mkdir()
    (work / "solver-source").symlink_to(repo, target_is_directory=True)
    inputs = stage / "inputs"; inputs.mkdir()
    (inputs / "source.tar").write_bytes(b"invented source bundle")
    wrong = checkout / "examples/swe-bench/wrong/sympy__sympy-20590.diff"
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(patch.replace(b"+value = 2", b"+value = 3"))
    manifest = copy.deepcopy(MANIFEST)
    pin = manifest["instances"][0]
    pin["base_commit"] = base
    instance = pin["instance_id"]
    prepared = {"source": {"bundle_sha256": ci.prep.digest(inputs / "source.tar")},
                "environment": {"sha256": "b" * 64, "bytes": 100},
                "blob_probe": {"private_postimages_in_bundle": 0}, "image_comparison": _image_comparison()}
    (work / "preparation.json").write_text(json.dumps(prepared))
    monkeypatch.setattr(ci.prep, "check_harness", lambda *a: None)
    monkeypatch.setattr(ci.prep, "load_private_row", lambda *a: {"patch": patch.decode(), "image": "invented:latest"})
    monkeypatch.setattr(ci, "check_source", lambda *a: {"allowed": ["sympy/example.py"]})
    monkeypatch.setattr(ci.probes, "controller", lambda: _controller())
    monkeypatch.setattr(ci, "require_attempt_capacity", lambda *a: None)
    monkeypatch.setattr(ci.shutil, "disk_usage", lambda path: SimpleNamespace(used=1024, free=1024**3))
    spec = SimpleNamespace(eval_script="invented eval", PASS_TO_PASS=[f"baseline{i}" for i in range(21)], FAIL_TO_PASS=["target"])
    utils, official, grading, harness = [ModuleType(n) for n in ("swebench.harness.utils", "swebench.harness.run_evaluation", "swebench.harness.grading", "swebench.harness")]
    utils.make_test_spec = lambda row: spec
    official.__file__ = str(upstream / "swebench/harness/run_evaluation.py")
    official.RUN_EVALUATION_LOG_DIR = Path("logs/run_evaluation")
    official.LOG_TEST_OUTPUT = "test_output.txt"
    maps = {}
    grading.get_logs_eval = lambda spec, path: (maps[path], True)
    for name, module in (("utils", utils), ("run_evaluation", official), ("grading", grading)):
        setattr(harness, name, module)
        monkeypatch.setitem(sys.modules, "swebench.harness." + name, module)
    monkeypatch.setitem(sys.modules, "swebench.harness", harness)
    seen, prepared_requests = [], []
    real_request = ci.post_eval_request
    def request(*args):
        assert not seen, "every request must be prepared before the first container"
        found = real_request(*args)
        prepared_requests.append(found)
        return found
    monkeypatch.setattr(ci, "post_eval_request", request)
    monkeypatch.setattr(tr, "Inputs", lambda *a, **k: object())
    monkeypatch.setattr(tr, "leftovers", lambda: [])
    class FakeTransport:
        def __init__(self, *, post_eval_request, **kwargs):
            assert len(prepared_requests) == 6
            ci.post_eval.validate_request(post_eval_request)
            self.request = post_eval_request
            self.state = "created"
            self.eval_output = None
            seen.append(self)
        def run_official(self, module, test_spec, pred, identity, *, timeout, skip_patch):
            assert module is official and test_spec is spec
            executed = pred["model_patch"].encode()
            expected_request = real_request(repo, base, executed, [] if skip_patch else ["sympy/example.py"], work)
            assert self.request == expected_request
            reference = b"+value = 2" in executed
            log = Path.cwd() / official.RUN_EVALUATION_LOG_DIR / identity / "gymhub" / instance / official.LOG_TEST_OUTPUT
            log.parent.mkdir(parents=True); log.write_text("invented output")
            maps[str(log)] = {**dict.fromkeys(spec.PASS_TO_PASS, "PASSED"), "target": "PASSED" if reference else "FAILED"}
            self.state = "removed"
            self.starter = skip_patch
            return instance, {instance: {"patch_is_None": False, "patch_exists": not skip_patch,
                "patch_successfully_applied": not skip_patch, "resolved": reference, "infra_failure": False}}
        def summary(self):
            return {"container": self.state, "fault": None, "limit": None, "started": True,
                    "staged": True, "oom_killed": False, "apply_exits": [] if self.starter else [0], "eval_output_bytes": 0}
        def measurements(self):
            return {"cgroup": _cgroup(), "eval_wall_ms": 100}
        def post_eval(self):
            if probe_failure and seen.index(self) == 0:
                return ci.post_eval.unavailable("limit_wall", self.request)
            return _post_eval(self.request.count)
    # Exposes exactly the production accessor, so a controller naming mismatch fails this test.
    assert callable(tr.Transport.post_eval)
    monkeypatch.setattr(tr, "Transport", FakeTransport)
    value = ci.run_matrix(manifest, stage, work, upstream, checkout)
    assert len(seen) == 6 and value["matrix_passed"]
    assert all(row["matches"] for row in value["attempts"])
    assert [row["status"] for row in value["attempts"]] == ["passed", "failed", "failed", "passed", "failed", "passed"]
    assert value["post_eval_passed"] is (not probe_failure)
    assert value["passed"] is (not probe_failure)
    ci.validate_public_summary(value, manifest)
