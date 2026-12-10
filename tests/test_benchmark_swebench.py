"""Synthetic patch admission and pinned official report contracts; never run task code."""

import difflib
import json
import os
from pathlib import Path
import subprocess

import pytest

from gymhub.envtasks.benchmarks import swebench as s

INSTANCE = "example__project-12"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


@pytest.fixture
def repository(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "--quiet")
    (repo / "src").mkdir()
    (repo / "src/main.py").write_text("value = 1\n")
    (repo / "tests").mkdir()
    (repo / "tests/test.py").write_text("private fixture\n")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "base")
    return repo, git(repo, "rev-parse", "HEAD").decode().strip()


def patch(path="src/main.py", before="value = 1\n", after="value = 2\n"):
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                         fromfile="a/" + path, tofile="b/" + path)).encode()


def validate(repository, value=None, **kwargs):
    repo, base = repository
    return s.validate_patch(repo, base, patch() if value is None else value, allowed_paths=["src"], **kwargs)


def source_state(repo):
    return {str(path.relative_to(repo)): path.read_bytes() for path in (repo / ".git").rglob("*") if path.is_file()}


def test_pinned_base_is_pristine_and_source_worktree_index_objects_are_unchanged(repository):
    repo, base = repository
    (repo / "src/main.py").write_text("dirty worktree\n")
    (repo / "untracked").write_text("local work\n")
    before = source_state(repo)
    result = validate(repository)
    assert result["base_revision"] == base and result["paths"] == ["src/main.py"]
    assert result["tree"] != git(repo, "rev-parse", base + "^{tree}").decode().strip()
    assert (repo / "src/main.py").read_text() == "dirty worktree\n"
    assert (repo / "untracked").read_text() == "local work\n"
    assert source_state(repo) == before
    assert validate(repository) == result


def test_empty_patch_is_a_valid_baseline(repository):
    result = validate(repository, b"")
    assert result["paths"] == [] and result["bytes"] == 0
    assert result["tree"] == git(repository[0], "rev-parse", repository[1] + "^{tree}").decode().strip()


@pytest.mark.parametrize("raw", [b"bad diff", b"\xff", b"\x00", b"GIT binary patch\nliteral 0\n", b"Binary files x and y differ\n"])
def test_malformed_binary_or_nontext_patch_is_refused(repository, raw):
    with pytest.raises(s.InvalidPatch):
        validate(repository, raw)


def test_wrong_pinned_base_and_nonapplying_context_are_refused(repository):
    with pytest.raises(s.InvalidPatch):
        s.validate_patch(repository[0], "f" * 40, patch(), allowed_paths=["src"])
    with pytest.raises(s.InvalidPatch):
        validate(repository, patch(before="different base\n"))


@pytest.mark.parametrize("path", ["../escape", "/absolute", ".git/config", "src/../../escape", "src/.GiT/config", "src/.gitattributes", "src/.gitmodules"])
def test_unsafe_paths_are_refused_without_writes(repository, path):
    raw = (f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+new\n").encode()
    before = source_state(repository[0])
    with pytest.raises(s.InvalidPatch):
        validate(repository, raw)
    assert source_state(repository[0]) == before


def test_task_allowlist_excludes_hidden_tests_and_prefix_siblings(repository):
    with pytest.raises(s.InvalidPatch, match="allowlist"):
        validate(repository, patch("tests/test.py", "private fixture\n", "changed\n"))
    raw = b"diff --git a/src-other/a b/src-other/a\nnew file mode 100644\n--- /dev/null\n+++ b/src-other/a\n@@ -0,0 +1 @@\n+new\n"
    with pytest.raises(s.InvalidPatch, match="allowlist"):
        validate(repository, raw)


@pytest.mark.parametrize("mode", ["120000", "160000", "100755"])
def test_new_symlinks_submodules_and_executables_are_refused(repository, mode):
    raw = (f"diff --git a/src/new b/src/new\nnew file mode {mode}\n--- /dev/null\n+++ b/src/new\n@@ -0,0 +1 @@\n+target\n").encode()
    with pytest.raises(s.InvalidPatch):
        validate(repository, raw)


def test_mode_change_is_refused(repository):
    raw = b"diff --git a/src/main.py b/src/main.py\nold mode 100644\nnew mode 100755\n"
    with pytest.raises(s.InvalidPatch, match="mode"):
        validate(repository, raw)


def test_new_file_and_deletion_are_supported(repository):
    raw = b"diff --git a/src/new.py b/src/new.py\nnew file mode 100644\n--- /dev/null\n+++ b/src/new.py\n@@ -0,0 +1 @@\n+value = 2\n"
    assert validate(repository, raw)["paths"] == ["src/new.py"]
    deletion = b"diff --git a/src/main.py b/src/main.py\ndeleted file mode 100644\n--- a/src/main.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-value = 1\n"
    assert validate(repository, deletion)["paths"] == ["src/main.py"]
    with pytest.raises(s.InvalidPatch, match="too many"):
        validate(repository, raw + deletion, max_files=1)


def test_rename_requires_both_paths_in_scope(repository):
    raw = b"diff --git a/tests/test.py b/src/copied.py\nsimilarity index 100%\nrename from tests/test.py\nrename to src/copied.py\n"
    with pytest.raises(s.InvalidPatch, match="allowlist"):
        validate(repository, raw)


def test_limits_fail_before_git_and_subprocess_timeout_is_reported(repository, monkeypatch):
    with pytest.raises(s.InvalidPatch):
        validate(repository, max_bytes=1)
    with pytest.raises(s.InvalidPatch):
        validate(repository, timeout=0)
    with pytest.raises(s.InvalidPatch):
        validate(repository, max_files=True)

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(s.subprocess, "run", timeout)
    with pytest.raises(s.InvalidPatch, match="time limit"):
        validate(repository)


def test_participant_git_environment_and_repository_hooks_are_not_used(repository, monkeypatch):
    repo, _ = repository
    marker = repo.parent / "hook-ran"
    hook = repo / ".git/hooks/pre-applypatch"
    hook.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
    hook.chmod(0o755)
    monkeypatch.setenv("GIT_INDEX_FILE", str(repo / "participant-index"))
    monkeypatch.setenv("GIT_DIR", str(repo / "does-not-exist"))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(repo / ".git/hooks"))
    validate(repository)
    assert not marker.exists() and not (repo / "participant-index").exists()


def report(**fields):
    return json.dumps({INSTANCE: {"patch_is_None": False, "patch_exists": True,
                                 "patch_successfully_applied": True, "resolved": True,
                                 "infra_failure": False, **fields}}).encode()


@pytest.mark.parametrize("resolved", [False, True])
def test_official_report_maps_binary_result_without_hidden_test_details(resolved):
    value = s.parse_report(report(resolved=resolved, tests_status={"private_test_name": "secret"}), INSTANCE)
    assert value == {"outcome": {"status": "passed" if resolved else "failed", "reward": {"numerator": int(resolved), "denominator": 1}}, "infrastructure_hint": False}
    assert "secret" not in str(value)


def test_advisory_infrastructure_hint_cannot_exclude_a_failed_attempt():
    value = s.parse_report(report(resolved=False, patch_successfully_applied=False, infra_failure=True), INSTANCE)
    assert value == {"outcome": {"status": "failed", "reward": {"numerator": 0, "denominator": 1}}, "infrastructure_hint": True}


@pytest.mark.parametrize("fields", [
    {"resolved": 1}, {"resolved": "true"}, {"patch_exists": False},
    {"patch_successfully_applied": False}, {"infra_failure": True}, {"infra_failure": 0},
    {"patch_is_None": True}, {"resolved": False, "patch_exists": False, "patch_successfully_applied": True},
])
def test_malformed_and_contradictory_flags_fail_closed(fields):
    with pytest.raises(s.InvalidReport):
        s.parse_report(report(**fields), INSTANCE)


@pytest.mark.parametrize("raw", [b"{}", b"null", b"[]", b"{", b' {"example__project-12":{},"example__project-12":{}}'])
def test_missing_malformed_or_duplicate_reports_are_not_failed_verdicts(raw):
    with pytest.raises(s.InvalidReport):
        s.parse_report(raw, INSTANCE)


def test_foreign_instance_and_oversized_reports_are_refused():
    with pytest.raises(s.InvalidReport):
        s.parse_report(report(), "different__project-12")
    with pytest.raises(s.InvalidReport):
        s.parse_report(b"x" * (s.MAX_REPORT_BYTES + 1), INSTANCE)


def test_prediction_and_cache_identity_bind_task_artifact_attempt_and_harness(repository):
    payload = s.prepare_evaluation(INSTANCE, validate(repository))["prediction"]
    assert set(payload) == {"instance_id", "model_name_or_path", "model_patch"}
    args = {"task_version_id": "bt_" + "a" * 64, "artifact_digest": "sha256:" + "b" * 64, "attempt_id": "check1"}
    first = s.run_identity(INSTANCE, **args)
    assert first == s.run_identity(INSTANCE, **args)
    for change in ({"artifact_digest": "sha256:" + "c" * 64}, {"attempt_id": "check2"}, {"task_version_id": "bt_" + "d" * 64}):
        assert s.run_identity(INSTANCE, **{**args, **change}) != first
    with pytest.raises(s.c.ContractError):
        s.prepare_evaluation("../../escape", validate(repository))


def test_source_filter_configuration_is_not_executed(repository):
    repo, _ = repository
    (repo / ".gitattributes").write_text("*.py filter=trip\n")
    git(repo, "add", ".gitattributes")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "attributes")
    base = git(repo, "rev-parse", "HEAD").decode().strip()
    marker = repo.parent / "filter-ran"
    git(repo, "config", "filter.trip.clean", f"touch '{marker}'; cat")
    git(repo, "config", "filter.trip.smudge", f"touch '{marker}'; cat")
    validate((repo, base))
    assert not marker.exists()


def test_ignored_context_hunk_is_not_forwarded_to_harness_fallback(repository):
    extra = b"\n*** a/tests/test.py\n--- b/tests/test.py\n***************\n*** 1 ****\n! private fixture\n--- 1 ----\n! modified fixture\n"
    artifact = validate(repository, patch() + extra)
    canonical = s.prepare_evaluation(INSTANCE, artifact)["prediction"]["model_patch"].encode()
    assert artifact["paths"] == ["src/main.py"]
    assert b"tests/test.py" not in canonical and b"modified fixture" not in canonical
    assert artifact["artifact_digest"] != artifact["submitted_digest"]
    assert validate(repository, canonical)["artifact_digest"] == artifact["artifact_digest"]


def test_empty_submission_has_a_failed_outcome_without_upstream_or_missing_report(repository):
    request = s.prepare_evaluation(INSTANCE, validate(repository, b""))
    assert request == {"prediction": None, "outcome": {"status": "failed", "reward": {"numerator": 0, "denominator": 1}}}
    with pytest.raises(s.InvalidPatch, match="whitespace-only"):
        validate(repository, b"  \n")


def test_canonical_artifact_cannot_be_changed_without_digest_mismatch(repository):
    artifact = validate(repository)
    artifact["patch"] += "\nextra"
    with pytest.raises(s.InvalidPatch, match="digest or size"):
        s.prepare_evaluation(INSTANCE, artifact)
    with pytest.raises(s.c.ContractError):
        s.prepare_evaluation(INSTANCE, patch())


def test_null_patch_report_is_not_from_our_prediction():
    with pytest.raises(s.InvalidReport, match="null-patch"):
        s.parse_report(report(patch_is_None=True, patch_exists=False, patch_successfully_applied=False, resolved=False), INSTANCE)


def test_regenerated_diff_applies_only_allowed_change_under_system_patch(repository, tmp_path):
    import shutil
    executable = shutil.which("patch")
    if executable is None:
        pytest.skip("system patch is unavailable")
    extra = b"\n*** a/tests/test.py\n--- b/tests/test.py\n***************\n*** 1 ****\n! private fixture\n--- 1 ----\n! modified fixture\n"
    canonical = validate(repository, patch() + extra)["patch"]
    subprocess.run([executable, "-p1", "-t", "-N", "-F", "5"], cwd=repository[0],
                   input=canonical.encode(), capture_output=True, timeout=5, check=True)
    assert (repository[0] / "src/main.py").read_text() == "value = 2\n"
    assert (repository[0] / "tests/test.py").read_text() == "private fixture\n"
