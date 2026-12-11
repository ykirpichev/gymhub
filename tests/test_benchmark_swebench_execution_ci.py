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


@pytest.mark.parametrize("change", ["manifest", "source", "environment", "eval", "profile", "recipe"])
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
        monkeypatch.setattr(ci.prep, "digest", lambda path: "d" * 64 if path.name == "swebench_transport.py" else digest(path))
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
