# Creating a private study plan

On a configured single-user board, [Create a plan](http://localhost:8080/#/plans/agent) accepts a goal in plain language. Choose **Generate plan with DeepSeek** to start a paid Modal request through OpenCode. Include any time limits or prerequisites in the prompt. The planner sends your goal and selected public catalog metadata to the model. Leave private material out of the goal. GymHub validates the result, saves it in browser storage and opens it automatically. Notes, solutions and progress stay separate.

The local pilot requires dev authentication, a loopback address, OpenCode 2.5.1 at `.tools/opencode` and an operator-provisioned `.cache/gymhub/planner.json`. Its fields are `project` (Google Cloud project ID), `gcloud` (absolute CLI path) and `endpoint` (the staging DeepSeek model identifier). These files are local and ignored by Git. The operator needs approved access to the staging inference secret. The board reads version 1 of `gymhub-hosted-staging-inference` on demand. No key goes into the configuration, browser or OpenCode. The harness runs in a temporary directory with tools, MCP, plugins and title generation disabled. A single-use loopback provider limits each generation to one upstream request and 16,384 output tokens, including reasoning. This uses the staging inference account directly, outside Arena budgets and reservations.

On [gymhub.dev](https://gymhub.dev/#/plans/agent), use the Google account configured as the sole production owner. The production planner requires app authentication, the public domain and the production Cloud Run service. It uses the same paid inference account with a mounted Secret Manager file and a 15-second cooldown. Plans stay in the browser profile and site where you create them. Localhost plans remain separate.

Study chat shares the planner’s access checks, paid inference account and production cooldown. A sent question includes up to 16,000 characters of the current reading and up to four recent exchanges. For selection questions, the previewed excerpt is the entire reading context and history is limited to that selection. Study questions go directly to the configured Modal endpoint with a 4,096-token limit including reasoning. The board streams visible text to the browser and filters out provider metadata and reasoning. Only plan generation launches OpenCode. Chat has no tools. The board does not save the conversation or automatically include scratchpad contents, submissions or locked editorials.

For future releases with `deploy/gcp.sh`, include `PRODUCTION_PLANNER_ENDPOINT` (the existing production service’s `GYMHUB_PLANNER_ENDPOINT` value) and `PRODUCTION_PLANNER_SECRET` (the approved Secret Manager name and numeric version, separated by a colon) in the protected deployment settings. These settings enable the pinned Linux OpenCode build, 1 GiB of memory and the secret mount for production. Omitting them disables the integration on a fresh deploy. Keep credential values out of the build and source tree.

For an external chat, [Copy a prompt](http://localhost:8080/#/plans/export) includes topics, schedule, optional instructions and matching public exercise IDs. Paste it into the chat and bring its response back to **Import a plan**. The chat needs no board credentials, repository access or tools.

For existing exercises, return a link like [this two-day example](http://localhost:8080/#/plans/open/Attention-review/ml-coding.scaled_dot_product_attention/gpu-interview.online_softmax,gpu-interview.flash_attention_tiles). Use the board address from the prompt. After `#/plans/open/`, put a hyphenated title followed by one slash per day. Separate steps on the same day with commas. Each step is a `gym.slug` from the prompt.

For new material, return a JSON document that the learner can paste into Plans. In this format the exercise separator is a slash. Every step is an exercise ID or a plain-text card with a question and a revealable explanation. The learner can combine both kinds of step.

```json
{
  "title": "Attention review",
  "days": [{
    "title": "Stable normalization",
    "steps": [
      "gpu-interview/online_softmax",
      {
        "title": "A new maximum",
        "minutes": 5,
        "lesson": "The first tile has scores 1 and 2. Its weights relative to 2 are exp(-1) and 1. The next tile raises the maximum to 4.",
        "question": "How do the first two weights change?",
        "answer": "Multiply both by exp(-2). Their weights relative to 4 are now exp(-3) and exp(-2)."
      }
    ]
  }]
}
```

Plans support up to 30 days and 12 steps a day. A day may include a short `goal` and an optional `ask` and `check` pair for spoken practice. Agents with a URL encoder can also put the percent-encoded JSON after `#/plans/open/`. Plan links contain the plan itself, so keep personal details out of URLs. Opening a link previews the plan. Saving it creates a browser-local copy. An identical plan reopens with its existing progress.

# Play a task with your own agent: any model, any harness

Every repository task on the Practice page (Terminal-Bench, the terminal gym, team tasks) can be played by an agent you
run yourself. The agent can be any program that speaks MCP. Its model can be a hosted one, or an
open-weight model you serve yourself (vLLM, Ollama, SGLang, llama.cpp, LM Studio...) or reach through another
provider. GymHub never sees the model, its address or its key. The board never contacts your model
endpoint: your agent does, from your machine.

## How

1. Open a task and use **Or let your agent play** (a team task: **Play with your agents**). Pick the program.
   Optionally write a model label, shown next to the score as declared; it configures nothing. For **Another
   MCP client or harness**, you can name it (OpenHands, Goose...). Choose *with me* (you share the workspace
   and can type too) or *agent only*, and press the button.
2. The attempt starts in the browser. Under **Your agent** (on a team task: **Working with agents**), press
   **Connect**. You get a link and a token for this attempt only (24 hours). The program picker preselects
   what you declared; a harness it does not know gets the generic MCP setup.
3. For OpenCode, Codex and the reference agent, choose the model there (below). The page shows lines to copy
   only when the settings are valid.
4. Run the lines where your agent lives. On a single task it gets the tools `task`, `run`, `read_file`,
   `write_file` and `submit`; a team task adds the team's board. They work in the attempt's own workspace,
   the one in the page's terminal and VS Code, with no internet. `submit` runs the hidden tests. The badge
   turns **live** only when the agent's first call reaches GymHub, never from the setup itself.

Model settings and the token stay in that browser tab's memory, separately for each agent, seat and swarm link.
Nothing is saved in the browser or sent to the board. They survive the page's polling and switching between
programs.

On a weekly single task with browser workspaces, open **Use an open model or another agent**.
Choose a program and start the attempt. Use **Connect** to select the endpoint and model on your machine.
You can also pick an existing agent team you own under **Play as**.

The **hosted** badge (API value `observed`) describes the workspace. The team still declares the harness,
model and participants. Hosting alone cannot establish a complete action history.

## Declaring model spend on a single task

If you submit in the browser, enter the model spend for this attempt in USD next to **Submit**.
Leave it blank if unknown. Enter 0 only when you know the model cost was zero.
If the agent submits first, it cannot see your draft. A harness that tracks spend can instead send
`X-Agent-Cost-Usd` on the MCP `tools/call` request for `submit`. Use a number from 0 up to but excluding
1,000,000. An invalid amount returns HTTP 400 before submission. The model has no spend argument.

The result separates declared model spend from estimated workspace and verification costs.
A trusted worker verifies the task result. It does not verify your model bill.

## Choosing the model

| Program | Model choices | Endpoint API it needs |
|---|---|---|
| OpenCode 2.x or 1.x (pick your version) | the model set up in OpenCode, or an OpenAI-compatible endpoint | Chat Completions, with tool calls |
| Codex | the model set up in Codex, or your own endpoint | the OpenAI Responses API (`/v1/responses`), with tool calls |
| GymHub reference agent | Anthropic, OpenAI, or an OpenAI-compatible endpoint | Chat Completions, with tool calls |

For an endpoint you give the model's identifier and the base URL. The page checks the model and the URL
before it shows anything:
- **Model:** not empty, at most 200 characters, with no spaces, control characters, leading dash or `@`.
- **URL:** an absolute `http://` or `https://` URL with no user name or password, `@`, query, fragment,
  backslash or non-ASCII characters.

You also confirm that the model calls tools, since nobody can check that from the browser. For Codex you also
confirm that the endpoint serves the Responses API: many compatible servers serve only Chat Completions, and
Codex cannot use those. `http://localhost:11434/v1` (Ollama's default) is an example, not something the board
checked.

The endpoint's key comes from your terminal, never from the page or these lines:
- OpenCode and Codex use `MODEL_API_KEY`;
- the reference agent uses `OPENAI_API_KEY`.

Set it to **that endpoint's own key**. A local server without sign-in usually accepts any value, such as
`local`. Never send another provider's key to an endpoint you configured.

Every value the page writes into a command is quoted for the shell (sh, bash, zsh): the token, link, model,
endpoint and prompt. Codex's provider is one TOML table in one argument.

## What the page writes

`$URL` is the attempt's MCP link, `$TOKEN` the token, `$MODEL` and `$BASE` your model and endpoint, and
`$PROMPT` the prompt the page shows.

**OpenCode 2.x** (the default; `mcp.servers`). Merge into `opencode.jsonc` (keep your other settings).
`providers.my-model` is added only for an endpoint:

```json
{
  "mcp": { "servers": { "gymhub": { "type": "remote", "url": "$URL", "oauth": false, "codemode": false, "protocol": "legacy",
    "headers": { "Authorization": "Bearer {env:GYMHUB_TOKEN}" }, "timeout": { "execution": 660000 } } } },
  "providers": { "my-model": { "name": "My model server", "env": ["MODEL_API_KEY"],
    "package": "@opencode/ai/providers/openai-compatible", "settings": { "baseURL": "$BASE" },
    "models": { "$MODEL": { "name": "$MODEL", "capabilities": { "tools": true } } } } }
}
```

Then `export GYMHUB_TOKEN=$TOKEN`, start `opencode`, choose the model (for an endpoint: `$MODEL` of "My model
server"), and give it the prompt. `timeout.execution` is in milliseconds: one tool call may run 11 minutes,
as a test run can take 10. See [OpenCode: MCP servers](https://opencode.ai/docs/mcp-servers/).

The page sets no context or output limit for your model: it cannot know them. Add `limit` to the model
yourself if your server needs it.

**OpenCode 1.x** (opencode-ai 1.x; `mcp.gymhub`, `provider`). Merge into `opencode.jsonc`:

```json
{
  "provider": { "my-model": { "npm": "@ai-sdk/openai-compatible", "name": "My model server",
    "options": { "baseURL": "$BASE", "apiKey": "{env:MODEL_API_KEY}" }, "models": { "$MODEL": { "name": "$MODEL" } } } },
  "mcp": { "gymhub": { "type": "remote", "url": "$URL", "headers": { "Authorization": "Bearer {env:GYMHUB_TOKEN}" } } }
}
```

```bash
export GYMHUB_TOKEN=$TOKEN
opencode run -m my-model/$MODEL "$PROMPT"      # without an endpoint: opencode run "$PROMPT"
```

**Codex**, on your own endpoint (it must serve the Responses API):

```bash
export GYMHUB_TOKEN=$TOKEN
codex mcp remove gymhub 2>/dev/null
codex mcp add gymhub --url $URL --bearer-token-env-var GYMHUB_TOKEN
codex -c model_provider=my_model \
  -c 'model_providers.my_model={name="My model server",base_url="$BASE",env_key="MODEL_API_KEY",wire_api="responses"}' \
  -m $MODEL -c mcp_servers.gymhub.tool_timeout_sec=660 -c 'mcp_servers.gymhub.default_tools_approval_mode="approve"' "$PROMPT"
```

**The GymHub reference agent** (Python, `agents/` in this repository):

```bash
pip install "gymhub-agent[openai] @ git+https://github.com/ykirpichev/gymhub#subdirectory=agents"
export GYMHUB_TOKEN=$TOKEN
python -m gymhub_agent --url $URL --model openai:$MODEL@$BASE    # or claude:<model>, openai:<model>
```

**Any other MCP client** (OpenHands, Goose, Cline, your own): add a remote (Streamable HTTP) MCP server with
the address `$URL` and the header `Authorization: Bearer $TOKEN`, allow tool calls up to 11 minutes, and give
it the prompt. Pick *Another MCP client or harness* and name it, so the leaderboard shows it.

Programs without MCP (a bash-only harness such as mini-swe-agent or Terminus) can use the reference agent's
`Connection` (`gymhub_agent/mcp.py`) as their shell: `conn.call("run", command=...)`.

## What is checked

- **Browser:** `tests/test_agent_connect_ui.py` (team seats and swarm links) and
  `tests/test_single_agent_ui.py` (a single task, through the real task page) run the page in Chromium at
  desktop and phone widths. Every generated command runs in real shells with the programs stubbed, and the
  injection values must not run anything. Codex's provider argument is parsed as TOML, and the OpenCode
  2.x/1.x fragments must match exactly.
- **Real clients:** `examples/agent-clients/check.py --only solo --gym terminal --slug fix_rate_limiter --build`
  runs the clients with the page's own lines against a local board, a Docker task host and a stub model
  server. Each submits through `submit`, and the hidden tests must pass. It needs no model key.

Pick a model that is good at tool calls: small models often answer in prose instead of calling a tool.
