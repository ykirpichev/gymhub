"""Image /testbed comparison against small invented Git repositories; no Docker, network or task data.

A fake engine answers the management calls and serves `docker cp` from a local tar file, so the
bounded spool, the journal and confirmed removal run for real. Git runs only on invented fixtures.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import types

import pytest

from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import swebench_image as im
from gymhub.envtasks.benchmarks import swebench_preparation as prep

IMAGE = "sha256:" + "e" * 64
CID = "d" * 64
ENV = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
       "HOME": os.devnull, "GIT_AUTHOR_DATE": "2020-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2020-01-01T00:00:00Z"}
SECRET_NAME = "invented_private_name.py"


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                           "-c", "init.defaultBranch=main", *args], cwd=cwd, env=ENV, check=True,
                          capture_output=True).stdout


@pytest.fixture(scope="module")
def upstream(tmp_path_factory):
    """An invented upstream: an older commit, then the base."""
    root = tmp_path_factory.mktemp("upstream")
    git(root, "init", "-q")
    (root / "pkg").mkdir()
    (root / "pkg" / "a.py").write_text("x = 1\n")
    (root / "pkg" / SECRET_NAME).write_text("y = 1\n")
    (root / "LICENSE").write_text("invented license\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "older")
    (root / "pkg" / "a.py").write_text("x = 2\n")
    (root / "run.sh").write_text("#!/bin/sh\n")
    (root / "run.sh").chmod(0o755)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "base")
    return root, git(root, "rev-parse", "HEAD").decode().strip()


@pytest.fixture(scope="module")
def solver(upstream, tmp_path_factory):
    """The trusted solver source: shallow at the base, as source preparation produces it."""
    root, base = upstream
    target = tmp_path_factory.mktemp("solver") / "repo"
    git(target.parent, "clone", "-q", "--depth", "1", root.as_uri(), str(target))
    return target, base


def image_tree(upstream, tmp_path, *, history=False):
    root, _ = upstream
    target = tmp_path / ("image-full" if history else "image")
    args = ["clone", "-q", "--no-local", str(root)] if history else ["clone", "-q", "--depth", "1", root.as_uri()]
    git(tmp_path, *args, str(target))
    return target


def pack(tree, path, extra=()):
    with tarfile.open(path, "w", format=tarfile.PAX_FORMAT) as archive:
        archive.add(tree, arcname="testbed")
        for info, data in extra:
            archive.addfile(info, io.BytesIO(data) if data is not None else None)
    return path


def member(name, kind=tarfile.REGTYPE, data=b"", mode=0o644, link=""):
    info = tarfile.TarInfo(name)
    info.type, info.mode, info.linkname = kind, mode, link
    info.size = len(data) if kind == tarfile.REGTYPE else 0
    return info, (data if kind == tarfile.REGTYPE else None)


def compare(tree, tmp_path, solver, extra=()):
    repo, base = solver
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    return im.compare_archive(pack(tree, tmp_path / "image.tar", extra), repo, base, work)


# --- comparisons ---------------------------------------------------------------------------------------------

def test_an_exact_image_source_passes(upstream, solver, tmp_path):
    result = compare(image_tree(upstream, tmp_path), tmp_path, solver)
    assert result["passed"] and result["head_is_base"] and result["head_tree_is_base_tree"]
    assert result["tracked_files"] == 4
    assert (result["tracked_missing"], result["content_mismatch"], result["mode_mismatch"]) == (0, 0, 0)
    assert (result["untracked_files"], result["nonbase_objects"], result["holds_history_beyond_base"]) == (0, 0, False)
    assert result["git_objects"] > 0 and result["refs"] >= 1 and result["ignored_git_metadata"] > 0
    assert not (tmp_path / "work" / im.SCRATCH_NAME).exists()
    text = json.dumps(result)
    assert SECRET_NAME not in text and "pkg" not in text and str(tmp_path) not in text


def test_extra_history_is_informational(upstream, solver, tmp_path):
    result = compare(image_tree(upstream, tmp_path, history=True), tmp_path, solver)
    assert result["passed"] and result["holds_history_beyond_base"] and result["nonbase_objects"] > 0


@pytest.mark.parametrize("change,field", [
    (lambda t: (t / "pkg" / "a.py").write_text("x = 3\n"), "content_mismatch"),
    (lambda t: (t / "pkg" / "a.py").chmod(0o755), "mode_mismatch"),
    (lambda t: (t / "run.sh").chmod(0o644), "mode_mismatch"),
    (lambda t: (t / "pkg" / SECRET_NAME).unlink(), "tracked_missing"),
])
def test_tracked_differences_are_counted_from_content_not_the_index(upstream, solver, tmp_path, change, field):
    tree = image_tree(upstream, tmp_path)
    change(tree)  # the image's index still claims the base; it is never trusted
    result = compare(tree, tmp_path, solver)
    assert result[field] == 1 and not result["passed"]
    assert result["head_is_base"] and result["head_tree_is_base_tree"]


def test_a_tracked_path_replaced_by_a_directory_is_missing(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    (tree / "LICENSE").unlink()
    (tree / "LICENSE").mkdir()
    result = compare(tree, tmp_path, solver)
    assert result["tracked_missing"] == 1 and not result["passed"]


def test_untracked_files_are_counted_separately(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    (tree / "build").mkdir()
    (tree / "build" / "artifact.so").write_bytes(b"x" * 100)
    (tree / "notes.txt").write_bytes(b"abc")
    result = compare(tree, tmp_path, solver)
    assert (result["untracked_files"], result["untracked_bytes"]) == (2, 103) and result["passed"]


def test_a_head_beyond_the_base_fails(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    (tree / "extra.py").write_text("z = 1\n")
    git(tree, "add", "extra.py")
    git(tree, "commit", "-qm", "image change")
    result = compare(tree, tmp_path, solver)
    assert not result["head_is_base"] and not result["head_tree_is_base_tree"] and not result["passed"]
    assert result["untracked_files"] == 1 and result["holds_history_beyond_base"]


def test_hooks_and_fsmonitor_in_the_image_never_execute(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    marker = tmp_path / "marker"
    hook = f"#!/bin/sh\ntouch {marker}\n"
    for name in ("post-checkout", "reference-transaction", "post-index-change", "fsmonitor-watchman"):
        (tree / ".git" / "hooks" / name).write_text(hook)
        (tree / ".git" / "hooks" / name).chmod(0o755)
    with (tree / ".git" / "config").open("a") as config:
        config.write(f"[core]\n\tfsmonitor = touch {marker}\n\thooksPath = hooks\n"
                     f"[include]\n\tpath = {tmp_path}/elsewhere\n")
    result = compare(tree, tmp_path, solver)
    assert result["passed"] and not marker.exists()


# --- unsafe archives and Git indirection ---------------------------------------------------------------------

@pytest.mark.parametrize("extra", [
    [member("testbed/link", tarfile.SYMTYPE, link="../../etc/passwd")],
    [member("testbed/hard", tarfile.LNKTYPE, link="testbed/LICENSE")],
    [member("testbed/dev", tarfile.CHRTYPE)],
    [member("testbed/fifo", tarfile.FIFOTYPE)],
    [member("testbed/../escape", data=b"x")],
    [member("/testbed/absolute", data=b"x")],
    [member("elsewhere/file", data=b"x")],
    [member("testbed/LICENSE", data=b"again")],                       # duplicate
    [member("testbed/suid", data=b"x", mode=0o4755)],
    [member("testbed/sub/.git/HEAD", data=b"x")],                     # nested repository
    [member("testbed/sub/.GIT/config", data=b"x")],
    [member("testbed/.git/commondir", data=b"/elsewhere\n")],
    [member("testbed/.git/gitdir", data=b"/elsewhere\n")],
    [member("testbed/.git/worktrees/w/gitdir", data=b"/elsewhere\n")],
    [member("testbed/.git/info/grafts", data=b"x\n")],
    [member("testbed/.git/objects/info/alternates", data=b"/elsewhere/objects\n")],
    [member("testbed/.git/objects/info/http-alternates", data=b"http://invalid\n")],
    [member("testbed/" + "n" * 5000, data=b"x")],
    [member("testbed/bad\nname", data=b"x")],
])
def test_unsafe_members_and_git_indirection_are_refused(upstream, solver, tmp_path, extra):
    with pytest.raises(prep.PreparationError):
        compare(image_tree(upstream, tmp_path), tmp_path, solver, extra)
    assert not (tmp_path / "work" / im.SCRATCH_NAME).exists()


def test_a_git_file_indirection_is_refused(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    flat = tmp_path / "flat"
    flat.mkdir()
    for path in tree.iterdir():
        if path.name != ".git":
            os.rename(path, flat / path.name)
    (flat / ".git").write_text(f"gitdir: {tree}/.git\n")
    with pytest.raises(prep.PreparationError, match="indirection"):
        compare(flat, tmp_path, solver)


def test_an_image_without_git_metadata_is_refused(upstream, solver, tmp_path):
    tree = tmp_path / "plain"
    tree.mkdir()
    (tree / "LICENSE").write_text("invented license\n")
    with pytest.raises(prep.PreparationError, match="no Git metadata"):
        compare(tree, tmp_path, solver)


def _raw_tar(tmp_path, headers):
    path = tmp_path / "raw.tar"
    path.write_bytes(b"".join(headers) + bytes(1024))
    return path


def _header(name, kind, size):
    info = tarfile.TarInfo(name)
    info.type, info.size = kind, size
    return info.tobuf(format=tarfile.USTAR_FORMAT)


def test_oversized_metadata_headers_are_refused_before_parsing(tmp_path):
    big = im.MAX_META_HEADER + 1
    path = _raw_tar(tmp_path, [_header("././@PaxHeader", tarfile.XHDTYPE, big) + bytes(-(-big // 512) * 512)])
    with pytest.raises(prep.PreparationError, match="metadata header"):
        im.prescan(path)
    path = _raw_tar(tmp_path, [_header("././@PaxHeader", tarfile.XGLTYPE, 10) + bytes(512)])
    with pytest.raises(prep.PreparationError, match="type"):
        im.prescan(path)


def test_a_pax_size_record_is_honoured_by_the_prescan(tmp_path, monkeypatch):
    records = b"30 size=99999999999999999999\n"
    path = _raw_tar(tmp_path, [_header("././@PaxHeader", tarfile.XHDTYPE, len(records)) + records.ljust(512, b"\0"),
                               _header("testbed/x", tarfile.REGTYPE, 0)])
    with pytest.raises(prep.PreparationError):
        im.prescan(path)
    good = b"11 size=10\n"
    path = _raw_tar(tmp_path, [_header("././@PaxHeader", tarfile.XHDTYPE, len(good)) + good.ljust(512, b"\0"),
                               _header("testbed/x", tarfile.REGTYPE, 0) + b"0123456789".ljust(512, b"\0")])
    assert im.prescan(path) == {"members": 1, "logical_bytes": 10}


@pytest.mark.parametrize("cap,value", [("MAX_MEMBERS", 3), ("MAX_LOGICAL_BYTES", 10),
                                       ("MAX_TOTAL_NAME_BYTES", 30), ("GIT_METADATA_BYTES", 100)])
def test_bounds_are_explicit_failures(upstream, solver, tmp_path, monkeypatch, cap, value):
    monkeypatch.setattr(im, cap, value)
    with pytest.raises(prep.PreparationError, match="bound"):
        compare(image_tree(upstream, tmp_path), tmp_path, solver)
    assert not (tmp_path / "work" / im.SCRATCH_NAME).exists()


def test_a_truncated_archive_is_refused(upstream, solver, tmp_path):
    path = pack(image_tree(upstream, tmp_path), tmp_path / "image.tar")
    data = path.read_bytes()
    path.write_bytes(data[:len(data) // 2])
    (tmp_path / "work").mkdir()
    with pytest.raises(prep.PreparationError):
        im.compare_archive(path, solver[0], solver[1], tmp_path / "work")


def test_an_existing_scratch_is_preserved(upstream, solver, tmp_path):
    work = tmp_path / "work"
    (work / im.SCRATCH_NAME).mkdir(parents=True)
    (work / im.SCRATCH_NAME / "keep").write_text("keep")
    path = pack(image_tree(upstream, tmp_path), tmp_path / "image.tar")
    with pytest.raises(prep.PreparationError, match="new"):
        im.compare_archive(path, solver[0], solver[1], work)
    assert (work / im.SCRATCH_NAME / "keep").read_text() == "keep"


# --- the never-started export --------------------------------------------------------------------------------

class FakeEngine:
    """Management calls answered here; `docker cp` serves a local tar file. Anything that could start
    image code (start, exec, run, pull, kill of a running worker) fails the test."""

    def __init__(self, archive, *, volumes=None, create="ok", removable=True, cp="ok"):
        self.archive, self.volumes, self.create, self.removable, self.cp = archive, volumes, create, removable, cp
        self.calls, self.copies, self.removed = [], [], set()

    def docker(self, *args, input=None, timeout=30):
        self.calls.append(args)
        assert timeout is not None and timeout <= 60
        done = lambda out=b"", code=0, err=b"": subprocess.CompletedProcess(args, code, out, err)  # noqa: E731
        if args[:2] == ("image", "inspect"):
            assert args[-2:] == ("--format", "{{json .}}")
            return done(json.dumps({"Id": args[2], "Config": {"Volumes": self.volumes}}).encode())
        if args[0] == "create":
            assert args[args.index("--entrypoint") + 1] == "/bin/true" and "--pull" in args
            assert args[args.index("--network") + 1] == "none" and args[-1] == IMAGE
            if self.create == "timeout":
                raise subprocess.TimeoutExpired(args, timeout)
            return done(CID.encode() + b"\n")
        if args[:2] == ("rm", "-f"):
            if self.removable:
                self.removed.add(args[2])
            return done()
        if args[:2] == ("container", "inspect"):
            if args[-1] in self.removed:
                return done(code=1, err=b"Error: No such container: x")
            return done(CID.encode())
        raise AssertionError(f"unexpected engine call {args[0]}")

    def popen(self, args, **kwargs):
        assert args == ["docker", "cp", CID + ":/testbed", "-"], args
        self.copies.append(args)
        program = {"ok": "import shutil, sys\nshutil.copyfileobj(open(sys.argv[1], 'rb'), sys.stdout.buffer)",
                   "slow": "import time\ntime.sleep(30)",
                   "fail": "import sys\nsys.stderr.write('Error: No such container:path')\nraise SystemExit(1)"}[self.cp]
        return subprocess.Popen([sys.executable, "-I", "-c", program, str(self.archive)], **kwargs)


@pytest.fixture
def engine(monkeypatch, tmp_path):
    def make(archive, **kw):
        fake = FakeEngine(archive, **kw)
        monkeypatch.setattr(nd, "_docker", fake.docker)
        monkeypatch.setattr(prep, "subprocess", types.SimpleNamespace(
            Popen=fake.popen, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL))
        journal = []
        stage, work = tmp_path / "stage", tmp_path / "work"
        stage.mkdir(exist_ok=True)
        work.mkdir(exist_ok=True)
        return fake, journal, stage, work
    return make


def run_image(solver, fake, journal, stage, work):
    return im.compare_image(IMAGE, solver[0], solver[1], stage, work, lambda e, n: journal.append(e))


def test_the_image_is_exported_never_started_and_the_spool_removed(upstream, solver, tmp_path, engine):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive)
    result = run_image(solver, fake, journal, stage, work)
    assert result["passed"] and journal == ["planned", "created", "removed"]
    assert len(fake.copies) == 1 and [c[0] for c in fake.calls] == ["image", "create", "rm", "container"]
    assert not (stage / im.ARCHIVE_NAME).exists() and not (work / im.SCRATCH_NAME).exists()


def test_declared_volumes_are_refused_before_create(upstream, solver, tmp_path, engine):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive, volumes={"/data": {}})
    with pytest.raises(prep.PreparationError, match="volume"):
        run_image(solver, fake, journal, stage, work)
    assert [c[0] for c in fake.calls] == ["image"] and journal == []


def test_an_unacknowledged_create_is_held(upstream, solver, tmp_path, engine):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive, create="timeout")
    with pytest.raises(nd.CleanupUncertain):
        run_image(solver, fake, journal, stage, work)
    assert journal == ["planned", "uncertain"] and not fake.copies


def test_an_export_past_its_deadline_is_killed_and_the_spool_removed(upstream, solver, tmp_path, engine, monkeypatch):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive, cp="slow")
    monkeypatch.setattr(prep, "EXPORT_SEC", 0.5)
    with pytest.raises(prep.PreparationError, match="image source export exceeded its bound"):
        run_image(solver, fake, journal, stage, work)
    assert journal[-1] == "removed" and not (stage / im.ARCHIVE_NAME).exists()


def test_an_export_over_its_byte_cap_is_refused_and_the_spool_removed(upstream, solver, tmp_path, engine, monkeypatch):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive)
    monkeypatch.setattr(im, "ARCHIVE_BYTES", 4096)
    with pytest.raises(prep.PreparationError, match="image source export"):
        run_image(solver, fake, journal, stage, work)
    assert journal[-1] == "removed" and not (stage / im.ARCHIVE_NAME).exists()
    assert not (work / im.SCRATCH_NAME).exists()


def test_a_failed_copy_is_a_constant_error(upstream, solver, tmp_path, engine):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive, cp="fail")
    with pytest.raises(prep.PreparationError) as raised:
        run_image(solver, fake, journal, stage, work)
    assert str(raised.value) == "image source export failed" and journal[-1] == "removed"


def test_removal_uncertainty_overrides_a_passing_comparison(upstream, solver, tmp_path, engine):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive, removable=False)
    with pytest.raises(nd.CleanupUncertain):
        run_image(solver, fake, journal, stage, work)
    assert journal[-1] == "uncertain"
    assert not (stage / im.ARCHIVE_NAME).exists() and not (work / im.SCRATCH_NAME).exists()


@pytest.mark.parametrize("where", ["stage", "work"])
def test_existing_destinations_are_preserved_and_nothing_is_created(upstream, solver, tmp_path, engine, where):
    archive = pack(image_tree(upstream, tmp_path), tmp_path / "served.tar")
    fake, journal, stage, work = engine(archive)
    existing = stage / im.ARCHIVE_NAME if where == "stage" else work / im.SCRATCH_NAME
    existing.write_bytes(b"keep")
    with pytest.raises(prep.PreparationError, match="new"):
        run_image(solver, fake, journal, stage, work)
    assert existing.read_bytes() == b"keep" and fake.calls == [] and journal == []


# --- the closed result ---------------------------------------------------------------------------------------

def _valid():
    return {"schema": im.SCHEMA, "passed": True, "head_is_base": True, "head_tree_is_base_tree": True,
            "tracked_files": 4, "tracked_missing": 0, "content_mismatch": 0, "mode_mismatch": 0,
            "untracked_files": 2, "untracked_bytes": 10, "archive_bytes": 20480, "archive_members": 40,
            "git_metadata_bytes": 900, "ignored_git_metadata": 12, "git_objects": 9, "nonbase_objects": 2,
            "holds_history_beyond_base": True, "refs": 2, "head_files": 4, "head_missing_base_paths": 0,
            "head_extra_paths": 0, "head_content_mismatch": 0, "head_mode_mismatch": 0,
            "head_parent_is_base": False, "base_commit_present": True, "base_tree_matches": True,
            "head_mode_widened": 0, "head_mode_narrowed": 0, "head_type_mismatch": 0,
            "worktree_mode_widened": 0, "worktree_mode_narrowed": 0, "worktree_head_mode_mismatch": 0}


@pytest.mark.parametrize("change", [
    lambda v: v.pop("refs"),
    lambda v: v.update(path="pkg/a.py"),
    lambda v: v.update(schema="other"),
    lambda v: v.update(passed=1),
    lambda v: v.update(tracked_missing=-1),
    lambda v: v.update(git_objects=im.MAX_GIT_OBJECTS + 1),
    lambda v: v.update(content_mismatch=1),                       # passed disagrees
    lambda v: v.update(head_is_base=False),                       # passed disagrees
    lambda v: v.update(passed=False),
    lambda v: v.update(nonbase_objects=10),                        # more than all objects
    lambda v: v.update(nonbase_objects=0),                         # history without non-base objects
    lambda v: v.update(tracked_missing=4, passed=False, mode_mismatch=1),
    lambda v: v.update(untracked_bytes=True),
])
def test_the_result_schema_is_closed(change):
    value = _valid()
    im.validate_comparison(value)
    change(value)
    with pytest.raises(prep.PreparationError, match="schema"):
        im.validate_comparison(value)


# --- review regressions: extended-header chains, short writes, the spool contract, ref names ---------------

def _pax(records: bytes) -> bytes:
    return _header("././@PaxHeader", tarfile.XHDTYPE, len(records)) + records.ljust(-(-len(records) // 512) * 512 or 0, b"\0")


def _file(name, data=b""):
    return _header(name, tarfile.REGTYPE, len(data)) + (data.ljust(-(-len(data) // 512) * 512, b"\0") if data else b"")


def test_a_long_chain_of_empty_pax_headers_is_refused_before_tarfile(upstream, solver, tmp_path):
    headers = [_pax(b"")] * 1200 + [_file("testbed", b"")]
    path = _raw_tar(tmp_path, headers)
    with pytest.raises(prep.PreparationError, match="chain"):
        im.prescan(path)
    (tmp_path / "work").mkdir()
    with pytest.raises(prep.PreparationError, match="chain"):  # never a RecursionError from tarfile
        im.compare_archive(path, solver[0], solver[1], tmp_path / "work")


@pytest.mark.parametrize("chain", [
    [b"x", b"x"],                 # repeated PAX: tarfile and a pre-scan could apply records differently
    [b"L", b"L"],
    [b"x", b"L", b"x"],
])
def test_repeated_extended_headers_are_refused(tmp_path, chain):
    parts = []
    for kind in chain:
        if kind == b"x":
            parts.append(_pax(b"11 size=10\n"))
        else:
            parts.append(_header("././@LongLink", tarfile.GNUTYPE_LONGNAME, 10) + b"testbed/ab".ljust(512, b"\0"))
    parts.append(_file("testbed/x", b"0123456789"))
    with pytest.raises(prep.PreparationError, match="chain"):
        im.prescan(_raw_tar(tmp_path, parts))


def test_one_pax_and_one_gnu_name_header_per_member_are_accepted(tmp_path):
    long_name = b"testbed/" + b"n" * 120
    parts = [_pax(b"11 size=10\n"),
             _header("././@LongLink", tarfile.GNUTYPE_LONGNAME, len(long_name)) + long_name.ljust(512, b"\0"),
             _header("testbed/short", tarfile.REGTYPE, 0) + b"0123456789".ljust(512, b"\0")]
    assert im.prescan(_raw_tar(tmp_path, parts)) == {"members": 1, "logical_bytes": 10}


@pytest.mark.parametrize("records", [b"11 size=10\n11 size=20\n",      # duplicate key
                                     b"25 GNU.sparse.size=1000\n",      # sparse semantics
                                     b"10 size=x\n"])
def test_ambiguous_pax_records_are_refused(tmp_path, records):
    path = _raw_tar(tmp_path, [_pax(records), _file("testbed/x", b"0123456789")])
    with pytest.raises(prep.PreparationError, match="header"):
        im.prescan(path)


def test_a_dangling_extended_header_is_refused(tmp_path):
    with pytest.raises(prep.PreparationError, match="no member"):
        im.prescan(_raw_tar(tmp_path, [_file("testbed", b""), _pax(b"11 size=10\n")]))


def test_a_corrupt_header_mid_archive_is_refused_not_a_silent_end(upstream, solver, tmp_path):
    # tarfile ends iteration quietly at an invalid header after the first; the pre-scan must refuse it
    path = tmp_path / "image.tar"
    with tarfile.open(path, "w", format=tarfile.GNU_FORMAT) as archive:
        archive.add(image_tree(upstream, tmp_path), arcname="testbed")
    data = bytearray(path.read_bytes())
    with tarfile.open(path) as archive:
        # a later member with no extended header before it: tarfile ends quietly at a bad one there
        index, later = next((i, m) for i, m in enumerate(archive.getmembers())
                            if i >= 5 and data[m.offset + 156:m.offset + 157] not in (b"x", b"L", b"K"))
    data[later.offset + 148:later.offset + 156] = b"0000000\0"
    path.write_bytes(bytes(data))
    with tarfile.open(path, "r|") as archive:  # what tarfile alone would do: stop, with fewer members
        assert len(list(archive)) == index
    (tmp_path / "work").mkdir()
    with pytest.raises(prep.PreparationError, match="header is unsupported"):
        im.compare_archive(path, solver[0], solver[1], tmp_path / "work")


@pytest.mark.parametrize("fmt", [tarfile.PAX_FORMAT, tarfile.GNU_FORMAT])
def test_ordinary_long_and_unicode_names_still_compare(upstream, solver, tmp_path, fmt):
    tree = image_tree(upstream, tmp_path)
    (tree / ("deep-" + "d" * 120)).mkdir()
    (tree / ("deep-" + "d" * 120) / "données.txt").write_bytes(b"abc")
    path = tmp_path / "image.tar"
    with tarfile.open(path, "w", format=fmt) as archive:
        archive.add(tree, arcname="testbed")
    (tmp_path / "work").mkdir()
    result = im.compare_archive(path, solver[0], solver[1], tmp_path / "work")
    assert result["passed"] and result["untracked_files"] == 1


class _Chunks:
    def __init__(self, data, step):
        self.data, self.step = data, step

    def read(self, n):
        chunk, self.data = self.data[:min(n, self.step)], self.data[min(n, self.step):]
        return chunk


@pytest.mark.parametrize("size", [8, 200_000])
def test_short_writes_are_completed(tmp_path, monkeypatch, size):
    data = bytes(range(256)) * (size // 256) + bytes(size % 256)
    real = os.write
    calls = []
    def half(fd, buffer):
        part = bytes(buffer[:max(1, len(buffer) // 2)])
        calls.append(len(part))
        return real(fd, part)
    monkeypatch.setattr(im.os, "write", half)
    im._copy(_Chunks(data, 65536), tmp_path / "out", size)
    monkeypatch.undo()
    assert (tmp_path / "out").read_bytes() == data and len(calls) > 1


@pytest.mark.parametrize("result", [0, -1, None])
def test_a_write_without_progress_is_a_failure(tmp_path, monkeypatch, result):
    monkeypatch.setattr(im.os, "write", lambda fd, buffer: result)
    with pytest.raises(prep.PreparationError, match="scratch"):
        im._copy(_Chunks(b"12345678", 8), tmp_path / "out", 8)


def test_an_oversized_sparse_spool_is_refused_before_any_read(solver, tmp_path, monkeypatch):
    path = tmp_path / "huge.tar"
    with path.open("wb") as stream:
        stream.truncate(im.ARCHIVE_BYTES + 1)  # sparse: no body is ever written or read
    monkeypatch.setattr(im, "trusted_base", lambda *a: pytest.fail("trusted source read before the size check"))
    monkeypatch.setattr(im, "prescan", lambda *a: pytest.fail("archive parsed before the size check"))
    (tmp_path / "work").mkdir()
    with pytest.raises(prep.PreparationError, match="bounded regular file"):
        im.compare_archive(path, solver[0], solver[1], tmp_path / "work")
    assert path.stat().st_size == im.ARCHIVE_BYTES + 1  # the caller's input is never deleted


@pytest.mark.parametrize("kind", ["symlink", "directory", "hardlink", "empty", "missing"])
def test_the_spool_must_be_a_private_regular_file(upstream, solver, tmp_path, monkeypatch, kind):
    real = pack(image_tree(upstream, tmp_path), tmp_path / "image.tar")
    target = tmp_path / "spool.tar"
    if kind == "symlink":
        target.symlink_to(real)
    elif kind == "directory":
        target.mkdir()
    elif kind == "hardlink":
        os.link(real, target)
    elif kind == "empty":
        target.write_bytes(b"")
    monkeypatch.setattr(im, "trusted_base", lambda *a: pytest.fail("trusted source read before the spool check"))
    (tmp_path / "work").mkdir()
    with pytest.raises(prep.PreparationError, match="bounded regular file"):
        im.compare_archive(target, solver[0], solver[1], tmp_path / "work")
    assert real.exists()


def test_a_unicode_branch_is_refused_not_left_out_of_the_ref_count(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    git(tree, "branch", "feature-ü")  # legitimate for Git, outside the accepted subset
    with pytest.raises(prep.PreparationError) as raised:
        compare(tree, tmp_path, solver)
    assert str(raised.value) == "image Git ref name is unsupported" and "ü" not in str(raised.value)


def test_a_unicode_packed_ref_is_refused_too(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    git(tree, "branch", "feature-ü")
    git(tree, "pack-refs", "--all")
    assert not (tree / ".git" / "refs" / "heads" / "feature-ü").exists()
    with pytest.raises(prep.PreparationError, match="ref name"):
        compare(tree, tmp_path, solver)


@pytest.mark.parametrize("name", ["refs/heads/.hidden", "refs/heads/a..b", "refs/heads/trailing.", "refs/heads/@",
                                  "refs/heads/sp ace", "refs/heads/dir.lock/x"])
def test_malformed_loose_ref_paths_are_refused(upstream, solver, tmp_path, name):
    oid = solver[1].encode() + b"\n"
    with pytest.raises(prep.PreparationError, match="ref name"):
        compare(image_tree(upstream, tmp_path), tmp_path, solver, [member("testbed/.git/" + name, data=oid)])


@pytest.mark.parametrize("packed", [b"garbage\n", b"^" + b"a" * 40 + b"\n",
                                    b"a" * 40 + b" refs/heads/a..b\n", b"a" * 40 + b" heads/outside\n",
                                    b"a" * 40 + b" refs/heads/no-newline"])
def test_malformed_packed_refs_are_refused(upstream, solver, tmp_path, packed):
    tree = image_tree(upstream, tmp_path)
    (tree / ".git" / "packed-refs").write_bytes(b"# pack-refs with: peeled fully-peeled sorted \n" + packed)
    with pytest.raises(prep.PreparationError, match="ref name"):
        compare(tree, tmp_path, solver)


def test_valid_packed_refs_stale_locks_and_tags_are_counted(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    git(tree, "tag", "-a", "-m", "t", "v1.0")
    git(tree, "branch", "feature/x_y-1")
    git(tree, "pack-refs", "--all")
    (tree / ".git" / "refs" / "heads" / "stale.lock").write_text("lock\n")
    result = compare(tree, tmp_path, solver)
    assert result["passed"] and result["refs"] >= 3


def test_fifo_spool_is_refused_without_waiting_for_a_writer(tmp_path):
    fifo = tmp_path / "spool.fifo"
    os.mkfifo(fifo)
    code = """
import sys
from pathlib import Path
from gymhub.envtasks.benchmarks import swebench_image as im
from gymhub.envtasks.benchmarks.swebench_preparation import PreparationError
try:
    im.compare_archive(Path(sys.argv[1]), Path(sys.argv[2]), 'a' * 40, Path(sys.argv[2]))
except PreparationError as exc:
    assert str(exc) == 'image archive is not a bounded regular file'
else:
    raise AssertionError('FIFO accepted')
"""
    result = subprocess.run([sys.executable, "-c", code, str(fifo), str(tmp_path)],
                            capture_output=True, timeout=5)
    assert result.returncode == 0, result.stderr.decode()
    assert fifo.exists()



# --- HEAD-tree diagnostics (explain a failure; never change `passed`) --------------------------------------

DIAGNOSTICS = ("head_files", "head_missing_base_paths", "head_extra_paths", "head_content_mismatch",
               "head_mode_mismatch", "head_parent_is_base", "base_commit_present", "base_tree_matches")


def diag(result):
    return {key: result[key] for key in DIAGNOSTICS}


def child(upstream, tmp_path, change, message="image child"):
    tree = image_tree(upstream, tmp_path)
    change(tree)
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", message)
    return tree


def test_the_exact_source_has_clean_head_diagnostics(upstream, solver, tmp_path):
    result = compare(image_tree(upstream, tmp_path), tmp_path, solver)
    assert result["schema"] == "gymhub-swebench-image-source@2" and result["passed"]
    assert diag(result) == {"head_files": 4, "head_missing_base_paths": 0, "head_extra_paths": 0,
                            "head_content_mismatch": 0, "head_mode_mismatch": 0,
                            # the shallow base has no parent as Git sees it
                            "head_parent_is_base": False, "base_commit_present": True, "base_tree_matches": True}


def test_a_committed_mode_only_child_of_the_base(upstream, solver, tmp_path):
    tree = child(upstream, tmp_path, lambda t: (t / "pkg" / "a.py").chmod(0o755))
    result = compare(tree, tmp_path, solver)
    assert not result["passed"] and not result["head_is_base"] and not result["head_tree_is_base_tree"]
    assert result["mode_mismatch"] == 1 and result["content_mismatch"] == 0  # the worktree follows HEAD
    assert diag(result) == {"head_files": 4, "head_missing_base_paths": 0, "head_extra_paths": 0,
                            "head_content_mismatch": 0, "head_mode_mismatch": 1,
                            "head_parent_is_base": True, "base_commit_present": True, "base_tree_matches": True}


def test_a_content_changing_child_of_the_base(upstream, solver, tmp_path):
    tree = child(upstream, tmp_path, lambda t: (t / "pkg" / "a.py").write_text("x = 9\n"))
    result = compare(tree, tmp_path, solver)
    assert not result["passed"] and result["content_mismatch"] == 1
    assert (result["head_content_mismatch"], result["head_mode_mismatch"], result["head_parent_is_base"]) == (1, 0, True)


def test_extra_and_removed_head_paths(upstream, solver, tmp_path):
    def change(t):
        (t / "added.py").write_text("z = 1\n")
        (t / "LICENSE").unlink()
    result = compare(child(upstream, tmp_path, change), tmp_path, solver)
    assert (result["head_files"], result["head_extra_paths"], result["head_missing_base_paths"]) == (4, 1, 1)
    assert result["tracked_missing"] == 1 and result["untracked_files"] == 1 and not result["passed"]


def test_a_grandchild_is_not_reported_as_a_child(upstream, solver, tmp_path):
    tree = child(upstream, tmp_path, lambda t: (t / "one.py").write_text("1\n"))
    (tree / "two.py").write_text("2\n")
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", "grandchild")
    result = compare(tree, tmp_path, solver)
    assert not result["head_parent_is_base"] and result["base_commit_present"] and result["head_extra_paths"] == 2


def test_a_worktree_that_differs_from_a_base_head(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    (tree / "pkg" / "a.py").write_text("uncommitted\n")
    (tree / "run.sh").chmod(0o644)
    result = compare(tree, tmp_path, solver)
    assert result["head_is_base"] and result["head_tree_is_base_tree"] and not result["passed"]
    assert (result["content_mismatch"], result["mode_mismatch"]) == (1, 1)
    assert (result["head_content_mismatch"], result["head_mode_mismatch"], result["head_extra_paths"]) == (0, 0, 0)


def test_an_unrelated_history_without_the_base_commit(solver, tmp_path):
    # Same files, independently committed: HEAD's tree is the base tree, but the base commit is absent.
    tree = tmp_path / "unrelated"
    git(tmp_path, "clone", "-q", "--depth", "1", solver[0].as_uri(), str(tree))
    shutil_rmtree(tree / ".git")
    git(tree, "init", "-q")
    git(tree, "add", "-A")
    subprocess.run(["git", "-c", "user.name=Other", "-c", "user.email=other@example.invalid", "commit", "-qm", "x"],
                   cwd=tree, env={**ENV, "GIT_AUTHOR_DATE": "2021-01-01T00:00:00Z"}, check=True)
    result = compare(tree, tmp_path, solver)
    assert result["head_tree_is_base_tree"] and not result["head_is_base"] and not result["passed"]
    assert (result["base_commit_present"], result["base_tree_matches"], result["head_parent_is_base"]) == (False, None, False)
    assert result["head_mode_mismatch"] == 0 and result["head_files"] == 4


def test_a_forged_base_commit_object_is_not_authentic(solver, tmp_path):
    import zlib
    tree = tmp_path / "forged"
    git(tmp_path, "clone", "-q", "--depth", "1", solver[0].as_uri(), str(tree))
    shutil_rmtree(tree / ".git")
    git(tree, "init", "-q")
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", "unrelated")
    # A loose object named with the base ID whose bytes do not hash to it (Git does not verify on read).
    body = b"tree " + git(tree, "rev-parse", "HEAD^{tree}").strip() + b"\nauthor a <a@x> 0 +0000\n" \
           b"committer a <a@x> 0 +0000\n\nforged\n"
    base = solver[1]
    loose = tree / ".git" / "objects" / base[:2] / base[2:]
    loose.parent.mkdir(exist_ok=True)
    loose.write_bytes(zlib.compress(b"commit %d\0" % len(body) + body))
    result = compare(tree, tmp_path, solver)
    assert (result["base_commit_present"], result["base_tree_matches"]) == (True, False)
    assert not result["passed"]


def shutil_rmtree(path):
    import shutil
    shutil.rmtree(path)


@pytest.mark.parametrize("change", [
    lambda v: v.update(head_mode_mismatch=1),                         # a clean HEAD tree claims a difference
    lambda v: v.update(head_files=5),                                 # files != present + extra
    lambda v: v.update(head_extra_paths=1),                           # likewise
    lambda v: v.update(head_missing_base_paths=5, head_files=0),      # more missing than tracked
    lambda v: v.update(head_is_base=False, head_tree_is_base_tree=False, passed=False,
                       head_missing_base_paths=1, head_files=3, head_content_mismatch=4),
    lambda v: v.update(base_tree_matches=None),                       # present base with no verdict
    lambda v: v.update(base_commit_present=False),                    # HEAD is base but base absent
    lambda v: v.update(head_parent_is_base=True),                     # HEAD would be its own parent
    lambda v: v.update(base_tree_matches=1),
    lambda v: v.update(head_parent_is_base=None),
    lambda v: v.update(head_tree_is_base_tree=False, passed=False),   # HEAD is base with the base tree
    lambda v: v.pop("head_files"),
])
def test_contradictory_diagnostic_claims_are_refused(change):
    value = _valid()
    im.validate_comparison(value)
    change(value)
    with pytest.raises(prep.PreparationError, match="schema"):
        im.validate_comparison(value)


def test_an_absent_base_needs_a_null_tree_verdict():
    value = _valid()
    value.update(head_is_base=False, head_tree_is_base_tree=False, passed=False, base_commit_present=False,
                 base_tree_matches=None)
    im.validate_comparison(value)
    value["base_tree_matches"] = False
    with pytest.raises(prep.PreparationError, match="schema"):
        im.validate_comparison(value)
    value.update(base_tree_matches=None, head_parent_is_base=True)  # a parent that is absent
    with pytest.raises(prep.PreparationError, match="schema"):
        im.validate_comparison(value)


def test_the_tarinfo_cache_stays_bounded_while_streaming(upstream, solver, tmp_path, monkeypatch):
    tree = image_tree(upstream, tmp_path)
    bulk = tree / "bulk"
    bulk.mkdir()
    for i in range(3000):
        (bulk / f"f{i}").write_bytes(b"x")
    sizes = []
    real = tarfile.TarFile.next
    def spy(self):
        found = real(self)
        sizes.append(len(self.members))
        return found
    monkeypatch.setattr(tarfile.TarFile, "next", spy)
    result = compare(tree, tmp_path, solver)
    assert result["untracked_files"] == 3000 and result["passed"]
    assert len(sizes) > 3000 and max(sizes) <= 2  # never the whole archive's TarInfo list


@pytest.mark.parametrize("path,mode,widened,narrowed", [("pkg/a.py", 0o755, 1, 0), ("run.sh", 0o644, 0, 1)])
def test_mode_direction_and_worktree_agreement(upstream, solver, tmp_path, path, mode, widened, narrowed):
    tree = child(upstream, tmp_path, lambda t: (t / path).chmod(mode))
    result = compare(tree, tmp_path, solver)
    assert (result["head_mode_widened"], result["head_mode_narrowed"]) == (widened, narrowed)
    assert (result["worktree_mode_widened"], result["worktree_mode_narrowed"]) == (widened, narrowed)
    assert result["head_type_mismatch"] == result["worktree_head_mode_mismatch"] == 0


def test_equal_mode_difference_totals_cannot_hide_different_paths(upstream, solver, tmp_path):
    tree = child(upstream, tmp_path, lambda t: (t / "pkg/a.py").chmod(0o755))
    (tree / "pkg/a.py").chmod(0o644)
    (tree / "LICENSE").chmod(0o755)
    result = compare(tree, tmp_path, solver)
    assert result["head_mode_widened"] == result["worktree_mode_widened"] == 1
    assert result["worktree_head_mode_mismatch"] == 2
    assert not result["passed"]


def test_head_symlink_type_is_not_mislabeled_as_a_mode_widening(upstream, solver, tmp_path):
    tree = image_tree(upstream, tmp_path)
    path = tree / "pkg/a.py"
    path.unlink()
    path.symlink_to("../../outside")
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", "type change")
    # The archive's worktree is safe and has base bytes; HEAD still holds a symlink entry.
    path.unlink()
    path.write_text("x = 2\n")
    result = compare(tree, tmp_path, solver)
    assert result["head_type_mismatch"] == 1
    assert result["head_mode_widened"] == result["head_mode_narrowed"] == 0
    assert result["worktree_head_mode_mismatch"] == 1 and not result["passed"]


@pytest.mark.parametrize("field", ["head_mode_widened", "head_mode_narrowed", "head_type_mismatch",
                                   "worktree_mode_widened", "worktree_mode_narrowed"])
def test_direction_counts_must_agree_with_total_mode_differences(field):
    value = _valid()
    value[field] = 1
    with pytest.raises(prep.PreparationError, match="schema"):
        im.validate_comparison(value)


# Image use is a separate reviewed policy; the raw comparison remains visibly false.
def _mode_child_policy():
    return {"config_digest": IMAGE, "source_use_policy": {"id": im.USE_POLICY, "config_digest": IMAGE,
            "head_relation": "single_mode_child", "mode_widenings": 1}}


def _mode_child_comparison():
    value = _valid()
    value.update(passed=False, head_is_base=False, head_tree_is_base_tree=False, head_parent_is_base=True,
                 mode_mismatch=1, head_mode_mismatch=1, head_mode_widened=1, worktree_mode_widened=1)
    return value


def test_pinned_mode_child_use_preserves_raw_identity_failure():
    value = _mode_child_comparison()
    result = im.evaluate_use(value, _mode_child_policy())
    assert result["passed"] and not value["passed"]
    im.validate_use(result, value, _mode_child_policy())
    assert result == {"schema": im.USE_SCHEMA, "policy": im.USE_POLICY, "head_relation": "single_mode_child",
                      "expected_mode_widenings": 1, "passed": True}


@pytest.mark.parametrize("change", [
    {"tracked_missing": 1},
    {"content_mismatch": 1},
    {"head_missing_base_paths": 1, "head_files": 3},
    {"head_extra_paths": 1, "head_files": 5},
    {"head_content_mismatch": 1},
    {"head_parent_is_base": False},
    {"base_tree_matches": False},
    {"head_parent_is_base": False, "base_commit_present": False, "base_tree_matches": None},
    {"head_mode_widened": 0, "head_type_mismatch": 1, "worktree_head_mode_mismatch": 1},
    {"head_mode_widened": 0, "head_mode_narrowed": 1, "worktree_mode_widened": 0, "worktree_mode_narrowed": 1},
    {"worktree_head_mode_mismatch": 2},
    {"mode_mismatch": 2, "worktree_mode_widened": 2, "worktree_head_mode_mismatch": 1},
])
def test_image_use_rejects_each_unreviewed_source_difference(change):
    value = _mode_child_comparison()
    value.update(change)
    im.validate_comparison(value)  # honest diagnostic, not malformed evidence
    assert not im.evaluate_use(value, _mode_child_policy())["passed"]


def test_image_use_pins_exact_mode_count_and_head_relation():
    pin = _mode_child_policy()
    pin["source_use_policy"]["mode_widenings"] = 2
    assert not im.evaluate_use(_mode_child_comparison(), pin)["passed"]
    pin["source_use_policy"].update(head_relation="base", mode_widenings=0)
    assert not im.evaluate_use(_mode_child_comparison(), pin)["passed"]
    assert im.evaluate_use(_valid(), pin)["passed"]


@pytest.mark.parametrize("change", [
    lambda p: p.pop("source_use_policy"),
    lambda p: p.update(config_digest="sha256:" + "a" * 64),
    lambda p: p["source_use_policy"].update(config_digest="sha256:" + "b" * 64),
    lambda p: p["source_use_policy"].update(id="allow_anything"),
    lambda p: p["source_use_policy"].update(head_relation="any_child"),
    lambda p: p["source_use_policy"].update(mode_widenings=True),
    lambda p: p["source_use_policy"].update(mode_widenings=0),
    lambda p: p["source_use_policy"].update(mode_widenings=im.MAX_TRACKED+1),
    lambda p: p["source_use_policy"].update(allow_extra=True),
])
def test_image_use_refuses_missing_unknown_or_unbound_policy(change):
    pin = _mode_child_policy()
    change(pin)
    with pytest.raises(prep.PreparationError, match="image use policy"):
        im.evaluate_use(_mode_child_comparison(), pin)


def test_image_use_history_and_untracked_counts_stay_informational():
    value = _mode_child_comparison()
    value.update(untracked_files=5, untracked_bytes=12345, git_objects=100, nonbase_objects=90)
    assert im.evaluate_use(value, _mode_child_policy())["passed"]
    assert not value["passed"] and value["holds_history_beyond_base"]
