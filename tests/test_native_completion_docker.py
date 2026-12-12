"""The pinned CPU exemplar (algo/bellman_ford/python, profile native-cpu-functional@2) graded in real
containers and carried through the schema-1 Arena chain by the CI-only harness
(tests/native_completion_support.py): publish, freeze, admit, receive, hold, grant and lease, the real
Attempt, accept, publish, then journals, replay and standings read back from the store.

Prerequisites are those of tests/test_native_bounded_docker.py (its `missing()` and image variables); under
GYMHUB_NATIVE_BOUNDED_DOCKER=required (the `native-bounded-verifier-docker` CI job) a missing one fails
instead of skipping. The case-set key is the PUBLIC CI test key. Board time is the real clock and the
attempt's window is the task's verify_sec on the host's monotonic clock: this is CI integration evidence,
not C2, not a qualified executor and not an enabled live path.
"""

import hashlib
import subprocess
from pathlib import Path

import pytest

from gymhub import gymsfetch, packages
from gymhub.envtasks.benchmarks import completion as q
from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import native
from gymhub.envtasks.benchmarks import native_bounded as nb
from gymhub.envtasks.benchmarks import native_docker as nd

from .native_completion_support import WORKER, BindingRefused, NativeArena
from .test_native_bounded_docker import (ALLOWANCES, CANDIDATE_IMAGE, EXEMPLAR, GYM, KEY, REQUIRED, ROLES,
                                         VERIFIER_IMAGE, missing, wrapped)
from .test_native_verifier_docker import reference_candidate, require_or_skip

SLUG = "bellman_ford"
WRONG = "def solve(n, edges, source):\n    return [0] * n\n"
JOURNAL: list[tuple[str, str]] = []  # this module's containers only


def record(event: str, name: str) -> None:
    JOURNAL.append((event, name))


@pytest.fixture(scope="module")
def binding(tmp_path_factory):
    """The exemplar's @2 task and configuration for this deployment's image content IDs, qualified in a
    real verifier container and checked against the pinned digests."""
    require_or_skip(missing(), REQUIRED)
    work = tmp_path_factory.mktemp("completion-qualify")
    qual = nb.qualify_offline(GYM, slug=SLUG, params=EXEMPLAR["params"], key=KEY, workdir=work,
                              verifier_image=VERIFIER_IMAGE, allowances=nb.Allowances(**ALLOWANCES),
                              roles=nb.Roles(**ROLES), journal=record)
    assert qual.slice_digest == EXEMPLAR["slice_digest"] and "sha256:" + qual.root == EXEMPLAR["case_set_digest"]
    assert qual.count == EXEMPLAR["case_count"]
    starter = (GYM / "problems" / SLUG / "starter" / "solution.py").read_bytes()
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[1],
                              capture_output=True, text=True, check=True, timeout=5).stdout.strip()
    images = dict(harness_revision=revision, candidate_image="gymhub-ci/native-candidate@" + CANDIDATE_IMAGE,
                  verifier_image="gymhub-ci/native-verifier@" + VERIFIER_IMAGE)
    bound = dict(params=list(EXEMPLAR["params"]), case_set_digest=EXEMPLAR["case_set_digest"],
                 case_count=EXEMPLAR["case_count"], slice_digest=EXEMPLAR["slice_digest"], allowances=ALLOWANCES,
                 roles=ROLES)
    package = packages.load(GYM)
    task = native.bounded_profile_manifest(package, SLUG, "python", gyms_revision=gymsfetch.pinned()["ref"],
                                           architecture="amd64", verify_sec=1800, **images, **bound)
    config = native.bounded_grading_config(slug=SLUG, lang="python", file="solution.py", dependencies=[],
                                           gym_requires=dict(package.manifest.get("requires") or {}),
                                           starter_sha256=hashlib.sha256(starter).hexdigest(),
                                           verify_sec=1800, memory_mb=4096, storage_mb=2048, **images, **bound)
    assert task["verifier"]["config_digest"] == c.digest(config)
    native.bounded_profile_config(task, config)
    return task, config, starter


@pytest.fixture
def arena(binding, tmp_path):
    task, config, starter = binding
    return NativeArena(tmp_path / "arena", task=task, config=config, candidate_image_id=CANDIDATE_IMAGE,
                       verifier_image_id=VERIFIER_IMAGE, gym_dir=GYM, key=KEY, starter=starter, journal=record)


def submitted(arena, entrant, key, source: bytes):
    start = arena.admit(entrant, key)
    arena.submit(start, source)
    arena.grant(start)
    return start


def test_the_exemplar_edition_is_scored_from_real_verdicts_and_its_persisted_journals(arena):
    reference, starter, wrong = reference_candidate().encode(), arena.starter, wrapped(WRONG).encode()
    starts = {}
    for name, entrant, key, source in (("reference", "ann", "a1", reference), ("starter", "bob", "b1", starter),
                                       ("wrong", "bob", "b2", wrong)):
        starts[name] = submitted(arena, entrant, key, source)
        before = len(JOURNAL)
        accepted = arena.verify(starts[name], source)
        assert accepted["status"] == "benchmark_finishing"
        assert (len(JOURNAL) == before) == (name == "starter"), "only the unchanged starter starts no container"
        published = arena.publish(starts[name])
        assert (published["status"], published["publication"]["state"]) == ("benchmark_done", "published")
    starts["open"] = arena.admit("bob", "b3")  # admitted, never submitted: unfinished and in the denominator

    evidence = {n: arena.evidence(arena.report_of(s)["evidence_digest"]) for n, s in starts.items() if n != "open"}
    stops = {n: (v["status"], (v["stop"] or {}).get("index"), (v["stop"] or {}).get("reason"))
             for n, v in evidence.items()}
    assert stops == {"reference": ("passed", None, None), "starter": ("failed", None, "unchanged_starter"),
                     "wrong": ("failed", 0, "mismatch")}
    assert evidence["reference"]["coverage"] == {"planned": 10, "attempted": 10, "passed": 10, "unexecuted": 0}
    assert evidence["wrong"]["coverage"]["planned"] == 10 and evidence["wrong"]["coverage"]["passed"] == 0
    for path in arena.evidence_dir.iterdir():
        text = path.read_text()
        assert len(text) <= 4096 and EXEMPLAR["test_key"] not in text and str(arena.root) not in text

    records = {n: arena.journal_of(s)["records"] for n, s in starts.items()}
    assert {n: [x["outcome"]["status"] for x in v] for n, v in records.items()} == {
        "reference": ["passed"], "starter": ["failed"], "wrong": ["failed"], "open": []}
    for name in ("reference", "starter", "wrong"):
        [rec] = records[name]
        assert rec["verification"] == "trusted_worker" and rec["revision"] == 1
        assert rec["cost"]["compute_micro_usd"] is None and rec["cost"]["model_micro_usd"] is None
        assert rec == arena.job(starts[name])["accepted"]["proposal"]
        assert c.digest(evidence[name]) == arena.report_of(starts[name])["evidence_digest"]
        assert rec["artifact_digest"] == arena.journal_of(starts[name])["receipt"]["artifact_digest"]

    # Retries of the passing delivery replay: no container, no second revision, unchanged standings.
    standings, journal = arena.standings(["ann", "bob"]), arena.journal_of(starts["reference"])
    job, before = arena.job(starts["reference"]), len(JOURNAL)
    for _ in range(2):
        assert q.accept(arena.store, job["id"], arena.report_of(starts["reference"]), worker_id=WORKER,
                        lease_id=arena.lease(starts["reference"]), at=job["accepted"]["accepted_at"]) == job
        assert arena.publish(starts["reference"]) == job
    with pytest.raises(BindingRefused):
        arena.verify(starts["reference"], reference)
    assert len(JOURNAL) == before and arena.journal_of(starts["reference"]) == journal
    assert arena.standings(["ann", "bob"]) == standings

    counts = arena.replay(starts["open"])
    assert (counts["started"], counts["completed"], counts["resolved"], counts["unfinished"],
            counts["denominator"]) == (3, 2, 0, 1, 3)
    assert counts["unknown_compute_cost"] == counts["unknown_model_cost"] == 3
    rows = {row["entrant_id"]: row for row in standings["rows"]}
    assert (rows["ann"]["rank"], rows["ann"]["resolved_rate"]) == (1, {"numerator": 1, "denominator": 1})
    assert (rows["bob"]["rank"], rows["bob"]["resolved_rate"]) == (2, {"numerator": 0, "denominator": 3})
    assert (rows["bob"]["failed"], rows["bob"]["unfinished"]) == (2, 1)
    assert list(arena.work.iterdir()) == [] and nd.leftovers() == []


def test_mismatched_configuration_images_or_artifact_start_no_container(arena, binding):
    _, config, _ = binding
    reference = reference_candidate().encode()
    start = submitted(arena, "ann", "a1", reference)
    job, before = arena.job(start), len(JOURNAL)
    for artifact, change in ((reference + b"\n", {}), (wrapped(WRONG).encode(), {}),
                             (reference, {"candidate_image_id": VERIFIER_IMAGE}),
                             (reference, {"verifier_image_id": CANDIDATE_IMAGE}),
                             (reference, {"config": {**config, "case_count": config["case_count"] + 1}}),
                             (reference, {"config": {**config, "candidate_image": "gymhub-ci/native-candidate@sha256:"
                                                                                  + "0" * 64}})):
        with pytest.raises(BindingRefused):
            arena.verify(start, artifact, **change)
    assert len(JOURNAL) == before and nd.leftovers() == [] and list(arena.work.iterdir()) == []
    assert arena.job(start) == job and arena.journal_of(start)["records"] == []
    counts = arena.replay(start)
    assert (counts["started"], counts["unfinished"], counts["denominator"]) == (1, 1, 1)


def test_fresh_cpu_reverification_uses_the_same_receipt_and_one_ranked_start(arena):
    reference = reference_candidate().encode()
    start = submitted(arena, "ann", "a1", reference)
    arena.verify(start, reference)
    arena.publish(start)
    initial = arena.journal_of(start)
    first = arena.report_of(start)
    assert first["outcome"]["status"] == "passed"
    check = arena.recheck(start)
    before = len(JOURNAL)
    with pytest.raises(BindingRefused):
        arena.verify(check, reference + b" ")
    assert len(JOURNAL) == before
    arena.verify(check, reference)
    planned = {name for event, name in JOURNAL[before:] if event == "planned"}
    assert planned and planned == {name for event, name in JOURNAL[before:] if event == "removed"}
    second = arena.report_of(check)
    assert second["grant_id"] != first["grant_id"] and second["outcome"] == first["outcome"]
    proof = arena.evidence(second["evidence_digest"])
    assert proof["kind"] == "ci_native_reverification" and proof["parent"] == initial["head"]
    assert proof["ci_host"] == {"arch": "amd64", "class": "CPU amd64", "gpus": []}
    assert proof["initial_evidence_digest"] == first["evidence_digest"]
    assert proof["verdict"] == arena.evidence(first["evidence_digest"])
    assert proof["verdict"]["coverage"]["passed"] == EXEMPLAR["case_count"]
    done = arena.publish(check)
    assert done["publication"]["state"] == "published"
    assert arena.publish(check) == done
    arena.publish(start)
    journal = arena.journal_of(start)
    assert journal["receipt"] == initial["receipt"]
    original, revision = journal["records"]
    assert [original] == initial["records"]
    assert revision["revision"] == 2 and revision["previous"] == initial["head"]
    assert revision["reason"] == "reverification" and revision["artifact_digest"] == original["artifact_digest"]
    counts = arena.replay(check)
    assert counts["started"] == counts["denominator"] == counts["resolved"] == 1
    row, = arena.standings(["ann"])["rows"]
    assert row["resolved_rate"] == {"numerator": 1, "denominator": 1}
    assert not list(arena.work.iterdir()) and nd.leftovers() == []


def test_zz_every_container_of_this_module_was_confirmed_removed():
    require_or_skip(missing(), REQUIRED)
    planned = [name for event, name in JOURNAL if event == "planned"]
    removed = [name for event, name in JOURNAL if event == "removed"]
    assert planned and sorted(planned) == sorted(removed) and len(set(planned)) == len(planned)
    assert not any(event == "uncertain" for event, _ in JOURNAL)
    assert nd.leftovers() == []
