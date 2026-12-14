# Tutor eval: which model should coach learners?

`run.py` asks every model the same 16 questions the board's tutor and study chat really get (cases.json:
failing submissions to explain, code to review, hints, an interview turn, a learner question, and two
context-help selections, on the algo, ml-coding, CUDA, Triton and LLM gyms), with the board's own prompts
(`gymhub/tutor.py`, `gymhub/board/planner.py` `chat_prompt`). It measures:

- **Quality**, 0-100: two judges from different model families (Claude Opus 5.5 and GPT-6.3 Astra by default)
  score each answer blind against the case's rubric and for correctness, specificity, pedagogy and concision.
- **Spoiler guard**: hint/interview answers that contained code, which the board would replace.
- **Speed**: seconds to the whole answer (p50, p90), seconds to the first visible token, tokens per second.
- **Cost** per answer, at list prices; Qwen4 on Modal at GPU time (one request at a time, so an upper bound).

Run it from the Actions tab (**Tutor eval**, on demand only) or locally:

```bash
python -m gymhub.gymsfetch
ANTHROPIC_API_KEY=... OPENAI_API_KEY=... python examples/tutor-eval/run.py --gyms gyms --out out \
    --models claude,claude:claude-haiku-5-5,openai,openai:gpt-6-luna [--qwen]
```

`--qwen` (needs a Modal token) starts `deploy/modal/qwen_vllm.py` as an ephemeral app with a one-run key,
adds `qwen4` (reasoning low) and `qwen4-fast` (reasoning off), and stops the app when the run ends. A run of
all models costs a few dollars of API calls plus about 10-20 minutes of one H100 (~$1) for Qwen4.

Output: `report.md` (the table), `answers.md` (every answer side by side with the judges' notes) and
`results.json`.

To put a model in front of learners afterwards, see `gymhub/llm.py`: set its key as a deployment secret
(`deploy/gcp.sh ai-key openai|qwen`), deploy staging, and pick it on Admin > AI spend. Admins can also pick a
model per question in the exercise coach to compare on real exercises.
