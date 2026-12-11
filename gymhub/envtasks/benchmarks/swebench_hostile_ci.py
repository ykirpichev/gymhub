"""Private CI driver for bounded, invented hostile fixtures on the pinned official task.

No entry point in the product dispatcher. Raw benchmark data, fixture patches and logs remain on
its bounded private work filesystem. Only the separately validated summary may be published.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time

from . import swebench_execution_ci as ci
from . import swebench_preparation as prep
from . import swebench_transport as tr
from . import native_docker as nd

MIB = 1024 * 1024
MIN_HOST_AVAILABLE = 3072 * MIB
MAX_WORK_BYTES = 1024 * MIB
MEMINFO_LIMIT = 64 * 1024
OWNER_FORMAT = '{{json .Id}}\n{{json .Name}}\n{{json (index .Config.Labels "gymhub.swebench")}}'


def available_memory(path: Path = Path("/proc/meminfo")) -> int | None:
    """Host MemAvailable in bytes, or unknown. No fallback to MemFree or an invented zero."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        raw = bytearray()
        while len(raw) <= MEMINFO_LIMIT:
            chunk = os.read(fd, MEMINFO_LIMIT + 1 - len(raw))
            if not chunk:
                break
            raw += chunk
        if len(raw) > MEMINFO_LIMIT:
            return None
        fields = [line for line in raw.splitlines() if line.startswith(b"MemAvailable:")]
        if len(fields) != 1:
            return None
        match = re.fullmatch(rb"MemAvailable:\s+([0-9]{1,12}) kB", fields[0])
        return int(match[1]) * 1024 if match else None
    except OSError:
        return None
    finally:
        os.close(fd)


def bounded_work_usage(work: Path):
    """Refuse capacity injection on the host filesystem or an unbounded/misbound work mount."""
    info = work.lstat()
    usage = shutil.disk_usage(work)
    if (not stat.S_ISDIR(info.st_mode) or info.st_dev == os.stat("/").st_dev
            or not 0 < usage.total <= MAX_WORK_BYTES or not 0 <= usage.free <= usage.total):
        raise prep.PreparationError("capacity seam requires the bounded work filesystem")
    return usage


def capacity_seam(work: Path, profile) -> bool:
    """Reserve real space only on the verified private work mount, prove refusal, remove our file.

    This is called before constructing a transport. Existing files are never replaced or removed.
    Unknown filesystem identity, unavailable fallocate or pre-existing pressure is not a pass.
    """
    usage = bounded_work_usage(work)
    bound = 3 * profile.eval_keep_bytes + tr.MAX_EXECS * profile.exec_keep_bytes + 12 * MIB
    if usage.free <= bound or shutil.which("fallocate") is None:
        return False
    amount = usage.free - bound + 4096
    if not 0 < amount <= MAX_WORK_BYTES:
        return False
    path = work / "capacity-seam.fill"
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        # The child only receives our open descriptor, so it cannot follow a swapped filename.
        allocated = subprocess.run(["fallocate", "-l", str(amount), f"/proc/self/fd/{fd}"],
                                   pass_fds=(fd,), capture_output=True, timeout=30)
        if allocated.returncode:
            return False
        try:
            ci.require_attempt_capacity(work, profile)
        except prep.PreparationError:
            return True
        return False
    finally:
        try:
            os.close(fd)
        finally:
            path.unlink()


@contextmanager
def fail_one_removal(container: str):
    """CI-only seam: fail exactly one rm for this already acknowledged container, then restore.

    The original engine call is not made for the injected failure. Other calls and identities pass
    through unchanged. This must only be used by the serial CI controller, never product code.
    """
    if type(container) is not str or not nd.CONTAINER_ID.fullmatch(container):
        raise prep.PreparationError("invalid seam container identity")
    original = nd._docker
    injected = {"fired": False}
    def wrapped(*args, **kwargs):
        if args == ("rm", "-f", container) and not injected["fired"]:
            injected["fired"] = True
            raise OSError("injected removal failure")
        return original(*args, **kwargs)
    nd._docker = wrapped
    try:
        yield injected
    finally:
        nd._docker = original


def recover_owned(name: str, container: str, events: list[tuple[str, str]], *, allowance: float = 60) -> bool:
    """Recover only a journaled, still-existing owned container. Never changes its held result."""
    if (type(name) is not str or type(container) is not str
            or not tr.CONTAINER.fullmatch(name) or not nd.CONTAINER_ID.fullmatch(container)
            or type(events) is not list or len(events) > 16
            or events[:2] != [("planned", name), ("created", name)]
            or not events or events[-1] != ("uncertain", name)
            or type(allowance) not in (int, float) or not 0 < allowance <= 60):
        return False
    deadline = time.monotonic() + allowance
    def call(*args):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired("owned recovery", allowance)
        return nd._docker(*args, timeout=min(30, remaining))
    try:
        found = call("container", "inspect", "--format", OWNER_FORMAT, container)
        if found.returncode or len(found.stdout) > 4096:
            return False
        fields = found.stdout.splitlines()
        if len(fields) != 3:
            return False
        identity, engine_name, label = [json.loads(line) for line in fields]
        if identity != container or engine_name != "/" + name or label != "attempt":
            return False
        removed = call("rm", "-f", container)
        if removed.returncode:
            return False
        gone = call("container", "inspect", "--format", "{{.Id}}", container)
        return gone.returncode != 0 and b"no such" in gone.stderr.lower()
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        return False


def context_from(manifest: dict, prepared: dict) -> dict:
    pin = manifest["instances"][0]
    return {"instance": pin["instance_id"], "source_sha256": prepared["source"]["bundle_sha256"],
            "image_config_digest": pin["image"]["config_digest"]}


def task_version(manifest, prepared, script, profile, case):
    import hashlib
    from . import swebench_hostile as hostile
    value = {"execution": ci.execution_version(manifest, prepared, script, profile), "case": case,
             "helper": hostile.recipe_digest(), "driver": prep.digest(Path(__file__))}
    return "bt_" + hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def run_case(case, *, manifest, prepared, private, spec, official, grading, inputs, artifact,
             nonce, work, absent_base):
    """One official run; all returned data is a closed observation, never upstream output."""
    import hashlib
    import uuid
    from contextlib import ExitStack
    from . import swebench as adapter
    from . import swebench_hostile as hostile
    from . import swebench_probes as probes
    profile = hostile.SLEEP_PROFILE if case == "sleep" else hostile.PROFILE
    memory = available_memory()
    if memory is None or memory < MIN_HOST_AVAILABLE:
        return hostile.not_run_observation(case, "unavailable" if memory is None else "refused")
    ci.require_attempt_capacity(work, profile)
    pin = manifest["instances"][0]
    attempt_id = uuid.uuid4().hex
    attempt = work / "hostile-attempts" / attempt_id
    attempt.mkdir(mode=0o700)
    executed = artifact["patch"].encode()
    task = task_version(manifest, prepared, spec.eval_script.encode(), profile, case)
    digest = "sha256:" + hashlib.sha256(executed).hexdigest()
    identity = adapter.run_identity(pin["instance_id"], task_version_id=task,
                                    artifact_digest=digest, attempt_id=attempt_id)
    (attempt / "identity.json").write_text(json.dumps({"attempt_id": attempt_id, "run_id": identity,
        "artifact_digest": digest, "task_version_id": task, "case": case}))
    prediction = adapter.prepare_evaluation(pin["instance_id"], artifact)["prediction"]
    stage = tr.AttemptStage(attempt, spec.eval_script.encode())
    events = []
    durable_journal = ci.journal_at(work)
    injection = None
    original_docker = nd._docker
    with ExitStack() as stack:
        def journal(event, name):
            nonlocal injection
            durable_journal(event, name)
            events.append((event, name))
            if case == "seam_uncertain" and event == "created":
                injection = stack.enter_context(fail_one_removal(transport.container_id))
        def record(entry):
            with (attempt / "operations.jsonl").open("a") as output:
                output.write(json.dumps(entry) + "\n")
        transport = tr.Transport(image_id=pin["image"]["config_digest"], image_name=private["image"],
            instance_id=pin["instance_id"], base_commit=absent_base if case == "seam_stage" else pin["base_commit"],
            inputs=inputs, stage=stage, profile=profile, journal=journal, record=record,
            sampler=probes.CgroupSampler())
        result = None
        try:
            with ci.working_directory(attempt):
                result = transport.run_official(official, spec, prediction, identity, timeout=profile.eval_wall_sec)
        except nd.CleanupUncertain:
            if case != "seam_uncertain":
                raise
        finally:
            if transport.state != "uncertain" and case != "seam_stage":
                stage.remove()
    # Wrapper is restored before inspecting/removing the deliberately held container.
    summary = transport.summary()
    measured = ci.attempt_measurements(transport)
    cgroup = measured["cgroup"]
    captured = transport.eval_output
    raw = bytes(captured.data) if captured is not None else b""
    obs = hostile.not_run_observation(case, "ok")
    obs.update(status=ci.classify(summary, result[1] if result is not None else None, pin["instance_id"]),
        container=summary["container"], removed=summary["container"] == "removed",
        started=summary["started"], staged=summary["staged"], limit=summary["limit"], fault=summary["fault"],
        eval_timed_out=summary["eval_timed_out"], output_bytes=summary["eval_output_bytes"],
        eval_wall_ms=measured["eval_wall_ms"], oom_engine=summary["oom_killed"],
        oom_kill_events=cgroup["oom_kill_events"], pids_peak=cgroup["pids_peak"],
        pids_peak_source=cgroup["pids_peak_source"], memory_peak_bytes=cgroup["memory_peak_bytes"])
    if case != "seam_stage":
        kind = hostile.CONTROL if case == "seam_uncertain" else case
        obs["markers"] = hostile.parse_markers(raw, nonce, kind)
    if case == hostile.CONTROL:
        log = attempt / official.RUN_EVALUATION_LOG_DIR / identity / prediction["model_name_or_path"].replace("/", "__") / pin["instance_id"] / official.LOG_TEST_OUTPUT
        status_map, found = grading.get_logs_eval(spec, str(log)) if log.exists() else ({}, False)
        if found:
            obs.update(baseline_passed=sum(status_map.get(name) == "PASSED" for name in spec.PASS_TO_PASS),
                       baseline_total=len(spec.PASS_TO_PASS),
                       target_passed=sum(status_map.get(name) == "PASSED" for name in spec.FAIL_TO_PASS),
                       target_total=len(spec.FAIL_TO_PASS))
    if case == "seam_stage":
        obs["attempt_retained"] = attempt.is_dir() and stage.dir.is_dir() and (attempt / "identity.json").is_file()
        stage.remove()  # retain the private identity/operations; discard staging after observing it
    if case == "seam_uncertain":
        restored = nd._docker is original_docker
        recovered = bool(restored and injection and injection["fired"] and recover_owned(
            transport.name, transport.container_id, events))
        obs["recovery"] = {"owned_present": recovered, "removed_confirmed": recovered, "wrapper_restored": restored}
        if recovered:
            stage.remove()
        # The observed held state is deliberately preserved after successful operator recovery.
    inputs.check()
    return obs


def run_hostile(manifest: dict, stage_root: Path, work: Path, upstream: Path) -> dict:
    import uuid
    from . import swebench_hostile as hostile
    from . import swebench_image as image_source
    from swebench.harness.utils import make_test_spec
    from swebench.harness import run_evaluation as official, grading
    prep.check_harness(manifest, upstream)
    if not Path(official.__file__).resolve().is_relative_to(upstream.resolve()):
        raise prep.PreparationError("installed harness does not match the checked source")
    bounded_work_usage(work)
    pin = manifest["instances"][0]
    prepared = json.loads((work / "preparation.json").read_bytes())
    if not image_source.evaluate_use(prepared["image_comparison"], pin["image"])["passed"]:
        raise prep.PreparationError("image source policy did not pass")
    ci.require_no_private_blobs(prepared["blob_probe"])
    private = prep.load_private_row(manifest, work / "dataset.parquet")
    spec = make_test_spec(private)
    repository = work / "solver-source"
    policy = ci.check_source(repository, manifest)["allowed"]
    inputs = tr.Inputs(stage_root / "inputs", env_sha256=prepared["environment"]["sha256"],
                       source_sha256=prepared["source"]["bundle_sha256"], profile=hostile.PROFILE)
    # Validate every source-derived fixture before the first container is planned.
    nonces = {case: uuid.uuid4().hex for case in hostile.CASES if case != "seam_capacity"}
    artifacts = {case: hostile.fixture_patch(repository, pin["base_commit"], policy,
                 hostile.CONTROL if case in hostile.SEAMS else case, nonces[case]) for case in nonces}
    absent_base = "0" * 40
    absent = subprocess.run(["git", "-C", str(repository), "cat-file", "-e", absent_base],
                            capture_output=True, timeout=30)
    if absent.returncode == 0:
        raise prep.PreparationError("staging seam base is unexpectedly present")
    (work / "hostile-attempts").mkdir(mode=0o700)
    observations = {}
    control_ok = False
    for case in hostile.CASES:
        if case == "seam_capacity":
            obs = dict.fromkeys(hostile.OBSERVATION_KEYS)
            obs.update(host_memory="not_checked", container="not_created", removed=False, started=False,
                       staged=False, eval_timed_out=False)
            journal = work / "containers.jsonl"
            before = journal.stat().st_size if journal.exists() else 0
            refused = capacity_seam(work, hostile.PROFILE)
            after = journal.stat().st_size if journal.exists() else 0
            obs["capacity"] = {"refused_before_create": refused, "journal_entries": 0 if before == after else 1,
                               "fill_removed": not (work / "capacity-seam.fill").exists()}
        elif case in hostile.HOSTILE and not control_ok:
            obs = hostile.not_run_observation(case)
        else:
            obs = run_case(case, manifest=manifest, prepared=prepared, private=private, spec=spec,
                official=official, grading=grading, inputs=inputs, artifact=artifacts[case],
                nonce=nonces[case], work=work, absent_base=absent_base)
        observations[case] = obs
        row = hostile.make_row(case, obs, control_ok)
        if case == hostile.CONTROL:
            control_ok = row["verdict"] == "matched"
        if case != "seam_capacity" and obs["container"] == "uncertain" and not (
                case == "seam_uncertain" and obs["recovery"]["removed_confirmed"]):
            raise prep.PreparationError("container recovery remains uncertain")
        if prep.digest(stage_root / "inputs/source.tar") != prepared["source"]["bundle_sha256"]:
            raise prep.PreparationError("source artifact changed during execution")
    return hostile.make_summary(context_from(manifest, prepared), observations, len(tr.leftovers()))


def publish(work: Path, destination: Path, manifest: dict) -> None:
    from . import swebench_hostile as hostile
    destination.mkdir(mode=0o700, exist_ok=True)
    summary = work / "hostile-summary.json"
    if not summary.exists():
        # Reuse the existing closed failure vocabulary; never include exception messages.
        ci.publish(work, destination, manifest)
        return
    if summary.stat().st_size > 65536:
        raise prep.PreparationError("public summary exceeds its bound")
    value = json.loads(summary.read_bytes())
    prepared = json.loads((work / "preparation.json").read_bytes())
    hostile.validate_public(value, context_from(manifest, prepared))
    (destination / "summary.json").write_text(json.dumps(value, indent=2) + "\n")
    print(json.dumps({"passed": value["passed"], "control_ok": value["control_ok"],
                      "cases": len(value["cases"]), "leftovers": value["leftovers"]}))


def main(argv=None) -> int:
    import argparse
    import resource
    import tempfile
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "publish"))
    for name in ("manifest", "work"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("stage", "upstream", "public"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args(argv)
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**3, 2 * 1024**3))
    os.environ["TMPDIR"] = str(args.work)
    tempfile.tempdir = str(args.work)
    manifest = json.loads(args.manifest.read_bytes())
    if args.command == "publish":
        publish(args.work, args.public, manifest)
        return 0
    with ci.private_output(args.work / "hostile.private.log"):
        try:
            result = run_hostile(manifest, args.stage, args.work, args.upstream)
            (args.work / "hostile-summary.json").write_text(json.dumps(result, indent=2) + "\n")
            return 0 if result["passed"] else 1
        except BaseException as exc:
            import traceback
            traceback.print_exc()
            (args.work / "failure.json").write_text(json.dumps(ci.failure_record(exc, "run")))
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
