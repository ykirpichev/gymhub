"""Publishing must fail closed and preserve the admin's last decision."""
import json
from types import SimpleNamespace

import pytest

from gymhub.board import paper_budget, paper_release as release, papers
from learning import publish
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_paperpaths import _people, paper, raw


def sample():
    draft = raw()
    steps = draft["steps"]
    steps[0]["claims"] = [{"text": "The model waits for each token.", "page": 1,
                           "quote": "each token waits for the previous one"}]
    steps[1]["read"].pop()
    steps[1]["claims"] = [{"text": "The target verifies drafts.", "page": 2,
                           "quote": "the target model verifies them in one pass"}]
    steps[2]["claims"] = steps[2]["claims"][:1]
    steps[2]["prediction"] = {"prompt": "What happens to latency?", "options": ["It rises", "It falls"],
                              "correct": 1, "why": "The target verifies a batch."}
    for step in steps:
        step["aid"] = "" if step.get("recall") else "Walk through the proposed example one token at a time. " * 6
        step["check"].update(hint="Count target calls.", why="One pass verifies the entire draft.")
        step["check"]["prompt"] += " " + step["id"]
    return draft


def assess(draft, *, disagree=False, audit=None):
    def complete(provider, system, prompt, **kwargs):
        if system == release.WRITE:
            result = draft
        elif system == release.SOLVE:
            assert '"correct"' not in prompt and '"why"' not in prompt and '"answer"' not in prompt
            path, _ = release.pp.verify(paper(), draft)
            answers = [k for k, _ in release.blind(path)[1]]
            if disagree:
                answers[-1] += 1
            result = {"answers": answers}
        else:
            assert system == release.AUDIT
            result = {**dict.fromkeys(release.CRITERIA, True), "reason": ""} if audit is None else audit
        return SimpleNamespace(text=json.dumps(result), usd=0.01, stop="end")

    return release.assess(paper(), None, complete)


def test_approved_guest_path_and_practice_can_be_hidden_but_never_overwritten(board):
    owner, _ = _people(board)
    guest = client(board)
    path, report = assess(sample())
    assert report["review"] == [] and report["usd"] == 0.03
    assert release.save(board.store, paper().arxiv, path, report, 1) == "published"
    doc_id = path["id"]
    assert isinstance(board.store.get(papers.COLLECTION, doc_id)["path"], str)
    assert guest.get("/api/guest/papers/" + doc_id).json()["drafted"]["verified"]
    entry = guest.get("/api/guest/paper-practice").json()["papers"][0]
    assert entry["prediction"]["pages"] == [2] and entry["transfer"]["answer"] == 3
    assert owner.post("/api/admin/papers/" + doc_id, json={"action": "hide"}, headers=H).status_code == 200
    with pytest.raises(release.AlreadyHandled):
        release.save(board.store, paper().arxiv, path, report, 2)
    assert guest.get("/api/guest/paper-practice").json()["papers"] == []
    assert guest.get("/api/guest/papers/" + doc_id).status_code == 404


@pytest.mark.parametrize("mode", ["missing_field", "wrong_answer", "bad_quote", "no_hint", "reviewer_failed"])
def test_uncertain_is_private_and_has_review_reason(board, mode):
    owner, member = _people(board)
    draft = sample()
    if mode == "bad_quote":
        draft["steps"][2]["claims"][0]["quote"] = "A quote that never occurred anywhere in the paper."
    if mode == "no_hint":
        del draft["steps"][-1]["check"]["hint"]
    audit = {"safe": True} if mode == "missing_field" else None
    if mode == "reviewer_failed":
        audit = dict.fromkeys(release.CRITERIA, True)
        audit["conditions"] = "true"
    path, report = assess(draft, disagree=mode == "wrong_answer", audit=audit)
    assert report["review"]
    assert release.save(board.store, paper().arxiv, path, report, 1) == "draft"
    assert owner.get("/api/admin/papers").json()["papers"][0]["report"]["review"] == report["review"]
    assert member.get("/api/papers/" + path["id"]).status_code in (403, 404)
    assert client(board).get("/api/guest/papers/" + path["id"]).status_code == 404
    assert client(board).get("/api/guest/paper-practice").json()["papers"] == []


def test_unsafe_draft_and_invalid_answers_fail_closed():
    draft = sample()
    draft["blurb"] = "Read https://untrusted.example"
    with pytest.raises(ValueError):
        assess(draft)
    for answers in (None, [], [False], [0.0], ["0"]):
        assert release.disagreements([(0, None)], answers)
    assert release.disagreements([(1, .001)], [True])
    assert release.disagreements([(1, .001)], [float("nan")])


def test_daily_capacity_including_upgrade_and_late_retries(board):
    board.store.set(papers.META, "automatic", {"window": 1, "charged": ["a", "b"], "ids": ["a", "b"]})
    for window in (1, 2, 3):
        with pytest.raises(paper_budget.BudgetReached):
            release.reserve(board.store, "c", window)
    release.reserve(board.store, "c", 4)
    for window in (1, 4, 7):
        with pytest.raises(paper_budget.BudgetReached):
            release.reserve(board.store, "d", window)


def test_publisher_transmits_only_paper_ids_and_matching_exercises(tmp_path):
    (tmp_path / "QUEUE").write_text("2612.12345\n2612.12345\n")
    (tmp_path / "exercises.json").write_text('[{"relatedPaper":"2612.12345","check":{"prompt":"example"}}]')
    assert publish.batch(tmp_path) == [{"id": "2612.12345", "exercise": {"prompt": "example"}}]
    (tmp_path / "QUEUE").write_text("bad/id")
    with pytest.raises(ValueError):
        publish.batch(tmp_path)


def test_temporary_source_failure_can_recover_without_spending_an_extra_slot(board, monkeypatch):
    pid = paper().arxiv
    board.store.set(papers.META, "automatic", {"window": 4, "ids": [pid, "2612.00002"]})
    attempts = []

    def fetch(arxiv):
        attempts.append(arxiv)
        if len(attempts) == 1:
            raise release.httpx.ReadTimeout("timeout")
        return paper()

    monkeypatch.setattr(release.pp, "fetch", fetch)
    monkeypatch.setattr(release.time, "sleep", lambda delay: None)
    approved = assess(sample())
    monkeypatch.setattr(release, "assess", lambda source, exercise, complete: approved)
    items = [{"id": pid}, {"id": "2612.00003"}]
    assert not release.run(board.store, items, 4)
    assert not release.run(board.store, items, 4)
    assert not release.run(board.store, [{"id": "2612.00004"}], 7, list(papers.PRACTICE)[:3])
    assert board.store.get(papers.META, "practice")["window"] == 7
    assert attempts == [pid, pid]
    assert board.store.get(papers.META, "automatic")["charged"] == [pid]
    assert board.store.get(papers.META, "daily")["count"] == 1


def test_partial_job_receipt_still_checks_successes_and_reports_drafts(tmp_path, monkeypatch):
    items = [{"id": "2612.00001"}, {"id": "2612.00002"}, {"id": "2612.00003"}]
    keys = list(papers.PRACTICE)[:3]
    rows = [dict(id=item["id"], status=status) for item, status in zip(items, ("failed", "draft", "published"))]
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr(publish.subprocess, "run", lambda cmd: SimpleNamespace(returncode=1))
    monkeypatch.setattr(publish.subprocess, "check_output", lambda cmd: json.dumps([{"jsonPayload": {"results": rows, "exercises": keys}}]))
    import io
    monkeypatch.setattr(publish, "urlopen", lambda *a, **kw: io.StringIO(json.dumps({"exercises": [papers.PRACTICE[k] for k in keys]})))
    seen = []
    monkeypatch.setattr(publish, "public", lambda pid: seen.append(pid) or True)
    with pytest.raises(RuntimeError, match="processing failure"):
        publish.publish(items, keys)
    assert seen == ["2612.00003"]
    summary = (tmp_path / "summary").read_text()
    assert "1 published" in summary and "1 awaiting review" in summary and "2612.00001" in summary


@pytest.mark.parametrize("outcome", ["corrected", "unchanged", "still_uncertain", "unsafe", "missing_vote", "invalid_quote"])
def test_one_edit_requires_new_blind_and_editorial_checks(outcome):
    calls = []
    draft = sample()

    def complete(provider, system, prompt, **kwargs):
        calls.append(system)
        if system == release.WRITE:
            result = draft
        elif system == release.REVISE:
            assert "narrow the claim" in prompt
            result = sample()
            if outcome != "unchanged":
                result["steps"][0]["claims"][0]["text"] = "A token waits for the previous one."
            if outcome == "invalid_quote":
                result["steps"][0]["claims"][0]["quote"] = "Invented quote that does not appear anywhere"
        elif system == release.SOLVE:
            assert "narrow the claim" not in prompt and '"answer"' not in prompt
            result = {"answers": [v for v, _ in release.blind(release.pp.verify(paper(), draft)[0])[1]]}
        else:
            assert system == release.AUDIT and "narrow the claim" not in prompt
            result = dict.fromkeys(release.CRITERIA, True)
            result["reason"] = ""
            if calls.count(system) == 1 or outcome == "still_uncertain":
                result.update(evidence=False, reason="narrow the claim")
                if outcome == "unsafe":
                    result["safe"] = False
                if outcome == "missing_vote":
                    del result["teaching"]
        return SimpleNamespace(text=json.dumps(result), usd=0.01, stop="end")

    path, report = release.assess(paper(), None, complete)
    assert bool(report["review"]) == (outcome != "corrected")
    assert calls.count(release.REVISE) == int(outcome not in {"unsafe", "missing_vote"})
    assert calls.count(release.SOLVE) == calls.count(release.AUDIT) == (2 if outcome in {"corrected", "still_uncertain"} else 1)
    assert report["usd"] == pytest.approx(len(calls) * .01)
    if outcome == "corrected":
        assert path["steps"][0]["claims"][0][0] == "A token waits for the previous one."


def test_verified_practice_ships_without_a_paper_and_rejects_unknown_keys(board):
    guest = client(board)
    keys = list(papers.PRACTICE)[::12][:3]
    with pytest.raises(ValueError):
        release.release_practice(board.store, keys[:2] + ["untrusted"], 5)
    assert not release.run(board.store, [], 5, keys)
    assert release.release_practice(board.store, keys[::-1], 5) == keys
    payload = guest.get("/api/guest/paper-practice").json()
    assert payload["exercises"] == [papers.PRACTICE[k] for k in keys]
    assert not payload["papers"]
    assert release.release_practice(board.store, keys[::-1], 6) == keys[::-1]
    assert release.release_practice(board.store, keys, 5) == keys[::-1]


def test_missed_window_runs_once_and_uses_checked_practice(board, monkeypatch):
    monkeypatch.delenv("GYMHUB_PAPER_BATCH", raising=False)
    monkeypatch.setenv("GYMHUB_PAPER_TIMER", "1")
    calls = []
    def fallback(store, window):
        calls.append(window)
        return [], list(papers.PRACTICE)[:3], True
    monkeypatch.setattr(release, "fallback_batch", fallback)
    assert not release.main(board.store, 90)
    assert not release.main(board.store, 90)
    assert not release.main(board.store, 89)
    assert calls == [90]
    assert board.store.get(papers.META, "practice")["window"] == 90


def test_fallback_filters_sources_and_rotates_all_variants(board, monkeypatch):
    def feed(self, url, params):
        today = params["date"]
        rows = [{"paper": {"id": pid, "title": "Inference", "publishedAt": today}}
                for pid in ["2205.14135", "not-an-id", "2612.12345", "2612.12345"]]
        return release.httpx.Response(200, json=rows, request=release.httpx.Request("GET", url))
    monkeypatch.setattr(release.httpx.Client, "get", feed)
    keys = []
    for window in range(83212, 83244):
        batch, selection, available = release.fallback_batch(board.store, window)
        assert available and batch == [{"id": "2612.12345"}]
        keys.extend(selection)
    assert len(set(keys)) == len(keys) == 96
