// Browser component check: real attempt-outcome.js and style.css, synthetic API replies. No board, provider or spend.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

const dir = process.argv[2], shots = process.argv[3];
const mixed = {
  session_id: "ses_1", roster: "human+agent", humans: 1, agents: 1, practice: true,
  checks: {status: "passed", scored: true, reward: 0.8, verified: true, tier: "trusted_worker", wall_min: 31.5,
    parts: [{id: "money", title: "Money handling", passed: true}, {id: "pricing", title: "<b>Pricing</b>", passed: false}], system_passed: false},
  spend: {lines: [{key: "workspace", label: "Workspaces and merge checks", usd: 0.0412, state: "settled"},
    {key: "inference", label: "Hosted model inference", usd: 0.31, state: "pending"},
    {key: "declared", label: "Model spend for your own agents", usd: null, state: "unknown"}],
    known_usd: 0.3512, complete: false, state: "unknown", over: []},
  attribution: {available: true, example: "Payments: 2 requests sent back by You before Bot's accepted revision; the part now passes.",
    changes: [{title: "Payments", kind: "judgment", done: true, proposed_by: "Bot", proposed_by_kind: "agent", reviewed_by: "You",
      reviewed_by_kind: "human", requests: 3, sent_back: 2}]},
  baseline: {available: true, session_id: "ses_0", roster: "human", checks: {scored: true, reward: 0.4, wall_min: 52},
    spend: {complete: true, known_usd: 0.05, state: "complete"}, conditions: "Same task version, grading tier, scope and budget; a different roster type."},
  note: "Counts describe what the board recorded, not ability or total contribution.",
};
const canceled = {...mixed, checks: {status: "canceled", scored: false}, spend: {lines: [], known_usd: 0, complete: true, state: "complete", over: []},
  attribution: {available: false, changes: [], example: null},
  baseline: {available: false, reason: "not_scored", explanation: "This attempt has no graded result, so nothing is compared."}};

(async () => {
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({viewport: {width, height: 900}});
      const errors = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.setContent('<!doctype html><html><body><main id="view"><div class="panel"><div id="box" data-session="ses_1"></div></div></main></body></html>');
      await page.addStyleTag({path: path.join(dir, "style.css")});
      await page.evaluate(() => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
        window.calls = [];
        window.replies = [];
        window.api = async (url) => { window.calls.push(url); const next = window.replies.shift(); if (next instanceof Error) throw next; return next; };
      });
      await page.addScriptTag({path: path.join(dir, "attempt-outcome.js")});
      await page.evaluate(data => { window.replies.push(data); return outcomeLoad(document.getElementById("box")); }, mixed);
      assert.deepEqual(await page.evaluate(() => calls), ["/api/env/sessions/ses_1/outcome"]);
      const text = await page.locator("#box").innerText();
      for (const want of ["What it achieved and what it cost", "verified by a trusted worker", "31.5 min wall time", "$0.0412", "pending: more may arrive",
        "Unknown", "at least $0.3512", "part of it is unknown", "A decision and its outcome", "Your earlier attempt", "Counts describe"]) {
        assert.ok(text.includes(want), want);
      }
      assert.ok(text.includes("<b>Pricing</b>"), "titles are escaped");
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true, "fits");
      if (shots) await page.screenshot({path: `${shots}/outcome-${width}.png`, fullPage: true});
      await page.evaluate(data => { window.replies.push(data); return outcomeLoad(document.getElementById("box")); }, canceled);
      const after = await page.locator("#box").innerText();
      assert.ok(after.includes("Canceled before it was graded") && after.includes("No comparison. This attempt has no graded result"));
      assert.ok(after.includes("No spend was recorded"));
      await page.evaluate(() => { window.replies.push(new Error("PRIVATE detail")); return outcomeLoad(document.getElementById("box")); });
      const failed = await page.locator("#box").innerText();
      assert.ok(failed.includes("Couldn't load") && !failed.includes("PRIVATE"));
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({checked}));
})().catch(e => { console.error(e); process.exit(1); });
