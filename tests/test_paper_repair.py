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
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end", input_tokens=100, output_tokens=100)

    monkeypatch.setattr(release, "fetch_source", lambda pid: paper())
    monkeypatch.setattr(release.llm, "complete", complete)
    if outcome == "concurrent_edit":
        with pytest.raises(release.AlreadyHandled):
            repair.repair(board.store, paper().arxiv)
        assert board.store.get(papers.COLLECTION, doc_id)["status"] == "hidden"
        return

    receipt = repair.repair(board.store, paper().arxiv)
    ledger = board.store.get(papers.META, "automatic-cost-" + papers._today()[:7])
    assert ledger["micro_usd"] == round(receipt["cost"] * 1_000_000)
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


@pytest.mark.parametrize("broken", [True, False])
def test_relink_only_to_an_actual_source_passage(broken):
    raw = sample()
    step = raw["steps"][0]
    step["read"][0].update(find="missing heading", page=3)
    if broken:
        step["claims"][0]["quote"] = "Invented citation that never appeared."
    corrected, anchored = release.anchor_links(paper(), raw)
    path, report = release.pp.verify(paper(), corrected)
    assert bool(report["links_dropped"]) == broken
    assert bool(report["claims_dropped"]) == broken
    assert anchored == ([] if broken else ["problem"])
    if not broken:
        assert path["steps"][0]["read"] == [["Source passage", 1]]
        assert not release.issues(path, report)


def test_scoped_edits_cannot_change_other_steps_or_insert_a_grade():
    for edits in ({"problem": {}}, {"recall": {"verified": True}}, {"recall": {"id": "new"}}, {}):
        with pytest.raises(ValueError):
            release.patch_steps(sample(), edits, ["recall"])


@pytest.mark.parametrize("mode", ["scheduled", "held", "disagree", "concern", "unsafe", "updated", "changed_source"])
def test_targeted_transfer_fix_still_requires_full_revalidation(board, monkeypatch, mode):
    source = paper()
    raw = sample()
    path, report = release.pp.verify(source, raw)
    report.update(model="author", usd=0.01, review=["Check transfer. Same calculation"], repair_criteria=["transfer"],
                  source_hash=release.source_hash(source))
    release.save(board.store, source.arxiv, path, report, 1)
    doc_id = path["id"]
    snapshot = board.store.get(papers.COLLECTION, doc_id)
    snapshot["before_repair"] = {"path": "original", "report": {}}
    if mode == "updated":
        snapshot["updated_at"] += 1
    if mode == "changed_source":
        source.pages[0] += "New revision"
    if mode == "unsafe":
        snapshot["report"]["review"] = ["Check safe. Unsafe"]
    board.store.set(papers.COLLECTION, doc_id, snapshot)
    calls = []
    check = {"kind": "choice", "prompt": "How many batches for six jobs if a batch holds two?",
             "choices": [["Two", False], ["Three", True], ["Four", False]],
             "hint": "Count jobs per batch.", "why": "Six divided by two gives three batches."}

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        if system == release.WRITE:
            result = raw
        elif system == release.CHALLENGE:
            assert '"tasks": ["recall"]' in prompt and "Same calculation" in prompt
            result = {"recall": {"check": check}, "contrast": {"original": "six jobs", "replacement": "eight jobs",
                                                               "answer": 2, "why": "Eight divided by two is four."}}
        elif system == release.SOLVE:
            assert "Same calculation" not in prompt and '"correct"' not in prompt
            if release.CHALLENGE in calls:
                assert check["prompt"] in prompt
            shown = json.loads(prompt.rsplit("\n\n", 1)[1])["questions"]
            questions, keys = release.blind(path)
            if release.CHALLENGE in calls:
                assert "eight jobs" in shown[-1]["prompt"] and "six jobs" in shown[-2]["prompt"]
                questions[-1:] = [{"options": ["Three", "Four"]}] * 2
                keys[-1:] = [(0, None), (1, None)]
            result = {"answers": [q["options"].index(orig["options"][k]) if tol is None else k
                                  for q, orig, (k, tol) in zip(shown, questions, keys, strict=True)]}
            if mode == "disagree":
                result["answers"][-1] += 1
        else:
            assert system == release.AUDIT and "Same calculation" not in prompt
            result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
            if mode == "scheduled" and release.CHALLENGE not in calls:
                result.update(transfer=False, reason="Same calculation")
            if mode == "concern":
                result.update(reason="Still unclear")
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end", input_tokens=100, output_tokens=100)

    if mode == "scheduled":
        revised, checked = release.assess(source, None, complete)
        assert not checked["review"] and revised["steps"][:-1] == path["steps"][:-1]
        assert calls == [release.WRITE, release.SOLVE, release.AUDIT, release.CHALLENGE, release.SOLVE, release.AUDIT]
        return
    monkeypatch.setattr(release, "fetch_source", lambda pid: source)
    monkeypatch.setattr(release.llm, "complete", complete)
    if mode in {"unsafe", "updated", "changed_source"}:
        with pytest.raises(ValueError if mode == "changed_source" else release.AlreadyHandled):
            repair.repair(board.store, source.arxiv, focus="")
        assert not calls
        return
    receipt = repair.repair(board.store, source.arxiv, focus="")
    assert calls == [release.CHALLENGE, release.SOLVE] + ([] if mode == "disagree" else [release.AUDIT])
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_repair"] == snapshot["before_repair"]
    assert saved["before_focus"]["path"] == snapshot["path"]
    guest = client(board).get("/api/guest/papers/" + doc_id)
    if mode == "held":
        assert receipt["outcome"] == "published"
        assert guest.json()["steps"][-1]["check"]["prompt"] == check["prompt"]
        assert "before_focus" not in guest.json()
        assert "eight jobs" not in guest.text and saved["report"]["contrast_verified"]
    else:
        assert receipt["outcome"] == "draft" and guest.status_code == 404
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, source.arxiv, focus="")


@pytest.mark.parametrize("extra,valid", [(1, False), (2, True), (3, False)])
def test_select_primary_reading_only_if_all_links_verify_and_one_matches_the_quote(extra, valid):
    raw = sample()
    raw["steps"][0]["read"].append({"page": extra, "find": "3 Method" if extra != 1 else "1 Introduction",
                                    "label": "Also read"})
    fixed, changes = release.anchor_links(paper(), raw)
    assert len(fixed["steps"][0]["read"]) == (1 if valid else 2)
    assert changes == (["problem"] if valid else [])


@pytest.mark.parametrize("case", ["approve", "reject", "stale", "unsafe", "unchanged", "surplus"])
def test_bound_results_correction_never_writes_a_verdict(board, monkeypatch, case):
    source = paper()
    raw = sample()
    if case == "surplus":
        raw["steps"][2]["read"].append({"page": 1, "find": "1 Introduction", "label": "Introduction"})
    path, report = release.pp.verify(source, raw)
    report.update(model="author", usd=0.01, review=["Check conditions. Specify workload"],
                  repair_criteria=["conditions"], source_hash=release.source_hash(source))
    if case == "unsafe":
        report.update(review=["Check safe. Unsafe"])
    if case == "surplus":
        report.update(review=["Check source coverage"])
    release.save(board.store, source.arxiv, path, report, 1)
    doc_id = path["id"]
    old = board.store.get(papers.COLLECTION, doc_id)
    edit = {"id": doc_id, "at": old["updated_at"], "results": {"aid": path["steps"][2]["aid"]}}
    if case != "unchanged":
        edit["results"]["aid"] += " Compare with greedy decoding on an H100."
    if case == "stale":
        edit["at"] -= 1
    calls = []

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        assert "Specify workload" not in prompt
        if system == release.SOLVE:
            assert '"correct"' not in prompt
            candidate = release.pp.verify(source, release.restore(path))[0]
            result = {"answers": [k for k, _ in release.blind(candidate)[1]]}
        else:
            assert system == release.AUDIT
            result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
            if case == "reject":
                result.update(conditions=False, reason="Check workload again")
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end", input_tokens=100, output_tokens=100)

    monkeypatch.setattr(release, "fetch_source", lambda pid: source)
    monkeypatch.setattr(release.llm, "complete", complete)
    if case in {"stale", "unsafe", "unchanged"}:
        with pytest.raises(ValueError if case == "unchanged" else release.AlreadyHandled):
            repair.repair(board.store, source.arxiv, correction=edit)
        assert not calls and board.store.get(papers.COLLECTION, doc_id) == old
        return
    receipt = repair.repair(board.store, source.arxiv, correction=edit)
    assert calls == [release.SOLVE, release.AUDIT]
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_correction"]["path"] == old["path"]
    assert receipt["outcome"] == ("draft" if case == "reject" else "published")
    assert saved["report"]["source_correction"] is True
    public = client(board).get("/api/guest/papers/" + doc_id)
    if case == "reject":
        assert public.status_code == 404
    else:
        assert "before_correction" not in public.json() and public.json()["drafted"]["verified"]
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, source.arxiv, correction=edit)


@pytest.mark.parametrize("case", ["ok", "same_key", "bad_edit", "leak", "manual", "incomplete", "stale", "changed"])
def test_repair_spoiler_and_weak_exercise_without_operator_answers(board, monkeypatch, case):
    source = paper()
    raw = sample()
    path, report = release.pp.verify(source, raw)
    report.update(model="author", usd=0.01, source_hash=release.source_hash(source),
                  review=["Check prediction, exercises. Figure leaks outcome"], repair_criteria=["prediction", "exercises"])
    release.save(board.store, source.arxiv, path, report, 2)
    doc_id = path["id"]
    snapshot = board.store.get(papers.COLLECTION, doc_id)
    snapshot["before_correction"] = {"path": "earlier", "report": {}}
    if case == "manual":
        snapshot["edited"] = True
    if case == "incomplete":
        snapshot["report"]["review"].append("Independent solution incomplete")
    if case == "changed":
        source.pages[0] += "extra"
    if case == "stale":
        snapshot["updated_at"] += 1
    board.store.set(papers.COLLECTION, doc_id, snapshot)
    calls = []
    prediction = {**raw["steps"][2]["prediction"], "prompt": "Compared with greedy decoding, how does latency change?"}
    recall = {"kind": "choice", "prompt": "How many trips for six bags at two per trip?",
              "choices": [["Two", False], ["Three", True], ["Four", False]],
              "why": "Six bags take three trips.", "hint": "Count loads."}

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        data = json.loads(prompt.rsplit("\n\n", 1)[1])
        if system == release.CHALLENGE:
            assert data["tasks"] == ["prediction", "recall"] and "Figure leaks outcome" in prompt
            result = {"prediction": prediction, "recall": {"check": recall},
                      "contrast": {"original": "absent" if case == "bad_edit" else "six bags",
                                   "replacement": "eight bags", "answer": 1 if case == "same_key" else 2,
                                   "why": "Eight divided by two gives four trips."}}
        elif system == release.SOLVE:
            assert "Figure leaks outcome" not in prompt and '"correct"' not in prompt and '"why"' not in prompt
            assert len(data["questions"]) == 7 and data["questions"][2]["prompt"] == prediction["prompt"]
            base, keys = release.blind(path)
            answers = [q["options"].index(original["options"][k]) if tol is None else k
                       for q, original, (k, tol) in zip(data["questions"][:5], base[:5], keys[:5], strict=True)]
            result = {"answers": answers + [q["options"].index(label) for q, label in
                                            zip(data["questions"][-2:], ("Three", "Four"), strict=True)]}
        else:
            assert system == release.AUDIT and "Figure leaks outcome" not in prompt
            assert data["draft"]["prediction_first"] and "correct" not in data["preview"]["prediction"]
            assert "steps" not in data["preview"] and "pdf" not in data["preview"]
            assert "eight bags" in data["contrast"]["prompt"]
            result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
            if case == "leak":
                result["reason"] = "Still a cue"
        return SimpleNamespace(text=json.dumps(result), usd=.01, stop="end", input_tokens=100, output_tokens=100)

    monkeypatch.setattr(release, "fetch_source", lambda pid: source)
    monkeypatch.setattr(release.llm, "complete", complete)
    if case not in {"ok", "leak"}:
        with pytest.raises(release.AlreadyHandled if case in {"manual", "incomplete", "stale"} else ValueError):
            repair.repair(board.store, source.arxiv, teaching=True)
        assert calls == ([release.CHALLENGE] if case in {"bad_edit", "same_key"} else [])
        assert board.store.get(papers.COLLECTION, doc_id) == snapshot
        return
    receipt = repair.repair(board.store, source.arxiv, teaching=True)
    assert receipt["outcome"] == ("published" if case == "ok" else "draft")
    assert calls == [release.CHALLENGE, release.SOLVE, release.AUDIT]
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_teaching"]["path"] == snapshot["path"]
    assert saved["before_correction"] == snapshot["before_correction"]
    public = client(board).get("/api/guest/papers/" + doc_id)
    if case == "ok":
        assert public.json()["prediction_first"] and "eight bags" not in public.text and "before_teaching" not in public.text
    else:
        assert public.status_code == 404
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, source.arxiv, teaching=True)
