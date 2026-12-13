// Browser component check of the team replay player (#291): real replay-player.js, envtasks.js and style.css,
// a synthetic redacted replay. Seeking never shows later events; keyboard and phone widths work; no requests.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const vm = require("node:vm");

const dir = process.argv[2], shots = process.argv[3];
const ev = (kind, actor, refs, elapsed_s) => ({kind, actor: {ref: actor}, refs, elapsed_s});
const events = [
  ev("card_added", "you", {card: "card-1"}, 0),
  ev("claimed", "agent-1", {card: "card-1"}, 5),
  ev("ask", "agent-1", {ask: "ask-1", card: "card-1"}, 20),
  ev("answered", "you", {ask: "ask-1", card: "card-1"}, 40),
  ev("review_needed", "agent-1", {merge: "merge-1", card: "card-1"}, 60),
  ev("rejected", "board", {merge: "merge-1", card: "card-1"}, 90),
  ev("review_needed", "agent-1", {merge: "merge-2", card: "card-1"}, 150),
  ev("merged", "board", {merge: "merge-2", card: "card-1"}, 200),
  ev("card_done", "agent-1", {card: '<img src=x onerror="window.leaked=1">'}, null),
];

// Pure state: seeking to the same event always gives the same state, and never includes later events.
const ctx = {esc: (x) => String(x)};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(dir, "replay-player.js"), "utf8"), ctx);
const at5 = ctx.replayState(events, 5);
assert.equal(at5.merges.get("merge-1").state, "sent back");
assert.equal(at5.merges.has("merge-2"), false, "no later merge at the rejection");
assert.equal(JSON.stringify(at5.cards.get("card-1").history.map(h => h.state)), '["sent back"]');
assert.equal(JSON.stringify([...ctx.replayState(events, 5).cards]), JSON.stringify([...at5.cards]));
const at7 = ctx.replayState(events, 7);
assert.equal(JSON.stringify(at7.cards.get("card-1").history.map(h => `${h.merge} ${h.state}`)), '["merge-1 sent back","merge-2 merged"]');
assert.equal(ctx.replayState(events, -1).shown, 0);
assert.equal(ctx.replayState([{kind: "merged"}, null, {kind: "unknown", refs: {card: 5}}], 2).shown, 3, "partial and legacy records degrade");
assert.equal(ctx.replayFind(events, -1, "reviews", 1), 5);
assert.equal(ctx.replayFind(events, 5, "reviews", 1), 7);
assert.equal(ctx.replayFind(events, 7, "reviews", 1), 7, "no later match stays put");
assert.equal(ctx.replayFind(events, 7, "changes", -1), 6);

(async () => {
  const browser = await chromium.launch();
  const checked = [];
  try {
    for (const width of [1000, 390]) {
      const page = await browser.newPage({viewport: {width, height: 900}, isMobile: width < 500, hasTouch: width < 500});
      const errors = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.setContent('<!doctype html><html><body><main><div id="summary" data-session="ses_example"></div></main></body></html>');
      await page.addStyleTag({path: path.join(dir, "style.css")});
      await page.evaluate((events) => {
        window.esc = (x) => String(x ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
        window.calls = [];
        const replay = {schema: "gymhub.team_replay.v1", kind: "team_board_event_projection", status: "available", events,
          coverage: {history: "no_prefix_dropped", contiguous: true, omitted: {}}};
        window.responses = [{summary: {members: [], cards: [], asks: [], notes: [], attention: {}, decisions: []}}, {replay}];
        window.api = async (url) => { window.calls.push(url); return window.responses.shift(); };
      }, events);
      await page.addScriptTag({path: path.join(dir, "replay-player.js")});
      await page.addScriptTag({path: path.join(dir, "envtasks.js")});
      await page.evaluate(() => envSummaryLoad(document.querySelector("#summary")));
      await page.getByText("Coordination replay", {exact: true}).click();
      await page.getByRole("button", {name: "Load replay", exact: true}).click();
      const state = page.locator("[data-replay-state]");
      await state.getByText("Before the first recorded event").waitFor();
      // jump to the rejected change by keyboard: nothing from the corrected revision is visible yet
      const next = page.getByRole("button", {name: "Next: Review decisions"});
      await next.focus();
      await page.keyboard.press("Enter");
      let text = await state.innerText();
      assert.match(text, /Event 6 of 9: Merge request rejected · GymHub/);
      assert.match(text, /merge-1 sent back/);
      assert.doesNotMatch(text, /merge-2/);
      // next review decision: the corrected revision merged, compared with the rejected one
      await page.keyboard.press("Enter");
      text = await state.innerText();
      assert.match(text, /merge-1 sent back → merge-2 merged/);
      if (shots) await page.screenshot({path: `${shots}/replay-${width}.png`, fullPage: true});
      // the slider by keyboard
      const scrub = page.locator("[data-scrub]");
      await scrub.focus();
      await page.keyboard.press("Home");
      assert.match(await state.innerText(), /Before the first recorded event/);
      await page.keyboard.press("ArrowRight");
      assert.match(await state.innerText(), /Event 1 of 9: Card added · You/);
      assert.equal(await scrub.getAttribute("aria-valuetext"), "Event 1 of 9");
      // play to the end, then pause state resets
      await page.getByRole("button", {name: "Play", exact: true}).click();
      await page.waitForFunction(() => document.querySelector(".replay-player").dataset.cursor === "8", null, {timeout: 15000});
      assert.equal(await page.locator("[data-play]").innerText(), "Play");
      assert.equal(await page.evaluate(() => window.leaked), undefined);
      assert.match(await state.innerText(), /<img src=x/);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true, "fits");
      assert.deepEqual(await page.evaluate(() => calls), ["/api/env/sessions/ses_example/team/summary", "/api/env/sessions/ses_example/team/replay"]);
      assert.deepEqual(errors, []);
      checked.push(width);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify({checked}));
})().catch(e => { console.error(e); process.exit(1); });
