"""Offline, synthetic D1 prototype: declared hold-outs and revocable signed outcome records.

No profile writes, real credential issuance, identity verification, calibration, key storage or
network access. An Ed25519 signature authenticates an issuer's bytes, not the truth of a result.
The verifier requires an independently trusted key, expected subject/claim, and fresh signed status.
"""
from __future__ import annotations

import hashlib
import json
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from . import contracts as c

ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
LOCAL = re.compile(r"[0-9a-f]{32}\Z")
MAX_TASKS = 64
MAX_CLAIM_AGE = 7 * 86400
MAX_STATUS_AGE = 300
DOMAIN = b"GymHub synthetic assessment v1\x00"


def _copy(value):
    return json.loads(c.canonical_json(value))


def _int(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise c.ContractError(f"invalid {label}")


def _time(value):
    _int(value, 0, 2**53 - 1, "time")


def assessment(value: dict) -> dict:
    """Validate a declared split/rubric, not its registration time or actual contamination history."""
    value = _copy(value)
    c._keys(value, "schema kind practice held_out resource_policy_digest participation_policy_digest rubric", "assessment")
    c._header(value, "synthetic_assessment_plan")
    for key in ("resource_policy_digest", "participation_policy_digest"):
        c._match(c.SHA256, value[key], key)
    tasks, families = {}, {}
    for split in ("practice", "held_out"):
        rows = value[split]
        if type(rows) is not list or not (0 if split == "practice" else 1) <= len(rows) <= MAX_TASKS:
            raise c.ContractError("invalid split size")
        tasks[split], families[split] = set(), set()
        for row in rows:
            c._keys(row, "task_version_id family_digest", "split task")
            c._match(c.TASK_ID, row["task_version_id"], "task version")
            c._match(c.SHA256, row["family_digest"], "task family")
            if row["task_version_id"] in tasks[split]:
                raise c.ContractError("duplicate task")
            tasks[split].add(row["task_version_id"])
            families[split].add(row["family_digest"])
    if tasks["practice"] & tasks["held_out"] or families["practice"] & families["held_out"]:
        raise c.ContractError("practice and held-out declarations overlap")
    rubric = value["rubric"]
    c._keys(rubric, "rule minimum_resolved completion calibration", "rubric")
    if (rubric["rule"] != "resolved-count@1" or rubric["completion"] != "all-planned-tasks"
            or rubric["calibration"] != "uncalibrated"):
        raise c.ContractError("unsupported prototype rubric")
    _int(rubric["minimum_resolved"], 1, len(value["held_out"]), "resolved threshold")
    # Order is preserved: it is part of the declared assessment, not an incidental set.
    return value


def _observations(value, plan):
    value = _copy(value)
    c._keys(value, "schema kind attempts", "observations")
    c._header(value, "synthetic_assessment_observations")
    rows = value["attempts"]
    if type(rows) is not list or len(rows) > len(plan["held_out"]):
        raise c.ContractError("invalid attempts")
    planned = {row["task_version_id"] for row in plan["held_out"]}
    seen, attempts = set(), set()
    counts = {key: 0 for key in ("started", "completed", "resolved", "infra_errors")}
    for row in rows:
        c._keys(row, "task_version_id attempt_ref outcome result_digest", "attempt")
        task, attempt = row["task_version_id"], row["attempt_ref"]
        c._match(c.TASK_ID, task, "task version")
        c._match(LOCAL, attempt, "attempt reference")
        if task not in planned or task in seen or attempt in attempts:
            raise c.ContractError("attempt does not uniquely bind a held-out task")
        seen.add(task); attempts.add(attempt)
        if row["outcome"] not in ("resolved", "unresolved", "unfinished", "infra_error"):
            raise c.ContractError("unknown outcome")
        if row["outcome"] == "unfinished":
            if row["result_digest"] is not None:
                raise c.ContractError("unfinished attempt cannot have a result")
        else:
            c._match(c.SHA256, row["result_digest"], "result digest")
            counts["completed"] += 1
        counts["started"] += 1
        counts["resolved"] += row["outcome"] == "resolved"
        counts["infra_errors"] += row["outcome"] == "infra_error"
    counts.update(planned=len(planned), unfinished=counts["started"] - counts["completed"],
                  not_started=len(planned) - counts["started"])
    return value, _score(counts, plan)


def _score(value, plan):
    c._keys(value, "planned started completed resolved infra_errors unfinished not_started", "score")
    for key, count in value.items():
        _int(count, 0, MAX_TASKS, key)
    if (value["planned"] != len(plan["held_out"])
            or not value["resolved"] + value["infra_errors"] <= value["completed"] <= value["started"] <= value["planned"]
            or value["unfinished"] != value["started"] - value["completed"]
            or value["not_started"] != value["planned"] - value["started"]):
        raise c.ContractError("inconsistent score")
    return dict(value)


def _key_id(key):
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _sign(payload, key):
    if not isinstance(key, Ed25519PrivateKey):
        raise c.ContractError("expected Ed25519 private key")
    payload = _copy(payload)
    return {"schema": 1, "algorithm": "Ed25519", "key_id": _key_id(key.public_key()), "payload": payload,
            "signature": key.sign(DOMAIN + c.canonical_json(payload)).hex()}


def _signed(envelope, key):
    envelope = _copy(envelope)
    c._keys(envelope, "schema algorithm key_id payload signature", "signed record")
    if (type(envelope["schema"]) is not int or envelope["schema"] != 1
            or envelope["algorithm"] != "Ed25519" or not isinstance(key, Ed25519PublicKey)
            or envelope["key_id"] != _key_id(key)):
        raise c.ContractError("untrusted signature metadata")
    signature = envelope["signature"]
    if type(signature) is not str or not re.fullmatch(r"[0-9a-f]{128}", signature):
        raise c.ContractError("invalid signature encoding")
    try:
        key.verify(bytes.fromhex(signature), DOMAIN + c.canonical_json(envelope["payload"]))
    except InvalidSignature:
        raise c.ContractError("invalid signature") from None
    return envelope["payload"]


def _claim(payload):
    c._keys(payload, "schema kind issuer claim_id subject_ref issued_at expires_at assessment_digest "
            "capture_digest score evidence_mode identity_assurance calibration", "claim")
    c._header(payload, "synthetic_assessment_claim")
    c._match(ID, payload["issuer"], "issuer")
    for key in ("claim_id", "subject_ref"):
        c._match(LOCAL, payload[key], key)
    for key in ("assessment_digest", "capture_digest"):
        c._match(c.SHA256, payload[key], key)
    _time(payload["issued_at"]); _time(payload["expires_at"])
    if not 0 < payload["expires_at"] - payload["issued_at"] <= MAX_CLAIM_AGE:
        raise c.ContractError("invalid claim lifetime")
    if (payload["evidence_mode"] != "synthetic" or payload["identity_assurance"] != "unverified"
            or payload["calibration"] != "uncalibrated"):
        raise c.ContractError("unsupported claim assurance")
    return payload


def _status(payload, claim):
    c._keys(payload, "schema kind issuer claim_id claim_digest version state as_of valid_until", "status")
    c._header(payload, "synthetic_assessment_status")
    if (payload["issuer"] != claim["issuer"] or payload["claim_id"] != claim["claim_id"]
            or payload["claim_digest"] != c.digest(claim) or payload["state"] not in ("active", "revoked")):
        raise c.ContractError("status does not bind this claim")
    _int(payload["version"], 1, 2**53 - 1, "status version")
    _time(payload["as_of"]); _time(payload["valid_until"])
    if (not claim["issued_at"] <= payload["as_of"] < payload["valid_until"] <= claim["expires_at"]
            or payload["valid_until"] - payload["as_of"] > MAX_STATUS_AGE):
        raise c.ContractError("invalid status lifetime")
    return payload


def issue(plan, observations, *, key, issuer, claim_id, subject_ref, issued_at, expires_at):
    """Create a synthetic outcome claim plus initial status; no authorization or real issuance."""
    plan = assessment(plan)
    observations, score = _observations(observations, plan)
    payload = _claim({"schema": 1, "kind": "synthetic_assessment_claim", "issuer": issuer,
        "claim_id": claim_id, "subject_ref": subject_ref, "issued_at": issued_at, "expires_at": expires_at,
        "assessment_digest": c.digest(plan), "capture_digest": c.digest(observations), "score": score,
        "evidence_mode": "synthetic", "identity_assurance": "unverified", "calibration": "uncalibrated"})
    claim = _sign(payload, key)
    status = {"schema": 1, "kind": "synthetic_assessment_status", "issuer": issuer, "claim_id": claim_id,
              "claim_digest": c.digest(payload), "version": 1, "state": "active", "as_of": issued_at,
              "valid_until": min(expires_at, issued_at + MAX_STATUS_AGE)}
    return {"claim": claim, "status": _sign(_status(status, payload), key)}


def advance_status(claim, previous, *, key, as_of, revoke=False):
    """Refresh a signed status or revoke it permanently in this supplied history.

    A trusted durable writer must serialize and retain the latest history in production. This pure
    prototype cannot discover a withheld newer status; verifiers enforce freshness and their floor.
    """
    if not isinstance(key, Ed25519PrivateKey) or type(revoke) is not bool:
        raise c.ContractError("invalid status signer or transition")
    payload = _claim(_signed(claim, key.public_key()))
    old = _status(_signed(previous, key.public_key()), payload)
    _time(as_of)
    if as_of < old["as_of"]:
        raise c.ContractError("status clock moved backward")
    new = {**old, "version": old["version"] + 1, "as_of": as_of,
           "valid_until": min(payload["expires_at"], as_of + MAX_STATUS_AGE),
           "state": "revoked" if revoke or old["state"] == "revoked" else "active"}
    return _sign(_status(new, payload), key)


def verify(claim, status, plan, observations, *, key, expected_issuer, expected_claim_id, expected_subject_ref,
           now, minimum_status_version):
    """Verify issuer bytes and fresh supplied status; report synthetic outcomes, never a credential.

    The caller supplies the trusted issuer/key mapping, expected references, clock and durable
    highest-seen status version. No key URL or status URL in an input is ever followed.
    """
    plan = assessment(plan)
    payload = _claim(_signed(claim, key))
    if (payload["issuer"] != expected_issuer or payload["claim_id"] != expected_claim_id
            or payload["subject_ref"] != expected_subject_ref or payload["assessment_digest"] != c.digest(plan)):
        raise c.ContractError("claim does not bind the expected context")
    score = _score(payload["score"], plan)
    observations, derived = _observations(observations, plan)
    if c.digest(observations) != payload["capture_digest"] or derived != score:
        raise c.ContractError("claim does not match the supplied synthetic capture")
    state = _status(_signed(status, key), payload)
    _time(now)
    _int(minimum_status_version, 1, 2**53 - 1, "status floor")
    if (not payload["issued_at"] <= now < payload["expires_at"]
            or not state["as_of"] <= now < state["valid_until"]
            or state["version"] < minimum_status_version):
        raise c.ContractError("claim or status is expired, future, or rolled back")
    if state["state"] == "revoked":
        raise c.ContractError("claim is revoked")
    return {"status": "active-as-of", "as_of": state["as_of"], "status_version": state["version"],
            "evidence_mode": "synthetic", "identity_assurance": "unverified", "calibration": "uncalibrated",
            "split_assurance": "declared-disjoint", "source_authenticity": "not-established",
            "scope": "prototype-only", "score": score,
            "rubric_met": score["completed"] == score["planned"] and score["resolved"] >= plan["rubric"]["minimum_resolved"],
            "resolved_rate": None if score["started"] == 0 else {"numerator": score["resolved"], "denominator": score["started"]}}
