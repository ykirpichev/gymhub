"""The tutor eval (examples/tutor-eval/run.py) end to end, with models and judges faked: no keys, no network."""

import importlib.util
import json
from pathlib import Path

import pytest

from gymhub import llm

ROOT = Path(__file__).resolve().parents[1]
GYMS = ROOT / "gyms"


def _load():
    spec = importlib.util.spec_from_file_location("tutor_eval_run", ROOT / "examples/tutor-eval/run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not (GYMS / "algo").is_dir(), reason="needs gyms/ (python -m gymhub.gymsfetch)")
def test_cases_use_the_boards_prompts_and_the_report_ranks_models(monkeypatch, tmp_path):
    run = _load()
    cases = run.load_cases(run.HERE / "cases.json", GYMS)
    assert len(cases) >= 15 and {c["surface"] for c in cases} == {"tutor", "chat"}
    assert {c["action"] for c in cases} >= {"explain", "review", "hint", "interview", "ask", None}
    explain = next(c for c in cases if c["id"] == "inversions-ties-explain")
    assert "Count inversions" in explain["prompt"] and "<authored_hints>" in explain["prompt"] and "expected 2, got 3" in explain["prompt"]
    assert "patient programming tutor" in explain["system"]
    chat = next(c for c in cases if c["id"] == "chat-shuffle-selection")
    assert "only the learner’s selection" in chat["system"] and json.loads(chat["prompt"])["question"].startswith("What does")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.delenv("GYMHUB_LLM_PROVIDERS", raising=False)

    def fake_complete(p, system, prompt, **_):
        text = "```python\nreturn 1\n```" if "haiku" in p.model else "Look at the tie on line 10."
        return llm.Reply(text, p.id, p.model, input_tokens=1000, output_tokens=200, usd=0.001, seconds=2.0, first_token_seconds=0.5)

    judged = []

    def fake_judge(j, case, text):
        judged.append(j.id)
        good = "tie" in text
        return {"rubric": [good] * len(case["rubric"]), "correctness": 5 if good else 2, "specificity": 4, "pedagogy": 4, "concision": 5, "note": "ok"}

    monkeypatch.setattr(run.llm, "complete", fake_complete)
    monkeypatch.setattr(run, "judge", fake_judge)
    run.main(["--gyms", str(GYMS), "--out", str(tmp_path), "--models", "claude,claude:claude-haiku-5-5,openai",
              "--judges", "claude:claude-opus-5-5,openai:gpt-6.3-astra"])
    results = json.loads((tmp_path / "results.json").read_text())
    summary = {s["model"]: s for s in results["summary"]}
    assert summary["claude"]["quality"] > summary["claude:claude-haiku-5-5"]["quality"]
    assert summary["claude:claude-haiku-5-5"]["guard_replaced"] == 3  # 2 hints + 1 interview leaked code
    assert summary["openai"]["p50_seconds"] == 2.0 and summary["openai"]["usd_per_answer"] == 0.001
    assert set(judged) == {"claude:claude-opus-5-5", "openai:gpt-6.3-astra"} and len(judged) == 2 * 3 * len(cases)
    report = (tmp_path / "report.md").read_text()
    assert "| Model | Quality |" in report and report.index("| claude (") < report.index("| claude:claude-haiku-5-5 (")
    assert "Look at the tie" in (tmp_path / "answers.md").read_text()


def test_modal_hosted_models_are_found_and_named_by_their_key_variable(monkeypatch):
    spec = importlib.util.spec_from_file_location("modal_endpoints", ROOT / "examples/tutor-eval/modal_endpoints.py")
    me = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(me)
    listing = [{"name": "deepseek", "model": "deepseek-ai/DeepSeek-V4.1-Flash", "url": "https://deepseek.us-west.modal.direct"},
               {"name": "gymhub-qwen4", "config": {"model": "Qwen/Qwen4-35B-A3B"}, "url": "https://gymhub-qwen4.us-west.modal.direct"}]
    assert me._hosts_for(me.QWEN4, listing) == ["gymhub-qwen4.us-west.modal.direct"]
    out = me.entries("deepseek=deepseek.us-west.modal.direct", "gymhub-qwen4.us-west.modal.direct")
    assert [e["id"] for e in out] == ["deepseek", "qwen4", "qwen4-fast"]
    assert all(e["key_env"] == "GYMHUB_MODAL_DIRECT_TOKEN" and e["base_url"] == me.GATEWAY for e in out)
    assert out[1]["model"] == "gymhub-qwen4.us-west.modal.direct" and out[1]["price"]["output"] == 0.36
    providers = llm.from_config(out)  # valid GYMHUB_LLM_PROVIDERS entries
    monkeypatch.setenv("GYMHUB_MODAL_DIRECT_TOKEN", "id.secret")
    assert all(p.configured() for p in providers)
    with pytest.raises(SystemExit):
        me.entries("evil=attacker.example.com", None)
