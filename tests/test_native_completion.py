"""The native @2 verifier composed with the schema-1 Arena chain (tests/native_completion_support.py),
without Docker: the synthetic demo/pairs gym of tests/test_native_bounded.py, graded by its in-process
stand-in for both container roles (InProcessRunner). These are composition tests of the board helpers
around real Attempt outcomes; container evidence is tests/test_native_completion_docker.py (CI job
native-bounded-verifier-docker). Nothing here is C2, a qualified executor or an enabled live path.
"""

import hashlib
import json
import stat

import pytest

from gymhub.envtasks.benchmarks import completion as q
from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import editions as e
from gymhub.envtasks.benchmarks import native_bounded as nb
from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import persistence as p

from .native_completion_support import BindingRefused, NativeArena, NoOutcome
from .test_native_bounded import (CANDIDATE_ID, CORRECT, FIXTURE, KEY, STARTER, VERIFIER_ID, InProcessRunner, _bind,
                                  configure, isolated_imports)  # noqa: F401  (isolated_imports: autouse fixture)

WRONG = "def solve(a, b):\n    return [a + b, 0]\n"


class Engine:
    """The stand-in engine: one InProcessRunner per attempt, recording every factory call. Its 'candidate'
    answers with the staged artifact's own solve (only this file's test sources are ever staged here)."""

    def __init__(self):
        self.runners: list[InProcessRunner] = []
        self.next_hooks: dict = {}

    def __call__(self, frozen, stage, owner, cancel, setup_sec):
        scope: dict = {}
        exec(compile((stage.dir / nd.SOLUTION_NAME).read_bytes(), "staged", "exec"), scope)
        runner = InProcessRunner(solve=scope["solve"])
        for name, hook in self.next_hooks.items():
            setattr(runner, name, hook(runner) if callable(hook) else hook)
        self.next_hooks = {}
        self.runners.append(runner)
        return _bind(runner, owner, cancel)


@pytest.fixture
def arena(tmp_path):
    gym, task, config, _ = configure(tmp_path / "binding")
    pinned = json.loads(FIXTURE.read_text())
    assert c.digest(config) == pinned["config_digest"] and config == pinned["config"]
    engine = Engine()
    arena = NativeArena(tmp_path / "arena", task=task, config=config, candidate_image_id=CANDIDATE_ID,
                        verifier_image_id=VERIFIER_ID, gym_dir=gym, key=KEY, starter=STARTER.encode(),
                        runner_factory=engine)
    assert arena.task_id == pinned["task_id"], "the edition holds exactly the pinned @2 task"
    return arena, engine


def submitted(arena, entrant, key, source):
    start = arena.admit(entrant, key)
    arena.submit(start, source.encode())
    arena.grant(start)
    return start


def scored(arena, entrant, key, source):
    start = submitted(arena, entrant, key, source)
    arena.verify(start, source.encode())
    arena.publish(start)
    return start


def test_real_outcomes_reach_immutable_journals_and_standings_with_every_start_counted(arena):
    arena, engine = arena
    ann = scored(arena, "ann", "a1", CORRECT)
    bob_starter = scored(arena, "bob", "b1", STARTER)
    bob_wrong = scored(arena, "bob", "b2", WRONG)
    bob_open = arena.admit("bob", "b3")  # admitted, never submitted: unfinished, still in the denominator
    assert [r.calls for r in engine.runners] == [["qualify"] + ["candidate", "compare"] * 4,
                                                 ["qualify"] + ["candidate", "compare"] * 2], \
        "the starter fails statically, without any runner"

    outcomes = {name: arena.journal_of(s)["records"] for name, s in
                (("ann", ann), ("starter", bob_starter), ("wrong", bob_wrong), ("open", bob_open))}
    assert {k: [x["outcome"]["status"] for x in v] for k, v in outcomes.items()} == {
        "ann": ["passed"], "starter": ["failed"], "wrong": ["failed"], "open": []}
    for name in ("ann", "starter", "wrong"):
        [record] = outcomes[name]
        assert record["verification"] == "trusted_worker" and record["revision"] == 1
        assert record["cost"] == {"model_micro_usd": None, "model_source": "unknown",
                                  "compute_micro_usd": None, "compute_source": "unknown"}
        assert record["verifier_digest"] == c.digest(arena.manifest()["verifier"])
        assert record["artifact_digest"] == arena.journal_of(ann if name == "ann" else
                                                             bob_starter if name == "starter" else
                                                             bob_wrong)["receipt"]["artifact_digest"]
    evidence = {name: arena.evidence(arena.report_of(s)["evidence_digest"])
                for name, s in (("ann", ann), ("starter", bob_starter), ("wrong", bob_wrong))}
    assert evidence["ann"]["coverage"] == {"planned": 4, "attempted": 4, "passed": 4, "unexecuted": 0}
    assert evidence["starter"]["stop"] == {"index": None, "reason": "unchanged_starter"}
    assert evidence["starter"]["coverage"]["attempted"] == 0
    assert evidence["wrong"]["stop"] == {"index": 1, "reason": "mismatch"}
    assert evidence["wrong"]["coverage"] == {"planned": 4, "attempted": 2, "passed": 1, "unexecuted": 2}

    counts = arena.replay(bob_open)
    assert (counts["started"], counts["completed"], counts["scored"], counts["resolved"], counts["unfinished"],
            counts["denominator"]) == (3, 2, 2, 0, 1, 3)
    assert counts["unknown_compute_cost"] == counts["unknown_model_cost"] == 3
    report = arena.standings(["bob", "ann"])
    rows = {row["entrant_id"]: row for row in report["rows"]}
    assert (rows["ann"]["rank"], rows["ann"]["resolved_rate"]) == (1, {"numerator": 1, "denominator": 1})
    assert (rows["bob"]["rank"], rows["bob"]["resolved_rate"]) == (2, {"numerator": 0, "denominator": 3})
    assert (rows["bob"]["started"], rows["bob"]["failed"], rows["bob"]["unfinished"]) == (3, 2, 1)
    assert report["verification_basis"] == "stored-writer-claims"


def test_duplicate_acceptance_and_publication_replay_without_a_second_revision(arena):
    arena, engine = arena
    start = scored(arena, "ann", "a1", CORRECT)
    job, journal, standings = arena.job(start), arena.journal_of(start), arena.standings(["ann"])
    report = arena.report_of(start)
    # A lost reply: the identical delivery replays, before the clock and lease checks, with no new revision.
    again = q.accept(arena.store, start.job_id, report, worker_id="ci-native-worker", lease_id=arena.lease(start),
                     at=job["accepted"]["accepted_at"])
    assert again == job
    assert arena.publish(start) == job and arena.publish(start) == job
    assert arena.journal_of(start) == journal and len(journal["records"]) == 1
    assert arena.standings(["ann"]) == standings
    with pytest.raises(e.Conflict):  # a different outcome for the same grant is refused, never a revision
        q.accept(arena.store, start.job_id, {**report, "outcome": {"status": "failed", "reward": None}},
                 worker_id="ci-native-worker", lease_id=arena.lease(start), at=job["accepted"]["accepted_at"])
    with pytest.raises(BindingRefused):  # the answered job cannot run a second attempt either
        arena.verify(start, CORRECT.encode())
    assert len(engine.runners) == 1


def refused_before_any_container(arena, engine, start, artifact, **binding):
    before = arena.job(start)
    with pytest.raises(BindingRefused):
        arena.verify(start, artifact, **binding)
    assert engine.runners == [] and list(arena.work.iterdir()) == []
    assert arena.job(start) == before and arena.journal_of(start)["records"] == []


def test_mismatched_task_configuration_images_or_artifact_refuse_before_any_container(arena, tmp_path):
    arena, engine = arena
    start = submitted(arena, "ann", "a1", CORRECT)
    config = arena.config
    refused_before_any_container(arena, engine, start, WRONG.encode())  # not the receipt's artifact
    refused_before_any_container(arena, engine, start, CORRECT.encode() + b"\n")
    refused_before_any_container(arena, engine, start, CORRECT.encode(), candidate_image_id="sha256:" + "3" * 64)
    refused_before_any_container(arena, engine, start, CORRECT.encode(), verifier_image_id=CANDIDATE_ID)
    for change in ({"case_count": config["case_count"] + 1}, {"params": ["b", "a"]},
                   {"allowances": {**config["allowances"], "compare_sec": 29}},
                   {"budget": {**config["budget"], "verify_sec": 901}},
                   {"starter_sha256": hashlib.sha256(b"other").hexdigest()},
                   {"slice_digest": "sha256:" + "0" * 64}):
        refused_before_any_container(arena, engine, start, CORRECT.encode(), config={**config, **change})
    _, other_task, other_config, _ = configure(tmp_path / "other", source=open(arena.gym_dir / "problems" / "pairs" /
                                                                              "problem.py").read().replace("range(4)",
                                                                                                           "range(5)"))
    refused_before_any_container(arena, engine, start, CORRECT.encode(), config=other_config)
    # The refusals consumed nothing: the bound inputs still grade and publish.
    arena.verify(start, CORRECT.encode())
    assert arena.publish(start)["status"] == "benchmark_done"
    assert [x["outcome"]["status"] for x in arena.journal_of(start)["records"]] == ["passed"]


def no_outcome(arena, start, artifact, **kw):
    with pytest.raises(NoOutcome) as raised:
        arena.verify(start, artifact, **kw)
    assert str(arena.work) not in str(raised.value), "no private path in the public message"
    job = arena.job(start)
    assert job["status"] == "benchmark_cleanup" and job["cancel"] and job["accepted"] is None
    assert arena.publish(start) == job and arena.journal_of(start)["records"] == []
    forged = {"schema": 1, "kind": "benchmark_completion_delivery", "grant_id": job["grant"]["id"],
              "outcome": {"status": "passed", "reward": {"numerator": 1, "denominator": 1}},
              "evidence_digest": "sha256:" + "e" * 64}
    with pytest.raises(e.Conflict):  # nothing can turn an outcome-less attempt into a pass afterwards
        q.accept(arena.store, start.job_id, forged, worker_id="ci-native-worker", lease_id=arena.lease(start),
                 at=job["lease"]["started_at"])
    return raised.value


def test_cancellation_and_cleanup_uncertainty_never_publish_and_keep_the_start_unfinished(arena, monkeypatch):
    arena, engine = arena
    cancelled = submitted(arena, "ann", "a1", CORRECT)

    def cancel_mid_case(runner):
        def hook(result):
            runner.cancel.set()  # the supervisor cancels while the candidate runs; its answer arrives late
            return result
        return hook
    engine.next_hooks = {"candidate_hook": cancel_mid_case}
    assert no_outcome(arena, cancelled, CORRECT.encode()).kind == "AttemptCancelled"

    uncertain = submitted(arena, "ann", "a2", CORRECT)

    def held(runner):
        def hook(op, run):
            if op == "compare":
                raise nd.CleanupUncertain("gymhub-nv-" + "e" * 32)
            return run
        return hook
    engine.next_hooks = {"verifier_hook": held}
    raised = no_outcome(arena, uncertain, CORRECT.encode())
    assert raised.kind == "CleanupUncertain" and raised.retained
    for path in raised.retained:
        nb.native_slice.remove_tree(path)

    incomplete = submitted(arena, "ann", "a3", CORRECT)
    real = nb.native_slice.remove_tree
    monkeypatch.setattr(nb.native_slice, "remove_tree", lambda path: (_ for _ in ()).throw(OSError("busy"))
                        if str(path).rsplit("/", 1)[-1].startswith("attempt-") else real(path))
    raised = no_outcome(arena, incomplete, CORRECT.encode())
    monkeypatch.undo()
    assert raised.kind == "CleanupIncomplete"
    for path in raised.retained:
        real(path)

    counts = arena.replay(cancelled)
    assert (counts["started"], counts["completed"], counts["unfinished"], counts["denominator"]) == (3, 0, 3, 3)
    row = arena.standings(["ann"])["rows"][0]
    assert (row["resolved"], row["denominator"], row["rank"]) == (0, 3, 1)


def test_an_infrastructure_verdict_is_published_as_infra_and_never_as_a_pass(arena):
    arena, engine = arena
    start = submitted(arena, "ann", "a1", CORRECT)

    def not_started(runner):
        return lambda result: nb.nv.Invocation(started=False, response=None, diagnostics=b"")
    engine.next_hooks = {"candidate_hook": not_started}
    arena.verify(start, CORRECT.encode())
    assert arena.publish(start)["status"] == "benchmark_error"
    [record] = arena.journal_of(start)["records"]
    assert record["outcome"] == {"status": "infra_error", "reward": None}
    counts = arena.replay(start)
    assert (counts["infra_errors"], counts["resolved"], counts["denominator"]) == (1, 0, 1), "all-starts@1 keeps it"


def test_unexpected_failures_cancel_without_an_outcome(arena):
    arena, engine = arena
    start = submitted(arena, "ann", "a1", CORRECT)

    def boom(attempt):
        def fail():
            raise RuntimeError("an unexpected supervisor fault")
        attempt._run = fail
    assert no_outcome(arena, start, CORRECT.encode(), attempt_hook=boom).kind == "RuntimeError"


def test_retained_evidence_is_a_bounded_private_file_without_diagnostics_or_key(arena):
    arena, _ = arena
    start = scored(arena, "ann", "a1", CORRECT)
    digest = arena.report_of(start)["evidence_digest"]
    [path] = list(arena.evidence_dir.iterdir())
    assert path.name == digest.removeprefix("sha256:") + ".json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600 and stat.S_IMODE(arena.evidence_dir.stat().st_mode) == 0o700
    data = path.read_bytes()
    assert len(data) <= 4096 and KEY.hex() not in data.decode() and "diag" not in data.decode()
    assert set(json.loads(data)) == {"schema", "kind", "profile", "mode", "case_set_digest", "status", "reward",
                                     "coverage", "stop"}
    assert stat.S_IMODE(arena.root.stat().st_mode) == 0o700
    assert list(arena.work.iterdir()) == [], "the attempt removed its private files"


def test_the_harness_job_is_never_leasable_by_a_generic_worker(arena):
    from gymhub import jobqueue, routing
    arena, engine = arena
    queued = arena.admit("ann", "a0")
    arena.submit(queued, CORRECT.encode())
    start = submitted(arena, "ann", "a1", CORRECT)
    job = arena.job(start)
    assert job["action"] == "benchmark_verify" and routing.benchmark_job(job)
    gyms = [doc.get("gym") for _, doc in arena.store.where("jobs", "status", "benchmark_running")] + ["demo"]
    for capabilities in (None, {"benchmark": "completion@1", "bundles": True, "task_host": True}):
        assert jobqueue.lease(arena.store, gyms, "any-worker", capabilities=capabilities) is None
    assert arena.job(start) == job and engine.runners == []
    assert p.read(arena.store, start.ledger_id, start.reservation_id)["records"] == []


@pytest.mark.parametrize("boundary", ["before_grant", "lease_end", "grant_end"])
def test_stale_authority_refuses_before_verification_without_an_expiry_sweep(arena, monkeypatch, boundary):
    from . import native_completion_support as support

    arena, engine = arena
    start = submitted(arena, "ann", "expiry", CORRECT)
    job = arena.job(start)
    if boundary == "before_grant":
        now = job["grant"]["issued_at"] - 1
    elif boundary == "lease_end":
        job["lease"]["expires_at"] = job["lease"]["started_at"] + 1
        assert job["lease"]["expires_at"] < job["grant"]["expires_at"]
        arena.store.set(q.JOBS, job["id"], job)
        now = job["lease"]["expires_at"]
    else:
        now = job["grant"]["expires_at"]
    monkeypatch.setattr(support, "board_now", lambda: now)
    refused_before_any_container(arena, engine, start, CORRECT.encode())
    assert arena.job(start)["status"] == "benchmark_running"  # no expiry sweep was needed
    assert list(arena.evidence_dir.iterdir()) == []


def test_valid_schema_two_policy_reaches_the_closed_freeze_gate(arena):
    arena, _ = arena
    policy = {**arena.policy, "schema": 2,
              "budget": {**arena.policy["budget"], "compute_micro_usd": 1},
              "verification": {"rule": "post-submission-window@1", "queue_sec": 60,
                               "max_grants": 1, "grant_micro_usd": 1,
                               "reverification": {"max_per_session": 0, "compute_micro_usd": 0}}}
    assert c.verification_terms(policy, arena.manifest())["verify_sec"] > 0
    saved = e.save_draft(arena.store, "native-v2", policy)
    with pytest.raises(e.Conflict, match="schema 2 freeze is not enabled"):
        e.freeze(arena.store, "native-v2", expected_digest=saved["policy_digest"])
    assert arena.store.get(e.EDITIONS, "native-v2") == saved
    from pool import executions
    with pytest.raises(executions.GateUnavailable):
        executions.production_gate()


@pytest.mark.parametrize("source", [CORRECT, WRONG])
def test_fresh_recheck_revises_one_start_and_preserves_both_grants(arena, source):
    arena, engine = arena
    start = scored(arena, "ann", "a1", source)
    initial = arena.journal_of(start)
    check = arena.recheck(start)
    assert check.session_id == start.session_id and check.job_id != start.job_id
    assert arena.lease(check) != arena.lease(start)
    assert arena.job(check)["grant"]["hold_id"] != arena.job(start)["grant"]["hold_id"]
    with pytest.raises(BindingRefused):
        arena.verify(check, source.encode() + b" ")
    assert len(engine.runners) == 1
    arena.verify(check, source.encode())
    done = arena.publish(check)
    assert len(engine.runners) == 2
    assert arena.publish(check) == done
    arena.publish(start)
    proof = arena.evidence(arena.report_of(check)["evidence_digest"])
    assert proof["initial_evidence_digest"] == arena.report_of(start)["evidence_digest"]
    assert proof["verdict"] == arena.evidence(proof["initial_evidence_digest"])
    first, second = arena.journal_of(start)["records"]
    assert [first] == initial["records"]
    assert second["previous"] == initial["head"] and second["reason"] == "reverification"
    assert first["outcome"] == second["outcome"]
    assert arena.replay(start)["denominator"] == 1
    with pytest.raises(BindingRefused):
        arena.recheck(start)
    with pytest.raises(BindingRefused):
        arena.verify(check, source.encode())
    assert len(engine.runners) == 2


def test_unpublished_or_disagreeing_recheck_cannot_change_the_original(arena):
    arena, engine = arena
    start = submitted(arena, "ann", "a1", CORRECT)
    with pytest.raises(BindingRefused):
        arena.recheck(start)
    arena.verify(start, CORRECT.encode())
    arena.publish(start)
    journal = arena.journal_of(start)
    check = arena.recheck(start)
    engine.next_hooks = {"solve": lambda runner: lambda a, b: [a + b, 0]}
    with pytest.raises(NoOutcome, match="verdicts differ"):
        arena.verify(check, CORRECT.encode())
    assert len(engine.runners) == 2
    assert arena.job(check)["accepted"] is None and arena.job(check)["cancel"]
    assert arena.publish(check)["status"] == "benchmark_cleanup"
    assert arena.journal_of(start) == journal


def test_recheck_needs_the_retained_original_evidence(arena):
    arena, engine = arena
    start = scored(arena, "ann", "a1", CORRECT)
    path, = arena.evidence_dir.iterdir()
    path.write_bytes(b"{}")
    with pytest.raises(BindingRefused, match="initial evidence"):
        arena.recheck(start)
    assert len(engine.runners) == 1 and len(arena.journal_of(start)["records"]) == 1
