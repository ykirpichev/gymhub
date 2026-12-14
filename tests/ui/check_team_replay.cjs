// Browser component checks: real envtasks.js, synthetic API replies, no provider or live session.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const vm = require("node:vm");

(async () => {
  const dir = process.argv[2];
  // Exercise the actual shared API helper: HTTP status survives string/structured errors without
  // changing their messages, and a response body cannot spoof the status used by the replay UI.
  const app = fs.readFileSync(path.join(dir, "app.js"), "utf8");
  const apiSource = app.slice(app.indexOf("async function api("), app.indexOf("function ago("));
  for (const [status, detail] of [[403, "Denied"], [403, { message: "Denied", status: 200 }], [404, "Missing"]]) {
    const context = { state: {}, fetch: async () => ({ status, ok: false, json: async () => ({ detail }) }) };
    vm.createContext(context);
    vm.runInContext(apiSource, context);
    await assert.rejects(context.api("/api/test"), (error) => error.status === status && error.message === (detail.message || detail));
  }
  const expired = { state: { me: { user: {} } }, boots: 0,
    fetch: async () => ({ status: 401 }), boot() { expired.boots += 1; } };
  vm.createContext(expired);
  vm.runInContext(apiSource, expired);
  await assert.rejects(expired.api("/api/test"), (error) => error.status === 401 && error.message === "Your session ended. Sign in again.");
  assert.equal(expired.state.me, null);
  assert.equal(expired.boots, 1);
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.setContent('<!doctype html><html><body><main><div id="summary" data-session="ses_example"></div></main></body></html>');
      await page.addStyleTag({ path: path.join(dir, "style.css") });
      await page.evaluate(() => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
        window.calls = [];
        window.responses = [{ can_inspect_evidence: true, summary: { members: [], cards: [], asks: [], notes: [], attention: {}, decisions: [] } }];
        window.api = async (url) => {
          window.calls.push(url);
          const next = window.responses.shift();
          if (next?.defer) return new Promise((resolve) => { window.deliver = resolve; });
          if (next?.fail) throw Object.assign(new Error("PRIVATE-server-detail"), { status: next.status });
          return next;
        };
      });
      await page.addScriptTag({ path: path.join(dir, "envtasks.js") });
      await page.evaluate(() => envSummaryLoad(document.querySelector("#summary")));
      assert.deepEqual(await page.evaluate(() => calls), ["/api/env/sessions/ses_example/team/summary"]);
      const disclosure = page.getByText("Coordination replay", { exact: true });
      await disclosure.focus();
      await page.keyboard.press("Enter");
      await page.keyboard.press("Tab");
      const button = page.getByRole("button", { name: "Load replay", exact: true });
      assert.equal(await button.evaluate((el) => el === document.activeElement), true);
      const replay = { schema: "gymhub.team_replay.v1", kind: "team_board_event_projection", status: "available",
        events: [{ kind: "claimed", actor: { ref: "you" }, refs: { card: "card-1" }, elapsed_s: 0 },
          { kind: "message", actor: { ref: '<img src=x onerror="window.leaked=1">' }, refs: { message: "<b>message</b>" }, elapsed_s: null }],
        coverage: { history: "prefix_dropped", contiguous: false, omitted: { malformed: 1 } } };
      await page.evaluate((replay) => responses.push({ replay }), replay);
      await page.keyboard.press("Enter");
      await page.getByRole("status").filter({ hasText: "Replay loaded." }).waitFor();
      assert.equal(await page.locator("[data-replay-result] li").count(), 2);
      const text = await page.locator("[data-replay-result]").innerText();
      assert.match(text, /not a measure of ability/);
      assert.match(text, /Older records are no longer kept/);
      assert.match(text, /gaps in the retained records/);
      assert.match(text, /records could not be shown/);
      assert.match(text, /time unavailable/);
      assert.match(text, /<img src=x/);
      assert.equal(await page.locator("[data-replay-result] img, [data-replay-result] script, [data-replay-result] b b").count(), 0);
      assert.equal(await page.evaluate(() => window.leaked), undefined);
      assert.equal(await page.locator("[data-replay-load]").evaluate((el) => el === document.activeElement), true);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

      // Unknown history is distinct from an empty visible projection; loading is always explicit.
      for (const [response, expected] of [
        [{ replay: { ...replay, status: "unavailable", events: [] } }, "Recorded history is unavailable"],
        [{ replay: { ...replay, events: [], coverage: { history: "empty", contiguous: true } } }, "No retained events are visible"],
        [{ fail: true }, "Replay could not be loaded"],
        [{ replay: { schema: "future" } }, "Replay could not be loaded"],
        [{ replay }, "Replay loaded."],
      ]) {
        await page.evaluate((value) => responses.push(value), response);
        await page.locator("[data-replay-load]").focus();
        await page.keyboard.press("Enter");
        await page.getByText(expected, { exact: false }).first().waitFor();
        assert.equal(await page.locator("[data-replay-load]").isEnabled(), true);
        assert.doesNotMatch(await page.locator("#summary").innerText(), /PRIVATE-server-detail/);
      }

      // A late reply cannot render into another attempt, and repeated clicks do not start duplicates.
      await page.evaluate(() => responses.push({ defer: true }));
      const before = await page.evaluate(() => calls.length);
      await page.locator("[data-replay-load]").click();
      await page.getByRole("status").filter({ hasText: "Loading replay" }).waitFor();
      await page.evaluate(() => document.querySelector("[data-replay-load]").dispatchEvent(new MouseEvent("click")));
      assert.equal(await page.evaluate(() => calls.length), before + 1);
      await page.evaluate((replay) => { document.querySelector("#summary").dataset.session = "ses_next"; deliver({ replay }); }, replay);
      await page.waitForFunction(() => document.querySelector("[data-replay-load]").getAttribute("aria-disabled") === "false");
      assert.equal(await page.locator("[data-replay-result]").innerText(), "");
      // Permission denial is final for this view: no futile retry prompt, and focus moves to the notice.
      await page.evaluate(() => { document.querySelector("#summary").dataset.session = "ses_example"; responses.push({ fail: true, status: 403 }); });
      await page.locator("[data-replay-load]").click();
      await page.getByRole("status").filter({ hasText: "You do not have access" }).waitFor();
      assert.equal(await page.locator("[data-replay-load]").isVisible(), false);
      assert.equal(await page.getByRole("status").evaluate((el) => el === document.activeElement), true);
      assert.doesNotMatch(await page.locator("#summary").innerText(), /Try again|PRIVATE-server-detail/);
      await page.evaluate(() => responses.push({task:"teams/example", revision:3, status:"passed", checks:{snapshot:true},
        verified:false, scores:{part_prefix:1, system:null}, elapsed_ms:2000, hosted:{runs:2, calls:1, cleanup_reports:1,
        models:["<b>example</b>"], input_tokens:42, output_tokens:20, unresolved_calls:1, inference_usd:null, budget_usd:3}}));
      await page.getByRole("button",{name:"Load run report"}).click();
      assert.equal(await page.evaluate(() => calls.at(-1)), "/api/env/sessions/ses_example/team/evidence");
      const report = page.locator("section:has([data-report-download])");
      assert.match(await report.innerText(), /Incomplete verification · passed/);
      assert.match(await report.innerText(), /Inference unsettled · 1 unresolved/);
      assert.match(await report.innerText(), /<b>example<\/b>/);
      const download = page.waitForEvent("download");
      await report.getByRole("button",{name:"Export report"}).click();
      assert.equal(JSON.parse(fs.readFileSync(await (await download).path(),"utf8")).elapsed_ms,2000);
      const graph = await page.evaluate(() => envTaskGraph([
        {id:"b",title:"Deploy",depends_on:["a"],state:"open"}, {id:"a",title:"Tests",state:"open"},
        {id:"c",title:"Legacy",depends_on:["d"]}, {id:"d",title:"Cycle",depends_on:["c"]}], {}, null));
      assert(graph.indexOf("Tests") < graph.indexOf("Deploy"));
      assert.match(graph, /Blocked/);
      assert.match(graph, /circular dependencies/);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({ checked }));
})().catch((error) => { console.error(error.stack); process.exit(1); });
