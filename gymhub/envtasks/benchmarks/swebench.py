"""SWE-bench artifact boundary and pinned official-report mapping; no executor.

Git parses the patch into an isolated index/object directory at the exact trusted base. No
participant repository files, hooks, filters or tests are executed. A task host still must
isolate and bound the actual official harness, authenticate its report and retain artifacts.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from . import contracts as c

HARNESS_TAG = "v5.0.1"
HARNESS_REVISION = "87ab1f6ced28f75ba73ca899dc759b019310944a"
MAX_PATCH_BYTES = 1024 * 1024
MAX_PATCH_FILES = 100
MAX_REPORT_BYTES = 1024 * 1024
INSTANCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*__[A-Za-z0-9][A-Za-z0-9_.-]*-[0-9]+\Z")


class InvalidPatch(c.ContractError):
    pass


class InvalidReport(c.ContractError):
    pass


def _path(value):
    if (type(value) is not str or not value or len(value.encode("utf-8")) > 4095
            or any(part in ("", ".", "..") or part.lower() in {".git", ".gitattributes", ".gitmodules"} for part in value.split("/"))
            or "\\" in value or any(not char.isprintable() for char in value)
            or value != value.strip()):
        raise InvalidPatch("patch paths must be literal relative paths outside Git metadata")
    return value


def validate_patch(repository, base_revision, patch, *, allowed_paths, max_bytes=MAX_PATCH_BYTES,
                   max_files=MAX_PATCH_FILES, timeout=5):
    """Validate a UTF-8 textual patch against a trusted pinned Git object database.

    The source worktree/index/object database are unchanged. The returned tree digest belongs
    to a disposable index, not a runnable workspace. Binary patches, symlinks, submodules,
    executable-mode changes and out-of-scope paths are refused. Renames are checked as a
    deletion plus an addition, so both paths must be allowed. Only the regenerated diff is
    eligible for execution and receipt hashing; ignored input text is never forwarded.
    """
    c._match(c.COMMIT, base_revision, "base revision")
    if (type(max_bytes) is not int or not 1 <= max_bytes <= MAX_PATCH_BYTES
            or type(max_files) is not int or not 1 <= max_files <= MAX_PATCH_FILES
            or type(timeout) is not int or not 1 <= timeout <= 30):
        raise InvalidPatch("patch limits exceed the supported bounds")
    if type(patch) is not bytes or len(patch) > max_bytes or b"\x00" in patch:
        raise InvalidPatch("patch must be bounded textual bytes without NUL")
    if patch and not patch.strip():
        raise InvalidPatch("whitespace-only patches are unsupported; submit an empty patch explicitly")
    try:
        patch.decode("utf-8", "strict")
    except UnicodeError as exc:
        raise InvalidPatch("patch must be UTF-8") from exc
    if b"GIT binary patch" in patch or b"Binary files " in patch:
        raise InvalidPatch("binary patches are unsupported")
    if type(allowed_paths) not in (list, tuple) or not allowed_paths:
        raise InvalidPatch("explicit allowed paths are required")
    roots = tuple(_path(path) for path in allowed_paths)
    git = shutil.which("git")
    if git is None:
        raise InvalidPatch("Git is unavailable")
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"}

    def run(args, *, data=None):
        try:
            completed = subprocess.run([git, *args], input=data, env=env, capture_output=True,
                                       timeout=timeout, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise InvalidPatch("Git validation failed or exceeded its time limit") from exc
        if completed.returncode:
            # Do not leak repository paths, source lines or raw participant patch text.
            raise InvalidPatch("patch does not apply cleanly to the pinned base or Git validation failed")
        return completed.stdout

    common = run(["-C", str(Path(repository).resolve()), "rev-parse", "--path-format=absolute", "--git-common-dir"]).decode().strip()
    objects = str(Path(common) / "objects")
    if "\n" in objects or "\r" in objects:
        raise InvalidPatch("unsupported repository object path")
    with tempfile.TemporaryDirectory(prefix="gymhub-patch-") as scratch:
        root = Path(scratch)
        (root / "template").mkdir()
        env["GIT_TEMPLATE_DIR"] = str(root / "template")
        run(["init", "--bare", "--quiet", "--object-format=" + ("sha256" if len(base_revision) == 64 else "sha1"), str(root / "git")])
        (root / "git/objects/info/alternates").write_text(objects + "\n")
        env["GIT_DIR"] = str(root / "git")
        env["GIT_INDEX_FILE"] = str(root / "index")
        resolved = run(["rev-parse", "--verify", base_revision + "^{commit}"]).decode().strip()
        if resolved != base_revision:
            raise InvalidPatch("base must identify the exact pinned commit")
        run(["read-tree", base_revision])
        if patch.strip():
            run(["apply", "--cached", "--whitespace=nowarn", "-"], data=patch)
        changes = run(["diff-index", "--cached", "--raw", "-z", "--no-renames", base_revision, "--"]).split(b"\x00")
        paths = []
        for index in range(0, len(changes) - 1, 2):
            header, raw_path = changes[index:index + 2]
            try:
                old_mode, new_mode, _old, _new, status = header.decode("ascii").lstrip(":").split()
                path = _path(raw_path.decode("utf-8", "strict"))
            except (UnicodeError, ValueError) as exc:
                raise InvalidPatch("unsupported patch path or Git change record") from exc
            if status not in {"A", "D", "M"} or any(mode not in {"000000", "100644", "100755"} for mode in (old_mode, new_mode)):
                raise InvalidPatch("only regular-file changes are supported")
            if old_mode != new_mode and old_mode != "000000" and new_mode != "000000":
                raise InvalidPatch("file mode changes are unsupported")
            if new_mode == "100755" and old_mode == "000000":
                raise InvalidPatch("new executable files are unsupported")
            if not any(path == allowed or path.startswith(allowed + "/") for allowed in roots):
                raise InvalidPatch("patch modifies a path outside the task allowlist")
            paths.append(path)
            if len(paths) > max_files:
                raise InvalidPatch("patch changes too many files")
        if patch.strip() and not paths:
            raise InvalidPatch("nonempty patch must change an allowed file")
        canonical = run(["diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-renames",
                         "--full-index", "--no-color", "--src-prefix=a/", "--dst-prefix=b/", base_revision, "--"])
        if (len(canonical) > max_bytes or b"\x00" in canonical or b"GIT binary patch" in canonical
                or b"Binary files " in canonical):
            raise InvalidPatch("canonical patch exceeds the textual artifact limits")
        try:
            canonical_text = canonical.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise InvalidPatch("canonical patch must be UTF-8") from exc
        tree = run(["write-tree"]).decode().strip()
    return {"kind": "swebench_patch_artifact", "patch": canonical_text,
            "artifact_digest": "sha256:" + hashlib.sha256(canonical).hexdigest(),
            "submitted_digest": "sha256:" + hashlib.sha256(patch).hexdigest(),
            "base_revision": base_revision, "tree": tree, "paths": sorted(paths), "bytes": len(canonical)}


def prepare_evaluation(instance_id, artifact):
    """Use only the canonical artifact returned by validate_patch (not the raw submission).

    An empty artifact scores failed/zero without invoking upstream, which otherwise skips it.
    The caller must keep this artifact bound to its trusted validation/receipt; its digest is
    an integrity check, not proof of authorization. Only `prediction` goes to the harness.
    """
    c._match(INSTANCE, instance_id, "SWE-bench instance")
    c._keys(artifact, "kind patch artifact_digest submitted_digest base_revision tree paths bytes", "patch artifact")
    if artifact["kind"] != "swebench_patch_artifact" or type(artifact["patch"]) is not str:
        raise InvalidPatch("a validated canonical patch artifact is required")
    try:
        patch = artifact["patch"].encode("utf-8", "strict")
    except UnicodeError as exc:
        raise InvalidPatch("canonical patch must be UTF-8") from exc
    if (len(patch) > MAX_PATCH_BYTES or type(artifact["bytes"]) is not int or artifact["bytes"] != len(patch)
            or artifact["artifact_digest"] != "sha256:" + hashlib.sha256(patch).hexdigest()):
        raise InvalidPatch("canonical artifact digest or size mismatch")
    c._match(c.COMMIT, artifact["base_revision"], "base revision")
    c._match(c.COMMIT, artifact["tree"], "tree")
    c._match(c.SHA256, artifact["submitted_digest"], "submitted digest")
    if type(artifact["paths"]) is not list or len(artifact["paths"]) > MAX_PATCH_FILES:
        raise InvalidPatch("invalid artifact path list")
    for path in artifact["paths"]:
        _path(path)
    if bool(patch) != bool(artifact["paths"]) or (patch and not patch.strip()):
        raise InvalidPatch("canonical patch and changed paths disagree")
    if not patch:
        return {"prediction": None, "outcome": {"status": "failed", "reward": {"numerator": 0, "denominator": 1}}}
    return {"prediction": {"instance_id": instance_id, "model_name_or_path": "gymhub", "model_patch": artifact["patch"]},
            "outcome": None}


def run_identity(instance_id, *, task_version_id, artifact_digest, attempt_id):
    """Avoid upstream's run/instance cache reusing another artifact or re-verification."""
    c._match(INSTANCE, instance_id, "SWE-bench instance")
    c._match(c.TASK_ID, task_version_id, "task version")
    c._match(c.SHA256, artifact_digest, "artifact digest")
    if type(attempt_id) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", attempt_id):
        raise c.ContractError("unique verification attempt ID required")
    return "gh_" + c.digest({"instance": instance_id, "task": task_version_id, "artifact": artifact_digest,
                             "attempt": attempt_id, "harness": HARNESS_REVISION}).removeprefix("sha256:")


def parse_report(raw, instance_id):
    """Map one authenticated official v5.0.1 report to binary outcome, without test details.

    Missing or malformed reports require failure classification by the executor. Participant
    apply failures/timeouts must not automatically become excludable infrastructure errors.
    Upstream infrastructure hints are advisory and never change the binary outcome here.
    Callers authenticate the run/artifact and enforce resource limits; reports prove no origin.
    """
    c._match(INSTANCE, instance_id, "SWE-bench instance")
    if type(raw) is not bytes or len(raw) > MAX_REPORT_BYTES:
        raise InvalidReport("missing or oversized official report")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InvalidReport("duplicate report field")
            result[key] = value
        return result

    try:
        report = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise InvalidReport("invalid official report JSON") from exc
    if type(report) is not dict or set(report) != {instance_id} or type(report[instance_id]) is not dict:
        raise InvalidReport("report must name exactly the expected instance")
    value = report[instance_id]
    for key in ("patch_is_None", "patch_exists", "patch_successfully_applied", "resolved", "infra_failure"):
        if type(value.get(key)) is not bool:
            raise InvalidReport("official report requires boolean result flags")
    if value["patch_is_None"]:
        raise InvalidReport("null-patch report cannot belong to a submitted string prediction")
    if value.get("infra_failure"):
        if value["resolved"]:
            raise InvalidReport("infrastructure failure cannot be resolved")
    if value["resolved"] and not (value["patch_exists"] and value["patch_successfully_applied"]):
        raise InvalidReport("resolved report lacks a successfully applied patch")
    if value["patch_successfully_applied"] and not value["patch_exists"]:
        raise InvalidReport("applied patch does not exist")
    return {"outcome": {"status": "passed" if value["resolved"] else "failed",
                        "reward": {"numerator": int(value["resolved"]), "denominator": 1}},
            "infrastructure_hint": value["infra_failure"]}
