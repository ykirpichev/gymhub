// A single (non-team) task's agent in Chromium, through the real task page (renderEnvTask): the one-agent quick
// box, Connect on the running attempt beside its workspace frames, the shared program picker and model settings
// (OpenCode 2.x and 1.x, Codex on a Responses API endpoint, the reference agent), heartbeats that keep focus,
// caret and frames, truthful copy, and nothing stored or contacted. Stubbed board API; no provider, model or
// network. Generated lines run in real shells with each program replaced by a function that prints its argv;
// Codex's provider argument is parsed by Python's tomllib.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const dir = process.argv[2];
const PYTHON = process.env.PYTHON || "python3";
const MARK = path.join(os.tmpdir(), `gymhub-single-mark-${process.pid}`);
const SHELLS = ["/bin/sh", "/bin/bash", "/bin/zsh"].filter((shell) => fs.existsSync(shell));
const TOKEN = `ga_2_q'r"s;$(touch ${MARK}-token)\`touch ${MARK}-tick\``;
const BOARD = "https://board.example/b'oard";
const URL1 = `${BOARD}/api/env/mcp/ses_s`;
const MODEL = `Qwen/Qwen3-Coder:30b';touch$IFS${MARK}-model;'`;
// Printable ASCII only, so it is a valid endpoint; quotes and braces probe shell, JSON and TOML quoting.
const ENDPOINT = `http://localhost:8000/v1"},wire_api="chat";x='$(touch$IFS${MARK}-url)'`;

function programCalls(block, programs) {
  const stubs = programs.map((name) => `${name}() { printf '%s\\0' "<${name}>" "$@"; printf '\\n'; }`).join("\n");
  const script = `${stubs}\n${block}\nprintf '%s\\0' "<env>" "$GYMHUB_TOKEN"; printf '\\n'`;
  const outs = SHELLS.map((shell) => execFileSync(shell, ["-c", script], { encoding: "utf8", cwd: os.tmpdir() })
    .split("\n").filter(Boolean).map((line) => line.split("\0").slice(0, -1).map((word, index) => (index ? word : word.slice(1, -1)))));
  for (const out of outs) assert.deepEqual(out, outs[0]);
  return outs[0];
}

function toml(text) {
  return JSON.parse(execFileSync(PYTHON, ["-c", "import json, sys, tomllib; print(json.dumps(tomllib.loads(sys.argv[1])))", text], { encoding: "utf8" }));
}

function noMarks() {
  for (const suffix of ["-token", "-tick", "-model", "-url"]) assert.equal(fs.existsSync(MARK + suffix), false, `marker ${suffix} was created`);
}

(async () => {
  assert.ok(SHELLS.length >= 1);
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const context = await browser.newContext({ viewport: { width, height: 1000 } });
      await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: "http://localhost" });
      const page = await context.newPage();
      const errors = [];
      const requests = [];
      page.on("pageerror", (error) => errors.push(error.message));
      page.on("request", (request) => requests.push(request.url()));
      await page.route("**/*", (route) => (route.request().url() === "http://localhost/"
        ? route.fulfill({ contentType: "text/html", body: '<main id="view"></main>' })
        : route.request().url().startsWith("http://localhost/ws/") ? route.fulfill({ contentType: "text/html", body: "<p>workspace</p>" }) : route.abort()));
      await page.goto("http://localhost/");
      await page.evaluate(() => { location.hash = "#/task/terminal/fix_rate_limiter"; });
      await page.addStyleTag({ path: path.join(dir, "style.css") });
      await page.addStyleTag({ path: path.join(dir, "practice.css") });
      await page.evaluate(({ TOKEN, BOARD }) => {
        window.view = document.querySelector("#view");
        window.state = { me: { can_run: true, user: { uid: "ann" } } };
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
        window.md = window.esc;
        window.setCrumbs = () => {};
        window.ago = () => "just now";
        window.fail = (error) => { throw error; };
        window.calls = [];
        window.data = { task: { title: "Fix the rate limiter", statement: "Make the tests pass.", env: {}, hints: [] },
          sessions: [], remote: { available: true, idle_sec: 300 } };
        window.entrants = { entrants: [{ entrant_id: "solo_ann", solo: true, members: [{ kind: "human", id: "ann" }] }] };
        window.api = async (url, options) => {
          if (!options) return url === "/api/env/entrants" ? entrants : data;
          if (url.endsWith("/submit")) {
            calls.push({ url, headers: options.headers });
            return new Promise(() => {});
          }
          calls.push({ url, body: JSON.parse(options.body) });
          if (url.endsWith("/agent-tokens")) return { token: { token: TOKEN }, board_url: BOARD };
          if (url === "/api/env/entrants/quick") return { entrant: { entrant_id: "quick_ann" } };
          return new Promise(() => {});  // the attempt's start stays pending: the next phase sets the running session
        };
        window.fetched = [];
        window.fetch = async (url) => { fetched.push(String(url)); throw new Error("no network in this check"); };
        window.reset = () => { view.dataset.envSign = ""; return renderEnvTask("terminal", "fix_rate_limiter"); };
        window.poll = () => renderEnvTask("terminal", "fix_rate_limiter");
      }, { TOKEN, BOARD });
      await page.addScriptTag({ path: path.join(dir, "hosted.js") });
      await page.addScriptTag({ path: path.join(dir, "envtasks.js") });
      const focused = () => page.evaluate(() => document.activeElement?.dataset.focus || document.activeElement?.getAttribute("name") || document.activeElement?.tagName);
      const block = async (index) => page.locator(`#env-solo-agents [data-agent-cmd="agent/${index}"]`).textContent();
      const SOLO = await page.evaluate(() => ENV_PROMPT_SOLO);

      // Before an attempt: one agent, picked with radio buttons; labels are labels; the program is any MCP one.
      await page.evaluate(() => reset());
      const quick = page.locator('form[data-quick][data-single="1"]');
      assert.equal(await quick.locator('input[name="agent"][type="radio"]').count(), 6);
      assert.equal(await quick.locator('input[name="agent"][value="opencode"]').isChecked(), true);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await quick.locator('summary').click();
      assert.match(await quick.locator(".env-open-models").innerText(), /OpenCode.*Codex.*Responses API.*GymHub reference agent.*any program that speaks MCP.*model label above changes nothing/s);
      await quick.locator('input[name="agent"][value="other"]').focus();
      await page.keyboard.press("Space");
      assert.equal(await quick.locator('input[name="agent"][value="other"]').isChecked(), true);
      await quick.locator('[name="harness-other"]').fill("Mystery <b>Harness</b>");
      await quick.locator('[name="model-other"]').fill("qwen3 label");
      assert.equal(await quick.locator("button.primary").innerText(), "Play with my agent");
      await quick.locator("button.primary").click();
      await page.waitForFunction(() => calls.length === 2);
      assert.deepEqual(await page.evaluate(() => calls[0]), { url: "/api/env/entrants/quick",
        body: { agents: [{ kind: "other", model: "qwen3 label", harness: "Mystery <b>Harness</b>" }], include_me: true } });
      assert.equal(await page.evaluate(() => calls[1].body.where), "remote");

      // Capture the real task timer. A waiting tick must read only this session, and a
      // status transition must refresh the task once without leaving a stale poll running.
      const polling = await page.evaluate(async () => {
        const original = {api, setTimeout};
        const reads = [];
        let tick;
        try {
          window.setTimeout = (fn, delay) => {
            if (delay !== 4000) return original.setTimeout(fn, delay);
            tick = fn;
            return 1234567;
          };
          data.sessions = [{session_id: "ses_wait", state: "submitted", where: "remote"}];
          await reset();
          window.api = async url => {
            reads.push(url);
            if (url === "/api/env/sessions/ses_wait") return {session: {...data.sessions[0]}};
            return original.api(url);
          };
          await tick();
          const steady = reads.splice(0);
          data.sessions = [{session_id: "ses_wait", state: "completed", where: "remote"}];
          await tick();
          return {steady, changed: reads, timer: state.pollTimer};
        } finally {
          Object.assign(window, original);
        }
      });
      assert.deepEqual(polling.steady, ["/api/env/sessions/ses_wait"]);
      assert.deepEqual(polling.changed, ["/api/env/sessions/ses_wait", "/api/env/tasks/terminal/fix_rate_limiter", "/api/env/entrants"]);
      assert.equal(polling.timer, null);

      // The running attempt: the agent box above the workspace frames, nobody shown as connected.
      await page.evaluate(() => {
        calls.length = 0;
        data.sessions = [{ session_id: "ses_s", state: "running", where: "remote", entrant_id: "quick_ann", team: null, entrant: {humans: 1},
          agents: [{ id: "agent", name: "Mystery <b>Harness</b>", harness: "Mystery <b>Harness</b>", model: "qwen3 label", heard_at: 0 }],
          terminal_url: "http://localhost/ws/terminal", ide_url: "http://localhost/ws/ide" }];
        return reset();
      });
      await page.locator("#env-solo-agents [data-solo-join]").waitFor();
      await page.evaluate(() => { window.frames0 = [...document.querySelectorAll("#env-work iframe")]; });
      assert.equal(await page.evaluate(() => frames0.length), 2);
      assert.equal(await page.locator("#env-solo-agents b").first().innerText(), "Mystery <b>Harness</b>", "declared names are text");
      assert.match(await page.locator("#env-solo-agents").innerText(), /not connected/);
      await page.locator("#env-solo-agents [data-solo-join]").focus();
      await page.keyboard.press("Enter");
      await page.locator('#env-solo-agents [data-client="agent"]').waitFor();
      assert.deepEqual(await page.evaluate(() => calls), [{ url: "/api/env/entrants/quick_ann/agent-tokens",
        body: { agent_id: "agent", name: "task attempt", hours: 24, session_id: "ses_s" } }]);
      assert.equal(await focused(), "client/agent", "Connect focuses the program picker");
      assert.equal(await page.locator('[data-client="agent"]').inputValue(), "other", "an unknown harness gets the generic MCP setup");
      assert.equal(await block(0), URL1);
      assert.equal(await block(1), `Authorization: Bearer ${TOKEN}`);
      assert.match(await block(2), /reply via chat/);
      await page.locator("[data-handoff]").selectOption("review");
      assert.match(await block(2), /Stop before submit/);
      await page.locator("[data-handoff]").selectOption("diagnose");
      assert.match(await block(2), /Do not edit or submit/);
      await page.locator("[data-handoff]").selectOption("finish");
      assert.equal(await block(2), SOLO);
      assert.match(await page.locator("#env-solo-agents").innerText(), /not connected/, "a configuration is not a connection");

      // OpenCode 2.x (the default): the connection fragment only, then a custom endpoint with its provider.
      await page.locator('[data-client="agent"]').selectOption("opencode");
      assert.equal(await focused(), "client/agent");
      assert.equal(await page.locator('[data-setup-version="agent"]').inputValue(), "v2");
      const server = { type: "remote", url: URL1, oauth: false, codemode: false, protocol: "legacy",
        headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" }, timeout: { execution: 660000 } };
      assert.deepEqual(JSON.parse(await block(0)), { mcp: { servers: { gymhub: server } } });
      assert.deepEqual(programCalls(await block(2), ["opencode"]), [["opencode"], ["env", TOKEN]]);
      assert.equal(await block(3), SOLO);
      await page.locator('[data-setup-backend="agent"]').selectOption("custom");
      const out = page.locator('[data-setup-out="agent"]');
      assert.equal(await out.locator("pre, button").count(), 0, "no setup until the endpoint is valid");
      const model = page.locator('[data-setup-model="agent"]');
      await model.fill("bad@model");
      assert.match(await page.locator('[data-setup-error="model"]').innerText(), /cannot contain @/);
      await model.fill(MODEL);
      await page.locator('[data-setup-endpoint="agent"]').fill("http://localhost:8000/v1?x=1");
      assert.match(await page.locator('[data-setup-error="endpoint"]').innerText(), /query/);
      await page.locator('[data-setup-endpoint="agent"]').fill(ENDPOINT);
      assert.equal(await page.locator('[data-setup-error="endpoint"]').innerText(), "");
      assert.equal(await out.locator("pre").count(), 0, "a model is not assumed to call tools");
      await page.locator('[data-setup-tools="agent"]').focus();
      await page.keyboard.press("Space");
      const provider2 = { name: "My model server", env: ["MODEL_API_KEY"], package: "@opencode/ai/providers/openai-compatible",
        settings: { baseURL: ENDPOINT }, models: { [MODEL]: { name: MODEL, capabilities: { tools: true } } } };
      assert.deepEqual(JSON.parse(await block(0)), { mcp: { servers: { gymhub: server } }, providers: { "my-model": provider2 } });
      assert.doesNotMatch(await block(0), /ga_2/);
      assert.match(await page.locator("#env-solo-agents").innerText(), /MODEL_API_KEY.*this endpoint's own key/s);

      // A heartbeat while typing: the badge changes in place; focus, caret, text and the frames stay.
      await model.focus();
      await model.evaluate((input) => input.setSelectionRange(5, 5));
      await page.keyboard.type("X");
      await page.evaluate(() => { data.sessions[0].agents[0].heard_at = Date.now() / 1000; return poll(); });
      assert.equal(await page.locator('#env-solo-agents [data-solo-live="agent"] .badge.good').innerText(), "live");
      assert.equal(await focused(), "model/agent");
      assert.deepEqual(await model.evaluate((input) => [input.selectionStart, input.value]), [6, `${MODEL.slice(0, 5)}X${MODEL.slice(5)}`]);
      assert.equal(await page.evaluate(() => [...document.querySelectorAll("#env-work iframe")].every((frame, i) => frame === frames0[i])), true);
      await page.keyboard.press("Backspace");
      assert.equal(await model.inputValue(), MODEL);
      await page.evaluate(() => { data.sessions[0].agents[0].heard_at = Date.now() / 1000 - 400; return poll(); });
      assert.match(await page.locator('[data-solo-live="agent"]').innerText(), /silent/);
      assert.equal(await focused(), "model/agent");

      // OpenCode 1.x: its own config shape and `opencode run -m`, never mixed with 2.x.
      await page.locator('[data-setup-version="agent"]').focus();
      await page.locator('[data-setup-version="agent"]').selectOption("v1");
      assert.equal(await focused(), "version/agent", "the redraw puts focus back on the version picker");
      assert.deepEqual(JSON.parse(await block(0)), {
        provider: { "my-model": { npm: "@ai-sdk/openai-compatible", name: "My model server", options: { baseURL: ENDPOINT, apiKey: "{env:MODEL_API_KEY}" },
          models: { [MODEL]: { name: MODEL } } } },
        mcp: { gymhub: { type: "remote", url: URL1, headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" } } } });
      assert.deepEqual(programCalls(await block(2), ["opencode"]), [["opencode", "run", "-m", `my-model/${MODEL}`, SOLO], ["env", TOKEN]]);
      await page.locator('[data-setup-backend="agent"]').selectOption("own");
      assert.deepEqual(JSON.parse(await block(0)), { mcp: { gymhub: { type: "remote", url: URL1, headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" } } } });
      assert.deepEqual(programCalls(await block(2), ["opencode"]), [["opencode", "run", SOLO], ["env", TOKEN]]);
      await page.locator('[data-setup-backend="agent"]').selectOption("custom");

      // Codex: its own model by default; a custom endpoint needs the Responses API, confirmed, then one TOML table.
      await page.locator('[data-client="agent"]').selectOption("codex");
      assert.equal(await page.locator('[data-setup-backend="agent"]').inputValue(), "own");
      assert.deepEqual(programCalls(await block(0), ["codex"]), [["codex", "mcp", "remove", "gymhub"],
        ["codex", "mcp", "add", "gymhub", "--url", URL1, "--bearer-token-env-var", "GYMHUB_TOKEN"],
        ["codex", "-c", "mcp_servers.gymhub.tool_timeout_sec=660", "-c", 'mcp_servers.gymhub.default_tools_approval_mode="approve"', SOLO], ["env", TOKEN]]);
      await page.locator('[data-setup-backend="agent"]').selectOption("custom");
      assert.equal(await model.inputValue(), MODEL, "typed settings survive a program switch");
      assert.equal(await page.locator('[data-setup-endpoint="agent"]').inputValue(), ENDPOINT);
      assert.equal(await page.locator('[data-setup-tools="agent"]').isChecked(), true);
      assert.match(await page.locator('[data-setup-error="responses"]').innerText(), /Responses API/);
      assert.equal(await out.locator("pre").count(), 0, "no Codex line for an endpoint not confirmed to serve the Responses API");
      assert.match(await page.locator("#env-solo-agents").innerText(), /many compatible servers serve only Chat Completions/);
      await page.locator('[data-setup-responses="agent"]').check();
      const codex = programCalls(await block(0), ["codex"]);
      assert.equal(codex.length, 4);
      const run = codex[2];
      assert.deepEqual([run[0], run[1], run[2], run[3], run[5], run[6]], ["codex", "-c", "model_provider=my_model", "-c", "-m", MODEL]);
      assert.deepEqual(toml(run[4]), { model_providers: { my_model: { name: "My model server", base_url: ENDPOINT, env_key: "MODEL_API_KEY", wire_api: "responses" } } });
      assert.deepEqual(run.slice(7), ["-c", "mcp_servers.gymhub.tool_timeout_sec=660", "-c", 'mcp_servers.gymhub.default_tools_approval_mode="approve"', SOLO]);
      assert.deepEqual(codex[3], ["env", TOKEN]);

      // The reference agent: its own default backend (Anthropic), the same typed endpoint when chosen.
      await page.locator('[data-client="agent"]').selectOption("sdk");
      assert.equal(await page.locator('[data-setup-backend="agent"]').inputValue(), "anthropic");
      await page.locator('[data-setup-backend="agent"]').selectOption("custom");
      const sdk = (await block(0)).split("\n");
      assert.deepEqual(programCalls(sdk.slice(1).join("\n"), ["python"]), [["python", "-m", "gymhub_agent", "--url", URL1, "--model", `openai:${MODEL}@${ENDPOINT}`], ["env", TOKEN]]);
      noMarks();

      // Copy: "Copied" only when the clipboard took it; otherwise the text is selected.
      await page.locator('#env-solo-agents [data-copy="agent/0"]').click();
      await page.locator('#env-solo-agents [data-copy="agent/0"]', { hasText: "Copied" }).waitFor();
      assert.equal(await page.evaluate(() => navigator.clipboard.readText()), await block(0));
      await page.evaluate(() => Object.defineProperty(Navigator.prototype, "clipboard", { get: () => undefined, configurable: true }));
      await page.locator('[data-client="agent"]').selectOption("other");
      await page.locator('#env-solo-agents [data-copy="agent/0"]').click();
      await page.locator('#env-solo-agents [data-copy="agent/0"] + .env-copy-note', { hasText: "Not copied" }).waitFor();
      assert.equal(await page.locator('#env-solo-agents [data-copy="agent/0"]').innerText(), "Copy");
      assert.equal(await page.evaluate(() => String(getSelection())), URL1);

      // Kept in this tab only: localStorage holds the program picked in the quick box, nothing else.
      assert.deepEqual(await page.evaluate(() => ({ ...localStorage })), { "gymhub.quickAgent": '["other"]' });
      assert.deepEqual(await page.evaluate(() => ({ ...sessionStorage })), {});
      assert.deepEqual(await page.evaluate(() => fetched), []);
      assert.deepEqual([...new Set(requests)].sort(), ["http://localhost/", "http://localhost/ws/ide"]);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `no sideways scroll at ${width}`);
      noMarks();
      assert.deepEqual(errors, []);
      // Submit from the keyboard. Heartbeat refreshes keep a draft, which only goes to the submit request.
      const cost = page.getByRole("spinbutton", { name: /Model spend/ });
      const submit = page.locator("#env-submit-remote");
      await page.evaluate(() => { calls.length = 0; });
      for (const invalid of ["-1", "1000000"]) {
        await cost.fill(invalid);
        await submit.click();
        assert.deepEqual(await page.evaluate(() => calls), []);
        assert.ok(await submit.isEnabled());
      }
      for (const amount of ["0.013527", "0", ""]) {
        await cost.fill(amount);
        await page.evaluate(() => { data.sessions[0].agents[0].heard_at++; return poll(); });
        assert.equal(await cost.inputValue(), amount);
        await page.keyboard.press("Tab");
        assert.ok(await submit.evaluate((button) => document.activeElement === button));
        await page.keyboard.press("Enter");
        const headers = { "Idempotency-Key": "browser-ses_s" };
        if (amount) headers["X-Agent-Cost-Usd"] = amount;
        assert.deepEqual(await page.evaluate(() => calls.splice(0)), [{ url: "/api/env/sessions/ses_s/submit", headers }]);
        await page.evaluate(() => reset());
      }
      assert.equal(await page.evaluate(() => envSoloCost({ agents: [] })), "");
      assert.equal(await page.evaluate(() => envSoloCost({ agents: [{}], team: {} })), "");
      const finish = await page.evaluate(() => envFinish({ ...data.sessions[0],
        result: { reward: 1, status: "passed", tier: "trusted_worker", usage: { cost_usd: null, usd_sandbox: 0.0006 } }
      }, data.task));
      assert.match(finish, /graded by a trusted worker.*Cost unknown.*estimated sandbox and checks \$0\.0006.*<b>Submit<\/b>/s);
      assert.doesNotMatch(finish, /Submit main|undefined|0 agent-minutes/);
      const known = await page.evaluate(() => envResultBody({ result: { reward: 0, status: "failed", tier: "self_reported",
        usage: { cost_usd: 0.000601, usd_declared: 0, usd_sandbox: 0.000601, agent_minutes: 1, over: ["usd"] } } }));
      assert.match(known, /self-reported.*Estimated cost \$0\.000601.*declared model spend \$0\.0000.*up to 1 agent-minutes.*over budget/s);
      // A local Docker attempt must not offer a hosted MCP connection that cannot work.
      await page.evaluate(() => { data.sessions[0].where = "local"; return reset(); });
      assert.equal(await page.locator("#env-solo-agents [data-solo-join], #env-solo-agents [data-client]").count(), 0);
      assert.match(await page.locator("#env-solo-agents").innerText(), /MCP connection needs a hosted workspace/);
      await page.evaluate(() => {
        window.fetch = async (url, options) => { calls.push({ url, headers: options.headers }); return new Promise(() => {}); };
      });
      await cost.fill("0.12");
      await page.locator("#env-upload input[type=file]").setInputFiles({ name: "work.tar", mimeType: "application/x-tar", buffer: Buffer.from("test") });
      await page.locator("#env-upload button").click();
      await page.waitForFunction(() => calls.length);
      assert.equal(await page.evaluate(() => calls[0].headers["X-Agent-Cost-Usd"]), "0.12");
      assert.deepEqual(errors, []);
      checked.push(width);
      await context.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({ checked }));
})().catch((error) => { console.error(error.stack); process.exit(1); });
