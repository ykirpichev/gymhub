"""Bounded SWE-bench transport against a fake Docker engine; no real engine, task or candidate code.

The fake answers `docker` management calls and plays each `docker exec` with a small benign Python
program from this file, so drains, deadlines, kills and removal confirmation run for real. Attempts go
through `run_official` with a module shaped like the pinned run_evaluation. These tests show command
construction and failure handling only. Engine behaviour (tmpfs options, caps, egress, OOM) needs the
real-Docker CI job. The last test drives the actual pinned run_instance when GYMHUB_SWEBENCH_CHECKOUT
is set.
"""

import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import textwrap
import threading
import time
import types

import pytest

from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import swebench_transport as tr

IMAGE = "sha256:" + "f" * 64
IMAGE_NAME = "swebench/sweb.eval.x86_64.synthetic_1776_grading-1:latest"
INSTANCE = "synthetic__grading-1"
BASE = "a" * 40
CID = "c" * 64
EVAL = b"#!/bin/bash\nset -uxo pipefail\n: '>>>>> Start Test Output'\n"
PATCH = "--- a/m.py\n+++ b/m.py\n@@ -1 +1 @@\n-x = 1\n+x = 2\n"
EVAL_ARGV = ["/bin/bash", "/gymhub/eval.sh"]
OK = "pass"


def _tar(path, members):
    with tarfile.open(path, "w") as tar:
        for name, kind, data in members:
            info = tarfile.TarInfo(name)
            if kind == "dir":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif kind in ("sym", "hard"):
                info.type, info.linkname = (tarfile.SYMTYPE if kind == "sym" else tarfile.LNKTYPE), data
                tar.addfile(info)
            else:
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))


# docker cp of the env directory: everything under testbed/
ENV = [("testbed", "dir", None), ("testbed/bin", "dir", None), ("testbed/bin/python3.9", "file", b"elf"),
       ("testbed/bin/python3", "sym", "python3.9"), ("testbed/bin/python", "sym", "python3"),
       ("testbed/lib", "dir", None), ("testbed/lib/libpython.so", "sym", "../bin/python3.9")]
# the public source bundle: rooted directly at /testbed, with empty .git/refs directories
SOURCE = [(".git", "dir", None), (".git/HEAD", "file", BASE.encode()), (".git/index", "file", b"DIRC"),
          (".git/refs", "dir", None), (".git/refs/heads", "dir", None), ("sympy", "dir", None),
          ("sympy/m.py", "file", b"x = 1\n"), ("LICENSE", "file", b"BSD\n")]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@pytest.fixture
def inputs_dir(tmp_path):
    made = []

    def make(env=ENV, source=SOURCE, extra=None, writable=False):
        directory = tmp_path / f"inputs{len(made)}"
        directory.mkdir()
        _tar(directory / "env.tar", env)
        _tar(directory / "source.tar", source)
        if extra:
            (directory / extra).write_bytes(b"x")
        for child in directory.iterdir():
            child.chmod(0o644 if writable else 0o444)
        directory.chmod(0o555)
        made.append(directory)
        return directory
    yield make
    for directory in made:
        directory.chmod(0o755)


def _inputs(directory, profile=tr.Profile(), **kw):
    return tr.Inputs(directory, env_sha256=_sha(directory / "env.tar"), source_sha256=_sha(directory / "source.tar"),
                     profile=profile, **kw)


class FakeEngine:
    """Management calls answered here; every `docker exec` runs `program(op_argv)` as a local process."""

    def __init__(self, program, *, create="ok", removable=True, dies_after=None, oom=False, volumes=b"null",
                 pid=4242, on_stop=None):
        self.program, self.create, self.removable, self.dies_after = program, create, removable, dies_after
        self.oom, self.volumes, self.pid, self.on_stop = oom, volumes, pid, on_stop
        self.calls, self.execs, self.procs, self.removed = [], [], [], set()
        self.running = False

    def docker(self, *args, input=None, timeout=None):
        self.calls.append(args)
        assert timeout is not None and timeout <= 60
        done = lambda out=b"", code=0, err=b"": subprocess.CompletedProcess(args, code, out, err)  # noqa: E731
        if args[0] == "info":
            return done(json.dumps(["name=seccomp,profile=builtin"]).encode())
        if args[:2] == ("image", "inspect"):
            if args[3] == "{{json .Config.Volumes}}":
                return done(self.volumes + b"\n") if self.volumes is not None else done(code=1)
            assert args[3] == "{{.Id}}"
            return done(args[-1].encode() + b"\n")
        if args[0] == "create":
            if self.create == "timeout":
                raise subprocess.TimeoutExpired(args, timeout)
            return done(CID.encode() + b"\n")
        if args[0] == "start":
            self.running = True
            return done()
        if args[0] == "kill":
            self.running = False
            if self.on_stop is not None:
                self.on_stop()  # like the engine: the container's cgroup scope goes away
            for proc in self.procs:
                if proc.poll() is None:
                    proc.kill()
            return done()
        if args[0] == "rm":
            if self.removable:
                self.removed.add(args[-1])
                self.running = False
                if self.on_stop is not None:
                    self.on_stop()
            return done()
        if args[:2] == ("container", "inspect"):
            if args[-1] in self.removed:
                return done(code=1, err=b"Error: No such container: x")
            if args[3] == "{{json .State}}":
                return done(json.dumps({"Running": self.running, "StartedAt": "2026-12-10T00:00:00Z",
                                        "OOMKilled": self.oom, "Pid": self.pid if self.running else 0}).encode())
            return done(CID.encode())
        raise AssertionError(f"unexpected docker call {args}")

    def popen(self, real):
        def run(args, **kwargs):
            assert args[:2] == ["docker", "exec"], args
            rest = args[2:]
            interactive = rest[0] == "-i"
            rest = rest[1:] if interactive else rest
            assert rest[:2] == ["--user", "10001:10001"]
            rest = rest[2:]
            workdir = None
            if rest[0] == "--workdir":
                workdir, rest = rest[1], rest[2:]
            assert rest[:5] == [CID, "/bin/bash", "-c", tr.MERGE, "gymhub"]
            op_argv = rest[5:]
            self.execs.append({"argv": op_argv, "workdir": workdir, "stdin": interactive})
            if self.dies_after is not None and len(self.execs) > self.dies_after:
                self.running = False
            proc = real([sys.executable, "-I", "-c", textwrap.dedent(self.program(op_argv))], **kwargs)
            self.procs.append(proc)
            return proc
        return run


def benign(argv):
    if argv == EVAL_ARGV:
        return "import os\nos.write(1, b'out1\\n'); os.write(2, b'cli-noise\\n'); os.write(1, b'out2\\n')\n"
    if argv[:3] == ["/bin/bash", "-c", 'umask 022; set -C; cat > "$1"']:
        return "import sys\nsys.stdin.buffer.read()\n"
    return OK


def when(match, code, otherwise=benign):
    return lambda argv: code if match(argv) else otherwise(argv)


@pytest.fixture
def engine(monkeypatch, tmp_path, inputs_dir):
    real = subprocess.Popen

    def make(program=benign, *, profile=tr.Profile(), cancel=None, eval_script=EVAL, sampler=None, **kw):
        fake = FakeEngine(program, **kw)
        monkeypatch.setattr(nd, "_docker", fake.docker)
        monkeypatch.setattr(tr.subprocess, "Popen", fake.popen(real))
        journal, records = [], []
        stage = tr.AttemptStage(tmp_path, eval_script)
        if isinstance(sampler, SpySampler):
            sampler.fake = fake
        transport = tr.Transport(image_id=IMAGE, image_name=IMAGE_NAME, instance_id=INSTANCE, base_commit=BASE,
                                 inputs=_inputs(inputs_dir(), profile), stage=stage, profile=profile,
                                 journal=lambda e, n: journal.append(e), record=records.append, cancel=cancel,
                                 sampler=sampler)
        return fake, transport, journal, records
    yield make


def ops(fake):
    return [e["argv"] for e in fake.execs]


# --- a module shaped like the pinned run_evaluation ---------------------------------------------------------

def fake_run_evaluation(run_instance, **overrides):
    module = types.ModuleType("fake_run_evaluation")
    module.GIT_APPLY_CMDS = list(tr.GIT_APPLY_CMDS)
    module.CONTAINER_PATCH_FILE, module.CONTAINER_WORKDIR, module.CONTAINER_USER = "/tmp/patch.diff", "/testbed", "root"
    for name in tr.HOOKS:
        setattr(module, name, lambda *a, _name=name, **k: (_ for _ in ()).throw(AssertionError("original " + _name)))
    module.run_instance = lambda *a, **k: run_instance(module, *a, **k)
    for key, value in overrides.items():
        setattr(module, key, value)
    return module


SPEC = types.SimpleNamespace(instance_id=INSTANCE, image=IMAGE_NAME, image_assets={}, eval_script=EVAL.decode())


def upstream_shaped(workdir):
    """Mirrors pinned run_instance's transport calls, its apply check and its broad `except Exception`."""
    def run_instance(module, spec, pred, client, run_id, timeout=None, skip_patch=False):
        container = None
        try:
            container = module.create_container(spec, client, run_id, None)
            container.start()
            if not skip_patch:
                src = workdir / "patch.diff"
                src.write_text(pred["model_patch"])
                module.copy_to_container(container, src, tr.PurePosixPath("/tmp/patch.diff"))
                val = container.exec_run("git apply --verbose /tmp/patch.diff", workdir="/testbed", user="root")
                if val.exit_code != 0:
                    raise RuntimeError("apply failed")
                assert isinstance(val.output, bytes)
            container.exec_run("git -c core.fileMode=false diff", workdir="/testbed")
            eval_file = workdir / "eval.sh"
            eval_file.write_text(spec.eval_script)
            module.copy_to_container(container, eval_file, tr.PurePosixPath("/eval.sh"))
            output, timed_out, _ = module.exec_run_with_timeout(container, "/bin/bash /eval.sh", timeout)
            if timed_out:
                raise RuntimeError("timed out")
            container.exec_run("git -c core.fileMode=false diff", workdir="/testbed")
            return spec.instance_id, output
        except Exception:
            return None
        finally:
            module.cleanup_container(client, container, None)
    return fake_run_evaluation(run_instance)


def official(transport, tmp_path, patch=PATCH, *, skip_patch=False, timeout=30):
    return transport.run_official(upstream_shaped(tmp_path), SPEC, {"model_patch": patch}, "run1",
                                  timeout=timeout, skip_patch=skip_patch)


# --- profile, inputs and the create command ------------------------------------------------------------------

def test_the_container_is_hardened_and_mounts_only_the_two_read_only_stages(engine):
    fake, transport, journal, records = engine()
    argv = transport.argv()
    joined = " ".join(argv)
    for flag, value in (("--user", "10001:10001"), ("--network", "none"), ("--cap-drop", "ALL"),
                        ("--security-opt", "no-new-privileges"), ("--pull", "never"), ("--log-driver", "none"),
                        ("--memory", "6144m"), ("--memory-swap", "6144m"), ("--pids-limit", "512"),
                        ("--cpus", "2"), ("--workdir", "/testbed"), ("--env", "HOME=/tmp")):
        assert argv[argv.index(flag) + 1] == value, flag
    assert "--read-only" in argv
    tmpfs = [argv[i + 1] for i, a in enumerate(argv) if a == "--tmpfs"]
    assert tmpfs == ["/opt/miniconda3/envs/testbed:rw,exec,nosuid,nodev,size=1536m,uid=10001,gid=10001,mode=0755",
                     "/testbed:rw,exec,nosuid,nodev,size=256m,uid=10001,gid=10001,mode=0755",
                     "/tmp:rw,exec,nosuid,nodev,size=512m,mode=1777"]
    mounts = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount"]
    assert [m.split("target=")[1] for m in mounts] == ["/gymhub,readonly", "/gymhub-inputs,readonly"]
    for banned in ("docker.sock", "--privileged", "--cap-add", "-v", "--volume", "--network=host", "seccomp=unconfined"):
        assert banned not in argv and banned not in joined
    assert argv[-5:] == ["--entrypoint", "tail", IMAGE, "-f", "/dev/null"]


@pytest.mark.parametrize("kw", [{"cpus": "9"}, {"memory_mib": 2048, "env_tmpfs_mib": 1536, "tmp_tmpfs_mib": 512},
                                {"eval_wall_sec": 0}, {"eval_wall_sec": 3601}, {"exec_keep_bytes": 1},
                                {"pids": 10}, {"management_sec": 1}, {"eval_wall_sec": 1.5}])
def test_profiles_outside_their_bounds_are_refused(kw):
    with pytest.raises(ValueError):
        tr.Profile(**kw)


@pytest.mark.parametrize("field,value", [("image_id", "swebench/x:latest"), ("image_id", "sha256:abc"),
                                         ("base_commit", "a" * 39), ("base_commit", "HEAD"),
                                         ("instance_id", "../x"), ("image_name", "Bad Name")])
def test_bad_identities_are_refused(inputs_dir, tmp_path, field, value):
    kw = dict(image_id=IMAGE, image_name=IMAGE_NAME, instance_id=INSTANCE, base_commit=BASE,
              inputs=_inputs(inputs_dir()), stage=tr.AttemptStage(tmp_path, EVAL))
    kw[field] = value
    with pytest.raises(ValueError):
        tr.Transport(**kw)


def test_the_two_archive_layouts_are_distinct(inputs_dir):
    # env.tar from docker cp is under testbed/; source.tar is rooted at /testbed itself
    inputs = _inputs(inputs_dir())
    assert inputs.env_members == len(ENV) and inputs.source_members == len(SOURCE)
    rooted_env = [(n.removeprefix("testbed").lstrip("/") or "bin0", k, d) for n, k, d in ENV[1:]]
    with pytest.raises(ValueError):
        _inputs(inputs_dir(env=rooted_env))
    with pytest.raises(ValueError):
        _inputs(inputs_dir(source=[("testbed", "dir", None)] + [("testbed/" + n, k, d) for n, k, d in SOURCE]))


@pytest.mark.parametrize("source", [
    SOURCE + [("../outside", "file", b"x")],
    SOURCE + [("/etc/passwd", "file", b"x")],
    SOURCE + [("./sympy/n.py", "file", b"x")],
    SOURCE + [("sympy/link", "sym", "m.py")],
    SOURCE + [("sympy/hard", "hard", "sympy/m.py")],
    SOURCE + [("sympy/m.py", "file", b"again")],
    [m for m in SOURCE if m[0] != ".git/index"],
    [m for m in SOURCE if m[0] != ".git/HEAD"] + [(".git/HEAD", "dir", None)],
], ids=["dotdot", "absolute", "dot", "symlink", "hardlink", "duplicate", "no-index", "head-not-file"])
def test_unsafe_source_archives_are_refused(inputs_dir, source):
    with pytest.raises(ValueError):
        _inputs(inputs_dir(source=source))


@pytest.mark.parametrize("env", [
    ENV + [("opt/other", "file", b"x")],
    ENV + [("testbed/../escape", "file", b"x")],
    ENV + [("testbed/bin/abs", "sym", "/usr/bin/python3")],
    ENV + [("testbed/bin/up", "sym", "../../etc/passwd")],
    ENV + [("testbed/lib/evil", "sym", "")],
    ENV + [("testbed/bin/hard", "hard", "testbed/bin/python3.9")],
    # a member below a symlink, with the symlink declared AFTER the member
    ENV + [("testbed/pkgs/x.py", "file", b"x"), ("testbed/pkgs", "sym", "lib")],
    ENV + [("testbed/share", "sym", "lib"), ("testbed/share/y", "file", b"y")],
    # a target that passes through another symlink (lexically inside, really elsewhere)
    ENV + [("testbed/alias", "sym", "bin"), ("testbed/via", "sym", "alias/python3.9")],
    ENV + [("testbed/back", "sym", "lib/libpython.so/../x")],
    ENV + [("testbed/bin/python3.9", "file", b"again")],
    [("testbed", "file", b"x")] + ENV[1:],
], ids=["outside", "dotdot", "absolute-target", "escaping-target", "empty-target", "hardlink",
        "later-ancestor", "earlier-ancestor", "through-link", "dotdot-after-link", "duplicate", "root-not-dir"])
def test_unsafe_env_archives_are_refused(inputs_dir, env):
    with pytest.raises(ValueError):
        _inputs(inputs_dir(env=env))


def test_safe_env_links_are_accepted(inputs_dir):
    env = ENV + [("testbed/bin/top", "sym", ".."), ("testbed/bin/chain", "sym", "python"),
                 ("testbed/lib/up", "sym", "../bin/./python3.9")]
    assert _inputs(inputs_dir(env=env)).env_members == len(env)


@pytest.mark.parametrize("change", [{"extra": "private.parquet"}, {"writable": True}])
def test_the_inputs_directory_holds_exactly_two_read_only_archives(inputs_dir, change):
    with pytest.raises(ValueError):
        _inputs(inputs_dir(**change))


def test_inputs_refuse_a_wrong_digest_and_too_many_members(inputs_dir):
    directory = inputs_dir()
    with pytest.raises(ValueError):
        tr.Inputs(directory, env_sha256="0" * 64, source_sha256=_sha(directory / "source.tar"), profile=tr.Profile())
    with pytest.raises(ValueError):
        _inputs(directory, max_env_members=2)


def test_a_replaced_archive_is_caught_before_create(engine, tmp_path):
    fake, transport, journal, records = engine()
    directory = transport.inputs.dir
    directory.chmod(0o755)
    (directory / "env.tar").unlink()
    _tar(directory / "env.tar", ENV)
    (directory / "env.tar").chmod(0o444)
    directory.chmod(0o555)
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "inputs" and not any(c[0] == "create" for c in fake.calls)
    assert journal == []


@pytest.mark.parametrize("volumes", [b'{"/data":{}}', None], ids=["declared", "unknown"])
def test_an_image_that_declares_volumes_is_refused_before_create(engine, tmp_path, volumes):
    fake, transport, journal, records = engine(volumes=volumes)
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "image_volumes"
    assert not any(c[0] == "create" for c in fake.calls) and journal == []


def test_the_attempt_stage_holds_exactly_the_eval_script(tmp_path):
    stage = tr.AttemptStage(tmp_path, EVAL)
    assert sorted(os.listdir(stage.dir)) == ["eval.sh"] and (stage.dir / "eval.sh").read_bytes() == EVAL
    stage.check()
    for bad in (b"", b"a\x00b", b"\xff", b"x" * (tr.MAX_EVAL_SCRIPT_BYTES + 1), "text"):
        with pytest.raises(ValueError):
            tr.AttemptStage(tmp_path, bad)
    stage.remove()
    with pytest.raises(tr.TransportFault):
        stage.check()


# --- attempts through the hooks -----------------------------------------------------------------------------

def test_an_attempt_stages_by_exit_code_then_applies_and_evaluates(engine, tmp_path):
    fake, transport, journal, records = engine()
    module = upstream_shaped(tmp_path)
    originals = {name: getattr(module, name) for name in tr.HOOKS}
    result = transport.run_official(module, SPEC, {"model_patch": PATCH}, "run1", timeout=30)
    # stdout only: the docker CLI's own stderr is never part of the candidate stream
    assert result == (INSTANCE, "out1\nout2\n")
    assert {name: getattr(module, name) for name in tr.HOOKS} == originals
    argvs = ops(fake)
    assert argvs[0] == ["tar", "-xf", "/gymhub-inputs/env.tar", "-C", "/opt/miniconda3/envs/testbed",
                        "--strip-components=1", "--no-same-owner"]
    assert argvs[1] == ["/bin/bash", "-c", tr.STAGE_SOURCE, "gymhub-stage", "/gymhub-inputs/source.tar"]
    assert fake.execs[1]["workdir"] == "/testbed"
    assert argvs[2][-1] == BASE and fake.execs[2]["workdir"] == "/testbed"
    assert "read-tree" in argvs[2][2]
    assert argvs[3][-1] == BASE
    assert "--ignored=matching" in argvs[4][2]
    assert argvs[5][-1] == "/tmp/patch.diff" and fake.execs[5]["stdin"]
    assert argvs[6] == ["git", "apply", "--verbose", "/tmp/patch.diff"] and fake.execs[6]["workdir"] == "/testbed"
    assert argvs[8] == EVAL_ARGV and fake.execs[8]["workdir"] is None
    assert [r["op"] for r in records] == list(tr.STAGE_OPS) + ["copy", "apply0", "diff", "eval_map", "eval", "diff"]
    assert journal == ["planned", "created", "removed"]
    summary = transport.summary()
    assert summary["container"] == "removed" and summary["staged"] and summary["eval_mapped"]
    assert summary["apply_exits"] == [0] and summary["eval_exit"] == 0 and summary["fault"] is None
    assert summary["eval_output_bytes"] == len("out1\nout2\n")
    assert "out1" not in json.dumps(summary)
    # The later Git diff must not replace the captured evaluation diagnostics.
    assert bytes(transport.eval_output.data) == b"out1\nout2\n"


def test_the_starter_applies_nothing_and_a_failed_apply_never_evaluates(engine, tmp_path):
    fake, transport, journal, records = engine()
    assert official(transport, tmp_path, "", skip_patch=True) == (INSTANCE, "out1\nout2\n")
    assert not any(a[:2] == ["git", "apply"] for a in ops(fake)) and not any(e["stdin"] for e in fake.execs)
    fake, transport, journal, records = engine(when(lambda a: a[:2] == ["git", "apply"], "raise SystemExit(1)"))
    assert official(transport, tmp_path) is None
    assert transport.summary()["apply_exits"] == [1] and EVAL_ARGV not in ops(fake) and journal[-1] == "removed"


def test_stage_status_comes_from_exit_codes_not_output(engine, tmp_path):
    # a staging step that prints a success-looking line but exits 1 is still a preparation fault
    fake, transport, journal, records = engine(when(lambda a: a[-1] == BASE and "rev-parse" in a[2],
                                                    "print('GYMHUB-STAGE ok'); raise SystemExit(1)"))
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "stage_head" and not transport.summary()["staged"]
    assert len(fake.execs) == 4 and journal == ["planned", "created", "removed"]


def test_an_eval_timeout_kills_the_whole_container(engine, tmp_path):
    fake, transport, journal, records = engine(when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)"))
    started = time.monotonic()
    assert official(transport, tmp_path, timeout=1) is None
    assert time.monotonic() - started < 20
    assert ("kill", CID) in fake.calls and journal[-1] == "removed"
    assert transport.summary()["limit"] == "wall_timeout" and transport.summary()["eval_timed_out"]


def test_output_overflow_kills_the_container_and_ends_the_attempt(engine, tmp_path):
    flood = "import os\nwhile True:\n    os.write(1, b'x' * 65536)\n"
    fake, transport, journal, records = engine(when(lambda a: a == EVAL_ARGV, flood),
                                               profile=tr.Profile(eval_keep_bytes=4096))
    assert official(transport, tmp_path) is None
    assert transport.summary()["limit"] == "output_limit" and ("kill", CID) in fake.calls
    assert transport.summary()["eval_output_bytes"] <= 4096 and journal[-1] == "removed"
    # nothing ran after the kill
    assert ops(fake)[-1] == EVAL_ARGV


def test_cancellation_kills_the_container_without_an_outcome(engine, tmp_path):
    cancel = threading.Event()
    fake, transport, journal, records = engine(when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)"),
                                               cancel=cancel)
    threading.Timer(0.5, cancel.set).start()
    assert official(transport, tmp_path) is None
    assert transport.summary()["limit"] == "cancelled" and ("kill", CID) in fake.calls and journal[-1] == "removed"


def test_stdin_and_the_output_of_other_execs_are_bounded(engine, tmp_path):
    fake, transport, journal, records = engine()
    assert official(transport, tmp_path, "x" * (tr.sb.MAX_PATCH_BYTES + 1)) is None
    assert transport.summary()["fault"] == "refused" and not any(e["stdin"] for e in fake.execs)
    fake, transport, journal, records = engine(when(lambda a: a[:2] == ["git", "apply"],
                                                    "import os\nos.write(1, b'y' * 9000)\n"),
                                               profile=tr.Profile(exec_keep_bytes=4096))
    assert official(transport, tmp_path) is None
    assert transport.summary()["limit"] == "output_limit" and journal[-1] == "removed"


def test_a_container_that_dies_under_an_exec_is_an_engine_fault(engine, tmp_path):
    fake, transport, journal, records = engine(dies_after=4)
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "engine" and journal[-1] == "removed"


def test_an_allowance_that_no_longer_fits_is_refused_not_shortened(engine):
    fake, transport, journal, records = engine()
    transport._open()
    transport._start()
    transport._deadline = time.monotonic() + 5
    with pytest.raises(tr.TransportFault):
        transport._eval(None)
    assert transport.summary()["fault"] == "budget" and EVAL_ARGV not in ops(fake)
    transport._ensure_closed()
    assert journal[-1] == "removed"


@pytest.mark.parametrize("kw", [{"create": "timeout"}, {"removable": False}])
def test_cleanup_uncertainty_overrides_every_result_even_when_upstream_swallows_it(engine, tmp_path, kw):
    fake, transport, journal, records = engine(**kw)
    with pytest.raises(nd.CleanupUncertain):
        official(transport, tmp_path)
    assert journal[-1] == "uncertain" and transport.summary()["container"] == "uncertain"
    if kw.get("create") == "timeout":
        assert journal == ["planned", "uncertain"]


def test_one_transport_is_one_container(engine, tmp_path):
    fake, transport, journal, records = engine()
    assert official(transport, tmp_path) is not None
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "refused" and sum(c[0] == "create" for c in fake.calls) == 1


@pytest.mark.parametrize("call", ["exec", "copy", "eval_bytes", "eval_cmd", "spec", "assets", "client", "attr"])
def test_unexpected_harness_requests_fail_closed_even_when_upstream_swallows_them(engine, tmp_path, call):
    fake, transport, journal, records = engine()

    def run_instance(module, spec, pred, client, run_id, timeout=None, skip_patch=False):
        container = None
        try:
            if call == "spec":
                spec = types.SimpleNamespace(**{**vars(spec), "image": "other/image:latest"})
            if call == "assets":
                spec = types.SimpleNamespace(**{**vars(spec), "image_assets": {"patch": [{"path": "x.png"}]}})
            if call == "client":
                client = object()
            container = module.create_container(spec, client, run_id, None)
            container.start()
            src = tmp_path / "eval.sh"
            src.write_bytes(EVAL + (b"# changed\n" if call == "eval_bytes" else b""))
            if call == "exec":
                container.exec_run("mkdir -p /image_assets", user="root")
            if call == "copy":
                module.copy_to_container(container, src, tr.PurePosixPath("/image_assets/x"))
            if call == "attr":
                container.put_archive("/", b"")
            module.copy_to_container(container, src, tr.PurePosixPath("/eval.sh"))
            cmd = "/bin/bash /eval.sh; id" if call == "eval_cmd" else "/bin/bash /eval.sh"
            module.exec_run_with_timeout(container, cmd, 30)
            return "graded"
        except Exception:
            return None
        finally:
            module.cleanup_container(client, container, None)

    module = fake_run_evaluation(run_instance)
    assert transport.run_official(module, SPEC, {"model_patch": ""}, "run1", timeout=30, skip_patch=True) is None
    assert transport.summary()["fault"] == "refused" and EVAL_ARGV not in ops(fake)
    assert transport.summary()["container"] in ("removed", "not_created")


def test_eval_without_the_verified_mapping_is_refused(engine, tmp_path):
    fake, transport, journal, records = engine()

    def run_instance(module, spec, pred, client, run_id, timeout=None, skip_patch=False):
        container = module.create_container(spec, client, run_id, None)
        try:
            container.start()
            return module.exec_run_with_timeout(container, "/bin/bash /eval.sh", 30)
        except Exception:
            return None
        finally:
            module.cleanup_container(client, container, None)

    assert transport.run_official(fake_run_evaluation(run_instance), SPEC, {}, "run1", timeout=30) is None
    assert transport.summary()["fault"] == "refused" and EVAL_ARGV not in ops(fake)


def test_a_module_whose_pinned_interface_differs_is_refused(engine):
    fake, transport, journal, records = engine()
    for override in ({"GIT_APPLY_CMDS": ["git apply"]}, {"CONTAINER_USER": "nobody"},
                     {"CONTAINER_PATCH_FILE": "/patch.diff"}, {"cleanup_container": None}):
        module = fake_run_evaluation(lambda *a, **k: None, **override)
        with pytest.raises(tr.TransportRefused):
            transport.run_official(module, SPEC, {}, "run1", timeout=30)
    assert fake.calls == []


def test_the_client_stub_refuses_every_use():
    with pytest.raises(tr.TransportRefused):
        tr.RefusingClient().images.pull("x")


def test_the_transport_runs_nothing_on_the_host_but_docker():
    # Every subprocess the transport starts is a `docker` CLI call (FakeEngine.popen asserts `docker exec`;
    # management calls go through native_docker._docker). It imports no upstream or task module itself.
    source = Path(tr.__file__).read_text()
    assert "import swebench" not in source.replace("from . import swebench as sb", "")
    for banned in ("os.system", "shell=True", "importlib", "runpy", "subprocess.run("):
        assert banned not in source


# --- host measurement hooks --------------------------------------------------------------------------------

class SpySampler:
    """Records each sampler call with the number of engine calls made before it, to check ordering."""

    def __init__(self):
        self.fake, self.events = None, []

    def _note(self, *event):
        self.events.append((*event, len(self.fake.calls)))

    def attach(self, container_id, pid):
        self._note("attach", container_id, pid)

    def sample(self, point):
        self._note("sample", point)

    def release(self):
        self._note("release")

    def skip(self, point=None):
        self._note("skip", point)

    def result(self):
        return {"status": "spy"}

    def points(self):
        return [e[1] for e in self.events if e[0] == "sample"]


class BrokenSampler:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise RuntimeError("probe broke")
        return fail


def _first_call(fake, prefix):
    return next(i for i, call in enumerate(fake.calls) if call[:len(prefix)] == prefix)


def test_samples_follow_start_every_exec_and_precede_removal(engine, tmp_path):
    spy = SpySampler()
    fake, transport, journal, records = engine(sampler=spy)
    assert official(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    assert spy.events[0][:3] == ("attach", CID, 4242)  # the host PID from the trusted State document
    assert spy.points() == ["start", *tr.STAGE_OPS, "copy", "apply0", "diff", "eval", "diff", "before_close"]
    final = next(e for e in spy.events if e[:2] == ("sample", "before_close"))
    assert final[-1] <= _first_call(fake, ("rm",)) and spy.events[-1][0] == "release"
    assert transport.measurements() == {"cgroup": {"status": "spy"}, "eval_wall_ms": transport.eval_wall_ms}
    assert type(transport.eval_wall_ms) is int and transport.eval_wall_ms >= 0
    assert "cgroup" not in transport.summary() and "eval_wall_ms" not in transport.summary()


LIMITS = {
    "wall_timeout": ({"program": when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)")}, {"timeout": 1}),
    "output_limit": ({"program": when(lambda a: a == EVAL_ARGV, "import os\nwhile True:\n    os.write(1, b'x' * 65536)\n"),
                      "profile": tr.Profile(eval_keep_bytes=4096)}, {}),
    "cancelled": ({"program": when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)")}, {}),
}


@pytest.mark.parametrize("limit", sorted(LIMITS))
def test_a_limit_samples_before_the_kill_and_never_after(engine, tmp_path, limit):
    spy = SpySampler()
    make, run = LIMITS[limit]
    cancel = threading.Event() if limit == "cancelled" else None
    fake, transport, journal, records = engine(make["program"], sampler=spy, cancel=cancel,
                                               **{k: v for k, v in make.items() if k != "program"})
    if cancel is not None:
        threading.Timer(0.5, cancel.set).start()
    assert official(transport, tmp_path, **run) is None
    assert transport.summary()["limit"] == limit and journal[-1] == "removed"
    points = spy.points()
    assert points[-1] == "before_kill" and "before_close" not in points and "eval" not in points
    before_kill = next(e for e in spy.events if e[:2] == ("sample", "before_kill"))
    assert before_kill[-1] <= _first_call(fake, ("kill", CID)) and spy.events[-1][0] == "release"
    assert type(transport.measurements()["eval_wall_ms"]) is int


def _scope(tmp_path):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    proc, root = tmp_path / "host-proc", tmp_path / "host-cgroup"
    (proc / "4242").mkdir(parents=True)
    (proc / "4242" / "cgroup").write_bytes(f"0::/system.slice/docker-{CID}.scope\n".encode())
    scope = root / "system.slice" / f"docker-{CID}.scope"
    scope.mkdir(parents=True)
    files = {"memory.peak": b"5000000\n", "pids.current": b"3\n", "pids.peak": b"9\n",
             "memory.events": b"low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\n",
             "memory.stat": b"anon 100\nfile 200\nshmem 300\n", "cpu.stat": b"usage_usec 42\n"}
    for name, data in files.items():
        (scope / name).write_bytes(data)

    def stop():
        for child in scope.iterdir():
            child.unlink()
    return probes.CgroupSampler(proc_root=proc, cgroup_root=root), stop


@pytest.mark.parametrize("limit", [None, "wall_timeout"])
def test_a_real_sampler_captures_the_scope_before_it_disappears(engine, tmp_path, limit):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    sampler, stop = _scope(tmp_path)
    program = benign if limit is None else when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)")
    fake, transport, journal, records = engine(program, sampler=sampler, on_stop=stop)
    official(transport, tmp_path, timeout=30 if limit is None else 1)
    assert transport.summary()["limit"] == limit
    result = transport.measurements()["cgroup"]
    probes.validate_result(result)
    assert result["status"] == "complete" and result["captured_before_stop"] and result["failed_samples"] == 0
    assert result["memory_peak_bytes"] == 5000000 and result["pids_peak_source"] == "kernel"
    assert result["cpu_nr_throttled"] is None  # optional cpu.stat keys stay null, never zero
    assert sampler._fd is None  # released


def test_an_unavailable_measurement_changes_nothing_about_the_attempt(engine, tmp_path):
    from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    outcomes = []
    for sampler in (None, BrokenSampler(), probes.CgroupSampler(proc_root=tmp_path / "none",
                                                                cgroup_root=tmp_path / "none")):
        fake, transport, journal, records = engine(sampler=sampler)
        result = official(transport, tmp_path)
        summary = transport.summary()
        outcomes.append((result, summary, ci.classify(summary, None, INSTANCE), [r["op"] for r in records],
                         journal, ops(fake)))
        if isinstance(sampler, probes.CgroupSampler):
            measured = transport.measurements()["cgroup"]
            assert (measured["status"], measured["reason"]) == ("unavailable", "proc_unreadable")
            assert measured["memory_peak_bytes"] is None
        if isinstance(sampler, BrokenSampler):
            assert transport.measurements()["cgroup"] is None
    assert outcomes[0] == outcomes[1] == outcomes[2]
    assert outcomes[0][1]["fault"] is None and outcomes[0][1]["container"] == "removed"


def test_no_pid_from_the_engine_leaves_the_sampler_unattached(engine, tmp_path):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    sampler, stop = _scope(tmp_path)
    fake, transport, journal, records = engine(sampler=sampler, pid=None, on_stop=stop)
    assert official(transport, tmp_path) is not None
    assert transport.measurements()["cgroup"]["reason"] == "no_pid"


def test_a_broken_sampler_cannot_mask_cleanup_uncertainty(engine, tmp_path):
    fake, transport, journal, records = engine(sampler=BrokenSampler(), removable=False)
    with pytest.raises(nd.CleanupUncertain):
        official(transport, tmp_path)
    assert journal[-1] == "uncertain"


def test_past_the_deadline_the_final_sample_is_skipped_but_release_and_cleanup_happen(engine, tmp_path,
                                                                                         monkeypatch):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    sampler, stop = _scope(tmp_path)
    fake, transport, journal, records = engine(sampler=sampler, on_stop=stop)
    transport._open()
    transport._start()
    reads = []
    real = probes.read_sample
    monkeypatch.setattr(probes, "read_sample", lambda fd: reads.append(fd) or real(fd))
    transport._deadline = time.monotonic() - 1  # the attempt's absolute deadline has passed
    before = transport.summary()
    transport._ensure_closed()
    assert reads == []  # no kernel read was spent on telemetry
    assert journal[-1] == "removed" and transport.summary()["container"] == "removed"
    assert sampler._fd is None  # released
    result = transport.measurements()["cgroup"]
    probes.validate_result(result)
    assert (result["status"], result["reason"], result["skipped_samples"]) == ("partial", "deadline", 1)
    assert result["captured_before_stop"] is False
    after = transport.summary()
    assert {k: v for k, v in after.items() if k != "container"} == {k: v for k, v in before.items() if k != "container"}


def test_past_the_deadline_the_attach_is_skipped_and_nothing_is_read(engine, tmp_path, monkeypatch):
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    spy = SpySampler()
    fake, transport, journal, records = engine(sampler=spy)
    transport._open()
    transport._deadline = time.monotonic() - 1
    with pytest.raises(tr.TransportFault):
        transport._start()  # the first staging exec no longer fits: a budget fault, as before
    transport._ensure_closed()
    kinds = [e[0] for e in spy.events]
    assert "attach" not in kinds and "sample" not in kinds and kinds[-1] == "release"
    assert transport.summary()["fault"] == "budget" and journal[-1] == "removed"
    sampler, stop = _scope(tmp_path / "real")
    fake, transport, journal, records = engine(sampler=sampler, on_stop=stop)
    transport._open()
    transport._deadline = time.monotonic() - 1
    with pytest.raises(tr.TransportFault):
        transport._start()
    transport._ensure_closed()
    result = transport.measurements()["cgroup"]
    probes.validate_result(result)
    assert (result["status"], result["reason"]) == ("unavailable", "deadline")


# --- the actual pinned run_instance under the hooks (dedicated CI job) -----------------------------------------

def test_the_actual_pinned_run_instance_runs_through_the_hooks(engine, tmp_path, monkeypatch):
    configured = os.environ.get("GYMHUB_SWEBENCH_CHECKOUT")
    if not configured:
        if os.environ.get("GYMHUB_SWEBENCH_TESTS") == "required":
            pytest.fail("the required pinned SWE-bench checkout is missing")
        pytest.skip("pinned SWE-bench checkout is exercised by the dedicated CI job")
    run_evaluation = importlib.import_module("swebench.harness.run_evaluation")
    constants = importlib.import_module("swebench.harness.constants")
    swe_types = importlib.import_module("swebench.types")
    assert Path(run_evaluation.__file__).resolve().is_relative_to(Path(configured).resolve() / "swebench")
    f2p, p2p = "test_synthetic.py::test_repaired", "test_synthetic.py::test_preserved"
    spec = swe_types.TestSpec(instance_id=INSTANCE, image=IMAGE_NAME, eval_script_list=["pytest -rA"],
                              repo="synthetic/grading", version="synthetic", FAIL_TO_PASS=[f2p], PASS_TO_PASS=[p2p],
                              log_parser="parse_log_pytest", eval_type="pass_and_fail", image_assets={})
    log = (f"{constants.START_TEST_OUTPUT}\nPASSED {f2p}\nPASSED {p2p}\n{constants.END_TEST_OUTPUT}\n"
           f"{constants.TEST_EXIT_CODE}: 0\n")
    fake, transport, journal, records = engine(when(lambda a: a == EVAL_ARGV, f"import os\nos.write(1, {log.encode()!r})\n"),
                                               eval_script=spec.eval_script.encode())
    monkeypatch.chdir(tmp_path)
    pred = {"instance_id": INSTANCE, "model_name_or_path": "gymhub", "model_patch": PATCH}
    result = transport.run_official(run_evaluation, spec, pred, "gymhub-ctl-1", timeout=60)
    assert result is not None and result[1][INSTANCE]["resolved"] is True
    assert [r["op"] for r in records][5:] == ["copy", "apply0", "diff", "eval_map", "eval", "diff"]
    assert journal == ["planned", "created", "removed"] and transport.summary()["fault"] is None


def test_source_mount_guard_failure_stops_before_source_or_candidate_use(engine, tmp_path):
    fake, transport, journal, records = engine(when(
        lambda a: len(a) > 2 and a[2] == tr.STAGE_SOURCE, "raise SystemExit(1)"))
    assert official(transport, tmp_path) is None
    assert transport.summary()["fault"] == "stage_source"
    assert not transport.summary()["staged"]
    assert len(fake.execs) == 2 and EVAL_ARGV not in ops(fake)
    assert journal == ["planned", "created", "removed"]


@pytest.mark.parametrize("filesystem,entries,find_exit,allowed", [
    ("tmpfs", "", 0, True),
    ("ext2/ext3", "", 0, False),
    ("tmpfs", "./hidden-image-object", 0, False),
    ("tmpfs", "", 1, False),
])
def test_source_guard_requires_empty_tmpfs_before_extraction(tmp_path, filesystem, entries, find_exit, allowed):
    # Exercise the actual shell guard with invented command shims, never a task or Docker.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, script in {
        "stat": f"#!/bin/sh\nprintf '%s\\n' '{filesystem}'\n",
        "find": f"#!/bin/sh\nprintf '%s' '{entries}'\nexit {find_exit}\n",
        "tar": "#!/bin/sh\nprintf extracted > marker\n",
    }.items():
        path = bin_dir / name
        path.write_text(script)
        path.chmod(0o755)
    result = subprocess.run(["/bin/bash", "-c", tr.STAGE_SOURCE, "gymhub-stage", "invented.tar"],
                            cwd=tmp_path, env={"PATH": str(bin_dir)}, capture_output=True, timeout=5)
    assert (result.returncode == 0) is allowed
    assert (tmp_path / "marker").exists() is allowed
