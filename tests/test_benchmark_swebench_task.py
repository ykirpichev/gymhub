"""The first-class SWE-bench task envelope: public pins only, invented repositories, no Docker or network."""

import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import swebench as sb
from gymhub.envtasks.benchmarks import swebench_task as t

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/swe-bench"
SOURCE_FILE = EXAMPLES / "source.json"
ALLOWED_FILE = EXAMPLES / "sympy__sympy-20590.allowed-paths.txt"
PUBLIC = json.loads(SOURCE_FILE.read_bytes())
ALLOWED = ALLOWED_FILE.read_bytes()
GOLDEN = json.loads((ROOT / "tests/fixtures/swebench_task/golden.json").read_bytes())
# Invented, trusted recipe metadata: the golden identity must not move when unrelated code is edited.
RECIPE = {name: "sha256:" + hashlib.sha256(b"invented recipe " + name.encode()).hexdigest() for name in t.RECIPE_FILES}
ID = "sympy__sympy-20590"


def build(src=None, allowed=ALLOWED, wall=3600, recipe=RECIPE):
    src = PUBLIC if src is None else src
    config = t.grading_config(src, allowed, instance_id=ID, recipe=recipe)
    return t.task_manifest(src, allowed, instance_id=ID, wall_sec=wall, recipe=recipe), config


def changed(edit, src=None):
    value = copy.deepcopy(PUBLIC if src is None else src)
    edit(value)
    return value


def inst(src):
    return src["instances"][0]


def set_path(value, path, item):
    *parents, last = path.split(".")
    for key in parents:
        value = value[int(key)] if key.isdigit() else value[key]
    value[last] = item


# --- identity ---------------------------------------------------------------------------------------------

def test_golden_identity_from_public_pins_and_invented_recipe():
    manifest, config = build()
    assert {"task_id": c.task_id(manifest), "config_digest": manifest["verifier"]["config_digest"],
            "task_digest": manifest["task_digest"]} == {k: GOLDEN[k] for k in ("task_id", "config_digest", "task_digest")}
    assert manifest["verifier"] == {"harness": "swebench-official-run-instance", "revision": sb.HARNESS_REVISION,
        "image": "swebench/sweb.eval.x86_64.sympy_1776_sympy-20590@sha256:"
                 "bcdff110a35d19a6838fde5f678d1b5103610234bd034e5703df46878aad3b63",
        "config_digest": c.digest(config), "capability": "benchmark/git_patch@1"}
    # 5 staging steps x 300 s + 12 execs x 120 s + 1800 s eval + 120 s management (pre-staged attempt only).
    assert manifest["environment"]["limits"] == {"wall_sec": 3600, "verify_sec": 4860}
    assert manifest["environment"]["resources"] == {"cpus": 2, "memory_mb": 6144, "storage_mb": 2304, "gpus": 0}
    assert manifest["environment"]["image"] == manifest["verifier"]["image"]
    assert manifest["artifact"]["kind"] == "git_patch" and len(manifest["artifact"]["paths"]) == 706
    assert (manifest["artifact"]["max_bytes"], manifest["artifact"]["max_files"]) == (sb.MAX_PATCH_BYTES, sb.MAX_PATCH_FILES)
    assert ("\n".join(manifest["artifact"]["paths"]) + "\n").encode() == ALLOWED
    assert config["execution"]["solver_environment"] == "undeclared" and config["execution"]["status"] == "disabled"
    assert set(config["execution"]["outside_verify_sec"]) == {"billing", "host_preparation", "image_pull", "physical_stop"}
    assert config["dataset"]["license"] == "unspecified" and config["licenses"]["dataset"] == "unspecified"
    assert build() == build()


def test_license_text_never_claims_a_dataset_license_or_redistribution_right():
    manifest, config = build()
    text = manifest["benchmark"]["license"]
    assert "BSD-3-Clause" in text and "MIT" in text and "no license declared" in text
    assert "grants no right to redistribute" in text and "CC-BY" not in text
    assert config["licenses"] == {"target": "BSD-3-Clause", "harness": "MIT", "dataset": "unspecified",
                                  "problem_text": "not_included_not_licensed"}


def test_record_holds_public_pins_only():
    manifest, config = build()
    text = c.canonical_json({"m": manifest, "c": config}).decode()
    for absent in ("problem_statement", "test_patch", "FAIL_TO_PASS", "PASS_TO_PASS", "hints_text", "note",
                   "httpbin", "statements", "dataset_tag", "latest"):
        assert absent not in text


DISPLAY = [
    lambda s: s.update(note="reworded"),
    lambda s: s["rejected"].update(other__case="reason"),
    lambda s: s["harness"]["readme"]["statements"].append("another line"),
    lambda s: inst(s)["allowed_paths"].update(rule="reworded rule"),
    lambda s: inst(s)["image"].update(dataset_tag="v2"),
]


@pytest.mark.parametrize("edit", DISPLAY)
def test_display_only_changes_keep_identity(edit):
    assert c.task_id(build(changed(edit))[0]) == GOLDEN["task_id"]


SEMANTIC = [
    lambda s: s["dataset"].update(sha256="0" * 64),
    lambda s: s["dataset"].update(bytes=2702171),
    lambda s: s["dataset"].update(revision="1" * 40),
    lambda s: s["dataset"]["card"].update(sha256="0" * 64),
    lambda s: s["harness"]["files"].update({"swebench/types.py": "0" * 64}),
    lambda s: s["harness"]["license"].update(bytes=1160),
    lambda s: s["harness"]["readme"].update(sha256="0" * 64),
    lambda s: inst(s)["image"].update(platform_digest="sha256:" + "1" * 64),
    lambda s: inst(s)["image"].update(index_digest="sha256:" + "1" * 64),
    lambda s: inst(s)["image"].update(compressed_layer_bytes=1),
    lambda s: inst(s)["image"]["source_use_policy"].update(mode_widenings=1757),
    lambda s: inst(s)["verifier_test_counts"].update(baseline=20),
    lambda s: inst(s)["source"].update(bytes=32985400),
    lambda s: inst(s)["license"].update(sha256="0" * 64),
    lambda s: inst(s).update(environment_setup_commit="2" * 40),
    lambda s: inst(s).update(version="1.8"),
]


@pytest.mark.parametrize("edit", SEMANTIC)
def test_every_bound_pin_changes_identity(edit):
    manifest, config = build(changed(edit))
    assert c.task_id(manifest) != GOLDEN["task_id"]
    assert t.task_config(manifest, config) == config


def test_wall_sec_and_recipe_change_identity_and_recipe_is_bound_not_verified():
    other = dict(RECIPE, **{"swebench_transport.py": "sha256:" + "2" * 64})
    ids = {c.task_id(build()[0]), c.task_id(build(wall=7200)[0]), c.task_id(build(recipe=other)[0])}
    assert len(ids) == 3
    manifest, config = build(recipe=other)
    assert t.task_config(manifest, config)["recipe"] == other


# --- refusals ---------------------------------------------------------------------------------------------

REFUSED = {
    "arm64": lambda s: inst(s)["image"].update(platform="linux/arm64"),
    "tag_only_digest": lambda s: inst(s)["image"].update(platform_digest="latest"),
    "same_digests": lambda s: inst(s)["image"].update(platform_digest=inst(s)["image"]["index_digest"]),
    "policy_digest": lambda s: inst(s)["image"]["source_use_policy"].update(config_digest="sha256:" + "1" * 64),
    "policy_id": lambda s: inst(s)["image"]["source_use_policy"].update(id="other@1"),
    "policy_base_with_widenings": lambda s: inst(s)["image"]["source_use_policy"].update(head_relation="base"),
    "policy_widenings_over_blobs": lambda s: inst(s)["image"]["source_use_policy"].update(mode_widenings=1829),
    "image_repository": lambda s: inst(s)["image"].update(repository="swebench/other"),
    "conda_env": lambda s: inst(s)["image"].update(conda_env="/opt/other"),
    "harness_revision": lambda s: s["harness"].update(revision="0" * 40),
    "harness_tag": lambda s: s["harness"].update(tag="v5.0.2"),
    "harness_file_missing": lambda s: s["harness"]["files"].pop("swebench/types.py"),
    "harness_file_extra": lambda s: s["harness"]["files"].update({"swebench/extra.py": "0" * 64}),
    "harness_license": lambda s: s["harness"]["license"].update(spdx="Apache-2.0"),
    "harness_license_url": lambda s: s["harness"]["license"].update(url="https://example.invalid/LICENSE"),
    "dataset_license_declared": lambda s: s["dataset"]["card"].update(license_field="MIT"),
    "dataset_public": lambda s: s["dataset"].update(access="public"),
    "dataset_other": lambda s: s["dataset"].update(repository="SWE-bench/SWE-bench"),
    "dataset_split": lambda s: s["dataset"].update(split="dev"),
    "instance_other": lambda s: inst(s).update(instance_id="sympy__sympy-1"),
    "two_instances": lambda s: s["instances"].append(copy.deepcopy(inst(s))),
    "target_license": lambda s: inst(s)["license"].update(spdx="MIT"),
    "partial_license": lambda s: inst(s)["license"].update(retain_entire_file=False),
    "license_url": lambda s: inst(s)["license"].update(url="https://example.invalid/LICENSE"),
    "symlinks": lambda s: inst(s)["source"].update(symlinks=1),
    "submodules": lambda s: inst(s)["source"].update(submodules=1),
    "bool_count": lambda s: inst(s)["source"].update(symlinks=False),
    "no_target_test": lambda s: inst(s)["verifier_test_counts"].update(target=0),
    "short_base": lambda s: inst(s).update(base_commit="abc"),
    "allowed_file": lambda s: inst(s)["allowed_paths"].update(file="other.txt"),
    "allowed_count": lambda s: inst(s)["allowed_paths"].update(count=705),
    "allowed_sha": lambda s: inst(s)["allowed_paths"].update(sha256="0" * 64),
    "allowed_max_entries": lambda s: inst(s)["allowed_paths"].update(max_entries=705),
    "extra_key": lambda s: s.update(qualified=True),
    "missing_key": lambda s: s.pop("rejected"),
    "schema": lambda s: s.update(schema="gymhub-swebench-source@2"),
    "profile_status": lambda s: s["proposed_profile"].update(status="frozen"),
    "profile_name": lambda s: s["proposed_profile"].update(name="swebench-cpu@2"),
    "profile_memory": lambda s: s["proposed_profile"]["container"].update(memory_mib=4096),
    "profile_memory_text": lambda s: s["proposed_profile"]["container"].update(memory_mib="6144"),
    "profile_cpus": lambda s: s["proposed_profile"]["container"].update(cpus="2.0"),
    "profile_tmpfs_swapped": lambda s: s["proposed_profile"]["container"]["tmpfs_mib"].update(env=256, testbed=1536),
    "profile_uid": lambda s: s["proposed_profile"]["container"].update(uid=0),
    "profile_swap": lambda s: s["proposed_profile"]["container"].update(swap_mib=1),
    "host_stage": lambda s: s["proposed_profile"]["host"].update(stage_fs_mib=2048),
    "host_env_tar": lambda s: s["proposed_profile"]["host"].update(env_tar_max_bytes=2**32),
    "host_concurrency": lambda s: s["proposed_profile"]["host"].update(concurrency=2),
    "host_extra": lambda s: s["proposed_profile"]["host"].update(gpus=0),
}


@pytest.mark.parametrize("edit", REFUSED.values(), ids=REFUSED.keys())
def test_unsupported_source_refused_with_constant_error(edit):
    with pytest.raises(t.TaskError) as error:
        build(changed(edit))
    assert str(error.value) in {t.SOURCE, t.ALLOWED}


def test_reduced_hostile_profile_is_not_a_task_profile():
    reduced = {"cpus": "2", "memory_mib": 1536, "pids": 64, "tmpfs_mib": {"env": 768, "testbed": 256, "tmp": 128},
               "eval_wall_sec": 120, "exec_wall_sec": 30, "stage_wall_sec": 60}
    with pytest.raises(t.TaskError, match=t.SOURCE):
        build(changed(lambda s: s["proposed_profile"]["container"].update(reduced)))


@pytest.mark.parametrize("wall", [0, -1, 86401, True, 3600.0, "3600", None])
def test_solver_wall_sec_is_explicit_bounded_integer(wall):
    with pytest.raises(t.TaskError, match=t.WALL):
        t.task_manifest(PUBLIC, ALLOWED, instance_id=ID, wall_sec=wall, recipe=RECIPE)


@pytest.mark.parametrize("recipe", [{}, dict(RECIPE, extra="sha256:" + "0" * 64),
                                    dict(RECIPE, **{"swebench.py": "0" * 64}), None])
def test_recipe_metadata_shape_is_exact(recipe):
    with pytest.raises(t.TaskError):
        build(recipe=recipe)


def lines_with(text):
    """Allowed-path bytes plus the source pins rewritten to match them, so only the semantic checks can refuse."""
    data = text if type(text) is bytes else text.encode()
    src = changed(lambda s: inst(s)["allowed_paths"].update(
        sha256=hashlib.sha256(data).hexdigest(), count=len(data.split(b"\n")) - (1 if data.endswith(b"\n") else 0)))
    return src, data


BASE_LINES = ALLOWED.decode().splitlines()
ALLOWED_REFUSALS = {
    "no_final_newline": ALLOWED[:-1],
    "crlf": ALLOWED.replace(b"\n", b"\r\n"),
    "unsorted": ("\n".join([BASE_LINES[1], BASE_LINES[0], *BASE_LINES[2:]]) + "\n"),
    "duplicate": ("\n".join([BASE_LINES[0], *BASE_LINES]) + "\n"),
    "test_file": ("\n".join(sorted(BASE_LINES + ["sympy/core/tests/test_basic.py"])) + "\n"),
    "conftest": ("\n".join(sorted(BASE_LINES + ["sympy/conftest.py"])) + "\n"),
    "outside_rule": ("\n".join(sorted(BASE_LINES + ["setup.py"])) + "\n"),
    "dotdot": ("\n".join(sorted(BASE_LINES + ["sympy/../x.py"])) + "\n"),
    "git_metadata": ("\n".join(sorted(BASE_LINES + ["sympy/.git/x.py"])) + "\n"),
    "empty_line": ("\n" + "\n".join(BASE_LINES) + "\n"),
    "invalid_utf8": ALLOWED + b"sympy/\xff.py\n",
    "bom": b"\xef\xbb\xbf" + ALLOWED,
}


@pytest.mark.parametrize("data", ALLOWED_REFUSALS.values(), ids=ALLOWED_REFUSALS.keys())
def test_allowlist_bytes_are_checked_semantically_not_just_by_digest(data):
    src, data = lines_with(data)
    with pytest.raises(t.TaskError, match=t.ALLOWED):
        build(src, data)


def test_allowlist_must_match_its_pins():
    with pytest.raises(t.TaskError, match=t.ALLOWED):
        build(allowed=ALLOWED.replace(b"sympy/abc.py\n", b"sympy/abd.py\n"))
    with pytest.raises(t.TaskError, match=t.ALLOWED):
        build(allowed=b"")


# --- accessor ---------------------------------------------------------------------------------------------

def test_accessor_rebuilds_and_returns_normalized_config():
    manifest, config = build()
    assert t.task_config(manifest, config) == config
    assert t.task_config(manifest, json.loads(json.dumps(config))) == config
    other_wall, _ = build(wall=7200)
    assert t.task_config(other_wall, config) == config


MANIFEST_EDITS = {
    "harness": ("verifier.harness", "harbor-test-sh"),
    "revision": ("verifier.revision", "0" * 40),
    "index_image": ("verifier.image", "swebench/sweb.eval.x86_64.sympy_1776_sympy-20590@sha256:"
                    "3a282752833ce34730ee0621e22033501c993f45742775ca57f04c9ff27178a0"),
    "environment_image": ("environment.image", "example/solver@sha256:" + "1" * 64),
    "verify_sec": ("environment.limits.verify_sec", 4861),
    "storage": ("environment.resources.storage_mb", 8192),
    "memory": ("environment.resources.memory_mb", 4096),
    "cpus": ("environment.resources.cpus", 4),
    "arm64": ("environment.architecture", "arm64"),
    "max_files_over_cap": ("artifact.max_files", sb.MAX_PATCH_FILES + 1),
    "max_files_under": ("artifact.max_files", 1),
    "max_bytes_over_cap": ("artifact.max_bytes", sb.MAX_PATCH_BYTES + 1),
    "base": ("artifact.base_revision", "0" * 40),
    "license_text": ("benchmark.license", "CC-BY-4.0, redistribution permitted"),
    "source_url": ("benchmark.source_url", "https://example.invalid/"),
    "release": ("benchmark.release", "SWE-bench/SWE-bench_Lite@main/test"),
    "task_digest": ("task_digest", "sha256:" + "0" * 64),
    "wall_over": ("environment.limits.wall_sec", 86401),
}


@pytest.mark.parametrize("path,value", MANIFEST_EDITS.values(), ids=MANIFEST_EDITS.keys())
def test_accessor_refuses_any_manifest_not_rebuilt_from_config(path, value):
    manifest, config = build()
    set_path(manifest, path, value)
    c.task_manifest(manifest)  # still a schema-valid git_patch task: only the binding refuses it
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(manifest, config)


def test_accessor_refuses_a_path_removed_from_the_task():
    manifest, config = build()
    manifest["artifact"]["paths"] = manifest["artifact"]["paths"][1:]
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(manifest, config)


CONFIG_EDITS = {
    "qualified_solver": ("execution.solver_environment", "qualified_solver_image"),
    "enabled": ("execution.status", "enabled"),
    "qualified_runtime": ("execution.runtime_qualification", "qualified"),
    "verify_window": ("execution.outside_verify_sec", ["billing"]),
    "dataset_license": ("licenses.dataset", "MIT"),
    "dataset_block_license": ("dataset.license", "MIT"),
    "verify_sec": ("grading.verify_sec", 4861),
    "post_eval": ("grading.post_eval", "requested"),
    "profile": ("profile.container.memory_mib", 4096),
    "host": ("profile.host.work_fs_mib", 4096),
    "status": ("profile.status", "qualified"),
    "allowed_rule": ("allowed_paths.rule", "anything@1"),
    "extra": ("qualified", True),
    "schema": ("schema", 2),
}


@pytest.mark.parametrize("path,value", CONFIG_EDITS.values(), ids=CONFIG_EDITS.keys())
def test_accessor_refuses_forged_config_even_with_matching_digest(path, value):
    manifest, config = build()
    set_path(config, path, value)
    manifest["verifier"]["config_digest"] = c.digest(config)  # a self-consistent forgery
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(manifest, config)


@pytest.mark.parametrize("config", [None, [], "config", {"schema": 1}])
def test_accessor_refuses_non_configs(config):
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(build()[0], config)


def test_accessor_refuses_foreign_git_patch_task_with_unrelated_verifier():
    manifest, config = build()
    foreign = copy.deepcopy(manifest)
    foreign["verifier"].update(harness="other-harness", config_digest="sha256:" + "5" * 64)
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(foreign, config)
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(c.task_manifest(dict(manifest, artifact=dict(manifest["artifact"], kind="snapshot", base_revision="",
            ), verifier=dict(manifest["verifier"], capability="benchmark/snapshot@1"))), config)


# --- admission against a retained invented base ------------------------------------------------------------

def git(repo, *args, **kwargs):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE, **kwargs)


FILES = {"sympy/__init__.py": "name = 'sympy'\n", "sympy/core/a.py": "value = 1\n", "sympy/core/b.py": "other = 2\n",
         "sympy/core/tests/test_a.py": "hidden = 3\n", "sympy/conftest.py": "fixture = 4\n",
         "sympy/run.py": "print(5)\n", "setup.py": "setup = 6\n", "LICENSE": "invented\n"}
EXPECTED_ALLOWED = ["sympy/__init__.py", "sympy/core/a.py", "sympy/core/b.py"]


def make_repo(root, files=FILES, link=False):
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "--quiet")
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    (repo / "sympy/run.py").chmod(0o755)
    if link:
        (repo / "sympy/link.py").symlink_to("core/a.py")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "base")
    return repo, git(repo, "rev-parse", "HEAD").decode().strip()


def synthetic(base, allowed=EXPECTED_ALLOWED, files=FILES, blobs=None):
    data = ("\n".join(allowed) + "\n").encode()
    def edit(s):
        i = inst(s)
        i.update(base_commit=base, environment_setup_commit=base)
        i["license"]["url"] = f"https://raw.githubusercontent.com/sympy/sympy/{base}/LICENSE"
        i["source"].update(regular_blobs=len(files) if blobs is None else blobs,
                           bytes=sum(len(v.encode()) for v in files.values()))
        i["allowed_paths"].update(count=len(allowed), sha256=hashlib.sha256(data).hexdigest())
        i["image"]["source_use_policy"].update(mode_widenings=1)
    src = changed(edit)
    manifest, config = build(src, data)
    return manifest, config, c.task_id(manifest)


@pytest.fixture
def retained(tmp_path):
    repo, base = make_repo(tmp_path)
    manifest, config, identity = synthetic(base)
    assert manifest["artifact"]["paths"] == EXPECTED_ALLOWED
    return repo, manifest, config, identity


def diff(*parts):
    return "".join(parts).encode()


def modify(path, before, after):
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-{before}+{after}"


def delete(path, before):
    return f"diff --git a/{path} b/{path}\ndeleted file mode 100644\n--- a/{path}\n+++ /dev/null\n@@ -1 +0,0 @@\n-{before}"


def create(path, after):
    return f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+{after}"


def state(repo):
    files = {str(p.relative_to(repo)): p.read_bytes() for p in repo.rglob("*") if p.is_file() and not p.is_symlink()}
    return files, git(repo, "status", "--porcelain", "--untracked-files=all"), git(repo, "show-ref")


ACCEPTED = {
    "modify": (diff(modify("sympy/core/a.py", "value = 1\n", "value = 9\n")), ["sympy/core/a.py"]),
    "delete": (diff(delete("sympy/core/a.py", "value = 1\n")), ["sympy/core/a.py"]),
    "delete_recreate": (diff(delete("sympy/core/a.py", "value = 1\n"), create("sympy/core/a.py", "value = 7\n")),
                        ["sympy/core/a.py"]),
    "two_files": (diff(modify("sympy/__init__.py", "name = 'sympy'\n", "name = 'x'\n"),
                       modify("sympy/core/b.py", "other = 2\n", "other = 3\n")), ["sympy/__init__.py", "sympy/core/b.py"]),
    "empty": (b"", []),
}


@pytest.mark.parametrize("patch,paths", ACCEPTED.values(), ids=ACCEPTED.keys())
def test_admits_existing_file_changes_and_leaves_source_untouched(retained, patch, paths):
    repo, manifest, config, identity = retained
    before = state(repo)
    artifact = t.admit(repo, manifest, config, patch, task_version_id=identity)
    assert artifact["paths"] == paths and artifact["base_revision"] == manifest["artifact"]["base_revision"]
    assert state(repo) == before


def test_prefix_escape_from_deleted_file_is_refused_although_validate_patch_accepts_it(retained):
    repo, manifest, config, identity = retained
    escape = diff(delete("sympy/core/a.py", "value = 1\n"), create("sympy/core/a.py/x.py", "escape = 1\n"))
    # Regression proof: the unchanged adapter's prefix rule alone would admit the new file.
    loose = sb.validate_patch(repo, manifest["artifact"]["base_revision"], escape, allowed_paths=EXPECTED_ALLOWED)
    assert "sympy/core/a.py/x.py" in loose["paths"]
    before = state(repo)
    with pytest.raises(sb.InvalidPatch, match=t.MEMBERSHIP):
        t.admit(repo, manifest, config, escape, task_version_id=identity)
    assert state(repo) == before


REJECTED = {
    "new_file": diff(create("sympy/core/c.py", "new = 1\n")),
    "test_file": diff(modify("sympy/core/tests/test_a.py", "hidden = 3\n", "hidden = 0\n")),
    "conftest": diff(modify("sympy/conftest.py", "fixture = 4\n", "fixture = 0\n")),
    "executable": diff(modify("sympy/run.py", "print(5)\n", "print(0)\n")),
    "outside": diff(modify("setup.py", "setup = 6\n", "setup = 0\n")),
    "rename_out": diff(delete("sympy/core/a.py", "value = 1\n"), create("sympy/core/z.py", "value = 1\n")),
    "oversized": b"x" * (sb.MAX_PATCH_BYTES + 1),
    "not_applying": diff(modify("sympy/core/a.py", "value = 5\n", "value = 6\n")),
}


@pytest.mark.parametrize("patch", REJECTED.values(), ids=REJECTED.keys())
def test_refuses_paths_outside_the_existing_file_allowlist(retained, patch):
    repo, manifest, config, identity = retained
    before = state(repo)
    with pytest.raises(sb.InvalidPatch):
        t.admit(repo, manifest, config, patch, task_version_id=identity)
    assert state(repo) == before


def test_admission_requires_the_exact_admitted_task_version(retained):
    repo, manifest, config, identity = retained
    patch = diff(modify("sympy/core/a.py", "value = 1\n", "value = 9\n"))
    for wrong in ("bt_" + "0" * 64, identity.upper(), "sympy__sympy-20590", None):
        with pytest.raises(t.TaskError, match=t.VERSION):
            t.admit(repo, manifest, config, patch, task_version_id=wrong)
    public, public_config = build()
    with pytest.raises(t.TaskError, match=t.CONFIG):  # a valid config, but not this task's
        t.admit(repo, manifest, public_config, patch, task_version_id=identity)
    with pytest.raises(t.TaskError, match=t.VERSION):  # the public task is bound, but not the admitted one
        t.admit(repo, public, public_config, patch, task_version_id=identity)


def test_retained_base_must_match_the_public_inventory_and_rule(tmp_path):
    repo, base = make_repo(tmp_path)
    patch = diff(modify("sympy/core/a.py", "value = 1\n", "value = 9\n"))
    cases = [synthetic(base, blobs=len(FILES) + 1),                       # inventory count differs
             synthetic(base, allowed=EXPECTED_ALLOWED[:2]),                # rule yields more than the task lists
             synthetic("1" * 40)]                                          # base absent from the object database
    for manifest, config, identity in cases:
        with pytest.raises(t.TaskError, match=t.RETAINED):
            t.admit(repo, manifest, config, patch, task_version_id=identity)


def test_symlink_at_base_is_refused(tmp_path):
    repo, base = make_repo(tmp_path, link=True)
    manifest, config, identity = synthetic(base)
    with pytest.raises(t.TaskError, match=t.RETAINED):
        t.admit(repo, manifest, config, b"", task_version_id=identity)


def test_linked_worktree_or_missing_repository_is_not_retained_source(retained, tmp_path):
    repo, manifest, config, identity = retained
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "--quiet", "--detach", str(linked), manifest["artifact"]["base_revision"])
    for where in (linked, tmp_path / "absent"):
        with pytest.raises(t.TaskError, match=t.RETAINED):
            t.admit(where, manifest, config, b"", task_version_id=identity)


def test_retained_repository_config_and_hooks_are_not_used(retained):
    repo, manifest, config, identity = retained
    marker = repo.parent / "hook-ran"
    hook = repo / ".git/hooks/post-checkout"
    hook.write_text(f"#!/bin/sh\ntouch {marker}\n")
    hook.chmod(0o755)
    git(repo, "config", "core.fsmonitor", f"touch {marker}")
    patch = diff(modify("sympy/core/a.py", "value = 1\n", "value = 9\n"))
    assert t.admit(repo, manifest, config, patch, task_version_id=identity)["paths"] == ["sympy/core/a.py"]
    assert not marker.exists()


# --- CLI and recipe ---------------------------------------------------------------------------------------

def cli(*args, env=None):
    argv = ["--source", str(SOURCE_FILE), "--allowed-paths", str(ALLOWED_FILE), "--instance", ID, "--wall-sec", "3600"]
    argv = list(args) or argv
    return subprocess.run([sys.executable, "-m", "gymhub.envtasks.benchmarks.swebench_task", *argv],
                          cwd=ROOT, capture_output=True, timeout=120,
                          env={"PATH": os.defpath, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})


def test_cli_is_deterministic_canonical_and_binds_actual_recipe():
    first, second = cli(), cli()
    assert first.returncode == 0 and first.stdout == second.stdout and not first.stderr
    value = json.loads(first.stdout)
    assert c.canonical_json(value) + b"\n" == first.stdout and set(value) == {"task_id", "manifest", "config"}
    on_disk = {name: "sha256:" + hashlib.sha256((ROOT / "gymhub/envtasks/benchmarks" / name).read_bytes()).hexdigest()
               for name in t.RECIPE_FILES}
    assert value["config"]["recipe"] == on_disk
    assert value["task_id"] == c.task_id(value["manifest"])
    assert t.task_config(value["manifest"], value["config"]) == value["config"]
    assert value["manifest"] == build(recipe=on_disk)[0]


def test_recipe_covers_every_benchmarks_module_this_path_imports():
    program = ("import sys; import gymhub.envtasks.benchmarks.swebench_task, gymhub.envtasks.benchmarks.swebench_transport;"
               "print('\\n'.join(m.__file__ for n, m in sys.modules.items() if n.startswith('gymhub.envtasks.benchmarks')))")
    listed = subprocess.run([sys.executable, "-c", program], cwd=ROOT, capture_output=True, timeout=120, check=True,
                            env={"PATH": os.defpath, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    package = ROOT / "gymhub/envtasks/benchmarks"
    loaded = {str(Path(p).relative_to(package)) for p in listed.stdout.decode().split()}
    assert loaded <= set(t.RECIPE_FILES)


def test_cli_reads_only_its_two_inputs_and_recipe_files_without_network_or_processes(monkeypatch, capsysbinary):
    opened = []
    real_open = os.open
    def record(path, *args, **kwargs):
        opened.append(Path(path).resolve())
        return real_open(path, *args, **kwargs)
    def forbidden(*args, **kwargs):
        raise AssertionError("no network or subprocess")
    monkeypatch.setattr(t.os, "open", record)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    assert t.main(["--source", str(SOURCE_FILE), "--allowed-paths", str(ALLOWED_FILE), "--instance", ID,
                   "--wall-sec", "3600"]) == 0
    package = ROOT / "gymhub/envtasks/benchmarks"
    assert set(opened) <= {SOURCE_FILE, ALLOWED_FILE} | {package / name for name in t.RECIPE_FILES}
    assert json.loads(capsysbinary.readouterr().out)["task_id"] == c.task_id(build(recipe=t.recipe_digests())[0])


def test_cli_refuses_unsafe_or_malformed_inputs_with_constant_output(tmp_path):
    source_text = SOURCE_FILE.read_text()
    link = tmp_path / "link.json"
    link.symlink_to(SOURCE_FILE)
    fifo = tmp_path / "fifo.json"
    os.mkfifo(fifo)
    big = tmp_path / "big.txt"
    with big.open("wb") as handle:
        handle.truncate(t.MAX_ALLOWED_BYTES + 1)
    files = {"duplicate": '{"schema": 1, ' + source_text.strip()[1:],
             "nan": source_text.replace('"bytes": 2702170', '"bytes": NaN'),
             "float": source_text.replace('"bytes": 2702170', '"bytes": 2702170.0'),
             "not_object": "[]", "not_utf8": None}
    sources = [link, fifo, tmp_path, tmp_path / "absent.json"]
    for name, text in files.items():
        path = tmp_path / (name + ".json")
        path.write_bytes(b"\xff{}" if text is None else text.encode())
        sources.append(path)
    runs = [cli("--source", str(path), "--allowed-paths", str(ALLOWED_FILE), "--instance", ID, "--wall-sec", "3600")
            for path in sources]
    runs.append(cli("--source", str(SOURCE_FILE), "--allowed-paths", str(big), "--instance", ID, "--wall-sec", "3600"))
    runs += [cli("--source", str(SOURCE_FILE), "--allowed-paths", str(ALLOWED_FILE), "--instance", ID, "--wall-sec", wall)
             for wall in ("0", "+5", "1.5", "086400", "86401", " 60", "1e3")]
    runs.append(cli("--source", str(SOURCE_FILE), "--allowed-paths", str(ALLOWED_FILE), "--instance", "x", "--wall-sec", "60"))
    for run in runs:
        assert run.returncode == 2 and run.stdout == b""
        message = run.stderr.decode()
        assert message.startswith("swebench_task: refused: ") and str(tmp_path) not in message
        assert message.count("\n") == 1


@pytest.mark.parametrize("recompute_digest", [False, True])
def test_accessor_rejects_boolean_schema_without_coercion(recompute_digest):
    manifest, config = build()
    config["schema"] = True  # Python equality alone treats this as the integer schema 1
    if recompute_digest:
        manifest["verifier"]["config_digest"] = c.digest(config)
    with pytest.raises(t.TaskError, match=t.CONFIG):
        t.task_config(manifest, config)
