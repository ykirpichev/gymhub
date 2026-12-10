"""Pure Arena pricing records and reservation arithmetic; no execution authority.

Valid dictionaries do not authenticate an admin, provider contract or price. The future board
registry must obtain evidence and approvals from its authenticated immutable store. These helpers
write nothing, call no provider and do not select a task's deployment or authorize its launch.

A profile's `deployment_digest` is, for the launch path, the digest of a canonical deployment
descriptor (`deployment`): provider, destination, the adapter's name and the digest of its immutable
reviewed implementation artifact, and the units the task host uses for `memory_mb`/`storage_mb`. The
descriptor is a binding, not worker attestation; `match_task` refuses a profile whose descriptor is
missing or different, and converts the task's units with exact integer ceilings, CPU only.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re

from . import contracts as c

MAX_INT = 2**53 - 1
MAX_EVIDENCE_BASE64_BYTES = 192 * 1024
CREATE_WINDOW_SEC = 300
APPROVAL_ID = re.compile(r"pa_[0-9a-f]{64}\Z")
CANDIDATE_KEYS = ("schema kind epoch provider deployment_digest destination_id shape images price "
                  "headroom contract valid_from not_after evidence")
SHAPE_BOUNDS = (("cpu_millis", 256000), ("memory_mib", 2**21), ("disk_gib", 16384))
UNITS = {"MiB": 2**20, "MB": 10**6}  # bytes per task-manifest unit, as bound by a deployment
SPEC_KEYS = ("provider destination_id deployment_digest image architecture cpu_millis memory_mib disk_gib "
             "gpu network")


def _bound(value, minimum, maximum, field):
    if type(value) is not int or not minimum <= value <= maximum:
        raise c.ContractError(f"{field}: integer outside supported bounds")
    return value


def _opaque(value, field, maximum=128):
    if (type(value) is not str or not 1 <= len(value.encode('utf-8')) <= maximum
            or value != value.strip() or any(not char.isprintable() for char in value)):
        raise c.ContractError(f"{field}: invalid opaque identifier")


def _copy(value):
    return json.loads(c.canonical_json(value))


def evidence(value):
    """Validate/copy bounded retained source bytes. Neither license nor truth is attested."""
    value = _copy(value)
    c._keys(value, "schema kind provider captured_at media_type note body", "pricing evidence")
    c._header(value, "benchmark_pricing_evidence")
    _opaque(value["provider"], "provider", 64)
    _bound(value["captured_at"], 0, MAX_INT, "captured_at")
    if value["media_type"] not in ("text/plain", "application/json", "text/csv"):
        raise c.ContractError("unsupported evidence media type")
    if type(value["note"]) is not str or len(value["note"].encode("utf-8")) > 1024:
        raise c.ContractError("evidence note exceeds 1 KiB")
    body = value["body"]
    if type(body) is not str or not 1 <= len(body) <= MAX_EVIDENCE_BASE64_BYTES:
        raise c.ContractError("evidence needs bounded canonical base64 bytes")
    try:
        raw = base64.b64decode(body, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise c.ContractError("invalid evidence base64") from exc
    if not raw or base64.b64encode(raw).decode("ascii") != body:
        raise c.ContractError("evidence base64 must be canonical and nonempty")
    return value


def evidence_digest(value):
    """Identity of the source body bytes; metadata does not change this identity."""
    raw = base64.b64decode(evidence(value)["body"], validate=True)
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def candidate(value):
    """Validate the immutable profile candidate, before linked approvals are attached."""
    value = _copy(value)
    c._keys(value, CANDIDATE_KEYS, "pricing candidate")
    c._header(value, "benchmark_pricing_profile")
    _bound(value["epoch"], 0, 2**20, "epoch")
    _opaque(value["provider"], "provider", 64)
    _opaque(value["destination_id"], "destination")
    c._match(c.SHA256, value["deployment_digest"], "deployment digest")
    shape = value["shape"]
    c._keys(shape, "architecture cpu_millis memory_mib disk_gib gpu network", "shape")
    if shape["architecture"] not in ("amd64", "arm64") or shape["network"] != "none":
        raise c.ContractError("unsupported architecture or network")
    for key, high in SHAPE_BOUNDS:
        _bound(shape[key], 1, high, key)
    if shape["gpu"] is not None:
        c._keys(shape["gpu"], "model count", "GPU shape")
        _opaque(shape["gpu"]["model"], "GPU model", 64)
        _bound(shape["gpu"]["count"], 1, 16, "GPU count")
    images = value["images"]
    if type(images) is not list or not 1 <= len(images) <= 16:
        raise c.ContractError("profile requires 1..16 image digests")
    for image in images:
        c._match(c.SHA256, image, "image digest")
    if images != sorted(set(images)):
        raise c.ContractError("profile image digests must be sorted and distinct")
    price = value["price"]
    c._keys(price, "unit_sec unit_micro_usd min_billed_sec fixed_micro_usd", "price")
    for key, low, high in (("unit_sec", 1, 3600), ("unit_micro_usd", 0, 10**9),
                           ("min_billed_sec", 0, 86400), ("fixed_micro_usd", 0, 10**9)):
        _bound(price[key], low, high, key)
    c._keys(value["headroom"], "provision_sec cleanup_sec", "headroom")
    for key, amount in value["headroom"].items():
        _bound(amount, 0, 3600, key)
    contract = value["contract"]
    c._keys(contract, "create_deadline inventory_by_name absolute_expiry name_retention_sec "
            "clock_skew_sec visibility_sec", "provider contract")
    for key in ("create_deadline", "inventory_by_name", "absolute_expiry"):
        if type(contract[key]) is not bool:
            raise c.ContractError("provider contract flags must be boolean")
    _bound(contract["clock_skew_sec"], 0, 300, "clock skew")
    _bound(contract["visibility_sec"], 0, 900, "visibility")
    _bound(contract["name_retention_sec"],
           CREATE_WINDOW_SEC + contract["clock_skew_sec"] + contract["visibility_sec"],
           31536000, "name retention")
    start = _bound(value["valid_from"], 0, MAX_INT, "valid_from")
    end = _bound(value["not_after"], 0, MAX_INT, "not_after")
    if not start < end or end - start > 7776000:
        raise c.ContractError("profile validity must be positive and at most 90 days")
    c._keys(value["evidence"], "source_digest contract_digest", "profile evidence")
    for digest in value["evidence"].values():
        c._match(c.SHA256, digest, "evidence digest")
    return value


def candidate_digest(value):
    return c.digest(candidate(value))


def approval(value):
    """Validate recorded approval bytes, not the approver's authentication or role."""
    value = _copy(value)
    c._keys(value, "schema kind candidate_digest principal_id approved_at", "pricing approval")
    c._header(value, "benchmark_pricing_approval")
    c._match(c.SHA256, value["candidate_digest"], "candidate digest")
    _opaque(value["principal_id"], "principal")
    _bound(value["approved_at"], 0, MAX_INT, "approved_at")
    return value


def approval_id(value):
    value = approval(value)
    return "pa_" + c.digest({key: value[key] for key in ("candidate_digest", "principal_id")})[7:]


def profile(value):
    """Validate profile structure and candidate binding; does not authenticate approvals."""
    value = _copy(value)
    c._keys(value, CANDIDATE_KEYS + " approvals", "pricing profile")
    plan = candidate({key: item for key, item in value.items() if key != "approvals"})
    approvals = value["approvals"]
    c._keys(approvals, "candidate_digest ids", "profile approvals")
    if approvals["candidate_digest"] != c.digest(plan):
        raise c.ContractError("approval candidate digest mismatch")
    ids = approvals["ids"]
    if type(ids) is not list or len(ids) != 2:
        raise c.ContractError("profile requires exactly two approval IDs")
    for identity in ids:
        c._match(APPROVAL_ID, identity, "approval ID")
    if ids != sorted(set(ids)):
        raise c.ContractError("approval IDs must be sorted and distinct")
    return value


def profile_id(value):
    return "pp_" + c.digest(profile(value))[7:]


def validate_bindings(value, *, evidence_records, approval_records):
    """Check the exact linked record set supplied by a future trusted board registry.

    This is a consistency check, not authorization. The caller must read immutable records from
    authenticated board storage; participant dictionaries cannot establish approval or capabilities.
    """
    value = profile(value)
    expected_evidence = set(value["evidence"].values())
    expected_approvals = set(value["approvals"]["ids"])
    if type(evidence_records) is not dict or set(evidence_records) != expected_evidence:
        raise c.ContractError("missing or unexpected evidence record")
    if type(approval_records) is not dict or set(approval_records) != expected_approvals:
        raise c.ContractError("missing or unexpected approval record")
    sources = []
    for identity, record in evidence_records.items():
        record = evidence(record)
        if evidence_digest(record) != identity or record["provider"] != value["provider"]:
            raise c.ContractError("evidence identity or provider mismatch")
        sources.append(record)
    principals = set()
    for identity, record in approval_records.items():
        record = approval(record)
        if (approval_id(record) != identity
                or record["candidate_digest"] != value["approvals"]["candidate_digest"]):
            raise c.ContractError("approval identity or candidate mismatch")
        if (record["approved_at"] >= value["not_after"]
                or any(source["captured_at"] > record["approved_at"] for source in sources)):
            raise c.ContractError("approval does not follow its evidence within profile validity")
        principals.add(record["principal_id"])
    if len(principals) != 2:
        raise c.ContractError("profile approvals must name two distinct principals")
    return value


def reservation(value, *, queue_sec, verify_sec, grant_micro_usd):
    """Compute E and reserve exactly H, not E; no measurement or permission to launch.

    Structural profile validation is repeated. Its validity time, stored approval authenticity,
    task/destination binding, provider contract and launch fence must be checked by later code.
    False contract flags may be priced here; they must never authorize execution.
    """
    value = profile(value)
    _bound(queue_sec, 60, 3600, "queue_sec")
    _bound(verify_sec, 1, c.MAX_WINDOW_SEC, "verify_sec")
    if queue_sec + verify_sec > c.MAX_WINDOW_SEC:
        raise c.ContractError("verification window exceeds six hours")
    _bound(grant_micro_usd, 1, MAX_INT, "grant_micro_usd")
    headroom, price = value["headroom"], value["price"]
    seconds = headroom["provision_sec"] + queue_sec + verify_sec + headroom["cleanup_sec"]
    billable = max(seconds, price["min_billed_sec"])
    units = (billable + price["unit_sec"] - 1) // price["unit_sec"]
    amount = price["fixed_micro_usd"] + units * price["unit_micro_usd"]
    for key, number in (("billable seconds", billable), ("billing units", units), ("envelope", amount)):
        _bound(number, 0, MAX_INT, key)
    if amount > grant_micro_usd:
        raise c.ContractError("billable envelope exceeds verification reserve")
    return {"envelope_micro_usd": amount, "hold_micro_usd": grant_micro_usd,
            "billable_sec": units * price["unit_sec"], "billing_units": units}


def deployment(value):
    """Validate/copy a deployment descriptor: the canonical meaning of a profile's deployment digest.

    `adapter.artifact_digest` must name an immutable reviewed implementation artifact (a pinned
    launcher/worker image digest or a source/deployment checksum), not a mutable label. The digest
    binds bytes; it does not attest which code a worker actually runs. `task_units` states how the
    host reads the schema-1 manifest's `memory_mb` and `storage_mb`; nothing is guessed.
    """
    value = _copy(value)
    c._keys(value, "schema kind provider destination_id adapter task_units", "deployment descriptor")
    c._header(value, "benchmark_deployment")
    _opaque(value["provider"], "provider", 64)
    _opaque(value["destination_id"], "destination")
    c._keys(value["adapter"], "name artifact_digest", "deployment adapter")
    _opaque(value["adapter"]["name"], "adapter name", 64)
    c._match(c.SHA256, value["adapter"]["artifact_digest"], "adapter artifact digest")
    c._keys(value["task_units"], "memory_mb storage_mb", "deployment task units")
    if any(type(unit) is not str or unit not in UNITS for unit in value["task_units"].values()):
        raise c.ContractError("deployment task units must be MiB or MB")
    return value


def deployment_digest(value):
    return c.digest(deployment(value))


def _ceil_units(amount, unit, scale, field):
    """Exact ceiling of `amount` task units in `scale` bytes, bounded before any comparison."""
    return _bound(-(-amount * UNITS[unit] // scale), 0, MAX_INT, field)


def task_requirements(manifest, descriptor):
    """The task's CPU/memory/disk needs in the profile's units (milli-CPU, MiB, GiB), rounded up.

    CPU tasks only: a nonzero GPU count refuses, because schema 1 names no GPU model."""
    manifest, descriptor = c.task_manifest(manifest), deployment(descriptor)
    need = manifest["environment"]["resources"]
    if need["gpus"] != 0:
        raise c.ContractError("GPU tasks cannot be authorized until a GPU model binding exists")
    units = descriptor["task_units"]
    return {"cpu_millis": _bound(need["cpus"] * 1000, 0, MAX_INT, "cpu_millis"),
            "memory_mib": _ceil_units(need["memory_mb"], units["memory_mb"], 2**20, "memory_mib"),
            "disk_gib": _ceil_units(need["storage_mb"], units["storage_mb"], 2**30, "disk_gib")}


def launch_spec(value):
    """Validate/copy the frozen provider request shape an authorization carries (CPU only)."""
    value = _copy(value)
    c._keys(value, SPEC_KEYS, "launch spec")
    _opaque(value["provider"], "provider", 64)
    _opaque(value["destination_id"], "destination")
    c._match(c.SHA256, value["deployment_digest"], "deployment digest")
    c._image(value["image"])
    if value["architecture"] not in ("amd64", "arm64") or value["network"] != "none" or value["gpu"] is not None:
        raise c.ContractError("launch spec needs amd64/arm64, network none and no GPU")
    for key, high in SHAPE_BOUNDS:
        _bound(value[key], 1, high, key)
    return value


def match_task(profile_value, manifest, descriptor):
    """The frozen launch spec if the task fits the profile, else refuse; no authority by itself.

    Refuses unless the descriptor hashes to the profile's `deployment_digest` and names its provider
    and destination; both the verifier and the environment image digests are in `images` (conservative:
    the importers pin both, and the launched image is the verifier's); architecture is equal; network
    is none; the converted CPU, memory and disk fit the shape; and neither side has a GPU. The spec
    requests the PROFILE's shape (what was priced), not the task's smaller numbers. No host storage cap
    is inferred: storage is compared here, and no current host enforces it.
    """
    plan, manifest, descriptor = profile(profile_value), c.task_manifest(manifest), deployment(descriptor)
    if (deployment_digest(descriptor) != plan["deployment_digest"] or descriptor["provider"] != plan["provider"]
            or descriptor["destination_id"] != plan["destination_id"]):
        raise c.ContractError("deployment descriptor does not match the profile")
    shape, env = plan["shape"], manifest["environment"]
    if shape["gpu"] is not None:
        raise c.ContractError("GPU profiles cannot be authorized until a GPU model binding exists")
    need = task_requirements(manifest, descriptor)
    if any(image.rsplit("@", 1)[1] not in plan["images"] for image in (manifest["verifier"]["image"], env["image"])):
        raise c.ContractError("task image is not approved by the profile")
    if env["architecture"] != shape["architecture"] or env["network"] != "none" or shape["network"] != "none":
        raise c.ContractError("task architecture or network does not match the profile")
    if any(need[key] > shape[key] for key in need):
        raise c.ContractError("task resources exceed the profile shape")
    return launch_spec({"provider": plan["provider"], "destination_id": plan["destination_id"],
                        "deployment_digest": plan["deployment_digest"], "image": manifest["verifier"]["image"],
                        **{key: shape[key] for key in ("architecture", "cpu_millis", "memory_mib", "disk_gib",
                                                       "gpu", "network")}})
