"""Title-aware comparisons, two independent negative controls and held-draft protections."""
import json
import re
from copy import deepcopy
from types import SimpleNamespace

import pytest

from gymhub.board import paper_release as release, paper_repair as repair, papers, prediction_repair as pr, relay_exercise
from tests.test_board_auth import board, client  # noqa: F401
from tests.test_paper_release import sample
from tests.test_paperpaths import paper


def test_multicast_inventories_and_history_both_matter():
    for seed in range(64):
        item = relay_exercise.recipient_task(seed)
        check = item["recall"]["check"]
        assert release.pp._check_ok(check) is None
        principal = next(i for i, (_, right) in enumerate(check["choices"]) if right)
        assert len({principal, item["contrast"]["answer"], item["history"]["answer"]}) == 3
        signatures = set()
        for key in (None, "contrast", "history"):
            prompt, index = check["prompt"], principal
            if key:
                change = item[key]
                assert prompt.count(change["original"]) == 1
                prompt = prompt.replace(change["original"], change["replacement"])
                index = change["answer"]
            north, south, first, second, last = re.search(
                r"North starts with (\w+) and South starts with (\w+).*batches (\w+), (\w+), then (\w+)", prompt
            ).groups()
            # Independent closed-form check of the final echoes for North.
            initial = set(north) - set(south)
            remaining = set(last) - set(first + second)
            expected = initial & remaining
            assert len(expected) == 2
            assert expected != initial and expected != remaining & set(north)
            assert check["choices"][index][0] == " and ".join(sorted(expected))
            signatures.add((frozenset(north + south), frozenset(first + second + last), len(expected),
                            len(set(first + second)), len(south)))
        assert len(signatures) == 1


def table():
    source = paper()
    source.pages[1] += (
        "\nAcc.: accuracy (%); CK: common-knowledge vote share (%); Tok.: thousands"
        "\nModel Amber Model Jade Model Azure"
        "\nMethod Acc.↑CK↓Tok.↓ Acc.↑CK↓Tok.↓ Acc.↑CK↓Tok.↓"
        "\nSpeculative Widgets (ours) 74.2 11.3 3.8 81.2 8.1 4.1 79.2 4.3 2.9"
    )
    return source


def result_step():
    step = sample()["steps"][2]
    return {"columns": ["Model Amber", "Model Jade", "Model Azure"], "title": "Compare decisions", "read": step["read"], "claims": step["claims"], "check": step["check"],
            "aid": step["aid"] + " Amber 74.2%, Jade 81.2% and 8.1%, Azure 79.2% and 4.3%.",
            "prediction": {"prompt": "Which system has the lower error share under the same protocol?",
                           "options": ["Model Jade", "Model Azure"], "correct": 1,
                           "why": "Azure reported 4.3% against Jade at 8.1%."}}


def test_selection_is_source_driven_and_requires_conflicting_rankings():
    source = table()
    row = pr.metric_conflict(source, "Speculative Widgets")
    assert (row["highest_accuracy_column"], row["lowest_error_column"]) == (2, 3)
    assert not pr.metric_conflict(source, "Different Method")
    for replacement in ("89.1", "81.2", "98.0", "bad"):
        updated = deepcopy(source)
        updated.pages[1] = updated.pages[1].replace("79.2", replacement)
        assert not pr.metric_conflict(updated, "Speculative Widgets")


@pytest.mark.parametrize("problem", ["swapped", "title", "missing", "unchanged", "wrong_page", "wrong_values", "wrong_column"])
def test_reframe_rejects_unsupported_comparison(problem):
    source = table()
    step = result_step()
    old = sample()["steps"][2]["prediction"]
    row = pr.metric_conflict(source, "Speculative Widgets")
    pr.verify_change(source, old, step, row)
    if problem == "swapped":
        step["prediction"]["correct"] = 0
    if problem == "title":
        source.title += " beats Model Jade"
    if problem == "wrong_column":
        step["prediction"]["options"][0] = "Model Amber"
    if problem == "missing":
        step["prediction"]["options"][1] = "Model Ruby"
    if problem == "unchanged":
        old["options"] = step["prediction"]["options"][::-1]
    if problem == "wrong_page":
        step["read"][0]["page"] = 1
    if problem == "wrong_values":
        step["prediction"]["why"] = "Azure had 4.2% against Jade at 8.1%."
    with pytest.raises(ValueError):
        pr.verify_change(source, old, step, row)


@pytest.mark.parametrize("mode", ["pass", "wrong_history", "title_leak", "incomplete", "prior_disagreement", "unrelated"])
def test_replace_both_tasks_once_only_after_actionable_review(board, monkeypatch, mode):
    source = table()
    raw = sample()
    raw["steps"][1]["aid"] += "A recipient fingerprint lets the relay avoid an echo."
    path, report = release.pp.verify(source, raw)
    report.update(model="author", usd=0.01, source_hash=release.source_hash(source),
                  review=["Check prediction, transfer. Indirect title cue and shortcut"],
                  repair_criteria=["prediction", "transfer"], simulation="relay", contrast_verified=True)
    if mode == "incomplete":
        report["review"] = ["Incomplete editorial review"]
    if mode == "unrelated":
        report["review"] = ["Check prediction, transfer. Other issue"]
    if mode == "prior_disagreement":
        report["contrast_verified"] = False
    release.save(board.store, source.arxiv, path, report, 1)
    doc_id = path["id"]
    snapshot = board.store.get(papers.COLLECTION, doc_id)
    snapshot.update(before_teaching={"path": "original"}, before_simulation={"path": "earlier"})
    board.store.set(papers.COLLECTION, doc_id, snapshot)
    calls = []

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        data = json.loads(prompt.rsplit("\n\n", 1)[1])
        if system == release.REFRAME:
            assert "Indirect title cue" in prompt and data["metric_conflict"]["lowest_error_column"] == 3
            value = result_step()
        else:
            assert "Indirect title cue" not in prompt
            if system == release.SOLVE:
                assert "correct" not in data and '"why"' not in prompt
                assert len(data["questions"]) == 8
                candidate = release.challenge(release.restore(path), {"criteria": ["transfer"]}, None, None)
                candidate["steps"][2].update(result_step())
                checked = release.pp.verify(source, candidate)[0]
                keys = [k for k, _ in release.blind(checked)[1]]
                keys.extend(data["questions"][-1]["options"].index(candidate[k]["target"])
                            for k in ("_contrast", "_history"))
                if mode == "wrong_history":
                    keys[-1] = keys[-2]
                value = {"answers": keys}
            else:
                assert system == release.AUDIT and data["preview"]["full"] == source.title
                assert data["history_variation"]["correct"] != data["contrast"]["correct"]
                value = {**dict.fromkeys(release.CRITERIA, True), "reason": ""}
                if mode == "title_leak":
                    value.update(prediction=False, reason="The title still reveals the result")
        return SimpleNamespace(text=json.dumps(value), usd=.01, stop="end")

    monkeypatch.setattr(release, "fetch_source", lambda pid: source)
    monkeypatch.setattr(repair.paper_budget, "completion", lambda store: complete)
    if mode in {"incomplete", "unrelated", "prior_disagreement"}:
        with pytest.raises(release.AlreadyHandled):
            repair.repair(board.store, source.arxiv, simulate=True)
        assert not calls
        return
    receipt = repair.repair(board.store, source.arxiv, simulate=True)
    assert calls == [release.REFRAME, release.SOLVE] + ([] if mode == "wrong_history" else [release.AUDIT])
    saved = board.store.get(papers.COLLECTION, doc_id)
    assert saved["before_simulation"] == snapshot["before_simulation"]
    assert saved["before_multicast"]["path"] == snapshot["path"]
    assert saved["report"]["reframed"] and saved["report"]["simulation"] == "multicast"
    public = client(board).get("/api/guest/papers/" + doc_id)
    if mode == "pass":
        assert receipt["outcome"] == "published" and public.json()["full"] == source.title
        assert not {"before_multicast", "_history", "_contrast", "report"} & public.json().keys()
    else:
        assert receipt["outcome"] == "draft" and public.status_code == 404
    with pytest.raises(release.AlreadyHandled):
        repair.repair(board.store, source.arxiv, simulate=True)
