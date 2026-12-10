"""Strict identity records for Arena; separate from legacy envtasks schema 1.

These records describe inputs, not permission to execute or a claim of upstream
parity. Only trusted importers may publish them. No participant secrets, tests,
commands or verifier outputs belong in them. Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata

MAX_RECORD_BYTES = 256 * 1024  # bounded well below the Firestore document limit
MAX_TASKS = 100
MAX_WINDOW_SEC = 21600
MAX_MICRO_USD = 2**53 - 1
MAX_DEPTH = 16  # conservative headroom for persisted wrappers (Firestore limit: 20)
SHA256 = re.compile(r"sha256:[0-9a-f]{64}\Z")
TASK_ID = re.compile(r"bt_[0-9a-f]{64}\Z")
COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
ARTIFACT_KINDS = {"snapshot", "git_patch", "native_solution"}


class ContractError(ValueError):
    """Invalid, unsupported or inconsistent benchmark record."""


def _normal(value, depth=0, field_path_bytes=0):
    if depth > MAX_DEPTH:
        raise ContractError("record nesting exceeds 16 levels")
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        if not -(2**63) <= value < 2**63:
            raise ContractError("integers must fit signed 64 bits")
        return value
    if type(value) is str:
        return unicodedata.normalize("NFC", value)
    if type(value) is list:
        if any(type(v) is list for v in value):
            raise ContractError("arrays cannot directly contain arrays")
        return [_normal(v, depth + 1, field_path_bytes) for v in value]
    if type(value) is dict:
        result = {}
        for key, item in value.items():
            if type(key) is not str:
                raise ContractError("object keys must be strings")
            key = unicodedata.normalize("NFC", key)
            if (not key or len(key.encode("utf-8")) > 1500
                    or (key.startswith("__") and key.endswith("__"))):
                raise ContractError("invalid or reserved document field name")
            segment = key if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key) else (
                "`" + key.replace("\\", "\\\\").replace("`", "\\`") + "`")
            path_size = field_path_bytes + bool(field_path_bytes) + len(segment.encode("utf-8"))
            if path_size > 1500:
                raise ContractError("document field path exceeds 1500 bytes")
            if key in result:
                raise ContractError("duplicate key after Unicode normalization")
            result[key] = _normal(item, depth + 1, path_size)
        return result
    raise ContractError("identity records accept JSON values with integer numbers only")


def canonical_json(value: dict) -> bytes:
    """Version 1: NFC strings, sorted keys, compact UTF-8, integers only.

    Array order is significant. No floats (including NaN), custom objects, or
    Unicode-normalized duplicate keys. Returned bytes own their data.
    """
    if type(value) is not dict:
        raise ContractError("record must be an object")
    try:
        encoded = json.dumps(_normal(value), sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, UnicodeError) as exc:
        raise ContractError(str(exc)) from exc
    if len(encoded) > MAX_RECORD_BYTES:
        raise ContractError("record exceeds 256 KiB")
    return encoded


def digest(value: dict) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(value)).hexdigest()


def _keys(value, keys, context):
    if type(value) is not dict or set(value) != set(keys.split()):
        raise ContractError(f"{context}: expected exactly {keys}")


def _text(value, context):
    if type(value) is not str or not value.strip() or len(value) > 2048 or value != value.strip():
        raise ContractError(f"{context}: expected trimmed nonempty text up to 2048 characters")


def _integer(value, minimum, context):
    if type(value) is not int or not minimum <= value < 2**63:
        raise ContractError(f"{context}: expected integer >= {minimum}")


def _match(pattern, value, context):
    if type(value) is not str or not pattern.fullmatch(value):
        raise ContractError(f"{context}: invalid identity")


def _header(value, kind):
    if type(value.get("schema")) is not int or value["schema"] != 1 or value.get("kind") != kind:
        raise ContractError(f"expected {kind} schema 1")


def _image(value):
    if type(value) is not str or "@" not in value:
        raise ContractError("image must be pinned with @sha256:<64 hex>")
    repository, checksum = value.rsplit("@", 1)
    if not repository or "@" in repository or any(c.isspace() for c in repository):
        raise ContractError("invalid image repository")
    _match(SHA256, checksum, "image digest")


def task_manifest(value: dict) -> dict:
    """Validate/copy a verdict-relevant task envelope; no display metadata.

    A new kind, field or execution meaning needs a new schema. This validator
    rejects unknown fields so an older importer cannot silently ignore them.
    """
    value = json.loads(canonical_json(value))
    _keys(value, "schema kind benchmark task_digest artifact verifier environment team", "task")
    _header(value, "benchmark_task")
    ref = value["benchmark"]
    _keys(ref, "source release instance_id source_revision license source_url", "benchmark")
    for key, item in ref.items():
        _text(item, f"benchmark.{key}")
    _match(SHA256, value["task_digest"], "task bytes digest")
    artifact = value["artifact"]
    _keys(artifact, "kind max_bytes max_files paths base_revision", "artifact")
    if type(artifact["kind"]) is not str or artifact["kind"] not in ARTIFACT_KINDS:
        raise ContractError("unknown artifact kind")
    for key in ("max_bytes", "max_files"):
        _integer(artifact[key], 1, f"artifact.{key}")
    paths = artifact["paths"]
    if type(paths) is not list or not paths or any(type(p) is not str for p in paths):
        raise ContractError("artifact.paths must be a nonempty list of relative paths")
    path_set = set(paths)
    if len(path_set) != len(paths):
        raise ContractError("duplicate artifact path")
    for path in paths:
        _text(path, "artifact path")
        if (any(part in ("", ".", "..") for part in path.split("/")) or "\\" in path
                or any(not c.isprintable() or c in "*?[]" for c in path)):
            raise ContractError("artifact paths must be literal relative POSIX paths")
        parts = path.split("/")
        if any("/".join(parts[:i]) in path_set for i in range(1, len(parts))):
            raise ContractError("artifact paths cannot overlap")
    artifact["paths"] = sorted(paths)  # this list is a set; source order has no meaning
    if artifact["kind"] == "git_patch":
        _match(COMMIT, artifact["base_revision"], "patch base revision")
    elif artifact["base_revision"] != "":
        raise ContractError("base_revision is only supported for git_patch")
    verifier = value["verifier"]
    _keys(verifier, "harness revision image config_digest capability", "verifier")
    for key in ("harness", "revision", "capability"):
        _text(verifier[key], f"verifier.{key}")
    if verifier["capability"] != f"benchmark/{artifact['kind']}@1":
        raise ContractError("verifier capability must match the artifact contract")
    _image(verifier["image"])
    _match(SHA256, verifier["config_digest"], "verifier configuration digest")
    env = value["environment"]
    _keys(env, "image architecture network limits resources", "environment")
    _image(env["image"])
    if env["architecture"] not in ("amd64", "arm64") or env["network"] != "none":
        raise ContractError("schema 1 requires amd64/arm64 and network none")
    _keys(env["limits"], "wall_sec verify_sec", "limits")
    _keys(env["resources"], "cpus memory_mb storage_mb gpus", "resources")
    for key, item in env["limits"].items():
        _integer(item, 1, f"limits.{key}")
    for key, item in env["resources"].items():
        _integer(item, 0 if key == "gpus" else 1, f"resources.{key}")
    if type(value["team"]) is not dict:
        raise ContractError("team must be an object")
    return value


def task_id(value: dict) -> str:
    return "bt_" + digest(task_manifest(value)).removeprefix("sha256:")


def edition_policy(value: dict) -> dict:
    """Frozen comparison policy. Times are integer Unix seconds; costs micro-USD.

    Named ranking/denominator/cohort policies are versioned references, not an
    implementation of those policies. This module never admits or ranks a run.
    """
    value = json.loads(canonical_json(value))
    schema = value.get("schema")
    if type(schema) is not int or schema not in (1, 2) or value.get("kind") != "benchmark_edition_policy":
        raise ContractError("expected benchmark_edition_policy schema 1 or 2")
    _keys(value, "schema kind task_versions starts_at ends_at attempt_limit ranking_rule "
          "denominator_rule cohort_digest budget" + (" verification" if schema == 2 else ""), "edition policy")
    if schema == 1:
        _header(value, "benchmark_edition_policy")
    tasks = value["task_versions"]
    if type(tasks) is not list or not 1 <= len(tasks) <= MAX_TASKS:
        raise ContractError("edition requires 1..100 task versions")
    for task in tasks:
        _match(TASK_ID, task, "task version")
    if len(set(tasks)) != len(tasks):
        raise ContractError("duplicate task version")
    for key in ("starts_at", "ends_at", "attempt_limit"):
        _integer(value[key], 1 if key == "attempt_limit" else 0, key)
    if value["ends_at"] <= value["starts_at"]:
        raise ContractError("ends_at must be after starts_at")
    for key in ("ranking_rule", "denominator_rule"):
        _text(value[key], key)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*@[1-9][0-9]*", value[key]):
            raise ContractError(f"{key} must be a versioned policy name")
    _match(SHA256, value["cohort_digest"], "cohort digest")
    _keys(value["budget"], "wall_sec compute_micro_usd model_micro_usd", "budget")
    for key, item in value["budget"].items():
        _integer(item, 1 if key == "wall_sec" else 0, f"budget.{key}")
    if schema == 2:
        verification = value["verification"]
        _keys(verification, "rule queue_sec max_grants grant_micro_usd reverification", "verification policy")
        if verification["rule"] != "post-submission-window@1":
            raise ContractError("unsupported verification window rule")
        for key in ("queue_sec", "max_grants", "grant_micro_usd"):
            _integer(verification[key], 1, key)
        if not 60 <= verification["queue_sec"] <= 3600 or verification["max_grants"] != 1:
            raise ContractError("verification requires one grant and 60..3600 queue seconds")
        if not verification["grant_micro_usd"] <= value["budget"]["compute_micro_usd"] <= MAX_MICRO_USD:
            raise ContractError("verification reserve exceeds the bounded compute cap")
        _keys(verification["reverification"], "max_per_session compute_micro_usd", "reverification policy")
        for key, amount in verification["reverification"].items():
            _integer(amount, 0, key)
            if amount != 0:
                raise ContractError("reverification is disabled under this rule")
    return value


def verification_terms(policy: dict, manifest: dict) -> dict:
    """Validate one referenced task's frozen window terms; not authority to execute or freeze.

    Pricing, executor availability and receipt/start time are not inputs to this pure contract.
    A later trusted execution authorization must separately prove the envelope fits the reserve.
    """
    policy = edition_policy(policy)
    manifest = task_manifest(manifest)
    if policy["schema"] != 2 or task_id(manifest) not in policy["task_versions"]:
        raise ContractError("verification terms require a referenced task and schema-2 policy")
    terms = policy["verification"]
    verify_sec = manifest["environment"]["limits"]["verify_sec"]
    if terms["queue_sec"] + verify_sec > MAX_WINDOW_SEC:
        raise ContractError("verification window exceeds six hours")
    return {key: terms[key] for key in ("rule", "queue_sec", "max_grants", "grant_micro_usd")} | {"verify_sec": verify_sec}
