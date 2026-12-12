"""Bounded, board-internal standings from admitted starts and immutable journals.

The caller supplies an authorized roster and must protect this output. Stored verifier and
participation labels are claims from the trusted writer, not authentication performed here.
Reads are consistent per document, not an atomic edition snapshot. No writes or legacy ranking.
"""

from __future__ import annotations

from fractions import Fraction

from . import admission as a, contracts as c, editions as e, persistence as p, results as r

MAX_ENTRANTS = 64
MAX_CELLS = 128
MAX_STARTS = 512
COUNTS = ("started", "completed", "scored", "resolved", "failed", "infra_errors", "infra_excluded",
          "unverified_results", "efficiency_eligible", "unknown_model_cost", "unknown_compute_cost",
          "unfinished", "denominator", "accepted_submissions", "awaiting_result", "revised_starts",
          "rechecked_starts", "changed_verdict_starts", "corrected_starts")


def _rate(counts):
    return ({"numerator": counts["resolved"], "denominator": counts["denominator"]}
            if counts["denominator"] else None)


def standings(store, edition_id: str, entrant_ids: list[str]) -> dict:
    """Rank the explicit caller-authorized roster using resolved-rate@1 and all admitted starts.

    No best-attempt selection, task/reward weighting, participation filtering, or efficiency
    ranking is inferred. Zero-denominator entrants have no rank. Ties share competition rank;
    entrant ID orders display ties only. Missing journals retain unfinished starts.
    """
    e._id(edition_id)
    if type(entrant_ids) is not list or not 1 <= len(entrant_ids) <= MAX_ENTRANTS:
        raise c.ContractError("standings require a bounded nonempty roster")
    for entrant in entrant_ids:
        a._opaque(entrant, "entrant ID")
    if len(set(entrant_ids)) != len(entrant_ids):
        raise c.ContractError("duplicate entrant in roster")
    edition = store.get(e.EDITIONS, edition_id)
    if edition is None:
        raise e.Conflict("edition does not exist")
    e._record(edition, edition_id)
    if edition["state"] != "frozen":
        raise e.Conflict("standings require a frozen edition")
    policy = edition["policy"]
    if policy["ranking_rule"] != "resolved-rate@1":
        raise c.ContractError("unsupported ranking policy")
    if policy["denominator_rule"] not in {"all-starts@1", "exclude-infra@1"}:
        raise c.ContractError("unsupported denominator policy")
    tasks = sorted(policy["task_versions"])
    if len(tasks) * len(entrant_ids) > MAX_CELLS:
        raise c.ContractError("standings exceed bounded entrant/task input")
    rows, sources, starts = [], [], 0
    for entrant in sorted(entrant_ids):
        totals = dict.fromkeys(COUNTS, 0)
        evidence = {"pending": 0, "declared": 0, "observed_workspace": 0, "controlled": 0}
        modes = dict.fromkeys(("pending", "unknown", "human", "agent", "mixed"), 0)
        task_rows = []
        for task_id in tasks:
            context = a._context(store, edition_id, entrant, task_id)
            identity = a._ledger_id(context)
            raw = store.get(a.LEDGERS, identity)
            ledger = a._ledger(raw if raw is not None else {
                "schema": 1, "kind": "benchmark_admission_ledger", "id": identity,
                "context": context, "entries": {}}, identity)
            if ledger["context"] != context:
                raise c.ContractError("admission context differs from frozen edition")
            manifest = store.get(e.TASKS, task_id)["manifest"]
            records, journal_sources = [], []
            accepted = awaiting = revised = rechecked = changed = corrected = 0
            bound = [(key, entry) for key, entry in sorted(ledger["entries"].items()) if entry["state"] == "bound"]
            starts += len(bound)
            if starts > MAX_STARTS:
                raise c.ContractError("standings exceed bounded admitted starts")
            for key, entry in bound:
                journal = p._journal(store.get(p.JOURNALS, entry["session_id"]), ledger, entry, key, policy, manifest)
                journal_sources.append({"session_id": entry["session_id"], "digest": c.digest(journal)})
                records.extend(journal["records"])
                if journal["receipt"] is not None:
                    accepted += 1
                    awaiting += not journal["records"]
                history = journal["records"]
                # One admission may be corrected after an outage, then rechecked multiple times.
                revised += len(history) > 1
                corrected += any(rec["reason"] == "infrastructure_correction" for rec in history)
                rechecked += any(rec["reason"] == "reverification" for rec in history)
                changed += any(new["reason"] == "reverification" and old["outcome"]["status"] != new["outcome"]["status"]
                               for old, new in zip(history, history[1:]))
                latest = history[-1] if history else None
                evidence[latest["participation"]["evidence_level"] if latest else "pending"] += 1
                modes[latest["participation"]["declared_mode"] if latest else "pending"] += 1
            counts = r.replay(ledger, policy, records, manifest=manifest)
            counts.update(failed=counts["scored"] - counts["resolved"], accepted_submissions=accepted,
                          awaiting_result=awaiting, revised_starts=revised, rechecked_starts=rechecked,
                          changed_verdict_starts=changed, corrected_starts=corrected)
            for name in COUNTS:
                totals[name] += counts[name]
            task_rows.append({"task_version_id": task_id, **{name: counts[name] for name in COUNTS},
                              "resolved_rate": counts["resolved_rate"]})
            sources.append({"ledger_id": identity, "digest": c.digest(ledger), "journals": journal_sources})
        rows.append({"entrant_id": entrant, "rank": None, **totals, "resolved_rate": _rate(totals),
                     "coverage": {"started_tasks": sum(t["started"] > 0 for t in task_rows), "total_tasks": len(tasks)},
                     "participation_claims": {"evidence_levels": evidence, "declared_modes": modes}, "tasks": task_rows})
    rows.sort(key=lambda row: (row["resolved_rate"] is None,
                              -Fraction(row["resolved"], row["denominator"]) if row["denominator"] else Fraction(0),
                              row["entrant_id"]))
    prior, rank = None, None
    for position, row in enumerate(rows, 1):
        if not row["denominator"]:
            continue
        rate = Fraction(row["resolved"], row["denominator"])
        if prior is None or rate != prior:
            rank = position
        row["rank"], prior = rank, rate
    report = {"schema": 1, "kind": "benchmark_standings", "edition_id": edition_id,
              "policy_digest": edition["policy_digest"], "ranking_rule": policy["ranking_rule"],
              "denominator_rule": policy["denominator_rule"], "cohort_digest": policy["cohort_digest"],
              "roster_digest": c.digest({"entrant_ids": sorted(entrant_ids)}), "source_digest": c.digest({"sources": sources}),
              "scope": "caller-selected-roster", "consistency": "per-document",
              "verification_basis": "stored-writer-claims", "trace_basis": "references-only", "rows": rows}
    c.canonical_json(report)
    return report
