# Tutor eval: which model should coach learners?

`run.py` asks every model the same 16 questions the board's tutor and study chat really get (cases.json:
failing submissions to explain, code to review, hints, an interview turn, a learner question, and two
context-help selections, on the algo, ml-coding, CUDA, Triton and LLM gyms), with the board's own prompts
(`gymhub/tutor.py`, `gymhub/board/planner.py` `chat_prompt`). It measures:

- **Quality**, 0-100: two judges from different model families (Claude Opus 5.5 and GPT-6.3 Astra by default)
  score each answer blind against the case's rubric and for correctness, specificity, pedagogy and concision.
- **Spoiler guard**: hint/interview answers that contained code, which the board would replace.
- **Speed**: seconds to the whole answer (p50, p90), seconds to the first visible token, tokens per second.
- **Cost** per answer, at list prices (Modal's hosted Qwen4-35B-A3B: $0.06 in / $0.36 out per million tokens).

Run it from the Actions tab (**Tutor eval**, on demand only) or locally:

```bash
python -m gymhub.gymsfetch
export GYMHUB_MODAL_DIRECT_TOKEN=<modal proxy token id.secret>
export GYMHUB_LLM_PROVIDERS="$(python examples/tutor-eval/modal_endpoints.py)"   # qwen4, qwen4-fast (+ MODAL_DIRECT_ENDPOINTS)
ANTHROPIC_API_KEY=... OPENAI_API_KEY=... python examples/tutor-eval/run.py --gyms gyms --out out \
    --models claude,claude:claude-haiku-5-5,openai,openai:gpt-6-luna,qwen4,qwen4-fast
```

Qwen4 is Modal's hosted `Qwen/Qwen4-35B-A3B` (Model APIs, billed per token; nothing to keep warm).
`modal_endpoints.py` finds the workspace's endpoint for it, or with `--create` makes a Shared one. `qwen4-fast`
is the same model with thinking off. A run of every model costs a few dollars of API calls.

Output: `report.md` (the table), `answers.md` (every answer side by side with the judges' notes) and
`results.json`.

To put a model in front of learners afterwards, see `gymhub/llm.py`: set its key as a deployment secret
(`deploy/gcp.sh ai-key openai`; Modal models reuse the board's Modal proxy token), deploy staging, and pick it on Admin > AI spend. Admins can also pick a
model per question in the exercise coach to compare on real exercises.
