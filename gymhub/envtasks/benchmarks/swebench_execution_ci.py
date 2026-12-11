"""Opt-in CI experiment for one real official task; never a product dispatcher.

All verifier payloads and logs stay on the private bounded work filesystem.
Only the fixed-schema summary may be copied out by the workflow.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import hashlib
import importlib
import json
import os
from pathlib import Path
import resource
import re
import shutil
import subprocess
import tarfile
import tempfile
import uuid

from . import swebench as adapter
from . import swebench_source as source
from . import swebench_preparation as prep
from . import swebench_image as image_source
from . import swebench_probes as probes
from . import swebench_post_eval as post_eval


def extract_source(bundle: Path, destination: Path, expected: str) -> None:
    if prep.digest(bundle) != expected or bundle.stat().st_size > source.MAX_BUNDLE_BYTES:
        raise prep.PreparationError("source artifact integrity failure")
    destination.mkdir(mode=0o700)
    size = count = 0
    seen = set()
    try:
        with tarfile.open(bundle, "r|") as archive:
            for member in archive:
                count += 1
                name = member.name
                parts = name.split("/")
                if (not (member.isfile() or member.isdir()) or member.mode not in (0o644, 0o755) or name in seen
                        or any(part in ("", ".", "..") for part in parts) or "\\" in name
                        or not name.isprintable() or len(name.encode()) > 4095
                        or count > source.MAX_FILES + source.MAX_OBJECTS + 20
                        or not 0 <= member.size <= source.MAX_FILE_BYTES):
                    raise prep.PreparationError("unsupported source archive member")
                if parts[0] == ".git":
                    fixed_dirs = {".git", ".git/refs", ".git/refs/heads", ".git/refs/tags", ".git/objects", ".git/objects/info", ".git/objects/pack"}
                    allowed = ((member.isdir() and (name in fixed_dirs or re.fullmatch(r"\.git/objects/[0-9a-f]{2}", name)))
                               or (member.isfile() and (name in {".git/HEAD", ".git/shallow", ".git/index", ".git/config"}
                                   or re.fullmatch(r"\.git/objects/[0-9a-f]{2}/[0-9a-f]{38}", name))))
                    if not allowed:
                        raise prep.PreparationError("source Git metadata is not allowlisted")
                elif any(part.lower() == ".git" for part in parts):
                    raise prep.PreparationError("nested Git metadata is unsupported")
                seen.add(name)
                size += member.size
                if size > source.MAX_BUNDLE_BYTES:
                    raise prep.PreparationError("source expansion limit exceeded")
                target = destination / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if member.isdir():
                    target.mkdir(exist_ok=True)
                    target.chmod(0o755)
                    continue
                stream = archive.extractfile(member)
                with target.open("xb") as output:
                    shutil.copyfileobj(stream, output, 65536)
                target.chmod(member.mode)
                if name == ".git/config" and target.read_bytes() != source.GIT_CONFIG:
                    raise prep.PreparationError("source Git configuration mismatch")
    except BaseException:
        shutil.rmtree(destination)
        raise


def check_source(repository: Path, manifest: dict) -> dict:
    pin = manifest["instances"][0]
    base = pin["base_commit"]
    git = source._git
    if git(repository, "rev-parse", "HEAD").decode().strip() != base:
        raise prep.PreparationError("source HEAD mismatch")
    if (repository / ".git/shallow").read_bytes() != (base + "\n").encode():
        raise prep.PreparationError("source shallow boundary mismatch")
    tags = git(repository, "ls-files", "-v", "-z").split(b"\0")
    if any(record and not record.startswith(b"H ") for record in tags):
        raise prep.PreparationError("source index has hidden or unsupported entries")
    (repository / ".git/index").unlink()
    git(repository, "read-tree", base)
    inventory = set(git(repository, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").decode().splitlines())
    closure = set(git(repository, "rev-list", "--objects", "--no-object-names", base).decode().splitlines())
    if inventory != closure or git(repository, "status", "--porcelain", "--untracked-files=all"):
        raise prep.PreparationError("source is not pristine or has extra objects")
    entries = []
    total = 0
    for record in git(repository, "ls-tree", "-rlz", base).split(b"\0"):
        if not record:
            continue
        header, name = record.split(b"\t", 1)
        mode, kind, oid, size = header.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise prep.PreparationError("unsupported source mode")
        entries.append((source._path(name), mode, oid))
        total += int(size)
    if len(entries) != pin["source"]["regular_blobs"] or total != pin["source"]["bytes"]:
        raise prep.PreparationError("source inventory mismatch")
    allowed = source.allowed_paths(entries)
    policy = ("\n".join(allowed) + "\n").encode()
    if len(allowed) != pin["allowed_paths"]["count"] or hashlib.sha256(policy).hexdigest() != pin["allowed_paths"]["sha256"]:
        raise prep.PreparationError("source path policy mismatch")
    if prep.digest(repository / "LICENSE") != pin["license"]["sha256"]:
        raise prep.PreparationError("source license mismatch")
    return {"allowed": allowed, "objects": inventory}


def private_blob_probe(repository: Path, base: str, row: dict, work: Path) -> dict:
    """Compare changed postimages only, in a disposable private Git index."""
    bundle_objects = set(source._git(repository, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").decode().splitlines())
    base_blobs = set(source._git(repository, "ls-tree", "-r", "--format=%(objectname)", base).decode().splitlines())
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"}
    with tempfile.TemporaryDirectory(dir=work, prefix="private-probe-") as tmp:
        root = Path(tmp)
        (root / "template").mkdir()
        env["GIT_TEMPLATE_DIR"] = str(root / "template")
        def git(*args, data=None):
            result = subprocess.run(["git", *args], env=env, input=data, capture_output=True, timeout=15)
            if result.returncode or len(result.stdout) > 1024**2 or len(result.stderr) > 1024**2:
                raise prep.PreparationError("private blob probe failed")
            return result.stdout
        git("init", "--bare", "--quiet", str(root / "git"))
        (root / "git/objects/info/alternates").write_text(str(repository / ".git/objects") + "\n")
        env.update(GIT_DIR=str(root / "git"), GIT_INDEX_FILE=str(root / "index"))
        git("read-tree", base)
        for key in ("patch", "test_patch"):
            git("apply", "--cached", "--whitespace=nowarn", "-", data=row[key].encode())
        records = git("diff-index", "--cached", "--raw", "-z", "--no-abbrev", base).split(b"\0")
        changed = []
        for offset in range(0, len(records) - 1, 2):
            _, _, old, new, _ = records[offset].decode().lstrip(":").split()
            if old != new and new != "0" * 40:
                changed.append(new)
        nonbase = [oid for oid in changed if oid not in base_blobs]
        # Exact base closure is the primary proof. Postimages identical to a
        # public base object are reported separately, not mislabeled as leaks.
        return {"changed_postimages": len(changed), "already_public_postimages": len(changed)-len(nonbase),
                "private_postimages_in_bundle": sum(oid in bundle_objects for oid in nonbase)}


def post_eval_request(repository: Path, base: str, patch: bytes, paths: list[str], work: Path):
    """Private expected postimages for the exact executed CI patch, without mutating solver source.

    These six controlled candidates modify existing regular files. Deletions are not represented by
    this observation protocol and are refused here, not silently counted as verified. No test patch,
    path or object ID is added to public output. The disposable object store is removed before eval.
    """
    if (type(patch) is not bytes or len(patch) > adapter.MAX_PATCH_BYTES
            or type(paths) is not list or len(paths) > post_eval.MAX_PATHS
            or len(set(paths)) != len(paths)):
        raise prep.PreparationError("post-eval input exceeds its contract")
    if not patch:
        if paths:
            raise prep.PreparationError("post-eval input paths mismatch")
        return post_eval.encode_request([])
    objects = str(repository.resolve() / ".git/objects")
    if any(c in objects for c in "\n\r"):
        raise prep.PreparationError("post-eval source path unsupported")
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"}
    with tempfile.TemporaryDirectory(dir=work, prefix="post-eval-index-") as tmp:
        root = Path(tmp)
        (root / "template").mkdir()
        env["GIT_TEMPLATE_DIR"] = str(root / "template")
        def git(*args, data=None):
            try:
                result = subprocess.run(["git", *args], env=env, input=data, capture_output=True, timeout=15)
            except (OSError, subprocess.SubprocessError):
                raise prep.PreparationError("post-eval index preparation failed") from None
            if result.returncode or len(result.stdout) > 1024**2 or len(result.stderr) > 1024**2:
                raise prep.PreparationError("post-eval index preparation failed")
            return result.stdout
        git("init", "--bare", "--quiet", str(root / "git"))
        (root / "git/objects/info/alternates").write_text(objects + "\n")
        env.update(GIT_DIR=str(root / "git"), GIT_INDEX_FILE=str(root / "index"))
        git("read-tree", base)
        git("apply", "--cached", "--whitespace=nowarn", "-", data=patch)
        records = git("diff-index", "--cached", "--raw", "-z", "--no-abbrev", "--no-renames", base, "--").split(b"\0")
        entries = []
        try:
            if records[-1] != b"" or (len(records) - 1) % 2:
                raise ValueError
            for offset in range(0, len(records) - 1, 2):
                oldmode, mode, oldoid, oid, status = records[offset].decode("ascii").lstrip(":").split()
                path = source._path(records[offset + 1])
                if status != "M" or oldmode != mode or mode not in {"100644", "100755"}:
                    raise ValueError
                entries.append((path, oid))
            if sorted(path for path, _ in entries) != sorted(paths):
                raise ValueError
            return post_eval.encode_request(entries)
        except (ValueError, source.SourceError):
            raise prep.PreparationError("post-eval changed files unsupported") from None


def post_eval_gate(attempts: list, profile) -> bool:
    """Separate controlled compatibility gate; never changes candidate classification."""
    caps = post_eval.caps_from_profile(profile)
    return bool(len(attempts) == len(ATTEMPTS) and all(
        post_eval.compatible(row["post_eval"], caps) for row in attempts))


def journal_at(work: Path):
    path = work / "containers.jsonl"
    def journal(event, name):
        if event not in {"planned", "created", "removed", "uncertain"}:
            raise prep.PreparationError("unexpected lifecycle event")
        with path.open("a") as stream:
            stream.write(json.dumps({"event": event, "name": name}) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    return journal


def prepare_private(manifest: dict, stage: Path, work: Path, public: Path, upstream: Path) -> dict:
    prep.check_harness(manifest, upstream)
    info = json.loads((public / "source-info.json").read_bytes())
    bundle = public / "source.tar"
    repository = work / "solver-source"
    extract_source(bundle, repository, info["bundle_sha256"])
    check_source(repository, manifest)
    inputs = stage / "inputs"
    inputs.mkdir()
    shutil.copyfile(bundle, inputs / "source.tar")
    dataset = work / "dataset.parquet"
    prep.download_dataset(manifest, dataset)
    row = prep.load_private_row(manifest, dataset)
    from swebench.harness import utils
    if not Path(utils.__file__).resolve().is_relative_to(upstream.resolve() / "swebench"):
        raise prep.PreparationError("installed harness origin mismatch")
    spec = utils.make_test_spec(row)
    if len(spec.eval_script.encode()) > 1024**2:
        raise prep.PreparationError("official eval script exceeds its bound")
    probe = private_blob_probe(repository, manifest["instances"][0]["base_commit"], row, work)
    require_no_private_blobs(probe)
    # The image spool and sanitized Git scratch are removed before env.tar is created.
    image_comparison = image_source.compare_image(
        manifest["instances"][0]["image"]["config_digest"], repository,
        manifest["instances"][0]["base_commit"], stage, work, journal_at(work))
    image_source.evaluate_use(image_comparison, manifest["instances"][0]["image"])
    env = prep.export_environment(manifest["instances"][0]["image"]["config_digest"], inputs / "env.tar", journal_at(work))
    for path in inputs.iterdir():
        path.chmod(0o444)
    inputs.chmod(0o555)
    stage.chmod(0o555)
    result = {"source": info, "environment": env, "blob_probe": probe,
              "image_comparison": image_comparison}
    (work / "preparation.json").write_text(json.dumps(result))
    return result


def source_job(manifest: dict, repository: Path, output: Path) -> None:
    pin = manifest["instances"][0]
    info = source.prepare(repository, pin["base_commit"], output, license_sha256=pin["license"]["sha256"])
    check_source(output / "repo", manifest)
    (output / "source-info.json").write_text(json.dumps(info, sort_keys=True) + "\n")


def classify(summary: dict, report: dict | None, instance: str) -> str:
    if summary["container"] == "uncertain":
        return "held"
    if (summary["oom_killed"] and summary["staged"] and summary["container"] == "removed"
            and summary["fault"] in (None, "engine")):
        return "failed"
    if summary["fault"] or summary["container"] != "removed" or not summary["started"] or not summary["staged"]:
        return "infra_error"
    if summary["limit"] or summary["oom_killed"] or report is None:
        return "failed"
    try:
        return adapter.parse_report(json.dumps(report).encode(), instance)["outcome"]["status"]
    except adapter.InvalidReport:
        return "failed"


@contextlib.contextmanager
def working_directory(path: Path):
    before = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(before)


def admit(repository: Path, base: str, patch: bytes, policy: list[str]) -> dict:
    artifact = adapter.validate_patch(repository, base, patch, allowed_paths=policy)
    if not set(artifact["paths"]).issubset(policy):
        raise adapter.InvalidPatch("this source policy permits existing files only")
    return artifact


def execution_version(manifest: dict, prepared: dict, eval_script: bytes, profile) -> str:
    """Private experiment identity includes every staged input and the execution recipe."""
    recipes = ("swebench.py", "swebench_source.py", "swebench_preparation.py",
               "swebench_transport.py", "swebench_probes.py", "swebench_image.py", "swebench_post_eval.py", "swebench_execution_ci.py", "native_docker.py")
    value = {"manifest": manifest, "source_sha256": prepared["source"]["bundle_sha256"],
             "environment_sha256": prepared["environment"]["sha256"],
             "eval_sha256": hashlib.sha256(eval_script).hexdigest(),
             "profile": dataclasses.asdict(profile),
             "recipe": {name: prep.digest(Path(__file__).with_name(name)) for name in recipes}}
    return "bt_" + hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def require_attempt_capacity(work: Path, profile) -> None:
    from . import swebench_transport as tr
    # Upstream decodes invalid UTF-8 with replacement: raw eval bytes can triple on disk.
    # Exec logs use strict UTF-8. Extra space covers patch, script, report and fixed log text.
    bound = 3 * profile.eval_keep_bytes + tr.MAX_EXECS * profile.exec_keep_bytes + 12 * 1024**2
    if shutil.disk_usage(work).free < bound:
        raise prep.PreparationError("private work capacity exhausted before attempt")


SCHEMA = "gymhub-swebench-execution@5"
ATTEMPTS = (("reference", "official"), ("starter", "official"), ("wrong", "official"),
            ("reference", "gymhub"), ("wrong", "gymhub"), ("reference", "gymhub_repeat"))
MAX_WORK_SAMPLES = 2 * len(ATTEMPTS)  # before and after each attempt
MAX_EVAL_WALL_MS = 24 * 3600 * 1000


class WorkUsage:
    """Used bytes of the private work filesystem, sampled before and after each attempt. A sampled
    maximum, never a peak: usage between samples (an eval log being written) is not seen."""

    def __init__(self, work: Path):
        self.work, self.values, self.failed = work, [], 0

    def sample(self) -> None:
        if len(self.values) + self.failed >= MAX_WORK_SAMPLES:
            return
        try:
            used = shutil.disk_usage(self.work).used
        except OSError:
            used = None
        if type(used) is int and 0 <= used <= probes.MAX_BYTES:
            self.values.append(used)
        else:
            self.failed += 1

    def result(self) -> dict:
        return {"work_used_max_sampled_bytes": max(self.values) if self.values else None,
                "work_samples": len(self.values), "work_failed_samples": self.failed}


def measurement_gate(cgroups: list, controller: dict, work: dict) -> str:
    """complete only if every attempt's container cgroup, the controller's service peak and every work
    sample were measured; unavailable if none of them were; partial otherwise."""
    statuses = [c["status"] if type(c) is dict else "unavailable" for c in cgroups]
    parts = statuses + ["complete" if controller["service_peak_source"] == "kernel" else "unavailable",
                        "complete" if work["work_samples"] == MAX_WORK_SAMPLES and not work["work_failed_samples"]
                        else "unavailable" if not work["work_samples"] else "partial"]
    if all(part == "complete" for part in parts):
        return "complete"
    if all(part == "unavailable" for part in parts):
        return "unavailable"
    return "partial"


def run_measurements(cgroups: list, controller: dict, work: dict) -> dict:
    return {"gate": measurement_gate(cgroups, controller, work), "scope": "one_linux_runner_one_instance",
            "profile_frozen": False, "controller": controller, **work}


def run_matrix(manifest: dict, stage_root: Path, work: Path, upstream: Path, checkout: Path) -> dict:
    from . import swebench_transport as tr
    from swebench.harness.utils import make_test_spec
    from swebench.harness import run_evaluation as official
    from swebench.harness import grading
    prep.check_harness(manifest, upstream)
    if not Path(official.__file__).resolve().is_relative_to(upstream.resolve()):
        raise prep.PreparationError("installed harness does not match the checked source")
    pin = manifest["instances"][0]
    private = prep.load_private_row(manifest, work / "dataset.parquet")
    spec = make_test_spec(private)
    prepared = json.loads((work / "preparation.json").read_bytes())
    image_use = image_source.evaluate_use(prepared.get("image_comparison"), pin["image"])
    repository = work / "solver-source"
    policy = check_source(repository, manifest)["allowed"]
    require_no_private_blobs(prepared["blob_probe"])
    profile = tr.Profile()
    inputs = tr.Inputs(stage_root / "inputs", env_sha256=prepared["environment"]["sha256"],
                       source_sha256=prepared["source"]["bundle_sha256"], profile=profile)
    raw = {"reference": private["patch"].encode(), "starter": b"", "wrong": (checkout / "examples/swe-bench/wrong/sympy__sympy-20590.diff").read_bytes()}
    artifacts = {
        "reference": admit(repository, pin["base_commit"], raw["reference"], policy),
        "starter": admit(repository, pin["base_commit"], raw["starter"], policy),
        "wrong": admit(repository, pin["base_commit"],
            raw["wrong"], policy),
    }
    if adapter.prepare_evaluation(pin["instance_id"], artifacts["starter"])["outcome"]["reward"]["numerator"] != 0:
        raise prep.PreparationError("empty artifact did not fail statically")
    # Validate every observation request before creating the first container. A late unsupported
    # patch must not discard already-run grading rows. Requests remain private host memory only.
    executions = {(candidate, lane): raw[candidate] if lane == "official" else artifacts[candidate]["patch"].encode()
                  for candidate, lane in ATTEMPTS}
    requests = {key: post_eval_request(repository, pin["base_commit"], patch, artifacts[key[0]]["paths"], work)
                for key, patch in executions.items()}
    task = execution_version(manifest, prepared, spec.eval_script.encode(), profile)
    attempts = work / "attempts"
    attempts.mkdir()
    rows, maps, cgroups = [], {}, []
    usage = WorkUsage(work)
    success = True
    for candidate, lane in ATTEMPTS:
        require_attempt_capacity(work, profile)
        usage.sample()
        artifact = artifacts[candidate]
        attempt_id = uuid.uuid4().hex
        executed = executions[candidate, lane]
        executed_digest = "sha256:" + hashlib.sha256(executed).hexdigest()
        identity = adapter.run_identity(pin["instance_id"], task_version_id=task,
            artifact_digest=executed_digest, attempt_id=attempt_id)
        attempt = attempts / attempt_id
        attempt.mkdir(mode=0o700)
        (attempt / "identity.json").write_text(json.dumps({"attempt_id": attempt_id, "run_id": identity,
            "artifact_digest": executed_digest, "task_version_id": task}))
        prediction = {"instance_id": pin["instance_id"], "model_name_or_path": "gymhub", "model_patch": executed.decode()}
        if lane != "official":
            prediction = adapter.prepare_evaluation(pin["instance_id"], artifact)["prediction"]
        stage = tr.AttemptStage(attempt, spec.eval_script.encode())
        operations = attempt / "operations.jsonl"
        def record(entry):
            with operations.open("a") as output:
                output.write(json.dumps(entry) + "\n")
                output.flush()
        request = requests[candidate, lane]
        transport = tr.Transport(image_id=pin["image"]["config_digest"], image_name=private["image"],
            instance_id=pin["instance_id"], base_commit=pin["base_commit"], inputs=inputs, stage=stage,
            profile=profile, journal=journal_at(work), record=record, sampler=probes.CgroupSampler(),
            post_eval_request=request)
        result = None
        try:
            with working_directory(attempt):
                result = transport.run_official(official, spec, prediction, identity,
                                               timeout=profile.eval_wall_sec, skip_patch=candidate == "starter")
        finally:
            if transport.state != "uncertain":
                stage.remove()
        captured = transport.eval_output
        diagnostics = output_diagnostics(bytes(captured.data) if captured is not None else b"")
        report = result[1] if result is not None else None
        summary = transport.summary()
        status = classify(summary, report, pin["instance_id"])
        log = attempt / official.RUN_EVALUATION_LOG_DIR / identity / "gymhub" / pin["instance_id"] / official.LOG_TEST_OUTPUT
        status_map, found = grading.get_logs_eval(spec, str(log)) if log.exists() else ({}, False)
        f2p = sum(status_map.get(name) == "PASSED" for name in spec.FAIL_TO_PASS)
        p2p = sum(status_map.get(name) == "PASSED" for name in spec.PASS_TO_PASS)
        expected = "passed" if candidate == "reference" else "failed"
        ok = (status == expected and found and p2p == len(spec.PASS_TO_PASS)
              and f2p == (len(spec.FAIL_TO_PASS) if candidate == "reference" else 0)
              and summary["container"] == "removed" and not summary["fault"] and not summary["limit"]
              and (candidate == "starter" or summary["apply_exits"] == [0]))
        if lane != "official":
            ok = ok and maps.get(candidate) == status_map
        else:
            maps[candidate] = status_map
        success = success and ok
        observation = transport.post_eval()
        post_eval.validate_published(observation, post_eval.caps_from_profile(profile))
        if observation["changed_files"] != request.count:
            raise prep.PreparationError("post-eval request count mismatch")
        measured = attempt_measurements(transport)
        cgroups.append(measured["cgroup"])
        rows.append({"candidate": candidate, "lane": lane, "status": status, "matches": bool(ok),
                     "baseline_passed": p2p, "target_passed": f2p,
                     "output_bytes": summary["eval_output_bytes"], "removed": summary["container"] == "removed",
                     "diagnostics": diagnostics, "measurements": measured, "source_staged": summary["staged"],
                     "post_eval": observation})
        usage.sample()
        if prep.digest(stage_root / "inputs/source.tar") != prepared["source"]["bundle_sha256"]:
            raise prep.PreparationError("source artifact changed during execution")
    leftovers = tr.leftovers()
    measurements = run_measurements(cgroups, probes.controller(), usage.result())
    matrix_passed = bool(success and not leftovers)
    post_eval_passed = post_eval_gate(rows, profile)
    return {"schema": SCHEMA, "instance": pin["instance_id"],
            "source_sha256": prepared["source"]["bundle_sha256"], "harness_revision": adapter.HARNESS_REVISION,
            "official_task": True, "trusted_live_scoring": False, "matrix_passed": matrix_passed,
            "passed": matrix_passed and measurements["gate"] == "complete" and image_use["passed"] and post_eval_passed,
            "post_eval_passed": post_eval_passed,
            "attempts": rows, "leftovers": len(leftovers), "empty_artifact_reward": 0,
            "private_postimages_in_bundle": prepared["blob_probe"]["private_postimages_in_bundle"],
            "environment_bytes": prepared["environment"]["bytes"], "measurements": measurements,
            "image_comparison": prepared["image_comparison"], "image_use": image_use}


def attempt_measurements(transport) -> dict:
    """The transport's host measurements in the public shape. A missing or malformed sampler result
    is reported as unavailable, never as zeros."""
    found = transport.measurements()
    cgroup = found.get("cgroup")
    try:
        probes.validate_result(cgroup)
    except probes.ProbeError:
        cgroup = {**dict.fromkeys(probes.RESULT_KEYS), "status": "unavailable", "reason": "result_invalid",
                  "samples": 0, "failed_samples": 0, "skipped_samples": 0, "captured_before_stop": False}
    wall = found.get("eval_wall_ms")
    if not (wall is None or (type(wall) is int and 0 <= wall <= MAX_EVAL_WALL_MS)):
        wall = None
    return {"cgroup": cgroup, "eval_wall_ms": wall}

DIAGNOSTIC_PATTERNS = {
    "permission_denied": b"Permission denied", "read_only": b"Read-only file system",
    "missing_module": b"ModuleNotFoundError", "missing_file": b"No such file or directory",
    "no_space": b"No space left", "unbound_variable": b"unbound variable",
    "command_not_found": b"command not found", "traceback": b"Traceback (most recent call last)",
    "recursion": b"RecursionError", "resource_unavailable": b"Resource temporarily unavailable",
    "pip_error": b"ERROR:", "conda_error": b"CondaError", "git_diff_headers": b"\ndiff --git ",
}
SETUP_MARKERS = {"conda_source": b"source /opt/miniconda3/", "conda_activate": b"conda activate",
                 "git_status": b"git status", "git_show": b"+ git show", "pip_install": b"pip install",
                 "test_start": b">>>>> Start Test Output", "test_end": b">>>>> End Test Output"}


def output_diagnostics(raw: bytes) -> dict:
    """Coarse troubleshooting counts only, never evidence of trusted execution."""
    raw = raw[:8 * 1024**2]
    phases = [(raw.rfind(marker), phase) for phase, marker in SETUP_MARKERS.items()]
    offset, phase = max(phases)
    return {"phase": phase if offset >= 0 else "unknown", "lines": raw.count(b"\n"),
            "xtrace_lines": raw.count(b"\n+") + int(raw.startswith(b"+")),
            **{name: raw.count(pattern) for name, pattern in DIAGNOSTIC_PATTERNS.items()}}


def validate_diagnostics(value: dict) -> None:
    if type(value) is not dict or set(value) != {"phase", "lines", "xtrace_lines", *DIAGNOSTIC_PATTERNS}:
        raise prep.PreparationError("diagnostic fields mismatch")
    if value["phase"] not in {"unknown", *SETUP_MARKERS}:
        raise prep.PreparationError("diagnostic phase mismatch")
    if any(type(count) is not int or not 0 <= count <= 8 * 1024**2 for key, count in value.items() if key != "phase"):
        raise prep.PreparationError("diagnostic count mismatch")


def require_no_private_blobs(probe: dict) -> None:
    if type(probe.get("private_postimages_in_bundle")) is not int or probe["private_postimages_in_bundle"] != 0:
        raise prep.PreparationError("private postimages found in solver bundle")


@contextlib.contextmanager
def private_output(path: Path):
    import sys
    saved = (os.dup(1), os.dup(2))
    try:
        with path.open("w") as output:
            sys.stdout.flush(); sys.stderr.flush()
            os.dup2(output.fileno(), 1); os.dup2(output.fileno(), 2)
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                try:
                    yield
                finally:
                    output.flush()
    finally:
        os.dup2(saved[0], 1); os.dup2(saved[1], 2)
        os.close(saved[0]); os.close(saved[1])


def validate_measurements(value: dict, attempts: list) -> None:
    """The run-level measurement block and every attempt's block: fixed keys, enums, bounds, and a gate
    that agrees with its parts. Missing data is null with an explicit status, never zero."""
    keys = {"gate", "scope", "profile_frozen", "controller", "work_used_max_sampled_bytes", "work_samples",
            "work_failed_samples"}
    if type(value) is not dict or set(value) != keys:
        raise prep.PreparationError("public measurement fields mismatch")
    if (value["gate"] not in probes.STATUSES or value["scope"] != "one_linux_runner_one_instance"
            or value["profile_frozen"] is not False):
        raise prep.PreparationError("public measurement claim mismatch")
    samples, failed, used = value["work_samples"], value["work_failed_samples"], value["work_used_max_sampled_bytes"]
    if (type(samples) is not int or type(failed) is not int or not 0 <= samples <= MAX_WORK_SAMPLES
            or not 0 <= failed <= MAX_WORK_SAMPLES or samples + failed > MAX_WORK_SAMPLES
            or (used is None) != (samples == 0)
            or (used is not None and (type(used) is not int or not 0 <= used <= probes.MAX_BYTES))):
        raise prep.PreparationError("public work measurement mismatch")
    try:
        probes.validate_controller(value["controller"])
    except probes.ProbeError:
        raise prep.PreparationError("public controller measurement mismatch") from None
    cgroups = []
    for row in attempts:
        measured = row["measurements"]
        if type(measured) is not dict or set(measured) != {"cgroup", "eval_wall_ms"}:
            raise prep.PreparationError("public attempt measurement fields mismatch")
        wall = measured["eval_wall_ms"]
        if not (wall is None or (type(wall) is int and 0 <= wall <= MAX_EVAL_WALL_MS)):
            raise prep.PreparationError("public attempt measurement mismatch")
        try:
            probes.validate_result(measured["cgroup"])
        except probes.ProbeError:
            raise prep.PreparationError("public attempt measurement mismatch") from None
        cgroups.append(measured["cgroup"])
    work = {key: value[key] for key in ("work_used_max_sampled_bytes", "work_samples", "work_failed_samples")}
    if value["gate"] != measurement_gate(cgroups, value["controller"], work):
        raise prep.PreparationError("public measurement gate mismatch")


def validate_public_summary(value: dict, manifest: dict) -> None:
    keys = {"schema", "instance", "source_sha256", "harness_revision", "official_task", "trusted_live_scoring",
            "matrix_passed", "passed", "attempts", "leftovers", "empty_artifact_reward",
            "private_postimages_in_bundle", "environment_bytes", "measurements", "image_comparison", "image_use", "post_eval_passed"}
    if type(value) is not dict or set(value) != keys:
        raise prep.PreparationError("public summary fields mismatch")
    if (value["schema"] != SCHEMA or value["instance"] != manifest["instances"][0]["instance_id"]
            or value["harness_revision"] != adapter.HARNESS_REVISION
            or not isinstance(value["source_sha256"], str) or len(value["source_sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in value["source_sha256"])):
        raise prep.PreparationError("public summary identity mismatch")
    if (value["official_task"] is not True or value["trusted_live_scoring"] is not False
            or type(value["passed"]) is not bool or type(value["matrix_passed"]) is not bool):
        raise prep.PreparationError("public summary claim mismatch")
    for key in ("leftovers", "empty_artifact_reward", "private_postimages_in_bundle", "environment_bytes"):
        if type(value[key]) is not int or not 0 <= value[key] <= 2 * 1024**3:
            raise prep.PreparationError("public summary count mismatch")
    if value["private_postimages_in_bundle"] != 0:
        raise prep.PreparationError("private postimages found in solver bundle")
    if type(value["attempts"]) is not list or len(value["attempts"]) != 6:
        raise prep.PreparationError("public summary attempt count mismatch")
    for row in value["attempts"]:
        if type(row) is not dict or set(row) != {"candidate", "lane", "status", "matches", "baseline_passed", "target_passed", "output_bytes", "removed", "diagnostics", "measurements", "source_staged", "post_eval"}:
            raise prep.PreparationError("public attempt fields mismatch")
        if row["candidate"] not in {"reference", "starter", "wrong"} or row["lane"] not in {"official", "gymhub", "gymhub_repeat"} or row["status"] not in {"passed", "failed", "infra_error", "held"}:
            raise prep.PreparationError("public attempt enum mismatch")
        if any(type(row[k]) is not bool for k in ("matches", "removed", "source_staged")):
            raise prep.PreparationError("public attempt boolean mismatch")
        validate_diagnostics(row["diagnostics"])
        for key in ("baseline_passed", "target_passed", "output_bytes"):
            if type(row[key]) is not int or not 0 <= row[key] <= 64 * 1024**2:
                raise prep.PreparationError("public attempt count mismatch")
    if [(row["candidate"], row["lane"]) for row in value["attempts"]] != list(ATTEMPTS):
        raise prep.PreparationError("public attempt order mismatch")
    if value["empty_artifact_reward"] != 0:
        raise prep.PreparationError("public summary claim mismatch")
    counts = manifest["instances"][0].get("verifier_test_counts")
    if (type(counts) is not dict or set(counts) != {"baseline", "target"}
            or not all(type(counts[k]) is int and 0 <= counts[k] <= 100_000 for k in counts)):
        raise prep.PreparationError("public manifest test counts mismatch")
    for row in value["attempts"]:
        # Counts index the official test lists, so they can never exceed them.
        if row["baseline_passed"] > counts["baseline"] or row["target_passed"] > counts["target"]:
            raise prep.PreparationError("public attempt count mismatch")
        # A matching row must show exactly what run_matrix requires of it. A non-matching row is left
        # as recorded: status maps can differ between lanes even when these aggregate counts agree.
        if row["matches"]:
            reference = row["candidate"] == "reference"
            if (not row["removed"] or not row["source_staged"] or row["status"] != ("passed" if reference else "failed")
                    or row["baseline_passed"] != counts["baseline"]
                    or row["target_passed"] != (counts["target"] if reference else 0)):
                raise prep.PreparationError("public attempt match claim mismatch")
    if value["matrix_passed"] is not (all(row["matches"] for row in value["attempts"]) and value["leftovers"] == 0):
        raise prep.PreparationError("public summary matrix claim mismatch")
    validate_measurements(value["measurements"], value["attempts"])
    image_source.validate_use(value["image_use"], value["image_comparison"], manifest["instances"][0].get("image"))
    from . import swebench_transport as tr
    try:
        caps = post_eval.caps_from_profile(tr.Profile())
        for row in value["attempts"]:
            post_eval.validate_published(row["post_eval"], caps)
            changed = row["post_eval"]["changed_files"]
            if changed is None or (changed == 0) != (row["candidate"] == "starter"):
                raise post_eval.PostEvalError("post-eval candidate count mismatch")
        observed_pass = post_eval_gate(value["attempts"], tr.Profile())
    except post_eval.PostEvalError:
        raise prep.PreparationError("public post-eval observation mismatch") from None
    if type(value["post_eval_passed"]) is not bool or value["post_eval_passed"] is not observed_pass:
        raise prep.PreparationError("public post-eval gate mismatch")
    # Independent preparation, observation and measurement gates preserve every attempt's status.
    if value["passed"] is not (value["matrix_passed"] and value["leftovers"] == 0
                               and value["measurements"]["gate"] == "complete"
                               and value["image_use"]["passed"] and value["post_eval_passed"]):
        raise prep.PreparationError("public summary verdict mismatch")


def failure_record(exc: BaseException, phase: str) -> dict:
    names = {"PreparationError", "SourceError", "CleanupUncertain", "TransportFault", "TransportRefused",
             "LimitExceeded", "ValueError", "OSError", "PermissionError", "FileNotFoundError", "MemoryError"}
    origin, line = "none", 0
    frame = exc.__traceback__
    while frame:
        name = Path(frame.tb_frame.f_code.co_filename).stem
        if name in {"swebench_source", "swebench_preparation", "swebench_execution_ci", "swebench_transport",
                    "swebench_probes", "swebench_image", "swebench_post_eval"}:
            origin, line = name, frame.tb_lineno
        frame = frame.tb_next
    return {"status": "failed", "phase": phase, "exception": type(exc).__name__ if type(exc).__name__ in names else "other",
            "origin": origin, "line": line}


def publish(work: Path, destination: Path, manifest: dict) -> None:
    destination.mkdir(mode=0o700, exist_ok=True)
    summary = work / "summary.json"
    if summary.exists():
        if summary.stat().st_size > 65536:
            raise prep.PreparationError("public summary exceeds its bound")
        value = json.loads(summary.read_bytes())
        validate_public_summary(value, manifest)
        (destination / "summary.json").write_text(json.dumps(value, indent=2) + "\n")
        print(json.dumps({"passed": value["passed"], "matrix_passed": value["matrix_passed"],
                          "measurement_gate": value["measurements"]["gate"],
                          "image_source_passed": value["image_comparison"]["passed"],
                          "image_use_passed": value["image_use"]["passed"], "post_eval_passed": value["post_eval_passed"], "attempts": len(value["attempts"]),
                          "leftovers": value["leftovers"]}))
    else:
        failure = work / "failure.json"
        if failure.exists():
            if failure.stat().st_size > 4096:
                raise prep.PreparationError("failure summary exceeds its bound")
            value = json.loads(failure.read_bytes())
        else:
            value = {"status": "failed", "phase": "setup", "exception": "not_recorded", "origin": "none", "line": 0}
        if (type(value) is not dict or set(value) != {"status", "phase", "exception", "origin", "line"}
                or value["status"] != "failed" or value["phase"] not in {"setup", "prepare", "run"}
                or value["exception"] not in {"PreparationError", "SourceError", "CleanupUncertain", "TransportFault", "TransportRefused", "LimitExceeded", "ValueError", "OSError", "PermissionError", "FileNotFoundError", "MemoryError", "other", "not_recorded"}
                or value["origin"] not in {"none", "swebench_source", "swebench_preparation", "swebench_execution_ci", "swebench_transport", "swebench_probes", "swebench_image", "swebench_post_eval"}
                or type(value["line"]) is not int or not 0 <= value["line"] < 10000):
            raise prep.PreparationError("failure summary schema mismatch")
        (destination / "failure.json").write_text(json.dumps(value) + "\n")
        print(json.dumps(value))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("source", "prepare", "run", "publish"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--public", type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--checkout", type=Path)
    args = parser.parse_args(argv)
    # The caller installs aggregate filesystem/cgroup bounds before this process.
    # This additional guard is only per-file, never claimed as an aggregate quota.
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024**3, 2 * 1024**3))
    os.environ["TMPDIR"] = str(args.work)
    tempfile.tempdir = str(args.work)
    manifest = json.loads(args.manifest.read_bytes())
    if args.command == "publish":
        publish(args.work, args.public, manifest)
        return 0
    if args.command == "source":
        source_job(manifest, args.repository, args.work / "public-source")
        return 0
    # Keep upstream print(e), source paths and test details out of the public CI log.
    with private_output(args.work / (args.command + ".private.log")):
        try:
            if args.command == "prepare":
                import importlib.metadata
                versions = sorted((dist.metadata["Name"], dist.version) for dist in importlib.metadata.distributions())
                (args.work / "host-packages.private.json").write_text(json.dumps(versions))
                prepare_private(manifest, args.stage, args.work, args.public, args.upstream)
                return 0
            result = run_matrix(manifest, args.stage, args.work, args.upstream, args.checkout)
            (args.work / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
            return 0 if result["passed"] else 1
        except BaseException as exc:
            # Diagnostics stay private. The workflow prints only this fixed failure class.
            import traceback
            traceback.print_exc()
            (args.work / "failure.json").write_text(json.dumps(failure_record(exc, args.command)))
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
