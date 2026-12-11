"""First-class A2 task envelope for the one pinned SWE-bench instance; no dispatch, store or runtime.

    grading_config(source, allowed_paths, *, instance_id, recipe)               -> config (validated)
    task_manifest(source, allowed_paths, *, instance_id, wall_sec, recipe)      -> contracts.task_manifest
    task_config(task, config)              the accessor: rebuild both from their own fields, or TaskError
    admit(repository, task, config, patch, *, task_version_id)                   -> validate_patch artifact
    recipe_digests()                       sha256 of RECIPE_FILES as they are on disk
    python -m gymhub.envtasks.benchmarks.swebench_task --source S --allowed-paths A --instance I --wall-sec N

Inputs are the public pins only (examples/swe-bench/source.json and the allowed-path list). The dataset
bytes/sha256 pin binds the private row transitively; no row, problem text, eval script, test name or
reference patch is read here. Exactly the current instance, linux/amd64 and the default proposed
transport Profile are supported; any other source, architecture or profile is refused, never mapped.

What a task ID is, and is not. It is a content identity of the public pins, the full default Profile,
the host preparation caps, the image source-use policy, the artifact semantics and `recipe`. It is not
authorization, a signature, runtime qualification, hidden-answer isolation or trusted scoring. `recipe`
is trusted metadata supplied by tests or a versioned caller, not a code attestation; the CLI uses the
actual digests on disk. A future execution host must match the retained recipe AND hold a separately
qualified runtime; nothing here enables execution (benchmark dispatch stays refused by routing).

`environment.image` is only the legacy-schema descriptor of the evaluation image. The configuration
says, digest-bound: execution disabled, CI evidence only, solver environment undeclared, and image pull,
host preparation, physical stop and billing outside `verify_sec` (= Profile.attempt_sec + management,
the transport's own monotonic allowance for a pre-staged attempt). No consumer may use the image for
solver delivery. `storage_mb` is the container's memory-backed tmpfs total, not host storage or cost.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

from . import contracts as c
from . import swebench as sb
from . import swebench_image as image_source
from . import swebench_preparation as prep
from . import swebench_source as source
from . import swebench_transport as tr

MIB = 1024 * 1024
SOURCE_SCHEMA = "gymhub-swebench-source@1"
CONFIG_KIND = "swebench_grading"
HARNESS = "swebench-official-run-instance"
HARNESS_REPOSITORY = "SWE-bench/SWE-bench"
HARNESS_FILES = ("swebench/harness/run_evaluation.py", "swebench/harness/docker_utils.py",
                 "swebench/harness/utils.py", "swebench/harness/grading.py", "swebench/types.py",
                 "swebench/harness/constants/__init__.py", "swebench/image_builder/constants/__init__.py")
DATASET = "SWE-bench/SWE-bench_Lite"
DATASET_SPLIT = "test"
DATASET_PATH = "data/test-00000-of-00001.parquet"
INSTANCE_ID = "sympy__sympy-20590"
TARGET_REPOSITORY = "sympy/sympy"
IMAGE_REPOSITORY = "swebench/sweb.eval.x86_64.sympy_1776_sympy-20590"
PLATFORM = "linux/amd64"
CONDA_ENV = "/opt/miniconda3/envs/testbed"
PROFILE_NAME = "swebench-cpu@1"
ALLOWED_RULE = "swebench_source.allowed_paths@1"
HOST = {"controller_memory_mib": 1024, "controller_tasks": 64, "controller_cpu_percent": 100,
        "stage_fs_mib": 3072, "work_fs_mib": 1024, "env_tar_max_bytes": prep.ENV_BYTES,
        "env_tar_max_members": prep.ENV_MEMBERS, "concurrency": 1}
LICENSE_TEXT = ("Target sympy/sympy: BSD-3-Clause. Harness SWE-bench v5.0.1: MIT. Dataset "
                "SWE-bench/SWE-bench_Lite: no license declared in its metadata; verifier-only access. "
                "This record contains no problem text, tests or reference patch and grants no right to "
                "redistribute them.")
EXECUTION = {"status": "disabled", "evidence": "ci_only", "runtime_qualification": "none",
             "solver_environment": "undeclared", "environment_image": "evaluation_descriptor_only",
             "outside_verify_sec": ["billing", "host_preparation", "image_pull", "physical_stop"]}
LICENSES = {"target": "BSD-3-Clause", "harness": "MIT", "dataset": "unspecified",
            "problem_text": "not_included_not_licensed"}
# Every benchmarks module this path imports (tests check the import closure), plus the cgroup sampler the
# CI-backed runs used. Paths are relative to this package.
RECIPE_FILES = ("__init__.py", "contracts.py", "native_docker.py", "native_sandbox/__init__.py",
                "native_sandbox/frames.py", "native_sandbox/wire.py", "native_slice.py", "native_verifier.py",
                "swebench.py", "swebench_image.py", "swebench_post_eval.py", "swebench_preparation.py",
                "swebench_probes.py", "swebench_source.py", "swebench_task.py", "swebench_transport.py")
BLOCKS = ("harness", "dataset", "instance", "allowed_paths", "image", "profile")
CONFIG_KEYS = {"schema", "kind", *BLOCKS, "execution", "licenses", "grading", "recipe"}
MAX_WALL_SEC = 86400
MAX_SOURCE_BYTES = 256 * 1024
MAX_ALLOWED_BYTES = 4 * MIB
MAX_RECIPE_FILE_BYTES = 4 * MIB
MAX_TREE_BYTES = 4 * MIB
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

SOURCE = "unsupported SWE-bench task source"
ALLOWED = "allowed-path list does not match its pins"
CONFIG = "not a swebench-cpu@1 task configuration"
WALL = "solver wall_sec must be an integer in 1..86400"
VERSION = "task version does not match the admitted task"
RETAINED = "retained source does not match the task"
MEMBERSHIP = "patch changes a path outside the existing-file allowlist"
RECIPE = "recipe file cannot be read"


class TaskError(c.ContractError):
    """Constant-message refusal; never echoes input values."""


def _need(ok: bool, message: str) -> None:
    if not ok:
        raise TaskError(message)


def _exact(value, keys: str, message: str) -> dict:
    _need(type(value) is dict and set(value) == set(keys.split()), message)
    return value


def _int(value, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _hex(pattern, value) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


# --- source.json -> selected semantic blocks (display prose is checked for shape, then dropped) -----------

def _select(src: dict, instance_id: str) -> dict:
    try:
        _exact(src, "schema note harness dataset instances rejected proposed_profile", SOURCE)
        _need(src["schema"] == SOURCE_SCHEMA and type(src["note"]) is str and type(src["rejected"]) is dict, SOURCE)
        h = _exact(src["harness"], "repository tag revision license readme files", SOURCE)
        hl = _exact(h["license"], "spdx file url sha256 bytes", SOURCE)
        readme = _exact(h["readme"], "url sha256 statements", SOURCE)
        blob = f"https://github.com/{h['repository']}/blob/{h['revision']}/"
        _need(hl["file"] == "LICENSE" and hl["url"] == blob + "LICENSE" and readme["url"] == blob + "README.md"
              and type(readme["statements"]) is list and all(type(s) is str for s in readme["statements"]), SOURCE)
        d = _exact(src["dataset"], "repository revision split path sha256 bytes card access", SOURCE)
        card = _exact(d["card"], "file sha256 bytes license_field", SOURCE)
        # An unspecified dataset license is recorded as such; a declared one has no reviewed mapping here.
        _need(card["file"] == "README.md" and card["license_field"] is None, SOURCE)
        _need(type(src["instances"]) is list and len(src["instances"]) == 1, SOURCE)
        i = _exact(src["instances"][0], "instance_id repository base_commit environment_setup_commit version "
                   "license source verifier_test_counts allowed_paths image", SOURCE)
        _need(type(instance_id) is str and i["instance_id"] == instance_id, SOURCE)
        il = _exact(i["license"], "spdx file url sha256 bytes retain_entire_file", SOURCE)
        _need(il["file"] == "LICENSE" and il["url"] == (
            f"https://raw.githubusercontent.com/{i['repository']}/{i['base_commit']}/LICENSE"), SOURCE)
        a = _exact(i["allowed_paths"], "rule file max_entries count sha256", SOURCE)
        _need(type(a["rule"]) is str and a["file"] == f"examples/swe-bench/{instance_id}.allowed-paths.txt", SOURCE)
        im = _exact(i["image"], "repository dataset_tag index_digest platform platform_digest config_digest "
                    "compressed_layer_bytes conda_env source_use_policy", SOURCE)
        _need(type(im["dataset_tag"]) is str, SOURCE)
        p = _exact(src["proposed_profile"], "name status container host", SOURCE)
        k = _exact(p["container"], "uid cpus memory_mib swap_mib pids nofile tmpfs_mib eval_wall_sec "
                   "exec_wall_sec stage_wall_sec exec_keep_bytes eval_keep_bytes", SOURCE)
        t = _exact(k["tmpfs_mib"], "env testbed tmp", SOURCE)
        container = {"cpus": k["cpus"], "memory_mib": k["memory_mib"], "pids": k["pids"], "nofile": k["nofile"],
                     "env_tmpfs_mib": t["env"], "testbed_tmpfs_mib": t["testbed"], "tmp_tmpfs_mib": t["tmp"],
                     "eval_wall_sec": k["eval_wall_sec"], "exec_wall_sec": k["exec_wall_sec"],
                     "stage_wall_sec": k["stage_wall_sec"],
                     # The only Profile field the source does not pin; the default is checked as a whole below.
                     "management_sec": tr.Profile().management_sec,
                     "exec_keep_bytes": k["exec_keep_bytes"], "eval_keep_bytes": k["eval_keep_bytes"]}
        return {
            "harness": {"repository": h["repository"], "tag": h["tag"], "revision": h["revision"],
                        "license": {"spdx": hl["spdx"], "sha256": hl["sha256"], "bytes": hl["bytes"]},
                        "readme_sha256": readme["sha256"], "files": h["files"]},
            "dataset": {"repository": d["repository"], "revision": d["revision"], "split": d["split"],
                        "path": d["path"], "sha256": d["sha256"], "bytes": d["bytes"],
                        "card": {"sha256": card["sha256"], "bytes": card["bytes"]},
                        "license": "unspecified", "access": d["access"]},
            "instance": {"instance_id": i["instance_id"], "repository": i["repository"],
                         "base_commit": i["base_commit"], "environment_setup_commit": i["environment_setup_commit"],
                         "version": i["version"],
                         "license": {"spdx": il["spdx"], "sha256": il["sha256"], "bytes": il["bytes"],
                                     "retain_entire_file": il["retain_entire_file"]},
                         "source": i["source"], "verifier_test_counts": i["verifier_test_counts"]},
            "allowed_paths": {"rule": ALLOWED_RULE, "max_entries": a["max_entries"], "count": a["count"],
                              "sha256": a["sha256"]},
            "image": {key: im[key] for key in ("repository", "platform", "index_digest", "platform_digest",
                                                "config_digest", "compressed_layer_bytes", "conda_env",
                                                "source_use_policy")},
            "profile": {"name": p["name"], "status": p["status"], "container": container,
                        "container_constants": {"uid": k["uid"], "swap_mib": k["swap_mib"]}, "host": p["host"]},
        }
    except (KeyError, TypeError, AttributeError, IndexError):
        raise TaskError(SOURCE) from None


# --- semantic validation of the blocks; the one builder shared by the factory and the accessor ------------

def _paths(data, block: dict, inventory: dict) -> list[str]:
    """Exact allowed-path bytes: pinned sha256 and count, sorted unique lines, each inside the public rule."""
    _need(type(data) is bytes and 0 < len(data) <= MAX_ALLOWED_BYTES and data.endswith(b"\n")
          and hashlib.sha256(data).hexdigest() == block["sha256"], ALLOWED)
    try:
        lines = data.decode("utf-8", "strict")[:-1].split("\n")
    except UnicodeError:
        raise TaskError(ALLOWED) from None
    _need(len(lines) == block["count"] and lines == sorted(set(lines)), ALLOWED)
    try:
        for line in lines:
            sb._path(line)
            source._path(line.encode())
    except (c.ContractError, source.SourceError):
        raise TaskError(ALLOWED) from None
    # The rule itself (sympy/**/*.py, existing mode 100644, no test infrastructure) must keep every line.
    _need(source.allowed_paths([(line, "100644", "") for line in lines]) == lines, ALLOWED)
    _need(len(lines) <= inventory["regular_blobs"], ALLOWED)
    return lines


def _build(blocks: dict, allowed: bytes, recipe) -> tuple[dict, list[str]]:
    try:
        _need(type(blocks) is dict and set(blocks) == set(BLOCKS), CONFIG)
        h = _exact(blocks["harness"], "repository tag revision license readme_sha256 files", SOURCE)
        hl = _exact(h["license"], "spdx sha256 bytes", SOURCE)
        _need(h["repository"] == HARNESS_REPOSITORY and h["tag"] == sb.HARNESS_TAG
              and h["revision"] == sb.HARNESS_REVISION and hl["spdx"] == "MIT" and _hex(HEX64, hl["sha256"])
              and _int(hl["bytes"], 1, MIB) and _hex(HEX64, h["readme_sha256"])
              and type(h["files"]) is dict and set(h["files"]) == set(HARNESS_FILES)
              and all(_hex(HEX64, v) for v in h["files"].values()), SOURCE)
        d = _exact(blocks["dataset"], "repository revision split path sha256 bytes card license access", SOURCE)
        dc = _exact(d["card"], "sha256 bytes", SOURCE)
        _need(d["repository"] == DATASET and _hex(HEX40, d["revision"]) and d["split"] == DATASET_SPLIT
              and d["path"] == DATASET_PATH and _hex(HEX64, d["sha256"]) and _int(d["bytes"], 1, 64 * MIB)
              and _hex(HEX64, dc["sha256"]) and _int(dc["bytes"], 1, MIB)
              and d["license"] == "unspecified" and d["access"] == "verifier-only", SOURCE)
        i = _exact(blocks["instance"], "instance_id repository base_commit environment_setup_commit version "
                   "license source verifier_test_counts", SOURCE)
        il = _exact(i["license"], "spdx sha256 bytes retain_entire_file", SOURCE)
        inv = _exact(i["source"], "regular_blobs bytes symlinks submodules", SOURCE)
        counts = _exact(i["verifier_test_counts"], "baseline target", SOURCE)
        _need(i["instance_id"] == INSTANCE_ID and i["repository"] == TARGET_REPOSITORY
              and _hex(HEX40, i["base_commit"]) and _hex(HEX40, i["environment_setup_commit"])
              and type(i["version"]) is str and re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,4}){0,3}", i["version"])
              and il["spdx"] == "BSD-3-Clause" and _hex(HEX64, il["sha256"]) and _int(il["bytes"], 1, MIB)
              and il["retain_entire_file"] is True
              and _int(inv["regular_blobs"], 1, source.MAX_FILES) and _int(inv["bytes"], 1, source.MAX_SOURCE_BYTES)
              and inv["symlinks"] == 0 and type(inv["symlinks"]) is int
              and inv["submodules"] == 0 and type(inv["submodules"]) is int
              and _int(counts["baseline"], 0, 100_000) and _int(counts["target"], 1, 100_000), SOURCE)
        a = _exact(blocks["allowed_paths"], "rule max_entries count sha256", SOURCE)
        _need(a["rule"] == ALLOWED_RULE and _int(a["max_entries"], 1, source.MAX_FILES)
              and _int(a["count"], 1, a["max_entries"]) and _hex(HEX64, a["sha256"]), SOURCE)
        im = _exact(blocks["image"], "repository platform index_digest platform_digest config_digest "
                    "compressed_layer_bytes conda_env source_use_policy", SOURCE)
        policy = _exact(im["source_use_policy"], "id config_digest head_relation mode_widenings", SOURCE)
        digests = [im["index_digest"], im["platform_digest"], im["config_digest"]]
        _need(im["repository"] == IMAGE_REPOSITORY and im["platform"] == PLATFORM
              and all(_hex(c.SHA256, v) for v in digests) and len(set(digests)) == 3
              and _int(im["compressed_layer_bytes"], 1, 2**40) and im["conda_env"] == CONDA_ENV
              and policy["id"] == image_source.USE_POLICY and policy["config_digest"] == im["config_digest"]
              and policy["head_relation"] in ("base", "single_mode_child")
              and _int(policy["mode_widenings"], 0, min(image_source.MAX_TRACKED, inv["regular_blobs"]))
              and (policy["mode_widenings"] == 0) == (policy["head_relation"] == "base"), SOURCE)
        p = _exact(blocks["profile"], "name status container container_constants host", SOURCE)
        default = tr.Profile()
        # Default proposed profile only: exact values and exact int/str types, never a mapped variant.
        _need(p["name"] == PROFILE_NAME and p["status"] == "proposed"
              and type(p["container"]) is dict and p["container"] == dataclasses.asdict(default)
              and all(type(p["container"][k]) is type(v) for k, v in dataclasses.asdict(default).items())
              and type(p["container_constants"]) is dict
              and p["container_constants"] == {"uid": tr.UID, "swap_mib": 0}
              and all(type(v) is int for v in p["container_constants"].values())
              and type(p["host"]) is dict and p["host"] == HOST and all(type(v) is int for v in p["host"].values())
              and default.env_tmpfs_mib * MIB == prep.ENV_EXPANDED_BYTES and default.cpus.isdigit(), SOURCE)
        _need(type(recipe) is dict and set(recipe) == set(RECIPE_FILES)
              and all(_hex(c.SHA256, v) for v in recipe.values()), SOURCE)
    except (KeyError, TypeError, AttributeError):
        raise TaskError(SOURCE) from None
    lines = _paths(allowed, a, inv)
    config = {"schema": 1, "kind": CONFIG_KIND, **blocks, "execution": EXECUTION, "licenses": LICENSES,
              "grading": {"lane": "official_run_instance", "model_name_or_path": "gymhub",
                          "empty_patch": "failed_without_harness", "post_eval": "not_requested",
                          "admission": "existing_100644_exact_member@1", "storage_backing": "memory_tmpfs",
                          "attempt_sec": default.attempt_sec, "management_sec": default.management_sec,
                          "verify_sec": default.attempt_sec + default.management_sec},
              "recipe": recipe}
    return json.loads(c.canonical_json(config)), lines


def _manifest(config: dict, paths: list[str], wall_sec) -> dict:
    _need(_int(wall_sec, 1, MAX_WALL_SEC), WALL)
    d, i, im, k = config["dataset"], config["instance"], config["image"], config["profile"]["container"]
    pinned = f"{im['repository']}@{im['platform_digest']}"
    inputs = {"schema": 1, "kind": "swebench_task_inputs",
              **{key: config[key] for key in ("harness", "dataset", "instance", "allowed_paths", "image")}}
    return c.task_manifest({
        "schema": 1, "kind": "benchmark_task",
        "benchmark": {"source": d["repository"], "release": f"{d['repository']}@{d['revision']}/{d['split']}",
                      "instance_id": i["instance_id"], "source_revision": d["revision"], "license": LICENSE_TEXT,
                      "source_url": f"https://huggingface.co/datasets/{d['repository']}/tree/{d['revision']}"},
        "task_digest": c.digest(inputs),
        "artifact": {"kind": "git_patch", "max_bytes": sb.MAX_PATCH_BYTES, "max_files": sb.MAX_PATCH_FILES,
                     "paths": list(paths), "base_revision": i["base_commit"]},
        "verifier": {"harness": HARNESS, "revision": sb.HARNESS_REVISION, "image": pinned,
                     "config_digest": c.digest(config), "capability": "benchmark/git_patch@1"},
        "environment": {"image": pinned, "architecture": "amd64", "network": "none",
                        "limits": {"wall_sec": wall_sec, "verify_sec": config["grading"]["verify_sec"]},
                        "resources": {"cpus": int(k["cpus"]), "memory_mb": k["memory_mib"],
                                      "storage_mb": k["env_tmpfs_mib"] + k["testbed_tmpfs_mib"] + k["tmp_tmpfs_mib"],
                                      "gpus": 0}},
        "team": {},
    })


# --- public API -----------------------------------------------------------------------------------------

def grading_config(source_pins: dict, allowed_paths: bytes, *, instance_id: str, recipe: dict) -> dict:
    """The validated verifier configuration (public pins only). `recipe` is trusted caller metadata."""
    return _build(_select(source_pins, instance_id), allowed_paths, recipe)[0]


def task_manifest(source_pins: dict, allowed_paths: bytes, *, instance_id: str, wall_sec: int, recipe: dict) -> dict:
    """The benchmark_task; `wall_sec` (the solver's allowance) is an explicit input, never defaulted."""
    config, paths = _build(_select(source_pins, instance_id), allowed_paths, recipe)
    return _manifest(config, paths, wall_sec)


def task_config(task: dict, config: dict) -> dict:
    """`config` exactly as `task` was built with, normalized; TaskError otherwise. Both are rebuilt from
    their own fields: the config's blocks are re-validated (default profile, host caps, image policy,
    pins), the exact allowlist bytes are recomputed from the task's paths, and the whole manifest is
    rebuilt and must be identical. A matching digest alone is not accepted. Not authorization."""
    try:
        task = c.task_manifest(task)
        _need(type(config) is dict, CONFIG)
        normalized = json.loads(c.canonical_json(config))
        _need(set(normalized) == CONFIG_KEYS and type(normalized["schema"]) is int
              and normalized["schema"] == 1 and normalized["kind"] == CONFIG_KIND, CONFIG)
        paths = task["artifact"]["paths"]
        data = ("\n".join(paths) + "\n").encode("utf-8")
        rebuilt, lines = _build({key: normalized[key] for key in BLOCKS}, data, normalized["recipe"])
        manifest = _manifest(rebuilt, lines, task["environment"]["limits"]["wall_sec"])
    except (c.ContractError, KeyError, TypeError, AttributeError, ValueError):
        raise TaskError(CONFIG) from None
    _need(c.canonical_json(rebuilt) == c.canonical_json(normalized) and manifest == task, CONFIG)
    return rebuilt


def _objects(repository) -> str:
    root = Path(repository).resolve(strict=True)
    dot = root / ".git"
    if os.path.lexists(dot):
        _need(stat.S_ISDIR(os.lstat(dot).st_mode), RETAINED)  # a gitlink file or a link is not retained source
        objects = dot / "objects"
    else:
        _need(stat.S_ISREG(os.lstat(root / "HEAD").st_mode), RETAINED)  # bare repository
        objects = root / "objects"
    _need(stat.S_ISDIR(os.lstat(objects).st_mode) and not any(ch in str(objects) for ch in "\r\n"), RETAINED)
    return str(objects)


def _base_tree(repository, base: str, inventory: dict) -> dict[str, str]:
    """{path: mode} of the exact base tree, read through a disposable bare repository whose only link to
    the retained one is an alternate: no config, hooks, refs, index or worktree of the retained repository
    is read or written. Bounded by source._git; the inventory must equal the public pins."""
    try:
        objects = _objects(repository)
        with tempfile.TemporaryDirectory(prefix="gymhub-swebench-task-") as scratch:
            template, bare = Path(scratch) / "template", Path(scratch) / "git"
            template.mkdir()
            env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                   "GIT_TEMPLATE_DIR": str(template), "GIT_TERMINAL_PROMPT": "0"}
            made = subprocess.run(["git", "init", "--bare", "--quiet", str(bare)], env=env, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=30, check=False)
            _need(made.returncode == 0, RETAINED)
            (bare / "objects" / "info" / "alternates").write_text(objects + "\n")
            resolved = source._git(bare, "rev-parse", "--verify", "--end-of-options", base + "^{commit}", limit=4096)
            _need(resolved.decode("ascii").strip() == base, RETAINED)
            raw = source._git(bare, "ls-tree", "-r", "-l", "-z", "--full-tree", base, limit=MAX_TREE_BYTES)
    except (OSError, subprocess.SubprocessError, source.SourceError, UnicodeError):
        raise TaskError(RETAINED) from None
    records = raw.split(b"\0")
    _need(records[-1] == b"" and len(records) - 1 <= source.MAX_FILES, RETAINED)
    modes, total, links, modules = {}, 0, 0, 0
    try:
        for record in records[:-1]:
            header, name = record.split(b"\t", 1)
            mode, kind, _oid, size = header.decode("ascii").split()
            path = source._path(name)
            if mode in ("100644", "100755") and kind == "blob":
                modes[path] = mode
                total += int(size)
            elif mode == "120000" and kind == "blob":
                links += 1
            elif mode == "160000" and kind == "commit":
                modules += 1
            else:
                raise TaskError(RETAINED)
    except (ValueError, UnicodeError, source.SourceError):
        raise TaskError(RETAINED) from None
    _need({"regular_blobs": len(modes), "bytes": total, "symlinks": links, "submodules": modules} == inventory, RETAINED)
    return modes


def admit(repository, task: dict, config: dict, patch: bytes, *, task_version_id: str) -> dict:
    """Manifest-bound admission. The caller supplies only the trusted retained object database, the
    admitted task version and the patch; paths, base and limits all come from the validated task. Every
    changed path must be an exact allowlist member present at the base as a mode-100644 blob (deleting
    one is allowed; `F` -> `F/x` is not). The unchanged validate_patch does the Git parsing."""
    _need(_hex(c.TASK_ID, task_version_id), VERSION)
    config = task_config(task, config)
    task = c.task_manifest(task)
    _need(c.task_id(task) == task_version_id, VERSION)
    terms = task["artifact"]
    modes = _base_tree(repository, terms["base_revision"], config["instance"]["source"])
    allowed = source.allowed_paths([(path, mode, "") for path, mode in modes.items()])
    _need(allowed == terms["paths"], RETAINED)
    artifact = sb.validate_patch(repository, terms["base_revision"], patch, allowed_paths=list(allowed),
                                 max_bytes=terms["max_bytes"], max_files=terms["max_files"])
    members = set(allowed)
    for path in artifact["paths"]:
        if path not in members or modes.get(path) != "100644":
            raise sb.InvalidPatch(MEMBERSHIP)
    return artifact


def _read(path, cap: int) -> bytes:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        _need(stat.S_ISREG(info.st_mode) and info.st_size <= cap, SOURCE)
        data = bytearray()
        while len(data) <= cap:
            chunk = os.read(fd, cap + 1 - len(data))
            if not chunk:
                break
            data += chunk
        _need(len(data) <= cap, SOURCE)
        return bytes(data)
    finally:
        os.close(fd)


def recipe_digests() -> dict:
    """sha256 of each RECIPE_FILES module as it is on disk (what the CLI binds; not an attestation)."""
    here = Path(__file__).parent
    try:
        return {name: "sha256:" + hashlib.sha256(_read(here / name, MAX_RECIPE_FILE_BYTES)).hexdigest()
                for name in RECIPE_FILES}
    except (OSError, TaskError):
        raise TaskError(RECIPE) from None


def _json(data: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _need(key not in result, SOURCE)
            result[key] = value
        return result

    def refuse(_value):
        raise TaskError(SOURCE)

    try:
        value = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=unique, parse_float=refuse,
                           parse_constant=refuse)
    except (ValueError, UnicodeError, RecursionError):
        raise TaskError(SOURCE) from None
    _need(type(value) is dict, SOURCE)
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gymhub.envtasks.benchmarks.swebench_task",
                                     description="Print the validated SWE-bench task manifest, config and task ID.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--allowed-paths", required=True)
    parser.add_argument("--instance", required=True)
    parser.add_argument("--wall-sec", required=True)
    args = parser.parse_args(argv)
    try:
        _need(re.fullmatch(r"[1-9][0-9]{0,5}", args.wall_sec) is not None, WALL)
        pins = _json(_read(args.source, MAX_SOURCE_BYTES))
        allowed = _read(args.allowed_paths, MAX_ALLOWED_BYTES)
        config, paths = _build(_select(pins, args.instance), allowed, recipe_digests())
        manifest = _manifest(config, paths, int(args.wall_sec))
        output = c.canonical_json({"task_id": c.task_id(manifest), "manifest": manifest, "config": config})
    except TaskError as exc:
        print(f"swebench_task: refused: {exc}", file=sys.stderr)
        return 2
    except (c.ContractError, OSError, ValueError):
        print("swebench_task: refused: invalid input", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output + b"\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
