"""Public source export integrity; no upstream task payloads or task execution."""
import hashlib
from pathlib import Path
import subprocess
import tarfile

import pytest

from gymhub.envtasks.benchmarks import swebench_source as s


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


@pytest.fixture
def source(tmp_path):
    repo = tmp_path / "public"
    repo.mkdir()
    git(repo, "init", "--quiet", "--template=")
    files = {"LICENSE": "full license and third-party notices\n", "sympy/core.py": "value = 1\n",
             "sympy/tests/test_core.py": "public test\n", "sympy/testing/runner.py": "public infrastructure\n",
             "sympy/conftest.py": "plugin\n", "setup.py": "build script\n", "bin/run": "public executable\n"}
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (repo / "bin/run").chmod(0o755)
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD").decode().strip()
    (repo / ".git/shallow").write_text(base + "\n")
    return repo, base, hashlib.sha256((repo / "LICENSE").read_bytes()).hexdigest()


def prepare(source, destination):
    repo, base, license_hash = source
    return s.prepare(repo, base, destination, license_sha256=license_hash)


def test_export_is_deterministic_pristine_and_exact_base_only(source, tmp_path):
    repo, base, _ = source
    (repo / "untracked-secret").write_text("must never export")
    (repo / ".git/hooks").mkdir()
    (repo / ".git/hooks/post-checkout").write_text("must never export")
    first = prepare(source, tmp_path / "one")
    second = prepare(source, tmp_path / "two")
    assert first == second
    assert (tmp_path / "one/source.tar").read_bytes() == (tmp_path / "two/source.tar").read_bytes()
    exported = tmp_path / "one/repo"
    assert git(exported, "rev-parse", "HEAD").decode().strip() == base
    assert git(exported, "status", "--porcelain") == b""
    assert (exported / ".git/refs/heads").is_dir()
    assert (tmp_path / "one/allowed-paths.txt").read_text() == "sympy/core.py\n"
    with tarfile.open(tmp_path / "one/source.tar") as archive:
        names = archive.getnames()
        assert "LICENSE" in names and "sympy/tests/test_core.py" in names
        assert all("secret" not in p and "hooks" not in p and "logs" not in p for p in names)
        assert all((m.isfile() or m.isdir()) and m.uid == 0 and m.gid == 0 and m.mtime == 0 for m in archive)
        assert archive.getmember("bin/run").mode == 0o755
    assert git(exported, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)") == git(repo, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)")


def test_unreachable_future_blob_is_refused_before_export(source, tmp_path):
    repo, _, _ = source
    subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input=b"future hidden data", check=True, capture_output=True)
    with pytest.raises(s.SourceError, match="outside"):
        prepare(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_missing_or_wrong_shallow_boundary_is_refused(source, tmp_path):
    repo, _, _ = source
    (repo / ".git/shallow").unlink()
    with pytest.raises(s.SourceError, match="shallow"):
        prepare(source, tmp_path / "out")


def test_license_mismatch_is_refused_before_export(source, tmp_path):
    repo, base, _ = source
    with pytest.raises(s.SourceError, match="license"):
        s.prepare(repo, base, tmp_path / "out", license_sha256="0" * 64)
    assert not (tmp_path / "out").exists()


def test_symlink_tree_is_refused(source, tmp_path):
    repo, _, license_hash = source
    (repo / "link").symlink_to("LICENSE")
    git(repo, "add", "link")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "link")
    base = git(repo, "rev-parse", "HEAD").decode().strip()
    # A fresh shallow clone drops the old commit object, leaving only this closure.
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "--quiet", "--depth=1", repo.as_uri(), str(clone)], check=True, capture_output=True)
    with pytest.raises(s.SourceError, match="regular"):
        s.prepare(clone, base, tmp_path / "out", license_sha256=license_hash)


def test_capacity_refuses_before_writing_destination(source, tmp_path, monkeypatch):
    monkeypatch.setattr(s, "MAX_SOURCE_BYTES", 4)
    with pytest.raises(s.SourceError, match="capacity"):
        prepare(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_existing_destination_never_overwritten(source, tmp_path):
    target = tmp_path / "out"
    target.mkdir()
    (target / "keep").write_bytes(b"existing")
    with pytest.raises(s.SourceError, match="new"):
        prepare(source, target)
    assert (target / "keep").read_bytes() == b"existing"


def test_partial_export_is_removed_on_failure(source, tmp_path, monkeypatch):
    monkeypatch.setattr(s, "MAX_BUNDLE_BYTES", 1)
    with pytest.raises(s.SourceError, match="bundle capacity"):
        prepare(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("path", [b"../escape", b"/absolute", b"a/.GiT/config", b"a\\b", b"a//b", b"a\nname", b"\xff"])
def test_unsafe_archive_paths_are_refused(path):
    with pytest.raises(s.SourceError):
        s._path(path)


def test_git_output_limit_is_enforced(source):
    with pytest.raises(s.SourceError):
        s._git(source[0], "ls-tree", "-r", source[1], limit=1)


def test_extracted_bundle_is_its_own_git_repository_inside_another_repo(source, tmp_path):
    from gymhub.envtasks.benchmarks.swebench_execution_ci import extract_source
    info = prepare(source, tmp_path / "export")
    parent = tmp_path / "outer"
    parent.mkdir()
    git(parent, "init", "--quiet")
    extracted = parent / "nested"
    extract_source(tmp_path / "export/source.tar", extracted, info["bundle_sha256"])
    assert git(extracted, "rev-parse", "HEAD").decode().strip() == source[1]
    assert git(extracted, "status", "--porcelain") == b""
    assert (extracted / ".git/refs").is_dir()


def test_git_never_discovers_an_outer_repository(source, tmp_path):
    nested = source[0] / "not-a-repository"
    nested.mkdir()
    with pytest.raises(s.SourceError):
        s._git(nested, "rev-parse", "HEAD")


def test_test_infrastructure_paths_are_not_patchable():
    paths = ["sympy/ntheory/primetest.py", "sympy/core.py", "sympy/utilities/runtests.py",
             "sympy/parsing/autolev/test-examples/example.py", "sympy/integrals/rubi/rubi_tests/__init__.py",
             "sympy/combinatorics/testutil.py"]
    assert s.allowed_paths([(p, "100644", "a" * 40) for p in paths]) == ["sympy/core.py", "sympy/ntheory/primetest.py"]


def test_git_fsmonitor_config_cannot_run_a_host_command(source, tmp_path):
    repo, _, _ = source
    marker = tmp_path / "fsmonitor-ran"
    git(repo, "config", "core.fsmonitor", f"touch {marker}")
    s._git(repo, "status", "--porcelain")
    assert not marker.exists()


def test_private_blob_probe_detects_a_planted_postimage(source, tmp_path):
    from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
    repo, base, _ = source
    subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input=b"value = 2\n", check=True, capture_output=True)
    row = {"patch": "--- a/sympy/core.py\n+++ b/sympy/core.py\n@@ -1 +1 @@\n-value = 1\n+value = 2\n",
           "test_patch": "--- a/sympy/tests/test_core.py\n+++ b/sympy/tests/test_core.py\n@@ -1 +1 @@\n-public test\n+private synthetic test\n"}
    probe = ci.private_blob_probe(repo, base, row, tmp_path)
    assert probe["private_postimages_in_bundle"] == 1
    with pytest.raises(ValueError, match="private postimages"):
        ci.require_no_private_blobs(probe)


def test_committed_path_policy_matches_its_public_pin():
    import json
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "examples/swe-bench/source.json").read_text())
    pin = manifest["instances"][0]["allowed_paths"]
    policy = (root / pin["file"]).read_bytes()
    assert len(policy.splitlines()) == pin["count"]
    assert hashlib.sha256(policy).hexdigest() == pin["sha256"]


def test_shallow_git_show_does_not_dump_all_source_files(source, tmp_path):
    prepare(source, tmp_path / "export")
    exported = tmp_path / "export/repo"
    output = git(exported, "show")
    assert b"diff --git" not in output and b"value = 1" not in output
    assert source[1].encode() in output


@pytest.mark.parametrize("flag", ["--skip-worktree", "--assume-unchanged"])
def test_source_check_refuses_index_flags_hiding_modified_files(source, tmp_path, flag):
    from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
    from gymhub.envtasks.benchmarks.swebench_preparation import PreparationError
    prepare(source, tmp_path / "out")
    repo = tmp_path / "out/repo"
    git(repo, "update-index", flag, "sympy/core.py")
    (repo / "sympy/core.py").write_text("modified = True\n")
    assert git(repo, "status", "--porcelain") == b""
    with pytest.raises(PreparationError, match="index"):
        ci.check_source(repo, {"instances": [{"base_commit": source[1]}]})


def test_source_check_rebuilds_index_before_checking_modified_files(source, tmp_path):
    from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
    from gymhub.envtasks.benchmarks.swebench_preparation import PreparationError
    import os
    prepare(source, tmp_path / "out")
    repo = tmp_path / "out/repo"
    path = repo / "sympy/core.py"
    before = path.stat()
    # Same-size postimage with preserved mtime must still be compared to the base.
    path.write_text("value = 2\n")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    with pytest.raises(PreparationError, match="pristine"):
        ci.check_source(repo, {"instances": [{"base_commit": source[1]}]})
