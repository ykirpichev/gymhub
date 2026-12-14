"""Board-internal cohort registration and restricted descriptive replay.

Only trusted board code constructs a registry. Its clock, key, authenticated actor,
permission resolver and source store must never come from a request body.
There is no participant-facing API or default grant provider.
"""

from __future__ import annotations

import copy
import hmac
import json
import secrets
import time
from typing import Callable

from . import admission as a, budgets, cohort, cohort_outcomes, contracts as c, editions as e, persistence as p

STUDIES = "benchmark_cohort_studies"
_DOMAIN = b"gymhub:cohort-study:v1\x00"


def protocol(proposal: dict, *, design_digest: str, use_policy_digest: str, scope: str) -> dict:
    """Bind retained design and use records to a fixed, descriptive analysis."""
    plan = cohort.cohort_proposal(proposal)
    c._match(c.SHA256, design_digest, "design")
    c._match(c.SHA256, use_policy_digest, "use policy")
    if scope not in ("synthetic", "restricted") or plan["member_reuse"] != "forbidden":
        raise c.ContractError("expected synthetic or restricted parallel-arm design without member reuse")
    result = {"schema": 1, "kind": "benchmark_cohort_protocol", "proposal": plan,
              "design_digest": design_digest, "use_policy_digest": use_policy_digest, "scope": scope,
              "task_order": "sorted-task-versions@1", "stop": "edition-end@1",
              "analysis": "mixed-minus-each-baseline-resolved-rate@1",
              "weighting": "equal-planned-block-task@1",
              "sensitivity": "fixed-denominator-unscored-and-empty-cells@1",
              "sampling": "descriptive-only@1", "withdrawal": "retire-entire-study@1"}
    c.canonical_json(result)
    return result


def commitment(spec: dict) -> str:
    """Edition cohort_digest, computed before the two derived hashes exist."""
    value = copy.deepcopy(spec)
    for field in ("policy_digest", "cohort_digest"):
        del value["proposal"]["edition"][field]
    return c.digest(value)


def _assignments(spec: dict):
    for block in spec["proposal"]["blocks"]:
        yield from block["assignments"]


class _Sources:
    """Read once per identity (including absence), or replay only captured reads."""

    def __init__(self, store=None, *, records: list[dict] | None = None):
        self.store = store
        self.reads = {(r["collection"], r["id"]): r for r in records or []}
        self.size = 0

    def get(self, collection: str, identity: str) -> dict | None:
        key = collection, identity
        if key not in self.reads:
            if self.store is None or collection not in (e.EDITIONS, e.TASKS, a.LEDGERS, p.JOURNALS):
                raise c.ContractError("unexpected cohort source")
            row = {"collection": collection, "id": identity, "value": self.store.get(*key)}
            encoded = c.canonical_json(row)
            self.size += len(encoded)
            if self.size > c.MAX_RECORD_BYTES:
                raise c.ContractError("cohort capture too large")
            self.reads[key] = json.loads(encoded)
        return copy.deepcopy(self.reads[key]["value"])


def _ledger_id(edition: str, entrant: str, task: str) -> str:
    return a._ledger_id({"edition_id": edition, "entrant_id": entrant, "task_version_id": task})


def _costs(source: _Sources, ledger_id: str) -> dict:
    """Read only rows already validated by standings. Never sum unknowns as zero."""
    ledger = source.get(a.LEDGERS, ledger_id)
    costs = []
    for entry in ledger["entries"].values() if ledger else ():
        if entry["state"] == "bound":
            journal = source.get(p.JOURNALS, entry["session_id"])
            if journal and journal["records"]:
                costs.append(journal["records"][-1]["cost"])
    result = {}
    for resource in ("compute", "model"):
        for basis in ("measured", "declared"):
            amounts = [cost[f"{resource}_micro_usd"] for cost in costs if cost[f"{resource}_source"] == basis]
            # Totals may exceed the canonical integer range. Keep exact decimal strings.
            result[f"{resource}_{basis}"] = {"starts": len(amounts),
                                             "micro_usd": str(sum(amounts)) if amounts else None}
    return result


def _report(source: _Sources, spec: dict, reference: str) -> dict:
    plan = spec["proposal"]
    comparison, _ = cohort_outcomes._compare(source, plan)
    roles = {arm["arm_id"]: arm["roster_type"] for arm in plan["arms"]}
    entrants = {(i, roles[row["arm_id"]]): row["entrant_id"]
                for i, block in enumerate(plan["blocks"], 1) for row in block["assignments"]}
    binding = plan["edition"]
    for cell in comparison["cells"]:
        entrant = entrants[cell["block"], cell["assigned"]]
        task = binding["task_versions"][cell["task"] - 1]
        cell["costs"] = _costs(source, _ledger_id(binding["edition_id"], entrant, task))
    for name in ("weighting", "sensitivity"):
        if comparison[name] != spec[name]:
            raise c.ContractError("comparison differs from registered analysis")
    fields = ("denominator_rule", "consistency", "verification_basis", "dependence",
              "weighting", "sensitivity", "cells", "claims", "mixed_minus")
    result = {"schema": 1, "kind": "benchmark_cohort_report", "scope": spec["scope"],
              "access": "restricted", "protocol_digest": c.digest(spec), "capture_ref": reference,
              "matched_label": "refused", "matched_label_reasons": [
                  "configuration-unverified", "participation-unverified", "task-order-unverified"],
              "sampling_uncertainty": "unavailable-descriptive-only",
              **{key: comparison[key] for key in fields}}
    c.canonical_json(result)
    return result


class StudyRegistry:
    """The resolver must independently verify caller, purpose, roster and live grants.

    authorize(actor, action, spec) returns a private access receipt digest and a
    receipt for every human seat, or raises PermissionError. Retirement requires
    operator access only, so a participant withdrawal cannot prevent deletion.
    """

    def __init__(self, store, *, signing_key: bytes, authorize: Callable[[str, str, dict], dict],
                 clock: Callable[[], int] = lambda: int(time.time())):
        if type(signing_key) is not bytes or len(signing_key) < 32 or not callable(authorize):
            raise ValueError("private study key and authorization provider required")
        self.store, self.key, self.authorize, self.clock = store, signing_key, authorize, clock

    def _now(self) -> int:
        at = self.clock()
        a._time(at)
        return at

    def _grant(self, actor: str, action: str, spec: dict) -> dict:
        a._opaque(actor, "actor")
        grant = self.authorize(actor, action, copy.deepcopy(spec))
        if type(grant) is not dict:
            raise PermissionError("study access refused")
        grant = json.loads(c.canonical_json(grant))
        c._keys(grant, "access members", "authorization receipts")
        c._match(c.SHA256, grant["access"], "access receipt")
        expected = [] if action == "retire" else sorted(
            (item["entrant_id"], label) for item in _assignments(spec) for label in item["member_labels"])
        members = grant["members"]
        if type(members) is not list or len(members) != len(expected):
            raise PermissionError("incomplete study permissions")
        for row in members:
            c._keys(row, "entrant_id member_label receipt_digest", "participant receipt")
            a._opaque(row["entrant_id"], "entrant")
            a._opaque(row["member_label"], "member")
            c._match(c.SHA256, row["receipt_digest"], "participant receipt")
        members.sort(key=lambda row: (row["entrant_id"], row["member_label"]))
        if ([(row["entrant_id"], row["member_label"]) for row in members] != expected
                or len({row["receipt_digest"] for row in members}) != len(expected)):
            raise PermissionError("study permissions differ from roster")
        return grant

    def _seal(self, record: dict) -> dict:
        payload = c.canonical_json(record)
        return {"payload": payload.decode(), "mac": hmac.digest(self.key, _DOMAIN + payload, "sha256").hex()}

    def _load(self, edition: str) -> dict:
        e._id(edition)
        doc = self.store.get(STUDIES, edition)
        if doc is None:
            raise e.Conflict("study is not registered")
        c._keys(doc, "payload mac", "study envelope")
        payload = doc["payload"]
        c._match(a.HEX, doc["mac"], "study authenticator")
        if type(payload) is not str or len(payload.encode()) > c.MAX_RECORD_BYTES:
            raise c.ContractError("invalid study payload")
        mac = hmac.digest(self.key, _DOMAIN + payload.encode(), "sha256").hex()
        if not hmac.compare_digest(mac, doc["mac"]):
            raise c.ContractError("study authentication failed")
        record = json.loads(payload)
        if record["edition"] != edition:
            raise c.ContractError("study edition mismatch")
        if "retired_at" in record:
            raise e.Conflict("study retired")
        return record

    def _replace(self, prior: dict | None, record: dict) -> None:
        expected = self._seal(prior) if prior is not None else None
        sealed = self._seal(record)

        def update(current):
            if current != expected:
                raise e.Conflict("study changed, reload before retrying")
            return sealed

        self.store.transact(STUDIES, record["edition"], update)

    def register(self, actor: str, proposal: dict, *, design_digest: str, use_policy_digest: str,
                 scope: str) -> str:
        spec = protocol(proposal, design_digest=design_digest, use_policy_digest=use_policy_digest, scope=scope)
        binding = spec["proposal"]["edition"]
        edition = binding["edition_id"]
        if commitment(spec) != binding["cohort_digest"]:
            raise c.ContractError("edition does not commit to this protocol")
        grant = self._grant(actor, "register", spec)
        frozen = self.store.get(e.EDITIONS, edition)
        cohort.bind_proposal(spec["proposal"], frozen,
                             {t: self.store.get(e.TASKS, t) for t in binding["task_versions"]})
        if self.store.get(STUDIES, edition) is not None:
            prior = self._load(edition)
            if prior["spec"] != spec or prior["grant"]["members"] != grant["members"]:
                raise e.Conflict("immutable study registration")
            return c.digest(spec)
        for item in _assignments(spec):
            for task in binding["task_versions"]:
                ledger = _ledger_id(edition, item["entrant_id"], task)
                if self.store.get(a.LEDGERS, ledger) is not None:
                    raise e.Conflict("study already has admission history")
        if self._grant(actor, "register", spec)["members"] != grant["members"]:
            raise PermissionError("participant permissions changed")
        at = self._now()
        if at >= frozen["policy"]["starts_at"]:
            raise e.Conflict("registration must precede edition opening")
        self._replace(None, {"edition": edition, "spec": spec, "grant": grant, "registered_at": at,
                             "ends_at": frozen["policy"]["ends_at"], "permits": {}, "capture": None})
        return c.digest(spec)

    def _check(self, actor: str, action: str, record: dict) -> str:
        grant = self._grant(actor, action, record["spec"])
        if grant["members"] != record["grant"]["members"]:
            raise PermissionError("participant permissions changed")
        return grant["access"]

    def admit(self, entrant: str, edition: str, task: str, request_key: str) -> dict:
        """Issue an intent only for an authenticated entrant in this study.

        Save permission before binding. A crash may leave an unused reservation or
        permit. Retry with the same key. A bound attempt can never gain a permit
        after the fact. An intent alone does not authorize workspace launch.
        """
        record = self._load(edition)
        access = self._check(entrant, "admit", record)
        spec = record["spec"]
        binding = spec["proposal"]["edition"]
        if (task not in binding["task_versions"]
                or entrant not in {row["entrant_id"] for row in _assignments(spec)}):
            raise PermissionError("outside study assignment")
        at = self._now()
        if record["capture"] is not None or at >= record["ends_at"]:
            raise e.Conflict("study closed")
        context = a._context(self.store, edition, entrant, task)
        if context["policy_digest"] != binding["policy_digest"]:
            raise e.Conflict("study policy changed")
        ticket = a.reserve(self.store, edition, entrant, task, request_key, at=at)
        session = ticket["session_id"]
        permits = record["permits"]
        if ticket["reserved_at"] > at:
            raise e.Conflict("reservation clock ahead")
        if session not in permits:
            if ticket["state"] != "reserved":
                raise e.Conflict("cannot authorize a prior start")
            permit = {"access": access, "at": at}
            updated = {**record, "permits": {**permits, session: permit}}
            self._replace(record, updated)
        self._check(entrant, "admit", record)
        current = self._load(edition)
        now = self._now()
        if (now < at or now >= current["ends_at"] or current["capture"] is not None
                or session not in current["permits"]):
            raise e.Conflict("invalid study window")
        return a.bind(self.store, ticket["ledger_id"], ticket["reservation_id"], at=now)

    def check_workspace(self, entrant: str, edition: str, task: str, session: str) -> None:
        """Recheck study access immediately before workspace provisioning.

        Read only. Success is a point-in-time check, never a reusable capability.
        Runtime authorization, budget holds and revocation remain launch obligations.
        """
        budgets._session(session)
        record = self._load(edition)
        self._check(entrant, "workspace", record)
        spec = record["spec"]
        binding = spec["proposal"]["edition"]
        permit = record["permits"].get(session)
        if (not permit or task not in binding["task_versions"]
                or entrant not in {row["entrant_id"] for row in _assignments(spec)}):
            raise PermissionError("outside study permit")

        def context(stored_edition, stored_entrant, stored_task):
            if (stored_edition, stored_entrant, stored_task) != (edition, entrant, task):
                raise PermissionError("workspace assignment mismatch")
            return a._context(self.store, edition, entrant, task)

        ledger, entry = budgets._admitted(self.store, session, context)
        if (ledger["context"]["policy_digest"] != binding["policy_digest"]
                or not entry["reserved_at"] <= permit["at"] <= entry["bound_at"]):
            raise e.Conflict("invalid study admission")
        if self.store.get(p.JOURNALS, session) is not None:
            raise e.Conflict("submission or result already recorded")
        # Do not rely on admission-time grants or a cached study after source reads.
        self._check(entrant, "workspace", record)
        current = self._load(edition)
        now = self._now()
        if (current != record or record["capture"] is not None
                or not entry["bound_at"] <= now < min(entry["deadline"], record["ends_at"])):
            raise e.Conflict("study changed or workspace window closed")

    def capture(self, actor: str, edition: str) -> str:
        record = self._load(edition)
        self._check(actor, "capture", record)
        if record["capture"] is not None:
            return record["capture"]["reference"]
        if self._now() < record["ends_at"]:
            raise e.Conflict("edition still open")
        source = _Sources(self.store)
        reference = secrets.token_hex(16)
        report = _report(source, record["spec"], reference)
        at = self._now()
        rows = list(source.reads.values())
        for row in rows:
            if row["collection"] != a.LEDGERS or not row["value"]:
                continue
            for entry in row["value"]["entries"].values():
                if entry["state"] == "bound":
                    permit = record["permits"].get(entry["session_id"])
                    if not permit or not entry["reserved_at"] <= permit["at"] <= entry["bound_at"]:
                        raise e.Conflict("start lacks prior study authorization")
        if at < record["ends_at"] or any(
                rev["recorded_at"] > at for row in rows if row["collection"] == p.JOURNALS and row["value"]
                for rev in row["value"]["records"]):
            raise c.ContractError("capture precedes source")
        access = self._check(actor, "capture", record)
        capture = {"reference": reference, "at": at, "sources": rows,
                   "report_digest": c.digest(report), "access": access}
        self._replace(record, {**record, "capture": capture})
        return reference

    def report(self, actor: str, edition: str) -> dict:
        record = self._load(edition)
        self._check(actor, "report", record)
        capture = record["capture"]
        if capture is None:
            raise e.Conflict("study has no capture")
        result = _report(_Sources(records=capture["sources"]), record["spec"], capture["reference"])
        if c.digest(result) != capture["report_digest"]:
            raise c.ContractError("comparison no longer reproduces capture")
        self._check(actor, "report", record)
        if self._load(edition) != record:
            raise e.Conflict("study changed during replay")
        return result

    def retire(self, actor: str, edition: str) -> None:
        """Replace all study linkage and source bytes with a terminal marker."""
        record = self._load(edition)
        self._grant(actor, "retire", record["spec"])
        self._replace(record, {"edition": edition, "retired_at": self._now()})
