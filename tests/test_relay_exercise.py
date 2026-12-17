"""Compute the answers again from the concrete reports, independently of generator traces."""
import json
from types import SimpleNamespace

import pytest

from gymhub.board import paper_release as release, paper_repair as repair, papers, relay_exercise
from tests.test_board_auth import board, client  # noqa: F401
from tests.test_paper_release import sample
from tests.test_paperpaths import paper


def solve(values, last):
    weights = dict(zip("ABCD", values))
    all_ids = "AADCD" + last

    def winner(ids):
        diff = sum(weights[k] * (1 if k in "AB" else -1) for k in ids)
        assert diff != 0
        return "East" if diff > 0 else "West"

    return len(set(all_ids)) - 1, winner(set(all_ids)), winner(all_ids)


def test_relay_counterfactuals_change_both_answers_and_both_need_filtering():
    cases = list(relay_exercise.instances())
    assert len(cases) > 1
    for seed, (weights, first, second) in enumerate(cases):
        generated = relay_exercise.generate(seed)
        check, twin = generated["recall"]["check"], generated["contrast"]
        assert release.pp._check_ok(check) is None
        assert check["prompt"].count(twin["original"]) == 1
        assert first[1][0] != second[1][0] and first[1][1] != second[1][1]
        key = next(i for i, (_, right) in enumerate(check["choices"]) if right)
        assert key != twin["answer"]
        for (last, answer, _), index in [(first, key), (second, twin["answer"])]:
            n, a, b = solve(weights, last)
            assert a != b and (n, a, b) == answer
            assert check["choices"][index][0] == f"{n} IDs, {a} with filtering and {b} without."


@pytest.mark.parametrize("outcome", ["pass", "disagree", "concern", "different_method", "edited", "prior_failure"])
def test_relay_after_teaching_requires_all_checks(board, monkeypatch, outcome):
    raw = sample()
    if outcome != "different_method":
        raw["steps"][1]["aid"] += "Use the recipient fingerprint to relay once and avoid an echo."
    source = paper()
    path, report = release.pp.verify(source, raw)
    report.update(model="author", usd=0.02, source_hash=release.source_hash(source),
                  review=["Check exercises, transfer. Unclear filtering"], repair_criteria=["exercises", "transfer"],
                  contrast_verified=outcome != "prior_failure")
    release.save(board.store, source.arxiv, path, report, 1)
    doc_id = path["id"]
    snapshot = board.store.get(papers.COLLECTION, doc_id)
    snapshot["before_teaching"] = {"path": "old", "report": {}}
    if outcome == "edited":
        snapshot["edited"] = True
    board.store.set(papers.COLLECTION, doc_id, snapshot)
    calls = []

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        assert "Unclear filtering" not in prompt
        if system == release.SOLVE:
            assert '"correct"' not in prompt and '"why"' not in prompt
            shown = json.loads(prompt.rsplit("\n\n", 1)[1])["questions"]
            assert len(shown) == 8
            candidate = release.challenge(release.restore(path), {"criteria": ["transfer"]}, None, None)
            checked = release.pp.verify(source, candidate)[0]
            keys = [key for key, _ in release.blind(checked)[1]]
            keys.extend(shown[-1]["options"].index(candidate[field]["target"]) for field in ("_contrast", "_history"))
            assert len(set(keys[-3:])) == 3
            if outcome == "disagree":
                keys[-1] = keys[-2]
            result = {"answers": keys}
        else:
            assert system == release.AUDIT
            result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
            if outcome == "concern":
                result.update(transfer=False, reason="Still unclear")
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end")

    assess = release.assess
    monkeypatch.setattr(release, "fetch_source", lambda pid: source)
    def checked_assessment(paper, suggestion, *args, **kwargs):
        return assess(paper, suggestion, complete, **kwargs)
    monkeypatch.setattr(release, "assess", checked_assessment)
    if outcome in {"different_method", "edited", "prior_failure"}:
        with pytest.raises(release.AlreadyHandled):
            repair.repair(board.store, source.arxiv, simulate=True)
        assert not calls
        return
    receipt = repair.repair(board.store, source.arxiv, simulate=True)
    assert calls == [release.SOLVE] + ([] if outcome == "disagree" else [release.AUDIT])
    assert receipt["outcome"] == ("published" if outcome == "pass" else "draft")
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_multicast"]["path"] == snapshot["path"]
    assert saved["before_teaching"] == snapshot["before_teaching"]
    assert saved["report"]["simulation"] == "multicast"
    public = client(board).get("/api/guest/papers/" + doc_id)
    if outcome == "pass":
        assert "before_multicast" not in public.json() and "contrast" not in public.json()
    else:
        assert public.status_code == 404
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, source.arxiv, simulate=True)
