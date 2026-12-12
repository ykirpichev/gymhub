// "Working with agents" > Connect in Chromium: the real envtasks.js and style.css, a stubbed board API, no
// provider, model or network. Generated commands are parsed by real shells (printf in place of Python), so
// quoting is checked as a shell reads it, with injection fixtures that would create a marker file.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const dir = process.argv[2];
const MARK = path.join(os.tmpdir(), `gymhub-connect-mark-${process.pid}`);
const SHELLS = ["/bin/sh", "/bin/bash", "/bin/zsh"].filter((shell) => fs.existsSync(shell));
const TOKEN = `ga_1_x'y"z;$(touch ${MARK}-token)\`touch ${MARK}-tick\``;
const BOARD = "https://board.example/pre'fix";
const URL1 = `${BOARD}/api/env/mcp/ses_1`;

// Run the export + agent lines of a generated block, with the agent replaced by printf: [token, ...argv].
function argv(block) {
  const lines = block.split("\n");
  assert.match(lines[0], /^pip install "gymhub-agent\[(claude|openai)\] @ git\+https:\/\/github\.com\/ykirpichev\/gymhub#subdirectory=agents"$/);
  assert.match(lines[2], /^python -m gymhub_agent /);
  const script = `${lines[1]}\n${lines[2].replace(/^python -m gymhub_agent/, 'printf "%s\\0" "$GYMHUB_TOKEN"')}`;
  const outs = SHELLS.map((shell) => execFileSync(shell, ["-c", script], { encoding: "utf8", cwd: os.tmpdir() }).split("\0").slice(0, -1));
  for (const out of outs) assert.deepEqual(out, outs[0]);
  return outs[0];
}

// Run a whole generated block with each program replaced by a shell function that prints its arguments:
// [[program, ...argv], ...] in order, then ["<env>", $GYMHUB_TOKEN], identical in every shell.
function programCalls(block, programs) {
  const stubs = programs.map((name) => `${name}() { printf '%s\\0' "<${name}>" "$@"; printf '\\n'; }`).join("\n");
  const script = `${stubs}\n${block}\nprintf '%s\\0' "<env>" "$GYMHUB_TOKEN"; printf '\\n'`;
  const outs = SHELLS.map((shell) => execFileSync(shell, ["-c", script], { encoding: "utf8", cwd: os.tmpdir() })
    .split("\n").filter(Boolean).map((line) => line.split("\0").slice(0, -1).map((word, index) => (index ? word : word.slice(1, -1)))));
  for (const out of outs) assert.deepEqual(out, outs[0]);
  return outs[0];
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
      const context = await browser.newContext({ viewport: { width, height: 900 } });
      await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: "http://localhost" });
      const page = await context.newPage();
      const errors = [];
      const requests = [];
      page.on("pageerror", (error) => errors.push(error.message));
      page.on("request", (request) => requests.push(request.url()));
      await page.route("**/*", (route) => (route.request().url() === "http://localhost/"
        ? route.fulfill({ contentType: "text/html", body: '<!doctype html><html><body><main><div id="guide"></div><div id="docker"></div></main></body></html>' })
        : route.abort()));
      await page.goto("http://localhost/");
      await page.addStyleTag({ path: path.join(dir, "style.css") });
      await page.evaluate(({ TOKEN, BOARD }) => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
        window.state = {me: {}};
        window.calls = [];
        window.api = async (url, options) => {
          calls.push([url, JSON.parse(options.body)]);
          return { token: { token: TOKEN }, board_url: BOARD };
        };
        window.fetched = [];
        window.fetch = async (url) => { fetched.push(String(url)); throw new Error("no network in this check"); };
      }, { TOKEN, BOARD });
      await page.addScriptTag({ path: path.join(dir, "hosted.js") });
      await page.addScriptTag({ path: path.join(dir, "envtasks.js") });
      await page.evaluate(() => {
        window.board = { agents: { oc: { sponsor: "u1", harness: "OpenCode with claude-sonnet-5-5", model: "qwen3-coder" }, ref: { sponsor: "u1", harness: "GymHub reference agent" },
          cc: { sponsor: "u1", harness: "Claude Code", model: "claude-opus-5-5" }, bo: { sponsor: "u2", harness: "Codex" } },
          heard: {}, now: {}, sandboxes: {}, setup: { entrant_id: "ent_1", board_url: "https://ignored.example" } };
        window.team = { roles: { me: ["lead"], oc: ["reviewer"], ref: ["worker"], cc: ["worker"], bo: ["worker"] }, names: { u2: "Bo" } };
        window.me = { uid: "u1", member: "me", roles: ["lead"] };
        window.draw = (force = false) => envGuideDraw(document.querySelector("#guide"), board, team, me, { session_id: "ses_1", where: "remote" }, force);
        draw();
      });
      const guide = page.locator("#guide");
      const row = (member) => guide.locator(".env-guide-agents > li").filter({ has: page.locator(`[data-join="${member}"], [data-client="${member}"], [data-agent-cmd^="${member}/"]`) });
      const block = async (key, index) => page.locator(`[data-agent-cmd="${key}/${index}"]`).textContent();
      const focused = () => page.evaluate(() => document.activeElement?.dataset.focus || document.activeElement?.tagName);

      // Before Connect: where open models run is said up front; nobody is shown as connected.
      assert.match(await guide.locator(".env-open-models").innerText(), /OpenCode.*GymHub reference agent.*local OpenAI-compatible server.*only a label/s);
      assert.equal(await guide.locator(".badge.wait", { hasText: "not connected" }).count(), 4);

      // OpenCode, preselected from the declared harness, with the keyboard.
      await page.locator('[data-join="oc"]').focus();
      await page.keyboard.press("Enter");
      await page.locator('[data-client="oc"]').waitFor();
      assert.equal(await focused(), "client/oc");
      assert.equal(await page.locator('[data-client="oc"]').inputValue(), "opencode");
      const fragment = JSON.parse(await block("oc", 0));
      assert.deepEqual(fragment, { mcp: { servers: { gymhub: { type: "remote", url: URL1, oauth: false, codemode: false, protocol: "legacy",
        headers: { Authorization: "Bearer {env:GYMHUB_TOKEN}" }, timeout: { execution: 660000 } } } } });
      assert.doesNotMatch(await block("oc", 0), /ga_1/);
      const exportLines = (await block("oc", 2)).split("\n");
      assert.equal(exportLines[1], "opencode");
      for (const shell of SHELLS) assert.equal(execFileSync(shell, ["-c", `${exportLines[0]}\nprintf %s "$GYMHUB_TOKEN"`], { encoding: "utf8" }), TOKEN);
      assert.equal(await block("oc", 3), await page.evaluate(() => ENV_PROMPT_ONE));
      assert.equal(await row("oc").locator('a[href="https://opencode.ai/docs/mcp-servers/"]').count(), 1);
      assert.match(await row("oc").innerText(), /not connected/);
      assert.match(await row("oc").innerText(), /turns live only when your agent's first call reaches GymHub/);
      noMarks();

      // Connect leaves focus on the picker while the person starts their agent in a terminal.
      // Heartbeats and expiry must still update the badge without stealing that focus.
      await page.evaluate(() => { board.heard.oc = Date.now() / 1000; draw(); });
      assert.equal(await row("oc").locator(".badge.good", { hasText: "live" }).count(), 1);
      assert.equal(await focused(), "client/oc");
      await page.evaluate(() => { board.heard.oc = Date.now() / 1000 - 400; draw(); });
      assert.equal(await row("oc").locator(".badge.bad", { hasText: "stopped" }).count(), 1);
      assert.equal(await focused(), "client/oc");

      // Guide navigation remains keyboard-focused while live status changes around it.
      const navFocus = ["guide/title", "guide/step/1", "docs/opencode/oc"];
      for (const [index, key] of navFocus.entries()) {
        await page.locator(`[data-focus="${key}"]`).focus();
        await page.evaluate((index) => { board.heard.oc = Date.now() / 1000 - (index % 2 ? 400 : 0); draw(); }, index);
        assert.equal(await focused(), key);
        assert.equal(await row("oc").locator(index % 2 ? ".badge.bad" : ".badge.good").count(), 1);
      }

      // The reference agent: Anthropic by default, the exact command a shell reads.
      await page.locator('[data-join="ref"]').click();
      await page.locator('[data-setup-backend="ref"]').waitFor();
      assert.equal(await page.locator('[data-client="ref"]').inputValue(), "sdk");
      let args = argv(await block("ref", 0));
      assert.deepEqual(args, [TOKEN, "--url", URL1, "--model", "claude:claude-opus-5-5"]);
      assert.match(await block("ref", 0), /gymhub-agent\[claude\]/);

      // A custom endpoint: nothing to copy until every field is valid; never a fallback to Claude.
      await page.locator('[data-setup-backend="ref"]').focus();
      await page.locator('[data-setup-backend="ref"]').selectOption("custom");
      assert.equal(await focused(), "backend/ref");
      const out = page.locator('[data-setup-out="ref"]');
      const error = (what) => page.locator(`[data-setup-form="ref"] [data-setup-error="${what}"]`).innerText();
      assert.equal(await out.locator("pre, button").count(), 0);
      assert.match(await out.innerText(), /Fix the model settings/);
      assert.match(await error("model"), /Enter the model/);
      assert.match(await error("endpoint"), /Enter the endpoint/);
      const model = page.locator('[data-setup-model="ref"]');
      const endpoint = page.locator('[data-setup-endpoint="ref"]');
      assert.equal(await model.getAttribute("aria-invalid"), "true");
      await model.focus();
      await page.keyboard.type("qwen@3");
      assert.equal(await focused(), "model/ref");
      assert.match(await error("model"), /cannot contain @/);
      for (const [value, why] of [["-rf", /dash/], ["two words", /spaces/], ["tab\there", /spaces/]]) {
        await model.fill(value);
        assert.match(await error("model"), why, value);
        assert.equal(await out.locator("pre").count(), 0);
      }
      await model.fill("x".repeat(201));
      assert.equal((await model.inputValue()).length, 200, "the field stops at 200 characters");
      await model.fill(`qwen3:8b';touch$IFS${MARK}-model;'`);
      assert.equal(await error("model"), "");
      assert.equal(await model.getAttribute("aria-invalid"), "false");
      for (const [value, why] of [["localhost:11434/v1", /http/], ["ftp://host/v1", /http/], ["/v1", /http/],
        ["http://user:pw@host/v1", /no @/i], ["http://host/v1?key=1", /query/], ["http://host/v1#x", /fragment/],
        ["http://host\\v1", /backslash/], ["http://host/v 1", /spaces/], ["http://hóst/v1", /non-ASCII/], ["http://", /valid URL|host/]]) {
        await endpoint.fill(value);
        assert.match(await error("endpoint"), why, value);
        assert.equal(await out.locator("pre").count(), 0, value);
      }
      const url = `http://localhost:11434/v1';touch$IFS${MARK}-url;'`;
      await endpoint.fill(url);
      assert.equal(await error("endpoint"), "");
      assert.match(await error("tools"), /tool calls/);
      assert.equal(await out.locator("pre").count(), 0, "a model is not assumed to call tools");
      await page.locator('[data-setup-tools="ref"]').focus();
      await page.keyboard.press("Space");
      assert.equal(await error("tools"), "");
      await page.evaluate(() => { board.heard.ref = Date.now() / 1000; draw(); });
      assert.equal(await row("ref").locator(".badge.good", { hasText: "live" }).count(), 1);
      assert.equal(await focused(), "tools/ref");
      assert.equal(await page.locator('[data-setup-tools="ref"]').isChecked(), true);
      const spec = `openai:qwen3:8b';touch$IFS${MARK}-model;'@${url}`;
      args = argv(await block("ref", 0));
      assert.deepEqual(args, [TOKEN, "--url", URL1, "--model", spec]);
      assert.match(await block("ref", 0), /gymhub-agent\[openai\]/);
      assert.match(await out.innerText(), /this endpoint's own key first.*never send another provider's key/);
      assert.doesNotMatch(await guide.innerText(), /sk-|OPENAI_API_KEY=[^l\s]/);
      noMarks();

      // Typing survives a poll; after it, the redraw keeps every value and puts the focus back.
      await model.focus();
      // Set the starting caret explicitly: the End key differs between macOS and Linux.
      await model.evaluate((input) => input.setSelectionRange(input.value.length, input.value.length));
      await page.keyboard.type("-q4");
      await page.evaluate(() => { board.heard.cc = Date.now() / 1000; draw(); });
      assert.equal(await focused(), "model/ref");
      assert.equal(await row("cc").locator(".badge.good").count(), 0, "no redraw under a field in use");
      assert.equal(await model.inputValue(), `qwen3:8b';touch$IFS${MARK}-model;'-q4`);
      await page.locator('[data-copy="ref/0"]').focus();
      await page.evaluate(() => draw());
      assert.equal(await focused(), "copy/ref/0");
      assert.equal(await row("cc").locator(".badge.good", { hasText: "live" }).count(), 1, "live only from a heartbeat");
      assert.equal(await page.locator('[data-setup-model="ref"]').inputValue(), `qwen3:8b';touch$IFS${MARK}-model;'-q4`);
      assert.equal(await page.locator('[data-setup-endpoint="ref"]').inputValue(), url);

      // Switching backend or program keeps what was typed for each.
      await page.locator('[data-setup-backend="ref"]').selectOption("openai");
      assert.equal(await page.locator('[data-setup-model="ref"]').inputValue(), "");
      assert.equal(await page.locator('[data-setup-endpoint="ref"]').count(), 0);
      assert.equal(await page.locator('[data-setup-out="ref"] pre').count(), 0);
      await page.locator('[data-setup-model="ref"]').fill("gpt-5.5");
      assert.deepEqual(argv(await block("ref", 0)).slice(3), ["--model", "openai:gpt-5.5"]);
      assert.match(await guide.innerText(), /OPENAI_BASE_URL/);
      await page.locator('[data-client="ref"]').selectOption("other");
      assert.equal(await block("ref", 0), URL1);
      assert.equal(await block("ref", 1), `Authorization: Bearer ${TOKEN}`);
      assert.match(await row("ref").innerText(), /11 minutes/);
      await page.locator('[data-client="ref"]').selectOption("sdk");
      await page.locator('[data-setup-backend="ref"]').selectOption("custom");
      assert.equal(await page.locator('[data-setup-model="ref"]').inputValue(), `qwen3:8b';touch$IFS${MARK}-model;'-q4`);
      assert.equal(await page.locator('[data-setup-endpoint="ref"]').inputValue(), url);
      assert.equal(await page.locator('[data-setup-tools="ref"]').isChecked(), true);
      assert.equal(argv(await block("ref", 0))[4], `openai:qwen3:8b';touch$IFS${MARK}-model;'-q4@${url}`);

      // Existing clients are unchanged.
      await page.locator('[data-join="cc"]').click();
      await page.locator('[data-client="cc"]').waitFor();
      assert.equal(await page.locator('[data-client="cc"]').inputValue(), "claude");
      const PROMPT = await page.evaluate(() => ENV_PROMPT_ONE);
      assert.deepEqual(programCalls(await block("cc", 0), ["claude"]), [["claude", "mcp", "remove", "gymhub"],
        ["claude", "mcp", "add", "--transport", "http", "gymhub", URL1, "--header", `Authorization: Bearer ${TOKEN}`],
        ["claude", "--allowedTools", "mcp__gymhub", "--", PROMPT], ["env", ""]]);
      await page.locator('[data-client="cc"]').selectOption("codex");
      assert.equal(await page.locator('[data-setup-backend="cc"]').inputValue(), "own");
      assert.deepEqual(programCalls(await block("cc", 0), ["codex"]), [["codex", "mcp", "remove", "gymhub"],
        ["codex", "mcp", "add", "gymhub", "--url", URL1, "--bearer-token-env-var", "GYMHUB_TOKEN"],
        ["codex", "-c", "mcp_servers.gymhub.tool_timeout_sec=660", "-c", 'mcp_servers.gymhub.default_tools_approval_mode="approve"', PROMPT],
        ["env", TOKEN]]);
      await page.locator('[data-client="cc"]').selectOption("cursor");
      assert.deepEqual(JSON.parse(await block("cc", 0)), { mcpServers: { gymhub: { url: URL1, headers: { Authorization: `Bearer ${TOKEN}` } } } });
      assert.match(await row("cc").innerText(), /live/);
      assert.equal(await guide.locator('[data-join="bo"], [data-client="bo"]').count(), 0, "someone else's agent is theirs to connect");

      // A swarm link keeps its own choices, apart from each seat's.
      await page.locator('[data-join="*"]').click();
      await page.locator('[data-client="*"]').waitFor();
      assert.equal(await page.locator('[data-client="*"]').inputValue(), "other", "no declared harness: the generic MCP setup, not Claude");
      await page.locator('[data-client="*"]').selectOption("sdk");
      assert.equal(await focused(), "client/*");
      args = argv(await block("*", 0));
      assert.deepEqual(args.slice(1), ["--url", URL1, "--swarm", "--model", "claude:claude-opus-5-5"]);
      await page.locator('[data-setup-backend="*"]').selectOption("openai");
      await page.locator('[data-setup-model="*"]').fill("gpt-5.5-mini");
      assert.deepEqual(argv(await block("*", 0)).slice(1), ["--url", URL1, "--swarm", "--model", "openai:gpt-5.5-mini"]);
      assert.equal(argv(await block("ref", 0))[4], `openai:qwen3:8b';touch$IFS${MARK}-model;'-q4@${url}`);
      assert.doesNotMatch(await block("ref", 0), /--swarm/);
      assert.equal(await page.locator('[data-setup-backend="ref"]').inputValue(), "custom");

      // Copy says "Copied" only when the clipboard took the text; otherwise it selects it.
      await page.locator('[data-copy="ref/0"]').click();
      await page.locator('[data-copy="ref/0"]', { hasText: "Copied" }).waitFor();
      assert.equal(await page.evaluate(() => navigator.clipboard.readText()), await block("ref", 0));
      await page.evaluate(() => Object.defineProperty(Navigator.prototype, "clipboard", { get: () => undefined, configurable: true }));
      await page.locator('[data-copy="*/0"]').click();
      await page.locator('[data-copy="*/0"] + .env-copy-note', { hasText: "Not copied" }).waitFor();
      assert.equal(await page.locator('[data-copy="*/0"]').innerText(), "Copy");
      assert.equal(await page.evaluate(() => String(getSelection())), await block("*", 0));

      // With one's own Docker the line is still `task join`, with no program picker.
      await page.evaluate(() => envGuideDraw(document.querySelector("#docker"), board, team, me, { session_id: "ses_2", where: "local" }));
      await page.locator('#docker [data-join="oc"]').click();
      await page.locator('#docker [data-agent-cmd="oc/0"]').waitFor();
      assert.match(await page.locator('#docker [data-agent-cmd="oc/0"]').innerText(), /^python -m gymhub\.cli task join [A-Za-z0-9_-]+$/);
      assert.equal(await page.locator("#docker [data-client], #docker [data-setup-form]").count(), 0);
      assert.equal(await focused(), "copy/oc/0");

      // Tokens and model settings stay in this tab's memory; the browser contacted nothing.
      const stored = await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }]));
      assert.doesNotMatch(stored, /ga_1|localhost|qwen|gpt/);
      assert.deepEqual(await page.evaluate(() => fetched), []);
      assert.deepEqual(requests, ["http://localhost/"]);
      assert.deepEqual((await page.evaluate(() => calls)).map(([url, body]) => [url, body.agent_id]),
        [["/api/env/entrants/ent_1/agent-tokens", "oc"], ["/api/env/entrants/ent_1/agent-tokens", "ref"], ["/api/env/entrants/ent_1/agent-tokens", "cc"],
          ["/api/env/entrants/ent_1/agent-tokens", "*"], ["/api/env/entrants/ent_1/agent-tokens", "oc"]]);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `no sideways scroll at ${width}`);
      noMarks();
      assert.deepEqual(errors, []);
      checked.push(width);
      await context.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({ checked }));
})().catch((error) => { console.error(error.stack); process.exit(1); });
