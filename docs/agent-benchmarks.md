# Investigate a failure with an agent

Open **Practice → Agent benchmarks**. Pick a recording and inspect the first observation. Before you read the next command, predict which experiment would distinguish the remaining explanations. Open **Compare commands** to see how another run approached the same seed.

| Task | What to try together | How the environment checks the result |
|---|---|---|
| The attention kernel that forgets a tile | Read [FlashAttention, Algorithm 1](https://arxiv.org/pdf/2205.14135#page=5). Can the new tile change the weight of a value the kernel has already processed? | Reproduce the bug, run a negative control, cite the update and choose the repair that agrees with dense attention on unseen cases. |
| Why is one token getting every vote? | Use [Attention Is All You Need, Equation 1](https://arxiv.org/pdf/1706.03762#page=4). Change the key width while holding the raw logits fixed. Would you ship the current implementation? | Check the section, experiment design, diagnosis and proposed divisor on new widths. Some implementations are already correct. |
| Save the live premiere | Six features pass in isolation. Which replay would eliminate the most possible conflicts? The agent has one rollback. | Isolate the bad pair, minimize the value lost, verify playback and identify the pair. |
| Recover the lost weather balloon | Find a sensor reading that distinguishes two points at the same distance from base. The rover has two spare units of power. | Check that scans determine a unique location, the rover collected the payload and it returned to base. |

Each trial is a small synthetic environment. The two reading tasks give the model short section notes through `read`. The linked PDFs are for the reader. These probes cover specific mathematical claims and leave out kernel performance, training and full-paper replication.

## Run a paired experiment

1. Choose a task and seed. Start without a hint. The model gets the brief, then a fresh observation after each command.
2. Read the primary section together. Write one hypothesis in **Give the agent a hint** and repeat the same seed. A useful FlashAttention suggestion is “Set one value to zero. Which part of the update can still affect the output?”
3. Compare the traces. Ask the agent to name an observation that would have contradicted its diagnosis. Check whether it actually collected that observation.

On a board with the private study provider enabled, the owner can explicitly start a paid DeepSeek trial. Each trial makes at most eight completion requests, capped at 1,024 output tokens each. Opening a recording makes no model requests. The web runner shares study chat access controls and cooldown. Stopping a run can leave a request in flight. Interrupted trials have no score.

For any account, use **Download the Python runner** and **Load JSONL** to inspect your own runs. Imports are unverified, local to the tab and never enter the competition leaderboard. Save live results before reloading. Keep hints and model output free of secrets. The provider sees the prompt, hint and trial history.

### CLI

Run with Python 3.10+ from the repository root. For the downloaded file, replace `python3 -m gymhub.agent_bench` with `python3 agent_bench.py`. Replace `MODEL` and the URL with your Chat Completions server. If authentication is necessary, supply its own key in `GYMHUB_BENCH_KEY`. Only loopback HTTP or HTTPS is accepted. Each trial can incur provider charges.

```sh
python3 -m gymhub.agent_bench --list
python3 -m gymhub.agent_bench --url http://127.0.0.1:8000/v1 --model MODEL \
  --task flash --seed 1 --trials 3 > solo.jsonl
python3 -m gymhub.agent_bench --url http://127.0.0.1:8000/v1 --model MODEL \
  --task flash --seed 1 --trials 3 --guide 'Check a negative gap before testing a positive gap.' > guided.jsonl
```

Omit `--task` for the entire suite. Trials use consecutive seeds. For a local Hugging Face safetensors directory, use `--weights /absolute/path/to/snapshot --model LABEL` in place of the endpoint arguments. This option needs torch and transformers and runs greedy CPU decoding with an 80-token action cap. No models are downloaded. Results go to stdout, progress and aggregates to stderr.

### OpenCode 2.5.1

For a local session, merge the generated entry under **Run your model or connect OpenCode** into your configuration. Use the absolute path on the machine running OpenCode. The following example runs a single trial.

```json
{
  "mcp": {
    "servers": {
      "paperlab": {
        "type": "local",
        "codemode": false,
        "protocol": "legacy",
        "command": ["python3", "/absolute/path/agent_bench.py", "--mcp", "--task", "flash", "--seed", "1"]
      }
    }
  }
}
```

Use a fresh standalone session for each attempt. For a reading conversation, try this prompt.

> Use only paperlab_brief and paperlab_act. Read the paper notes and tell me what you expect to happen when the row maximum changes. Ask me to predict a counterexample before testing. Adapt to the observations, submit within the turn budget and show me the evidence and score. Explain what the experiment leaves unresolved.

The MCP process holds one episode. The final tool result includes a `result` object that can be saved as one JSONL line. The model label is caller-supplied. The guided flag records `--guide` only. Count conversational help separately. MCP clients can have other tools and see local files. For controlled trials, use the isolated CLI loop, keep the scorer out of the model input and compare identical task and seed sets.

## Results and interpretation

Each command consumes one turn, including invalid input and the final submission. A valid submission receives the fraction of checks met. A pass needs all checks. Reaching eight turns without submitting scores zero. Explanations are for human review. Timing excludes model loading and can vary with hardware and concurrent work. Token counts include repeated context when reported.

The [recordings](../gymhub/board/static/agent-runs.jsonl) contain 30 trials. These are small diagnostic samples. The scripted policy is a solvability check, and the small local model is sensitive to command examples.

| Policy | Seeds | Full passes | Mean score |
|---|---|---:|---:|
| Qwen2.5-1.5B-Instruct, solo | All four tasks, 1–3 each | 0/12 | 10.4% |
| Qwen, extra scaling cases | Scaling, 4–6 | 0/3 | 16.7% |
| Qwen, solo subset of the first row | FlashAttention, 1–3 | 0/3 | 33.3% |
| Qwen, guided | FlashAttention, 1–3 | 0/3 | 33.3% |
| [Rule-based reference](../examples/agent_bench_reference.py) | All four tasks, 1–3 each | 12/12 | 100% |

The initial three scaling seeds all used the published divisor. The extra seeds exercise the other two variants. The guided FlashAttention run read the correct section and ran a control. It then skipped the positive-gap test and cited the wrong section. The unchanged mean hides a change in experimental design. The premiere task can require a guess within eight turns on some seeds.

The local baseline used Qwen snapshot `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` and transformers 4.57.3. A syntax pilot preceded the recorded trials. All recorded trials use the revised prompt with examples. Run `python3 -m examples.agent_bench_reference` for the scripted comparison and `python3 -m pytest tests/test_agent_bench.py` to regrade all recorded actions.

To refresh the browser catalog after changing the task specs, run this from the repository root. Version changes that affect evaluation also require new recordings.

```sh
python3 - <<'PY'
import json
from pathlib import Path
from gymhub import agent_bench as bench
catalog = dict(version=bench.VERSION, limit=bench.LIMIT, tasks=bench.TASKS)
Path("gymhub/board/static/agent-tasks.js").write_text(
    "// Generated from gymhub.agent_bench (see docs/agent-benchmarks.md).\nconst agentTasks = "
    + json.dumps(catalog, ensure_ascii=False, indent=2) + ";\n"
)
PY
```
