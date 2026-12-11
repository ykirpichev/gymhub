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
        self.state_unknown = False  # the engine cannot say (State inspect fails)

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
                if self.state_unknown:
                    return done(code=1, err=b"Error response from daemon")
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

    def make(program=benign, *, profile=tr.Profile(), cancel=None, eval_script=EVAL, sampler=None,
             post_eval_request=None, **kw):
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
                                 sampler=sampler, post_eval_request=post_eval_request)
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
    assert "import swebench" not in source.replace("from . import swebench as sb", "").replace(
        "from . import swebench_post_eval as pe", "")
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
    delayed = False
    def program(argv):
        nonlocal delayed
        if cancel is not None:
            if argv == EVAL_ARGV:
                cancel.set()  # the eval exec has been entered, so eval wall telemetry must exist
            elif not delayed:
                # Reproduce staging slower than the old 0.5-second timer. Cancellation before
                # eval correctly has no eval telemetry; this test specifically targets eval.
                time.sleep(0.6)
                delayed = True
        return make["program"](argv)
    fake, transport, journal, records = engine(program, sampler=spy, cancel=cancel,
                                               **{k: v for k, v in make.items() if k != "program"})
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


# --- the optional post-evaluation probe -------------------------------------------------------------------
# The probe exec is played by an invented program that checks its stdin and prints a fixed line; the
# real PROGRAM is exercised against invented fixtures in test_benchmark_swebench_post_eval.py.

from gymhub.envtasks.benchmarks import swebench_post_eval as pe  # noqa: E402

PE_REQUEST = pe.encode_request([("sympy/m.py", "1" * 40)])
CAPS = pe.caps_from_profile(tr.Profile())
MODEL = "gymhub/ctl"
REPORT = {INSTANCE: {"patch_is_None": False, "patch_exists": True, "patch_successfully_applied": True,
                     "resolved": True, "infra_failure": False}}


def is_probe(argv):
    return argv == pe.argv()


def probe_line(request=PE_REQUEST):
    n = request.count
    mounts = " ".join(f"{CAPS[m] * 256} {CAPS[m] * 256 - 7} 4096" for m in pe.MOUNT_NAMES)
    return f"{pe.OUTPUT_MAGIC} found testbed {n} {n} 0 0 0 not_applicable - - - - - {mounts}\n"


def probe_code(request=PE_REQUEST):
    """Prints the fixed line only if stdin is exactly the request."""
    return (f"import os, sys\ndata = sys.stdin.buffer.read()\n"
            f"os.write(1, {probe_line(request).encode()!r} if data == {request.payload!r} else b'other\\n')\n")


def probing(code=None, request=PE_REQUEST, seen=None, otherwise=benign):
    def program(argv):
        if is_probe(argv):
            if seen is not None:
                seen.append(argv)
            return probe_code(request) if code is None else (code() if callable(code) else code)
        return otherwise(argv)
    return program


def report_path(root, run_id="run1"):
    return root / "logs" / "run_evaluation" / run_id / MODEL.replace("/", "__") / INSTANCE / "report.json"


def reporting(workdir, report="valid", post_diff=True, cleanup=True):
    """upstream_shaped plus the pinned report write (path, early return for an existing report)."""
    def run_instance(module, spec, pred, client, run_id, timeout=None, skip_patch=False):
        model = pred.get("model_name_or_path", "None").replace("/", "__")
        log_dir = module.RUN_EVALUATION_LOG_DIR / run_id / model / spec.instance_id
        path = log_dir / module.LOG_REPORT
        if path.exists():
            return spec.instance_id, "cached"
        container = None
        try:
            container = module.create_container(spec, client, run_id, None)
            container.start()
            if not skip_patch:
                src = workdir / "patch.diff"
                src.write_text(pred["model_patch"])
                module.copy_to_container(container, src, tr.PurePosixPath("/tmp/patch.diff"))
                if container.exec_run("git apply --verbose /tmp/patch.diff", workdir="/testbed", user="root").exit_code:
                    raise RuntimeError("apply failed")
            container.exec_run("git -c core.fileMode=false diff", workdir="/testbed")
            eval_file = workdir / "eval.sh"
            eval_file.write_text(spec.eval_script)
            module.copy_to_container(container, eval_file, tr.PurePosixPath("/eval.sh"))
            output, timed_out, _ = module.exec_run_with_timeout(container, "/bin/bash /eval.sh", timeout)
            if timed_out:
                raise RuntimeError("timed out")
            if post_diff:
                container.exec_run("git -c core.fileMode=false diff", workdir="/testbed")
            write_report(log_dir, path, report)
            return spec.instance_id, output
        except Exception:
            return None
        finally:
            if cleanup:
                module.cleanup_container(client, container, None)
    return fake_run_evaluation(run_instance, RUN_EVALUATION_LOG_DIR=Path("logs/run_evaluation"),
                               LOG_REPORT="report.json")


def write_report(log_dir, path, kind):
    valid = json.dumps(REPORT).encode()
    elsewhere = log_dir.parent.parent / "elsewhere"
    if kind == "ancestor_symlink":
        elsewhere.mkdir(parents=True, exist_ok=True)
        log_dir.parent.mkdir(parents=True, exist_ok=True)
        log_dir.symlink_to(elsewhere)
    else:
        log_dir.mkdir(parents=True, exist_ok=True)
    if kind is None:
        return
    if kind in ("valid", "ancestor_symlink"):
        path.write_bytes(valid)
    elif kind == "malformed":
        path.write_bytes(b'{"' + INSTANCE.encode() + b'": ')
    elif kind == "wrong_instance":
        path.write_bytes(json.dumps({"other__repo-1": REPORT[INSTANCE]}).encode())
    elif kind == "duplicate":
        path.write_bytes(b"{" + (json.dumps(INSTANCE).encode() + b": {}, ") + valid[1:])
    elif kind == "oversized":
        path.write_bytes(valid + b" " * tr.sb.MAX_REPORT_BYTES)
    elif kind == "symlink":
        (log_dir / "real.json").write_bytes(valid)
        path.symlink_to(log_dir / "real.json")
    elif kind == "hardlink":
        path.write_bytes(valid)
        os.link(path, log_dir / "second.json")
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "directory":
        path.mkdir()
    else:
        raise AssertionError(kind)


def run_probed(transport, tmp_path, *, report="valid", post_diff=True, cleanup=True, patch=PATCH, timeout=30,
               run_id="run1"):
    module = reporting(tmp_path, report, post_diff, cleanup)
    return transport.run_official(module, SPEC, {"model_patch": patch, "model_name_or_path": MODEL}, run_id,
                                  timeout=timeout)


def after_post_diff(transport, action):
    """Run `action` right after the post-eval diff is recorded (before the report and cleanup)."""
    original, seen = transport._record_cb, []

    def record(entry):
        original(entry)
        seen.append(entry["op"])
        if entry["op"] == "diff" and "eval" in seen:
            action()
    transport._record_cb = record


def candidate_view(transport, records, journal):
    return transport.summary(), [dict(r) for r in records], list(journal)


def test_without_a_request_the_attempt_is_identical(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    views = []
    for request in (None, PE_REQUEST):
        spy = SpySampler()
        fake, transport, journal, records = engine(probing(), sampler=spy, post_eval_request=request)
        result = run_probed(transport, tmp_path, run_id=f"run-{request is None}")
        views.append((result, *candidate_view(transport, records, journal), spy.points(),
                      [a for a in ops(fake) if not is_probe(a)]))
        if request is None:
            assert transport.post_eval() is None and not any(is_probe(a) for a in ops(fake))
            assert transport._report is None and not transport._frozen
        else:
            assert transport.post_eval()["status"] == "complete"
            assert [a for a in ops(fake) if is_probe(a)] == [pe.argv()]
    assert views[0] == views[1]
    # and the request-less attempt is the original lifecycle: before_close then release, then rm
    assert views[0][4][-1] == "before_close"


def test_the_probe_runs_once_after_the_report_with_the_request_on_stdin(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    spy, at_probe = SpySampler(), []

    def code():
        at_probe.append((report_path(tmp_path).is_file(), list(spy.events)))
        return probe_code()
    fake, transport, journal, records = engine(probing(code), sampler=spy, post_eval_request=PE_REQUEST)
    assert run_probed(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    result = transport.post_eval()
    pe.validate_published(result, CAPS)
    assert result["status"] == "complete" and result["changed_files"] == 1 and pe.compatible(result, CAPS)
    probe = [e for e in fake.execs if is_probe(e["argv"])]
    assert len(probe) == 1 and probe[0]["workdir"] == "/" and probe[0]["stdin"]
    assert probe[0]["argv"] == ["/opt/miniconda3/envs/testbed/bin/python", "-c", pe.PROGRAM]
    assert "-I" not in probe[0]["argv"] and "-S" not in probe[0]["argv"]
    assert fake.execs[-1]["argv"] == pe.argv()  # nothing ran after it
    (report_existed, events_then), = at_probe
    assert report_existed
    # the candidate's measurements were final before the probe started; nothing was sampled after it
    assert [e[0] for e in events_then][-2:] == ["sample", "release"] and events_then[-2][1] == "before_close"
    assert spy.events == events_then
    summary = transport.summary()
    assert summary["fault"] is None and summary["limit"] is None and summary["execs"] == 5
    assert [r["op"] for r in records][-3:] == ["eval_map", "eval", "diff"]
    assert journal == ["planned", "created", "removed"]
    assert "post_eval" not in summary and "post_eval" not in transport.measurements()
    # a second cleanup call (upstream or a caller) never probes again
    transport.cleanup_container(None, transport.proxy, None)
    assert len([e for e in fake.execs if is_probe(e["argv"])]) == 1 and journal[-1] == "removed"


def _set_running_false(fake):
    fake.running = False


SKIPS = {
    "eval_timeout": ("limit", {"program": when(lambda a: a == EVAL_ARGV, "import time\ntime.sleep(60)")},
                     {"timeout": 1}),
    "eval_overflow": ("limit", {"program": when(lambda a: a == EVAL_ARGV,
                                                "import os\nwhile True:\n    os.write(1, b'x' * 65536)\n"),
                                "profile": tr.Profile(eval_keep_bytes=4096)}, {}),
    "stage_fault": ("fault", {"program": when(lambda a: len(a) > 2 and "rev-parse" in a[2], "raise SystemExit(1)")},
                    {}),
    "dies": ("fault", {"dies_after": 8}, {}),
    "apply_failure": ("no_eval", {"program": when(lambda a: a[:2] == ["git", "apply"], "raise SystemExit(1)")}, {}),
    "no_post_diff": ("no_post_diff", {}, {"post_diff": False}),
    "report_missing": ("report_missing", {}, {"report": None}),
    "report_malformed": ("report_invalid", {}, {"report": "malformed"}),
    "report_wrong_instance": ("report_invalid", {}, {"report": "wrong_instance"}),
    "report_duplicate_key": ("report_invalid", {}, {"report": "duplicate"}),
    "report_oversized": ("report_invalid", {}, {"report": "oversized"}),
    "report_symlink": ("report_invalid", {}, {"report": "symlink"}),
    "report_ancestor_symlink": ("report_invalid", {}, {"report": "ancestor_symlink"}),
    "report_hardlink": ("report_invalid", {}, {"report": "hardlink"}),
    "report_fifo": ("report_invalid", {}, {"report": "fifo"}),
    "report_directory": ("report_invalid", {}, {"report": "directory"}),
}


@pytest.mark.parametrize("case", sorted(SKIPS))
def test_a_failed_precondition_skips_the_probe_and_changes_nothing(engine, tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    reason, make, run = SKIPS[case]
    views = []
    for request in (None, PE_REQUEST):
        spy = SpySampler()
        program = probing(otherwise=make.get("program", benign))
        fake, transport, journal, records = engine(program, sampler=spy, post_eval_request=request,
                                                   **{k: v for k, v in make.items() if k != "program"})
        started = time.monotonic()
        result = run_probed(transport, tmp_path, run_id=f"run-{request is None}", **run)
        assert time.monotonic() - started < 30
        views.append((result, *candidate_view(transport, records, journal), spy.points(), ops(fake)))
    assert views[0] == views[1]
    value = transport.post_eval()
    assert (value["status"], value["reason"]) == ("skipped", reason)
    assert all(value[k] is None for k in pe.KEYS[6:]) and not pe.compatible(value, CAPS)
    assert not transport._frozen and transport._observer is None


def _run_with(engine, tmp_path, monkeypatch, action=None, **kw):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST, **kw)
    if action is not None:
        after_post_diff(transport, lambda: action(fake, transport))
    result = run_probed(transport, tmp_path)
    return fake, transport, journal, records, result


@pytest.mark.parametrize("case,reason", [("cancelled", "cancelled"), ("not_running", "not_running"),
                                         ("state_unknown", "state_unknown"), ("cwd", "report_unbound")])
def test_late_conditions_skip_the_probe(engine, tmp_path, monkeypatch, case, reason):
    cancel = threading.Event()
    other = tmp_path / "elsewhere-cwd"
    other.mkdir()
    actions = {"cancelled": lambda fake, t: cancel.set(),
               "not_running": lambda fake, t: _set_running_false(fake),
               "state_unknown": lambda fake, t: setattr(fake, "state_unknown", True),
               "cwd": lambda fake, t: os.chdir(other)}
    spy = SpySampler()
    fake, transport, journal, records, result = _run_with(engine, tmp_path, monkeypatch, actions[case],
                                                          cancel=cancel, sampler=spy)
    value = transport.post_eval()
    assert (value["status"], value["reason"]) == ("skipped", reason)
    assert not any(is_probe(a) for a in ops(fake)) and not transport._frozen
    assert journal[-1] == "removed" and transport.summary()["fault"] is None
    if case == "state_unknown":
        # unknown is never frozen as "not OOM-killed": _close asks again, exactly as without a request
        assert transport.summary()["oom_killed"] is False
        assert sum(c[:4] == ("container", "inspect", "--format", "{{json .State}}") for c in fake.calls) >= 2


@pytest.mark.parametrize("case", ["no_budget", "expired"])
def test_no_budget_skips_before_any_probe_specific_read_and_freezes_nothing(engine, tmp_path, monkeypatch, case):
    """An early deadline skip spends nothing: no report read, no extra inspect, no extra sample; _close
    runs exactly as without a request (its usual final sample, or a skip past the deadline)."""
    monkeypatch.chdir(tmp_path)
    if case == "no_budget":
        monkeypatch.setattr(tr, "POST_EVAL_WALL_SEC", 10 ** 7)
    views = []
    for request in (None, PE_REQUEST):
        spy = SpySampler()
        fake, transport, journal, records = engine(probing(), sampler=spy, post_eval_request=request)
        reads = []
        transport._read_report = lambda: reads.append(1) or "report_invalid"
        if case == "expired":
            after_post_diff(transport, lambda: setattr(transport, "_deadline", time.monotonic() - 1))
        result = run_probed(transport, tmp_path, run_id=f"run-{request is None}")
        assert reads == [] and not transport._frozen and transport._observer is None
        # every engine call but create (its argv names this attempt's own container and stage dirs)
        views.append((result, *candidate_view(transport, records, journal), [c for c in fake.calls if c[0] != "create"],
                      [e[:2] for e in spy.events]))
    assert views[0] == views[1]
    assert (transport.post_eval()["status"], transport.post_eval()["reason"]) == ("skipped", "deadline")
    from gymhub.envtasks.benchmarks import swebench_execution_ci as ci
    assert ci.classify(views[0][1], None, INSTANCE) == ci.classify(views[1][1], None, INSTANCE)
    final, release = views[1][-1][-2:]
    assert final == (("sample" if case == "no_budget" else "skip"), "before_close") and release[0] == "release"


@pytest.mark.parametrize("state", [
    {"Running": True, "StartedAt": "2026-12-10T00:00:00Z"},                       # no OOMKilled
    {"Running": True, "StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": None},
    {"Running": True, "StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": 0},
    {"Running": True, "StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": "false"},
    {"Running": 1, "StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": False},
    {"StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": False},                     # no Running
    {"Running": True, "StartedAt": "", "OOMKilled": False},
    {"Running": True, "StartedAt": "yesterday", "OOMKilled": False},
    {"Running": True, "StartedAt": 20261210, "OOMKilled": False},
    {"Running": True, "OOMKilled": False},                                        # no StartedAt
], ids=["no-oom", "oom-null", "oom-int", "oom-str", "running-int", "no-running", "started-empty",
        "started-word", "started-int", "no-started"])
def test_a_malformed_state_is_unknown_and_freezes_nothing(engine, tmp_path, monkeypatch, state):
    monkeypatch.chdir(tmp_path)
    spy = SpySampler()
    fake, transport, journal, records = engine(probing(), sampler=spy, post_eval_request=PE_REQUEST)
    real = fake.docker

    def docker(*args, **kw):
        if fake.malformed and args[:4] == ("container", "inspect", "--format", "{{json .State}}"):
            fake.calls.append(args)
            answered.append(args)
            return subprocess.CompletedProcess(args, 0, json.dumps(state).encode(), b"")
        return real(*args, **kw)
    fake.malformed, answered = False, []
    monkeypatch.setattr(nd, "_docker", docker)
    after_post_diff(transport, lambda: setattr(fake, "malformed", True))
    assert run_probed(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    assert (transport.post_eval()["status"], transport.post_eval()["reason"]) == ("skipped", "state_unknown")
    assert not transport._frozen and not any(is_probe(a) for a in ops(fake))
    # the baseline fallback: _close samples, releases and asks the engine for OOM itself, as before
    assert spy.points()[-1] == "before_close" and journal[-1] == "removed"
    assert len(answered) == 2  # the probe's one State read, then _close's own OOM query (unchanged)
    assert transport.summary()["oom_killed"] is False and transport.summary()["fault"] is None


def test_no_cleanup_hook_and_the_fallback_close_never_probe(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST)
    assert run_probed(transport, tmp_path, cleanup=False) == (INSTANCE, "out1\nout2\n")
    value = transport.post_eval()
    assert (value["status"], value["reason"]) == ("skipped", "no_cleanup_hook")
    assert not any(is_probe(a) for a in ops(fake)) and journal[-1] == "removed"


@pytest.mark.parametrize("setup", ["file", "symlink", "unsafe_run_id", "no_constants", "spec"])
def test_the_report_path_is_bound_before_the_call(engine, tmp_path, monkeypatch, setup):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST)
    path = report_path(tmp_path)
    path.parent.mkdir(parents=True)
    module, run_id, spec = reporting(tmp_path), "run1", SPEC
    if setup == "file":
        path.write_bytes(json.dumps(REPORT).encode())
    elif setup == "symlink":
        path.symlink_to(tmp_path / "missing-target")
    elif setup == "unsafe_run_id":
        run_id = ".."
    elif setup == "no_constants":
        module = upstream_shaped(tmp_path)
    else:
        spec = types.SimpleNamespace(**{**vars(SPEC), "instance_id": "other__repo-1"})
    with pytest.raises(tr.TransportRefused):
        transport.run_official(module, spec, {"model_patch": PATCH, "model_name_or_path": MODEL}, run_id, timeout=30)
    assert fake.calls == [] and fake.execs == [] and journal == []


SLEEP = "import time\ntime.sleep(60)\n"


@pytest.mark.parametrize("case", ["timeout", "overflow", "cancelled"])
def test_a_probe_limit_kills_the_container_but_not_the_candidate_result(engine, tmp_path, monkeypatch, case):
    monkeypatch.setattr(tr, "POST_EVAL_WALL_SEC", 1)
    monkeypatch.chdir(tmp_path)
    cancel = threading.Event()
    code = {"timeout": SLEEP, "overflow": "import os\nos.write(1, b'z' * 9000)\nimport time\ntime.sleep(60)\n",
            "cancelled": lambda: threading.Timer(0.3, cancel.set).start() or SLEEP}[case]
    views = []
    for request in (None, PE_REQUEST):
        sampler, stop = _scope(tmp_path / f"scope-{request is None}")
        fake, transport, journal, records = engine(probing(code), post_eval_request=request, cancel=cancel,
                                                   sampler=sampler, on_stop=stop)
        started = time.monotonic()
        result = run_probed(transport, tmp_path, run_id=f"run-{request is None}")
        assert time.monotonic() - started < 20
        views.append((result, transport.summary(), [dict(r) for r in records], list(journal)))
    assert views[0] == views[1]
    value = transport.post_eval()
    expected = {"timeout": "limit_wall", "overflow": "limit_output", "cancelled": "cancelled"}[case]
    assert (value["status"], value["reason"]) == ("unavailable", expected)
    assert ("kill", CID) in fake.calls and journal == ["planned", "created", "removed"]
    summary = transport.summary()
    assert summary["limit"] is None and summary["fault"] is None and summary["oom_killed"] is False
    # the measurement gate covers the candidate through its report, and the probe kill cannot fail it
    from gymhub.envtasks.benchmarks import swebench_probes as probes
    measured = transport.measurements()["cgroup"]
    probes.validate_result(measured)
    assert measured["status"] == "complete" and measured["failed_samples"] == 0 and sampler._fd is None


class _FailingDrain(nd._Drain):
    armed = False

    def run(self):
        super().run()
        if _FailingDrain.armed:
            self.read_failed = True


@pytest.mark.parametrize("case,expected", [
    ("engine", ("unavailable", "engine")), ("read_failure", ("unavailable", "output_stream")),
    ("missing_interpreter", ("unavailable", "interpreter_missing")), ("exit", ("unavailable", "program_error")),
    ("garbage", ("unavailable", "malformed")), ("silent", ("unavailable", "no_output")),
    ("startup_noise", ("unavailable", "malformed")),
])
def test_probe_failures_are_closed_reasons_and_never_candidate_faults(engine, tmp_path, monkeypatch, case, expected):
    monkeypatch.setattr(nd, "_Drain", _FailingDrain)
    monkeypatch.setattr(_FailingDrain, "armed", False)

    def code():
        if case == "engine":
            raise OSError("docker could not be started")
        if case == "read_failure":
            _FailingDrain.armed = True
            return probe_code()
        return {"missing_interpreter": "raise SystemExit(127)", "exit": "raise SystemExit(3)",
                "garbage": "print('/testbed/sympy/m.py ' + 'f' * 40)", "silent": "pass",
                "startup_noise": "import os\nos.write(1, b'Warning: sitecustomize\\n')\n" + probe_code()}[case]
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(code), post_eval_request=PE_REQUEST)
    assert run_probed(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    value = transport.post_eval()
    assert (value["status"], value["reason"]) == expected
    assert all(value[k] is None for k in pe.KEYS[6:])
    summary = transport.summary()
    assert summary["fault"] is None and summary["limit"] is None and journal[-1] == "removed"
    assert "testbed/sympy" not in json.dumps(value)


def test_a_probe_that_never_reads_its_stdin_is_killed_and_its_writer_settles(engine, tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "POST_EVAL_WALL_SEC", 1)
    big = pe.encode_request([(f"sympy/{i:03d}" + "p" * 4000, "2" * 40) for i in range(100)])
    assert len(big.payload) > 256 * 1024  # far beyond any pipe buffer
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(SLEEP, request=big), post_eval_request=big)
    assert run_probed(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    assert (transport.post_eval()["status"], transport.post_eval()["reason"]) == ("unavailable", "limit_wall")
    assert not transport._observer.writer.is_alive() and journal[-1] == "removed"


def test_removal_failure_overrides_a_successful_probe(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST, removable=False)
    with pytest.raises(nd.CleanupUncertain):
        run_probed(transport, tmp_path)
    assert journal[-1] == "uncertain" and transport.post_eval()["status"] == "complete"


@pytest.mark.parametrize("before,during", [(False, True), (True, False), (True, True)])
def test_the_candidate_oom_snapshot_is_taken_before_the_probe(engine, tmp_path, monkeypatch, before, during):
    monkeypatch.chdir(tmp_path)
    holder = {}

    def code():
        fake = holder["fake"]
        holder["calls"] = len(fake.calls)
        if during:
            fake.oom = True  # the probe itself is OOM-killed
        return probe_code()
    fake, transport, journal, records = engine(probing(code), post_eval_request=PE_REQUEST, oom=before)
    holder["fake"] = fake
    run_probed(transport, tmp_path)
    assert transport.summary()["oom_killed"] is before
    state_queries = [c for c in fake.calls[holder["calls"]:] if c[:4] == ("container", "inspect", "--format",
                                                                           "{{json .State}}")]
    assert state_queries == []  # _close never asked the engine again after the probe
    assert transport.post_eval()["status"] == "complete" and journal[-1] == "removed"


# --- the actual pinned run_instance with the probe (dedicated CI job) ------------------------------------------

def _pinned(engine, tmp_path, monkeypatch, request, **kw):
    configured = os.environ.get("GYMHUB_SWEBENCH_CHECKOUT")
    if not configured:
        if os.environ.get("GYMHUB_SWEBENCH_TESTS") == "required":
            pytest.fail("the required pinned SWE-bench checkout is missing")
        pytest.skip("pinned SWE-bench checkout is exercised by the dedicated CI job")
    run_evaluation = importlib.import_module("swebench.harness.run_evaluation")
    constants = importlib.import_module("swebench.harness.constants")
    swe_types = importlib.import_module("swebench.types")
    assert Path(run_evaluation.__file__).resolve().is_relative_to(Path(configured).resolve() / "swebench")
    assert run_evaluation.RUN_EVALUATION_LOG_DIR == Path(*tr.REPORT_LOG_DIR) and run_evaluation.LOG_REPORT == tr.REPORT_NAME
    f2p, p2p = "test_synthetic.py::test_repaired", "test_synthetic.py::test_preserved"
    spec = swe_types.TestSpec(instance_id=INSTANCE, image=IMAGE_NAME, eval_script_list=["pytest -rA"],
                              repo="synthetic/grading", version="synthetic", FAIL_TO_PASS=[f2p], PASS_TO_PASS=[p2p],
                              log_parser="parse_log_pytest", eval_type="pass_and_fail", image_assets={})
    log = (f"{constants.START_TEST_OUTPUT}\nPASSED {f2p}\nPASSED {p2p}\n{constants.END_TEST_OUTPUT}\n"
           f"{constants.TEST_EXIT_CODE}: 0\n")
    seen = []
    program = probing(seen=seen, otherwise=when(lambda a: a == EVAL_ARGV, f"import os\nos.write(1, {log.encode()!r})\n"))
    fake, transport, journal, records = engine(program, eval_script=spec.eval_script.encode(),
                                               post_eval_request=request, **kw)
    monkeypatch.chdir(tmp_path)
    pred = {"instance_id": INSTANCE, "model_name_or_path": MODEL, "model_patch": PATCH}
    result = transport.run_official(run_evaluation, spec, pred, "gymhub-ctl-1", timeout=60)
    return run_evaluation, fake, transport, journal, records, result, seen


def test_the_actual_pinned_run_instance_probes_after_its_report(engine, tmp_path, monkeypatch):
    views = []
    for request in (None, PE_REQUEST):
        root = tmp_path / str(request is None)
        root.mkdir()
        _, fake, transport, journal, records, result, seen = _pinned(engine, root, monkeypatch, request)
        assert result is not None and result[1][INSTANCE]["resolved"] is True
        assert report_path(root, "gymhub-ctl-1").is_file()
        views.append((transport.summary(), [r["op"] for r in records], journal))
        assert len(seen) == (0 if request is None else 1)
    assert views[0] == views[1]
    assert views[1][1][5:] == ["copy", "apply0", "diff", "eval_map", "eval", "diff"]
    value = transport.post_eval()
    assert value["status"] == "complete" and pe.compatible(value, CAPS)


def test_the_actual_pinned_run_instance_without_a_report_never_probes(engine, tmp_path, monkeypatch):
    configured = os.environ.get("GYMHUB_SWEBENCH_CHECKOUT")
    if configured:
        run_evaluation = importlib.import_module("swebench.harness.run_evaluation")

        def broken(**kwargs):
            raise RuntimeError("report generation failed")
        monkeypatch.setattr(run_evaluation, "get_eval_report", broken)
    _, fake, transport, journal, records, result, seen = _pinned(engine, tmp_path, monkeypatch, PE_REQUEST)
    assert result is None and seen == [] and not report_path(tmp_path, "gymhub-ctl-1").exists()
    value = transport.post_eval()
    assert (value["status"], value["reason"]) == ("skipped", "report_missing")
    summary = transport.summary()
    assert summary["fault"] is None and summary["limit"] is None and summary["eval_exit"] == 0
    assert journal == ["planned", "created", "removed"]


# --- cleanup bounds for the probe's own client, readers and stdin writer ---------------------------------------

class _ProbeThreads:
    """tr.threading stand-in: a probe stdin writer whose start() fails; everything else is real."""

    Event = threading.Event

    class Thread(threading.Thread):
        def start(self):
            if self._args and self._args[-1] == PE_REQUEST.payload:
                raise RuntimeError("can't start new thread")
            super().start()


def test_a_writer_that_cannot_start_still_ends_in_confirmed_removal(engine, tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "threading", _ProbeThreads)
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(SLEEP), post_eval_request=PE_REQUEST)
    assert run_probed(transport, tmp_path) == (INSTANCE, "out1\nout2\n")
    assert (transport.post_eval()["status"], transport.post_eval()["reason"]) == ("unavailable", "engine")
    assert transport._settle(transport._observer) is True  # never raises; an unstarted writer is nothing to join
    assert ("kill", CID) in fake.calls and ("rm", "-f", CID) in fake.calls
    assert journal == ["planned", "created", "removed"] and transport.summary()["fault"] is None


def test_a_settle_that_raises_still_attempts_removal_and_ends_uncertain(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST)

    def broken(self, run):
        raise RuntimeError("cannot join thread before it is started")
    monkeypatch.setattr(nd._Lifecycle, "_settle", broken)
    with pytest.raises(nd.CleanupUncertain):
        run_probed(transport, tmp_path)
    assert ("rm", "-f", CID) in fake.calls and journal[-1] == "uncertain"


class _AliveClient:
    """A docker exec client that never reports exit and cannot be reaped (the real child is killed)."""

    def __init__(self, proc):
        self._proc = proc

    def __getattr__(self, name):
        return getattr(self._proc, name)

    def poll(self):
        return None

    def wait(self, timeout=None):
        raise subprocess.TimeoutExpired("docker", timeout)

    def kill(self):
        self._proc.kill()


class _StuckDrain(nd._Drain):
    armed = False
    release = None

    def run(self):
        if _StuckDrain.armed:
            _StuckDrain.release.wait(30)  # a reader that does not finish within the bound
        super().run()


@pytest.mark.parametrize("stuck", ["client", "reader", "writer"])
def test_an_unsettled_probe_client_reader_or_writer_makes_cleanup_uncertain(engine, tmp_path, monkeypatch, stuck):
    monkeypatch.setattr(nd, "DOCKER_TIMEOUT", 0.5)
    monkeypatch.setattr(tr, "POST_EVAL_WALL_SEC", 1)
    release = threading.Event()
    monkeypatch.setattr(_StuckDrain, "release", release)
    monkeypatch.setattr(_StuckDrain, "armed", False)
    monkeypatch.setattr(nd, "_Drain", _StuckDrain)
    real_feed = tr.Transport._feed

    def feed(stream, data):
        if stuck == "writer" and data == PE_REQUEST.payload:
            release.wait(30)
        real_feed(stream, data)
    monkeypatch.setattr(tr.Transport, "_feed", staticmethod(feed))
    monkeypatch.chdir(tmp_path)

    def code():
        if stuck == "reader":
            _StuckDrain.armed = True
        return probe_code()
    fake, transport, journal, records = engine(probing(code), post_eval_request=PE_REQUEST)
    if stuck == "client":
        popen = tr.subprocess.Popen

        def wrapped(args, **kw):
            proc = popen(args, **kw)
            return _AliveClient(proc) if args[-len(pe.argv()):] == pe.argv() else proc
        monkeypatch.setattr(tr.subprocess, "Popen", wrapped)
    try:
        started = time.monotonic()
        with pytest.raises(nd.CleanupUncertain):
            run_probed(transport, tmp_path)
        assert time.monotonic() - started < 20
        assert journal[-1] == "uncertain" and transport.summary()["container"] == "uncertain"
        assert ("rm", "-f", CID) in fake.calls  # removal was still attempted
        assert transport.post_eval()["status"] == "unavailable"
        summary = transport.summary()
        assert summary["fault"] is None and summary["limit"] is None
    finally:
        release.set()


def test_deadline_expiring_during_report_read_skips_probe_inspect(engine, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(), post_eval_request=PE_REQUEST)
    read_report, inspect = transport._read_report, transport._inspect
    expired, inspected = [], []
    def slow_report():
        result = read_report()
        transport._deadline = time.monotonic() - 1
        expired.append(True)
        return result
    def checked_inspect(container):
        if expired:
            inspected.append(transport._post_eval is not None)
        return inspect(container)
    monkeypatch.setattr(transport, "_read_report", slow_report)
    monkeypatch.setattr(transport, "_inspect", checked_inspect)
    run_probed(transport, tmp_path)
    assert transport.post_eval()["reason"] == "deadline"
    assert not transport._frozen and transport._observer is None
    assert inspected == [True]  # only original _close's OOM read after the skip was recorded
    assert not any(is_probe(a) for a in ops(fake))
    assert journal[-1] == "removed"


@pytest.mark.parametrize("stream", ["out", "err"])
def test_reader_start_failure_closes_unused_probe_stdin(engine, tmp_path, monkeypatch, stream):
    monkeypatch.chdir(tmp_path)
    fake, transport, journal, records = engine(probing(SLEEP), post_eval_request=PE_REQUEST)
    start = nd._Drain.start
    def fail_probe_reader(reader):
        observer = transport._observer
        if observer is not None and reader is getattr(observer, stream):
            raise RuntimeError("can't start new reader")
        return start(reader)
    monkeypatch.setattr(nd._Drain, "start", fail_probe_reader)
    run_probed(transport, tmp_path)
    assert transport._observer.writer is None
    assert transport._observer.proc.stdin.closed
    assert transport.post_eval()["reason"] == "engine"
    assert transport.summary()["fault"] is None and transport.summary()["limit"] is None
    assert journal[-1] == "removed" and ("rm", "-f", CID) in fake.calls
