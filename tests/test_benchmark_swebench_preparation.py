"""Preparation caps and archive boundaries, using synthetic public fixtures."""
import hashlib
import io
from pathlib import Path
import tarfile
import threading

import pytest

from gymhub.envtasks.benchmarks import swebench_preparation as p


def archive(tmp_path, extra=()):
    path = tmp_path / "env.tar"
    with tarfile.open(path, "w") as tar:
        for name, kind, content in [("testbed", "dir", ""), ("testbed/bin/python", "file", "interpreter"), *extra]:
            member = tarfile.TarInfo(name)
            if kind == "dir":
                member.type = tarfile.DIRTYPE
            elif kind == "link":
                member.type, member.linkname = tarfile.SYMTYPE, content
            elif kind == "hard":
                member.type, member.linkname = tarfile.LNKTYPE, content
            else:
                member.size = len(content.encode())
            tar.addfile(member, io.BytesIO(content.encode()) if kind == "file" else None)
    return path


def test_environment_accepts_bounded_internal_symlinks(tmp_path):
    path = archive(tmp_path, [("testbed/bin/python3", "link", "python")])
    result = p.check_environment_archive(path)
    assert result["members"] == 3 and result["expanded_bytes"] == 11
    assert result["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("entry", [
    ("../escape", "file", "bad"), ("/testbed/absolute", "file", "bad"),
    ("testbed/../../escape", "file", "bad"), ("testbed/bin/python", "file", "duplicate"),
    ("testbed/link", "link", "../../outside"), ("testbed/link", "link", "/etc/passwd"),
    ("testbed/link", "link", "/opt/miniconda3/envs/testbed/bin/python"),
    ("testbed/link", "hard", "testbed/bin/python"), ("testbed/a\\b", "file", "bad"),
])
def test_unsafe_environment_archives_refused(tmp_path, entry):
    with pytest.raises(p.PreparationError):
        p.check_environment_archive(archive(tmp_path, [entry]))


def test_expanded_environment_capacity_before_extraction(tmp_path, monkeypatch):
    path = archive(tmp_path)
    monkeypatch.setattr(p, "ENV_EXPANDED_BYTES", 10)
    with pytest.raises(p.PreparationError, match="bound|fit|unsupported"):
        p.check_environment_archive(path)


def test_archive_member_count_before_extraction(tmp_path, monkeypatch):
    path = archive(tmp_path)
    monkeypatch.setattr(p, "ENV_MEMBERS", 1)
    with pytest.raises(p.PreparationError):
        p.check_environment_archive(path)


def test_harness_pin_rejects_changed_source(tmp_path):
    source = tmp_path / "upstream.py"
    source.write_bytes(b"trusted original")
    import subprocess
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], stderr=subprocess.PIPE)
    git("init", "--quiet")
    git("add", "upstream.py")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "base")
    manifest = {"harness": {"revision": git("rev-parse", "HEAD").decode().strip(), "files": {"upstream.py": p.digest(source)}}}
    p.check_harness(manifest, tmp_path)
    source.write_bytes(b"changed")
    with pytest.raises(p.PreparationError, match="pin"):
        p.check_harness(manifest, tmp_path)


def test_download_limit_removes_partial_file(tmp_path, monkeypatch):
    def refuse(url, fd, cap):
        import os
        os.write(fd, b"abc")
        raise p.PreparationError("download bound")
    monkeypatch.setattr(p, "_download_process", refuse)
    manifest = {"dataset": {"repository": "public/data", "revision": "a"*40, "path": "x", "bytes": 3, "sha256": "0"*64}}
    target = tmp_path / "data"
    with pytest.raises(p.PreparationError, match="bound"):
        p.download_dataset(manifest, target)
    assert not target.exists()


def test_download_checksum_is_required(tmp_path, monkeypatch):
    import os
    monkeypatch.setattr(p, "_download_process", lambda url, fd, cap: os.write(fd, b"abc"))
    manifest = {"dataset": {"repository": "public/data", "revision": "a"*40, "path": "x", "bytes": 3, "sha256": "0"*64}}
    with pytest.raises(p.PreparationError, match="pin"):
        p.download_dataset(manifest, tmp_path / "data")


def test_private_row_checks_hash_before_importing_payload(tmp_path):
    path = tmp_path / "invalid.parquet"
    path.write_bytes(b"not a parquet payload")
    with pytest.raises(p.PreparationError, match="pin"):
        p.load_private_row({"dataset": {"bytes": 1, "sha256": "0"*64}}, path)


def test_file_drain_never_writes_bytes_beyond_cap(tmp_path):
    source = tmp_path / "stream"
    source.write_bytes(b"x" * 65536 + b"overflow")
    stop = threading.Event()
    with source.open("rb") as stream:
        worker = p._FileDrain(stream, tmp_path / "out", 65536, stop)
        worker.start(); worker.join(3)
    assert not worker.is_alive() and stop.is_set()
    assert worker.total > 65536 and (tmp_path / "out").stat().st_size == 65536


def test_existing_dataset_is_preserved_without_network(tmp_path, monkeypatch):
    target = tmp_path / "data"
    target.write_bytes(b"keep")
    def forbidden(*args):
        pytest.fail("download must not start")
    monkeypatch.setattr(p, "_download_process", forbidden)
    manifest = {"dataset": {"repository": "public/data", "revision": "a"*40, "path": "x", "bytes": 3, "sha256": "0"*64}}
    with pytest.raises(FileExistsError):
        p.download_dataset(manifest, target)
    assert target.read_bytes() == b"keep"


def test_nested_symlink_ancestor_is_refused_regardless_of_order(tmp_path):
    entries = [("testbed/a/b/s/e", "link", "../../../escaped"), ("testbed/a/b/s", "link", "..")]
    with pytest.raises(p.PreparationError, match="symlink ancestor"):
        p.check_environment_archive(archive(tmp_path, entries))


def test_downloader_process_obeys_byte_cap_without_network(tmp_path):
    import os
    source = tmp_path / "public-source"
    source.write_bytes(b"abcd")
    fd = os.open(tmp_path / "out", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with pytest.raises(p.PreparationError, match="bound"):
            p._download_process(source.as_uri(), fd, 3)
    finally:
        os.close(fd)
    assert (tmp_path / "out").stat().st_size <= 3


def test_downloader_process_preserves_exact_bytes_without_network(tmp_path):
    import os
    source = tmp_path / "public-source"
    source.write_bytes(b"abcd")
    fd = os.open(tmp_path / "out", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        p._download_process(source.as_uri(), fd, 4)
    finally:
        os.close(fd)
    assert (tmp_path / "out").read_bytes() == b"abcd"


# --- the never-started environment export (shared with the image source export) ----------------------------

IMAGE = "sha256:" + "e" * 64
CID = "d" * 64


class _Engine:
    def __init__(self, served, *, volumes=None, removable=True):
        self.served, self.volumes, self.removable = served, volumes, removable
        self.calls, self.copies, self.removed = [], [], set()

    def docker(self, *args, input=None, timeout=30):
        import json, subprocess
        self.calls.append(args)
        done = lambda out=b"", code=0, err=b"": subprocess.CompletedProcess(args, code, out, err)  # noqa: E731
        if args[:2] == ("image", "inspect"):
            return done(json.dumps({"Id": args[2], "Config": {"Volumes": self.volumes}}).encode())
        if args[0] == "create":
            return done(CID.encode() + b"\n")
        if args[:2] == ("rm", "-f"):
            if self.removable:
                self.removed.add(args[2])
            return done()
        if args[:2] == ("container", "inspect"):
            return done(code=1, err=b"No such container") if args[-1] in self.removed else done(CID.encode())
        raise AssertionError(f"unexpected engine call {args[0]}")

    def popen(self, args, **kwargs):
        import subprocess, sys
        self.copies.append(args)
        program = "import shutil, sys\nshutil.copyfileobj(open(sys.argv[1], 'rb'), sys.stdout.buffer)"
        return subprocess.Popen([sys.executable, "-I", "-c", program, str(self.served)], **kwargs)


@pytest.fixture
def env_engine(monkeypatch):
    import subprocess, types
    def make(served, **kw):
        fake = _Engine(served, **kw)
        monkeypatch.setattr(p.nd, "_docker", fake.docker)
        monkeypatch.setattr(p, "subprocess", types.SimpleNamespace(Popen=fake.popen, PIPE=subprocess.PIPE,
                                                                     DEVNULL=subprocess.DEVNULL))
        return fake
    return make


def test_environment_export_is_unchanged_by_the_shared_helper(tmp_path, env_engine):
    fake = env_engine(archive(tmp_path))
    journal = []
    result = p.export_environment(IMAGE, tmp_path / "out.tar", lambda e, n: journal.append(e))
    assert result["members"] == 2 and (tmp_path / "out.tar").exists()
    assert fake.copies == [["docker", "cp", CID + ":/opt/miniconda3/envs/testbed", "-"]]
    create = next(c for c in fake.calls if c[0] == "create")
    assert create[create.index("--entrypoint") + 1] == "/bin/true" and "start" not in [c[0] for c in fake.calls]
    assert journal == ["planned", "created", "removed"]


def test_environment_export_refuses_existing_destination_and_volumes(tmp_path, env_engine):
    fake = env_engine(archive(tmp_path))
    existing = tmp_path / "existing.tar"
    existing.write_bytes(b"keep")
    with pytest.raises(p.PreparationError, match="environment destination must be new"):
        p.export_environment(IMAGE, existing, lambda e, n: None)
    assert existing.read_bytes() == b"keep" and fake.calls == []
    fake = env_engine(archive(tmp_path), volumes={"/v": {}})
    with pytest.raises(p.PreparationError, match="volume"):
        p.export_environment(IMAGE, tmp_path / "new.tar", lambda e, n: None)
    assert [c[0] for c in fake.calls] == ["image"]


def test_environment_export_removes_its_spool_on_overflow_and_check_failure(tmp_path, env_engine, monkeypatch):
    env_engine(archive(tmp_path))
    monkeypatch.setattr(p, "ENV_BYTES", 1024)
    with pytest.raises(p.PreparationError, match="environment export"):
        p.export_environment(IMAGE, tmp_path / "a.tar", lambda e, n: None)
    assert not (tmp_path / "a.tar").exists()
    monkeypatch.undo()
    env_engine(archive(tmp_path, [("testbed/link", "link", "/etc/passwd")]))
    with pytest.raises(p.PreparationError):
        p.export_environment(IMAGE, tmp_path / "b.tar", lambda e, n: None)
    assert not (tmp_path / "b.tar").exists()


def test_environment_export_uncertainty_overrides_success(tmp_path, env_engine):
    env_engine(archive(tmp_path), removable=False)
    journal = []
    with pytest.raises(p.nd.CleanupUncertain):
        p.export_environment(IMAGE, tmp_path / "out.tar", lambda e, n: journal.append(e))
    assert journal[-1] == "uncertain"


def test_only_the_two_fixed_image_paths_can_be_exported(tmp_path):
    with pytest.raises(p.PreparationError, match="not allowed"):
        p.export_path(IMAGE, "/etc", tmp_path / "x.tar", lambda e, n: None, cap=1, what="x", finish=None)
