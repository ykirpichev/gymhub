"""Offline batch requests and validation. No credentials, paper downloads or model calls."""
import json
from dataclasses import asdict
from datetime import date

import httpx
import pytest

from gymhub import paperbatch as batch
from tests.test_paperpaths import paper, raw


def draft():
    data = raw()
    problem, method, result, _, recall = data["steps"]
    problem["claims"] = [{"page": 1, "text": "Tokens wait.", "quote": "each token waits for the previous one"}]
    method["claims"] = [{"page": 2, "text": "Draft several tokens.", "quote": "The draft model proposes k tokens"}]
    result["claims"] = result["claims"][:1]
    method["read"] = method["read"][:1]
    result["prediction"] = dict(prompt="What happens?", options=["Faster", "Slower"], correct=0, why="Parallel checks.")
    recall["aid"] = ""
    for step in data["steps"]:
        step["check"]["hint"] = "Consider how many passes."
    return data


def test_prediction_needs_valid_options_and_evidence():
    for bad in ({"correct": True}, {"correct": -1}, {"options": ["Same", "same"]}, {"why": ""}):
        data = draft()
        data["steps"][2]["prediction"].update(bad)
        with pytest.raises(ValueError, match="prediction"):
            batch.checked(paper(), data)
    data = draft()
    data["steps"][2]["claims"][0]["quote"] = "Nothing in the text could support this."
    with pytest.raises(ValueError, match="evidence"):
        batch.checked(paper(), data)


def test_recent_skips_live_and_bundled(tmp_path, monkeypatch):
    def reply(request):
        if request.url.host == "huggingface.co":
            return httpx.Response(200, json=[{"paper": {"id": f"2612.0000{i}", "publishedAt": f"2026-12-0{i}"}}
                                             for i in [1, 3, 2, 3, 4]])
        return httpx.Response(200, json={"papers": [{"arxiv": "2612.00002"}]})

    monkeypatch.setattr(batch, "BUNDLED", tmp_path)
    batch.save(tmp_path / "shipped.json", {"arxiv": "2612.00004"})
    monkeypatch.setattr(batch.pp, "fetch", lambda pid, c: paper())
    monkeypatch.setattr(batch.time, "sleep", lambda _: None)
    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        ids = batch.recent(client, date(2026, 12, 15))
        assert list(batch.prepare(tmp_path, ids, 1, client)) == ["2612.00003"]


def test_budget_resume_partial_results_and_source_integrity(tmp_path, monkeypatch):
    root = tmp_path
    (root / "sources").mkdir()
    ids = ["2612.00001", "2612.00002", "2612.00003"]
    for pid in ids:
        batch.save(root / "sources" / f"{pid}.json", dict(asdict(paper()), arxiv=pid))
    batch.freeze(root, ids)
    lines = (root / "requests.jsonl").read_text().splitlines()
    assert [json.loads(line)["custom_id"] for line in lines] == ids
    job = {"id": "batch_1", "input_file_id": "file-1", "status": "validating"}
    body = {"choices": [{"message": {"content": json.dumps(draft())}, "finish_reason": "stop"}], "model": batch.MODEL}
    row = {"custom_id": ids[1], "response": {"status_code": 200, "body": body}}

    def reply(request):
        if request.url.path == "/v1/files":
            return httpx.Response(200, json={"id": "file-1"})
        if request.url.path == "/v1/batches":
            job["metadata"] = json.loads(request.content)["metadata"]
            return httpx.Response(200, json=job)
        if request.url.path == "/v1/batches/batch_1":
            return httpx.Response(200, json=job)
        if request.url.path == "/v1/files/output/content":
            return httpx.Response(200, text=json.dumps(row))
        assert request.url.path == "/v1/files/errors/content"
        return httpx.Response(200, text=json.dumps({"custom_id": ids[0], "error": "expired"}))

    with httpx.Client(base_url="https://api.openai.com", transport=httpx.MockTransport(reply)) as api:
        with pytest.raises(ValueError, match="budget"):
            batch.submit(root, api, 0.01)
        batch.submit(root, api, 3)
        with pytest.raises(FileExistsError):
            batch.submit(root, api, 3)
        assert batch.collect(root, api) == 2
        job.update(status="expired", output_file_id="output", error_file_id="errors")
        assert batch.collect(root, api) == 1
        assert json.loads((root / "issues.json").read_text()) == {ids[0]: "expired", ids[2]: "missing result"}
        got = json.loads((root / "review/2612.00002.path.json").read_text())
        prediction = got["steps"][2]["prediction"]
        assert got["arxiv"] == ids[1] and prediction["options"][prediction["correct"]] == "Faster"
        assert got["steps"][0]["check"]["hint"] == "Consider how many passes."
        monkeypatch.chdir(root)
        monkeypatch.setattr(batch, "BUNDLED", root / "bundled")
        for folder in [batch.BUNDLED, root / "papers/import/drafts", root / "papers/import/reports"]:
            folder.mkdir(parents=True)
        batch.export(root, [ids[1]])
        assert (batch.BUNDLED / "speculative-widgets.json").exists()
        with pytest.raises(ValueError, match="already shipped"):
            batch.export(root, [ids[1]])
        (root / "sources/2612.00002.json").write_text("{}")
        with pytest.raises(ValueError, match="Source changed"):
            batch.collect(root, api)
        (root / "output_file_id.jsonl").write_text((json.dumps(row) + "\n") * 2)
        with pytest.raises(ValueError, match="duplicate"):
            batch.collect(root, api)


def test_shipped_predictions_have_evidence_and_an_unprompted_transfer_check():
    paths = [json.loads(f.read_text()) for f in batch.BUNDLED.glob("*.json")]
    assert len({p["arxiv"] for p in paths}) == len(paths)
    interactive = [p for p in paths if p.get("submitted")]
    assert len(interactive) >= 14
    for path in interactive:
        results = path["steps"][2]
        assert results["id"] == "results" and results["claims"] and results["read"]
        assert results["prediction"]["correct"] in (0, 1)
        assert path["steps"][-1]["recall"] and not path["steps"][-1]["aid"]
        assert all(step["check"]["hint"] for step in path["steps"])
