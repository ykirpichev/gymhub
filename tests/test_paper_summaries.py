"""The paid work is simulated. Only verified text can enter the shared catalog."""
import json

import httpx
import pytest

from gymhub import paper_summaries as chapters
from gymhub import paperbatch as batch

VERSION = "2612.20507v2"
TEXT = "The experiment compares locked and unlocked queues on two workers."
DRAFT = "The authors compare two queue designs using two workers."


@pytest.fixture
def run(tmp_path, monkeypatch):
    static = tmp_path / "static"
    static.mkdir()
    monkeypatch.setattr(chapters, "STATIC", static)
    root = tmp_path / "run"
    (root / "sources").mkdir(parents=True)
    batch.save(root / "sources" / (VERSION + ".json"), {
        "version": VERSION, "sha256": "a" * 64, "sections": [TEXT, TEXT, TEXT],
        "tree": [dict(title="Method", page=1, top=.25, children=[
            dict(title="Experiment", page=1, top=.6, children=[]),
            dict(title="Limitations", page=2, top=.1, children=[])])]})
    chapters.prepare(root)
    return root / "premium"


def complete(root, stage, reply, model=None):
    folder = root / stage
    manifest = json.loads((folder / "manifest.json").read_text())
    job = dict(id="batch_1", input_file_id="file_1", status="completed", output_file_id="output",
               metadata={"gymhub_papers": manifest["sha256"]})
    batch.save(folder / "submission.json", job)
    body = dict(model=model or manifest["model"], choices=[dict(finish_reason="stop",
                                                               message={"content": json.dumps(reply)})])
    row = dict(custom_id=next(iter(manifest["sources"])), response=dict(status_code=200, body=body))

    def serve(request):
        if request.url.path == "/v1/batches/batch_1":
            return httpx.Response(200, json=job)
        assert request.url.path == "/v1/files/output/content"
        return httpx.Response(200, json=row)

    with httpx.Client(base_url="https://mock.test", transport=httpx.MockTransport(serve)) as client:
        return chapters.collect(root, stage, client)


def test_two_pass_publication_and_retry_only_missing(run):
    write = json.loads((run / "write/requests.jsonl").read_text())
    assert write["body"]["model"] == "gpt-6.3-astra"
    assert complete(run, "write", dict.fromkeys("012", DRAFT)) == 0
    assert not list(chapters.STATIC.iterdir())
    verify = json.loads((run / "verify/requests.jsonl").read_text())
    assert verify["body"]["model"] == "gpt-6.2-sol"
    assert chapters.payload(verify)["1"]["draft"] == DRAFT
    assert chapters.payload(verify)["1"]["excerpt"] == TEXT
    assert complete(run, "verify", {
        "0": {"approved": True, "quote": TEXT[4:36]},
        "1": {"approved": False, "reason": "missing a condition"},
        "2": {"approved": True, "quote": "This sentence never appears in the PDF."},
    }) == 1
    doc = chapters.cached(VERSION)
    assert TEXT not in json.dumps(doc)
    assert [node.get("summary") for node in chapters.flatten(doc["tree"])] == [DRAFT, None, None]
    assert VERSION in (chapters.STATIC / "paper-summary-index.js").read_text()
    assert not chapters.cached("2612.20507v3")
    assert list(chapters.pending(next(chapters.sources(run)))) == ["1", "2"]


def test_invalid_model_or_spend_is_blocked(run):
    with pytest.raises(ValueError, match="budget"):
        batch.submit(run / "write", None, 0)
    assert complete(run, "write", dict.fromkeys("012", DRAFT), model="other") == 1
    assert not (run / "verify").exists()
    assert not list(chapters.STATIC.iterdir())


def test_changed_source_cannot_publish(run):
    assert complete(run, "write", dict.fromkeys("012", DRAFT)) == 0
    source = run / "sources" / (VERSION + ".json")
    source.write_text(source.read_text() + " ")
    with pytest.raises(ValueError, match="Source changed"):
        complete(run, "verify", dict.fromkeys("012", {"approved": True, "quote": TEXT}))
    assert not list(chapters.STATIC.iterdir())


def test_full_cache_and_separate_revision(run):
    complete(run, "write", dict.fromkeys("012", DRAFT))
    assert complete(run, "verify", dict.fromkeys("012", {"approved": True, "quote": TEXT})) == 0
    doc = next(chapters.sources(run))
    assert not chapters.pending(doc)
    fresh = next(chapters.sources(run))
    fresh["version"] = "2612.20507v3"
    assert len(chapters.pending(fresh)) == 3
    fresh.update(version=VERSION, sha256="b" * 64)
    with pytest.raises(ValueError, match="conflict"):
        chapters.pending(fresh)


def test_catalog_split_and_review_do_not_upgrade_or_charge(run, tmp_path):
    root = tmp_path / "catalog"
    (root / "sources").mkdir(parents=True)
    doc = next(chapters.sources(run))
    for version in (VERSION, "2612.12345v1"):
        batch.save(root / "sources" / (version + ".json"), {**doc, "version": version})
    ranking = chapters.review(root, {"2612.12345": 100, "2612.20507": 8, "9999.99999": 500})
    assert [r["consider_upgrade"] for r in ranking] == [True, False]
    assert len(chapters.PREMIUM) == 10
    assert chapters.profile_for("2612.20507v5") == "premium"
    assert chapters.profile_for("2612.12345v1") == "luna"
    chapters.prepare(root)
    assert not list(root.rglob("submission.json"))
    assert (root / "premium/write/requests.jsonl").read_bytes() == (run / "write/requests.jsonl").read_bytes()
    luna = root / "luna"
    writer = json.loads((luna / "write/requests.jsonl").read_text())
    assert set(chapters.payload(writer)) == {"0", "1", "2"}
    assert writer["body"]["model"] == "gpt-6-luna"
    assert writer["body"]["messages"][0]["content"] == chapters.WRITE
    assert complete(luna, "write", dict.fromkeys("012", DRAFT)) == 0
    check = json.loads((luna / "verify/requests.jsonl").read_text())
    assert check["body"]["model"] == "gpt-6-luna"
    assert check["body"]["messages"][0]["content"] == chapters.VERIFY
    assert complete(luna, "verify", dict.fromkeys("012", {"approved": True, "quote": TEXT})) == 0
    saved = chapters.cached("2612.12345v1")
    assert (saved["writer"], saved["reviewer"]) == ("gpt-6-luna", "gpt-6-luna")
    assert not chapters.pending(next(chapters.sources(luna)))
    with pytest.raises(ValueError, match="Cache conflict"):
        chapters.pending(next(chapters.sources(luna)), "premium")
