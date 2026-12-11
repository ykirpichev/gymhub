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
