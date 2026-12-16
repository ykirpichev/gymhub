"""Source-directed edits must still clear every release gate and preserve moderation."""
import json
from types import SimpleNamespace

import pytest

from gymhub.board import paper_repair as repair, paper_release as release, papers
from tests.test_board_auth import board, client  # noqa: F401
from tests.test_paper_release import sample
from tests.test_paperpaths import paper


def held(store):
    path, report = release.pp.verify(paper(), sample())
    report.update(model="author", usd=0.01, review=["Check conditions, transfer. Missing baseline detail"])
    assert release.save(store, paper().arxiv, path, report, 1) == "draft"
    return path["id"], store.get(papers.COLLECTION, path["id"])


def test_numerals_in_a_model_name_must_be_in_the_quote_and_repaired_before_solving():
    source = paper()
    source.pages[1] += "\nModel H200"
    draft = sample()
    draft["steps"][2]["claims"][0]["text"] = "2.4x lower latency than greedy decoding on H200."
    calls = []

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        if system == release.WRITE:
            result = draft
        elif system == release.REVISE:
            assert '"missing_numbers": ["200"]' in prompt and '"page": 2' in prompt
            result = sample()
        else:
            assert "missing_numbers" not in prompt
            if system == release.SOLVE:
                assert '"correct"' not in prompt and '"answer"' not in prompt
                keys = release.blind(release.pp.verify(source, sample())[0])[1]
                result = {"answers": [k for k, _ in keys]}
            else:
                result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
        return SimpleNamespace(text=json.dumps(result), usd=0.01, stop="end")

    path, report = release.assess(source, None, complete)
    assert calls == [release.WRITE, release.REVISE, release.SOLVE, release.AUDIT]
    assert report["review"] == [] and report["revised"] == ["evidence"]
    assert "H100" in path["steps"][2]["claims"][0][0]


@pytest.mark.parametrize("outcome", ["pass", "wrong_key", "unsafe", "new_concern", "concurrent_edit"])
def test_revalidate_held_draft(board, monkeypatch, outcome):
    doc_id, original = held(board.store)
    revised = sample()
    revised["steps"][0]["aid"] += "Keep the target and workload fixed."
    attempts = []

    def complete(provider, system, prompt, **kwargs):
        attempts.append(system)
        if system == release.DIAGNOSE:
            assert "Missing baseline detail" in prompt
            result = {"controls": "fix the workload"}
        elif system == release.REVISE:
            if attempts.count(release.REVISE) == 1:
                assert "fix the workload" in prompt
            result = revised
        else:
            assert "Missing baseline detail" not in prompt and "fix the workload" not in prompt
            if system == release.SOLVE:
                keys = release.blind(release.pp.verify(paper(), revised)[0])[1]
                result = {"answers": [key for key, _ in keys]}
                if outcome == "wrong_key":
                    result["answers"][-1] += 1
            else:
                result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
                if outcome == "unsafe":
                    result.update(safe=False, reason="Unsafe")
                if outcome == "new_concern":
                    result.update(transfer=False, reason="Repeated problem")
                if outcome == "concurrent_edit":
                    board.store.set(papers.COLLECTION, doc_id, {"status": "hidden"}, merge=True)
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end")

    assess = release.assess
    monkeypatch.setattr(release, "fetch_source", lambda pid: paper())
    monkeypatch.setattr(release, "assess", lambda *a, **kw: assess(*a, complete=complete, **kw))
    if outcome == "concurrent_edit":
        with pytest.raises(release.AlreadyHandled):
            repair.repair(board.store, paper().arxiv)
        assert board.store.get(papers.COLLECTION, doc_id)["status"] == "hidden"
        return

    receipt = repair.repair(board.store, paper().arxiv)
    assert receipt["outcome"] == ("published" if outcome == "pass" else "draft")
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_repair"]["path"] == original["path"]
    assert saved["before_repair"]["report"] == original["report"]
    public = client(board).get("/api/guest/papers/" + doc_id)
    if outcome == "pass":
        assert public.json()["drafted"]["verified"] is True
        assert "before_repair" not in public.json() and "report" not in public.json()
    else:
        assert public.status_code == 404
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, paper().arxiv)
    assert attempts.count(release.DIAGNOSE) == 1 and attempts.count(release.SOLVE) == 1
    assert attempts.count(release.AUDIT) == int(outcome != "wrong_key")


def test_exclude_manual_unsafe_and_incomplete_drafts(board):
    doc_id, doc = held(board.store)
    for changes in [{"edited": True}, {"status": "hidden"}, {"requested_by": "member"},
                    {"updated_at": 1}, {"status": "published"},
                    {"report": {"review": ["Check safe, transfer. Not safe"]}},
                    {"report": {"review": ["Incomplete editorial review"]}},
                    {"report": {"review": ["Independent solution incomplete"]}}]:
        with pytest.raises(release.AlreadyHandled):
            repair.eligible({**doc, **changes}, paper().arxiv, doc_id)


def test_reordering_answers_does_not_count_as_fixing_a_held_lesson():
    revised = sample()
    old, _ = release.pp.verify(paper(), revised)
    revised["steps"][0]["check"]["choices"].reverse()
    with pytest.raises(ValueError, match="Unchanged lesson"):
        release.validate(paper(), revised, None, None, [release.lesson_content(old)])
