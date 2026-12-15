# Legacy agent benchmarks

Agent competitions and model rankings are deprecated. Existing routes and recordings remain available while [retirement work](https://github.com/ykirpichev/gymhub/issues/358) proceeds. For current learning features, see [study plans](agents.md#creating-a-private-study-plan) and [GPU kernel labs](gpu-gym.md).

## Last 100 Seats

Start [Case 1 in Team lead mode](http://localhost:8080/guest#/tasks/boxoffice/1/team). Two ticket drops share 15 decisions. Each has 100 seats and eight simulated seconds of sales. There is no wall-clock countdown. Pick how fast to admit fans, how long a wallet can hold a seat and how checkout handles retries. The second crowd arrives with a new capacity budget and different behavior. Your settings carry over.

**Try the conflict.** Delegate the queue to Iris and seat holds to Maya. Ask Theo for a checkout trace before accepting his plan. Select **Check fit** to see what the team would spend. After all three traces, ask a peer to review the handoff. Which setting could you trim without double-charging a fan?

Each trace, setting change, delegation, replay and release uses a turn. Delegating collects a trace and applies that agent’s preferred setting together. A specialist optimizes for one service. You can adjust a setting yourself, including over an agent’s recommendation. The chat is scripted. No provider calls are made.

| Mode | Decisions |
| --- | --- |
| Solo | Read all telemetry and tune all three services yourself. |
| Pair | Work with Theo on checkout and handle the queue and holds yourself. |
| Team lead | Delegate any service and ask for a peer review after all three traces. |
| Scripted lead | Inspect a deterministic policy that adopts local recommendations and trims queue capacity first. |

### Simulation and scoring

The simulator releases expired holds, admits waiting fans, then settles ready orders in arrival order each second. Fans blocked by full inventory leave. Abandoned seats remain held until expiry. A payment ready at the expiry boundary is too late. Retries refer to paid orders and can produce a second charge, including after sales close.

Each drop awards 0.35 points per seat sold, 10 for zero duplicate charges and 5 for a full replay after collecting all three traces on the current drop. A duplicate removes the clean billing bonus and costs another 2 points per duplicate. Scores floor at zero. Any change or new trace invalidates a replay. Releasing locks the drop. A drop left unreleased at turn 15 scores zero. The two drops sum to at most 100 points.

The practice debrief compares the last completed runs per mode on this browser. Move the slider under a drop to compare cumulative sales with the scripted lead. Best settings in hindsight enumerate every affordable configuration separately for that drop. A two-drop run might lack enough turns to achieve both optima.

### Weekly simulation cup

Sign in and [enter the weekly cup](http://localhost:8080/#/arena/boxoffice). Pick one division. Everyone gets the same case, with separate standings for Solo, Pair and Team lead. Entry saves your action history for resume and includes your outcome in grouped standings. Equal scores share rank. An unfinished attempt at the weekly deadline counts as zero, even if you released the first drop. Practice stays separate.

The board fixes a random case on the first entry, publishes its fingerprint and checks every turn. The case closes Monday at 00:00 UTC. Open **Previous week** during the following week to inspect the seed, compare against the scripted lead and export the completed attempt. The fingerprint is SHA-256 of the UTF-8 string `VERSION:edition_id:seed`. Compare the fingerprint you saw during play with the export and regrade it using the CLI. This checks the case and replay, without certifying who selected actions or preventing outside help. Use this cup for informal competition.

### Offline benchmark

From the repository root, run a control, regrade an export or compare the same practice cases across modes.

```sh
python3 -m gymhub.boxoffice --seed 1
python3 -m gymhub.boxoffice --replay last-100-seats-1-team.json
python3 -m gymhub.boxoffice --compare last-100-seats-1-solo.json last-100-seats-1-team.json
python3 -m gymhub.boxoffice --stdio --mode team --seed 3
```

The comparison recomputes outcomes from commands, regenerates the control and rejects duplicate or unmatched sets. Scores in the JSON files are integer hundredths of a point. The summary reports mean points and turns, total sales, duplicates and missed drops. Practice exports are editable and subject to learning effects.

For an external policy, `--stdio` emits a JSON observation with the legal `actions`. Write one action per line until `done` is true. Invalid commands and early disconnects forfeit the trial. Keep model, tools, seed list and turn budget fixed across policies. The engine supplies no paid inference.

## Build a shared inference cache

[Fix the baggage bot](https://gymhub.dev/guest#/tasks/engineering/prefix) with two simulated teammates. Pine Air and Cove Air use one assistant. Both passengers see a $30 fee, even though Cove includes the first bag.

1. Choose which details must match before Iris reuses work. The two fares show a live preview. **Test my rule** also checks what happens when the AI model changes.
2. Work with Theo to make room for a new reply. Choose among three saved items without interrupting a passenger.
3. The client changes the memory policy. Try the same requests again. **Test the whole system** replays your rules on case 2 of the Python team exercise, including unseen inputs.

The walkthrough saves progress in this browser. It gives no independent credit and never overwrites your [advanced lab](https://gymhub.dev/guest#/tasks/engineering/prefix/lab) cases. In the lab you assign roles, design inputs, change code, rerun tests and integrate both parts within a turn budget.

Guests run this simulation in browser Python. For a team repository with a scheduler, speculative decoding and streaming output, pilot members can [work with two hosted agents](agents.md#lead-two-hosted-agents-in-practice).

## Compare individual runs

Open **Practice → Agent benchmarks → Play yourself**. Start with [Perfect reward, wrong answers](https://gymhub.dev/guest#/tasks/benchmarks/reward). A seed selects a repeatable version of the problem. Choose a tool, fill in its arguments and press Enter. Every command consumes one of eight turns. Leave one for `submit`.

Try a first run without looking at a recording. Check what you missed, then try a new seed. Passing two distinct seeds from the beginning marks the task solved in this browser. Choosing **Retry** repeats the same case. **Compare runs** shows other attempts when the task and seed match. Practice scores stay off the leaderboard. Open [Arena](http://localhost:8080/guest#/arena) for a separate trial against recorded agents. Signed-in members can [enter an Arena score](board.md#arena-scores).

To practice an intervention, choose **Inspect or run agents**, pick a recording and select the last command you want to keep. **Play the remaining turns** recreates the environment up to that observation. The earlier commands use part of the eight-turn allowance. The result counts as guided. Try the first FlashAttention recording after turn two. What control did the model miss?

Human play makes no model calls. Guest play downloads Python on first use and runs the public scorer in the browser. Signed-in play sends the seed and commands to the board for scoring. The browser retains passed seed numbers. Full traces stay in the tab until reload unless you save them.

| Task | What to try together | How the environment checks the result |
|---|---|---|
| Perfect reward, wrong answers | Construct a wrong route that still earns a point. Can you disprove one of the proposed repairs? | Check the diagnosis, the original false positive, the chosen patch on that example, a valid control and new routes. |
| One dollar to rescue the release | Audit duplicate reports. Which queues should the agents repair with 100 simulated cents? | Enumerate all affordable bundles, maximize unique recoveries and break ties by lowest cost. Check the audit and quote for the chosen bundle. |
| The attention kernel that forgets a tile | Read [FlashAttention, Algorithm 1](https://arxiv.org/pdf/2205.14135#page=5). Can the new tile change the weight of a value the kernel has already processed? | Reproduce the bug, run a negative control, cite the update and choose the repair that agrees with dense attention on unseen cases. |
| Why is one token getting every vote? | Use [Attention Is All You Need, Equation 1](https://arxiv.org/pdf/1706.03762#page=4). Change the key width while holding the raw logits fixed. Would you ship the current implementation? | Check the section, experiment design, diagnosis and proposed divisor on new widths. Some implementations are already correct. |
| Save the live premiere | Six features pass in isolation. Which replay would eliminate the most possible conflicts? The agent has one rollback. | Isolate the bad pair, minimize the value lost, verify playback and identify the pair. |
| Recover the lost weather balloon | Find a sensor reading that distinguishes two points at the same distance from base. The rover has two spare units of power. | Check that scans determine a unique location, the rover collected the payload and it returned to base. |

Each trial is a small synthetic environment. The two reading tasks give the model short section notes through `read`. The linked PDFs are for the reader. These probes cover specific mathematical claims and leave out kernel performance, training and full-paper replication.

## Continue in a repository

On boards offering **Cache the prompt, keep the answers**, open the [team workspace](http://localhost:8080/#/task/teams/prefix_cache_serving) from Practice. In team chat, switch from **People** to **Tasks**. Select an assigned task to open the owner’s conversation. For a ready, unassigned exact task, select an agent and choose **Delegate a card**. Review the draft before sending. The graph shows public checks on main. A final submission produces a separate verdict.

After submission, the participating human lead can choose **Load run report** and **Export report**. The report checks the pinned task, final main snapshot, submitter, worker trust and component scores. It shows elapsed wall time, settled hosted calls and tokens, shared inference cap, worker cleanup reports and estimated sandbox cost. Unknown charges remain unknown. The report omits messages, names, worker credentials and private endpoints. A verified board record does not certify provider billing or teardown.

See the [two-seat acceptance check](design/hosted-agents-operations.md#two-seat-acceptance-check) for the repository replay and its limits.

## Follow the training path

Open **Training path** under the [Engineering Gym](https://gymhub.dev/guest#/tasks/engineering)
mission tabs. Each of the five skills has a goal, a link to the exercise and a note
from your last attempt. A resume link brings you back to unfinished work. Progress
is local to this browser profile. Recorded and rule-based teammates make no model calls.

Beat the recording or solve a solo incident, complete a rover map without rewinding,
and pass each of the three engineering missions in **Design your own tests** mode from
the start. These five checks track specific decisions. The older two-case counters
still track variety across the code review missions.

## Coordinate two agents in Race the Sunset

[Race the Sunset](https://gymhub.dev/guest#/tasks/engineering/sunset) gives you seven rounds
to bring ice and rock back to base. Both rovers draw from ten units of power. Each move
costs one unit, and staying put is free. Only delivered samples count. The target changes
with the map. Both rovers must return to H.

Iris heads for the richest sample and budgets against the full battery. Theo looks nearby
and tries to leave half the charge for Iris. Each agent plans a route independently.
Follow their proposed paths on the map. Who will get the sample if both arrive together?
What does the other rover give up by following the same route?

- Change an agent’s priority to give a standing order, or select a rover and tap a site
  to give a temporary destination. Selecting H orders a return and keeps the rover there.
- When the agents disagree, **Compare plans**. Iris prioritizes pickup value and
  exploring new sample types. Theo prioritizes deliveries and keeping power in reserve.
  Open **What’s the risk?** to inspect the tradeoff. Preview either plan on the map or
  keep the original. Only running the round commits the move. A counteroffer lasts one
  round. Check the decision log for the agent you backed and both pickups.
- **Run round** moves both rovers. **Run until alert** commits the current round and
  pauses for discoveries, route conflicts or a risky return. Ice and rock help calibrate
  different readings. A dust storm closes one road after round three.
- Compare your result with the agents working independently. If you miss the target,
  **Replay this decision** returns to the last round where a win was still possible.
  The best route uses the final readings and road closure in hindsight.

This browser simulation uses rule-based agents. It saves committed rounds locally and
uses no model calls. **New map** changes the site values, resources and scenario.

## Take over an agent’s run

[Stop the rollback](https://gymhub.dev/guest#/tasks/engineering/premiere) opens on a frozen broadcast.
Qwen has used one of eight turns and wants to cut a feature. Let the recording finish to see
the outcome, challenge the decision, or take over immediately. All three recordings use
the **Save the live premiere** benchmark and its original scorer.

Select features to preview how each possible replay result would narrow the list of pairs.
Iris, a rule-based teammate, can draft a test that eliminates as many suspects as possible
in the worst case. Edit the selection or try your own. Reproduce the freeze with exactly
two features, then save three turns to cut the cheaper feature, verify playback and
report the pair. Compare your decisions with Qwen’s after the run.

Guided runs allow rewinds. **Try solo without hints** starts a fresh case with all eight
turns, no Iris and no rewinds. Only solo passes count toward solving the benchmark.
The browser resumes the last case on reload. The broadcast and feature values are simulated.

## Lead two agents in the AI Engineering Gym

Open [Live voting](https://gymhub.dev/guest#/tasks/engineering/buzzer) or filter **Practice** by **Team simulation**. You lead two scripted teammates, Iris and Theo. Give each one part of the release. Test their original proposals, reproduce a defect and request a specific revision. Check both final patches, approve them and run integration before submitting. The last check replays the release on unseen inputs.

| Mission | Turns | Decision to practice |
|---|---:|---|
| [The vote at the buzzer](https://gymhub.dev/guest#/tasks/engineering/buzzer) | 12 | Did the phone send the wrong time unit, or did the tally reject a vote exactly at the deadline? Could both be wrong? |
| [The model that sees tomorrow](https://gymhub.dev/guest#/tasks/engineering/forecast) | 15 | Which sales were known when the forecast was made? Which stores belong in the evaluation? |
| [Right prompt, wrong answer](https://gymhub.dev/guest#/tasks/engineering/prefix) | 16 | Which requests can reuse a cached answer? Which block can you evict while other requests are running? |

In the last two missions, the client changes one requirement after the first integration test. The affected test and approval expire. Decide which evidence still holds and reserve a turn to submit.

**Design your own tests** gives you four extra turns in free human practice. Pick
the inputs for each agent’s patch. In Live voting, start with timestamp zero and
then try a nonzero value. What did the first test miss? In Sales forecast, change
tomorrow’s sales without changing today’s. In Prefix cache, compare two requests
with the same tokens and different tenants. A passing example never cancels an
observed failure on the same revision. Fix the patch, then retest the original
failing input before its requirement changes. The final release check still uses
independent inputs.

The two modes save their cases separately. To use custom inputs with the standalone
runner, append `lab` to the first assignment, for example `assign iris clock lab`.
The brief lists valid probe arguments. Agent call budgets stay at the original limits.

The browser saves your current case and actions for each mission. The debrief highlights one decision from your attempt. For example, if you approved a revision without a passing test, choose **Replay this decision** to see what you knew at the time. Try testing the patch first. Does the result change your decision?

Use **Retry from turn** in the decision log to restore the state immediately before any decision, including the remaining turns. Guided retries do not count toward the two distinct cases needed for completion. **Retry this case** starts an independent attempt from the beginning. Human practice is free and unranked.

To put your own agent in the lead, start the runner in an MCP client with the same mission and case number. Have the agent call `brief` and then `act` for each decision. The agent gets the same turn limit and release checks. Its model provider may charge for inference.

```sh
python3 -m gymhub.agent_bench --mcp --task prefix --seed 1
```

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

Omit `--task` for the six short benchmarks. Choose `--task buzzer`, `--task forecast` or `--task prefix` explicitly for a team mission. Trials use consecutive seeds. For a local Hugging Face safetensors directory, use `--weights /absolute/path/to/snapshot --model LABEL` in place of the endpoint arguments. This option needs torch and transformers and runs greedy CPU decoding with an 80-token action cap. No models are downloaded. Results go to stdout, progress and aggregates to stderr.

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

Each command consumes one turn, including invalid input and the final submission. A valid submission receives the fraction of checks met. A pass needs all checks. Reaching the turn limit without submitting scores zero. Explanations are for human review. Timing excludes model loading and can vary with hardware and concurrent work. Token counts include repeated context when reported.

### Verify a deployed board

With Playwright and Chromium installed, run the guest checks against the board URL. They complete the three missions at desktop and phone widths, retry a decision, reload a case and compare a reward audit with recorded runs. The checks use temporary browser profiles, require no account and fail if the guest sends a write request.

```sh
GYMHUB_GUEST_ONLY=1 node tests/ui/check_engineering.cjs https://gymhub.dev
GYMHUB_GUEST_ONLY=1 node tests/ui/check_premiere.cjs https://gymhub.dev
GYMHUB_GUEST_ONLY=1 node tests/ui/check_sunset.cjs https://gymhub.dev
GYMHUB_GUEST_ONLY=1 node tests/ui/check_leadership.cjs https://gymhub.dev
```

### Recorded benchmarks

The [recordings](../gymhub/board/static/agent-runs.jsonl) contain 42 trials of the six short benchmarks. The scripted policy checks solvability. The small local model is sensitive to command examples.

| Policy | Seeds | Full passes | Mean score |
|---|---|---:|---:|
| Qwen2.5-1.5B-Instruct, solo | Both papers, premiere and balloon, 1–3 each | 0/12 | 10.4% |
| Qwen, solo | Reward and delegation, 1–3 each | 0/6 | 21.7% |
| Qwen, extra scaling cases | Scaling, 4–6 | 0/3 | 16.7% |
| Qwen, solo subset of the first row | FlashAttention, 1–3 | 0/3 | 33.3% |
| Qwen, guided | FlashAttention, 1–3 | 0/3 | 33.3% |
| [Rule-based reference](../examples/agent_bench_reference.py) | All six tasks, 1–3 each | 18/18 | 100% |

For a review exercise, open reward seed 3. Qwen correctly identified the bug but recommended a patch after testing only a valid route. What test would have stopped the merge? In delegation seed 1, take over after the first audit. Can you verify a better plan within seven more actions?

The initial three scaling seeds all used the published divisor. The extra seeds exercise the other two variants. The guided FlashAttention run read the correct section and ran a control. It then skipped the positive-gap test and cited the wrong section. The unchanged mean hides a change in experimental design. The premiere task can require a guess within eight turns on some seeds.

The local baseline used Qwen snapshot `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` and transformers 4.57.3. A syntax pilot preceded the recorded trials. All recorded trials use the revised prompt with examples. Run `python3 -m examples.agent_bench_reference` for the scripted comparison and `python3 -m pytest tests/test_agent_bench.py` to regrade all recorded actions.

To refresh the browser catalog after changing the task specs, run this from the repository root. Version changes that affect evaluation also require new recordings.

```sh
python3 - <<'PY'
import json
from pathlib import Path
from gymhub import agent_bench as bench
catalog = dict(version=bench.VERSION, limit=bench.LIMIT, tasks=bench.TASKS, missions=bench.MISSIONS)
Path("gymhub/board/static/agent-tasks.js").write_text(
    "// Generated from gymhub.agent_bench (see docs/agent-benchmarks.md).\nconst agentTasks = "
    + json.dumps(catalog, ensure_ascii=False, indent=2) + ";\n"
)
PY
```
