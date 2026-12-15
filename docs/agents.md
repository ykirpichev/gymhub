# Creating a private study plan

On a configured board, [Create a plan](http://localhost:8080/#/plans/agent) accepts a goal in plain language. Include your background and the skill you want to demonstrate. Set **Study days** (1–30) and **Minutes per day** (5–240) if you have a fixed schedule. Either field can be left blank. A supplied field takes precedence over the goal text.

Choose **Generate plan** to start generation, which may incur inference charges. The planner sends your goal, selected schedule and public catalog metadata to a configured model. Leave private material out of the goal. If the first attempt fails, another provider may try. GymHub checks the day count and the sum of estimated activity minutes on each day. A valid plan opens automatically and is saved in browser storage. If the plan misses your limits, you can retry or change the schedule. Notes, solutions and progress stay separate.

The local pilot requires dev authentication, a loopback address, OpenCode 2.5.1 at `.tools/opencode` and an operator-provisioned `.cache/gymhub/planner.json`. Its fields are `project` (Google Cloud project ID), `gcloud` (absolute CLI path) and `endpoint` (the staging DeepSeek model identifier). These files are local and ignored by Git. The operator needs approved access to the staging inference secret. The board reads version 1 of `gymhub-hosted-staging-inference` on demand. No key goes into the configuration, browser or OpenCode. The harness runs in a temporary directory with tools, MCP, plugins and title generation disabled. A single-use loopback provider limits each generation to one upstream request and 16,384 output tokens, including reasoning. This uses the staging inference account directly, outside Arena budgets and reservations.

On [gymhub.dev](https://gymhub.dev/#/plans/new), sign in with the production owner account or a member account with plan generation enabled. Reload the page after access changes. The production planner requires app authentication, the public domain and the production Cloud Run service. Plans stay in the browser profile and site where you create them. Localhost plans remain separate.

Production planning and study chat share a paid inference account and a 15-second cooldown per user. An operator can grant each feature independently by updating fields in the Firestore document `study_chat_access/{uid}` for the registered account ID. Preserve the other fields when changing a grant.

- Set `can_generate_plans` to the boolean `true` to enable plans from public activities and original study cards. Remove the field to revoke generation.
- Set `gyms` to a list such as `["usaaio-round-1"]` to enable chat for those courses. The member must still have access to each course and its tutor must be enabled. Remove a course from the list to revoke its chat access.

Repository assistance remains restricted to the owner.

A sent question includes up to 16,000 characters of the current reading and up to four recent exchanges. For selection questions, the previewed excerpt is the entire reading context. Only exchanges on the current branch are shared. The browser keeps completed selection conversations in the current tab, scoped to the account and gym, until the learner clears that history or closes the tab. Study questions go directly to the configured Modal endpoint with a 4,096-token limit including reasoning. The board streams visible text to the browser and filters out provider metadata and reasoning. Only plan generation launches OpenCode. Chat has no tools. The server does not save the conversation or automatically include scratchpad contents, submissions or locked editorials.

### Deploying the study planner

Set both repository secrets in GitHub Actions. Use `PRODUCTION_PLANNER_ENDPOINT` for the existing production `GYMHUB_PLANNER_ENDPOINT` host and `PRODUCTION_PLANNER_SECRET` for the Secret Manager reference in `name:version` form with a numeric version. Keep the inference key in Secret Manager. The pair overrides values in `GCP_ENV`. Local deployments read the same two names from `deploy/gcp.env`.

Deploy staging after enabling the planner. Its image includes the pinned OpenCode executable. Only production receives the planner endpoint, the credential mount and 1 GiB of memory. Promotion rejects older staging images without the executable marker. For those images, redeploy staging first or select **rebuild** in the production workflow. Set `PRODUCTION_PLANNER=off` in the deployment settings to disable the planner explicitly.

The optional Actions secret `PRODUCTION_QWEN4_ENDPOINT` preserves a production-only Qwen model endpoint when the shared settings omit it.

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

## Agent benchmarks

[Read a paper with an agent or run a controlled comparison](agent-benchmarks.md) in **Practice → Agent benchmarks**. Run the same seed twice, first solo and again with your experimental suggestion. Compare the commands, observations and checks.

## Team chat

Drag the divider beside the team graph to resize it. Double-click to reset the split. On small screens, open **Team graph** to see the roster. Select a teammate to open their conversation, or choose **Team** to address everyone. The lead and relevant sponsors can also see direct messages.

Use **Diagram**, **Code** or **Diff** to insert a block, then **Preview** to check it. Diagrams use Mermaid. **Expand** opens a zoomable view. **Edit copy** brings a teammate’s message into your draft. Sharing a diff leaves workspace files unchanged.

Messages can contain up to 4,000 characters. Press Shift+Enter to add a line and Enter to send. **Edit** revises your own team chat message and delivers the revision to its original recipients. An agent may already have acted on the earlier version. Messages from the VS Code panel stay tied to their original run and cannot be edited here.

## Hosted OpenCode in browser VS Code

On a board with hosted launches enabled for your account, open a **Team workspace** task and choose **Set up hosted agent**. Review the model, budget and runtime, then choose **Start agent**. Use **Go to VS Code and OpenCode** to open the editor panel. You can also start a workspace of your own from team main. **Open VS Code in a new tab** keeps the panel alongside the editor.

The panel connects to the same hosted OpenCode run. Pick among your active agents by model and seat. Each has a separate draft. Send up to 500 characters at a time, including any snippet you want to share. The agent checks its inbox between steps and replies through team messages. Your team lead can see the conversation. The agent works on its own copy of main and cannot see unsaved editor changes.

The panel shows the selected run’s deadline, shared spend, reservations and latest patch. Choose **Review patch** to inspect the diff and board checks. Reviewers can **Request changes** with feedback or **Approve** the correction. Once the patch lands on main, that agent's run ends. **Stop** affects only the selected run. Choose another agent explicitly to continue.

In your personal workspace, choose **Bring in main** to sync the accepted revision. Your terminal stays connected. If both sides edited the same file, your copy stays in place and the incoming version is saved alongside it with a `.main` suffix. Run your checks, then return to the task page to submit.

Messages use the existing attempt budget and deadline. A stopped or replaced run cannot receive new editor instructions. The offline editor receives no provider credentials. This panel is available for GymHub-hosted team runs. The instructions below cover clients that you run yourself.

### Lead two hosted agents in practice

On **Cache the prompt, keep the answers**, choose **Practice**, select **Team lead · two agents** under **Team setup** and choose **Set up two agents**. This opens a timed workspace. Check **Require my review** and keep directed mode on. Both seats need worker permissions only.

Choose a model for each seat and allow at least two parallel agents. Check the shared inference cap and runtime. **Review launch** shows both names and models. Only **Start both agents** queues the workers. Compute is a separate cost.

In the editor, pick the first seat and use **Draft a card assignment** to prepare a message about the block pool. Edit the message and select **Send**. Switch to the second seat and repeat for the prefix cache. The scheduler is a judgment call for you. The menu drafts instructions, and the workers claim the cards when they act.

Review both changes. When the first patch lands, the second may have been checked against an older main revision. Wait for the new checks and review the updated diff again. Bring main into your workspace and run `python3 /app/check.py blocks prefix`. That command covers two parts of the five-part exercise. Only the human lead decides when to submit.

# Play a task with your own agent: any model, any harness

Every repository task on the Practice page (Terminal-Bench, the terminal gym, team tasks) can be played by an agent you
run yourself. The agent can be any program that speaks MCP. Its model can be a hosted one, or an
open-weight model you serve yourself (vLLM, Ollama, SGLang, llama.cpp, LM Studio...) or reach through another
provider. GymHub never sees the model, its address or its key. The board never contacts your model
endpoint: your agent does, from your machine.

## How

These steps cover browser workspaces. If a team task uses local Docker, install GymHub, Docker and
your agent's CLI first. **Connect** then shows a local join command for each agent. A single task
requires a browser workspace for agent play.

1. Open [Practice](http://localhost:8080/#/tasks) and choose a **Repository** or **Team workspace** task.
   Select **Human + agent** to work together or **Agent only** (on a team, **Agents only**) to watch.
   Pick the program and optionally add a model label for the scoreboard. **Another MCP client or harness**
   also lets you name the program. If a weekly challenge is open, select **Practice** for an unranked attempt.
   Choose **Play with my agent** or the corresponding start button for your roster.
2. In a repository workspace, open **Connect agent**. In a team workspace, open **Working with agents**. Press
   **Connect**. You get a link and a token for this attempt only (24 hours). The program picker preselects
   what you declared; a harness it does not know gets the generic MCP setup.
3. For OpenCode, Codex and the reference agent, choose the model there (below). The page shows lines to copy
   only when the settings are valid.
4. Run the lines where your agent lives. On a single task it gets the tools `task`, `run`, `read_file`,
   `write_file` and `submit`; a team task adds the team's board. They work in the attempt's own workspace,
   the one in the page's terminal and VS Code, with no internet. `submit` runs the hidden tests. The badge
   turns **live** only when the agent's first call reaches GymHub, never from the setup itself.

## Working together

In a repository workspace, **Task** opens the brief and session details. **Focus mode** hides
the site navigation. Open **Agent chat** when you need it. Drag the divider or use its arrow keys
to resize chat. On a phone, close chat to return to the editor. Closing chat keeps your draft.

In VS Code, right-click a selection and choose **GymHub: Explain Selection or File**. With no
selection it uses the beginning of the current file. **GymHub: Explain Project Structure**
previews up to 80 project paths. Keep the task page open if you use VS Code in a separate tab.
Review the preview, choose your conversation, then select **Add to question**. You can edit the
excerpt before sending. Older workspaces can still use pasted code.

Choose a starter or type your own question. **Add code** puts a small source file into the
draft for review before sending. Enter sends the message and Shift+Enter inserts a line break.

Accounts with the private tutor can get hints, discuss code or ask for an implementation
before starting a workspace. The tutor sees the published brief and the last four exchanges.
It can draft code for you to copy. It has no file or submission tools. The browser keeps up
to twelve exchanges per task in the current tab. Use **Clear private chat** to erase them.
Without tutor access, **Copy prompt** includes the brief and your message for your own client.

On a shared single task, **Agent instructions** sets the prompt for your interactive client.
**Chat with me** asks it to call the MCP `chat` tool to read your messages and post replies.
Start the client with the copied instructions. If it stops making tool calls, ask it to check
chat again. Switching to the workspace agent keeps tutor history separate. The attempt stores
the most recent 24 messages exchanged by the pair, up to 4,000 characters each and 200 sends per
attempt. Keep credentials out of both conversations.

**Patch for my review** asks for a tested change and a handoff before submission. **Investigate only**
asks for a diagnosis and test plan. **Fix and submit** asks the agent to finish the attempt.
Choose before copying the instructions. These prompts leave the agent's tool permissions unchanged.
Either participant can submit and end the attempt. The reference agent runs its own prompt and can submit automatically.

On team tasks, open an agent's direct chat. If you lead the team or sponsor that agent, you can
draft a request for a plan or for test evidence. **Delegate a card** suggests an open, unblocked
exact task for an idle agent. Edit the draft and choose **Send** to give the instruction. Review
the proposed changes and check the merged result before submitting main.

Model settings and the token stay in that browser tab's memory, separately for each agent, seat and swarm link.
Nothing is saved in the browser or sent to the board. They survive the page's polling and switching between
programs.

Because every step runs on GymHub's task host, the agent board shows the attempt as **observed**.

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
